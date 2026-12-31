import cv2
import numpy as np
import pytest

import omr_engine
from anh_chup import AnhKhongDat, doc_phieu
from phieu_gia import MA_DE, P1, P2, P3, SBD, chup_gia, ghi_anh, tren_ban_van_go, ve_phieu

PHIEU = ve_phieu()
KHOA = {MA_DE: {"P1": P1, "P2": P2, "P3": P3}}


def cham(tmp_path, anh, giam=1, duoi=".jpg"):
    f = ghi_anh(tmp_path / f"goc{duoi}", anh)
    return omr_engine.grade_sheet(f, KHOA, fill_thresh=0.28, phieu=doc_phieu(f, giam))


def kiem_doc_dung(kq):
    assert (kq["SBD"], kq["MaDe"]) == (SBD, MA_DE)
    assert kq["P1"] == P1
    assert kq["P2"] == P2
    assert kq["P3"] == P3
    assert kq["Diem"] == 10.0
    assert kq["TrangThai"] == "OK"


@pytest.mark.parametrize("xoay", [0, 90, 180, 270])
@pytest.mark.parametrize("nen", [40, 200])
def test_doc_dung_anh_chup(tmp_path, xoay, nen):
    kiem_doc_dung(cham(tmp_path, chup_gia(PHIEU, xoay=xoay, nen=nen)))


@pytest.mark.parametrize("nghieng", [0.0, 0.12])
def test_doc_dung_khi_chup_nghieng(tmp_path, nghieng):
    kiem_doc_dung(cham(tmp_path, chup_gia(PHIEU, nghieng=nghieng)))


def test_doc_dung_tren_ban_co_nhieu_vat_vuong_den(tmp_path):
    kiem_doc_dung(cham(tmp_path, tren_ban_van_go(PHIEU)))


@pytest.mark.parametrize("goc", ["TL", "TR", "BL", "BR"])
@pytest.mark.parametrize("nen", [40, 200])
def test_thieu_goc_thi_tu_choi(tmp_path, goc, nen):
    phieu = PHIEU.copy()
    h, w = phieu.shape
    y = slice(0, 200) if goc[0] == "T" else slice(h - 200, h)
    x = slice(0, 200) if goc[1] == "L" else slice(w - 200, w)
    phieu[y, x] = nen
    with pytest.raises(AnhKhongDat) as loi:
        cham(tmp_path, chup_gia(phieu, nen=nen))
    assert loi.value.ma == "THIEU_GOC"


def test_scan_thieu_goc_cung_tu_choi(tmp_path):
    phieu = PHIEU.copy()
    phieu[:200, :200] = 250
    with pytest.raises(AnhKhongDat) as loi:
        cham(tmp_path, phieu)
    assert loi.value.ma == "THIEU_GOC"


def test_khong_phai_phieu_thi_tu_choi(tmp_path):
    trang = np.full((3000, 2250), 245, np.uint8)
    for i in range(30):
        cv2.putText(trang, "Khong phai phieu tra loi", (300, 300 + i * 110), cv2.FONT_HERSHEY_SIMPLEX, 3, 30, 6)
    with pytest.raises(AnhKhongDat) as loi:
        cham(tmp_path, trang)
    assert loi.value.ma == "THIEU_GOC"


def test_anh_den_thui_thi_tu_choi(tmp_path):
    with pytest.raises(AnhKhongDat) as loi:
        cham(tmp_path, np.zeros((3000, 2250), np.uint8))
    assert loi.value.ma == "THIEU_GOC"


@pytest.mark.parametrize("du_lieu", [b"", b"khong phai anh"])
def test_file_hong(tmp_path, du_lieu):
    f = tmp_path / "hong.jpg"
    f.write_bytes(du_lieu)
    with pytest.raises(AnhKhongDat) as loi:
        doc_phieu(str(f))
    assert loi.value.ma == "KHONG_DOC_DUOC"


def test_anh_48mp_thu_nho_khi_giai_nen(tmp_path):
    lon = cv2.resize(chup_gia(PHIEU), (6000, 8000), interpolation=cv2.INTER_LINEAR)
    kiem_doc_dung(cham(tmp_path, lon, giam=2))


def test_anh_png(tmp_path):
    kiem_doc_dung(cham(tmp_path, chup_gia(PHIEU), duoi=".png"))


def test_anh_scan_doc_dung(tmp_path):
    kiem_doc_dung(cham(tmp_path, PHIEU))


def test_scan_nguoc_dau_duoc_xoay_lai(tmp_path):
    kiem_doc_dung(cham(tmp_path, cv2.rotate(PHIEU, cv2.ROTATE_180)))
