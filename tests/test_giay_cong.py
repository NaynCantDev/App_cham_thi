"""Giấy cong, lóa sáng, in lệch: thà báo cần kiểm tra hoặc bắt chụp lại chứ không được lẳng lặng chấm sai."""
import cv2
import numpy as np
import pytest

import anh_chup
import ky_cham
import omr_engine
from anh_chup import LE, AnhKhongDat, chuan_hoa_anh
from conftest import WIN, can_ban_windows
from o_tron import LUOI
from phieu_gia import MA_DE, P1, P2, P3, SBD, chup_gia, cong, ghi_anh, ve_phieu

PHIEU = ve_phieu()
CO = {"rong": 2250, "cao": 3000}  # ảnh nhỏ cho nhanh; cỡ 12 MP đã có ở test_anh_chup
KIEU = ["vong_ngang", "vong_doc", "gap_doi", "nua_duoi", "goc"]
CAU_HINH = {"p1_count": 12, "p1_weight": 0.25, "p2_count": 4, "p2_diem": [0.1, 0.25, 0.5, 1.0],
            "p3_count": 6, "p3_weight": 0.5, "bw_mode": False}


@pytest.fixture
def cham(tmp_path, file_dap_an):
    dung = {f"P1.{i + 1}": v for i, v in enumerate(P1)}
    dung |= {f"P2.{i // 4 + 1}{'abcd'[i % 4]}": v for i, v in enumerate(P2)}
    dung |= {f"P3.{i + 1}": v for i, v in enumerate(P3)}
    f = file_dap_an(ma_de=[MA_DE], sua={(MA_DE, c): v for c, v in dung.items()})

    def chay(anh, **cau_hinh):
        ky = ky_cham.tao_ky(str(tmp_path / "goc"), "x", {**CAU_HINH, **cau_hinh}, f)["id"]
        return ky_cham.cham_anh(str(tmp_path / "goc"), ky, ghi_anh(tmp_path / "a.jpg", anh))
    return chay


def kiem_dung_va_ok(kq):
    b = kq["bai"]
    assert b, kq["ly_do"]
    assert (b["SBD"], b["MaDe"], b["P1_Ans"], b["P2_Ans"], b["P3_Ans"]) == (SBD, MA_DE, P1, P2, P3)
    assert (b["TongDiem"], b["TrangThai"]) == (10.0, "OK"), b["GhiChu"]


@pytest.mark.parametrize("z", [2, 4])
@pytest.mark.parametrize("kieu", KIEU)
def test_giay_hoi_cong_van_doc_dung(cham, kieu, z):
    kiem_dung_va_ok(cham(chup_gia(cong(PHIEU, z, kieu), **CO)))


@pytest.mark.parametrize("z", [8, 12, 18, 25])
@pytest.mark.parametrize("kieu", KIEU)
def test_giay_cong_nhieu_khong_bao_gio_sai_ma_ghi_ok(cham, kieu, z):
    kq = cham(chup_gia(cong(PHIEU, z, kieu), **CO))
    if kq["ket_qua"] != "TU_CHOI" and kq["bai"]["TrangThai"] == "OK":
        kiem_dung_va_ok(kq)


def test_giay_cong_qua_thi_bao_vuot_phang(cham):
    kq = cham(chup_gia(cong(PHIEU, 18, "vong_ngang"), **CO))
    assert (kq["ket_qua"], kq["ly_do"]) == ("TU_CHOI", "Phiếu bị cong hoặc nhăn. Hãy vuốt phẳng rồi chụp lại.")


def test_anh_sang_deu_nhu_scan_nhung_giay_cong(cham):
    """Chụp thẳng, đủ sáng thì giống ảnh scan, nhưng giấy cong thì vẫn phải nắn lại."""
    kiem_dung_va_ok(cham(cong(PHIEU, 3, "vong_ngang")))


@pytest.mark.parametrize("vung", ["p1_0", "p2_1", "p3_4", "sbd"])
def test_loa_sang_mat_o_thi_bao_can_kiem_tra(cham, vung):
    phieu = PHIEU.copy()
    o = np.array([(x, y) for _, _, x, y in LUOI[vung].cac_o()]) + LE
    (x1, y1), (x2, y2) = o.min(0).astype(int) - 20, o.max(0).astype(int) + 20
    phieu[y1:(y1 + y2) // 2 if vung != "p2_1" else y2, x1:x2] = 252
    b = cham(chup_gia(phieu, **CO))["bai"]
    assert b["TrangThai"] == "CẦN KIỂM TRA"
    assert "Không thấy rõ ô tròn" in b["GhiChu"]


def test_loa_o_vung_khong_dung_toi_thi_khong_bao(cham):
    phieu = PHIEU.copy()
    o = np.array([(x, y) for _, _, x, y in LUOI["p1_3"].cac_o()]) + LE  # câu 31-40, đề Toán không có
    (x1, y1), (x2, y2) = o.min(0).astype(int) - 20, o.max(0).astype(int) + 20
    phieu[y1:y2, x1:x2] = 252
    kiem_dung_va_ok(cham(chup_gia(phieu)))


@pytest.mark.parametrize("nen_giay", [1.0, 0.75])
def test_che_do_photocopy_khong_lam_sai_diem_anh_chup(cham, nen_giay):
    kiem_dung_va_ok(cham((chup_gia(PHIEU) * nen_giay).astype(np.uint8), bw_mode=True))


def test_che_do_photocopy_voi_anh_scan_doc_sai_thi_phai_bao(cham):
    b = cham(PHIEU, bw_mode=True)["bai"]
    dung = (b["P1_Ans"], b["P2_Ans"], b["P3_Ans"]) == (P1, P2, P3)
    assert dung or b["TrangThai"] == "CẦN KIỂM TRA"


def test_khong_chon_bo_goc_soi_guong():
    """Ô giữa mép trái và phải gần như đối xứng nên phải tự loại bộ góc bị lật."""
    x, y = omr_engine.TARGET_W - 1, omr_engine.TARGET_H - 1
    chuan = [(0, 0), (x, 0), (x, y), (0, y)] + [(0, v) for v in anh_chup.MOC_GIUA_TRAI_Y] + [
        (x, v) for v in anh_chup.MOC_GIUA_PHAI_Y]
    rng = np.random.default_rng(0)
    for _ in range(25):
        o_den = np.float32(chuan) + 200
        o_den[4:] += rng.uniform(-12, 12, (6, 2))
        goc = anh_chup._tim_bon_goc(o_den.astype(np.float32))
        assert goc is None or np.allclose(goc, o_den[:4])


# ------------------------------------------------------------ hai phiếu thật (chỉ có trên máy này)

def _phieu_that(tep):
    """Ảnh debug của bản Windows: bỏ khung đỏ, thêm lề và vẽ lại ô góc đã bị cắt sát tâm."""
    mau = cv2.imdecode(np.fromfile(tep, np.uint8), cv2.IMREAD_COLOR)
    b, g, r = (mau[..., i].astype(int) for i in range(3))
    do = cv2.dilate((r - np.maximum(g, b) > 60).astype(np.uint8), np.ones((3, 3)))
    anh = cv2.inpaint(cv2.cvtColor(mau, cv2.COLOR_BGR2GRAY), do, 3, cv2.INPAINT_TELEA)
    anh = cv2.copyMakeBorder(anh, LE, LE, LE, LE, cv2.BORDER_CONSTANT, value=250)
    h, w = anh.shape
    moc = [(LE, LE), (w - LE, LE), (w - LE, h - LE), (LE, h - LE)]
    moc += [(LE, LE + y) for y in anh_chup.MOC_GIUA_TRAI_Y] + [(w - LE, LE + y) for y in anh_chup.MOC_GIUA_PHAI_Y]
    for x, y in moc:
        cv2.rectangle(anh, (x - 20, y - 20), (x + 20, y + 20), 20, -1)
    return anh


@can_ban_windows
@pytest.mark.parametrize("so", [0, 1])
def test_phieu_that_bi_cong_doc_nhu_phieu_phang(tmp_path, so):
    tep = sorted((WIN / "debug_omr").glob("*.jpg"))
    if len(tep) <= so:
        pytest.skip("không có ảnh debug của bản Windows")
    phieu = _phieu_that(tep[so])
    nguon, dich = tmp_path / "a.jpg", tmp_path / "b.jpg"

    def doc(anh):
        chuan_hoa_anh(ghi_anh(nguon, anh), str(dich))
        kq = omr_engine.grade_sheet(str(dich), {}, fill_thresh=0.28)
        return [kq[k] for k in ("SBD", "MaDe", "P1", "P2", "P3")]

    try:
        goc = omr_engine.grade_sheet(ghi_anh(nguon, phieu), {}, fill_thresh=0.28)
        goc = [goc[k] for k in ("SBD", "MaDe", "P1", "P2", "P3")]
        khac = [kieu for kieu in KIEU if doc(chup_gia(cong(phieu, 4, kieu), **CO)) != goc]
        assert not khac
    except AnhKhongDat as loi:
        pytest.fail(loi.ma)
    finally:  # ảnh phiếu thật có thông tin học sinh, không để lại trong thư mục tạm
        nguon.unlink(missing_ok=True)
        dich.unlink(missing_ok=True)
