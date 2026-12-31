"""Bảo đảm lõi chấm trên Android không lệch khỏi bản Windows.

Hỏng ở đây nghĩa là bản Windows đã đổi: chép lại phần tương ứng sang bản Android.
"""
import ast

import pytest
from conftest import PY, WIN, can_ban_windows

pytestmark = can_ban_windows


def nut(tep, ten):
    for n in ast.parse(tep.read_text(encoding="utf-8")).body:
        if isinstance(n, ast.FunctionDef) and n.name == ten:
            return n
        if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == ten for t in n.targets):
            return n
    raise AssertionError(f"{tep.name} không có {ten}")


@pytest.mark.parametrize("tep", ["omr_engine.py", "can_phieu.py", "xem_lai.py"])
def test_loi_giong_tung_byte(tep):
    assert (PY / tep).read_bytes() == (WIN / tep).read_bytes()


@pytest.mark.parametrize("ten", [
    "normalize_sbd", "load_student_list", "parse_p2_score_map",
    "load_answer_keys", "export_score_distribution",
])
def test_ma_chep_khong_lech(ten):
    assert ast.dump(nut(PY / "du_lieu.py", ten)) == ast.dump(nut(WIN / "app_cham_thi.py", ten))


def test_mau_mon_khong_lech():
    """Bản Windows có thêm mẫu cho phiếu TNMaker và QM25, điện thoại chỉ chấm phiếu mẫu Bộ."""
    tren_may, win = (ast.literal_eval(nut(f, "PRESETS").value) for f in (PY / "du_lieu.py", WIN / "app_cham_thi.py"))
    assert tren_may.items() <= win.items()
