"""Vẽ phiếu mẫu Bộ GD&ĐT giả (vị trí in đo trên phiếu thật) và giả lập ảnh chụp điện thoại.

Không dùng ảnh phiếu thật trong kiểm thử vì phiếu thật có thông tin học sinh.
"""
import cv2
import numpy as np

W, H = 2000, 2800
LE = 60
RONG, CAO = W + 2 * LE, H + 2 * LE
NHAN_P3 = ["-", ",", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]

# Tâm ô đầu, khoảng cách và số cột; tâm hàng đầu, khoảng cách và số hàng. Ghi lại ở đây, không lấy từ
# can_phieu, để sửa nhầm lưới trong lõi thì kiểm thử phải báo.
VUNG = {
    "sbd": (1411.0, 41.3, 8, 281.7, 58.2, 10), "made": (1783.0, 41.0, 4, 281.0, 58.2, 10),
    "p1_0": (154.7, 84.6, 4, 1028.9, 49.5, 10), "p1_1": (632.6, 85.0, 4, 1028.3, 49.6, 10),
    "p1_2": (1112.6, 85.0, 4, 1027.4, 49.6, 10), "p1_3": (1593.5, 85.2, 4, 1026.5, 49.6, 10),
    "p2_0": (155.9, 83.5, 2, 1724.8, 49.4, 4), "p2_1": (325.1, 85.0, 2, 1724.8, 49.3, 4),
    "p2_2": (631.6, 86.6, 2, 1724.8, 49.4, 4), "p2_3": (802.7, 85.4, 2, 1724.8, 49.4, 4),
    "p2_4": (1112.6, 85.2, 2, 1724.6, 49.4, 4), "p2_5": (1283.6, 85.0, 2, 1724.4, 49.4, 4),
    "p2_6": (1592.8, 85.8, 2, 1724.2, 49.4, 4), "p2_7": (1763.0, 86.7, 2, 1724.0, 49.4, 4),
    "p3_0": (145.7, 50.9, 4, 2098.1, 54.9, 12), "p3_1": (450.6, 51.0, 4, 2098.4, 54.9, 12),
    "p3_2": (756.3, 51.0, 4, 2098.7, 54.9, 12), "p3_3": (1062.5, 51.1, 4, 2098.8, 54.9, 12),
    "p3_4": (1369.1, 51.3, 4, 2098.7, 54.9, 12), "p3_5": (1676.6, 51.2, 4, 2098.3, 55.0, 12),
}

SBD, MA_DE = "12345678", "0102"
P1 = list("DBCCBADCBACA")
P2 = list("DDDS" "DSDS" "DSSD" "SDDS")
P3 = ["1,5", "21", "8", "-3", "5", "100"]
P1_40 = list("ABCDDCBAAB" "CDABBADCCA" "DBACBDACDB" "BCADACBDDA")
P2_8 = P2 + list("SSSS" "DDDD" "SDSD" "DSSS")


def tam(vung, cot, hang):
    x0, px, _, y0, py, _ = VUNG[vung]
    return LE + x0 + cot * px, LE + y0 + hang * py


def cham_to(anh, vung, cot, hang, ban_kinh=15, dam=60):
    x, y = tam(vung, cot, hang)
    cv2.circle(anh, (int(round(x)), int(round(y))), ban_kinh, dam, -1, cv2.LINE_AA)


def _ve_vung(anh, vung, to, dam):
    _, _, so_cot, _, _, so_hang = VUNG[vung]
    for c in range(so_cot):
        for h in range(so_hang):
            if so_hang == 12 and ((h == 0 and c > 0) or (h == 1 and c not in (1, 2))):
                continue
            x, y = (int(round(v)) for v in tam(vung, c, h))
            cv2.circle(anh, (x, y), 15, 170, 1, cv2.LINE_AA)
            if vung in ("sbd", "made"):
                cv2.putText(anh, str(h), (x - 7, y + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, 190, 1, cv2.LINE_AA)
                cv2.rectangle(anh, (x - 20, y - 29), (x + 20, y + 29), 170, 1)
    for c, h in to:
        cham_to(anh, vung, c, h, dam=dam)


def ve_phieu(sbd=SBD, ma_de=MA_DE, p1=P1, p2=P2, p3=P3, dam=60):
    """Phiếu phẳng RONG x CAO, tâm ô góc cách mép giấy LE điểm ảnh."""
    anh = np.full((CAO, RONG), 250, np.uint8)

    def o_vuong(x, y, nua=20):
        cv2.rectangle(anh, (x - nua, y - nua), (x + nua, y + nua), 20, -1)

    trai, phai = LE, LE + W - 1
    for y in (0, 906, 1547, 1957, H - 1):
        o_vuong(trai, LE + y)
    for y in (0, 902, 1544, 1955, H - 1):
        o_vuong(phai, LE + y)
    for i in range(10):  # các vạch nhỏ cạnh vùng SBD
        y = LE + 255 + int((i + 0.5) * 58)
        cv2.rectangle(anh, (phai - 14, y - 6), (phai + 14, y + 6), 20, -1)
    for x in (103, 277, 460, 577, 755, 940, 1057, 1235, 1420, 1537, 1715, 1900):  # đường kẻ khung Phần II
        cv2.line(anh, (LE + x, LE + 1640), (LE + x, LE + 1900), 120, 3)

    _ve_vung(anh, "sbd", {(c, int(s)) for c, s in enumerate(sbd) if s.isdigit()}, dam)
    _ve_vung(anh, "made", {(c, int(s)) for c, s in enumerate(ma_de) if s.isdigit()}, dam)
    for i in range(4):
        cau = p1[i * 10:i * 10 + 10]
        _ve_vung(anh, f"p1_{i}", {("ABCD".index(d), h) for h, d in enumerate(cau) if d.strip()}, dam)
    for i in range(8):
        cau = p2[i * 4:i * 4 + 4]
        _ve_vung(anh, f"p2_{i}", {("DS".index(d), h) for h, d in enumerate(cau) if d.strip()}, dam)
    for i in range(6):
        s = p3[i] if i < len(p3) else ""
        _ve_vung(anh, f"p3_{i}", {(c, NHAN_P3.index(k)) for c, k in enumerate(s) if k != " "}, dam)
    return anh


def chup_gia(phieu, xoay=0, nen=40, bong=True, nghieng=0.05, rong=2250, cao=3000, nhieu=4):
    """Đặt phiếu lên mặt bàn độ sáng `nen`, chụp nghiêng, đổ bóng, rồi xoay ảnh `xoay` độ."""
    h, w = phieu.shape
    ty_le = min(rong * 0.88 / w, cao * 0.88 / h)
    dx, dy = (rong - w * ty_le) / 2, (cao - h * ty_le) / 2
    e = nghieng * w * ty_le
    nguon = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dich = np.float32([[dx + e, dy + e * 0.4], [rong - dx - e * 0.5, dy],
                       [rong - dx, cao - dy - e * 0.3], [dx, cao - dy]])
    M = cv2.getPerspectiveTransform(nguon, dich)
    anh = cv2.warpPerspective(phieu, M, (rong, cao), flags=cv2.INTER_AREA,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=nen).astype(np.float32)
    if bong:
        anh *= np.linspace(1.0, 0.55, rong, dtype=np.float32) * np.linspace(0.95, 0.75, cao, dtype=np.float32)[:, None]
    if nhieu:
        anh += np.random.default_rng(1).normal(0, nhieu, anh.shape).astype(np.float32)
    anh = cv2.GaussianBlur(np.clip(anh, 0, 255).astype(np.uint8), (3, 3), 0)
    quay = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}
    return cv2.rotate(anh, quay[xoay]) if xoay else anh


def cong(phieu, z_mm, kieu, may_cach=300):
    """Phiếu phồng lên z_mm về phía máy ảnh đặt cách may_cach mm (2000 px ứng với 190 mm)."""
    h, w = phieu.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = np.clip((x - LE) / W, 0, 1), np.clip((y - LE) / H, 0, 1)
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
    van = cv2.GaussianBlur(rng.normal(0, 60, (3000, 2250)).astype(np.float32), (0, 0), 6)
    ban = np.clip(van * 8 + 110, 0, 255).astype(np.uint8)
    for x, y, s in zip(rng.integers(0, 2170, 60), rng.integers(0, 2920, 60), rng.integers(20, 45, 60)):
        ban[y:y + s, x:x + s] = 10
    la_giay = chup_gia(np.full_like(phieu, 255), nen=0, bong=False, nhieu=0) > 128
    return np.where(la_giay, chup_gia(phieu), ban)


def ghi_anh(tep, anh):
    ok, du_lieu = cv2.imencode(tep.suffix, anh, [cv2.IMWRITE_JPEG_QUALITY, 92] if tep.suffix == ".jpg" else [])
    assert ok
    tep.write_bytes(du_lieu.tobytes())
    return str(tep)
