import json

import cham_api
from phieu_gia import MA_DE, SBD, ghi_anh, ve_phieu
from test_ky_cham import TOAN


def goi(ham, *tham_so):
    return json.loads(getattr(cham_api, ham)(*tham_so))


def test_loi_nghiep_vu_bang_tieng_viet(tmp_path, file_dap_an):
    kq = goi("tao_ky", str(tmp_path), "Kỳ", json.dumps(TOAN), file_dap_an(p1=10), None)
    assert kq["ok"] is False
    assert "thiếu cột" in kq["loi"] and "Traceback" not in kq["loi"]


def test_file_khong_phai_excel(tmp_path):
    f = tmp_path / "gia.xlsx"
    f.write_text("không phải excel", encoding="utf-8")
    kq = goi("tao_ky", str(tmp_path), "Kỳ", json.dumps(TOAN), str(f), None)
    assert kq == {"ok": False, "loi": "Không mở được file Excel này. Hãy chọn file .xlsx."}


def test_loi_la_van_tra_json(tmp_path):
    kq = goi("tao_ky", str(tmp_path), "Kỳ", "{hỏng", "khong_co.xlsx", None)
    assert kq["ok"] is False and kq["loi"].startswith("Có lỗi ngoài dự kiến")


def test_luong_chinh(tmp_path, file_dap_an):
    ky = goi("tao_ky", str(tmp_path), "Kỳ", json.dumps(TOAN), file_dap_an(ma_de=[MA_DE]), None)["du_lieu"]["id"]
    kq = goi("cham_anh", str(tmp_path), ky, ghi_anh(tmp_path / "a.jpg", ve_phieu()), 1)
    assert kq["ok"] and kq["du_lieu"]["bai"]["SBD"] == SBD
    assert len(goi("danh_sach_bai", str(tmp_path), ky, "", False)["du_lieu"]) == 1
    assert goi("danh_sach_ky", str(tmp_path))["du_lieu"][0]["so_bai"] == 1


def test_phien_ban():
    assert goi("phien_ban")["du_lieu"]["cv2"]
