"""Kỳ chấm: lưu trên máy, chấm từng ảnh, xử lý trùng số báo danh, sửa bài và xuất Excel.

Mỗi kỳ là một thư mục <goc>/ky/<id>/ gồm ky.json và anh/<id bài>.jpg.
"""
import json
import os
import re
import shutil
import unicodedata
import uuid
import zipfile
from datetime import datetime

import cv2

from anh_chup import AnhKhongDat, chuan_hoa_anh, ghi_file, nen_jpeg
from du_lieu import (export_score_distribution, kiem_tra_dap_an, load_answer_keys, load_student_list,
                     normalize_sbd, xuat_bang_diem)
from omr_engine import crop_header_preview, grade_sheet, rescore_from_answers

NGUONG_DO_DAM = 0.28  # mặc định của bản Windows
CAN_KIEM_TRA = "CẦN KIỂM TRA"
KHONG_CO_HS = {"HoTen": "", "Lop": "", "NgaySinh": "", "PhongThi": ""}
GIOI_HAN = {"p1_count": ("I", 40), "p2_count": ("II", 4), "p3_count": ("III", 6)}


# ---------------------------------------------------------------- lưu trữ

def _thu_muc(goc, ky_id):
    d = os.path.join(goc, "ky", ky_id)
    if not re.fullmatch(r"[0-9a-f]{12}", ky_id) or not os.path.isfile(os.path.join(d, "ky.json")):
        raise ValueError("Không tìm thấy kỳ chấm này.")
    return d


def _doc(goc, ky_id):
    with open(os.path.join(_thu_muc(goc, ky_id), "ky.json"), encoding="utf-8") as f:
        return json.load(f)


def _ghi(goc, ky):
    """Ghi ra file tạm rồi mới thay file cũ, để tắt máy giữa chừng cũng không hỏng dữ liệu."""
    dich = os.path.join(goc, "ky", ky["id"], "ky.json")
    tam = dich + ".tam"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(ky, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tam, dich)


def _file_anh(goc, ky_id, bai_id):
    return os.path.join(goc, "ky", ky_id, "anh", bai_id + ".jpg")


def _xoa_anh(goc, ky_id, bai_id):
    try:
        os.remove(_file_anh(goc, ky_id, bai_id))
    except FileNotFoundError:
        pass


# ---------------------------------------------------------------- kỳ chấm

def tao_ky(goc, ten, cau_hinh, dap_an, ds_hs=None):
    ten = ten.strip()
    if not ten:
        raise ValueError("Hãy nhập tên kỳ chấm.")
    for khoa, (phan, toi_da) in GIOI_HAN.items():
        if not 0 <= cau_hinh[khoa] <= toi_da:
            raise ValueError(f"Số câu Phần {phan} phải từ 0 đến {toi_da}.")
    for f in filter(None, (dap_an, ds_hs)):
        if not zipfile.is_zipfile(f):
            raise ValueError("Không mở được file Excel này. Hãy chọn file .xlsx.")

    so_cau = [cau_hinh[k] for k in GIOI_HAN]
    canh_bao = kiem_tra_dap_an(dap_an, *so_cau)
    khoa_dap_an = {
        ma: {p: k[p] for p in ("P1", "P2", "P3")} for ma, k in load_answer_keys(dap_an, *so_cau).items()
    }
    hoc_sinh = load_student_list(ds_hs) if ds_hs else {}
    so_hs = len({id(hs) for hs in hoc_sinh.values()})
    if ds_hs and not so_hs:
        raise ValueError("File danh sách không có học sinh nào.")

    ky = {
        "id": uuid.uuid4().hex[:12], "ten": ten,
        "ngay_tao": datetime.now().isoformat(timespec="seconds"),
        "cau_hinh": cau_hinh, "dap_an": khoa_dap_an, "hoc_sinh": hoc_sinh, "bai": [], "cho": [],
    }
    os.makedirs(os.path.join(goc, "ky", ky["id"], "anh"))
    _ghi(goc, ky)
    return {"id": ky["id"], "canh_bao": canh_bao, "so_ma_de": len(khoa_dap_an), "so_hs": so_hs}


def danh_sach_ky(goc):
    d = os.path.join(goc, "ky")
    ra = []
    for ky_id in os.listdir(d) if os.path.isdir(d) else []:
        try:
            ky = _doc(goc, ky_id)
        except ValueError:  # thư mục đang tạo dở
            continue
        bai = _hien(goc, ky)
        ra.append({
            "id": ky["id"], "ten": ky["ten"], "ngay_tao": ky["ngay_tao"], "so_bai": len(bai),
            "so_can_kiem_tra": sum(b["TrangThai"] != "OK" for b in bai),
        })
    return sorted(ra, key=lambda k: k["ngay_tao"], reverse=True)


def xoa_ky(goc, ky_id):
    shutil.rmtree(_thu_muc(goc, ky_id))


# ---------------------------------------------------------------- bài

def _sbd_ro(sbd):
    return bool(sbd) and "?" not in sbd


def _hien(goc, ky):
    """Bài như người dùng thấy: thêm đường dẫn ảnh và cảnh báo trùng SBD tính tại chỗ."""
    dem = {}
    for b in ky["bai"]:
        dem[b["SBD"]] = dem.get(b["SBD"], 0) + 1
    ra = []
    for b in ky["bai"]:
        b = {**b, "FilePath": _file_anh(goc, ky["id"], b["id"])}
        if _sbd_ro(b["SBD"]) and dem[b["SBD"]] > 1:
            b["TrangThai"] = CAN_KIEM_TRA
            b["GhiChu"] = "; ".join(filter(None, [b["GhiChu"], "Trùng SBD với bài khác"]))
        ra.append(b)
    return ra


def _mot_bai(goc, ky, bai_id):
    return next(b for b in _hien(goc, ky) if b["id"] == bai_id)


def _tra_hoc_sinh(ky, sbd):
    khoa = normalize_sbd(sbd)
    return ky["hoc_sinh"].get(khoa) or ky["hoc_sinh"].get(khoa.lstrip("0")) or KHONG_CO_HS


def _tham_so_diem(ky):
    ch = ky["cau_hinh"]
    # JSON biến khóa số thành chuỗi nên lưu danh sách 4 mức điểm rồi dựng lại bảng ở đây.
    return {
        **{k: ch[k] for k in ("p1_count", "p2_count", "p3_count", "p1_weight", "p3_weight")},
        "p2_score_map": dict(enumerate([0.0, *ch["p2_diem"]])),
    }


def _diem(ky, bai, ma_de):
    khoa = ky["dap_an"].get(ma_de, {"P1": [], "P2": [], "P3": []})
    return rescore_from_answers(bai["P1_Ans"], bai["P2_Ans"], bai["P3_Ans"], khoa, **_tham_so_diem(ky))


def _bai_cu(ky, sbd):
    return next((b for b in ky["bai"] if _sbd_ro(sbd) and b["SBD"] == sbd), None)


def _doc_phieu(ky, tep, bw_mode):
    return grade_sheet(tep, ky["dap_an"], 10.0, NGUONG_DO_DAM, bw_mode=bw_mode, **_tham_so_diem(ky))


def _o_khong_ro(ky, o_mo):
    """Các phần cần đọc mà không thấy rõ ô tròn (lóa sáng, mờ, bị che)."""
    ch = ky["cau_hinh"]
    can_doc = {"sbd": "SBD", "made": "mã đề"}
    can_doc.update({f"p1_{i}": "Phần I" for i in range(-(-ch["p1_count"] // 10))})
    can_doc.update({f"p2_{i}": "Phần II" for i in range(ch["p2_count"])})
    can_doc.update({f"p3_{i}": "Phần III" for i in range(ch["p3_count"])})
    return sorted({can_doc[v] for v in o_mo if v in can_doc})


def _doc_khac_sau_khi_can(ky, kq, chuan, dich):
    """Ảnh scan được chấm y như bản Windows. Nhưng lõi đọc lệch tâm ô vài phần mười mm nên có thể sót ô đã
    tô; đọc lại trên bản đã căn, trả các chỗ khác nhau để người chấm xem."""
    if not chuan.la_scan:
        return []
    tam = dich + ".tam"
    try:
        ghi_file(tam, nen_jpeg(chuan.ban_can))
        lai = _doc_phieu(ky, tam, False)
    finally:
        if os.path.exists(tam):
            os.remove(tam)
    khac = [ten for ten, k in (("SBD", "SBD"), ("mã đề", "MaDe")) if lai[k] != kq[k]]
    khac += [f"I.{i + 1}" for i, (a, b) in enumerate(zip(kq["P1"], lai["P1"])) if a != b]
    khac += [f"II.{i // 4 + 1}{'abcd'[i % 4]}" for i, (a, b) in enumerate(zip(kq["P2"], lai["P2"])) if a != b]
    khac += [f"III.{i + 1} (có thể là {b or 'bỏ trống'})" for i, (a, b) in enumerate(zip(kq["P3"], lai["P3"])) if a != b]
    return khac


def _ghi_trang_thai(bai, trang_thai, ghi_chu):
    """Đặt trạng thái và ghi chú, kèm các chỗ máy đọc chưa chắc còn trong bai["nghi_ngo"]."""
    mo, khac = bai["nghi_ngo"]["mo"], bai["nghi_ngo"]["khac"]
    if mo:
        ghi_chu = [*ghi_chu, f"Không thấy rõ ô tròn ở {', '.join(mo)}, hãy so với phiếu"]
    if khac:
        ghi_chu = [*ghi_chu, f"Đọc chưa chắc: {', '.join(khac)}, hãy so với phiếu"]
    bai["TrangThai"] = CAN_KIEM_TRA if mo or khac else trang_thai
    bai["GhiChu"] = "; ".join(filter(None, ghi_chu))


def cham_anh(goc, ky_id, anh, giam=1):
    ky = _doc(goc, ky_id)
    bai_id = uuid.uuid4().hex[:12]
    dich = _file_anh(goc, ky_id, bai_id)
    try:
        chuan = chuan_hoa_anh(anh, dich, giam)
    except AnhKhongDat as loi:
        return {"ket_qua": "TU_CHOI", "bai": None, "trung_voi": None, "ly_do": str(loi)}

    try:
        # Ảnh chụp đã được khử nền xám nên không cần chế độ photocopy, vốn dễ đọc ra ô không tô.
        kq = _doc_phieu(ky, dich, ky["cau_hinh"]["bw_mode"] and chuan.la_scan)
        hs = _tra_hoc_sinh(ky, kq["SBD"])
        ghi_chu = [kq["GhiChu"]]
        trang_thai = kq["TrangThai"]
        if ky["hoc_sinh"] and _sbd_ro(kq["SBD"]) and not hs["HoTen"]:
            ghi_chu.append(f"SBD '{kq['SBD']}' không có trong danh sách HS")
            trang_thai = CAN_KIEM_TRA
        bai = {
            "id": bai_id, "SBD": kq["SBD"], **hs, "MaDe": kq["MaDe"],
            "TenFile": os.path.basename(anh),
            "P1_Ans": kq["P1"], "P2_Ans": kq["P2"], "P3_Ans": kq["P3"],
            "nghi_ngo": {"mo": _o_khong_ro(ky, chuan.o_mo), "khac": _doc_khac_sau_khi_can(ky, kq, chuan, dich)},
        }
        _ghi_trang_thai(bai, trang_thai, ghi_chu)
        bai.update(_diem(ky, bai, bai["MaDe"]))

        cu = _bai_cu(ky, bai["SBD"])
        ky["cho" if cu else "bai"].append(bai)
        _ghi(goc, ky)
    except BaseException:
        _xoa_anh(goc, ky_id, bai_id)
        raise
    if cu:
        return {"ket_qua": "TRUNG", "bai": {**bai, "FilePath": dich}, "trung_voi": _mot_bai(goc, ky, cu["id"]),
                "ly_do": ""}
    return {"ket_qua": "DA_LUU", "bai": _mot_bai(goc, ky, bai_id), "trung_voi": None, "ly_do": ""}


def danh_sach_cho(goc, ky_id):
    """Các bài trùng SBD còn chờ người dùng quyết. Bài hết trùng (do sửa bài cũ) được lưu luôn."""
    ky = _doc(goc, ky_id)
    het_trung = [b for b in ky["cho"] if not _bai_cu(ky, b["SBD"])]
    if het_trung:
        ky["bai"].append(het_trung[0])
        ky["cho"].remove(het_trung[0])
        _ghi(goc, ky)
        return danh_sach_cho(goc, ky_id)
    return [
        {"bai": {**b, "FilePath": _file_anh(goc, ky_id, b["id"])},
         "trung_voi": _mot_bai(goc, ky, _bai_cu(ky, b["SBD"])["id"])}
        for b in ky["cho"]
    ]


def xu_ly_trung(goc, ky_id, cho_id, cach):
    if cach not in ("THAY", "GIU_CA_HAI", "BO"):
        raise ValueError(f"Không hiểu cách xử lý '{cach}'.")
    ky = _doc(goc, ky_id)
    moi = next((b for b in ky["cho"] if b["id"] == cho_id), None)
    if moi is None:
        raise ValueError("Bài này đã được xử lý.")
    ky["cho"].remove(moi)
    bo = moi if cach == "BO" else None
    if cach == "THAY":
        bo = _bai_cu(ky, moi["SBD"])
        if bo:
            ky["bai"].remove(bo)
    if cach != "BO":
        ky["bai"].append(moi)
    _ghi(goc, ky)
    if bo:
        _xoa_anh(goc, ky_id, bo["id"])
    return None if cach == "BO" else _mot_bai(goc, ky, cho_id)


def _khong_dau(s):
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return "".join(c for c in s if not unicodedata.combining(c))


def danh_sach_bai(goc, ky_id, tim="", chi_can_kiem_tra=False):
    tim = _khong_dau(tim.strip())
    return [
        b for b in _hien(goc, _doc(goc, ky_id))
        if not (chi_can_kiem_tra and b["TrangThai"] == "OK")
        and (tim in b["SBD"] or tim in _khong_dau(b["HoTen"]))
    ]


def sua_bai(goc, ky_id, bai_id, sbd, ma_de):
    ky = _doc(goc, ky_id)
    bai = next((b for b in ky["bai"] if b["id"] == bai_id), None)
    if bai is None:
        raise ValueError("Không tìm thấy bài này.")
    sbd, ma_de = sbd.strip(), ma_de.strip()
    if not re.fullmatch(r"[0-9]{1,8}", sbd):
        raise ValueError("Số báo danh chỉ gồm chữ số, tối đa 8 số.")
    sbd = normalize_sbd(sbd)
    if ma_de.isdigit() and len(ma_de) < 4:
        ma_de = ma_de.zfill(4)
    if ma_de not in ky["dap_an"]:
        raise ValueError(f"Mã đề '{ma_de}' chưa có trong file đáp án.")

    nghi_ngo = bai["nghi_ngo"]
    if (sbd, ma_de) == (bai["SBD"], bai["MaDe"]) and any(nghi_ngo.values()):
        ghi_chu, con_lai = ["Đã đối chiếu với phiếu"], {k: [] for k in nghi_ngo}
    else:  # sửa số báo danh, mã đề chưa có nghĩa là đã xem các câu trả lời
        ghi_chu = ["Đã sửa thủ công trên phần mềm"]
        con_lai = {k: [cho for cho in v if cho not in ("SBD", "mã đề")] for k, v in nghi_ngo.items()}
    trang_thai = "OK"
    hs = _tra_hoc_sinh(ky, sbd)
    if ky["hoc_sinh"] and not hs["HoTen"]:
        trang_thai = CAN_KIEM_TRA
        ghi_chu.append(f"SBD '{sbd}' không có trong danh sách HS")
    bai.update({"SBD": sbd, **hs, "MaDe": ma_de, "nghi_ngo": con_lai})
    _ghi_trang_thai(bai, trang_thai, ghi_chu)
    bai.update(_diem(ky, bai, ma_de))
    _ghi(goc, ky)
    return _mot_bai(goc, ky, bai_id)


def xoa_bai(goc, ky_id, bai_id):
    ky = _doc(goc, ky_id)
    con_lai = [b for b in ky["bai"] if b["id"] != bai_id]
    if len(con_lai) == len(ky["bai"]):
        raise ValueError("Không tìm thấy bài này.")
    ky["bai"] = con_lai
    _ghi(goc, ky)
    _xoa_anh(goc, ky_id, bai_id)


def cat_anh_sbd(goc, ky_id, bai_id, dich):
    """Cắt vùng số báo danh và mã đề của phiếu ra file riêng để người chấm đối chiếu khi sửa."""
    if not any(b["id"] == bai_id for b in _doc(goc, ky_id)["bai"]):
        raise ValueError("Không tìm thấy bài này.")
    cat = crop_header_preview(_file_anh(goc, ky_id, bai_id), max_width=620)
    with open(dich, "wb") as f:
        f.write(cv2.imencode(".jpg", cat)[1].tobytes())


def xuat(goc, ky_id, loai, dich):
    ky = _doc(goc, ky_id)
    bai = _hien(goc, ky)
    if not bai:
        raise ValueError("Chưa có bài nào để xuất.")
    if loai == "BANG_DIEM":
        xuat_bang_diem(bai, bool(ky["hoc_sinh"]), dich)
    elif loai == "PHO_DIEM":
        export_score_distribution(bai, dich)
    else:
        raise ValueError(f"Không có loại xuất '{loai}'.")
