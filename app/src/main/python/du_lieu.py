"""Đọc và kiểm tra file Excel đáp án, danh sách học sinh; xuất bảng điểm và phổ điểm.

Phần đầu chép nguyên từ app_cham_thi.py của bản Windows (tests/test_giong_ban_windows.py canh
việc này). Phần sau dòng "Riêng bản Android" mới là mã viết thêm.
"""
import re

import openpyxl
import pandas as pd
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

PRESETS = {
    "Toán (12 P1 - 4 P2 - 6 P3)": {
        "p1_cnt": "12", "p1_w": "0.25",
        "p2_cnt": "4", "p2_map": "0.1, 0.25, 0.5, 1.0",
        "p3_cnt": "6", "p3_w": "0.5",
    },
    "KTPL / Sử / Địa (24 P1 - 4 P2 - 0 P3)": {
        "p1_cnt": "24", "p1_w": "0.25",
        "p2_cnt": "4", "p2_map": "0.1, 0.25, 0.5, 1.0",
        "p3_cnt": "0", "p3_w": "0",
    },
    "Lý / Hóa / Sinh (18 P1 - 4 P2 - 6 P3)": {
        "p1_cnt": "18", "p1_w": "0.25",
        "p2_cnt": "4", "p2_map": "0.1, 0.25, 0.5, 1.0",
        "p3_cnt": "6", "p3_w": "0.25",
    },
    "Tùy chỉnh": None,
}


def normalize_sbd(val):
    """Chuẩn hóa SBD về chuỗi 8 ký tự số (nếu là số < 8 chữ số thì đệm 0 ở đầu)."""
    s = str(val).strip().replace(".0", "").replace(" ", "")
    if not s:
        return ""
    if s.isdigit() and len(s) < 8:
        return s.zfill(8)
    return s


def load_student_list(excel_path):
    """Nạp danh sách học sinh từ file Excel (tùy chọn)."""
    df = pd.read_excel(excel_path, dtype=str).fillna("")
    cols = [str(c).strip() for c in df.columns]

    sbd_col = None
    for c in cols:
        cu = c.lower()
        if cu in ("sbd", "số báo danh", "so bao danh", "mã hs", "ma hs"):
            sbd_col = c
            break
    if sbd_col is None:
        for c in cols:
            if "sbd" in c.lower() or "báo danh" in c.lower() or "bao danh" in c.lower():
                sbd_col = c
                break
    if sbd_col is None:
        raise ValueError(
            "Không tìm thấy cột SBD / Số báo danh trong file danh sách học sinh.\n"
            "Vui lòng đặt tiêu đề cột là 'SBD' hoặc 'Số báo danh'."
        )

    name_col = class_col = dob_col = room_col = None
    for c in cols:
        if c == sbd_col:
            continue
        cl = c.lower()
        if name_col is None and any(k in cl for k in ("họ và tên", "họ tên", "ho va ten", "ho ten", "học sinh")):
            name_col = c
        elif class_col is None and ("lớp" in cl or "lop" in cl):
            class_col = c
        elif dob_col is None and any(k in cl for k in ("ngày sinh", "ngay sinh", "ns", "dob")):
            dob_col = c
        elif room_col is None and any(k in cl for k in ("phòng", "phong")):
            room_col = c

    student_map = {}
    for _, row in df.iterrows():
        sbd_key = normalize_sbd(row[sbd_col])
        if not sbd_key:
            continue
        info = {
            "HoTen": str(row[name_col]).strip() if name_col else "",
            "Lop": str(row[class_col]).strip() if class_col else "",
            "NgaySinh": str(row[dob_col]).strip() if dob_col else "",
            "PhongThi": str(row[room_col]).strip() if room_col else "",
        }
        student_map[sbd_key] = info
        stripped = sbd_key.lstrip("0")
        if stripped and stripped not in student_map:
            student_map[stripped] = info

    return student_map


def parse_p2_score_map(text):
    """Chuyển chuỗi '0.1, 0.25, 0.5, 1.0' thành dict {0:0.0, 1:0.1, 2:0.25, 3:0.5, 4:1.0}."""
    parts = [p.strip() for p in re.split(r"[,;/\s]+", text.strip()) if p.strip()]
    if len(parts) != 4:
        raise ValueError("Điểm P2 phải gồm đúng 4 số (tương ứng đúng 1, 2, 3, 4 ý). Ví dụ: 0.1, 0.25, 0.5, 1.0")
    vals = [float(p) for p in parts]
    return {0: 0.0, 1: vals[0], 2: vals[1], 3: vals[2], 4: vals[3]}


def load_answer_keys(excel_path, p1_count=12, p2_count=4, p3_count=6):
    """Nạp đáp án từ Excel, ưu tiên đọc theo tên cột (P1.1.., P2.1a.., P3.1..)."""
    xl = pd.ExcelFile(excel_path)
    if "DapAn_ThuNghiem" in xl.sheet_names:
        sheet_name = "DapAn_ThuNghiem"
    elif "DapAn" in xl.sheet_names:
        sheet_name = "DapAn"
    else:
        sheet_name = xl.sheet_names[0]

    df = pd.read_excel(excel_path, sheet_name=sheet_name, dtype=str).fillna("")
    col_names = [str(c).strip() for c in df.columns]
    col_map = {c.upper(): i for i, c in enumerate(col_names)}
    has_named_cols = any(c.startswith("P1.") for c in col_map.keys())

    keys = {}
    for _, row in df.iterrows():
        ma_de = str(row.iloc[0]).strip().replace(".0", "")
        if not ma_de:
            continue
        if ma_de.isdigit() and len(ma_de) < 4:
            ma_de = ma_de.zfill(4)

        if has_named_cols:
            p1 = [str(row.iloc[col_map[f"P1.{i}"]]).strip().upper() if f"P1.{i}" in col_map else "" for i in range(1, p1_count + 1)]
            p2 = []
            for q in range(1, p2_count + 1):
                for s in ("A", "B", "C", "D"):
                    k = f"P2.{q}{s}"
                    p2.append(str(row.iloc[col_map[k]]).strip().upper().replace("Đ", "D") if k in col_map else "")
            p3 = [str(row.iloc[col_map[f"P3.{i}"]]).strip().replace(" ", "").replace(".", ",") if f"P3.{i}" in col_map else "" for i in range(1, p3_count + 1)]
        else:
            p1_end = 1 + p1_count
            p2_end = p1_end + p2_count * 4
            p3_end = p2_end + p3_count
            p1 = [str(v).strip().upper() for v in row.iloc[1:p1_end].tolist()]
            p2 = [str(v).strip().upper().replace("Đ", "D") for v in row.iloc[p1_end:p2_end].tolist()]
            p3 = [str(v).strip().replace(" ", "").replace(".", ",") for v in row.iloc[p2_end:p3_end].tolist()]

        keys[ma_de] = {"P1": p1, "P2": p2, "P3": p3, "raw": p1 + p2 + p3}
    return keys


def export_score_distribution(records, out_path):
    """Xuất file Excel thống kê phổ điểm gồm 2 sheet: TongQuan & PhoDiem (kèm biểu đồ cột)."""
    scores = [float(r["TongDiem"]) for r in records if r.get("TongDiem") is not None]
    if not scores:
        raise ValueError("Chưa có dữ liệu điểm để thống kê.")

    s = pd.Series(scores)
    total = len(s)
    ge5 = int((s >= 5.0).sum())
    ge8 = int((s >= 8.0).sum())
    lt5 = int((s < 5.0).sum())
    ge9 = int((s >= 9.0).sum())

    wb = openpyxl.Workbook()
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    title_font = Font(color="1F4E78", bold=True, size=14)
    zebra_fill = PatternFill(start_color="F2F6FA", end_color="F2F6FA", fill_type="solid")
    thin = Side(border_style="thin", color="D0D7DE")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # Sheet 1: TongQuan
    ws1 = wb.active
    ws1.title = "TongQuan"
    ws1.merge_cells("A1:C1")
    ws1["A1"] = "THỐNG KÊ TỔNG QUAN KẾT QUẢ CHẤM THI"
    ws1["A1"].font = title_font
    ws1["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws1.row_dimensions[1].height = 28

    headers1 = ["Chỉ tiêu thống kê", "Giá trị", "Ghi chú / Tỷ lệ"]
    ws1.append(headers1)
    for col_idx in range(1, 4):
        cell = ws1.cell(row=2, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border

    summary_rows = [
        ("Tổng số bài thi", total, "100.0%"),
        ("Điểm trung bình", round(float(s.mean()), 2), ""),
        ("Điểm trung vị (Median)", round(float(s.median()), 2), ""),
        ("Độ lệch chuẩn", round(float(s.std(ddof=0)), 2), ""),
        ("Điểm cao nhất", round(float(s.max()), 2), ""),
        ("Điểm thấp nhất", round(float(s.min()), 2), ""),
        ("Số bài >= 5.0 điểm", ge5, f"{ge5 / total * 100:.1f}%"),
        ("Số bài < 5.0 điểm", lt5, f"{lt5 / total * 100:.1f}%"),
        ("Số bài >= 8.0 điểm", ge8, f"{ge8 / total * 100:.1f}%"),
        ("Số bài >= 9.0 điểm", ge9, f"{ge9 / total * 100:.1f}%"),
    ]
    for r_idx, row_data in enumerate(summary_rows, start=3):
        ws1.append(list(row_data))
        for c_idx in range(1, 4):
            cell = ws1.cell(row=r_idx, column=c_idx)
            cell.border = border
            cell.alignment = Alignment(horizontal="left" if c_idx == 1 else "center", vertical="center")
            if r_idx % 2 == 0:
                cell.fill = zebra_fill

    ws1.column_dimensions["A"].width = 30
    ws1.column_dimensions["B"].width = 16
    ws1.column_dimensions["C"].width = 20

    # Sheet 2: PhoDiem
    ws2 = wb.create_sheet(title="PhoDiem")
    ws2.merge_cells("A1:D1")
    ws2["A1"] = "PHỔ ĐIỂM CHI TIẾT THEO KHOẢNG ĐIỂM"
    ws2["A1"].font = title_font
    ws2["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws2.row_dimensions[1].height = 28

    headers2 = ["Khoảng điểm", "Số lượng bài", "Tỷ lệ (%)", "Tích lũy (%)"]
    ws2.append(headers2)
    for col_idx in range(1, 5):
        cell = ws2.cell(row=2, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border

    bins = [
        ("[0, 1)", lambda x: 0 <= x < 1),
        ("[1, 2)", lambda x: 1 <= x < 2),
        ("[2, 3)", lambda x: 2 <= x < 3),
        ("[3, 4)", lambda x: 3 <= x < 4),
        ("[4, 5)", lambda x: 4 <= x < 5),
        ("[5, 6)", lambda x: 5 <= x < 6),
        ("[6, 7)", lambda x: 6 <= x < 7),
        ("[7, 8)", lambda x: 7 <= x < 8),
        ("[8, 9)", lambda x: 8 <= x < 9),
        ("[9, 10]", lambda x: 9 <= x <= 10.001),
    ]
    cum = 0
    for i, (label, fn) in enumerate(bins, start=3):
        cnt = sum(1 for x in scores if fn(x))
        cum += cnt
        pct = round(cnt / total * 100, 1)
        cum_pct = round(cum / total * 100, 1)
        ws2.append([label, cnt, pct, cum_pct])
        for c_idx in range(1, 5):
            cell = ws2.cell(row=i, column=c_idx)
            cell.border = border
            cell.alignment = Alignment(horizontal="center", vertical="center")
            if i % 2 == 0:
                cell.fill = zebra_fill

    ws2.column_dimensions["A"].width = 18
    ws2.column_dimensions["B"].width = 16
    ws2.column_dimensions["C"].width = 14
    ws2.column_dimensions["D"].width = 16

    # Biểu đồ cột phổ điểm
    chart = BarChart()
    chart.type = "col"
    chart.title = "Biểu đồ phổ điểm"
    chart.y_axis.title = "Số lượng bài"
    chart.x_axis.title = "Khoảng điểm"
    data_ref = Reference(ws2, min_col=2, min_row=2, max_row=12)
    cats_ref = Reference(ws2, min_col=1, min_row=3, max_row=12)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    chart.legend = None
    chart.width = 18
    chart.height = 10
    ws2.add_chart(chart, "F2")

    wb.save(out_path)


# ----------------------------------------------------------------------------
# Riêng bản Android
# ----------------------------------------------------------------------------

COT_HOC_SINH = [("HoTen", "Họ và tên"), ("Lop", "Lớp"), ("NgaySinh", "Ngày sinh"), ("PhongThi", "Phòng thi")]
COT_DIEM = ["MaDe", "Diem_P1", "Diem_P2", "Diem_P3", "TongDiem", "P1_Dung", "P2_YDung", "P3_Dung",
            "TrangThai", "GhiChu", "TenFile"]

_HOP_LE = {
    "P1": (re.compile(r"[ABCD]"), "chỉ nhận A, B, C, D"),
    "P2": (re.compile(r"[DS]"), "chỉ nhận Đ hoặc S"),
    "P3": (re.compile(r"-?\d+(,\d+)?"), "chỉ nhận số"),
}


def _doc_bang_dap_an(excel_path):
    """Đọc đúng sheet mà load_answer_keys sẽ đọc."""
    with pd.ExcelFile(excel_path) as xl:
        ten = next((t for t in ("DapAn_ThuNghiem", "DapAn") if t in xl.sheet_names), xl.sheet_names[0])
        df = pd.read_excel(xl, sheet_name=ten, dtype=str).fillna("")
    df.columns = [str(c).strip().upper() for c in df.columns]
    return df


def _chuan_ma_de(gia_tri):
    ma = str(gia_tri).strip().replace(".0", "")
    return ma.zfill(4) if ma.isdigit() and len(ma) < 4 else ma


def _chuan_dap_an(cot, gia_tri):
    s = str(gia_tri).strip()
    if cot.startswith("P2"):
        return s.upper().replace("Đ", "D")
    if cot.startswith("P3"):
        return s.replace(" ", "").replace(".", ",")
    return s.upper()


def _liet_ke(ten, toi_da=6):
    return ", ".join(ten[:toi_da]) + (f"… ({len(ten)} cột)" if len(ten) > toi_da else "")


def _ten_hien(cot):
    """P2.1A -> P2.1a, đúng cách viết trong file đáp án."""
    return cot[:-1] + cot[-1].lower() if cot.startswith("P2") else cot


def kiem_tra_dap_an(excel_path, p1_count, p2_count, p3_count):
    """Trả danh sách cảnh báo; ném ValueError nếu dùng file này sẽ chấm sai."""
    df = _doc_bang_dap_an(excel_path)
    can = (
        [f"P1.{i}" for i in range(1, p1_count + 1)]
        + [f"P2.{q}{y}" for q in range(1, p2_count + 1) for y in "ABCD"]
        + [f"P3.{i}" for i in range(1, p3_count + 1)]
    )
    co = list(df.columns)

    thieu = [_ten_hien(c) for c in can if c not in co]
    if thieu:
        raise ValueError(
            f"File đáp án thiếu cột: {_liet_ke(thieu)}. "
            "Cần đặt tên cột dạng P1.1, P2.1a, P3.1 và đủ số câu của mẫu môn đã chọn."
        )

    ma_de = [_chuan_ma_de(v) for v in df.iloc[:, 0]]
    if not any(ma_de):
        raise ValueError("File đáp án không có mã đề nào.")
    trung = sorted({m for m in ma_de if m and ma_de.count(m) > 1})
    if trung:
        raise ValueError(f"Mã đề bị trùng trong file đáp án: {', '.join(trung)}")

    co_ma = [bool(m) for m in ma_de]
    thua = [
        _ten_hien(c) for c in co
        if re.fullmatch(r"P[123]\.\d+[A-D]?", c) and c not in can
        and any(str(v).strip() for v in df.loc[co_ma, c])
    ]
    if thua:
        raise ValueError(f"File đáp án có nhiều câu hơn mẫu môn đã chọn: {_liet_ke(thua)}")

    canh_bao = []
    for vi_tri, ma in enumerate(ma_de):
        if not ma:
            continue
        trong = []
        for c in can:
            gia_tri = _chuan_dap_an(c, df[c].iloc[vi_tri])
            mau, giai_thich = _HOP_LE[c[:2]]
            if not gia_tri:
                trong.append(_ten_hien(c))
            elif not mau.fullmatch(gia_tri):
                goc = str(df[c].iloc[vi_tri]).strip()
                raise ValueError(f"Mã đề {ma}, {_ten_hien(c)}: đáp án '{goc}' không hợp lệ ({giai_thich}).")
            elif c.startswith("P3") and len(gia_tri) > 4:
                canh_bao.append(f"Mã đề {ma}: đáp án {_ten_hien(c)} là {gia_tri}, dài hơn 4 ô trên phiếu nên không ai tô được.")
        if trong:
            canh_bao.append(f"Mã đề {ma}: {_liet_ke(trong)} để trống, không ai được điểm câu này.")
    return canh_bao


def xuat_bang_diem(records, co_hs, out_path):
    """Xuất bảng điểm với cùng tên cột và thứ tự như bản Windows."""
    if not records:
        raise ValueError("Chưa có bài nào để xuất.")
    cot = [("SBD", "SBD")] + (COT_HOC_SINH if co_hs else []) + [(c, c) for c in COT_DIEM]
    hang = [{nhan: r.get(khoa, "") for khoa, nhan in cot} for r in records]
    pd.DataFrame(hang).sort_values(by="SBD").to_excel(out_path, index=False)
