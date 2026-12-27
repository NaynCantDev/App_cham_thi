import importlib
import os

import cv2
import numpy as np
import openpyxl
import pytest

import ky_cham
import omr_engine
from anh_chup import LE
from du_lieu import load_answer_keys
from phieu_gia import MA_DE, P1, P2, P3, SBD, chup_gia, ghi_anh, ve_phieu

TOAN = {"p1_count": 12, "p1_weight": 0.25, "p2_count": 4, "p2_diem": [0.1, 0.25, 0.5, 1.0],
        "p3_count": 6, "p3_weight": 0.5, "bw_mode": False}
SBD_2 = "12345679"


@pytest.fixture(scope="module")
def anh(tmp_path_factory):
    """Các ảnh phiếu dùng chung: vẽ một lần cho nhanh."""
    d = tmp_path_factory.mktemp("anh")

    def chup(ten, **kw):
        return ghi_anh(d / ten, chup_gia(ve_phieu(**kw), rong=2250, cao=3000))

    return {
        "scan": ghi_anh(d / "scan.jpg", ve_phieu()),
        "chup": chup("chup.jpg"),
        "sai_1": chup("sai1.jpg", p1=["A"] + P1[1:]),
        "em_2": chup("em2.jpg", sbd=SBD_2),
        "ma_la": chup("mala.jpg", ma_de="9999"),
        "mo_sbd": chup("mosbd.jpg", sbd="1234 678"),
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


@pytest.mark.parametrize("khoa, gia_tri", [("p1_count", 41), ("p2_count", 5), ("p3_count", 7), ("p1_count", -1)])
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


def test_anh_scan_diem_bang_ban_windows_va_bao_cau_doc_chua_chac(goc, ky, anh, dap_an):
    """Ô Phần III in lệch tâm nên lõi gốc sót vài ô đã tô: giữ điểm của bản Windows nhưng phải báo."""
    b = ky_cham.cham_anh(goc, ky, anh["scan"])["bai"]
    win = omr_engine.grade_sheet(anh["scan"], load_answer_keys(dap_an), fill_thresh=0.28)
    assert (b["TongDiem"], b["P3_Ans"]) == (win["Diem"], win["P3"])
    sai = [i for i in range(6) if win["P3"][i] != P3[i]]
    assert sai, "phiếu giả phải tái hiện được việc sót ô"
    assert b["TrangThai"] == "CẦN KIỂM TRA"
    assert all(f"III.{i + 1} (có thể là {P3[i]})" in b["GhiChu"] for i in sai)


def test_anh_scan_doc_chac_thi_khong_bao(goc, ky, tmp_path):
    p3 = ["", "8", "", "", "", ""]  # ô ở cột đầu của câu 2 nằm trọn trong vùng đọc
    b = ky_cham.cham_anh(goc, ky, ghi_anh(tmp_path / "s.jpg", ve_phieu(p3=p3)))["bai"]
    assert (b["P3_Ans"], b["TrangThai"]) == (p3, "OK"), b["GhiChu"]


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
    b = ky_cham.sua_bai(goc, ky, b["id"], SBD_2, "103")
    assert (b["SBD"], b["HoTen"], b["MaDe"], b["TongDiem"]) == (SBD_2, "Trần Thị Bình", "0103", 9.75)
    assert (b["TrangThai"], b["GhiChu"]) == ("OK", "Đã sửa thủ công trên phần mềm")
    assert ky_cham.danh_sach_bai(goc, ky)[0]["TongDiem"] == 9.75


def test_sua_thanh_sbd_da_co(goc, ky, anh):
    ky_cham.cham_anh(goc, ky, anh["chup"])
    b = ky_cham.cham_anh(goc, ky, anh["em_2"])["bai"]
    b = ky_cham.sua_bai(goc, ky, b["id"], SBD, MA_DE)
    assert b["TrangThai"] == "CẦN KIỂM TRA" and "Trùng SBD" in b["GhiChu"]
    assert all("Trùng SBD" in x["GhiChu"] for x in ky_cham.danh_sach_bai(goc, ky))


def test_sua_het_trung_thi_het_canh_bao(goc, ky, anh):
    ky_cham.cham_anh(goc, ky, anh["chup"])
    kq = ky_cham.cham_anh(goc, ky, anh["sai_1"])
    ky_cham.xu_ly_trung(goc, ky, kq["bai"]["id"], "GIU_CA_HAI")
    ky_cham.sua_bai(goc, ky, kq["bai"]["id"], SBD_2, MA_DE)
    assert [b["TrangThai"] for b in ky_cham.danh_sach_bai(goc, ky)] == ["OK", "OK"]


def test_sua_ma_de_khong_co(goc, ky, anh):
    b = ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]
    with pytest.raises(ValueError, match="7777"):
        ky_cham.sua_bai(goc, ky, b["id"], SBD, "7777")
    assert ky_cham.danh_sach_bai(goc, ky)[0] == b


@pytest.mark.parametrize("sbd", ["", "12a45678", "123456789"])
def test_sua_sbd_khong_hop_le(goc, ky, anh, sbd):
    b = ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]
    with pytest.raises(ValueError, match="Số báo danh"):
        ky_cham.sua_bai(goc, ky, b["id"], sbd, MA_DE)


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


def test_cat_anh_sbd_de_doi_chieu(goc, ky, anh, tmp_path):
    b = ky_cham.cham_anh(goc, ky, anh["chup"])["bai"]
    dich = tmp_path / "sbd.jpg"
    ky_cham.cat_anh_sbd(goc, ky, b["id"], str(dich))
    cat = cv2.imread(str(dich), cv2.IMREAD_GRAYSCALE)
    goc_anh = ve_phieu()[LE + 110:LE + 860, LE + 1340:LE + 1960]
    assert cat.shape == goc_anh.shape
    mo = [cv2.GaussianBlur(a, (0, 0), 6).ravel() for a in (cat, goc_anh)]  # các ô tô xê dịch vài px do căn ô
    assert np.corrcoef(*mo)[0, 1] > 0.8  # đúng vùng SBD và mã đề


def test_cat_anh_cua_bai_khong_co(goc, ky, tmp_path):
    with pytest.raises(ValueError, match="Không tìm thấy bài"):
        ky_cham.cat_anh_sbd(goc, ky, "../../x", str(tmp_path / "x.jpg"))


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
    b = ky_cham.cham_anh(goc, ky, anh["scan"])["bai"]
    cau = b["GhiChu"]
    assert "III." in cau
    b = ky_cham.sua_bai(goc, ky, b["id"], SBD_2, MA_DE)
    assert (b["TrangThai"], b["GhiChu"]) == ("CẦN KIỂM TRA", f"Đã sửa thủ công trên phần mềm; {cau}")
    # Lưu mà không đổi gì là xác nhận đã đối chiếu.
    b = ky_cham.sua_bai(goc, ky, b["id"], SBD_2, MA_DE)
    assert (b["TrangThai"], b["GhiChu"]) == ("OK", "Đã đối chiếu với phiếu")
    assert ky_cham.sua_bai(goc, ky, b["id"], SBD, MA_DE)["TrangThai"] == "OK"


def test_sua_sbd_thi_het_nghi_ngo_ve_sbd(goc, ky, tmp_path):
    phieu = ve_phieu()
    phieu[LE + 260:LE + 830, LE + 1390:LE + 1725] = 252  # lóa mất vùng số báo danh
    b = ky_cham.cham_anh(goc, ky, ghi_anh(tmp_path / "a.jpg", chup_gia(phieu, rong=2250, cao=3000)))["bai"]
    assert "Không thấy rõ ô tròn ở SBD" in b["GhiChu"]
    b = ky_cham.sua_bai(goc, ky, b["id"], SBD, MA_DE)
    assert (b["TrangThai"], b["GhiChu"]) == ("OK", "Đã sửa thủ công trên phần mềm")
