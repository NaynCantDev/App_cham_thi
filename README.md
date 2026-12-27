# Chấm thi trên Android

Chụp phiếu trả lời trắc nghiệm (mẫu Bộ GD&ĐT 2025) bằng điện thoại, có điểm ngay, xuất Excel. Chạy hoàn toàn không cần mạng: ứng dụng không xin quyền Internet, ảnh và điểm chỉ nằm trong máy.

Đây là bản Android của `app_cham_thi` (Windows). Lõi chấm `omr_engine.py` giữ nguyên từng byte.

## Cài đặt

1. Chép `ChamThi-1.0.apk` sang điện thoại (Android 7.0 trở lên, chip 64-bit) rồi mở file đó.
2. Android hỏi thì cho phép cài ứng dụng từ nguồn này.
3. Khi chụp lần đầu, cho phép dùng camera. Không cho phép thì vẫn chấm được ảnh có sẵn trong máy.

## Cách dùng

1. **Tạo kỳ chấm:** chọn file đáp án, thêm danh sách học sinh nếu có, chọn môn.
2. **Chụp:** đặt phiếu phẳng, đủ sáng, thấy cả 4 ô vuông đen ở 4 góc. Điểm hiện ngay dưới khung ngắm. Có thể chọn nhiều ảnh có sẵn (JPEG, PNG) để chấm một lượt.
3. **Kết quả:** tìm theo tên hoặc số báo danh, lọc bài cần kiểm tra. Mở một bài để xem ảnh phiếu và từng câu máy đọc được, sửa số báo danh hoặc mã đề, hoặc xóa bài.
4. **Xuất Excel:** bảng điểm hoặc phổ điểm, lưu vào máy hoặc chia sẻ.

Bài hiện màu cam là bài máy không chắc: mờ số báo danh, mã đề lạ, trùng số báo danh, không có trong danh sách, không thấy rõ ô tròn (lóa sáng, bị che) hoặc có câu đọc chưa chắc. Hãy xem lại các bài này trước khi công bố điểm.

Giấy hơi cong thì ứng dụng tự nắn từng vùng ô. Cong nhiều thì ứng dụng không chấm mà nhắc vuốt phẳng rồi chụp lại.

Câu tô hai ô đậm như nhau được tính là bỏ trống, giống bản Windows, và không có cảnh báo.

Gỡ ứng dụng hoặc xóa kỳ chấm là mất dữ liệu, nên hãy xuất Excel trước.

## File Excel

**Đáp án** (`.xlsx`): mỗi dòng một mã đề. Cột đầu là `Mã đề`, tiếp theo là `P1.1`, `P1.2`… (A/B/C/D), `P2.1a`, `P2.1b`… (Đ/S), `P3.1`, `P3.2`… (số).

**Danh sách học sinh** (`.xlsx`): cột `SBD`, `Họ và tên`, `Lớp`, có thể thêm `Ngày sinh`, `Phòng`.

## Độ chính xác

- Ảnh quét phẳng: điểm trùng với bản Windows. Lõi chấm đọc hơi lệch tâm ô tròn nên có thể sót ô đã tô; ứng dụng đọc lại lần nữa trên bản đã căn, thấy khác thì báo cần kiểm tra kèm câu trả lời có thể đúng.
- **Ảnh chụp bằng điện thoại: chưa được đo trên phiếu thật**, mới thử với phiếu vẽ bằng máy tính (nghiêng, bóng, nhiễu, giấy cong) và hai phiếu quét thật được uốn cong bằng máy tính. Trước khi dùng cho kỳ thi thật, hãy đo với 10 đến 20 phiếu đã chấm tay:

  1. Tạo thư mục `mau_thu/` gồm các ảnh `.jpg` (nên có cả phiếu bị gấp, hơi nhăn), `dap_an.xlsx` và `dung.csv` với các cột `ten_file,sbd,ma_de,diem`.
  2. Chạy `python tools/do_chinh_xac.py mau_thu --mon toan`.
  3. Dòng "SAI MÀ KHÔNG BÁO" phải bằng 0.

## Build lại

Công cụ nằm trong `D:\Android`, Python và Java nằm trong môi trường conda riêng `D:\Android\env-chamthi` (tạo lại từ `moi_truong.yml`). Chạy trong Git Bash:

```bash
source moi_truong.sh
python -m pytest tests -q -n 3          # kiểm thử lõi Python
bash tools/thu_android.sh               # kiểm thử trên máy ảo đang bật
./gradlew assembleDienThoaiRelease      # app/build/outputs/apk/dienThoai/release/
```

`local.properties` (không nằm trong git) cần hai dòng `sdk.dir` và `chaquopy.buildPython`.

**Khóa ký:** `khoa_ky/` không nằm trong git. Hãy sao lưu thư mục này ở nơi an toàn. Mất khóa thì không phát hành được bản cập nhật cài đè lên bản cũ, giáo viên phải gỡ ứng dụng và mất dữ liệu.

Mỗi lần phát hành, tăng `versionCode` và `versionName` trong `app/build.gradle.kts`.
