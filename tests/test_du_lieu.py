import openpyxl
import pytest
from conftest import WIN, can_ban_windows

from du_lieu import kiem_tra_dap_an, load_answer_keys, xuat_bang_diem


@can_ban_windows
def test_file_toan_that_hop_le():
    f = str(WIN / "DapAn_ChamThuNghiem_Toan_2026_0101-0124.xlsx")
    kiem_tra_dap_an(f, 12, 4, 6)
    assert len(load_answer_keys(f, 12, 4, 6)) == 24


@can_ban_windows
def test_tu_choi_file_120_cau():
    with pytest.raises(ValueError, match="thiếu cột"):
        kiem_tra_dap_an(str(WIN / "DapAn_Mau_120_Cau.xlsx"), 12, 4, 6)


def test_file_dung_khong_co_canh_bao(file_dap_an):
    assert kiem_tra_dap_an(file_dap_an(), 12, 4, 6) == []


def test_tu_choi_thieu_cau_so_voi_mau_mon(file_dap_an):
    with pytest.raises(ValueError, match=r"thiếu cột: P1\.13"):
        kiem_tra_dap_an(file_dap_an(p1=12), 18, 4, 6)


def test_tu_choi_nhieu_cau_hon_mau_mon(file_dap_an):
    with pytest.raises(ValueError, match="nhiều câu hơn.*P1.13"):
        kiem_tra_dap_an(file_dap_an(p1=18), 12, 4, 6)


def test_cot_thua_de_trong_thi_chap_nhan(file_dap_an):
    trong = {(m, f"P1.{i}"): "" for m in ("0101", "0102") for i in range(13, 19)}
    assert kiem_tra_dap_an(file_dap_an(p1=18, sua=trong), 12, 4, 6) == []


def test_tu_choi_trung_ma_de(file_dap_an):
    with pytest.raises(ValueError, match="trùng.*0101"):
        kiem_tra_dap_an(file_dap_an(ma_de=["0101", "0101"]), 12, 4, 6)


def test_trung_ma_de_khi_mot_ben_mat_so_0(file_dap_an):
    with pytest.raises(ValueError, match="trùng.*0101"):
        kiem_tra_dap_an(file_dap_an(ma_de=["0101", 101]), 12, 4, 6)


@pytest.mark.parametrize("cot, gia_tri", [("P1.3", "E"), ("P2.2b", "X"), ("P3.4", "12abc")])
def test_tu_choi_ky_tu_la(file_dap_an, cot, gia_tri):
    with pytest.raises(ValueError, match=f"0101.*{cot}.*'{gia_tri}'"):
        kiem_tra_dap_an(file_dap_an(sua={("0101", cot): gia_tri}), 12, 4, 6)


def test_o_trong_chi_canh_bao(file_dap_an):
    canh_bao = kiem_tra_dap_an(file_dap_an(sua={("0101", "P1.3"): ""}), 12, 4, 6)
    assert len(canh_bao) == 1 and "0101" in canh_bao[0] and "P1.3" in canh_bao[0]


def test_canh_bao_dap_an_dai_hon_4_o(file_dap_an):
    canh_bao = kiem_tra_dap_an(file_dap_an(sua={("0101", "P3.2"): "0,125"}), 12, 4, 6)
    assert len(canh_bao) == 1 and "P3.2" in canh_bao[0] and "4 ô" in canh_bao[0]


def test_tu_choi_file_khong_co_dong_dap_an(file_dap_an):
    with pytest.raises(ValueError, match="không có mã đề"):
        kiem_tra_dap_an(file_dap_an(ma_de=[]), 12, 4, 6)


def ban_ghi(sbd, ten="", **khac):
    return {
        "SBD": sbd, "HoTen": ten, "Lop": "12A1", "NgaySinh": "01/01/2008", "PhongThi": "1",
        "MaDe": "0101", "Diem_P1": 3.0, "Diem_P2": 4.0, "Diem_P3": 2.5, "TongDiem": 9.5,
        "P1_Dung": "12/12", "P2_YDung": "16/16", "P3_Dung": "5/6", "TrangThai": "OK",
        "GhiChu": "", "TenFile": "bai_0001.jpg", **khac,
    }


def doc(tep):
    return [list(h) for h in openpyxl.load_workbook(tep).active.iter_rows(values_only=True)]


COT_DIEM = ["MaDe", "Diem_P1", "Diem_P2", "Diem_P3", "TongDiem", "P1_Dung", "P2_YDung",
            "P3_Dung", "TrangThai", "GhiChu", "TenFile"]


def test_bang_diem_co_hoc_sinh(tmp_path):
    f = tmp_path / "ra.xlsx"
    xuat_bang_diem([ban_ghi("00000002", "Trần B"), ban_ghi("00000001", "Nguyễn A")], True, str(f))
    hang = doc(f)
    assert hang[0] == ["SBD", "Họ và tên", "Lớp", "Ngày sinh", "Phòng thi"] + COT_DIEM
    assert [h[:2] for h in hang[1:]] == [["00000001", "Nguyễn A"], ["00000002", "Trần B"]]
    assert hang[1][9] == 9.5


def test_bang_diem_khong_co_hoc_sinh(tmp_path):
    f = tmp_path / "ra.xlsx"
    xuat_bang_diem([ban_ghi("00000001")], False, str(f))
    assert doc(f)[0] == ["SBD"] + COT_DIEM


def test_chua_co_bai_thi_bao_ro(tmp_path):
    with pytest.raises(ValueError, match="Chưa có bài nào để xuất."):
        xuat_bang_diem([], True, str(tmp_path / "ra.xlsx"))
