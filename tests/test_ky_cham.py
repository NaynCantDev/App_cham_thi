import importlib
import json
import os
from pathlib import Path

import cv2
import numpy as np
import openpyxl
import pytest

import ky_cham
import omr_engine
from phieu_gia import LE, MA_DE, P1, P2, P2_8, P3, SBD, cham_to, chup_gia, ghi_anh, ve_phieu

TOAN = {"p1_count": 12, "p1_weight": 0.25, "p2_count": 4, "p2_diem": [0.1, 0.25, 0.5, 1.0],
        "p3_count": 6, "p3_weight": 0.5}
SBD_2 = "12345679"


@pytest.fixture(scope="module")
def anh(tmp_path_factory):
    """Các ảnh phiếu dùng chung: vẽ một lần cho nhanh."""
    d = tmp_path_factory.mktemp("anh")

    def chup(ten, **kw):
        return ghi_anh(d / ten, chup_gia(ve_phieu(**kw)))

    # Câu I.2 (đúng là B) tô thêm A, ý II.2a tô cả hai, câu III.5 cột đầu tô thêm số 7.
    to_sai = ve_phieu()
    for vung, cot, hang in (("p1_0", 0, 1), ("p2_1", 1, 0), ("p3_4", 0, 9)):
        cham_to(to_sai, vung, cot, hang)

    return {
        "scan": ghi_anh(d / "scan.jpg", ve_phieu()),
        "chup": chup("chup.jpg"),
        "sai_1": chup("sai1.jpg", p1=["A"] + P1[1:]),
        "em_2": chup("em2.jpg", sbd=SBD_2),
        "ma_la": chup("mala.jpg", ma_de="9999"),
        "mo_sbd": chup("mosbd.jpg", sbd="1234 678"),
        "to_sai": ghi_anh(d / "tosai.jpg", chup_gia(to_sai)),
        "hong": ghi_anh(d / "hong.jpg", ve_phieu()[300:, 300:]),
    }


@pytest.fixture
def goc(tmp_path):
    return str(tmp_path / "du_lieu")


@pytest.fixture
def dap_an(file_dap_an):
    dung = {f"P1.{i + 1}": v for i, v in enumerate(P1)}
    dung |= {f"P2.{i // 4 + 1}{'abcd'[i % 4]}": v for i, v in enumerate(P2)}
    dung |= {f"P3.{i + 1}": v for i, v in enumerate(P3)}
    # mã 0103 giống 0102 nhưng sai câu 1 để kiểm tra việc tính lại điểm
    sua = {(MA_DE, c): v for c, v in dung.items()} | {("0103", c): v for c, v in dung.items()}
    sua["0103", "P1.1"] = "A"
    return file_dap_an(ma_de=[MA_DE, "0103"], sua=sua)


@pytest.fixture
def ky(goc, dap_an, file_hoc_sinh):
    hs = file_hoc_sinh([[SBD, "Nguyễn Văn An", "12A1", "01/02/2008", "1"],
                        [SBD_2, "Trần Thị Bình", "12A2", "03/04/2008", "2"]])
    return ky_cham.tao_ky(goc, "Thi thử Toán", TOAN, dap_an, hs)["id"]


def test_tao_ky_tra_ve_thong_tin(goc, dap_an):
    kq = ky_cham.tao_ky(goc, "  Thi thử  ", TOAN, dap_an)
    assert (kq["so_ma_de"], kq["so_hs"], kq["canh_bao"]) == (2, 0, [])
    [k] = ky_cham.danh_sach_ky(goc)
    assert (k["id"], k["ten"], k["so_bai"], k["so_can_kiem_tra"]) == (kq["id"], "Thi thử", 0, 0)


def test_ten_ky_khong_duoc_trong(goc, dap_an):
    with pytest.raises(ValueError, match="tên kỳ chấm"):
        ky_cham.tao_ky(goc, "   ", TOAN, dap_an)


def test_dap_an_sai_khong_tao_ky(goc, file_dap_an):
    with pytest.raises(ValueError, match="thiếu cột"):
        ky_cham.tao_ky(goc, "Thi thử", TOAN, file_dap_an(p1=10))
    assert ky_cham.danh_sach_ky(goc) == []
    assert not os.path.isdir(os.path.join(goc, "ky")) or os.listdir(os.path.join(goc, "ky")) == []


@pytest.mark.parametrize("khoa, gia_tri", [("p1_count", 41), ("p2_count", 9), ("p3_count", 7), ("p1_count", -1)])
def test_so_cau_ngoai_gioi_han(goc, dap_an, khoa, gia_tri):
    with pytest.raises(ValueError, match="Số câu Phần"):
        ky_cham.tao_ky(goc, "Kỳ", TOAN | {khoa: gia_tri}, dap_an)


def test_danh_sach_hs_trong(goc, dap_an, file_hoc_sinh):
    with pytest.raises(ValueError, match="không có học sinh nào"):
        ky_cham.tao_ky(goc, "Kỳ", TOAN, dap_an, file_hoc_sinh([]))


def test_cham_va_mo_lai(goc, ky, anh):
    kq = ky_cham.cham_anh(goc, ky, anh["chup"])
    assert kq["ket_qua"] == "DA_LUU"
    importlib.reload(ky_cham)  # như khi mở lại ứng dụng
    [b] = ky_cham.danh_sach_bai(goc, ky)
    assert (b["SBD"], b["HoTen"], b["Lop"], b["MaDe"]) == (SBD, "Nguyễn Văn An", "12A1", MA_DE)
    assert (b["Diem_P1"], b["Diem_P2"], b["Diem_P3"], b["TongDiem"]) == (3.0, 4.0, 3.0, 10.0)
    assert b["TrangThai"] == "OK"
    assert os.path.isfile(b["FilePath"])


def test_anh_scan_cung_doc_dung(goc, ky, anh):
    b = ky_cham.cham_anh(goc, ky, anh["scan"])["bai"]
    assert (b["TongDiem"], b["TrangThai"], b["P3_Ans"]) == (10.0, "OK", P3)


def test_anh_luu_lai_la_phieu_phang(goc, ky, anh):
    """Khung của từng câu tính theo ảnh 2000x2800, nên ảnh hiện trên điện thoại phải đúng cỡ đó."""
    for ten in ("chup", "em_2"):
        b = ky_cham.cham_anh(goc, ky, anh[ten])["bai"]
        luu = cv2.imread(b["FilePath"], cv2.IMREAD_GRAYSCALE)
        assert luu.shape == (2800, 2000)
        assert omr_engine.grade_sheet(b["FilePath"], {}, fill_thresh=0.28)["P1"] == P1


def test_tam_cau_phan_ii(goc, file_dap_an, tmp_path):
    f = file_dap_an(p2=8, ma_de=[MA_DE], sua={(MA_DE, f"P2.{i // 4 + 1}{'abcd'[i % 4]}"): v for i, v in enumerate(P2_8)})
    ky = ky_cham.tao_ky(goc, "Kỳ", TOAN | {"p2_count": 8}, f)["id"]
    b = ky_cham.cham_anh(goc, ky, ghi_anh(tmp_path / "a.jpg", chup_gia(ve_phieu(p2=P2_8))))["bai"]
    assert (b["P2_Ans"], b["Diem_P2"], b["P2_YDung"]) == (P2_8, 8.0, "32/32")


# ---------------------------------------------------------------- tô sai quy định, xem lại, sửa

def cho(ct, phan, so=0):
    return next(c for c in ct["cho"] if (c["phan"], c["so"]) == (phan, so))


def con_lai(ct):
    return [(c["phan"], c["so"]) for c in ct["cho"] if c["trang_thai"] == "NGHI"]


def test_cau_to_sai_chua_cham_va_bao_giao_vien(goc, ky, anh):
    b = ky_cham.cham_anh(goc, ky, anh["to_sai"])["bai"]
    assert (b["TongDiem"], b["TrangThai"], b["SoChuaCham"]) == (10 - 0.25 - 0.5 - 0.5, "CẦN KIỂM TRA", 3)
    assert b["GhiChu"] == ("P1.C2: nghi tô 2 ô (A, B), chưa chấm; P2.C2a: nghi tô 2 ô (Đ, S), chưa chấm; "
                           "P3.C5: cột 1 nghi tô 2 ô (5, 7), chưa chấm")
    ct = ky_cham.chi_tiet_bai(goc, ky, b["id"])
    assert ct["bai"] == b
    assert con_lai(ct) == [("P1", 1), ("P2", 4), ("P3", 4)]
    c = cho(ct, "P1", 1)
    assert (c["ten"], c["gia_tri"], c["chua_cham"], c["ly_do"]) == (
        "Phần I câu 2", "", True, "nghi tô 2 ô (A, B), chưa chấm")
    x1, y1, x2, y2 = c["khung"]
    assert x1 < 154 < x2 and y1 < 1078 < y2  # tâm ô A câu 2 trên phiếu 2000x2800


def test_sua_tung_cau_thi_co_diem_va_luu_lai(goc, ky, anh):
    b = ky_cham.cham_anh(goc, ky, anh["to_sai"])["bai"]
    ct = ky_cham.dat_gia_tri(goc, ky, b["id"], "P1", 1, P1[1])
    assert (ct["bai"]["TongDiem"], ct["bai"]["SoChuaCham"], con_lai(ct)) == (9.0, 2, [("P2", 4), ("P3", 4)])
    assert (cho(ct, "P1", 1)["trang_thai"], cho(ct, "P1", 1)["may_doc"]) == ("DA_SUA", "trống")
    importlib.reload(ky_cham)  # như khi mở lại ứng dụng
    ky_cham.dat_gia_tri(goc, ky, b["id"], "P2", 4, P2[4])
    ct = ky_cham.dat_gia_tri(goc, ky, b["id"], "P3", 4, P3[4])
    assert (ct["bai"]["TongDiem"], ct["bai"]["TrangThai"], con_lai(ct)) == (10.0, "OK", [])
    assert ky_cham.danh_sach_bai(goc, ky) == [ct["bai"]]


def test_giao_vien_quyet_dinh_khong_tinh_diem(goc, ky, anh):
    b = ky_cham.cham_anh(goc, ky, anh["to_sai"])["bai"]
    for phan, so in (("P1", 1), ("P2", 4), ("P3", 4)):
        ct = ky_cham.xac_nhan(goc, ky, b["id"], phan, so)
    assert (ct["bai"]["TongDiem"], ct["bai"]["TrangThai"], ct["bai"]["SoChuaCham"]) == (8.75, "OK", 0)
    assert ct["bai"]["GhiChu"] == "Không tính điểm: P1.C2, P2.C2a, P3.C5"
    assert cho(ct, "P1", 1)["trang_thai"] == "DA_XEM"


def test_sua_ca_cau_may_doc_chac(goc, ky, anh):
    b = ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]
    ct = ky_cham.dat_gia_tri(goc, ky, b["id"], "P1", 0, "A")
    assert (ct["bai"]["TongDiem"], ct["bai"]["GhiChu"]) == (9.75, "Sửa tay: P1.C1 D→A")


def test_o_da_doc_nam_dung_cho(goc, ky, anh):
    ct = ky_cham.chi_tiet_bai(goc, ky, ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]["id"])
    assert len(ct["o_da_doc"]) == 8 + 4 + 12 + 16
    x, y, _ = ct["o_da_doc"][12]  # câu I.1, đáp án D
    assert (x, y) == pytest.approx((154.7 + 3 * 84.6, 1028.9), abs=3)


@pytest.mark.parametrize("phan, so, gia_tri, loi", [
    ("P1", 0, "E", "không có lựa chọn"), ("P3", 0, "12345", "tối đa 4 ký tự"), ("P1", 12, "A", "Không có"),
    ("MADE", 0, "7777", "7777"), ("SBD", 0, "", "Số báo danh"), ("SBD", 0, "12a45678", "Số báo danh"),
    ("SBD", 0, "123456789", "Số báo danh"),
])
def test_gia_tri_sai_thi_giu_nguyen_bai(goc, ky, anh, phan, so, gia_tri, loi):
    b = ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]
    with pytest.raises(ValueError, match=loi):
        ky_cham.dat_gia_tri(goc, ky, b["id"], phan, so, gia_tri)
    assert ky_cham.danh_sach_bai(goc, ky) == [b]


def test_bai_khong_co_thi_bao(goc, ky):
    for ham, them in ((ky_cham.chi_tiet_bai, ()), (ky_cham.xac_nhan, ("P1", 0)), (ky_cham.dat_gia_tri, ("P1", 0, "A"))):
        with pytest.raises(ValueError, match="Không tìm thấy bài"):
            ham(goc, ky, "../../x", *them)


def test_loa_sang_phai_xem_ca_phieu(goc, ky, tmp_path):
    phieu = ve_phieu()
    phieu[LE + 2070:LE + 2760, LE + 1340:LE + 1550] = 252  # lóa mất các ô câu 5 Phần III
    b = ky_cham.cham_anh(goc, ky, ghi_anh(tmp_path / "a.jpg", chup_gia(phieu)))["bai"]
    ct = ky_cham.chi_tiet_bai(goc, ky, b["id"])
    assert "Không thấy rõ ô tròn ở Phần III" in cho(ct, "CA_PHIEU")["ly_do"]
    assert cho(ct, "CA_PHIEU")["khung"] is None
    ct = ky_cham.xac_nhan(goc, ky, b["id"], "CA_PHIEU", 0)
    assert "CA_PHIEU" not in dict(con_lai(ct))


# ---------------------------------------------------------------- dữ liệu của bản 1.0

def lam_cu(goc, ky, bai_id, sua, anh_cu):
    """Sửa một bài về đúng dạng bản 1.0 đã lưu."""
    f = os.path.join(goc, "ky", ky, "ky.json")
    with open(f, encoding="utf-8") as g:
        d = json.load(g)
    d["cau_hinh"]["bw_mode"] = False
    b = next(b for b in d["bai"] if b["id"] == bai_id)
    for k in ("NghiNgo", "MayDoc", "anh_phang"):
        del b[k]
    b.update({"nghi_ngo": {"mo": [], "khac": []}, **sua})
    with open(f, "w", encoding="utf-8") as g:
        json.dump(d, g, ensure_ascii=False)
    ghi_anh(ky_cham.Path(goc, "ky", ky, "anh", bai_id + ".jpg"), anh_cu)


def test_bai_1_0_da_xong_van_nguyen_diem_va_xem_duoc(goc, ky, anh):
    b = ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]
    lam_cu(goc, ky, b["id"], {"GhiChu": "Đã sửa thủ công trên phần mềm", "TongDiem": 9.5}, ve_phieu())
    [cu] = ky_cham.danh_sach_bai(goc, ky)
    assert (cu["TongDiem"], cu["TrangThai"], cu["GhiChu"]) == (9.5, "OK", "Đã sửa thủ công trên phần mềm")
    ct = ky_cham.chi_tiet_bai(goc, ky, b["id"])
    assert con_lai(ct) == [] and cho(ct, "P1", 1)["khung"]
    assert cv2.imread(ct["bai"]["FilePath"]).shape[:2] == (2800, 2000)  # ảnh cũ có lề, nay nắn lại cho khớp khung
    assert ky_cham.danh_sach_bai(goc, ky)[0]["TongDiem"] == 9.5


def test_anh_chup_1_0_van_khop_khung_tung_cau(goc, ky, anh):
    """anh_ban_1_0.jpg do chính mã bản 1.0 ghi ra từ một phiếu giả. Nó đã căn theo ô tròn sẵn, nắn lại thì lõi báo cong."""
    b = ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]
    lam_cu(goc, ky, b["id"], {}, cv2.imread(str(Path(__file__).parent / "anh_ban_1_0.jpg"), cv2.IMREAD_GRAYSCALE))
    ct = ky_cham.chi_tiet_bai(goc, ky, b["id"])
    phieu = cv2.imread(ct["bai"]["FilePath"], cv2.IMREAD_GRAYSCALE)
    assert phieu.shape == (2800, 2000) and cho(ct, "P1", 1)["khung"] and len(ct["o_da_doc"]) == 40
    for x, y, r in ct["o_da_doc"]:
        assert phieu[int(y - r / 3):int(y + r / 3), int(x - r / 3):int(x + r / 3)].mean() < 110


def test_bai_1_0_con_nghi_ngo_thi_tro_dung_cho(goc, ky, anh):
    b = ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]
    lam_cu(goc, ky, b["id"], {
        "TrangThai": "CẦN KIỂM TRA", "P3_Ans": ["1,5", "21", "", "-3", "5", "100"],
        "GhiChu": "Đã sửa thủ công trên phần mềm; SBD '1' không có trong danh sách HS; Không thấy rõ ô tròn ở Phần II, "
                  "hãy so với phiếu; Đọc chưa chắc: I.2, II.3d, III.3 (có thể là 8), hãy so với phiếu",
        "nghi_ngo": {"mo": ["Phần II"], "khac": ["I.2", "II.3d", "III.3 (có thể là 8)"]}}, ve_phieu())
    ct = ky_cham.chi_tiet_bai(goc, ky, b["id"])
    assert con_lai(ct) == [("CA_PHIEU", 0), ("SBD", 0), ("P1", 1), ("P2", 11), ("P3", 2)]
    assert cho(ct, "P3", 2)["ly_do"] == "đọc chưa chắc (có thể là 8)"
    ct = ky_cham.dat_gia_tri(goc, ky, b["id"], "P3", 2, "8")
    assert con_lai(ct) == [("CA_PHIEU", 0), ("SBD", 0), ("P1", 1), ("P2", 11)]


def test_bai_1_0_anh_khong_nan_lai_duoc_thi_van_mo(goc, ky, anh):
    b = ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]
    hong = np.full((2920, 2120), 200, np.uint8)
    lam_cu(goc, ky, b["id"], {}, hong)
    for _ in range(2):
        ct = ky_cham.chi_tiet_bai(goc, ky, b["id"])
        assert ct["o_da_doc"] == [] and all(c["khung"] is None for c in ct["cho"])
    assert cv2.imread(ct["bai"]["FilePath"]).shape[:2] == hong.shape
    assert ky_cham.dat_gia_tri(goc, ky, b["id"], "P1", 0, "A")["bai"]["TongDiem"] == 9.75


def test_bai_cho_cua_1_0(goc, ky, anh):
    """Bài trùng SBD đang chờ trả lời lúc cập nhật ứng dụng cũng phải mở được."""
    ky_cham.cham_anh(goc, ky, anh["chup"])
    kq = ky_cham.cham_anh(goc, ky, anh["sai_1"])
    f = os.path.join(goc, "ky", ky, "ky.json")
    d = json.loads(ky_cham.Path(f).read_text(encoding="utf-8"))
    for k in ("NghiNgo", "MayDoc", "anh_phang"):
        del d["cho"][0][k]
    d["cho"][0]["nghi_ngo"] = {"mo": [], "khac": []}
    ky_cham.Path(f).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    assert ky_cham.danh_sach_cho(goc, ky)[0]["bai"]["TongDiem"] == 9.75
    assert ky_cham.xu_ly_trung(goc, ky, kq["bai"]["id"], "GIU_CA_HAI")["TongDiem"] == 9.75


def test_anh_khong_dat_bi_tu_choi(goc, ky, anh):
    kq = ky_cham.cham_anh(goc, ky, anh["hong"])
    assert kq["ket_qua"] == "TU_CHOI"
    assert kq["ly_do"] == "Không thấy đủ 4 góc phiếu. Hãy chụp lại."
    assert ky_cham.danh_sach_bai(goc, ky) == []
    assert os.listdir(os.path.join(goc, "ky", ky, "anh")) == []


def test_ma_de_la_can_kiem_tra(goc, ky, anh):
    b = ky_cham.cham_anh(goc, ky, anh["ma_la"])["bai"]
    assert (b["TrangThai"], b["TongDiem"]) == ("CẦN KIỂM TRA", 0.0)
    assert "9999" in b["GhiChu"]


def test_sbd_ngoai_danh_sach(goc, dap_an, file_hoc_sinh, anh):
    hs = file_hoc_sinh([["00000001", "Người Khác", "12A1", "", ""]])
    ky = ky_cham.tao_ky(goc, "Kỳ", TOAN, dap_an, hs)["id"]
    b = ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]
    assert b["TrangThai"] == "CẦN KIỂM TRA"
    assert "không có trong danh sách" in b["GhiChu"]


@pytest.mark.parametrize("cach, so_bai, diem", [("THAY", 1, [9.75]), ("BO", 1, [10.0]), ("GIU_CA_HAI", 2, [10.0, 9.75])])
def test_trung_sbd(goc, ky, anh, cach, so_bai, diem):
    dau = ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]
    kq = ky_cham.cham_anh(goc, ky, anh["sai_1"])
    assert kq["ket_qua"] == "TRUNG"
    assert kq["trung_voi"]["id"] == dau["id"]
    assert len(ky_cham.danh_sach_bai(goc, ky)) == 1  # chưa trả lời thì chưa tính

    ky_cham.xu_ly_trung(goc, ky, kq["bai"]["id"], cach)
    bai = ky_cham.danh_sach_bai(goc, ky)
    assert len(bai) == so_bai
    assert sorted(b["TongDiem"] for b in bai) == sorted(diem)
    assert ky_cham.danh_sach_cho(goc, ky) == []
    if cach == "GIU_CA_HAI":
        assert all(b["TrangThai"] == "CẦN KIỂM TRA" and "Trùng SBD" in b["GhiChu"] for b in bai)
    assert len(os.listdir(os.path.join(goc, "ky", ky, "anh"))) == so_bai  # không để lại ảnh thừa


def test_cau_hoi_trung_con_sau_khi_tat(goc, ky, anh):
    ky_cham.cham_anh(goc, ky, anh["chup"])
    ky_cham.cham_anh(goc, ky, anh["sai_1"])
    importlib.reload(ky_cham)
    [cho] = ky_cham.danh_sach_cho(goc, ky)
    assert cho["bai"]["TongDiem"] == 9.75
    assert cho["trung_voi"]["TongDiem"] == 10.0


def test_sbd_mo_khong_tinh_la_trung(goc, ky, anh):
    for _ in range(2):
        kq = ky_cham.cham_anh(goc, ky, anh["mo_sbd"])
        assert kq["ket_qua"] == "DA_LUU"
        assert (kq["bai"]["SBD"], kq["bai"]["TrangThai"]) == ("1234?678", "CẦN KIỂM TRA")
    assert len(ky_cham.danh_sach_bai(goc, ky)) == 2


def test_sua_sbd_va_ma_de_tinh_lai_diem(goc, ky, anh):
    b = ky_cham.cham_anh(goc, ky, anh["mo_sbd"])["bai"]
    ky_cham.dat_gia_tri(goc, ky, b["id"], "SBD", 0, SBD_2)
    b = ky_cham.dat_gia_tri(goc, ky, b["id"], "MADE", 0, "103")["bai"]
    assert (b["SBD"], b["HoTen"], b["MaDe"], b["TongDiem"]) == (SBD_2, "Trần Thị Bình", "0103", 9.75)
    assert (b["TrangThai"], b["GhiChu"]) == ("OK", "Sửa tay: SBD 1234?678→12345679, mã đề 0102→0103")
    assert ky_cham.danh_sach_bai(goc, ky)[0]["TongDiem"] == 9.75


def test_sua_thanh_sbd_da_co(goc, ky, anh):
    ky_cham.cham_anh(goc, ky, anh["chup"])
    b = ky_cham.cham_anh(goc, ky, anh["em_2"])["bai"]
    b = ky_cham.dat_gia_tri(goc, ky, b["id"], "SBD", 0, SBD)["bai"]
    assert b["TrangThai"] == "CẦN KIỂM TRA" and b["TrungSBD"] and "Trùng SBD" in b["GhiChu"]
    assert all("Trùng SBD" in x["GhiChu"] for x in ky_cham.danh_sach_bai(goc, ky))


def test_sua_het_trung_thi_het_canh_bao(goc, ky, anh):
    ky_cham.cham_anh(goc, ky, anh["chup"])
    kq = ky_cham.cham_anh(goc, ky, anh["sai_1"])
    ky_cham.xu_ly_trung(goc, ky, kq["bai"]["id"], "GIU_CA_HAI")
    ky_cham.dat_gia_tri(goc, ky, kq["bai"]["id"], "SBD", 0, SBD_2)
    assert [b["TrangThai"] for b in ky_cham.danh_sach_bai(goc, ky)] == ["OK", "OK"]


def test_sua_sbd_ngoai_danh_sach_thi_hoi_lai(goc, ky, anh):
    b = ky_cham.cham_anh(goc, ky, anh["mo_sbd"])["bai"]
    ct = ky_cham.dat_gia_tri(goc, ky, b["id"], "SBD", 0, "87654321")
    assert con_lai(ct) == [("SBD", 0)] and "không có trong danh sách" in cho(ct, "SBD")["ly_do"]
    assert ky_cham.xac_nhan(goc, ky, b["id"], "SBD", 0)["bai"]["TrangThai"] == "OK"


def test_tim_kiem_va_loc(goc, ky, anh):
    for a in ("chup", "em_2", "mo_sbd"):
        ky_cham.cham_anh(goc, ky, anh[a])

    def ten(**kw):
        return [b["SBD"] for b in ky_cham.danh_sach_bai(goc, ky, **kw)]

    assert ten(tim="bình") == [SBD_2]
    assert ten(tim="BÌNH") == [SBD_2]
    assert ten(tim="binh") == [SBD_2]  # gõ không dấu trên điện thoại
    assert ten(tim="5679") == [SBD_2]
    assert ten(chi_can_kiem_tra=True) == ["1234?678"]
    assert ky_cham.danh_sach_ky(goc)[0]["so_can_kiem_tra"] == 1


def test_ghi_do_dang_khong_mat_du_lieu_cu(goc, ky, anh, monkeypatch):
    ky_cham.cham_anh(goc, ky, anh["chup"])

    def mat_dien(*_):
        raise OSError("mất điện")

    monkeypatch.setattr(ky_cham.os, "replace", mat_dien)
    with pytest.raises(OSError):
        ky_cham.cham_anh(goc, ky, anh["em_2"])
    monkeypatch.undo()
    assert [b["SBD"] for b in ky_cham.danh_sach_bai(goc, ky)] == [SBD]
    assert ky_cham.cham_anh(goc, ky, anh["em_2"])["ket_qua"] == "DA_LUU"


def test_xoa_ky(goc, ky):
    ky_cham.xoa_ky(goc, ky)
    assert ky_cham.danh_sach_ky(goc) == []
    assert not os.path.exists(os.path.join(goc, "ky", ky))


@pytest.mark.parametrize("ky_id", ["", "..", "../..", "khong_co"])
def test_ky_id_la_khong_dung_vao_dau_khac(goc, ky, ky_id):
    with pytest.raises(ValueError, match="Không tìm thấy kỳ chấm"):
        ky_cham.xoa_ky(goc, ky_id)
    assert len(ky_cham.danh_sach_ky(goc)) == 1


def test_xuat_bang_diem_va_pho_diem(goc, ky, anh, tmp_path):
    with pytest.raises(ValueError, match="Chưa có bài nào"):
        ky_cham.xuat(goc, ky, "PHO_DIEM", str(tmp_path / "x.xlsx"))
    ky_cham.cham_anh(goc, ky, anh["chup"])
    ky_cham.xuat(goc, ky, "BANG_DIEM", str(tmp_path / "bang.xlsx"))
    ky_cham.xuat(goc, ky, "PHO_DIEM", str(tmp_path / "pho.xlsx"))
    hang = list(openpyxl.load_workbook(tmp_path / "bang.xlsx").active.iter_rows(values_only=True))
    assert hang[1][:3] == (SBD, "Nguyễn Văn An", "12A1")
    assert openpyxl.load_workbook(tmp_path / "pho.xlsx").sheetnames == ["TongQuan", "PhoDiem"]


def test_ky_khong_co_danh_sach_hs_bo_cot_hoc_sinh(goc, dap_an, anh, tmp_path):
    ky = ky_cham.tao_ky(goc, "Kỳ", TOAN, dap_an)["id"]
    assert ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]["TrangThai"] == "OK"
    ky_cham.xuat(goc, ky, "BANG_DIEM", str(tmp_path / "bang.xlsx"))
    assert openpyxl.load_workbook(tmp_path / "bang.xlsx").active["B1"].value == "MaDe"


def test_xoa_bai(goc, ky, anh):
    a = ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]
    b = ky_cham.cham_anh(goc, ky, anh["em_2"])["bai"]
    ky_cham.xoa_bai(goc, ky, a["id"])
    assert [x["id"] for x in ky_cham.danh_sach_bai(goc, ky)] == [b["id"]]
    assert not os.path.exists(a["FilePath"]) and os.path.exists(b["FilePath"])
    with pytest.raises(ValueError, match="Không tìm thấy bài"):
        ky_cham.xoa_bai(goc, ky, a["id"])


def test_xoa_bai_cu_thi_bai_dang_cho_duoc_luu(goc, ky, anh):
    cu = ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]
    moi = ky_cham.cham_anh(goc, ky, anh["sai_1"])["bai"]
    ky_cham.xoa_bai(goc, ky, cu["id"])
    assert ky_cham.danh_sach_cho(goc, ky) == []
    assert [x["id"] for x in ky_cham.danh_sach_bai(goc, ky)] == [moi["id"]]


def test_sua_sbd_van_giu_nghi_ngo_ve_cau_tra_loi(goc, ky, anh):
    """Sửa số báo danh không có nghĩa là người chấm đã xem các câu đọc chưa chắc."""
    b = ky_cham.cham_anh(goc, ky, anh["to_sai"])["bai"]
    ct = ky_cham.dat_gia_tri(goc, ky, b["id"], "SBD", 0, SBD_2)
    assert (ct["bai"]["TrangThai"], len(con_lai(ct))) == ("CẦN KIỂM TRA", 3)
