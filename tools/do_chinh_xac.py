"""Đo độ chính xác trên ảnh chụp thật.

Chuẩn bị thư mục (mặc định mau_thu/, nằm ngoài git) gồm:
  - các ảnh phiếu .jpg
  - dung.csv với các cột ten_file,sbd,ma_de,diem do người chấm tay điền
  - dap_an.xlsx

Chạy: python tools/do_chinh_xac.py mau_thu --mon toan
Con số quan trọng nhất là số bài SAI MÀ KHÔNG BÁO: chấm sai nhưng vẫn ghi OK. Phải bằng 0.
"""
import argparse
import csv
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "src" / "main" / "python"))
import ky_cham  # noqa: E402

P2 = [0.1, 0.25, 0.5, 1.0]


def _mon(p1, p3, diem_p3):
    return {"p1_count": p1, "p1_weight": 0.25, "p2_count": 4, "p2_diem": P2,
            "p3_count": p3, "p3_weight": diem_p3, "bw_mode": False}


MON = {"toan": _mon(12, 6, 0.5), "ly_hoa_sinh": _mon(18, 6, 0.25), "ktpl_su_dia": _mon(24, 0, 0.0)}
NHAN = {"DUNG": "Đúng", "CAN_KIEM_TRA": "Báo cần kiểm tra", "TU_CHOI": "Bắt chụp lại",
        "SAI_KHONG_BAO": "SAI MÀ KHÔNG BÁO"}


def _doc_dung(f):
    chu = f.read_text(encoding="utf-8-sig")
    return list(csv.DictReader(chu.splitlines(), delimiter=";" if ";" in chu.splitlines()[0] else ","))


def do(thu_muc, dap_an, cau_hinh):
    thu_muc = Path(thu_muc)
    dung = _doc_dung(thu_muc / "dung.csv")
    thieu = [d["ten_file"] for d in dung if not (thu_muc / d["ten_file"]).is_file()]
    if thieu:
        sys.exit("Không thấy ảnh: " + ", ".join(thieu))
    ra = []
    with tempfile.TemporaryDirectory() as goc:
        ky = ky_cham.tao_ky(goc, "đo", cau_hinh, str(dap_an))["id"]
        for d in dung:
            kq = ky_cham.cham_anh(goc, ky, str(thu_muc / d["ten_file"]))
            bai = kq["bai"]
            if kq["ket_qua"] == "TRUNG":  # chụp lại cùng một phiếu nhiều lần vẫn phải đo hết
                ky_cham.xu_ly_trung(goc, ky, bai["id"], "BO")
            sai = [] if bai is None else [
                f"{ten} đọc {doc}, đúng là {that}" for ten, doc, that, khop in (
                    ("SBD", bai["SBD"], d["sbd"], bai["SBD"].lstrip("0") == d["sbd"].strip().lstrip("0")),
                    ("mã đề", bai["MaDe"], d["ma_de"], bai["MaDe"] == d["ma_de"].strip().zfill(4)),
                    ("điểm", bai["TongDiem"], d["diem"],
                     abs(bai["TongDiem"] - float(d["diem"].replace(",", "."))) < 0.005),
                ) if not khop
            ]
            loai = ("TU_CHOI" if bai is None else "CAN_KIEM_TRA" if bai["TrangThai"] != "OK"
                    else "SAI_KHONG_BAO" if sai else "DUNG")
            chi_tiet = kq["ly_do"] if bai is None else "; ".join(filter(None, [*sai, bai["GhiChu"]]))
            ra.append({"ten_file": d["ten_file"], "loai": loai, "chi_tiet": chi_tiet})
    return ra


def main():
    p = argparse.ArgumentParser(description="Đo độ chính xác trên ảnh chụp thật.")
    p.add_argument("thu_muc", nargs="?", default="mau_thu")
    p.add_argument("--dap-an", help="mặc định là dap_an.xlsx trong thư mục ảnh")
    p.add_argument("--mon", choices=MON, default="toan")
    p.add_argument("--den-trang", action="store_true")
    a = p.parse_args()
    kq = do(a.thu_muc, a.dap_an or Path(a.thu_muc) / "dap_an.xlsx", {**MON[a.mon], "bw_mode": a.den_trang})
    for k in kq:
        if k["loai"] != "DUNG":
            print(f"{k['ten_file']}: {NHAN[k['loai']]}. {k['chi_tiet']}")
    dem = Counter(k["loai"] for k in kq)
    print(f"\n{len(kq)} ảnh. " + ", ".join(f"{NHAN[x]}: {dem[x]}" for x in NHAN))
    return 1 if dem["SAI_KHONG_BAO"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
