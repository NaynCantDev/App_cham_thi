"""Vẽ phiếu trả lời giả theo vị trí in đo trên phiếu thật và giả lập ảnh chụp điện thoại.

Ô tròn in trên phiếu thật không nằm giữa ô mà omr_engine đọc (Phần I thấp hơn khoảng 16 px),
nên phiếu giả cũng phải lệch y như vậy thì kiểm thử mới nói lên điều gì.

Không dùng ảnh phiếu thật trong kiểm thử vì phiếu thật có thông tin học sinh.
"""
import cv2
import numpy as np

import omr_engine as omr
from anh_chup import LE, MOC_GIUA_PHAI_Y, MOC_GIUA_TRAI_Y
from o_tron import LUOI

RONG, CAO = omr.TARGET_W + 2 * LE, omr.TARGET_H + 2 * LE
NHAN_P3 = ["-", ",", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]

SBD, MA_DE = "12345678", "0102"
P1 = list("DBCCBADCBACA")
P2 = list("DDDS" "DSDS" "DSSD" "SDDS")
P3 = ["1,5", "21", "8", "-3", "5", "100"]


def _luoi(anh, ten, to, co_so=False):
    luoi = LUOI[ten]
    for c, h, x, y in luoi.cac_o():
        tam = (int(round(LE + x)), int(round(LE + y)))
        cv2.circle(anh, tam, 15, 170, 1, cv2.LINE_AA)  # viền nhạt như phiếu thật đo được
        if co_so:  # vùng số báo danh và mã đề có số in trong ô và đường kẻ bảng
            cv2.putText(anh, str(h), (tam[0] - 7, tam[1] + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, 190, 1, cv2.LINE_AA)
            cv2.rectangle(anh, (tam[0] - 20, tam[1] - 29), (tam[0] + 20, tam[1] + 29), 170, 1)
        if (c, h) in to:
            cv2.circle(anh, tam, 15, 45, -1, cv2.LINE_AA)


def ve_phieu(sbd=SBD, ma_de=MA_DE, p1=P1, p2=P2, p3=P3):
    """Phiếu phẳng, rộng RONG x CAO, tâm ô góc cách mép giấy LE điểm ảnh."""
    anh = np.full((CAO, RONG), 250, np.uint8)

    def o_vuong(x, y, nua=20):
        cv2.rectangle(anh, (int(x - nua), int(y - nua)), (int(x + nua), int(y + nua)), 20, -1)

    trai, phai, tren, duoi = LE, LE + omr.TARGET_W - 1, LE, LE + omr.TARGET_H - 1
    for x, y in ((trai, tren), (phai, tren), (phai, duoi), (trai, duoi)):
        o_vuong(x, y)
    for y in MOC_GIUA_TRAI_Y:
        o_vuong(trai, LE + y)
    for y in MOC_GIUA_PHAI_Y:
        o_vuong(phai, LE + y)
    for i in range(10):  # các vạch nhỏ cạnh vùng SBD như trên phiếu thật
        y = LE + 255 + int((i + 0.5) * 58)
        cv2.rectangle(anh, (phai - 14, y - 6), (phai + 14, y + 6), 20, -1)

    _luoi(anh, "sbd", {(c, int(s)) for c, s in enumerate(sbd) if s.isdigit()}, co_so=True)
    _luoi(anh, "made", {(c, int(s)) for c, s in enumerate(ma_de) if s.isdigit()}, co_so=True)
    for i in range(4):
        _luoi(anh, f"p1_{i}", {("ABCD".index(d), h) for h, d in enumerate(p1[i * 10:i * 10 + 10]) if d})
        _luoi(anh, f"p2_{i}", {("DS".index(d), h) for h, d in enumerate(p2[i * 4:i * 4 + 4]) if d})
    for i in range(6):
        _luoi(anh, f"p3_{i}", {(c, NHAN_P3.index(k)) for c, k in enumerate(p3[i] if i < len(p3) else "")})
    return anh


def chup_gia(phieu, xoay=0, nen=40, bong=True, nghieng=0.05, rong=3000, cao=4000, nhieu=4):
    """Đặt phiếu lên mặt bàn độ sáng `nen`, chụp nghiêng, đổ bóng, rồi xoay ảnh `xoay` độ."""
    h, w = phieu.shape
    ty_le = min(rong * 0.88 / w, cao * 0.88 / h)
    dx, dy = (rong - w * ty_le) / 2, (cao - h * ty_le) / 2
    e = nghieng * w * ty_le
    dich = np.float32([
        [dx + e, dy + e * 0.4], [rong - dx - e * 0.5, dy],
        [rong - dx, cao - dy - e * 0.3], [dx, cao - dy],
    ])
    nguon = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    M = cv2.getPerspectiveTransform(nguon, dich)
    anh = cv2.warpPerspective(phieu, M, (rong, cao), flags=cv2.INTER_AREA,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=nen).astype(np.float32)
    if bong:
        gx = np.linspace(1.0, 0.55, rong, dtype=np.float32)
        gy = np.linspace(0.95, 0.75, cao, dtype=np.float32)[:, None]
        anh *= gx * gy
    if nhieu:
        anh += np.random.default_rng(1).normal(0, nhieu, anh.shape).astype(np.float32)
    anh = cv2.GaussianBlur(np.clip(anh, 0, 255).astype(np.uint8), (3, 3), 0)
    quay = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}
    return cv2.rotate(anh, quay[xoay]) if xoay else anh


def cong(phieu, z_mm, kieu, may_cach=300):
    """Phiếu phồng lên z_mm về phía máy ảnh đặt cách may_cach mm (phiếu thật: 2000 px ứng với 190 mm)."""
    h, w = phieu.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = np.clip((x - LE) / omr.TARGET_W, 0, 1), np.clip((y - LE) / omr.TARGET_H, 0, 1)
    cao = {
        "vong_ngang": np.sin(np.pi * u),
        "vong_doc": np.sin(np.pi * v),
        "gap_doi": 1 - np.abs(2 * v - 1),
        "nua_duoi": np.where(v > 0.5, np.sin(np.pi * (2 * v - 1)), 0),
        "goc": np.sin(np.pi * u) * np.sin(np.pi * v),
    }[kieu] * z_mm
    k = 1 - cao / may_cach
    return cv2.remap(phieu, (w / 2 + (x - w / 2) * k).astype(np.float32),
                     (h / 2 + (y - h / 2) * k).astype(np.float32), cv2.INTER_LINEAR, borderValue=250)


def tren_ban_van_go(phieu):
    """Ảnh chụp trên mặt bàn có vân và nhiều vật vuông đen nằm quanh tờ phiếu."""
    rng = np.random.default_rng(0)
    van = cv2.GaussianBlur(rng.normal(0, 60, (4000, 3000)).astype(np.float32), (0, 0), 6)
    ban = np.clip(van * 8 + 110, 0, 255).astype(np.uint8)
    for x, y, s in zip(rng.integers(0, 2900, 60), rng.integers(0, 3900, 60), rng.integers(25, 60, 60)):
        ban[y:y + s, x:x + s] = 10
    la_giay = chup_gia(np.full_like(phieu, 255), nen=0, bong=False, nhieu=0) > 128
    return np.where(la_giay, chup_gia(phieu), ban)


def ghi_anh(tep, anh):
    ok, du_lieu = cv2.imencode(tep.suffix, anh, [cv2.IMWRITE_JPEG_QUALITY, 92] if tep.suffix == ".jpg" else [])
    assert ok
    tep.write_bytes(du_lieu.tobytes())
    return str(tep)
