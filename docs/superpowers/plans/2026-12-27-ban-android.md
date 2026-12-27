# Bản Android chấm thi trắc nghiệm - Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tạo file APK để giáo viên chụp phiếu mẫu 2025 bằng điện thoại, có điểm ngay và xuất Excel, không cần mạng.

**Architecture:** Toàn bộ xử lý nằm trong Python (chạy trên Android nhờ Chaquopy) và kiểm thử được trên máy tính bằng pytest. Một bước chuẩn hóa mới biến ảnh chụp thành ảnh giống scan rồi đưa vào `omr_engine.py` nguyên bản. Kotlin/Compose chỉ lo màn hình, camera và chọn/lưu file.

**Tech Stack:** Chaquopy 17.2.0, Python 3.10, OpenCV 4.5.1.48, NumPy, pandas 2.1.3, openpyxl; AGP 8.13.0, Gradle 8.13, Kotlin 2.2.20, Compose BOM 2025.10.01, CameraX 1.5.1.

**Spec:** `docs/superpowers/specs/2026-12-27-ban-android-design.md`

Mọi đường dẫn dưới đây tính từ `D:\THPT_S1_LaoCai\app_cham_thi_android`.

## Global Constraints

- Không sửa, xóa hay thêm file nào trong `../app_cham_thi`.
- `omr_engine.py` giống bản Windows từng byte (SHA-256 `392ab910…bf626d` lúc lập kế hoạch).
- `minSdk 24`, `compileSdk 36`, `targetSdk 36`; Python 3.10.
- Quyền duy nhất tự khai báo: `android.permission.CAMERA`. Không có `INTERNET`. `android:allowBackup="false"`.
- Chỉ nhận `.xlsx`; ảnh nhập chỉ nhận JPEG và PNG.
- Mọi chữ hiện cho người dùng là tiếng Việt có dấu.
- Không đưa dữ liệu học sinh, ảnh phiếu thật hay khóa ký vào git (`mau_thu/`, `khoa_ky/`, `*.jks`, `local.properties` nằm trong `.gitignore`). Kiểm thử cần file thật thì đọc từ `../app_cham_thi` và tự bỏ qua nếu không có.
- **Python và Java nằm trong môi trường conda riêng** `D:\Android\env-chamthi`, chỉ lấy từ kênh `conda-forge` (`--override-channels`). Không cài gì vào `base`, `travelplanner` hay Python/Java sẵn có; không sửa cấu hình conda.
- Android SDK, máy ảo và Gradle không có đủ trên conda nên nằm cạnh đó trong `D:\Android` (ổ C chỉ còn 30 GB). Không ghi vào PATH hay biến môi trường của Windows; gỡ bằng `conda env remove -p D:/Android/env-chamthi` rồi xóa `D:\Android`.
- `applicationId` và package: `vn.chamthi.offline`. Tên hiển thị: `Chấm thi`.

## Review Focus

1. Phiếu chụp ngang hoặc ngược đầu: vẫn đọc đúng, không cho điểm sai. (Task 3)
2. Ảnh rất lớn, 48–108 MP: vẫn chấm, không làm ứng dụng văng vì hết bộ nhớ. (Task 3, 5)
3. Sửa SBD thành số đã có ở bài khác: bài được ghi "CẦN KIỂM TRA", không lẳng lặng tạo hai điểm cho một em. (Task 4)
4. Ứng dụng bị tắt khi đang lưu hoặc đang chờ trả lời câu hỏi trùng SBD: mở lại không mất bài và câu hỏi vẫn còn. (Task 4)
5. Người dùng từ chối quyền camera: có lời giải thích và vẫn nhập được ảnh có sẵn. (Task 7)

## File Structure

| File | Trách nhiệm |
|---|---|
| `app/src/main/python/omr_engine.py` | Lõi đọc phiếu, bản sao nguyên vẹn |
| `app/src/main/python/du_lieu.py` | Đọc/kiểm tra Excel đáp án, danh sách HS; xuất Excel |
| `app/src/main/python/anh_chup.py` | Chuẩn hóa ảnh chụp thành ảnh giống scan |
| `app/src/main/python/ky_cham.py` | Lưu kỳ chấm, chấm từng ảnh, trùng SBD, sửa bài |
| `app/src/main/python/cham_api.py` | Mặt tiền trả JSON cho Kotlin |
| `app/src/main/java/vn/chamthi/offline/LoiCham.kt`, `MoHinh.kt` | Cầu nối Python và các kiểu dữ liệu |
| `app/src/main/java/vn/chamthi/offline/man_hinh/*.kt` | Mỗi màn hình một file |
| `tests/phieu_gia.py`, `tests/test_*.py` | Phiếu giả để thử và kiểm thử Python |
| `app/src/androidTest/...` | Kiểm thử trên máy ảo |

---

### Task 1: Công cụ và ứng dụng khung chạy được Python

Làm trước vì đây là rủi ro lớn nhất: nếu bộ thư viện không chạy trên Android thì phải đổi hướng sớm.

**Files:**
- Create: `.gitignore`, `moi_truong.yml`, `moi_truong.sh`, `local.properties`, `settings.gradle.kts`, `build.gradle.kts`, `gradle.properties`, `gradlew*`, `gradle/wrapper/*`, `app/build.gradle.kts`, `app/src/main/AndroidManifest.xml`, `app/src/main/python/cham_api.py`, `app/src/main/java/vn/chamthi/offline/MainActivity.kt`
- Test: `app/src/androidTest/java/vn/chamthi/offline/PythonChayDuocTest.kt`

**Interfaces:**
- Produces: `source moi_truong.sh` kích hoạt `D:/Android/env-chamthi` chỉ cho cửa sổ lệnh hiện tại, đặt `JAVA_HOME` tới JDK trong môi trường đó, `CONDA_PKGS_DIRS=D:/Android/conda-pkgs`, `ANDROID_HOME=D:/Android/Sdk`, `ANDROID_USER_HOME=D:/Android/user`, `ANDROID_AVD_HOME=D:/Android/avd`, `GRADLE_USER_HOME=D:/Android/gradle`; hai flavor `dienThoai` (`arm64-v8a`) và `mayAo` (`x86_64`); máy ảo `chamthi35` và `chamthi24`; `cham_api.phien_ban() -> str` (JSON).

- [ ] **Step 1: Xin phép người dùng** tải các mục sau, chấp nhận giấy phép Android SDK và tạo khóa ký ở Task 9. Chưa có câu đồng ý thì dừng.

| Mục | Nguồn | Dung lượng |
|---|---|---|
| `commandlinetools-win-17093898_latest.zip` | dl.google.com | 148 MB |
| `platforms;android-36`, `build-tools;35.0.0`, `platform-tools` | dl.google.com | 66 + 60 + 8 MB |
| `emulator` | dl.google.com | 457 MB |
| `system-images;android-35;default;x86_64`, `system-images;android-24;default;x86_64` | dl.google.com | 782 + 419 MB |
| `gradle-8.13-bin.zip` | services.gradle.org | 137 MB |
| Môi trường conda: Python 3.10, OpenJDK 21, NumPy, pandas, openpyxl, pytest | conda-forge | 355 MB |
| Thư viện Kotlin, AndroidX, Chaquopy, Python | Google Maven, Maven Central, chaquo.com, PyPI | chưa xác định |

- [ ] **Step 2: Cài công cụ** vào `D:\Android`; đối chiếu checksum của file command-line tools với `repository2-3.xml`. Tạo môi trường: `conda env create -p D:/Android/env-chamthi -f moi_truong.yml`.
  Run: `source moi_truong.sh && which python java && sdkmanager --list_installed && emulator -accel-check`
  Expected: `python` và `java` đều nằm trong `D:/Android/env-chamthi`; đủ các gói trên; `-accel-check` báo máy ảo dùng được tăng tốc.
- [ ] **Step 3: `git init`** trong `app_cham_thi_android` (kho cục bộ, không đẩy đi đâu) và tạo `.gitignore`.
- [ ] **Step 4: Tạo khung Gradle.** Khối `chaquopy.defaultConfig`: `version = "3.10"`, `buildPython` đọc từ `local.properties` (trỏ tới `D:/Android/env-chamthi/python.exe`; luôn chạy Gradle sau `source moi_truong.sh` để pip tìm thấy thư viện SSL của conda), `pip { install("numpy"); install("opencv-python==4.5.1.48"); install("pandas==2.1.3"); install("openpyxl==3.1.5") }`. Không bật rút gọn mã (`isMinifyEnabled = false`).
- [ ] **Step 5: Viết kiểm thử**

```kotlin
@Test fun pythonVaThuVienChayDuoc() {
    val kq = JSONObject(Python.getInstance().getModule("cham_api").callAttr("phien_ban").toString())
    assertEquals("4.5.1", kq.getString("cv2"))
    assertEquals("2.1.3", kq.getString("pandas"))
    assertTrue(kq.getString("python").startsWith("3.10"))
}
```

- [ ] **Step 6: Chạy để thấy hỏng.** Run: `./gradlew connectedMayAoDebugAndroidTest`. Expected: FAIL vì chưa có `phien_ban`.
- [ ] **Step 7: Viết `phien_ban()`** trả JSON các khóa `python`, `cv2`, `numpy`, `pandas`, `openpyxl`.
- [ ] **Step 8: Chạy lại trên cả `chamthi35` và `chamthi24`.** Expected: PASS trên cả hai. Nếu hỏng do thư viện, dừng và báo người dùng trước khi đổi hướng.
- [ ] **Step 9: Commit** `khung ứng dụng chạy Python trên Android`.

### Task 2: Lõi chấm và đọc/xuất Excel

**Files:**
- Create: `app/src/main/python/omr_engine.py` (sao chép), `app/src/main/python/du_lieu.py`, `tests/conftest.py`
- Test: `tests/test_giong_ban_windows.py`, `tests/test_du_lieu.py`

**Interfaces:**
- Produces, chép nguyên thân hàm từ `../app_cham_thi/app_cham_thi.py`: `PRESETS`, `normalize_sbd(val) -> str`, `load_student_list(excel_path) -> dict`, `parse_p2_score_map(text) -> dict`, `load_answer_keys(excel_path, p1_count, p2_count, p3_count) -> dict`, `export_score_distribution(records, out_path) -> None`
- Produces, viết mới:
  - `kiem_tra_dap_an(excel_path: str, p1_count: int, p2_count: int, p3_count: int) -> list[str]` trả cảnh báo, ném `ValueError` nếu sai dạng
  - `xuat_bang_diem(records: list[dict], co_hs: bool, out_path: str) -> None`

- [ ] **Step 1: Kiểm tra môi trường conda** từ Task 1. `moi_truong.yml` ghim: `python=3.10`, `openjdk=21`, `numpy=1.23.5`, `pandas=2.1.3`, `openpyxl=3.1.5`, `pytest`, và qua pip `opencv-python-headless==4.5.5.64`. Run: `python -c "import cv2, pandas; print(cv2.__version__, pandas.__version__)"`. Expected: `4.5.5 2.1.3`.
- [ ] **Step 2: Viết kiểm thử giống bản Windows** (tự bỏ qua nếu không có `../app_cham_thi`)

```python
def test_loi_giong_tung_byte():
    assert (PY / "omr_engine.py").read_bytes() == (WIN / "omr_engine.py").read_bytes()

@pytest.mark.parametrize("ten", ["normalize_sbd", "load_student_list", "parse_p2_score_map",
                                 "load_answer_keys", "export_score_distribution", "PRESETS"])
def test_ma_chep_khong_lech(ten):
    assert ast.dump(nut(PY / "du_lieu.py", ten)) == ast.dump(nut(WIN / "app_cham_thi.py", ten))
```

- [ ] **Step 3: Viết kiểm thử file đáp án.** `file_dap_an(...)` là fixture tạo `.xlsx` tạm.

```python
def test_file_toan_that_hop_le():
    f = WIN / "DapAn_ChamThuNghiem_Toan_2026_0101-0124.xlsx"
    kiem_tra_dap_an(f, 12, 4, 6)
    assert len(load_answer_keys(f, 12, 4, 6)) == 24

def test_tu_choi_file_120_cau():
    with pytest.raises(ValueError, match="thiếu cột"):
        kiem_tra_dap_an(WIN / "DapAn_Mau_120_Cau.xlsx", 12, 4, 6)

def test_tu_choi_sai_mau_mon(file_dap_an):
    with pytest.raises(ValueError, match="thiếu cột: P1.13"):
        kiem_tra_dap_an(file_dap_an(p1=12, p2=4, p3=6), 18, 4, 6)
    with pytest.raises(ValueError, match="nhiều câu hơn"):
        kiem_tra_dap_an(file_dap_an(p1=18, p2=4, p3=6), 12, 4, 6)

def test_tu_choi_trung_ma_de(file_dap_an):
    with pytest.raises(ValueError, match="trùng.*0101"):
        kiem_tra_dap_an(file_dap_an(ma_de=["0101", "0101"]), 12, 4, 6)

def test_tu_choi_ky_tu_la(file_dap_an):
    with pytest.raises(ValueError, match="0101.*P1.3.*'E'"):
        kiem_tra_dap_an(file_dap_an(sua={("0101", "P1.3"): "E"}), 12, 4, 6)

def test_o_trong_chi_canh_bao(file_dap_an):
    assert any("P1.3" in c for c in kiem_tra_dap_an(file_dap_an(sua={("0101", "P1.3"): ""}), 12, 4, 6))
```

- [ ] **Step 4: Viết kiểm thử xuất Excel.** Có danh sách HS thì 16 cột theo thứ tự `SBD, Họ và tên, Lớp, Ngày sinh, Phòng thi, MaDe, Diem_P1, Diem_P2, Diem_P3, TongDiem, P1_Dung, P2_YDung, P3_Dung, TrangThai, GhiChu, TenFile`; không có thì bỏ 4 cột học sinh. Dòng xếp theo SBD. `xuat_bang_diem([], ...)` ném `ValueError("Chưa có bài nào để xuất.")`.
- [ ] **Step 5: Chạy.** Run: `python -m pytest tests -v`. Expected: FAIL vì chưa có `du_lieu`.
- [ ] **Step 6: Sao chép lõi, chép 6 mục trên và viết 2 hàm mới.** `kiem_tra_dap_an` chọn sheet giống `load_answer_keys` và luôn đòi tên cột dạng `P1.1`, `P2.1a`, `P3.1`. Cột thừa chỉ bị từ chối khi có dữ liệu.
- [ ] **Step 7: Chạy lại.** Expected: PASS toàn bộ.
- [ ] **Step 8: Commit** `lõi chấm và xử lý Excel`.

### Task 3: Chuẩn hóa ảnh chụp

**Files:**
- Create: `app/src/main/python/anh_chup.py`, `tests/phieu_gia.py`
- Test: `tests/test_anh_chup.py`

**Interfaces:**
- Consumes: `omr_engine.find_corner_markers(gray)`, `omr_engine.grade_sheet(...)`, `omr_engine.REGION_CONFIG`
- Produces:
  - `class AnhKhongDat(Exception)` có thuộc tính `ma: str` là `"KHONG_DOC_DUOC"` hoặc `"THIEU_GOC"`
  - `chuan_hoa_anh(nguon: str, dich: str, giam: int = 1) -> None`; `giam` là 1, 2, 4 hoặc 8 (thu nhỏ ngay khi giải nén)
  - `phieu_gia.ve_phieu(sbd, ma_de, p1, p2, p3) -> np.ndarray` và `phieu_gia.chup_gia(phieu, xoay=0, nen=40, bong=True, nghieng=0.05) -> np.ndarray`

- [ ] **Step 1: Đo vị trí ô vuông** trên `../app_cham_thi/debug_omr/*.jpg` (ảnh 2000×2800 đã nắn). Ước lượng bằng mắt: mỗi mép có 3 ô vuông ở y ≈ 903, 1545, 1955. Ghi số đo thật vào hằng `MOC_GIUA_Y`.
- [ ] **Step 2: Viết `phieu_gia.py`**: vẽ 4 ô góc, 6 ô giữa mép, viền ô tròn và ô tô đậm đúng tâm các ô của `REGION_CONFIG`; `chup_gia` đặt phiếu lên nền, làm nghiêng phối cảnh, phủ bóng và xoay.
- [ ] **Step 3: Viết kiểm thử**

```python
@pytest.mark.parametrize("xoay", [0, 90, 180, 270])
@pytest.mark.parametrize("nen", [40, 200])          # bàn tối, bàn sáng
def test_doc_dung_anh_chup(tmp_path, xoay, nen):
    kq = cham(tmp_path, chup_gia(PHIEU, xoay=xoay, nen=nen, bong=True))
    assert (kq["SBD"], kq["MaDe"]) == ("12345678", "0102")
    assert (kq["P1"], kq["P2"], kq["P3"]) == (P1, P2, P3)
    assert "điểm chốt" not in kq["GhiChu"]

def test_loi_goc_khong_tim_duoc_goc_tren_ban_toi():   # lý do phải có anh_chup.py
    assert omr_engine.find_corner_markers(chup_gia(PHIEU, nen=40)) is None

@pytest.mark.parametrize("goc", ["TL", "TR", "BL", "BR"])
def test_thieu_goc_thi_tu_choi(tmp_path, goc): ...    # che 1 góc -> AnhKhongDat.ma == "THIEU_GOC"

def test_khong_phai_phieu_thi_tu_choi(tmp_path): ...  # trang trắng có chữ -> "THIEU_GOC"
def test_file_hong(tmp_path): ...                     # byte rác -> "KHONG_DOC_DUOC"
def test_anh_48mp(tmp_path): ...                      # 8000x6000 với giam=2 -> đọc đúng như trên

def test_anh_scan_giu_nguyen(tmp_path):               # bảo đảm khớp điểm với bản Windows
    chuan_hoa_anh(scan, dich); assert dich.read_bytes() == scan.read_bytes()
```

- [ ] **Step 4: Chạy để thấy hỏng.** Riêng `test_loi_goc_khong_tim_duoc_goc_tren_ban_toi` phải PASS; nếu không, nhận định trong tài liệu thiết kế sai và phải sửa lại tài liệu.
- [ ] **Step 5: Viết `chuan_hoa_anh`** theo thuật toán:
  1. Giải nén bằng `cv2.imdecode` (tự xoay theo EXIF), chuyển xám.
  2. **Ảnh scan sạch thì chép nguyên file:** `find_corner_markers` tìm đủ 4 góc, khung góc phủ ≥ 85% chiều rộng và chiều cao ảnh, các cạnh đối lệch nhau ≤ 2%, và khớp ≥ 5/6 ô giữa mép.
  3. Ngược lại: ngưỡng thích nghi, lấy đường viền bằng `RETR_LIST`, giữ hình có diện tích 0,00004–0,002 lần ảnh, tỷ lệ cạnh 0,6–1,6, độ đầy ≥ 0,85 so với `minAreaRect` (loại ô tròn vì chỉ đạt 0,785).
  4. Bốn góc là các điểm cực trị theo `x+y` và `y−x`.
  5. Thử cả 4 chiều xoay; nắn về khung 2120×2920 (lề 60 px); chọn chiều khớp nhiều ô giữa mép nhất trong sai số ±25 px. Dưới 5/6 ô thì ném `THIEU_GOC`.
  6. Khử bóng bằng cách chia cho nền đã làm mờ; tô trắng 30 px ngoài cùng; lưu JPEG chất lượng 92.
  7. Kiểm tra lại bằng `find_corner_markers`: cả 4 góc lệch ≤ 15 px so với vị trí mong đợi, nếu không thì ném `THIEU_GOC`.
- [ ] **Step 6: Chạy lại.** Run: `python -m pytest tests/test_anh_chup.py -v`. Expected: PASS toàn bộ.
- [ ] **Step 7: Commit** `chuẩn hóa ảnh chụp trước khi chấm`.

### Task 4: Kỳ chấm

**Files:**
- Create: `app/src/main/python/ky_cham.py`; Modify: `app/src/main/python/cham_api.py`
- Test: `tests/test_ky_cham.py`, `tests/test_cham_api.py`

**Interfaces:**
- Consumes: Task 2 (`kiem_tra_dap_an`, `load_answer_keys`, `load_student_list`, `xuat_bang_diem`, `export_score_distribution`), Task 3 (`chuan_hoa_anh`, `AnhKhongDat`)
- Produces trong `ky_cham.py` (`goc` là thư mục lưu trữ):
  - `tao_ky(goc, ten, cau_hinh, dap_an, ds_hs=None) -> dict` có `id`, `canh_bao`, `so_ma_de`, `so_hs`
  - `danh_sach_ky(goc) -> list[dict]` có `id, ten, ngay_tao, so_bai, so_can_kiem_tra`; `xoa_ky(goc, ky_id) -> None`
  - `cham_anh(goc, ky_id, anh, giam=1) -> dict`: `{"ket_qua": "DA_LUU"|"TRUNG"|"TU_CHOI", "bai": dict|None, "trung_voi": dict|None, "ly_do": str}`
  - `danh_sach_cho(goc, ky_id) -> list[dict]`; `xu_ly_trung(goc, ky_id, cho_id, cach) -> dict|None` với `cach` là `"THAY"|"GIU_CA_HAI"|"BO"`
  - `danh_sach_bai(goc, ky_id, tim="", chi_can_kiem_tra=False) -> list[dict]`; `sua_bai(goc, ky_id, bai_id, sbd, ma_de) -> dict`
  - `xuat(goc, ky_id, loai, dich) -> None` với `loai` là `"BANG_DIEM"|"PHO_DIEM"`
- Produces trong `cham_api.py`: cùng tên hàm, tham số đơn giản hoặc chuỗi JSON, luôn trả `{"ok": true, "du_lieu": ...}` hoặc `{"ok": false, "loi": "<tiếng Việt>"}`
- `cau_hinh`: `p1_count, p1_weight, p2_count, p2_diem (danh sách 4 số), p3_count, p3_weight, bw_mode`. Ngưỡng độ đậm cố định `0.28` như mặc định bản Windows. Dùng danh sách cho `p2_diem` vì JSON biến khóa số của `p2_score_map` thành chuỗi, làm điểm Phần II về 0.
- `bai`: các khóa giống bản ghi của bản Windows (`SBD, HoTen, Lop, … P3_Ans`), thêm `id`.

- [ ] **Step 1: Viết kiểm thử** (ảnh lấy từ `phieu_gia`)
  - `test_cham_va_mo_lai`: tạo kỳ, chấm 1 ảnh, nạp lại module, `danh_sach_bai` còn đúng 1 bài, đúng tên và `TongDiem`; `Diem_P2 > 0`.
  - `test_diem_bang_ban_windows`: cùng một ảnh scan giả, `TongDiem` bằng `grade_sheet` gọi trực tiếp.
  - `test_trung_sbd`: chấm 2 ảnh cùng SBD thì lần hai trả `TRUNG`; `THAY` còn 1 bài, `GIU_CA_HAI` còn 2 bài đều `CẦN KIỂM TRA`, `BO` giữ bài cũ.
  - `test_sbd_mo_khong_tinh_la_trung`: hai bài có `?` trong SBD đều được lưu.
  - `test_cau_hoi_trung_con_sau_khi_tat`: sau `TRUNG`, nạp lại, `danh_sach_cho` vẫn có 1 mục.
  - `test_sua_thanh_sbd_da_co`: `sua_bai` sang SBD của bài khác thì `TrangThai == "CẦN KIỂM TRA"`, `GhiChu` chứa `"Trùng SBD"`.
  - `test_sua_ma_de_khong_co`: ném `ValueError` chứa mã đề, bài không đổi.
  - `test_sbd_ngoai_danh_sach`: `TrangThai == "CẦN KIỂM TRA"`.
  - `test_ghi_do_dang`: giả lập lỗi ngay trước `os.replace`, `ky.json` cũ vẫn đọc được.
  - `test_dap_an_sai_khong_tao_ky`: `tao_ky` ném lỗi thì `danh_sach_ky` rỗng, không sót thư mục.
  - `test_tim_kiem`: tìm theo một phần tên, không phân biệt hoa thường, và theo một phần SBD.
  - `test_api_bao_loi_tieng_viet`: file đáp án sai trả `ok == false`, `loi` không chứa `Traceback`.
- [ ] **Step 2: Chạy để thấy hỏng.** Run: `python -m pytest tests/test_ky_cham.py tests/test_cham_api.py -v`
- [ ] **Step 3: Viết `ky_cham.py` và `cham_api.py`.** Mỗi kỳ là thư mục `ky/<id>/` gồm `ky.json` và `anh/`. Ghi JSON ra file tạm rồi `os.replace`; ảnh được ghi xong trước JSON. Ghép tên và ghi chú theo đúng logic `_run_worker`, `_lookup_student`, `_apply_edit` của bản Windows.
- [ ] **Step 4: Chạy toàn bộ `tests`.** Expected: PASS.
- [ ] **Step 5: Commit** `lưu kỳ chấm, trùng SBD và sửa bài`.

### Task 5: Cầu nối Kotlin

**Files:**
- Create: `app/src/main/java/vn/chamthi/offline/LoiCham.kt`, `MoHinh.kt`, `UngDung.kt`
- Test: `app/src/androidTest/java/vn/chamthi/offline/LoiChamTest.kt`; ảnh và Excel giả trong `app/src/androidTest/assets/` do `tests/tao_mau_android.py` sinh ra

**Interfaces:**
- Consumes: các hàm `cham_api` ở Task 4
- Produces: `class LoiCham(context: Context)` với các hàm `suspend`: `danhSachKy(): List<KyTomTat>`, `taoKy(ten: String, cauHinh: CauHinh, dapAn: File, danhSachHs: File?): KetQuaTao`, `xoaKy(kyId: String)`, `chamAnh(kyId: String, anh: File): KetQuaCham`, `danhSachCho(kyId: String): List<BaiCho>`, `xuLyTrung(kyId: String, choId: String, cach: CachXuLy): Bai?`, `danhSachBai(kyId: String, tim: String, chiCanKiemTra: Boolean): List<Bai>`, `suaBai(kyId: String, baiId: String, sbd: String, maDe: String): Bai`, `xuat(kyId: String, loai: LoaiXuat, dich: File)`; lỗi nghiệp vụ ném `LoiNghiepVu(message)`

- [ ] **Step 1: Viết kiểm thử trên máy ảo:** `chamPhieuGiaTrenAndroid` (cùng ảnh `phieu_gia` ra đúng SBD, mã đề, 3 phần và tổng điểm như trên máy tính), `anh48MpKhongVang`, `anhXoayTheoExif`, `xuatBangDiemMoDuoc` (file có chữ ký ZIP và > 0 byte), `loiHienTiengViet`.
- [ ] **Step 2: Chạy để thấy hỏng.** Run: `./gradlew connectedMayAoDebugAndroidTest`
- [ ] **Step 3: Viết cầu nối.** Mọi lời gọi Python chạy trên một luồng riêng duy nhất. `chamAnh` đọc kích thước ảnh trước và chọn `giam` nhỏ nhất để ảnh còn ≤ 16 MP. Dữ liệu nằm trong `filesDir`.
- [ ] **Step 4: Chạy lại trên `chamthi35` và `chamthi24`.** Expected: PASS.
- [ ] **Step 5: Commit** `cầu nối Kotlin với lõi Python`.

### Task 6: Màn hình danh sách và tạo kỳ chấm

**Files:**
- Create: `man_hinh/DanhSachKy.kt`, `man_hinh/TaoKy.kt`, `man_hinh/DieuHuong.kt`, `man_hinh/GiaoDien.kt`; Modify: `MainActivity.kt`
- Test: `app/src/androidTest/java/vn/chamthi/offline/TaoKyTest.kt`

**Interfaces:**
- Consumes: `LoiCham.danhSachKy`, `taoKy`, `xoaKy`
- Produces: điều hướng `DieuHuong(loiCham)` với các đường `ky`, `ky/tao`, `ky/{id}/chup`, `ky/{id}/ket_qua`, `ky/{id}/bai/{baiId}`

- [ ] **Step 1: Viết kiểm thử giao diện:** chọn mẫu Toán hiện `Tổng điểm tối đa: 10.00`; đáp án 120 câu hiện lý do từ chối và ở lại màn hình; tạo thành công thì chuyển sang màn hình chụp; xóa kỳ phải xác nhận trước.
- [ ] **Step 2: Chạy để thấy hỏng**, rồi **viết hai màn hình.** Bốn mẫu môn lấy số từ `PRESETS`; mẫu "Tùy chỉnh" mở các ô số câu và điểm, giới hạn 0–40, 0–4, 0–6 như bản Windows. Có công tắc "Phiếu đen trắng / photocopy". Chọn file bằng trình chọn của Android, sao chép vào bộ nhớ tạm rồi mới đọc.
- [ ] **Step 3: Chạy lại và chụp màn hình để xem bằng mắt** ở chế độ sáng, tối và cỡ chữ lớn. Expected: PASS, không chữ nào bị cắt.
- [ ] **Step 4: Commit** `màn hình kỳ chấm`.

### Task 7: Màn hình chụp và chấm

**Files:**
- Create: `man_hinh/Chup.kt`, `ChupViewModel.kt`; Modify: `AndroidManifest.xml`
- Test: `app/src/androidTest/java/vn/chamthi/offline/ChupTest.kt`

**Interfaces:**
- Consumes: `LoiCham.chamAnh`, `danhSachCho`, `xuLyTrung`
- Produces: `ChupViewModel.xuLyAnh(tep: List<File>)`, dùng chung cho camera và ảnh nhập

- [ ] **Step 1: Viết kiểm thử:** `xuLyAnh` với phiếu giả hiện tên, mã đề, điểm; ảnh thiếu góc hiện `Không thấy đủ 4 góc phiếu. Hãy chụp lại.` và số bài không tăng; trùng SBD hiện hộp thoại có `Thay bài cũ`, `Giữ cả hai`, `Bỏ bài mới`; nhập 5 ảnh có 1 ảnh hỏng thì chấm 4 và nêu tên ảnh hỏng; từ chối camera hiện lời giải thích và nút `Chọn ảnh có sẵn` vẫn dùng được.
- [ ] **Step 2: Chạy để thấy hỏng**, rồi **viết màn hình.** CameraX chụp chất lượng cao, tỷ lệ 4:3, khoảng 12 MP; khung ngắm tỷ lệ 2000:2800; nút đèn flash. Kết quả hiện ngay trên khung ngắm, nút chụp sẵn sàng khi chấm xong. Nhập nhiều ảnh thì gom các câu hỏi trùng, hỏi lần lượt ở cuối. Xóa ảnh gốc tạm sau khi chấm.
- [ ] **Step 3: Chạy lại; mở camera ảo và chụp một lần** để chắc luồng camera chạy. Expected: PASS; ảnh cảnh ảo bị từ chối vì không có góc phiếu.
- [ ] **Step 4: Commit** `chụp và chấm từng phiếu`.

### Task 8: Kết quả, sửa bài và xuất Excel

**Files:**
- Create: `man_hinh/KetQua.kt`, `man_hinh/ChiTietBai.kt`, `XuatFile.kt`, `app/src/main/res/xml/duong_dan_chia_se.xml`
- Test: `app/src/androidTest/java/vn/chamthi/offline/KetQuaTest.kt`

**Interfaces:**
- Consumes: `LoiCham.danhSachBai`, `suaBai`, `xuat`

- [ ] **Step 1: Viết kiểm thử:** tìm theo tên lọc đúng; công tắc `Chỉ bài cần kiểm tra`; sửa mã đề thì điểm đổi ngay; mã đề không có trong đáp án hiện lỗi và giữ điểm cũ; chưa có bài thì nút xuất bị khóa.
- [ ] **Step 2: Chạy để thấy hỏng**, rồi **viết hai màn hình.** Chi tiết bài hiện ảnh phiếu đã chuẩn hóa, phóng to được, cùng điểm từng phần. Xuất có hai cách: `Lưu vào máy` (trình chọn nơi lưu của Android) và `Chia sẻ` (FileProvider). Tên file mặc định: `KetQua_<tên kỳ>.xlsx`, `ThongKe_PhoDiem_<tên kỳ>.xlsx`.
- [ ] **Step 3: Chạy lại;** kéo một file xuất ra máy tính, mở bằng openpyxl, đối chiếu tên cột và điểm. Expected: PASS.
- [ ] **Step 4: Commit** `kết quả, sửa bài và xuất Excel`.

### Task 9: Đóng gói và nghiệm thu

**Files:**
- Create: `README.md`, `tools/do_chinh_xac.py`, `khoa_ky/` (ngoài git); Modify: `app/build.gradle.kts`

- [ ] **Step 1: Tạo khóa ký** `khoa_ky/chamthi.jks` với mật khẩu ngẫu nhiên lưu trong `khoa_ky/khoa.properties`. Nhắc người dùng sao lưu thư mục này: mất khóa thì không cập nhật đè lên bản đã cài được.
- [ ] **Step 2: Build.** Run: `./gradlew assembleDienThoaiRelease assembleMayAoRelease`. Expected: BUILD SUCCESSFUL; chép bản điện thoại thành `ChamThi-1.0.apk` ở thư mục gốc.
- [ ] **Step 3: Kiểm tra gói.** Run: `apksigner verify` và `aapt2 dump permissions` trên `ChamThi-1.0.apk`. Expected: chữ ký hợp lệ; có `CAMERA`, không có `INTERNET` (AndroidX tự thêm một quyền nội bộ `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`, chấp nhận được).
- [ ] **Step 4: Cài bản `mayAo` release lên `chamthi35`** và đi hết luồng: tạo kỳ, nhập ảnh, sửa, xuất, tắt hẳn rồi mở lại.
- [ ] **Step 5: Viết `tools/do_chinh_xac.py`:** đọc `mau_thu/*.jpg` và `mau_thu/dung.csv` (`ten_file,sbd,ma_de,diem`), in số ảnh bị từ chối, sai SBD, sai mã đề, sai điểm **mà không được đánh dấu cần kiểm tra**.
- [ ] **Step 6: Đo trên 10–20 ảnh thật của người dùng.** Expected: không có bài nào sai điểm mà vẫn ghi `OK`. Chưa có ảnh thì ghi rõ trong README và báo cáo rằng độ chính xác với ảnh chụp chưa được đo.
- [ ] **Step 7: Người dùng cài `ChamThi-1.0.apk` lên điện thoại thật** và chụp thử. Máy ảo không chạy bản `arm64-v8a`, nên đây là lần kiểm tra đầu tiên của đúng gói sẽ phát hành.
- [ ] **Step 8: Viết `README.md`** (cách cài, cách chụp, định dạng file đáp án, cách build lại) và commit `bản 1.0`.
