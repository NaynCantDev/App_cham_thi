"""Phần xử lý của màn xem lại: chỗ nghi ngờ nằm ở đâu trên phiếu, sửa đáp án, tính lại điểm và trạng thái.

Một vị trí là ("SBD", 0), ("MADE", 0), ("P1", câu), ("P2", ý), ("P3", câu), đếm từ 0 như Highlights của lõi,
hoặc None khi cảnh báo nói về cả phiếu. Bài chỉ thành OK khi mọi chỗ nghi ngờ đã được người chấm xem.

Câu tô sai quy định được lõi để trống, tức là chưa chấm. Người chấm chọn đáp án thì mới có điểm, hoặc xác nhận để
trống, tức là không tính điểm câu đó.
"""
import re

from omr_engine import TEMPLATE_PROFILES, rescore_from_answers

CAN_XEM = "CẦN KIỂM TRA"
SBD, MADE = ("SBD", 0), ("MADE", 0)
_THU_TU = {"SBD": 0, "MADE": 1, "P1": 2, "P2": 3, "P3": 4}
_COT_DAP_AN = {"P1": "P1_Ans", "P2": "P2_Ans", "P3": "P3_Ans"}
NHAN = {"P1": "ABCD", "P2": "DS"}


# --- Đọc ghi chú của lõi ---

def _tach_vi_tri(ghi_chu):
    """(vị trí, lời cảnh báo) của một câu ghi chú do omr_engine hoặc app viết ra."""
    if m := re.match(r"P1\.C(\d+): (.*)", ghi_chu):
        return ("P1", int(m[1]) - 1), m[2]
    if m := re.match(r"P2\.C(\d+)([abcd]): (.*)", ghi_chu):
        return ("P2", (int(m[1]) - 1) * 4 + "abcd".index(m[2])), m[3]
    if m := re.match(r"P3\.(?:C|Câu)(\d+): (.*)", ghi_chu):
        return ("P3", int(m[1]) - 1), m[2]
    if ghi_chu.startswith("SBD") or ghi_chu == "Thiếu/mờ SBD":
        return SBD, ghi_chu.removeprefix("SBD: ")
    if ghi_chu.startswith(("Mã đề: ", "Không tìm thấy Mã đề")) or ghi_chu == "Thiếu/mờ mã đề":
        return MADE, ghi_chu.removeprefix("Mã đề: ")
    return None, ghi_chu


def _khoa_xep(vi_tri):
    return (-1, 0) if vi_tri is None else (_THU_TU[vi_tri[0]], vi_tri[1])


def gan_du_lieu_xem_lai(bai, mau_phieu, cau_hinh, highlights):
    """Thêm vào bài vừa chấm những gì màn xem lại cần. Trả lại chính bài đó."""
    nghi = {}
    for ghi_chu in filter(None, bai["GhiChu"].split("; ")):
        vi_tri, loi = _tach_vi_tri(ghi_chu)
        n = nghi.setdefault(vi_tri, {"vi_tri": vi_tri, "loi": [], "ghi_chu": [], "xong": False})
        n["loi"].append(loi)
        n["ghi_chu"].append(ghi_chu)
    for vi_tri in map(tuple, highlights):
        if vi_tri not in nghi:
            loi = "máy đọc chưa chắc"
            nghi[vi_tri] = {"vi_tri": vi_tri, "loi": [loi], "ghi_chu": [f"{_ten_ngan(vi_tri)}: {loi}"], "xong": False}
    bai.update(MauPhieu=mau_phieu, CauHinh=cau_hinh, MayDoc={},
               NghiNgo=sorted(nghi.values(), key=lambda n: _khoa_xep(n["vi_tri"])))
    return bai


def da_dong_tay(bai):
    """Người chấm đã sửa hoặc xác nhận gì đó trên bài này chưa."""
    return bool(bai["MayDoc"]) or any(n["xong"] for n in bai["NghiNgo"])


def nghi_ngo_tai(bai, vi_tri):
    return next((n for n in bai["NghiNgo"] if n["vi_tri"] == vi_tri), None)


def chua_cham(bai):
    """Vị trí các câu, ý đang để trống vì tô sai quy định, chờ người chấm quyết định."""
    return [n["vi_tri"] for n in bai["NghiNgo"]
            if not n["xong"] and n["vi_tri"] and n["vi_tri"][0] in _COT_DAP_AN and not gia_tri(bai, n["vi_tri"])]


def so_cau_chua_cham(bai):
    return len({(phan, i // 4 if phan == "P2" else i) for phan, i in chua_cham(bai)})


# --- Tên gọi ---

def ten_vi_tri(vi_tri):
    if vi_tri is None:
        return "Cả phiếu"
    phan, i = vi_tri
    return {"SBD": "SBD", "MADE": "Mã đề", "P1": f"Phần I câu {i + 1}",
            "P2": f"Phần II câu {i // 4 + 1}{'abcd'[i % 4]}", "P3": f"Phần III câu {i + 1}"}[phan]


def _ten_ngan(vi_tri):
    """Tên viết tắt dùng trong cột ghi chú của bảng điểm."""
    if vi_tri is None:
        return "cả phiếu"
    phan, i = vi_tri
    return {"SBD": "SBD", "MADE": "mã đề", "P1": f"P1.C{i + 1}",
            "P2": f"P2.C{i // 4 + 1}{'abcd'[i % 4]}", "P3": f"P3.C{i + 1}"}[phan]


def hien_gia_tri(vi_tri, gt):
    if not gt:
        return "trống"
    return "Đ" if vi_tri[0] == "P2" and gt == "D" else gt


# --- Sửa bài ---

def gia_tri(bai, vi_tri):
    phan, i = vi_tri
    if phan == "SBD":
        return bai["SBD"]
    return bai["MaDe"] if phan == "MADE" else bai[_COT_DAP_AN[phan]][i]


def _chuan_hoa(vi_tri, moi, dap_an):
    phan, moi = vi_tri[0], moi.strip().replace(" ", "")
    if phan == "SBD":
        if not moi or "?" in moi:
            raise ValueError("SBD còn thiếu số, hãy nhập đủ SBD.")
    elif phan == "MADE":
        if moi.isdigit():
            moi = moi.zfill(4)
        if moi not in dap_an:
            raise ValueError(f"Mã đề '{moi}' chưa có trong file Excel đáp án.")
    elif phan == "P3":
        moi = moi.replace(".", ",")
        if len(moi) > 4 or set(moi) - set("-,0123456789"):
            raise ValueError("Đáp án Phần III có tối đa 4 ký tự, chỉ gồm chữ số, dấu trừ và dấu phẩy.")
    elif moi and moi not in tuple(NHAN[phan]):
        raise ValueError(f"{ten_vi_tri(vi_tri)} không có lựa chọn '{moi}'.")
    return moi


def dat_gia_tri(bai, vi_tri, moi, dap_an, tra_hs=None):
    """Ghi giá trị người chấm chọn rồi tính lại điểm; chọn lại đúng giá trị đang có nghĩa là xác nhận máy đọc đúng.

    tra_hs(sbd) trả thông tin học sinh, bỏ trống khi không nạp danh sách. Giá trị sai thì báo ValueError và
    giữ nguyên bài.
    """
    moi = _chuan_hoa(vi_tri, moi, dap_an)
    cu, n = gia_tri(bai, vi_tri), nghi_ngo_tai(bai, vi_tri)
    if n:
        n["xong"] = True
    if moi != cu:
        if moi == bai["MayDoc"].setdefault(vi_tri, cu):
            del bai["MayDoc"][vi_tri]
        phan, i = vi_tri
        if phan == "MADE":
            bai["MaDe"] = moi
        elif phan == "SBD":
            bai["SBD"] = moi
            if tra_hs:
                bai.update(tra_hs(moi))
                if not bai["HoTen"]:
                    _nghi_sbd_la(bai, f"SBD '{moi}' không có trong danh sách HS")
        else:
            bai[_COT_DAP_AN[phan]][i] = moi
    _cap_nhat(bai, dap_an)


def _nghi_sbd_la(bai, loi):
    khac = [n for n in bai["NghiNgo"] if n["vi_tri"] != SBD]
    khac.append({"vi_tri": SBD, "loi": [loi], "ghi_chu": [loi], "xong": False})
    bai["NghiNgo"] = sorted(khac, key=lambda n: _khoa_xep(n["vi_tri"]))


def xac_nhan(bai, vi_tri, dap_an):
    """Người chấm đã so với phiếu và thấy máy đọc đúng."""
    if vi_tri is None:
        nghi_ngo_tai(bai, None)["xong"] = True
        _cap_nhat(bai, dap_an)
    else:
        dat_gia_tri(bai, vi_tri, gia_tri(bai, vi_tri), dap_an)


def _cap_nhat(bai, dap_an):
    khoa = dap_an.get(bai["MaDe"])
    if khoa:  # chưa có mã đề đúng thì bài vẫn 0 điểm như lúc chấm
        bai.update(rescore_from_answers(bai["P1_Ans"], bai["P2_Ans"], bai["P3_Ans"], khoa, **bai["CauHinh"]))
    con_lai = [n for n in bai["NghiNgo"] if not n["xong"]]
    da_sua = [f"{_ten_ngan(v)} {hien_gia_tri(v, cu)}→{hien_gia_tri(v, gia_tri(bai, v))}"
              for v, cu in sorted(bai["MayDoc"].items(), key=lambda m: _khoa_xep(m[0]))]
    da_xem, khong_tinh = [], []
    for v in (n["vi_tri"] for n in bai["NghiNgo"] if n["xong"] and n["vi_tri"] not in bai["MayDoc"]):
        (da_xem if v is None or gia_tri(bai, v) else khong_tinh).append(_ten_ngan(v))
    ghi_chu = [g for n in con_lai for g in n["ghi_chu"]]
    if da_sua:
        ghi_chu.append("Sửa tay: " + ", ".join(da_sua))
    if da_xem:
        ghi_chu.append("Đã xem: " + ", ".join(da_xem))
    if khong_tinh:
        ghi_chu.append("Không tính điểm: " + ", ".join(khong_tinh))
    bai["GhiChu"] = "; ".join(ghi_chu)
    bai["TrangThai"] = "OK" if khoa and not con_lai else CAN_XEM


# --- Vị trí trên ảnh phiếu đã nắn (2000 x 2800) ---

def cac_vi_tri(bai):
    return [SBD, MADE] + [(phan, i) for phan, cot in _COT_DAP_AN.items() for i in range(len(bai[cot]))]


def khung(vi_tri, mau_phieu):
    """Khung (x1, y1, x2, y2) của một vị trí, hoặc None nếu mẫu phiếu không có chỗ đó."""
    mau = TEMPLATE_PROFILES[mau_phieu]
    phan, i = vi_tri
    if phan in ("SBD", "MADE"):
        return mau[phan.lower()]
    cac_hop, so_hang = {"P1": (mau["p1_cols"], mau["p1_rows_per_col"]),
                        "P2": (mau["p2_boxes"], 4), "P3": (mau["p3_boxes"], 1)}[phan]
    if i // so_hang >= len(cac_hop):
        return None
    x1, y1, x2, y2 = cac_hop[i // so_hang]
    cao = (y2 - y1) / so_hang
    return x1, y1 + i % so_hang * cao, x2, y1 + (i % so_hang + 1) * cao


def vi_tri_tai(x, y, bai):
    for v in cac_vi_tri(bai):
        k = khung(v, bai["MauPhieu"])
        if k and k[0] <= x <= k[2] and k[1] <= y <= k[3]:
            return v
    return None


def cac_o_da_doc(bai):
    """(vị trí, cột, x, y, bán kính) của từng ô đang được tính là đã tô; cột luôn là 0 với Phần I và II.

    Phần III không có vì lõi chỉ trả chuỗi đáp án, không cho biết ký tự nằm ở cột nào.
    """
    mau = TEMPLATE_PROFILES[bai["MauPhieu"]]
    ket_qua = []
    for v in cac_vi_tri(bai):
        k, gt, phan = khung(v, bai["MauPhieu"]), gia_tri(bai, v), v[0]
        if not k or not gt or phan == "P3":
            continue
        x1, y1, x2, y2 = k
        if phan in NHAN:
            rong, cao = (x2 - x1) / len(NHAN[phan]), y2 - y1
            o = [(0, NHAN[phan].index(gt), 0)]
        else:
            so_cot = mau["sbd_digits" if phan == "SBD" else "made_digits"]
            if len(gt) != so_cot:
                continue
            rong, cao = (x2 - x1) / so_cot, (y2 - y1) / 10
            o = [(c, c, int(s)) for c, s in enumerate(gt) if s.isdigit()]
        for ten_cot, cot, hang in o:
            ket_qua.append((v, ten_cot, x1 + (cot + 0.5) * rong, y1 + (hang + 0.5) * cao, 0.42 * min(rong, cao)))
    return ket_qua
