"""Nắn ảnh scan hoặc ảnh chụp phiếu Bộ GD&ĐT 2025 về khung 2000x2800, mọi ô tròn nằm đúng vị trí in.

1. Tìm 4 ô vuông đen ở góc, đối chiếu với các ô vuông giữa hai mép để biết đúng phiếu và đúng chiều.
2. Khử bóng và nền xám.
3. Dò chính các ô tròn in sẵn xem lệch bao nhiêu, nắn lại từng vùng rồi đo lại. Nắn theo 4 góc chỉ đúng
   khi giấy phẳng tuyệt đối: giấy phồng 2 mm đã làm ô tròn xê dịch 7 px.

Bản Android dùng chung file này.
"""
import itertools
from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

W, H = 2000, 2800  # khung chuẩn: tâm 4 ô vuông ở góc nằm đúng 4 góc khung
LE = 60            # lề thêm quanh khung trong lúc nắn
_RONG, _CAO = W + 2 * LE, H + 2 * LE


class Luoi(namedtuple("Luoi", "x0 px so_cot y0 py so_hang")):
    """Tâm ô tròn đầu tiên, khoảng cách giữa các cột / hàng, số cột / hàng."""

    def cac_o(self):
        """(cột, hàng, x, y) của từng ô có in trên phiếu."""
        for c in range(self.so_cot):
            for h in range(self.so_hang):
                # Phần III có 12 hàng: dấu trừ chỉ in ở cột đầu, dấu phẩy chỉ ở hai cột giữa.
                if self.so_hang == 12 and ((h == 0 and c > 0) or (h == 1 and c not in (1, 2))):
                    continue
                yield c, h, self.x0 + c * self.px, self.y0 + h * self.py

    def hop(self):
        """Khung (x1, y1, x2, y2) mà khi chia đều theo cột, hàng thì ô tròn nằm chính giữa từng ô."""
        return (round(self.x0 - self.px / 2), round(self.y0 - self.py / 2),
                round(self.x0 + (self.so_cot - 0.5) * self.px), round(self.y0 + (self.so_hang - 0.5) * self.py))


# Tâm ô đo trên hai phiếu thật đã nắn về 2000x2800; hai phiếu lệch nhau không quá 2 px.
LUOI = {
    "sbd": Luoi(1411.0, 41.3, 8, 281.7, 58.2, 10), "made": Luoi(1783.0, 41.0, 4, 281.0, 58.2, 10),
    "p1_0": Luoi(154.7, 84.6, 4, 1028.9, 49.5, 10), "p1_1": Luoi(632.6, 85.0, 4, 1028.3, 49.6, 10),
    "p1_2": Luoi(1112.6, 85.0, 4, 1027.4, 49.6, 10), "p1_3": Luoi(1593.5, 85.2, 4, 1026.5, 49.6, 10),
    "p2_0": Luoi(155.9, 83.5, 2, 1724.8, 49.4, 4), "p2_1": Luoi(325.1, 85.0, 2, 1724.8, 49.3, 4),
    "p2_2": Luoi(631.6, 86.6, 2, 1724.8, 49.4, 4), "p2_3": Luoi(802.7, 85.4, 2, 1724.8, 49.4, 4),
    "p2_4": Luoi(1112.6, 85.2, 2, 1724.6, 49.4, 4), "p2_5": Luoi(1283.6, 85.0, 2, 1724.4, 49.4, 4),
    "p2_6": Luoi(1592.8, 85.8, 2, 1724.2, 49.4, 4), "p2_7": Luoi(1763.0, 86.7, 2, 1724.0, 49.4, 4),
    "p3_0": Luoi(145.7, 50.9, 4, 2098.1, 54.9, 12), "p3_1": Luoi(450.6, 51.0, 4, 2098.4, 54.9, 12),
    "p3_2": Luoi(756.3, 51.0, 4, 2098.7, 54.9, 12), "p3_3": Luoi(1062.5, 51.1, 4, 2098.8, 54.9, 12),
    "p3_4": Luoi(1369.1, 51.3, 4, 2098.7, 54.9, 12), "p3_5": Luoi(1676.6, 51.2, 4, 2098.3, 55.0, 12),
}

THIEU_GOC = "Không thấy đủ 4 góc phiếu mẫu Bộ, có thể đọc sai, hãy so với phiếu"
CONG = "Phiếu bị cong hoặc nhăn, có thể đọc sai, hãy so với phiếu"

# anh: ảnh W x H đã khử bóng, hoặc None nếu không tìm được phiếu. canh_bao: "" khi các ô đã vào đúng chỗ.
# o_mo: tên các vùng trong LUOI không thấy rõ ô tròn (lóa sáng, mờ, bị che).
# o_khuat: từng ô (vùng, cột, hàng) không thấy cả vòng in lẫn dấu tô, thường do đốm lóa nhỏ.
KetQua = namedtuple("KetQua", "anh canh_bao o_mo o_khuat")


def nan_phieu(gray, goc_du_phong=None):
    """goc_du_phong: 4 tâm ô góc (TL, TR, BR, BL) tìm theo cách cũ, dùng khi mép scan bị xén mất ô vuông giữa."""
    o_den = _tim_o_den(gray)
    goc = goc_du_phong
    khop = goc is not None and len(o_den) and _khop_moc(goc, o_den)[0] >= SO_MOC_TOI_THIEU
    if not khop:
        tim_duoc = _tim_bon_goc(o_den)
        khop = tim_duoc is not None
        goc = tim_duoc if khop else goc_du_phong
    if goc is None:
        return KetQua(None, THIEU_GOC, set(), set())

    M, neo_chuan, neo_anh = _neo(goc, o_den)
    try:
        anh, o_mo, o_khuat = _can_o(gray, M, neo_chuan, neo_anh)
    except _PhieuCong:
        if not khop:
            return KetQua(None, THIEU_GOC, set(), set())
        phang = cv2.warpPerspective(gray, _dich_le(LE) @ M, (_RONG, _CAO), borderValue=255)
        return KetQua(_bo_le(_khu_bong(phang)), CONG, set(), set())
    if not khop and len(o_mo) > len(LUOI) // 4:  # 4 góc chưa được xác nhận mà ô tròn cũng không khớp
        return KetQua(None, THIEU_GOC, set(), set())
    return KetQua(_bo_le(anh), "", o_mo, o_khuat)


def _bo_le(anh):
    return anh[LE:LE + H, LE:LE + W].copy()


def _dich_le(le):
    return np.array([[1, 0, le], [0, 1, le], [0, 0, 1]], float)


# --- Tìm 4 góc và đúng chiều phiếu ---

# Tung độ tâm 3 ô vuông ở mỗi mép. Ba khoảng cách này không đối xứng trên/dưới nên cho biết ảnh có bị
# ngược không và có đúng mẫu phiếu không.
_MOC_TRAI_Y, _MOC_PHAI_Y = (906, 1547, 1957), (902, 1544, 1955)
SAI_SO_MOC = 25       # lệch tối đa của ô giữa mép, tính trên khung chuẩn
SO_MOC_TOI_THIEU = 5  # trong 6 ô giữa mép
UNG_VIEN_MOI_GOC = 5

_GOC_CHUAN = np.float32([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]])
_MOC_GIUA = np.float32([[0, y] for y in _MOC_TRAI_Y] + [[W - 1, y] for y in _MOC_PHAI_Y])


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
    """Phép chiếu M đưa 4 góc về khung chuẩn, ô vuông gần mỗi mốc giữa mép nhất và độ lệch."""
    M = cv2.getPerspectiveTransform(np.float32(goc), _GOC_CHUAN)
    phang = cv2.perspectiveTransform(o_den[None], M)[0]
    cach = np.linalg.norm(_MOC_GIUA[:, None] - phang[None], axis=2)
    return M, phang[cach.argmin(axis=1)], cach.min(axis=1)


def _khop_moc(goc, o_den):
    """Số ô giữa mép khớp và tổng độ lệch."""
    lech = _ghep_moc(goc, o_den)[2]
    khop = lech <= SAI_SO_MOC
    return int(khop.sum()), float(lech[khop].sum())


def _neo(goc, o_den):
    """M và các cặp điểm (vị trí chuẩn, vị trí thấy được) của ô góc và các ô giữa mép khớp."""
    if not len(o_den):
        return cv2.getPerspectiveTransform(np.float32(goc), _GOC_CHUAN), _GOC_CHUAN, _GOC_CHUAN
    M, thay, lech = _ghep_moc(goc, o_den)
    khop = lech <= SAI_SO_MOC
    return M, np.vstack([_GOC_CHUAN, _MOC_GIUA[khop]]), np.vstack([_GOC_CHUAN, thay[khop]])


def _tim_bon_goc(o_den):
    """Bốn tâm ô góc theo thứ tự TL, TR, BR, BL của tờ phiếu (đã tính chiều xoay), hoặc None."""
    if len(o_den) < 4 + SO_MOC_TOI_THIEU:
        return None
    x, y = o_den[:, 0], o_den[:, 1]
    nhom = [np.argsort(d)[:UNG_VIEN_MOI_GOC] for d in (x + y, y - x, -x - y, x - y)]  # TL, TR, BR, BL của ảnh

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
    """Bốn góc đi ngược chiều kim đồng hồ, tức là thấy phiếu như trong gương. Ảnh thật không thể thế,
    mà ô giữa hai mép gần như đối xứng nên _khop_moc không phân biệt được."""
    x, y = tu_giac[:, 0], tu_giac[:, 1]
    return float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) <= 0


def _khu_bong(phang):
    """Chia cho độ sáng của giấy quanh đó, rồi xóa phần mặt bàn ở rìa."""
    nho = cv2.resize(phang, (_RONG // 8, _CAO // 8), interpolation=cv2.INTER_AREA)
    giay = cv2.medianBlur(cv2.dilate(nho, np.ones((15, 15), np.uint8)), 21)
    giay = cv2.resize(giay, (_RONG, _CAO), interpolation=cv2.INTER_LINEAR)
    sach = cv2.divide(phang, np.maximum(giay, 1), scale=245)
    ria = LE // 2
    sach[:ria], sach[-ria:], sach[:, :ria], sach[:, -ria:] = 255, 255, 255, 255
    return sach


# --- Căn từng vùng theo các ô tròn ---

TAM_DO = 22        # tìm ô trong khoảng lệch này; nửa khoảng cách hai hàng Phần I là 25 px
LECH_TOI_DA = 20   # lệch hơn thế thì có thể đã nhầm sang hàng bên cạnh
LECH_CHO_PHEP = 3  # sau khi nắn
DO_KHOP_RO = 0.25  # phiếu thật đạt 0,42 đến 0,80; giấy trắng dưới 0,1
DO_KHOP_MOT_O = 0.20  # một ô riêng lẻ: ô trống chụp thiếu sáng, rung tay vẫn từ 0,27
SO_LAN_NAN = 4

_THU = 2  # dò trên ảnh thu nhỏ một nửa cho nhanh
_Khoi = namedtuple("_Khoi", "ten tam lech ro")  # một cụm vài hàng ô của một vùng


class _PhieuCong(Exception):
    pass


def _chia_khoi():
    ra = []
    for ten, luoi in LUOI.items():
        so_khoi = {4: 1, 10: 2, 12: 3}[luoi.so_hang]
        for hang in np.array_split(np.arange(luoi.so_hang), so_khoi):
            ra.append((ten, np.array([o[2:] for o in luoi.cac_o() if o[1] in hang])))
    return ra


_KHOI = _chia_khoi()


def _chia_dai():
    """Các dải (y1, y2, x1, x2) trên ảnh thu nhỏ bao quanh ô tròn, để không phải dò phần còn lại của phiếu."""
    le = TAM_DO // _THU + 12  # tầm dò, cộng nửa bề rộng mẫu ô (9) và vài điểm dự phòng
    ra = []
    for nhom in ("sbd made", "p1_", "p2_", "p3_"):
        xy = np.vstack([o for ten, o in _KHOI if ten in nhom.split() or ten.startswith(nhom)])
        (x1, y1), (x2, y2) = (xy.min(axis=0) + LE) // _THU - le, (xy.max(axis=0) + LE) // _THU + le + 2
        ra.append(tuple(int(max(0, v)) for v in (y1, y2, x1, x2)))
    return ra


_DAI = _chia_dai()


def _mau_o():
    """Hai mẫu (ảnh, vùng xét): vành tròn chưa tô (bỏ qua chữ số bên trong) và ô đã tô kín."""
    n = 9
    y, x = np.mgrid[-n:n + 1, -n:n + 1]
    r = np.hypot(x, y) * _THU
    return [(-np.exp(-((r - 14.7) / 1.9) ** 2), (r > 10) & (r < 18.5)), (np.where(r <= 15, -1.0, 0.0), r <= 18.5)]


def _do_khop(anh):
    """Bản đồ (thu nhỏ một nửa) cho biết mỗi điểm quanh các ô in giống tâm một ô tròn đến đâu, từ -1 đến 1."""
    nho = cv2.resize(anh, None, fx=1 / _THU, fy=1 / _THU, interpolation=cv2.INTER_AREA).astype(np.float32)
    ban_do = np.full(nho.shape, -1, np.float32)
    with ThreadPoolExecutor(len(_DAI)) as nhom:
        for (y1, y2, x1, x2), khop in zip(_DAI, nhom.map(lambda d: _khop_dai(nho[d[0]:d[1], d[2]:d[3]]), _DAI)):
            ban_do[y1:y2, x1:x2] = khop
    return ban_do


def _khop_dai(nho):
    def loc(a, k):
        return cv2.filter2D(a, cv2.CV_32F, k.astype(np.float32), borderType=cv2.BORDER_REPLICATE)

    ra = []
    for mau, vung in _mau_o():
        n = vung.sum()
        mau = (mau - mau[vung].mean()) * vung
        mau /= np.sqrt((mau ** 2).sum())
        tb = loc(nho, vung / n)
        bien_thien = np.maximum(loc(nho * nho, vung / n) - tb * tb, 0)
        ra.append(loc(nho, mau) / np.sqrt(n * (bien_thien + 12)))  # +12 để hạt nhiễu trên giấy trắng không được điểm
    return np.maximum(*ra)


def _do_lech(ban_do):
    """Từng khối ô trên ảnh đã nắn (còn lề) lệch bao nhiêu so với vị trí in chuẩn."""
    b = TAM_DO // _THU
    ra = []
    for ten, xy in _KHOI:
        q = (xy + LE + 0.5) / _THU - 0.5
        nguyen = np.rint(q).astype(int)
        cua = np.mean([ban_do[y - b - 1:y + b + 2, x - b - 1:x + b + 2] for x, y in nguyen], axis=0)
        trong = cua[1:-1, 1:-1]
        j, i = np.unravel_index(trong.argmax(), trong.shape)
        le_ra = [_dinh_le(cua[j + 1, i:i + 3]), _dinh_le(cua[j:j + 3, i + 1])]
        lech = (np.array([i - b, j - b]) + le_ra - (q - nguyen).mean(axis=0)) * _THU
        ra.append(_Khoi(ten, xy.mean(axis=0), lech, float(trong[j, i]) >= DO_KHOP_RO))
    return ra


def _tim_o_khuat(ban_do):
    """Vùng mất từ nửa số ô thì bỏ qua, vì đã báo cả vùng qua o_mo (như bản photocopy mất hết vòng in)."""
    ra = set()
    for ten, luoi in LUOI.items():
        if ten in ("sbd", "made"):  # chữ số in trong ô làm mờ vòng tròn; mất ô ở đây thì số đọc ra đã thiếu
            continue
        cac_o = list(luoi.cac_o())
        khuat = set()
        for c, h, x, y in cac_o:
            i, j = int(round((x + LE + 0.5) / _THU - 0.5)), int(round((y + LE + 0.5) / _THU - 0.5))
            if ban_do[j - 2:j + 3, i - 2:i + 3].max() < DO_KHOP_MOT_O:
                khuat.add((ten, c, h))
        if len(khuat) < len(cac_o) / 2:
            ra |= khuat
    return ra


def _dinh_le(ba):
    """Vị trí lẻ của đỉnh parabol qua ba điểm liền nhau."""
    a = ba[0] - 2 * ba[1] + ba[2]
    return float(np.clip((ba[0] - ba[2]) / (2 * a), -0.5, 0.5)) if a < 0 else 0.0


class _TamMong:
    """Phép biến dạng trơn (thin plate spline) đưa các điểm `tu` tới `den`."""

    def __init__(self, tu, den):
        self.tu = np.asarray(tu, float) / 1000
        n = len(self.tu)
        A = np.zeros((n + 3, n + 3))
        A[:n, :n] = self._nhan(self.tu) + 1e-4 * np.eye(n)  # mềm một chút để không uốn theo sai số đo
        A[:n, n:] = self._phang(self.tu)
        A[n:, :n] = A[:n, n:].T
        doi = np.asarray(den, float) - np.asarray(tu, float)
        self.w = np.linalg.solve(A, np.vstack([doi, np.zeros((3, 2))]))

    @staticmethod
    def _phang(d):
        return np.hstack([np.ones((len(d), 1)), d])

    def _nhan(self, d):
        r2 = ((d[:, None] - self.tu[None]) ** 2).sum(axis=2)
        return r2 * np.log(np.maximum(r2, 1e-12))

    def __call__(self, diem):
        d = np.asarray(diem, float) / 1000
        return np.asarray(diem, float) + np.hstack([self._nhan(d), self._phang(d)]) @ self.w


def _lay_anh(gray, M_nguoc, bien_dang):
    """Ảnh _RONG x _CAO: điểm (x, y) của khung chuẩn lấy từ M_nguoc(bien_dang(x, y)) của ảnh gốc."""
    w, h = _RONG // 20, _CAO // 20
    x, y = (np.arange(w) + 0.5) * _RONG / w - 0.5 - LE, (np.arange(h) + 0.5) * _CAO / h - 0.5 - LE
    luoi = np.stack(np.meshgrid(x, y), axis=-1).reshape(-1, 2)
    nguon = cv2.perspectiveTransform(bien_dang(luoi)[None], M_nguoc)[0].reshape(h, w, 2).astype(np.float32)
    nguon = cv2.resize(nguon, (_RONG, _CAO), interpolation=cv2.INTER_LINEAR)
    return cv2.remap(gray, nguon, None, cv2.INTER_LINEAR, borderValue=255)


def _can_o(gray, M, neo_chuan, neo_anh):
    """Nắn ảnh gốc thành phiếu phẳng (còn lề) có mọi ô tròn đúng vị trí in. Trả (ảnh, o_mo, o_khuat)."""
    M_nguoc = np.linalg.inv(M)
    bien_dang = _TamMong(neo_chuan, neo_anh)
    for lan in range(SO_LAN_NAN):
        anh = _khu_bong(_lay_anh(gray, M_nguoc, bien_dang))
        ban_do = _do_khop(anh)
        khoi = _do_lech(ban_do)
        ro = [k for k in khoi if k.ro]
        lech = max((np.abs(k.lech).max() for k in ro), default=0)
        if lech > LECH_TOI_DA:
            raise _PhieuCong
        if lech <= 1 or lan == SO_LAN_NAN - 1:
            break
        tam = np.array([k.tam for k in ro])
        that = bien_dang(tam + [k.lech for k in ro])
        bien_dang = _TamMong(np.vstack([neo_chuan, tam]), np.vstack([neo_anh, that]))
    if lech > LECH_CHO_PHEP:
        raise _PhieuCong
    return anh, {k.ten for k in khoi if not k.ro}, _tim_o_khuat(ban_do)
