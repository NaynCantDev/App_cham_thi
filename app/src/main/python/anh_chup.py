"""Đọc ảnh chụp hoặc ảnh có sẵn thành phiếu phẳng cho lõi chấm, hoặc nói rõ vì sao phải chụp lại.

Trên Windows ảnh xấu vẫn được chấm kèm cảnh báo. Ở đây phiếu còn trong tay nên bắt chụp lại luôn.
"""
import cv2
import numpy as np

import can_phieu
import omr_engine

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


# Ảnh của bản 1.0: lề trắng quanh tâm 4 ô góc, và khung từng vùng (chia đều theo cột, hàng thì ô tròn ở giữa).
LE_1_0 = 60
_HOP_1_0 = {
    "sbd": (1390, 255, 1720, 835), "made": (1755, 255, 1920, 835), "p1_0": (115, 985, 455, 1485),
    "p1_1": (595, 985, 935, 1485), "p1_2": (1075, 985, 1415, 1485), "p1_3": (1555, 985, 1895, 1485),
    "p2_0": (105, 1680, 275, 1895), "p2_1": (285, 1680, 455, 1895), "p2_2": (580, 1680, 750, 1895),
    "p2_3": (760, 1680, 930, 1895), "p3_0": (100, 2060, 345, 2720), "p3_1": (405, 2060, 650, 2720),
    "p3_2": (710, 2060, 955, 2720), "p3_3": (1015, 2060, 1260, 2720), "p3_4": (1320, 2060, 1565, 2720),
    "p3_5": (1625, 2060, 1870, 2720),
}


class AnhKhongDat(Exception):
    def __init__(self, ma):
        super().__init__(_LOI[ma])
        self.ma = ma


def doc_phieu(nguon, giam=1):
    """Trả omr_engine.PhieuBgd có mọi ô tròn đúng vị trí in, hoặc ném AnhKhongDat.

    giam: 1, 2, 4 hoặc 8 - thu nhỏ ngay khi giải nén để ảnh rất lớn không làm hết bộ nhớ.
    """
    gray = _doc_xam(nguon, giam)
    phieu = omr_engine.nan_phieu_bgd(gray)
    if phieu.canh_bao:
        raise AnhKhongDat("CONG" if phieu.canh_bao == can_phieu.CONG else "THIEU_GOC")
    return phieu


def doc_phieu_1_0(nguon):
    """Ảnh phẳng 2000x2800 từ ảnh mà bản 1.0 đã lưu: phiếu đã căn sẵn còn lề, hoặc nguyên file quét.

    Phiếu đã căn sẵn có ô tròn nằm giữa từng ô của khung cũ nên chuyển thẳng từng vùng sang khung mới. Đưa qua
    nan_phieu_bgd thì không được: các ô vuông không còn khớp với ô tròn nên lõi tưởng phiếu cong.
    """
    gray = _doc_xam(nguon, 1)
    phang = gray[LE_1_0:-LE_1_0, LE_1_0:-LE_1_0].copy()
    goc = [gray[y - 10:y + 10, x - 10:x + 10] for y in (LE_1_0, -LE_1_0) for x in (LE_1_0, -LE_1_0)]
    if phang.shape != (omr_engine.TARGET_H, omr_engine.TARGET_W) or any(np.median(o) >= 128 for o in goc):
        return doc_phieu(nguon).anh
    vung = {ten: phang[y1:y2, x1:x2].copy() for ten, (x1, y1, x2, y2) in _HOP_1_0.items()}
    for x1, y1, x2, y2 in _HOP_1_0.values():
        phang[y1:y2, x1:x2] = 245  # màu giấy sau khi khử bóng
    for ten, anh in vung.items():
        x1, y1, x2, y2 = can_phieu.LUOI[ten].hop()
        phang[y1:y2, x1:x2] = cv2.resize(anh, (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA)
    return phang


def _doc_xam(nguon, giam):
    du_lieu = np.fromfile(nguon, dtype=np.uint8)
    gray = cv2.imdecode(du_lieu, _CO_GIAI_NEN[giam]) if du_lieu.size else None
    if gray is None:
        raise AnhKhongDat("KHONG_DOC_DUOC")
    return gray


def ghi_phieu(dich, anh):
    ok, du_lieu = cv2.imencode(".jpg", anh, [cv2.IMWRITE_JPEG_QUALITY, 92])
    if not ok:
        raise AnhKhongDat("KHONG_DOC_DUOC")
    with open(dich, "wb") as f:
        f.write(du_lieu.tobytes())
