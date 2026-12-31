"""Mặt tiền Python cho phần giao diện Android.

Mọi hàm trả về chuỗi JSON: {"ok": true, "du_lieu": ...} hoặc {"ok": false, "loi": "<tiếng Việt>"}.
"""
import functools
import json
import platform
import traceback

import ky_cham


def _api(ham):
    @functools.wraps(ham)
    def boc(*tham_so):
        try:
            return json.dumps({"ok": True, "du_lieu": ham(*tham_so)}, ensure_ascii=False)
        except json.JSONDecodeError as loi:
            return _loi_la(loi)
        except ValueError as loi:  # lỗi nghiệp vụ, đã viết bằng tiếng Việt
            return json.dumps({"ok": False, "loi": str(loi)}, ensure_ascii=False)
        except Exception as loi:
            return _loi_la(loi)
    return boc


def _loi_la(loi):
    traceback.print_exc()
    return json.dumps({"ok": False, "loi": f"Có lỗi ngoài dự kiến ({type(loi).__name__}: {loi})."}, ensure_ascii=False)


@_api
def phien_ban():
    import cv2
    import numpy
    import openpyxl
    import pandas
    return {"python": platform.python_version(), "cv2": cv2.__version__, "numpy": numpy.__version__,
            "pandas": pandas.__version__, "openpyxl": openpyxl.__version__}


@_api
def tao_ky(goc, ten, cau_hinh, dap_an, ds_hs):
    return ky_cham.tao_ky(goc, ten, json.loads(cau_hinh), dap_an, ds_hs)


danh_sach_ky = _api(ky_cham.danh_sach_ky)
xoa_ky = _api(ky_cham.xoa_ky)
cham_anh = _api(ky_cham.cham_anh)
danh_sach_cho = _api(ky_cham.danh_sach_cho)
xu_ly_trung = _api(ky_cham.xu_ly_trung)
danh_sach_bai = _api(ky_cham.danh_sach_bai)
chi_tiet_bai = _api(ky_cham.chi_tiet_bai)
dat_gia_tri = _api(ky_cham.dat_gia_tri)
xac_nhan = _api(ky_cham.xac_nhan)
xoa_bai = _api(ky_cham.xoa_bai)
xuat = _api(ky_cham.xuat)
