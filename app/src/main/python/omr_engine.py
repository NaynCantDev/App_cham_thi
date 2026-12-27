"""
Lõi nhận dạng dấu quang học (OMR) v7 cho mẫu phiếu mới 2025 - Bộ GD&ĐT.
Nâng cấp:
- Hỗ trợ tùy chọn linh hoạt số lượng câu và điểm số ở mỗi phần (Toán: 12-4-6, KTPL/Sử/Địa: 24-4-0, Lý/Hóa/Sinh: 18-4-6...).
- Tự động đọc đủ tối đa 40 câu Phần I (4 cột x 10 câu), 4 câu Phần II (Đúng/Sai), 6 câu Phần III (Trả lời ngắn) theo cấu hình.
- Hỗ trợ tốt cả phiếu MÀU và phiếu ĐEN TRẮNG (photocopy/scan xám) nhờ CLAHE + Adaptive Threshold.
- Cung cấp hàm crop_header_preview() để hiển thị ảnh cắt vùng SBD/Mã đề trực tiếp trên giao diện sửa bài.
- Cung cấp hàm rescore_from_answers() để tính lại điểm tức thì khi người dùng sửa Mã đề/SBD hoặc đổi cấu hình điểm.
"""
import os
import cv2
import numpy as np


TARGET_W = 2000
TARGET_H = 2800

SAVE_DEBUG_IMAGE = False
_debug_count = 0

DEFAULT_P2_SCORE_MAP = {0: 0.0, 1: 0.1, 2: 0.25, 3: 0.5, 4: 1.0}

REGION_CONFIG = {
    # 7. Số báo danh (8 cột x 10 hàng: 0..9)
    "sbd": (1390, 255, 1720, 835),
    # 8. Mã đề thi (4 cột x 10 hàng: 0..9)
    "made": (1755, 255, 1920, 835),

    # PHẦN I: Tối đa 4 cột x 10 câu = 40 câu trên mẫu phiếu 2025
    # Cột 1: Câu 1-10, Cột 2: Câu 11-20, Cột 3: Câu 21-30, Cột 4: Câu 31-40
    "p1_cols": [
        (115, 985, 455, 1485),
        (595, 985, 935, 1485),
        (1075, 985, 1415, 1485),
        (1555, 985, 1895, 1485),
    ],

    # PHẦN II: 4 câu Đúng/Sai (a-d)
    "p2_boxes": [
        (105, 1680, 275, 1895),
        (285, 1680, 455, 1895),
        (580, 1680, 750, 1895),
        (760, 1680, 930, 1895),
    ],

    # PHẦN III: 6 câu Trả lời ngắn (4 cột x 12 hàng)
    "p3_boxes": [
        (100, 2060, 345, 2720),
        (405, 2060, 650, 2720),
        (710, 2060, 955, 2720),
        (1015, 2060, 1260, 2720),
        (1320, 2060, 1565, 2720),
        (1625, 2060, 1870, 2720),
    ],
}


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
            if 0.6 <= aspect <= 1.5:
                fill_ratio = area / float(bw * bh)
                if fill_ratio > 0.60:
                    cx, cy = x + bw / 2.0, y + bh / 2.0
                    candidates.append((cx, cy, area))

    if len(candidates) < 4:
        return None

    tl = [p for p in candidates if p[0] < w * 0.25 and p[1] < h * 0.2]
    tr = [p for p in candidates if p[0] > w * 0.75 and p[1] < h * 0.2]
    br = [p for p in candidates if p[0] > w * 0.75 and p[1] > h * 0.8]
    bl = [p for p in candidates if p[0] < w * 0.25 and p[1] > h * 0.8]

    if not (tl and tr and br and bl):
        return None

    p_tl = min(tl, key=lambda p: p[0]**2 + p[1]**2)[:2]
    p_tr = min(tr, key=lambda p: (w - p[0])**2 + p[1]**2)[:2]
    p_br = min(br, key=lambda p: (w - p[0])**2 + (h - p[1])**2)[:2]
    p_bl = min(bl, key=lambda p: p[0]**2 + (h - p[1])**2)[:2]

    return np.array([p_tl, p_tr, p_br, p_bl], dtype="float32")


def align_image(img_path):
    data = np.fromfile(img_path, dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Không thể đọc file ảnh: {img_path}")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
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


def preprocess_for_omr(warped, bw_mode=False):
    if bw_mode:
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(warped)
        blurred = cv2.GaussianBlur(enhanced, (5, 5), 0)
        binary_inv = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 31, 10
        )
        kernel = np.ones((3, 3), np.uint8)
        binary_inv = cv2.morphologyEx(binary_inv, cv2.MORPH_OPEN, kernel)
        return binary_inv
    else:
        blurred = cv2.GaussianBlur(warped, (5, 5), 0)
        _, binary_inv = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        return binary_inv


def crop_header_preview(img_path, max_width=560):
    warped, _ = align_image(img_path)
    crop = warped[110:860, 1340:1960]
    h, w = crop.shape
    scale = max_width / float(w)
    resized = cv2.resize(crop, (int(w * scale), int(h * scale)))
    return resized


def read_column_digits(binary_inv, box, num_cols, num_rows, labels, fill_thresh=0.25):
    x1, y1, x2, y2 = box
    roi = binary_inv[y1:y2, x1:x2]
    rh, rw = roi.shape
    cell_h = rh / float(num_rows)
    cell_w = rw / float(num_cols)

    chars = []
    for c in range(num_cols):
        ratios = []
        for r in range(num_rows):
            sy = int((r + 0.18) * cell_h)
            ey = int((r + 0.82) * cell_h)
            sx = int((c + 0.18) * cell_w)
            ex = int((c + 0.82) * cell_w)
            cell = roi[sy:ey, sx:ex]
            val = cv2.countNonZero(cell) / float(cell.size) if cell.size else 0.0
            ratios.append(val)

        best_r = int(np.argmax(ratios))
        best_val = ratios[best_r]
        if best_val >= fill_thresh:
            chars.append(labels[best_r])
        else:
            chars.append("")
    return chars


def read_bubble_rows(binary_inv, box, num_rows, num_cols, labels, min_fill=0.08, min_margin=0.04, full_rows=10):
    """
    Đọc các hàng tô đáp án bên trong 1 hộp.
    - full_rows: số hàng thiết kế chuẩn của hộp đó (10 hàng/cột với P1) để cắt đúng tỷ lệ khi cột cuối ít hơn 10 câu.
    """
    x1, y1, x2, y2 = box
    roi = binary_inv[y1:y2, x1:x2]
    rh, rw = roi.shape
    cell_h = rh / float(full_rows)
    cell_w = rw / float(num_cols)

    results = []
    for r in range(num_rows):
        ratios = []
        for c in range(num_cols):
            sy = int((r + 0.18) * cell_h)
            ey = int((r + 0.82) * cell_h)
            sx = int((c + 0.18) * cell_w)
            ex = int((c + 0.82) * cell_w)
            cell = roi[sy:ey, sx:ex]
            val = cv2.countNonZero(cell) / float(cell.size) if cell.size else 0.0
            ratios.append(val)

        sorted_r = sorted(ratios, reverse=True)
        best_val = sorted_r[0]
        second_val = sorted_r[1] if len(sorted_r) > 1 else 0.0
        best_idx = int(np.argmax(ratios))

        if best_val >= min_fill and (best_val - second_val) >= min_margin:
            results.append(labels[best_idx])
        else:
            results.append("")
    return results


def rescore_from_answers(
    p1, p2, p3, key_data,
    p1_weight=0.25, p3_weight=0.5,
    p1_count=12, p2_count=4, p3_count=6,
    p2_score_map=None
):
    """Tính điểm linh hoạt theo số câu và mức điểm từng phần do người dùng cấu hình."""
    if p2_score_map is None:
        p2_score_map = DEFAULT_P2_SCORE_MAP

    # PHẦN I
    p1_ans = p1[:p1_count]
    p1_key = key_data.get("P1", [])[:p1_count]
    p1_c = sum(
        1 for a, k in zip(p1_ans, p1_key)
        if a and k and str(a).strip().upper() == str(k).strip().upper()
    )
    score_p1 = round(p1_c * p1_weight, 2) if p1_count > 0 else 0.0

    # PHẦN II (Đúng/Sai - mỗi câu 4 ý)
    score_p2 = 0.0
    p2_c_total = 0
    p2_key = key_data.get("P2", [])
    for q in range(p2_count):
        qc = 0
        for s in range(4):
            idx = q * 4 + s
            if idx < len(p2) and idx < len(p2_key):
                ans = str(p2[idx]).strip().upper()
                key = str(p2_key[idx]).strip().upper()
                if ans and key and ans == key:
                    qc += 1
        p2_c_total += qc
        score_p2 += p2_score_map.get(qc, 0.0)
    score_p2 = round(score_p2, 2) if p2_count > 0 else 0.0

    # PHẦN III (Trả lời ngắn)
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
    total_score=10.0, fill_thresh=0.25, bw_mode=False,
    p1_count=12, p2_count=4, p3_count=6,
    p1_weight=0.25, p3_weight=0.5,
    p2_score_map=None
):
    warped, aligned = align_image(img_path)
    binary_inv = preprocess_for_omr(warped, bw_mode=bw_mode)

    digit_labels = [str(i) for i in range(10)]
    p3_labels = ["-", ",", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]

    sbd_chars = read_column_digits(binary_inv, REGION_CONFIG["sbd"], 8, 10, digit_labels, fill_thresh)
    sbd = "".join([c if c else "?" for c in sbd_chars])

    made_chars = read_column_digits(binary_inv, REGION_CONFIG["made"], 4, 10, digit_labels, fill_thresh)
    ma_de = "".join([c if c else "?" for c in made_chars])

    p1_min_fill = max(0.06, min(0.10, fill_thresh * 0.35))

    # Đọc PHẦN I theo số câu tùy chọn (tối đa 40 câu = 4 cột x 10 hàng)
    p1 = []
    remaining_p1 = max(0, min(p1_count, len(REGION_CONFIG["p1_cols"]) * 10))
    for col_box in REGION_CONFIG["p1_cols"]:
        if remaining_p1 <= 0:
            break
        n_rows = min(10, remaining_p1)
        p1 += read_bubble_rows(
            binary_inv, col_box, n_rows, 4, ["A", "B", "C", "D"],
            p1_min_fill, 0.04, full_rows=10
        )
        remaining_p1 -= n_rows

    # Đọc PHẦN II theo số câu Đúng/Sai tùy chọn (tối đa 4 câu)
    p2 = []
    for i in range(max(0, min(p2_count, len(REGION_CONFIG["p2_boxes"])))):
        p2 += read_bubble_rows(
            binary_inv, REGION_CONFIG["p2_boxes"][i], 4, 2, ["D", "S"],
            p1_min_fill, 0.04, full_rows=4
        )

    # Đọc PHẦN III theo số câu Trả lời ngắn tùy chọn (tối đa 6 câu)
    p3_thresh = max(0.18, fill_thresh * 0.85)
    p3 = []
    for i in range(max(0, min(p3_count, len(REGION_CONFIG["p3_boxes"])))):
        chars = read_column_digits(binary_inv, REGION_CONFIG["p3_boxes"][i], 4, 12, p3_labels, p3_thresh)
        p3.append("".join(chars).strip())

    notes = []
    if not aligned:
        notes.append("Không tìm đủ 4 điểm chốt góc (dùng ảnh gốc)")
    if "?" in sbd:
        notes.append("Thiếu/mờ SBD")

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
    }
