"""Căn các ô tròn in trên phiếu vào đúng giữa ô mà omr_engine đọc.

Nắn theo 4 góc chỉ đúng khi tờ giấy phẳng tuyệt đối. Giấy phồng 2 mm đã làm ô tròn xê dịch 7 px, đủ để
lõi đọc bỏ sót ô đã tô mà vẫn báo OK. Vì vậy ở đây ta tìm chính các ô tròn, đo chúng lệch bao nhiêu so
với vị trí in chuẩn, nắn lại từng vùng rồi đo lại lần nữa.
"""
from collections import namedtuple

import cv2
import numpy as np

from omr_engine import REGION_CONFIG


class Luoi(namedtuple("Luoi", "x0 px so_cot y0 py so_hang")):
    def cac_o(self):
        """(cột, hàng, x, y) của từng ô có in trên phiếu."""
        for c in range(self.so_cot):
            for h in range(self.so_hang):
                # Phần III có 12 hàng: dấu trừ chỉ in ở cột đầu, dấu phẩy chỉ ở hai cột giữa.
                if self.so_hang == 12 and ((h == 0 and c > 0) or (h == 1 and c not in (1, 2))):
                    continue
                yield c, h, self.x0 + c * self.px, self.y0 + h * self.py


# Tâm ô đo trên hai phiếu thật đã nắn về 2000x2800; hai phiếu lệch nhau không quá 2 px.
LUOI = {
    "sbd": Luoi(1411.0, 41.3, 8, 281.7, 58.2, 10), "made": Luoi(1783.0, 41.0, 4, 281.0, 58.2, 10),
    "p1_0": Luoi(154.7, 84.6, 4, 1028.9, 49.5, 10), "p1_1": Luoi(632.6, 85.0, 4, 1028.3, 49.6, 10),
    "p1_2": Luoi(1112.6, 85.0, 4, 1027.4, 49.6, 10), "p1_3": Luoi(1593.5, 85.2, 4, 1026.5, 49.6, 10),
    "p2_0": Luoi(155.9, 83.5, 2, 1724.8, 49.4, 4), "p2_1": Luoi(325.1, 85.0, 2, 1724.8, 49.3, 4),
    "p2_2": Luoi(631.6, 86.6, 2, 1724.8, 49.4, 4), "p2_3": Luoi(802.7, 85.4, 2, 1724.8, 49.4, 4),
    "p3_0": Luoi(145.7, 50.9, 4, 2098.1, 54.9, 12), "p3_1": Luoi(450.6, 51.0, 4, 2098.4, 54.9, 12),
    "p3_2": Luoi(756.3, 51.0, 4, 2098.7, 54.9, 12), "p3_3": Luoi(1062.5, 51.1, 4, 2098.8, 54.9, 12),
    "p3_4": Luoi(1369.1, 51.3, 4, 2098.7, 54.9, 12), "p3_5": Luoi(1676.6, 51.2, 4, 2098.3, 55.0, 12),
}
_HOP = {
    "sbd": REGION_CONFIG["sbd"], "made": REGION_CONFIG["made"],
    **{f"p1_{i}": h for i, h in enumerate(REGION_CONFIG["p1_cols"])},
    **{f"p2_{i}": h for i, h in enumerate(REGION_CONFIG["p2_boxes"])},
    **{f"p3_{i}": h for i, h in enumerate(REGION_CONFIG["p3_boxes"])},
}

TAM_DO = 22        # tìm ô trong khoảng lệch này; nửa khoảng cách hai hàng Phần I là 25 px
LECH_TOI_DA = 20   # lệch hơn thế thì có thể đã nhầm sang hàng bên cạnh
LECH_CHO_PHEP = 3  # sau khi nắn, và cũng là mức một ảnh scan được coi là phẳng
DO_KHOP_RO = 0.25  # phiếu thật đạt 0,42 đến 0,80; giấy trắng dưới 0,1
SO_LAN_NAN = 4

_THU = 2  # dò trên ảnh thu nhỏ một nửa cho nhanh
Khoi = namedtuple("Khoi", "ten o tam lech ro")  # một cụm vài hàng ô của một vùng


class PhieuCong(Exception):
    pass


def _chia_khoi():
    ra = []
    for ten, luoi in LUOI.items():
        so_khoi = {4: 1, 10: 2, 12: 3}[luoi.so_hang]
        for hang in np.array_split(np.arange(luoi.so_hang), so_khoi):
            ra.append((ten, [o for o in luoi.cac_o() if o[1] in hang]))
    return ra


_KHOI = _chia_khoi()


def _mau_o():
    """Hai mẫu (ảnh, vùng xét): vành tròn chưa tô (bỏ qua chữ số bên trong) và ô đã tô kín."""
    n = 9
    y, x = np.mgrid[-n:n + 1, -n:n + 1]
    r = np.hypot(x, y) * _THU
    return [(-np.exp(-((r - 14.7) / 1.9) ** 2), (r > 10) & (r < 18.5)), (np.where(r <= 15, -1.0, 0.0), r <= 18.5)]


def _do_khop(anh):
    """Bản đồ (thu nhỏ một nửa) cho biết mỗi điểm giống tâm một ô tròn đến đâu, từ -1 đến 1."""
    nho = cv2.resize(anh, None, fx=1 / _THU, fy=1 / _THU, interpolation=cv2.INTER_AREA).astype(np.float32)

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


def do_lech(anh, le):
    """Đo từng khối ô trên ảnh đã nắn (có lề `le`) lệch bao nhiêu so với vị trí in chuẩn."""
    ban_do = _do_khop(anh)
    b = TAM_DO // _THU
    ra = []
    for ten, o in _KHOI:
        xy = np.array([p[2:] for p in o])
        q = (xy + le + 0.5) / _THU - 0.5
        nguyen = np.rint(q).astype(int)
        cua = np.mean([ban_do[y - b - 1:y + b + 2, x - b - 1:x + b + 2] for x, y in nguyen], axis=0)
        trong = cua[1:-1, 1:-1]
        j, i = np.unravel_index(trong.argmax(), trong.shape)
        dinh = float(trong[j, i])
        le_ra = [_dinh_le(cua[j + 1, i:i + 3]), _dinh_le(cua[j:j + 3, i + 1])]
        lech = (np.array([i - b, j - b]) + le_ra - (q - nguyen).mean(axis=0)) * _THU
        ra.append(Khoi(ten, o, xy.mean(axis=0), lech, dinh >= DO_KHOP_RO))
    return ra


def phang(anh, le):
    """Mọi ô thấy rõ đều nằm đúng vị trí in chuẩn."""
    return all(np.abs(k.lech).max() <= LECH_CHO_PHEP for k in do_lech(anh, le) if k.ro)


def _dinh_le(ba):
    """Vị trí lẻ của đỉnh parabol qua ba điểm liền nhau."""
    a = ba[0] - 2 * ba[1] + ba[2]
    return float(np.clip((ba[0] - ba[2]) / (2 * a), -0.5, 0.5)) if a < 0 else 0.0


class _TamMong:
    """Phép biến dạng trơn (thin plate spline) đưa các điểm `tu` tới `den`."""

    def __init__(self, tu, den):
        self.tu = np.asarray(tu, float) / 1000
        n = len(self.tu)
        self.p = lambda d: np.hstack([np.ones((len(d), 1)), d])
        A = np.zeros((n + 3, n + 3))
        A[:n, :n] = self._nhan(self.tu) + 1e-4 * np.eye(n)  # mềm một chút để không uốn theo sai số đo
        A[:n, n:] = self.p(self.tu)
        A[n:, :n] = A[:n, n:].T
        doi = np.asarray(den, float) - np.asarray(tu, float)
        self.w = np.linalg.solve(A, np.vstack([doi, np.zeros((3, 2))]))

    def _nhan(self, d):
        r2 = ((d[:, None] - self.tu[None]) ** 2).sum(axis=2)
        return r2 * np.log(np.maximum(r2, 1e-12))

    def __call__(self, diem):
        d = np.asarray(diem, float) / 1000
        return np.asarray(diem, float) + np.hstack([self._nhan(d), self.p(d)]) @ self.w


def _lay_anh(gray, M_nguoc, bien_dang, rong, cao, le):
    """Lấy ảnh rong x cao: điểm (x, y) của khung chuẩn lấy từ M_nguoc(bien_dang(x, y)) của ảnh gốc."""
    w, h = rong // 20, cao // 20
    x, y = (np.arange(w) + 0.5) * rong / w - 0.5 - le, (np.arange(h) + 0.5) * cao / h - 0.5 - le
    luoi = np.stack(np.meshgrid(x, y), axis=-1).reshape(-1, 2)
    nguon = cv2.perspectiveTransform(bien_dang(luoi)[None], M_nguoc)[0].reshape(h, w, 2).astype(np.float32)
    nguon = cv2.resize(nguon, (rong, cao), interpolation=cv2.INTER_LINEAR)
    return cv2.remap(gray, nguon, None, cv2.INTER_LINEAR, borderValue=255)


def can_o(gray, M, neo_chuan, neo_anh, rong, cao, le, lam_sach):
    """Nắn ảnh gốc `gray` thành phiếu phẳng có mọi ô tròn nằm giữa ô của omr_engine.

    M: phép chiếu từ ảnh gốc sang khung chuẩn theo 4 góc. neo_chuan, neo_anh: vị trí chuẩn và vị trí
    thấy được (đã qua M) của các ô vuông. Trả (ảnh, tập tên vùng không thấy rõ ô tròn).
    """
    M_nguoc = np.linalg.inv(M)
    neo_chuan, neo_anh = np.asarray(neo_chuan, float), np.asarray(neo_anh, float)
    bien_dang = _TamMong(neo_chuan, neo_anh)
    for lan in range(SO_LAN_NAN):
        khoi = do_lech(lam_sach(_lay_anh(gray, M_nguoc, bien_dang, rong, cao, le)), le)
        ro = [k for k in khoi if k.ro]
        lech = max((np.abs(k.lech).max() for k in ro), default=0)
        if lech > LECH_TOI_DA or (lan == SO_LAN_NAN - 1 and lech > LECH_CHO_PHEP):
            raise PhieuCong
        if lech <= 1:
            break
        if ro:
            tam = np.array([k.tam for k in ro])
            that = bien_dang(tam + [k.lech for k in ro])
            bien_dang = _TamMong(np.vstack([neo_chuan, tam]), np.vstack([neo_anh, that]))

    # Lần cuối: đưa ô tròn từ vị trí in về giữa ô mà lõi đọc, chỗ chịu sai lệch tốt nhất.
    dich, nguon = [neo_chuan], [bien_dang(neo_chuan)]
    for ten, o in _KHOI:
        x1, y1, x2, y2 = _HOP[ten]
        rong_o, cao_o = (x2 - x1) / LUOI[ten].so_cot, (y2 - y1) / LUOI[ten].so_hang
        ria = [p for p in o if p[0] in (0, LUOI[ten].so_cot - 1) and p[1] in (o[0][1], o[-1][1], max(q[1] for q in o))]
        dich.append([(x1 + (c + 0.5) * rong_o, y1 + (h + 0.5) * cao_o) for c, h, _, _ in ria])
        nguon.append(bien_dang([p[2:] for p in ria]))
    can = _TamMong(np.vstack(dich), np.vstack(nguon))
    return lam_sach(_lay_anh(gray, M_nguoc, can, rong, cao, le)), {k.ten for k in khoi if not k.ro}
