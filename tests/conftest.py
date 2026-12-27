import sys
from pathlib import Path

import cv2
import openpyxl
import pytest

GOC = Path(__file__).resolve().parents[1]
PY = GOC / "app" / "src" / "main" / "python"
WIN = GOC.parent / "app_cham_thi"

cv2.setNumThreads(1)  # pytest -n đã chạy song song theo tiến trình
sys.path.insert(0, str(PY))
sys.path.insert(0, str(GOC / "tests"))

can_ban_windows = pytest.mark.skipif(not WIN.is_dir(), reason="không có thư mục bản Windows")


def ten_cot(p1=12, p2=4, p3=6):
    return (
        ["Mã đề"]
        + [f"P1.{i}" for i in range(1, p1 + 1)]
        + [f"P2.{q}{y}" for q in range(1, p2 + 1) for y in "abcd"]
        + [f"P3.{i}" for i in range(1, p3 + 1)]
    )


def dap_an_mac_dinh(cot):
    if cot.startswith("P1."):
        return "ABCD"[int(cot[3:]) % 4]
    if cot.startswith("P2."):
        return "Đ" if cot[-1] in "ac" else "S"
    return "1,5"


@pytest.fixture
def file_dap_an(tmp_path):
    """Tạo file đáp án .xlsx tạm. sua={(mã đề, tên cột): giá trị} để cài lỗi."""
    dem = 0

    def tao(p1=12, p2=4, p3=6, ma_de=("0101", "0102"), sua=None):
        nonlocal dem
        dem += 1
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "DapAn"
        cot = ten_cot(p1, p2, p3)
        ws.append(cot)
        for m in ma_de:
            ws.append([m] + [(sua or {}).get((m, c), dap_an_mac_dinh(c)) for c in cot[1:]])
        f = tmp_path / f"dap_an_{dem}.xlsx"
        wb.save(f)
        return str(f)

    return tao


@pytest.fixture
def file_hoc_sinh(tmp_path):
    def tao(hang):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["SBD", "Họ và tên", "Lớp", "Ngày sinh", "Phòng"])
        for h in hang:
            ws.append(h)
        f = tmp_path / "hoc_sinh.xlsx"
        wb.save(f)
        return str(f)

    return tao
