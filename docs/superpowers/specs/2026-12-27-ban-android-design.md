# Thiết kế: Chấm thi trắc nghiệm bản Android

Trạng thái: hướng đi và thiết kế đã được duyệt trong trao đổi ngày 27/12/2026.
Mục nào ghi **(tự quyết)** là quyết định của người viết, chưa được hỏi riêng.

## Mục đích

Giáo viên chụp phiếu trả lời trắc nghiệm mẫu 2025 bằng điện thoại và có điểm ngay, không cần máy scan.
Lý do này là suy đoán đã nêu ra và không bị phản đối.

## Mục tiêu

1. **Kỳ chấm:** chọn file đáp án, danh sách học sinh (không bắt buộc) và mẫu môn: Toán, Lý/Hóa/Sinh, KTPL/Sử/Địa hoặc tùy chỉnh.
2. **Chấm:** chụp từng phiếu, thấy ngay tên, mã đề và điểm, rồi chụp tiếp. Vẫn chọn được ảnh có sẵn.
3. **Kết quả:** tìm theo tên hoặc số báo danh (SBD), lọc bài cần kiểm tra, sửa SBD/mã đề rồi tính lại điểm.
4. **Xuất:** lưu hoặc chia sẻ bảng điểm và phổ điểm bằng Excel, giống bản Windows.

## Quy tắc bắt buộc

- File đáp án sai dạng bị từ chối kèm lý do. `DapAn_Mau_120_Cau.xlsx` thuộc loại phải từ chối.
- Ảnh thiếu góc thì phải chụp lại, không chấm. Ảnh nhập từ máy cũng theo quy tắc này **(tự quyết)**.
- Trùng SBD thì hỏi: thay bài cũ hay giữ cả hai.
- Dữ liệu chỉ nằm trên máy. Ứng dụng không xin quyền Internet và không cho Android tự sao lưu lên đám mây.
- Thoát ra mở lại vẫn còn bài đã chấm.
- Có nút xóa kỳ chấm, phải xác nhận trước **(tự quyết)**: để gỡ dữ liệu học sinh cũ khỏi máy.
- Giữ công tắc "Phiếu đen trắng / photocopy" như bản Windows **(tự quyết)**.
- File đáp án phải có tên cột dạng `P1.1`, `P2.1a`, `P3.1` **(tự quyết)**: chặt hơn bản Windows, vốn đoán theo thứ tự cột.
- Bản Windows giữ nguyên, không sửa file nào trong `app_cham_thi`.

## Ngoài phạm vi

- iPhone, đồng bộ nhiều máy, tài khoản, đưa lên Google Play.
- Tạo hoặc sửa đáp án ngay trong ứng dụng.
- Sửa từng câu trả lời (bản Windows cũng chỉ sửa SBD và mã đề).
- Đổi cấu trúc điểm sau khi đã tạo kỳ chấm **(tự quyết)**: muốn đổi thì tạo kỳ mới.
- File `.xls` đời cũ **(tự quyết)**: chỉ nhận `.xlsx`.

## Điều sẽ khiến ứng dụng thất bại dù vẫn chạy

- Chấm sai mà không báo. Khi không chắc, ứng dụng phải từ chối ảnh hoặc ghi "CẦN KIỂM TRA".
- Cho điểm khác bản Windows trên cùng một ảnh scan và cùng đáp án.

## Các cách đã cân nhắc

| Cách | Được | Mất |
|---|---|---|
| **Chaquopy + Kotlin (đã chọn)** | Giữ lõi Python, kết quả khớp bản Windows, chạy không cần mạng | APK nặng; OpenCV bị giữ ở 4.5.1 và Python 3.10 |
| Bản web trên điện thoại | Không cần cài APK | Phải viết lại lõi chấm bằng JavaScript, dễ lệch kết quả |
| Chỉ đóng gói EXE | Ít việc nhất | Không chấm được trên điện thoại |

## Cách ứng dụng hoạt động

```
Ảnh chụp ─► chuẩn hóa ảnh ─► omr_engine (nguyên bản) ─► ghép tên, kiểm tra trùng ─► lưu kỳ chấm ─► Excel
                 │
                 └─ không đủ góc: báo chụp lại
```

- Toàn bộ xử lý nằm trong Python để kiểm thử được trên máy tính. Kotlin chỉ lo màn hình, camera và chọn/lưu file.
- `omr_engine.py` được sao chép **y nguyên từng byte** từ bản Windows.
- **Bước chuẩn hóa ảnh là phần mới bắt buộc.** `find_corner_markers` chỉ lấy các đường viền ngoài cùng
  (`RETR_EXTERNAL`). Khi phiếu nằm trên mặt bàn tối, cả mặt bàn thành một mảng bao quanh tờ giấy, nên 4 ô góc
  nằm bên trong sẽ bị bỏ qua. Điều này suy ra từ mã nguồn, sẽ được xác nhận bằng kiểm thử.
- Bước chuẩn hóa tìm 4 ô góc, nắn phẳng, khử bóng, xoay đúng chiều rồi tạo ảnh giống ảnh scan sạch cho lõi đọc.
- Ngoài 4 ô góc, phiếu còn 3 ô vuông ở mỗi mép trái/phải. Vị trí các ô này không đối xứng trên/dưới, nên dùng để
  xác nhận đúng mẫu phiếu và nhận ra ảnh chụp ngược.

## Ràng buộc kỹ thuật

- Android 7.0 (API 24) trở lên; máy 64-bit `arm64-v8a`, thêm `x86_64` cho máy ảo **(tự quyết)**.
- Python 3.10, vì bản OpenCV cho Android của Chaquopy cao nhất ở phiên bản này.
- Quyền duy nhất cần xin: camera. Từ chối camera thì vẫn nhập được ảnh có sẵn.
- Giao diện và thông báo bằng tiếng Việt.

## Rủi ro đã biết

- **Độ chính xác với ảnh chụp thật chưa đo được.** Thư mục hiện chỉ có 2 ảnh đã vẽ khung đỏ. Cần 10–20 ảnh phiếu
  chụp thật kèm đáp án đúng trước khi dùng cho kỳ thi.
- **Cài APK ngoài Google Play.** Google cho biết sẽ mở rộng quy định xác minh nhà phát triển ra toàn cầu từ năm 2027
  (https://developer.android.com/developer-verification). Tài khoản "limited distribution" miễn phí dành cho giáo viên,
  học sinh cho phép chia sẻ tới 50 máy.

## Để người làm tự quyết

Bố cục chi tiết, màu sắc, biểu tượng và chữ phụ trên màn hình, miễn là đúng các quy tắc ở trên.
