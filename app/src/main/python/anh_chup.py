"""Biến ảnh chụp bằng điện thoại thành ảnh giống ảnh scan để omr_engine đọc được.

omr_engine.find_corner_markers chỉ xét đường viền ngoài cùng, nên khi phiếu nằm trên mặt bàn tối
nó không thấy các ô góc nằm bên trong tờ giấy. Ở đây ta tự tìm góc, xoay đúng chiều, khử bóng rồi
nắn phẳng theo chính các ô tròn (o_tron.py). Ảnh scan sạch được giữ nguyên để điểm khớp với bản Windows.
"""
import itertools
from collections import namedtuple

import cv2
import numpy as np

import o_tron
import omr_engine

LE = 60  # lề trắng quanh tâm ô góc trong ảnh đã chuẩn hóa
RONG, CAO = omr_engine.TARGET_W + 2 * LE, omr_engine.TARGET_H + 2 * LE

# Tung độ tâm 3 ô vuông ở mỗi mép, đo trên phiếu thật đã nắn về 2000x2800. Ba khoảng cách này
# không đối xứng trên/dưới nên cho biết ảnh có bị ngược không và có đúng mẫu phiếu không.
MOC_GIUA_TRAI_Y = (906, 1547, 1957)
MOC_GIUA_PHAI_Y = (902, 1544, 1955)

SAI_SO_MOC = 25      # lệch tối đa của ô giữa mép, tính trên khung 2000x2800
SO_MOC_TOI_THIEU = 5  # trong 6 ô giữa mép
SAI_SO_GOC = 15      # lệch tối đa của ô góc khi lõi đọc lại ảnh đã chuẩn hóa
UNG_VIEN_MOI_GOC = 5

_X, _Y = omr_engine.TARGET_W - 1, omr_engine.TARGET_H - 1
_GOC_CHUAN = np.float32([[0, 0], [_X, 0], [_X, _Y], [0, _Y]])
_MOC_GIUA = np.float32([[0, y] for y in MOC_GIUA_TRAI_Y] + [[_X, y] for y in MOC_GIUA_PHAI_Y])

_CO_GIAI_NEN = {
    1: cv2.IMREAD_GRAYSCALE,
    2: cv2.IMREAD_REDUCED_GRAYSCALE_2,
    4: cv2.IMREAD_REDUCED_GRAYSCALE_4,
    8: cv2.IMREAD_REDUCED_GRAYSCALE_8,
}

_LOI = {
    "KHONG_DOC_DUOC": "Không đọc được file ảnh này.",
    "THIEU_GOC": "Không thấy đủ 4 góc phiếu. Hãy chụp lại.",
    "CONG": "Phiếu bị cong hoặc nhăn. Hãy vuốt phẳng rồi chụp lại.",
}


class AnhKhongDat(Exception):
    def __init__(self, ma):
        super().__init__(_LOI[ma])
        self.ma = ma


# la_scan: file được giữ nguyên. o_mo: tên các vùng không thấy rõ ô tròn.
# ban_can: với ảnh scan, bản đã căn từng ô, để đọc lại đối chiếu với cách đọc của bản Windows.
KetQua = namedtuple("KetQua", "la_scan o_mo ban_can")


def chuan_hoa_anh(nguon, dich, giam=1):
    """Ghi ra `dich` ảnh mà omr_engine đọc được, hoặc ném AnhKhongDat và không ghi gì.

    giam: 1, 2, 4 hoặc 8 - thu nhỏ ngay khi giải nén để ảnh rất lớn không làm hết bộ nhớ.
    """
    goc_file = np.fromfile(nguon, dtype=np.uint8)
    gray = cv2.imdecode(goc_file, _CO_GIAI_NEN[giam]) if goc_file.size else None
    if gray is None:
        raise AnhKhongDat("KHONG_DOC_DUOC")

    o_den = _tim_o_den(gray)
    goc = _goc_anh_scan(gray, o_den)
    la_scan = goc is not None
    if not la_scan:
        goc = _tim_bon_goc(o_den)
        if goc is None:
            raise AnhKhongDat("THIEU_GOC")

    try:
        phang, o_mo = _nan_phang(gray, goc, o_den)
    except o_tron.PhieuCong:
        raise AnhKhongDat("CONG") from None
    if not _loi_doc_thay_goc(phang):
        raise AnhKhongDat("THIEU_GOC")

    if la_scan:
        ghi_file(dich, goc_file if giam == 1 else nen_jpeg(gray))
        return KetQua(True, o_mo, phang)
    ghi_file(dich, nen_jpeg(phang))
    return KetQua(False, o_mo, None)


def ghi_file(dich, du_lieu):
    with open(dich, "wb") as f:
        f.write(du_lieu.tobytes())


def nen_jpeg(anh):
    ok, du_lieu = cv2.imencode(".jpg", anh, [cv2.IMWRITE_JPEG_QUALITY, 92])
    if not ok:
        raise AnhKhongDat("KHONG_DOC_DUOC")
    return du_lieu


def _tim_o_den(gray):
    """Tâm của các hình vuông đen đặc nằm trên nền sáng hơn hẳn. Trả mảng Nx2."""
    h, w = gray.shape
    khoi = max(h, w) // 40 | 1
    mo = cv2.GaussianBlur(gray, (5, 5), 0)
    den = cv2.adaptiveThreshold(mo, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, max(khoi, 11), 12)
    vien, _ = cv2.findContours(den, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

    nho_nhat, lon_nhat = 0.00003 * w * h, 0.002 * w * h
    tam = []
    for v in vien:
        dien_tich = cv2.contourArea(v)
        if not nho_nhat < dien_tich < lon_nhat:
            continue
        (cx, cy), (a, b), _ = cv2.minAreaRect(v)
        if min(a, b) < 0.6 * max(a, b) or dien_tich < 0.85 * a * b:  # hình tròn chỉ đạt 0,785
            continue
        nua = int(max(a, b) * 0.9)
        x, y = int(cx), int(cy)
        quanh = mo[max(0, y - nua):y + nua + 1, max(0, x - nua):x + nua + 1]
        trong = int(max(a, b) * 0.25)
        giua = mo[max(0, y - trong):y + trong + 1, max(0, x - trong):x + trong + 1]
        if giua.mean() < 0.65 * np.percentile(quanh, 85):
            tam.append((cx, cy))
    return np.float32(tam).reshape(-1, 2)


def _ghep_moc(goc, o_den):
    """Với 4 góc `goc` (TL, TR, BR, BL): phép chiếu M, ô vuông gần mỗi mốc giữa mép nhất và độ lệch."""
    M = cv2.getPerspectiveTransform(goc, _GOC_CHUAN)
    phang = cv2.perspectiveTransform(o_den[None], M)[0]
    cach = np.linalg.norm(_MOC_GIUA[:, None] - phang[None], axis=2)
    return M, phang[cach.argmin(axis=1)], cach.min(axis=1)


def _khop_moc(goc, o_den):
    """Số ô giữa mép khớp và tổng độ lệch."""
    lech = _ghep_moc(goc, o_den)[2]
    khop = lech <= SAI_SO_MOC
    return int(khop.sum()), float(lech[khop].sum())


def _tim_bon_goc(o_den):
    """Bốn tâm ô góc theo thứ tự TL, TR, BR, BL của tờ phiếu (đã tính chiều xoay), hoặc None."""
    if len(o_den) < 4 + SO_MOC_TOI_THIEU:
        return None
    x, y = o_den[:, 0], o_den[:, 1]
    k = UNG_VIEN_MOI_GOC
    nhom = [np.argsort(d)[:k] for d in (x + y, y - x, -x - y, x - y)]  # TL, TR, BR, BL của ảnh

    tot_nhat, diem_tot_nhat = None, (SO_MOC_TOI_THIEU - 1, 0.0)
    for bo in itertools.product(*nhom):
        if len(set(bo)) < 4:
            continue
        tu_giac = o_den[list(bo)]
        if not cv2.isContourConvex(tu_giac) or _bi_lat(tu_giac):
            continue
        for xoay in range(4):
            goc = np.roll(tu_giac, xoay, axis=0)
            so, lech = _khop_moc(goc, o_den)
            if (so, -lech) > diem_tot_nhat:
                tot_nhat, diem_tot_nhat = goc, (so, -lech)
    return tot_nhat


def _bi_lat(tu_giac):
    """Bốn góc đi ngược chiều kim đồng hồ, tức là thấy phiếu như trong gương. Ảnh chụp thật không thể thế,
    mà ô giữa hai mép gần như đối xứng nên _khop_moc không phân biệt được."""
    x, y = tu_giac[:, 0], tu_giac[:, 1]
    return float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) <= 0


def _nan_phang(gray, goc, o_den):
    M, thay, lech = _ghep_moc(goc, o_den)
    khop = lech <= SAI_SO_MOC
    return o_tron.can_o(gray, M, np.vstack([_GOC_CHUAN, _MOC_GIUA[khop]]), np.vstack([_GOC_CHUAN, thay[khop]]),
                        RONG, CAO, LE, _khu_bong)


def _khu_bong(phang):
    """Chia cho độ sáng của giấy quanh đó, rồi xóa phần mặt bàn ở rìa."""
    nho = cv2.resize(phang, (RONG // 8, CAO // 8), interpolation=cv2.INTER_AREA)
    giay = cv2.medianBlur(cv2.dilate(nho, np.ones((15, 15), np.uint8)), 21)
    giay = cv2.resize(giay, (RONG, CAO), interpolation=cv2.INTER_LINEAR)
    sach = cv2.divide(phang, np.maximum(giay, 1), scale=245)
    ria = LE // 2
    sach[:ria], sach[-ria:], sach[:, :ria], sach[:, -ria:] = 255, 255, 255, 255
    return sach


def _loi_doc_thay_goc(anh):
    goc = omr_engine.find_corner_markers(anh)
    if goc is None:
        return False
    lech = np.linalg.norm(omr_engine.order_points(goc) - (_GOC_CHUAN + LE), axis=1)
    return bool((lech <= SAI_SO_GOC).all())


def _goc_anh_scan(gray, o_den):
    """Bốn góc nếu ảnh phẳng, đủ góc, đúng chiều và sáng đều để lõi gốc đọc thẳng được; không thì None."""
    goc = omr_engine.find_corner_markers(gray)
    if goc is None or not len(o_den):
        return None
    tl, tr, br, bl = goc = omr_engine.order_points(goc)
    h, w = gray.shape
    tren, duoi = np.linalg.norm(tr - tl), np.linalg.norm(br - bl)
    trai, phai = np.linalg.norm(bl - tl), np.linalg.norm(br - tr)
    if min(tren, duoi) < 0.85 * w or min(trai, phai) < 0.85 * h:
        return None
    if abs(tren - duoi) > 0.02 * tren or abs(trai - phai) > 0.02 * trai:
        return None
    if _khop_moc(goc, o_den)[0] < SO_MOC_TOI_THIEU:
        return None
    sang = [np.percentile(o, 90) for hang in np.array_split(gray, 4) for o in np.array_split(hang, 4, axis=1)]
    if min(sang) < 0.88 * max(sang):
        return None
    # Chụp thẳng, đủ sáng cũng qua được các điều kiện trên; giấy cong thì lộ ra ở vị trí ô tròn.
    M = cv2.getPerspectiveTransform(goc, _GOC_CHUAN + LE)
    phang = cv2.warpPerspective(gray, M, (RONG, CAO), flags=cv2.INTER_LINEAR, borderValue=255)
    return goc if o_tron.phang(phang, LE) else None
