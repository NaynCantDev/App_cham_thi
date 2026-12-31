"""Kỳ chấm: lưu trên máy, chấm từng ảnh, xử lý trùng số báo danh, xem lại và sửa từng câu, xuất Excel.

Mỗi kỳ là một thư mục <goc>/ky/<id>/ gồm ky.json và anh/<id bài>.jpg (phiếu đã nắn phẳng, 2000x2800).
Chỗ nghi ngờ, sửa đáp án và tính lại điểm dùng chung xem_lai.py với bản Windows.
"""
import json
import os
import re
import shutil
import unicodedata
import uuid
import zipfile
from datetime import datetime
from pathlib import Path

import xem_lai
from anh_chup import AnhKhongDat, doc_phieu, doc_phieu_1_0, ghi_phieu
from du_lieu import (export_score_distribution, kiem_tra_dap_an, load_answer_keys, load_student_list,
                     normalize_sbd, xuat_bang_diem)
from omr_engine import grade_sheet, rescore_from_answers

NGUONG_DO_DAM = 0.28  # mặc định của bản Windows
MAU_PHIEU = "bgd_2025"
CAN_KIEM_TRA = xem_lai.CAN_XEM
CA_PHIEU = "CA_PHIEU"
KHONG_CO_HS = {"HoTen": "", "Lop": "", "NgaySinh": "", "PhongThi": ""}
GIOI_HAN = {"p1_count": ("I", 40), "p2_count": ("II", 8), "p3_count": ("III", 6)}


# ---------------------------------------------------------------- lưu trữ

def _thu_muc(goc, ky_id):
    d = os.path.join(goc, "ky", ky_id)
    if not re.fullmatch(r"[0-9a-f]{12}", ky_id) or not os.path.isfile(os.path.join(d, "ky.json")):
        raise ValueError("Không tìm thấy kỳ chấm này.")
    return d


def _doc(goc, ky_id):
    with open(os.path.join(_thu_muc(goc, ky_id), "ky.json"), encoding="utf-8") as f:
        ky = json.load(f)
    cau_hinh = _tham_so_diem(ky)
    for bai in ky["bai"] + ky["cho"]:
        if "nghi_ngo" in bai:
            _tu_ban_1_0(bai)
        else:
            for n in bai["NghiNgo"]:
                n["vi_tri"] = n["vi_tri"] and tuple(n["vi_tri"])
            bai["MayDoc"] = {tuple(v): cu for v, cu in bai["MayDoc"]}
        bai.update(CauHinh=cau_hinh, MauPhieu=MAU_PHIEU)
    return ky


def _dong_goi(bai):
    """Bài ở dạng ghi được ra JSON: khóa của MayDoc là vị trí, CauHinh lấy lại được từ kỳ chấm."""
    bai = {k: v for k, v in bai.items() if k not in ("CauHinh", "MauPhieu")}
    return {**bai, "MayDoc": list(bai["MayDoc"].items())}


def _tu_ban_1_0(bai):
    """Bản 1.0 chỉ ghi tên các chỗ nghi ngờ. Điểm, câu trả lời và trạng thái giữ nguyên như đã lưu."""
    khac = bai.pop("nghi_ngo")["khac"]
    ghi_chu, can_xem = bai["GhiChu"], bai["TrangThai"] != "OK"
    nghi = []
    if can_xem:
        nghi = [g for g in ghi_chu.split("; ") if not g.startswith(("Đã sửa", "Đã đối chiếu", "Đọc chưa chắc"))]
        for cho in khac:
            ten, _, co_the = cho.partition(" ")
            phan, _, cau = ten.partition(".")
            dau = f"P{len(phan)}.C{cau}" if cau else {"SBD": "SBD"}.get(cho, "Mã đề")
            nghi.append(f"{dau}: " + " ".join(filter(None, ["đọc chưa chắc", co_the if cau else ""])))
    bai["GhiChu"] = "; ".join(nghi)
    xem_lai.gan_du_lieu_xem_lai(bai, MAU_PHIEU, None, [])
    bai["GhiChu"] = ghi_chu


def _ghi(goc, ky):
    """Ghi ra file tạm rồi mới thay file cũ, để tắt máy giữa chừng cũng không hỏng dữ liệu."""
    ky = {**ky, "bai": [_dong_goi(b) for b in ky["bai"]], "cho": [_dong_goi(b) for b in ky["cho"]]}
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


def _hien_bai(goc, ky, bai):
    """Phần của một bài mà giao diện cần."""
    rieng = ("NghiNgo", "MayDoc", "CauHinh", "MauPhieu", "anh_phang")
    return {**{k: v for k, v in bai.items() if k not in rieng}, "FilePath": _file_anh(goc, ky["id"], bai["id"]),
            "SoChuaCham": xem_lai.so_cau_chua_cham(bai), "TrungSBD": False}


def _hien(goc, ky):
    """Mọi bài như người dùng thấy, thêm cảnh báo trùng SBD tính tại chỗ."""
    dem = {}
    for b in ky["bai"]:
        dem[b["SBD"]] = dem.get(b["SBD"], 0) + 1
    ra = []
    for b in ky["bai"]:
        b = _hien_bai(goc, ky, b)
        if _sbd_ro(b["SBD"]) and dem[b["SBD"]] > 1:
            b["TrungSBD"], b["TrangThai"] = True, CAN_KIEM_TRA
            b["GhiChu"] = "; ".join(filter(None, [b["GhiChu"], "Trùng SBD với bài khác"]))
        ra.append(b)
    return ra


def _mot_bai(goc, ky, bai_id):
    return next(b for b in _hien(goc, ky) if b["id"] == bai_id)


def _tim_bai(ky, bai_id):
    bai = next((b for b in ky["bai"] if b["id"] == bai_id), None)
    if bai is None:
        raise ValueError("Không tìm thấy bài này.")
    return bai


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


def cham_anh(goc, ky_id, anh, giam=1):
    ky = _doc(goc, ky_id)
    bai_id = uuid.uuid4().hex[:12]
    dich = _file_anh(goc, ky_id, bai_id)
    try:
        phieu = doc_phieu(anh, giam)
        ghi_phieu(dich, phieu.anh)
    except AnhKhongDat as loi:
        return {"ket_qua": "TU_CHOI", "bai": None, "trung_voi": None, "ly_do": str(loi)}

    try:
        kq = grade_sheet(anh, ky["dap_an"], 10.0, NGUONG_DO_DAM, phieu=phieu, **_tham_so_diem(ky))
        hs = _tra_hoc_sinh(ky, kq["SBD"])
        ghi_chu, trang_thai = kq["GhiChu"], kq["TrangThai"]
        if ky["hoc_sinh"] and _sbd_ro(kq["SBD"]) and not hs["HoTen"]:
            ghi_chu = "; ".join(filter(None, [ghi_chu, f"SBD '{kq['SBD']}' không có trong danh sách HS"]))
            trang_thai = CAN_KIEM_TRA
        bai = {
            "id": bai_id, "SBD": kq["SBD"], **hs, "MaDe": kq["MaDe"], "TenFile": os.path.basename(anh),
            "P1_Ans": kq["P1"], "P2_Ans": kq["P2"], "P3_Ans": kq["P3"],
            "TrangThai": trang_thai, "GhiChu": ghi_chu, "anh_phang": True,
        }
        bai.update(_diem(ky, bai, bai["MaDe"]))
        xem_lai.gan_du_lieu_xem_lai(bai, MAU_PHIEU, _tham_so_diem(ky), kq["Highlights"])

        cu = _bai_cu(ky, bai["SBD"])
        ky["cho" if cu else "bai"].append(bai)
        _ghi(goc, ky)
    except BaseException:
        _xoa_anh(goc, ky_id, bai_id)
        raise
    if cu:
        return {"ket_qua": "TRUNG", "bai": _hien_bai(goc, ky, bai), "trung_voi": _mot_bai(goc, ky, cu["id"]), "ly_do": ""}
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
        {"bai": _hien_bai(goc, ky, b), "trung_voi": _mot_bai(goc, ky, _bai_cu(ky, b["SBD"])["id"])}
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


# ---------------------------------------------------------------- xem lại một bài

def _trang_thai_cho(bai, vi_tri):
    n = xem_lai.nghi_ngo_tai(bai, vi_tri)
    if n and not n["xong"]:
        return "NGHI"
    return "DA_SUA" if vi_tri in bai["MayDoc"] else "DA_XEM" if n else "DA_DOC"


def _chi_tiet(goc, ky, bai):
    """Bài kèm từng chỗ trên phiếu: máy đọc ra gì, còn nghi ngờ gì, nằm ở khung nào."""
    co_khung = bai["anh_phang"]
    chua_cham = set(xem_lai.chua_cham(bai))
    ca_phieu = [None] if xem_lai.nghi_ngo_tai(bai, None) else []
    cho = []
    for v in ca_phieu + xem_lai.cac_vi_tri(bai):
        n = xem_lai.nghi_ngo_tai(bai, v)
        gt = xem_lai.gia_tri(bai, v) if v else ""
        cho.append({
            "phan": v[0] if v else CA_PHIEU, "so": v[1] if v else 0, "ten": xem_lai.ten_vi_tri(v), "gia_tri": gt,
            "hien": xem_lai.hien_gia_tri(v, gt) if v else "", "trang_thai": _trang_thai_cho(bai, v),
            "ly_do": "; ".join(n["loi"]) if n else "", "chua_cham": v in chua_cham,
            "may_doc": xem_lai.hien_gia_tri(v, bai["MayDoc"][v]) if v in bai["MayDoc"] else None,
            "khung": xem_lai.khung(v, MAU_PHIEU) if v and co_khung else None,
        })
    o = [(x, y, r) for _, _, x, y, r in xem_lai.cac_o_da_doc(bai)] if co_khung else []
    return {"bai": _mot_bai(goc, ky, bai["id"]), "cho": cho, "o_da_doc": o}


def _nan_anh_cu(goc, ky, bai):
    """Ảnh của bản 1.0 còn lề hoặc là file quét gốc: đổi một lần sang ảnh phẳng cho khớp khung từng câu."""
    tep = _file_anh(goc, ky["id"], bai["id"])
    try:
        ghi_phieu(tep + ".tam", doc_phieu_1_0(tep))
        os.replace(tep + ".tam", tep)
        bai["anh_phang"] = True
    except (AnhKhongDat, OSError):  # vẫn xem và sửa được, chỉ không có khung
        bai["anh_phang"] = False
    _ghi(goc, ky)


def chi_tiet_bai(goc, ky_id, bai_id):
    ky = _doc(goc, ky_id)
    bai = _tim_bai(ky, bai_id)
    if "anh_phang" not in bai:
        _nan_anh_cu(goc, ky, bai)
    return _chi_tiet(goc, ky, bai)


def _vi_tri(bai, phan, so):
    if phan == CA_PHIEU:
        return None
    if (phan, so) not in xem_lai.cac_vi_tri(bai):
        raise ValueError("Không có câu này trong đề.")
    return phan, so


def dat_gia_tri(goc, ky_id, bai_id, phan, so, gia_tri):
    """Ghi đáp án, SBD hoặc mã đề do người chấm chọn, tính lại điểm rồi trả bài như chi_tiet_bai."""
    ky = _doc(goc, ky_id)
    bai = _tim_bai(ky, bai_id)
    vi_tri = _vi_tri(bai, phan, so)
    if vi_tri == xem_lai.SBD:
        if not re.fullmatch(r"[0-9]{1,8}", gia_tri.strip()):
            raise ValueError("Số báo danh chỉ gồm chữ số, tối đa 8 số.")
        gia_tri = normalize_sbd(gia_tri)
    tra_hs = (lambda sbd: _tra_hoc_sinh(ky, sbd)) if ky["hoc_sinh"] else None
    xem_lai.dat_gia_tri(bai, vi_tri, gia_tri, ky["dap_an"], tra_hs)
    _ghi(goc, ky)
    return _chi_tiet(goc, ky, bai)


def xac_nhan(goc, ky_id, bai_id, phan, so):
    """Người chấm đã so với phiếu và giữ như máy đọc; câu chưa chấm thì thành không tính điểm."""
    ky = _doc(goc, ky_id)
    bai = _tim_bai(ky, bai_id)
    xem_lai.xac_nhan(bai, _vi_tri(bai, phan, so), ky["dap_an"])
    _ghi(goc, ky)
    return _chi_tiet(goc, ky, bai)


def xoa_bai(goc, ky_id, bai_id):
    ky = _doc(goc, ky_id)
    ky["bai"].remove(_tim_bai(ky, bai_id))
    _ghi(goc, ky)
    _xoa_anh(goc, ky_id, bai_id)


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
