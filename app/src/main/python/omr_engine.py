"""
Lõi nhận dạng dấu quang học (OMR) cho 3 mẫu phiếu: Bộ GD&ĐT 2025 (bgd_2025), QM 2025 - A4 (qm25), TNMaker 2025
(tnmaker_2025).

- bgd_2025 (v23): can_phieu.py nắn phiếu theo chính các ô tròn in sẵn và khử bóng, nên đọc được cả ảnh scan lẫn ảnh
  chụp nghiêng, giấy hơi cong. Tọa độ ô lấy từ can_phieu.LUOI. Chỗ nào chưa chắc thì báo CẦN KIỂM TRA.
- qm25, tnmaker_2025: nắn theo 4 góc rồi đọc theo tọa độ cố định trong TEMPLATE_PROFILES.
- Cả ba đều tách đen trắng bằng Otsu rồi đo tỷ lệ điểm đen trong lõi từng ô.

Câu nào có dấu hiệu tô sai quy định (tô 2 ô, tô chưa kín, tẩy chưa sạch...) thì để trống, tức là chưa chấm, và ghi
vào GhiChu, Highlights để giáo viên quyết định.
"""
import os
import re
from collections import namedtuple

import cv2
import numpy as np

import can_phieu

TARGET_W = 2000
TARGET_H = 2800

DEFAULT_P2_SCORE_MAP = {0: 0.0, 1: 0.1, 2: 0.25, 3: 0.5, 4: 1.0}

TEMPLATE_PROFILES = {
    "bgd_2025": {
        "name": "Bộ GD&ĐT 2025 (40 P1 - 8 P2 - 6 P3)",
        "sbd_digits": 8,
        "made_digits": 4,
        "max_p1": 40,
        "max_p2": 8,
        "max_p3": 6,
        "p1_rows_per_col": 10,
        "preview_crop": (1310, 70, 1980, 900),
        "p3_crop": (80, 1980, 1920, 2760),
        "sbd": can_phieu.LUOI["sbd"].hop(),
        "made": can_phieu.LUOI["made"].hop(),
        "p1_cols": [can_phieu.LUOI[f"p1_{i}"].hop() for i in range(4)],
        "p2_boxes": [can_phieu.LUOI[f"p2_{i}"].hop() for i in range(8)],
        "p3_boxes": [can_phieu.LUOI[f"p3_{i}"].hop() for i in range(6)],
    },
    "qm25": {
        "name": "QM 2025 - A4 (40 P1 - 8 P2 - 6 P3)",
        "sbd_digits": 6,
        "made_digits": 3,
        "max_p1": 40,
        "max_p2": 8,
        "max_p3": 6,
        "p1_rows_per_col": 10,
        "preview_crop": (1320, 60, 1995, 880),
        "p3_crop": (60, 2000, 1990, 2760),
        "sbd": (1491, 219, 1734, 784),
        "made": (1824, 221, 1948, 779),
        "p1_cols": [
            (62, 973, 486, 1469),
            (558, 973, 988, 1469),
            (1066, 973, 1488, 1469),
            (1565, 973, 1983, 1468),
        ],
        "p2_boxes": [
            (64, 1704, 271, 1898),
            (273, 1704, 482, 1898),
            (571, 1704, 778, 1898),
            (777, 1704, 985, 1898),
            (1080, 1704, 1288, 1898),
            (1288, 1704, 1496, 1898),
            (1588, 1704, 1796, 1898),
            (1796, 1704, 2000, 1898),
        ],
        "p3_boxes": [
            (93, 2140, 286, 2725),
            (427, 2140, 626, 2725),
            (763, 2140, 958, 2725),
            (1087, 2140, 1291, 2725),
            (1429, 2140, 1622, 2725),
            (1757, 2140, 1954, 2726),
        ],
    },
    "tnmaker_2025": {
        "name": "TNMaker 2025 (40 P1 - 8 P2 - 6 P3)",
        "sbd_digits": 8,
        "made_digits": 4,
        "max_p1": 40,
        "max_p2": 8,
        "max_p3": 6,
        "p1_rows_per_col": 10,
        "preview_crop": (1310, 40, 1995, 850),
        "p3_crop": (80, 1960, 1930, 2720),
        "sbd": (1375, 180, 1725, 770),
        "made": (1790, 180, 1965, 770),
        "p1_cols": [
            (128, 1012, 506, 1478),
            (600, 1013, 978, 1479),
            (1068, 1014, 1446, 1480),
            (1542, 1015, 1916, 1481),
        ],
        "p2_boxes": [
            (131, 1681, 315, 1869),
            (321, 1681, 507, 1869),
            (604, 1681, 787, 1869),
            (791, 1681, 975, 1869),
            (1072, 1682, 1255, 1870),
            (1262, 1682, 1445, 1870),
            (1543, 1683, 1728, 1871),
            (1731, 1683, 1916, 1871),
        ],
        "p3_boxes": [
            (122, 2089, 392, 2660),
            (423, 2089, 692, 2660),
            (723, 2090, 993, 2660),
            (1024, 2090, 1294, 2660),
            (1326, 2091, 1595, 2659),
            (1627, 2091, 1897, 2660),
        ],
    },
}

REGION_CONFIG = TEMPLATE_PROFILES["bgd_2025"]


def order_points(pts):
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect


def find_corner_markers(gray):
    h, w = gray.shape
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    _, thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    candidates = []
    min_area = (w * h) * 0.0001
    max_area = (w * h) * 0.015

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if min_area < area < max_area:
            x, y, bw, bh = cv2.boundingRect(cnt)
            aspect = bw / float(bh) if bh > 0 else 0
            if 0.65 <= aspect <= 1.45:
                fill_ratio = area / float(bw * bh)
                if fill_ratio > 0.62:
                    cx, cy = x + bw / 2.0, y + bh / 2.0
                    candidates.append((cx, cy, area))

    if len(candidates) < 4:
        return None

    tl = [p for p in candidates if p[0] < w * 0.18 and p[1] < h * 0.15]
    tr = [p for p in candidates if p[0] > w * 0.82 and p[1] < h * 0.15]
    br = [p for p in candidates if p[0] > w * 0.82 and p[1] > h * 0.85]
    bl = [p for p in candidates if p[0] < w * 0.18 and p[1] > h * 0.85]

    if not (tl and tr and br and bl):
        return None

    p_tl = min(tl, key=lambda p: p[0]**2 + p[1]**2)[:2]
    p_tr = min(tr, key=lambda p: (w - p[0])**2 + p[1]**2)[:2]
    p_br = min(br, key=lambda p: (w - p[0])**2 + (h - p[1])**2)[:2]
    p_bl = min(bl, key=lambda p: p[0]**2 + (h - p[1])**2)[:2]

    return np.array([p_tl, p_tr, p_br, p_bl], dtype="float32")


def _doc_anh_xam(img_path):
    data = np.fromfile(img_path, dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Không thể đọc file ảnh: {img_path}")

    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def align_image(img_path):
    return _nan_4_goc(_doc_anh_xam(img_path))


def _nan_4_goc(gray):
    corners = find_corner_markers(gray)

    if corners is not None:
        rect = order_points(corners)
        dst = np.array([
            [0, 0],
            [TARGET_W - 1, 0],
            [TARGET_W - 1, TARGET_H - 1],
            [0, TARGET_H - 1],
        ], dtype="float32")
        M = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(gray, M, (TARGET_W, TARGET_H))
        aligned = True
    else:
        warped = cv2.resize(gray, (TARGET_W, TARGET_H))
        aligned = False

    return warped, aligned


# anh: ảnh 2000x2800. canh_bao, o_mo, o_khuat: như can_phieu.KetQua.
PhieuBgd = namedtuple("PhieuBgd", "anh canh_bao o_mo o_khuat da_khu_bong")


def nan_phieu_bgd(gray):
    goc = find_corner_markers(gray)
    kq = can_phieu.nan_phieu(gray, None if goc is None else order_points(goc))
    if kq.anh is None:
        return PhieuBgd(_nan_4_goc(gray)[0], *kq[1:], False)
    return PhieuBgd(*kq, True)


def _nan_theo_mau(img_path, template_id):
    """Ảnh 2000x2800 cùng khung tọa độ với TEMPLATE_PROFILES[template_id], để xem lại."""
    if template_id == "bgd_2025":
        return nan_phieu_bgd(_doc_anh_xam(img_path)).anh
    return align_image(img_path)[0]


def save_debug_grid(img_path, out_path="debug_grid.jpg", template_id="qm25", sbd_digits=None, made_digits=None):
    """Xuất ảnh có vẽ sẵn khung lưới nhận diện (SBD, Mã đề, P1, P2, P3) để kiểm tra độ lệch tọa độ."""
    profile = TEMPLATE_PROFILES.get(template_id, TEMPLATE_PROFILES["bgd_2025"])
    if template_id == "bgd_2025":
        phieu = nan_phieu_bgd(_doc_anh_xam(img_path))
        warped, aligned = phieu.anh, not phieu.canh_bao
    else:
        warped, aligned = align_image(img_path)
    vis = cv2.cvtColor(warped, cv2.COLOR_GRAY2BGR)

    sbd_n = int(sbd_digits) if sbd_digits in (6, 8) else int(profile["sbd_digits"])
    made_n = int(made_digits) if made_digits in (3, 4) else int(profile["made_digits"])

    sbd_box = profile["sbd"]
    made_box = profile["made"]
    p1_cols = profile["p1_cols"]
    p2_boxes = profile["p2_boxes"]
    p3_boxes = profile["p3_boxes"]

    def draw_grid(box, n_cols, n_rows, color=(0, 0, 255), pad_ratio=0.28):
        x1, y1, x2, y2 = box
        cv2.rectangle(vis, (x1, y1), (x2, y2), (255, 0, 0), 2)
        cw = (x2 - x1) / float(n_cols)
        ch = (y2 - y1) / float(n_rows)
        for c in range(n_cols):
            for r in range(n_rows):
                sx = int(x1 + (c + pad_ratio) * cw)
                ex = int(x1 + (c + 1.0 - pad_ratio) * cw)
                sy = int(y1 + (r + pad_ratio) * ch)
                ey = int(y1 + (r + 1.0 - pad_ratio) * ch)
                cv2.rectangle(vis, (sx, sy), (ex, ey), color, 2)

    draw_grid(sbd_box, sbd_n, 10, (0, 0, 255), pad_ratio=0.28)
    draw_grid(made_box, made_n, 10, (0, 128, 255), pad_ratio=0.28)
    for col in p1_cols:
        draw_grid(col, 4, profile["p1_rows_per_col"], (0, 200, 0), pad_ratio=0.18)
    for box in p2_boxes:
        draw_grid(box, 2, 4, (255, 0, 255), pad_ratio=0.18)
    for box in p3_boxes:
        draw_grid(box, 4, 12, (255, 128, 0), pad_ratio=0.28)

    cv2.imwrite(out_path, vis)
    return aligned


def preprocess_for_omr(warped, bw_mode=False):
    if bw_mode:
        bg = cv2.GaussianBlur(warped, (51, 51), 0)
        norm = cv2.divide(warped, bg, scale=255)
        binary_inv = cv2.adaptiveThreshold(
            norm, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 31, 12
        )
        kernel = np.ones((2, 2), np.uint8)
        binary_inv = cv2.morphologyEx(binary_inv, cv2.MORPH_OPEN, kernel)
    else:
        blur = cv2.GaussianBlur(warped, (3, 3), 0)
        _, binary_inv = cv2.threshold(
            blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
        )
    return binary_inv


def _fit_preview(crop, max_width=520, max_height=360):
    h, w = crop.shape[:2]
    scale = min(max_width / float(w), max_height / float(h))
    return cv2.resize(crop, (max(1, int(w * scale)), max(1, int(h * scale))))


def crop_header_preview(img_path, max_width=520, max_height=360, template_id="bgd_2025"):
    """Phóng to toàn bộ cụm SBD & Mã đề (gồm cả phần chữ viết tay phía trên và đủ 0..9 phía dưới)."""
    profile = TEMPLATE_PROFILES.get(template_id, TEMPLATE_PROFILES["bgd_2025"])
    x1, y1, x2, y2 = profile.get("preview_crop", (1310, 70, 1980, 900))
    warped = _nan_theo_mau(img_path, template_id)
    crop = warped[y1:y2, x1:x2]
    return _fit_preview(crop, max_width=max_width, max_height=max_height)


def crop_p3_preview(img_path, max_width=640, max_height=360, template_id="bgd_2025", highlights=None):
    """Phóng to toàn bộ khu vực Phần III (Câu 1..6) để soi kỹ chữ viết tay & đáp án tô."""
    profile = TEMPLATE_PROFILES.get(template_id, TEMPLATE_PROFILES["bgd_2025"])
    x1, y1, x2, y2 = profile.get("p3_crop", (80, 1960, 1930, 2760))
    warped = _nan_theo_mau(img_path, template_id)
    vis = cv2.cvtColor(warped, cv2.COLOR_GRAY2BGR)
    if highlights:
        for item in highlights:
            part, idx = item[0], item[1]
            if part == "P3" and idx < len(profile["p3_boxes"]):
                bx1, by1, bx2, by2 = profile["p3_boxes"][idx]
                cv2.rectangle(vis, (bx1, by1), (bx2, by2), (255, 0, 255), 5)
    crop = vis[y1:y2, x1:x2]
    resized = _fit_preview(crop, max_width=max_width, max_height=max_height)
    return cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)


def render_review_sheet(img_path, template_id="tnmaker_2025", max_width=820, highlights=None):
    """Xuất ảnh toàn cảnh phiếu có khoanh khung đỏ/cam/tím tại các vùng nghi tô mờ hoặc tẩy bẩn."""
    profile = TEMPLATE_PROFILES.get(template_id, TEMPLATE_PROFILES["bgd_2025"])
    warped = _nan_theo_mau(img_path, template_id)
    vis = cv2.cvtColor(warped, cv2.COLOR_GRAY2BGR)

    if highlights:
        for item in highlights:
            part, idx = item[0], item[1]
            if part == "SBD":
                x1, y1, x2, y2 = profile["sbd"]
                cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 0, 255), 5)
            elif part == "MADE":
                x1, y1, x2, y2 = profile["made"]
                cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 0, 255), 5)
            elif part == "P1":
                rpc = profile["p1_rows_per_col"]
                col_i = idx // rpc
                row_i = idx % rpc
                if col_i < len(profile["p1_cols"]):
                    x1, y1, x2, y2 = profile["p1_cols"][col_i]
                    ch = (y2 - y1) / float(rpc)
                    ry1, ry2 = int(y1 + row_i * ch), int(y1 + (row_i + 1) * ch)
                    cv2.rectangle(vis, (x1, ry1), (x2, ry2), (0, 0, 255), 5)
            elif part == "P2":
                q_i = idx // 4
                r_i = idx % 4
                if q_i < len(profile["p2_boxes"]):
                    x1, y1, x2, y2 = profile["p2_boxes"][q_i]
                    ch = (y2 - y1) / 4.0
                    ry1, ry2 = int(y1 + r_i * ch), int(y1 + (r_i + 1) * ch)
                    cv2.rectangle(vis, (x1, ry1), (x2, ry2), (0, 140, 255), 5)
            elif part == "P3":
                if idx < len(profile["p3_boxes"]):
                    x1, y1, x2, y2 = profile["p3_boxes"][idx]
                    cv2.rectangle(vis, (x1, y1), (x2, y2), (255, 0, 255), 5)

    resized = _fit_preview(vis, max_width=max_width, max_height=420)
    return cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)


def _circular_fill_ratio(roi, sy, ey, sx, ex, radius_scale=0.80):
    """Đo tỷ lệ điểm trắng bên trong mặt nạ hình tròn để loại bỏ viền vòng tròn in sẵn ở 4 góc ô."""
    cell = roi[sy:ey, sx:ex]
    ch, cw = cell.shape
    if ch <= 2 or cw <= 2:
        return 0.0
    mask = np.zeros((ch, cw), dtype=np.uint8)
    cx, cy = cw // 2, ch // 2
    r = max(1, int(min(cx, cy) * radius_scale))
    cv2.circle(mask, (cx, cy), r, 255, -1)
    total = cv2.countNonZero(mask)
    if total == 0:
        return 0.0
    filled = cv2.countNonZero(cv2.bitwise_and(cell, cell, mask=mask))
    return filled / float(total)


def _circular_darkness_score(gray_roi, sy, ey, sx, ex, radius_scale=0.72):
    """
    Đo độ tối trung bình trên ảnh xám (Grayscale Intensity) bên trong lõi tròn:
    score = (255 - mean(pixels)) / 255.0  (giá trị trong [0.0, 1.0]).
    Chỉ dùng riêng cho bgd_2025 để không bị Otsu cắt mất nét bút chì nhạt.
    """
    cell = gray_roi[sy:ey, sx:ex]
    ch, cw = cell.shape
    if ch <= 2 or cw <= 2:
        return 0.0
    mask = np.zeros((ch, cw), dtype=np.uint8)
    cx, cy = cw // 2, ch // 2
    r = max(1, int(min(cx, cy) * radius_scale))
    cv2.circle(mask, (cx, cy), r, 255, -1)
    mean_val = cv2.mean(cell, mask=mask)[0]
    return max(0.0, min(1.0, (255.0 - mean_val) / 255.0))


def read_column_digits_gray(warped_gray, box, num_cols, num_rows, labels,
                            return_flags=False):
    """
    Đọc cột chữ số (SBD, Mã đề, P3) cho bgd_2025 bằng độ tối trung bình trên ảnh xám
    kết hợp phân loại tương đối theo cột.
    """
    x1, y1, x2, y2 = box
    roi = warped_gray[y1:y2, x1:x2]
    rh, rw = roi.shape
    cell_h = rh / float(num_rows)
    cell_w = rw / float(num_cols)

    chars = []
    flags = []

    for c in range(num_cols):
        scores = []
        for r in range(num_rows):
            sy = int((r + 0.18) * cell_h)
            ey = int((r + 0.82) * cell_h)
            sx = int((c + 0.18) * cell_w)
            ex = int((c + 0.82) * cell_w)
            scores.append(_circular_darkness_score(roi, sy, ey, sx, ex, radius_scale=0.68))

        baseline = float(np.median(scores))
        order = np.argsort(scores)[::-1]
        best_r = int(order[0])
        best_val = scores[best_r]
        second_val = scores[int(order[1])] if len(order) > 1 else 0.0
        contrast = best_val - baseline
        gap = best_val - second_val

        # Chốt chắc chắn: tối hơn hẳn nền và tách biệt rõ ô thứ 2
        if contrast >= 0.085 and gap >= 0.045:
            chars.append(labels[best_r])
        # Tô nhạt nhưng vẫn vượt trội hẳn nền và ô thứ 2
        elif contrast >= 0.055 and gap >= 0.035:
            chars.append(labels[best_r])
            flags.append(f"cột {c+1} tô nhạt (Δ:{contrast:.2f})")
        # Nghi tô 2 ô hoặc tẩy bẩn
        elif contrast >= 0.065 and (second_val - baseline) >= 0.050 and gap < 0.035:
            chars.append("")
            flags.append(f"cột {c+1} nghi tô 2 ô/tẩy ({best_val:.2f}/{second_val:.2f})")
        else:
            chars.append("")

    if return_flags:
        return chars, flags
    return chars


def read_bubble_rows_gray(warped_gray, box, num_rows, num_cols, labels,
                          full_rows=10, return_flags=False):
    """
    Đọc hàng trắc nghiệm (P1, P2) cho bgd_2025 bằng độ tối trung bình trên ảnh xám
    kết hợp phân loại tương đối theo hàng (Relative Thresholding):
    - Không dùng ngưỡng cứng Otsu -> tránh hoàn toàn báo giả "tô mờ (0.07-0.08)".
    - So sánh trực tiếp độ tối ô cao nhất (best) với nền trung vị (baseline) và ô thứ 2 (second).
    """
    x1, y1, x2, y2 = box
    roi = warped_gray[y1:y2, x1:x2]
    rh, rw = roi.shape
    cell_h = rh / float(full_rows)
    cell_w = rw / float(num_cols)

    results = []
    flags = []
    for r in range(num_rows):
        scores = []
        for c in range(num_cols):
            sy = int((r + 0.18) * cell_h)
            ey = int((r + 0.82) * cell_h)
            sx = int((c + 0.18) * cell_w)
            ex = int((c + 0.82) * cell_w)
            scores.append(_circular_darkness_score(roi, sy, ey, sx, ex, radius_scale=0.72))

        baseline = float(np.median(scores))
        order = np.argsort(scores)[::-1]
        best_idx = int(order[0])
        best_val = scores[best_idx]
        second_idx = int(order[1]) if len(order) > 1 else 0
        second_val = scores[second_idx] if len(order) > 1 else 0.0
        contrast = best_val - baseline
        gap = best_val - second_val

        # Với câu Đúng/Sai (2 cột), median = (best + second)/2 -> dùng min làm nền ô trống
        if num_cols == 2:
            empty_bg = float(np.min(scores))
            contrast = best_val - empty_bg
            gap = contrast

            if best_val >= 0.18 and second_val >= 0.18 and abs(best_val - second_val) < 0.045:
                results.append(labels[best_idx])
                flags.append((r, f"nghi tô 2 ô/tẩy ({labels[best_idx]}:{best_val:.2f}/{labels[second_idx]}:{second_val:.2f})"))
            elif contrast >= 0.055:
                results.append(labels[best_idx])
            elif contrast >= 0.038:
                results.append(labels[best_idx])
                flags.append((r, f"tô mờ ({labels[best_idx]}:{best_val:.2f})"))
            else:
                results.append("")
        else:
            # Câu 4 lựa chọn A/B/C/D: dùng so sánh tương đối theo hàng
            if contrast >= 0.075 and (second_val - baseline) >= 0.055 and gap < 0.032:
                results.append(labels[best_idx])
                flags.append((r, f"nghi tô 2 ô/tẩy ({labels[best_idx]}:{best_val:.2f}/{labels[second_idx]}:{second_val:.2f})"))
            elif contrast >= 0.060 and gap >= 0.032:
                results.append(labels[best_idx])
            elif contrast >= 0.038 and gap >= 0.025:
                results.append(labels[best_idx])
                flags.append((r, f"tô mờ ({labels[best_idx]}:{best_val:.2f})"))
            else:
                results.append("")

    if return_flags:
        return results, flags
    return results


def read_column_digits(binary_inv, box, num_cols, num_rows, labels,
                       fill_thresh=0.24, min_margin=0.05, low_thresh=0.14,
                       return_flags=False):
    """Đọc cột chữ số (SBD, Mã đề, P3) bằng mặt nạ lõi tròn + trừ nền trung vị (giữ nguyên cho TNMaker/QM25)."""
    x1, y1, x2, y2 = box
    roi = binary_inv[y1:y2, x1:x2]
    rh, rw = roi.shape
    cell_h = rh / float(num_rows)
    cell_w = rw / float(num_cols)

    chars = []
    flags = []

    for c in range(num_cols):
        ratios = []
        for r in range(num_rows):
            sy = int((r + 0.18) * cell_h)
            ey = int((r + 0.82) * cell_h)
            sx = int((c + 0.18) * cell_w)
            ex = int((c + 0.82) * cell_w)
            val = _circular_fill_ratio(roi, sy, ey, sx, ex, radius_scale=0.78)
            ratios.append(val)

        baseline = float(np.median(ratios))
        order = np.argsort(ratios)[::-1]
        best_r = int(order[0])
        best_val = ratios[best_r]
        second_val = ratios[int(order[1])] if len(order) > 1 else 0.0
        margin = best_val - second_val
        delta_from_base = best_val - baseline

        if best_val >= fill_thresh and delta_from_base >= 0.10 and margin >= min_margin:
            chars.append(labels[best_r])
        elif best_val >= low_thresh and delta_from_base >= 0.09 and margin >= max(0.06, min_margin * 0.85):
            chars.append(labels[best_r])
            flags.append(f"cột {c+1} tô nhạt ({best_val:.2f})")
        elif best_val >= low_thresh and delta_from_base >= 0.10 and (second_val - baseline) >= 0.08 and margin < max(0.06, min_margin * 0.85):
            chars.append("")
            flags.append(f"cột {c+1} nghi tô 2 ô/tẩy ({best_val:.2f}/{second_val:.2f})")
        else:
            chars.append("")

    if return_flags:
        return chars, flags
    return chars


def read_bubble_rows(binary_inv, box, num_rows, num_cols, labels,
                     min_fill=0.08, min_margin=0.04, full_rows=10, return_flags=False):
    """Đọc hàng trắc nghiệm (P1, P2) có trừ nền trung vị + phát hiện tô mờ/tẩy chưa hết (giữ nguyên cho TNMaker/QM25)."""
    x1, y1, x2, y2 = box
    roi = binary_inv[y1:y2, x1:x2]
    rh, rw = roi.shape
    cell_h = rh / float(full_rows)
    cell_w = rw / float(num_cols)

    results = []
    flags = []
    for r in range(num_rows):
        ratios = []
        for c in range(num_cols):
            sy = int((r + 0.18) * cell_h)
            ey = int((r + 0.82) * cell_h)
            sx = int((c + 0.18) * cell_w)
            ex = int((c + 0.82) * cell_w)
            val = _circular_fill_ratio(roi, sy, ey, sx, ex, radius_scale=0.80)
            ratios.append(val)

        baseline = float(np.median(ratios))
        order = np.argsort(ratios)[::-1]
        best_idx = int(order[0])
        best_val = ratios[best_idx]
        second_idx = int(order[1]) if len(order) > 1 else 0
        second_val = ratios[second_idx] if len(order) > 1 else 0.0
        margin = best_val - second_val

        if best_val >= min_fill and second_val >= min_fill * 0.85 and margin < min_margin:
            results.append(labels[best_idx])
            flags.append((r, f"nghi tô 2 ô/tẩy ({labels[best_idx]}:{best_val:.2f}/{labels[second_idx]}:{second_val:.2f})"))
        elif best_val >= min_fill * 0.72 and best_val < min_fill and (best_val - baseline) >= min_margin * 0.7:
            results.append(labels[best_idx])
            flags.append((r, f"tô mờ ({labels[best_idx]}:{best_val:.2f})"))
        elif best_val >= min_fill and (best_val - baseline) >= min_margin and margin >= min_margin:
            results.append(labels[best_idx])
        else:
            results.append("")

    if return_flags:
        return results, flags
    return results


# Ngưỡng của mẫu Bộ, dùng được vì ô đã căn đúng tâm. "Tỷ lệ" là phần lõi ô bị tô đen, "độ xám" là mức tối hơn
# ô trống cùng nhóm. Đo trên hai phiếu thật: ô tô kín có tỷ lệ từ 0,83, độ xám từ 0,27; ô trống là 0 và dưới 0,05.
BGD_CO_DAU = 0.08         # tỷ lệ từ mức này là ô có dấu
BGD_CO_DAU_CO_SO = 0.16   # SBD, mã đề có chữ số in sẵn trong ô: trừ nền rồi ô trống vẫn tới 0,12
BGD_XAM_CO_DAU = 0.15     # hoặc xám từ mức này, dù Otsu coi là trắng; vết tẩy sạch chỉ khoảng 0,1
BGD_XAM_NGHI = 0.10       # cả nhóm không có dấu nhưng một ô xám từ mức này thì báo tô quá nhạt
BGD_TO_KIN = 0.50         # tỷ lệ dưới mức này là tô chưa kín: chấm nhỏ, dấu tích, nửa ô
BGD_NHAT_HON_HAN = 0.50   # xám chưa tới từng này lần mức thường thấy trên phiếu (phiếu thật từ 0,61): có thể là vết tẩy

_Nhom = namedtuple("_Nhom", "to xam nhan khuat co_dau")  # các ô mà học sinh chỉ được chọn một


def _do_o(anh, box, so_cot, so_hang, do):
    """Ma trận [hàng, cột] giá trị do(...) trong lõi từng ô."""
    x1, y1, x2, y2 = box
    roi = anh[y1:y2, x1:x2]
    ch, cw = roi.shape[0] / float(so_hang), roi.shape[1] / float(so_cot)
    return np.array([
        [do(roi, int((r + 0.18) * ch), int((r + 0.82) * ch), int((c + 0.18) * cw), int((c + 0.82) * cw), 0.80)
         for c in range(so_cot)]
        for r in range(so_hang)
    ])


def _bo_nen(do, toi_da):
    """Trừ mức của ô trống trong từng dòng, lấy ở ô thấp thứ nhì; toi_da phòng khi cả dòng đều được tô."""
    return do - np.minimum(np.sort(do, axis=1)[:, 1:2], toi_da)


def _chon_o(nhom, xam_thuong, nguong_kin):
    """Trả (nhãn ô được tô hoặc "", lời cảnh báo hoặc "")."""
    to, xam, nhan, khuat, co_dau = nhom

    def ten(cac_o):
        return ", ".join({"D": "Đ", ",": "dấu phẩy", "-": "dấu trừ"}.get(nhan[i], nhan[i])
                         if len(nhan) != 4 else nhan[i] for i in cac_o)

    dau = [i for i in range(len(nhan)) if to[i] >= co_dau or xam[i] >= BGD_XAM_CO_DAU]
    if len(dau) > 4:
        return "", "bị nhòe hoặc lóa"
    if len(dau) > 1:
        return "", f"nghi tô {len(dau)} ô ({ten(dau)})"
    che = [i for i in range(len(nhan)) if khuat[i] and i not in dau]
    if che:
        return "", f"không thấy rõ ô {ten(che)}"
    if not dau:
        x = int(np.argmax(xam))
        return "", f"tô quá nhạt (có thể là {ten([x])})" if xam[x] >= BGD_XAM_NGHI else ""
    a = dau[0]
    if to[a] < nguong_kin:
        return nhan[a], f"tô chưa kín hoặc quá nhạt ({ten(dau)})"
    if xam[a] < BGD_NHAT_HON_HAN * xam_thuong:
        return nhan[a], f"tô nhạt hơn hẳn các ô khác ({ten(dau)})"
    return nhan[a], ""


def _doc_o_bgd(binary_inv, phieu, profile, fill_thresh, p1_count, p2_count, p3_count, notes, highlights):
    """Đọc phiếu mẫu Bộ đã căn. Chỗ chưa chắc được thêm vào notes và highlights."""
    chu_so = [str(i) for i in range(10)]

    def do(vung, box, so_cot, so_hang, co_so_in=False):
        to = _do_o(binary_inv, box, so_cot, so_hang, _circular_fill_ratio)
        xam = _do_o(phieu.anh, box, so_cot, so_hang, _circular_darkness_score)
        if co_so_in:
            to, xam = _bo_nen(to, 0.30), _bo_nen(xam, 0.25)
        khuat = np.zeros(to.shape, bool)
        for ten, c, h in phieu.o_khuat:
            if ten == vung:
                khuat[h, c] = True
        return to, xam, khuat

    def cac_cot(vung, box, so_cot, nhan, co_dau=BGD_CO_DAU):
        to, xam, khuat = do(vung, box, so_cot, len(nhan), co_dau == BGD_CO_DAU_CO_SO)
        return [_Nhom(to[:, c], xam[:, c] - np.median(xam[:, c]), nhan, khuat[:, c], co_dau) for c in range(so_cot)]

    def cac_hang(ten, cac_hop, so_hang, nhan):
        """Độ xám tính so với ô trống thường thấy của cả phần, vì một câu có thể bị tô kín hết các ô."""
        gt = [do(f"{ten}_{i}", box, len(nhan), so_hang) for i, box in enumerate(cac_hop)]
        if not gt:
            return []
        to, xam, khuat = (np.vstack(m) for m in zip(*gt))
        nen = np.minimum(xam.min(axis=1), np.median(xam.min(axis=1)))
        return [_Nhom(to[r], xam[r] - nen[r], nhan, khuat[r], BGD_CO_DAU) for r in range(len(to))]

    so = {v: cac_cot(v, profile[v], profile[f"{v}_digits"], chu_so, BGD_CO_DAU_CO_SO) for v in ("sbd", "made")}
    p1 = cac_hang("p1", profile["p1_cols"], 10, list("ABCD"))[:p1_count]
    p2 = cac_hang("p2", profile["p2_boxes"][:p2_count], 4, list("DS"))
    p3 = [cac_cot(f"p3_{i}", box, 4, ["-", ","] + chu_so) for i, box in enumerate(profile["p3_boxes"][:p3_count])]

    nguong_kin = max(BGD_TO_KIN, fill_thresh)
    dam = [n.xam[n.to.argmax()] for n in [*so["sbd"], *so["made"], *p1, *p2, *sum(p3, [])] if n.to.max() >= nguong_kin]
    xam_thuong = float(np.median(dam)) if dam else 0.0

    def doc_cot(cac_nhom):
        """Trả (ký tự của từng cột, các lời cảnh báo có kèm số cột)."""
        doc = [_chon_o(n, xam_thuong, nguong_kin) for n in cac_nhom]
        return [k for k, _ in doc], [f"cột {c + 1} {l}" for c, (_, l) in enumerate(doc) if l]

    chuoi_so = []
    for vung, ten, thieu in (("sbd", "SBD", "Thiếu/mờ SBD"), ("made", "Mã đề", "Thiếu/mờ mã đề")):
        ky_tu, loi = doc_cot(so[vung])
        chuoi_so.append("".join(k or "?" for k in ky_tu))
        if "" in ky_tu:
            notes.append(thieu)
        if loi:
            notes.append(f"{ten}: " + ", ".join(loi))
        if "" in ky_tu or loi:
            highlights.append((vung.upper(), 0))

    def doc_hang(phan, cac_nhom, ten):
        ra = []
        for i, n in enumerate(cac_nhom):
            k, l = _chon_o(n, xam_thuong, nguong_kin)
            if l:
                notes.append(f"{ten(i)}: {l}")
                highlights.append((phan, i))
            ra.append(k)
        return ra

    dap_an_p1 = doc_hang("P1", p1, lambda i: f"P1.C{i + 1}")
    dap_an_p2 = doc_hang("P2", p2, lambda i: f"P2.C{i // 4 + 1}{'abcd'[i % 4]}")
    dap_an_p3 = []
    for i, cac_nhom in enumerate(p3):
        ky_tu, loi = doc_cot(cac_nhom)
        so_doc = "".join(k or "_" for k in ky_tu).strip("_")
        if not loi and "_" in so_doc:
            loi = [f"bỏ trống cột giữa ({so_doc})"]
        elif not loi and so_doc and not re.fullmatch(r"-?\d+(,\d+)?", so_doc):
            loi = [f"không thành số ({so_doc})"]
        if loi:
            notes.append(f"P3.C{i + 1}: " + ", ".join(loi))
            highlights.append(("P3", i))
        dap_an_p3.append(so_doc.replace("_", ""))
    return chuoi_so[0], chuoi_so[1], dap_an_p1, dap_an_p2, dap_an_p3


def _chua_cham(p1, p2, p3, notes, highlights):
    """Bỏ trống mọi câu đang bị nghi, nên không có điểm cho tới khi giáo viên quyết định ở màn xem lại."""
    dap_an = {"P1": p1, "P2": p2, "P3": p3}
    for phan, i in highlights:
        if phan in dap_an:
            dap_an[phan][i] = ""
    notes[:] = [f"{n}, chưa chấm" if re.match(r"P[123]\.C", n) else n for n in notes]


def _vung_mo_bgd(o_mo, p1_count, p2_count, p3_count):
    """Tên các phần cần đọc mà không thấy rõ ô tròn (lóa sáng, mờ, bị che)."""
    can_doc = {"sbd": "SBD", "made": "Mã đề"}
    can_doc.update({f"p1_{i}": "Phần I" for i in range(-(-p1_count // 10))})
    can_doc.update({f"p2_{i}": "Phần II" for i in range(p2_count)})
    can_doc.update({f"p3_{i}": "Phần III" for i in range(p3_count)})
    return list(dict.fromkeys(ten for vung, ten in can_doc.items() if vung in o_mo))


def rescore_from_answers(
    p1, p2, p3, key_data,
    p1_weight=0.25, p3_weight=0.5,
    p1_count=12, p2_count=4, p3_count=6,
    p2_score_map=None
):
    if p2_score_map is None:
        p2_score_map = DEFAULT_P2_SCORE_MAP

    p1_ans = p1[:p1_count]
    p1_key = key_data.get("P1", [])[:p1_count]
    p1_c = sum(
        1 for a, k in zip(p1_ans, p1_key)
        if a and k and str(a).strip().upper() == str(k).strip().upper()
    )
    score_p1 = round(p1_c * p1_weight, 2) if p1_count > 0 else 0.0

    score_p2 = 0.0
    p2_c_total = 0
    p2_key = key_data.get("P2", [])
    for q in range(p2_count):
        qc = 0
        for s in range(4):
            idx = q * 4 + s
            if idx < len(p2) and idx < len(p2_key):
                ans = str(p2[idx]).strip().upper().replace("Đ", "D")
                key = str(p2_key[idx]).strip().upper().replace("Đ", "D")
                if ans and key and ans == key:
                    qc += 1
        p2_c_total += qc
        score_p2 += p2_score_map.get(qc, 0.0)
    score_p2 = round(score_p2, 2) if p2_count > 0 else 0.0

    p3_ans = p3[:p3_count]
    p3_key = key_data.get("P3", [])[:p3_count]
    p3_c = 0
    if p3_count > 0:
        for a, k in zip(p3_ans, p3_key):
            a_norm = str(a).strip().replace(" ", "").replace(".", ",")
            k_norm = str(k).strip().replace(" ", "").replace(".", ",")
            if a_norm and k_norm and a_norm == k_norm:
                p3_c += 1
    score_p3 = round(p3_c * p3_weight, 2) if p3_count > 0 else 0.0

    return {
        "Diem_P1": score_p1,
        "Diem_P2": score_p2,
        "Diem_P3": score_p3,
        "TongDiem": round(score_p1 + score_p2 + score_p3, 2),
        "P1_Dung": f"{p1_c}/{p1_count}",
        "P2_YDung": f"{p2_c_total}/{p2_count * 4}",
        "P3_Dung": f"{p3_c}/{p3_count}",
    }


def grade_sheet(
    img_path, answer_keys,
    total_score=10.0, fill_thresh=0.24, bw_mode=False,
    p1_count=12, p2_count=4, p3_count=6,
    p1_weight=0.25, p3_weight=0.5,
    p2_score_map=None,
    template_id="bgd_2025",
    sbd_digits=None,
    made_digits=None,
    phieu=None
):
    """Chấm 1 phiếu trả lời trắc nghiệm, gắn cờ cảnh báo chi tiết cho SBD/Mã đề/P1/P2/P3.

    phieu: kết quả nan_phieu_bgd nếu đã nắn sẵn (bản Android), khi đó không đọc lại file ảnh.
    """
    profile = TEMPLATE_PROFILES.get(template_id, TEMPLATE_PROFILES["bgd_2025"])
    if template_id == "bgd_2025":
        phieu = phieu or nan_phieu_bgd(_doc_anh_xam(img_path))
        # Nền xám đã được khử nên không cần chế độ photocopy, vốn dễ đọc ra cả ô không tô.
        binary_inv = preprocess_for_omr(phieu.anh, bw_mode=bw_mode and not phieu.da_khu_bong)
    else:
        warped, _ = align_image(img_path)
        binary_inv = preprocess_for_omr(warped, bw_mode=bw_mode)

    sbd_box = profile["sbd"]
    made_box = profile["made"]
    p1_cols = profile["p1_cols"]
    p2_boxes = profile["p2_boxes"]
    p3_boxes = profile["p3_boxes"]

    digit_labels = [str(i) for i in range(10)]
    p3_labels = ["-", ",", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]

    if sbd_digits is None:
        effective_sbd_digits = int(profile["sbd_digits"])
    else:
        effective_sbd_digits = int(sbd_digits)
        if effective_sbd_digits not in (6, 8):
            effective_sbd_digits = int(profile["sbd_digits"])

    if made_digits is None:
        effective_made_digits = int(profile["made_digits"])
    else:
        effective_made_digits = int(made_digits)
        if effective_made_digits not in (3, 4):
            effective_made_digits = int(profile["made_digits"])

    p1_rows_per_col = profile["p1_rows_per_col"]
    notes = []
    highlights = []

    if template_id == "bgd_2025":
        sbd, ma_de, p1, p2, p3 = _doc_o_bgd(
            binary_inv, phieu, profile, fill_thresh, p1_count, p2_count, p3_count, notes, highlights
        )
        vung_mo = _vung_mo_bgd(phieu.o_mo, p1_count, p2_count, p3_count)
        if vung_mo:
            notes.insert(0, f"Không thấy rõ ô tròn ở {', '.join(vung_mo)}, hãy so với phiếu")
        if phieu.canh_bao:
            notes.insert(0, phieu.canh_bao)
    else:
        # Cách đọc của tnmaker_2025 và qm25 giữ nguyên như bản cũ
        p1_min_fill = max(0.06, min(0.10, fill_thresh * 0.35))
        sbd_fill = fill_thresh
        sbd_low = 0.14

        sbd_chars, sbd_flags = read_column_digits(
            binary_inv, sbd_box, effective_sbd_digits, 10, digit_labels,
            fill_thresh=sbd_fill, min_margin=0.06, low_thresh=sbd_low, return_flags=True
        )
        sbd = "".join([c if c else "?" for c in sbd_chars])
        if sbd_flags:
            notes.append("SBD: " + ", ".join(sbd_flags))
            highlights.append(("SBD", 0))

        made_chars, made_flags = read_column_digits(
            binary_inv, made_box, effective_made_digits, 10, digit_labels,
            fill_thresh=sbd_fill, min_margin=0.06, low_thresh=sbd_low, return_flags=True
        )
        ma_de = "".join([c if c else "?" for c in made_chars])
        if made_flags:
            notes.append("Mã đề: " + ", ".join(made_flags))
            highlights.append(("MADE", 0))

        p1 = []
        remaining_p1 = max(0, min(p1_count, len(p1_cols) * p1_rows_per_col))
        p1_offset = 0
        for col_box in p1_cols:
            if remaining_p1 <= 0:
                break
            n_rows = min(p1_rows_per_col, remaining_p1)
            col_res, col_flags = read_bubble_rows(
                binary_inv, col_box, n_rows, 4, ["A", "B", "C", "D"],
                p1_min_fill, 0.03, full_rows=p1_rows_per_col, return_flags=True
            )
            p1 += col_res
            for r_local, msg in col_flags:
                q_idx = p1_offset + r_local
                notes.append(f"P1.C{q_idx+1}: {msg}")
                highlights.append(("P1", q_idx))
            p1_offset += n_rows
            remaining_p1 -= n_rows

        p2 = []
        for i in range(max(0, min(p2_count, len(p2_boxes)))):
            box_res, box_flags = read_bubble_rows(
                binary_inv, p2_boxes[i], 4, 2, ["D", "S"],
                p1_min_fill, 0.03, full_rows=4, return_flags=True
            )
            p2 += box_res
            for r_local, msg in box_flags:
                sub_label = "abcd"[r_local]
                notes.append(f"P2.C{i+1}{sub_label}: {msg}")
                highlights.append(("P2", i * 4 + r_local))

        if template_id == "qm25":
            p3_fill = max(0.26, fill_thresh)
            p3_margin = 0.06
            p3_low = 0.20
        else:
            p3_fill = max(0.30, fill_thresh)
            p3_margin = 0.08
            p3_low = 0.24

        p3 = []
        for i in range(max(0, min(p3_count, len(p3_boxes)))):
            chars, p3_flags = read_column_digits(
                binary_inv, p3_boxes[i], 4, 12, p3_labels,
                fill_thresh=p3_fill,
                min_margin=p3_margin,
                low_thresh=p3_low,
                return_flags=True
            )
            p3.append("".join(chars).strip())
            if p3_flags:
                notes.append(f"P3.C{i+1}: " + ", ".join(p3_flags))
                highlights.append(("P3", i))

    _chua_cham(p1, p2, p3, notes, highlights)

    score_total = 0.0
    status = "OK"
    if ma_de not in answer_keys:
        status = "CẦN KIỂM TRA"
        notes.append(f"Không tìm thấy Mã đề '{ma_de}' trong Excel")
    else:
        key = answer_keys[ma_de]
        if isinstance(key, dict) and "P1" in key:
            sc = rescore_from_answers(
                p1, p2, p3, key,
                p1_weight=p1_weight, p3_weight=p3_weight,
                p1_count=p1_count, p2_count=p2_count, p3_count=p3_count,
                p2_score_map=p2_score_map
            )
            score_total = sc["TongDiem"]

    if notes:
        status = "CẦN KIỂM TRA"

    return {
        "TenFile": os.path.basename(img_path),
        "FilePath": img_path,
        "SBD": sbd,
        "MaDe": ma_de,
        "P1": p1,
        "P2": p2,
        "P3": p3,
        "Diem": score_total,
        "TrangThai": status,
        "GhiChu": "; ".join(notes),
        "Highlights": highlights,
    }
