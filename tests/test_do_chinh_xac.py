import sys

import pytest
from conftest import GOC, ten_cot

from phieu_gia import MA_DE, P1, P2, P3, chup_gia, ghi_anh, ve_phieu

sys.path.insert(0, str(GOC / "tools"))
import do_chinh_xac  # noqa: E402


@pytest.fixture(scope="module")
def mau_thu(tmp_path_factory):
    import openpyxl
    d = tmp_path_factory.mktemp("mau_thu")
    chup = chup_gia(ve_phieu(), nhieu=0)
    ghi_anh(d / "a.jpg", chup)
    ghi_anh(d / "mo.jpg", chup_gia(ve_phieu(sbd="1234 678"), nhieu=0))
    ghi_anh(d / "thieu.jpg", chup[600:, 500:])
    wb = openpyxl.Workbook()
    wb.active.append(ten_cot())
    wb.active.append([MA_DE, *P1, *P2, *P3])
    wb.save(d / "dap_an.xlsx")
    return d


def do(mau_thu, dong):
    (mau_thu / "dung.csv").write_text(dong, encoding="utf-8-sig")
    return do_chinh_xac.do(mau_thu, mau_thu / "dap_an.xlsx", do_chinh_xac.MON["toan"])


def test_phan_loai_tung_anh(mau_thu):
    kq = do(mau_thu, "ten_file,sbd,ma_de,diem\na.jpg,12345678,0102,10\nmo.jpg,12345678,0102,10\nthieu.jpg,1,0102,5\n")
    assert [k["loai"] for k in kq] == ["DUNG", "CAN_KIEM_TRA", "TU_CHOI"]


def test_bat_duoc_bai_sai_ma_van_ghi_ok(mau_thu):
    kq = do(mau_thu, "ten_file,sbd,ma_de,diem\na.jpg,12345677,0103,9.75\n")
    assert kq[0]["loai"] == "SAI_KHONG_BAO"
    assert all(x in kq[0]["chi_tiet"] for x in ("SBD", "mã đề", "điểm"))


def test_hai_anh_cung_sbd_deu_duoc_do(mau_thu):
    kq = do(mau_thu, "ten_file,sbd,ma_de,diem\na.jpg,12345678,0102,10\na.jpg,12345678,0102,9\n")
    assert [k["loai"] for k in kq] == ["DUNG", "SAI_KHONG_BAO"]


def test_doc_csv_luu_tu_excel_tieng_viet(mau_thu):
    # Excel tiếng Việt ngăn cột bằng ; , viết 10,00 và làm mất số 0 đứng đầu.
    kq = do(mau_thu, "ten_file;sbd;ma_de;diem\na.jpg;12345678;102;10,00\n")
    assert kq[0]["loai"] == "DUNG"


def test_thieu_anh_thi_bao_ten(mau_thu):
    with pytest.raises(SystemExit, match="khong_co.jpg"):
        do(mau_thu, "ten_file,sbd,ma_de,diem\nkhong_co.jpg,1,0102,1\n")
