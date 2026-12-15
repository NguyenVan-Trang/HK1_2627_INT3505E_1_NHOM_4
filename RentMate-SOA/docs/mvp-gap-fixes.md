# Khắc phục hai lỗ hổng MVP

Ngày: 15/12/2026. Nhánh: `huy`.

Khi đối chiếu MVP với [project-brief.md](project-brief.md) mục 5.1, còn hai chức năng chưa đạt. Tài liệu này mô tả cách đã sửa và bằng chứng kiểm thử.

## 1. Chủ đồ không xem được yêu cầu thuê gửi tới mình

**Trước đây.** Luồng nghiệp vụ ghi "Owner xem và quyết định chấp nhận hoặc từ chối yêu cầu", nhưng không có API liệt kê yêu cầu thuê. Trên web:

- Người thuê phải gửi mã UUID của yêu cầu cho chủ đồ qua kênh khác.
- Chủ đồ dán mã đó vào ô "Xử lý yêu cầu" để duyệt.
- Danh sách "Yêu cầu tôi đã gửi" lưu trong `localStorage`, đổi trình duyệt hay thiết bị là mất.

**Sau khi sửa.** Thêm `GET /api/v1/rental-requests`:

| Tham số | Ý nghĩa |
|---|---|
| `role=renter` | Yêu cầu mình đã gửi |
| `role=owner` | Yêu cầu gửi tới đồ của mình |
| (không có `role`) | Cả hai |
| `status` | Lọc `PENDING`, `APPROVED` hoặc `REJECTED` |
| `page`, `limit` | Phân trang, tối đa 100 |

Mỗi dòng có thêm `itemName`, `renterName`, `createdAt` và `rentalId` (khi đã duyệt), để giao diện hiển thị mà không phải gọi thêm API. Tên món đồ, người thuê và giao dịch được lấy bằng JOIN trong cùng truy vấn.

**Bảo mật.** API chỉ trả yêu cầu mà người gọi là người thuê hoặc chủ món đồ. Người ngoài nhận danh sách rỗng, không thấy yêu cầu của người khác.

**Giao diện.** Trang "Yêu cầu thuê" có ba phần, tất cả lấy từ API:

1. **Yêu cầu gửi tới tôi:** mặc định lọc "Chờ duyệt"; mỗi yêu cầu có nút **Duyệt** và **Từ chối**, kèm tên người thuê và lời nhắn.
2. **Yêu cầu tôi đã gửi:** yêu cầu vừa gửi được tô sáng.
3. **Giao dịch thuê của tôi:** tự tải lại sau khi chủ đồ duyệt.

Đã bỏ ô nhập mã UUID, ô tra cứu giao dịch theo mã, và tệp `frontend/src/requestStore.js`.

## 2. Định dạng lỗi chưa thống nhất

**Trước đây.** Lỗi từ code nghiệp vụ có dạng `{"code", "message"}`, nhưng:

| Trường hợp | Phản hồi cũ |
|---|---|
| Đường dẫn không tồn tại | 404, trang HTML |
| Sai phương thức HTTP | 405, trang HTML |
| Thiếu token | 401, `{"msg": "Missing Authorization Header"}` |
| Token sai định dạng | **422**, `{"msg": "Not enough segments"}` |
| Lỗi không mong đợi | 500, trang HTML |

**Sau khi sửa.** Tệp mới [backend/marketplace/errors.py](../backend/marketplace/errors.py) đăng ký bộ xử lý lỗi chung cho Flask và cho Flask-JWT-Extended:

| HTTP | `code` |
|---|---|
| 401 | `UNAUTHORIZED` (thiếu token) |
| 401 | `INVALID_TOKEN` (sai định dạng hoặc sai chữ ký) |
| 401 | `TOKEN_EXPIRED` |
| 404 | `NOT_FOUND` |
| 405 | `METHOD_NOT_ALLOWED`, vẫn giữ header `Allow` |
| 500 | `INTERNAL_SERVER_ERROR`; chi tiết lỗi chỉ ghi vào log, không trả về client |

Token sai giờ trả **401** đúng như OpenAPI mô tả, thay vì 422.

## 3. Kiểm thử

| Loại | Kết quả |
|---|---|
| pytest | **221/221 đạt** (trước là 197), độ bao phủ backend **93%** |
| Test mới cho định dạng lỗi | [tests/test_api_errors.py](../tests/test_api_errors.py): 11 test, gồm token giả mạo bằng khóa khác, token hết hạn, và lỗi 500 không làm lộ chi tiết |
| Test mới cho danh sách yêu cầu | [tests/test_api_rental_requests.py](../tests/test_api_rental_requests.py): 13 test, gồm người ngoài không thấy yêu cầu của người khác |
| Postman (Newman) | 34 request, **57/57** kiểm tra đạt; thêm nhóm "Error Format" và 2 request danh sách yêu cầu |
| OpenAPI | 0 lỗi; thêm `GET /rental-requests`, ví dụ `INVALID_TOKEN`, `TOKEN_EXPIRED`, `NOT_FOUND` |
| Trình duyệt | Người thuê gửi yêu cầu, chủ đồ thấy trong "Yêu cầu gửi tới tôi" và bấm Duyệt, giao dịch mới xuất hiện ngay; token hỏng hiển thị "Phiên đăng nhập đã hết hạn hoặc chưa đăng nhập" |

Một test thứ tự sắp xếp ban đầu chỉ đạt khoảng một nửa số lần chạy: trên Windows, các yêu cầu tạo liên tiếp có thể trùng `created_at`. Test đã được sửa để kiểm tra điều API thực sự cam kết (phân trang không trùng, không sót, `createdAt` giảm dần), và đạt 6/6 lần chạy liên tiếp.

Độ bao phủ của các tệp đã sửa: `errors.py` 100%, `rental/routes.py` 100%, `rental/service.py` 90%.

## 4. Tương thích

- `GET /rental-requests` là endpoint mới, không ảnh hưởng client cũ.
- Lỗi token đổi từ `{"msg"}` sang `{"code", "message"}`, và mã 422 thành 401. Về hình thức đây là **thay đổi phá vỡ**, nhưng chấp nhận được vì OpenAPI v1 vốn đã quy định 401 với `{"code", "message"}`: thay đổi này đưa code về đúng hợp đồng đã công bố. Frontend vẫn đọc được cả hai dạng.
