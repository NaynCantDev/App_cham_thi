"""Sinh ảnh phiếu giả và file Excel giả cho kiểm thử trên Android.

Chạy: python tests/tao_mau_android.py
"""
import cv2
import openpyxl
from conftest import GOC, dap_an_mac_dinh, ten_cot  # noqa: F401  (conftest đặt sẵn sys.path)

from phieu_gia import MA_DE, P1, P2, P3, SBD, cham_to, chup_gia, ghi_anh, ve_phieu

DICH = GOC / "app" / "src" / "androidTest" / "assets"


def excel(ten, *hang):
    wb = openpyxl.Workbook()
    for h in hang:
        wb.active.append(h)
    wb.save(DICH / ten)


def main():
    DICH.mkdir(parents=True, exist_ok=True)
    phieu = ve_phieu()
    chup = chup_gia(phieu, nhieu=0)
    ghi_anh(DICH / "chup.jpg", chup)
    ghi_anh(DICH / "chup_48mp.jpg", cv2.resize(chup, (6000, 8000)))
    ghi_anh(DICH / "sai_cau_1.jpg", chup_gia(ve_phieu(p1=["A"] + P1[1:]), nhieu=0, xoay=180))
    ghi_anh(DICH / "em_2.jpg", chup_gia(ve_phieu(sbd="12345679"), nhieu=0))
    ghi_anh(DICH / "mo_sbd.jpg", chup_gia(ve_phieu(sbd="1234 678"), nhieu=0))
    ghi_anh(DICH / "thieu_goc.jpg", chup[600:, 500:])
    loa = ve_phieu()
    loa[2130:2820, 1400:1610] = 252  # lóa mất các ô câu 5 Phần III
    ghi_anh(DICH / "loa.jpg", chup_gia(loa, nhieu=0))
    to_sai = ve_phieu()  # câu I.2 tô thêm A, ý II.2a tô cả hai, câu III.5 cột đầu tô thêm số 7
    for vung, cot, hang in (("p1_0", 0, 1), ("p2_1", 1, 0), ("p3_4", 0, 9)):
        cham_to(to_sai, vung, cot, hang)
    ghi_anh(DICH / "to_sai.jpg", chup_gia(to_sai, nhieu=0))

    dung = P1 + P2 + P3
    excel("dap_an.xlsx", ten_cot(), [MA_DE, *dung], ["0103", "A", *dung[1:]])
    excel("dap_an_120_cau.xlsx", ["MaDe", *range(1, 121)], ["0101", *("ABCD" * 30)])
    excel("hoc_sinh.xlsx", ["SBD", "Họ và tên", "Lớp", "Ngày sinh", "Phòng"],
          [SBD, "Nguyễn Văn An", "12A1", "01/02/2008", "1"],
          ["12345679", "Trần Thị Bình", "12A2", "03/04/2008", "2"])
    for f in sorted(DICH.iterdir()):
        print(f.name, f.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
