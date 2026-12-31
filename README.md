# Chấm thi trên Android

Chụp phiếu trả lời trắc nghiệm (mẫu Bộ GD&ĐT 2025) bằng điện thoại, có điểm ngay, xuất Excel. Chạy hoàn toàn không cần mạng: ứng dụng không xin quyền Internet, ảnh và điểm chỉ nằm trong máy.

Đây là bản Android của `app_cham_thi` (Windows). Ba file `omr_engine.py` (đọc phiếu), `can_phieu.py` (nắn ảnh) và `xem_lai.py` (xem lại, sửa đáp án) giống bản Windows từng byte. Điện thoại chỉ chấm phiếu mẫu Bộ, chưa có mẫu QM 2025 và TNMaker.

## Cài đặt

1. Chép `ChamThi-1.1.apk` sang điện thoại (Android 7.0 trở lên, chip 64-bit) rồi mở file đó.
2. Android hỏi thì cho phép cài ứng dụng từ nguồn này.
3. Khi chụp lần đầu, cho phép dùng camera. Không cho phép thì vẫn chấm được ảnh có sẵn trong máy.

Đang dùng bản 1.0 thì cài đè lên, không cần gỡ. Kỳ chấm, điểm và ảnh cũ vẫn còn; bài cũ không bị chấm lại.

## Cách dùng

1. **Tạo kỳ chấm:** chọn file đáp án, thêm danh sách học sinh nếu có, chọn môn.
2. **Chụp:** đặt phiếu phẳng, đủ sáng, thấy cả 4 ô vuông đen ở 4 góc. Điểm hiện ngay dưới khung ngắm. Có thể chọn nhiều ảnh có sẵn (JPEG, PNG) để chấm một lượt.
3. **Kết quả:** tìm theo tên hoặc số báo danh, lọc bài cần kiểm tra. Mở một bài để xem lại từng chỗ máy nghi ngờ ngay trên ảnh phiếu, hoặc chạm vào câu bất kỳ để sửa đáp án, số báo danh, mã đề. Sửa xong điểm tính lại ngay.
4. **Xuất Excel:** bảng điểm hoặc phổ điểm, lưu vào máy hoặc chia sẻ.

Bài hiện màu cam là bài máy không chắc: mờ số báo danh, mã đề lạ, trùng số báo danh, không có trong danh sách, không thấy rõ ô tròn (lóa sáng, bị che) hoặc có câu tô sai quy định. Hãy xem lại các bài này trước khi công bố điểm.

Giấy hơi cong thì ứng dụng tự nắn từng vùng ô. Cong nhiều thì ứng dụng không chấm mà nhắc vuốt phẳng rồi chụp lại.

### Câu tô sai quy định thì chưa chấm

Câu có dấu hiệu tô sai (tô hai ô, tô quá nhạt, tô chưa kín, tẩy chưa sạch, bị lóa) tạm thời không có điểm và được báo lên để giáo viên quyết định: chọn đáp án, hoặc "Không tính điểm". Trong lúc chờ, bài ghi rõ còn bao nhiêu câu chưa chấm và điểm là tạm tính. Phần II xét từng ý: ý tô sai chưa tính, các ý khác của câu vẫn tính.

Ô tô được hơn nửa vẫn tính là đáp án, kể cả dấu X đậm, vì không phân biệt được chắc chắn với ô tô ẩu.

Gỡ ứng dụng hoặc xóa kỳ chấm là mất dữ liệu, nên hãy xuất Excel trước.

## File Excel

**Đáp án** (`.xlsx`): mỗi dòng một mã đề. Cột đầu là `Mã đề`, tiếp theo là `P1.1`, `P1.2`… (A/B/C/D), `P2.1a`, `P2.1b`… (Đ/S), `P3.1`, `P3.2`… (số).

**Danh sách học sinh** (`.xlsx`): cột `SBD`, `Họ và tên`, `Lớp`, có thể thêm `Ngày sinh`, `Phòng`.

## Độ chính xác

- Đã thử với phiếu vẽ bằng máy tính trong 15 điều kiện (nghiêng, bóng, lóa, nhiễu, ảnh nhỏ, giấy cong, photocopy). Khoảng 3.470 câu tô rõ: không câu nào đọc sai mà không báo. Khoảng 1.290 chỗ tô hai ô: đều được báo. Đổi lại, khoảng 1 đến 2% câu tô rõ vẫn bị báo thừa, nhất là khi lóa.
- Ô tẩy chưa sạch mà không tô lại ô khác: 3 trong 213 chỗ vẫn bị đọc thành đáp án mà không báo.
- **Ảnh chụp bằng điện thoại: chưa được đo trên phiếu thật.** Ngoài phiếu vẽ mới có hai phiếu quét thật. Trước khi dùng cho kỳ thi thật, hãy đo với 10 đến 20 phiếu đã chấm tay:

  1. Tạo thư mục `mau_thu/` gồm các ảnh `.jpg` (nên có cả phiếu bị gấp, hơi nhăn, có câu tô hai ô hoặc tẩy xóa), `dap_an.xlsx` và `dung.csv` với các cột `ten_file,sbd,ma_de,diem`.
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
