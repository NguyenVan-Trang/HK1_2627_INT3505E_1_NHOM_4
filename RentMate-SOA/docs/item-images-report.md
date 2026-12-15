# Báo cáo chức năng ảnh món đồ

Ngày cập nhật: 15/12/2026. Nhánh: `huy`.

## 1. Tóm tắt

Chủ đồ tải ảnh lên khi đăng hoặc sửa món đồ. Ảnh hiện ở danh sách (ảnh bìa) và ở trang chi tiết (bộ ảnh có ảnh thu nhỏ). Đây là chức năng mở rộng ngoài phạm vi MVP ban đầu.

| Hạng mục | Kết quả |
|---|---|
| API | 2 endpoint mới: tải ảnh lên, xóa ảnh; `GET /items` và `GET /items/{itemId}` trả thêm `images` |
| Database | Dùng bảng `asset_images` có sẵn từ migration đầu, không cần migration mới |
| Giao diện web | Chọn và xem trước ảnh trong form, ảnh bìa ở danh sách, bộ ảnh ở trang chi tiết, xóa ảnh khi sửa |
| Kiểm thử tự động | 42 test mới; toàn bộ 263/263 đạt; độ bao phủ backend 93% |
| Postman | 7 request mới; cả collection 41 request, 68/68 kiểm tra đạt |
| OpenAPI | Thêm 2 endpoint, schema `ItemImage`, trường `images` của `Item`; trình kiểm tra báo 0 lỗi |

## 2. API

| Phương thức | Đường dẫn | Quyền | Mô tả |
|---|---|---|---|
| POST | `/api/v1/items/{itemId}/images` | Chủ đồ | Tải lên một hoặc nhiều ảnh, gửi dạng `multipart/form-data`, trường `images` |
| DELETE | `/api/v1/items/{itemId}/images/{imageId}` | Chủ đồ | Xóa một ảnh; các ảnh còn lại được đánh số lại từ 0 |
| GET | `/uploads/items/{tên tệp}` | Công khai | Tải tệp ảnh (nằm ngoài tiền tố `/api/v1`) |

Mỗi món đồ trả về thêm trường `images`, sắp theo `position`; ảnh có `position` 0 là ảnh bìa:

```json
"images": [
  { "imageId": "7d1f2c3a-...", "url": "/uploads/items/0b6c7d1e-....jpg", "position": 0 }
]
```

### Quy tắc và mã lỗi

| Trường hợp | HTTP | Mã lỗi |
|---|---|---|
| Không có tệp trong trường `images` | 400 | `NO_IMAGES` |
| Tệp không phải JPEG, PNG hoặc WebP | 400 | `INVALID_IMAGE` |
| Một tệp lớn hơn 5 MB | 413 | `IMAGE_TOO_LARGE` |
| Cả request lớn hơn 41 MB | 413 | `REQUEST_ENTITY_TOO_LARGE` |
| Món đồ sẽ có hơn 8 ảnh | 409 | `IMAGE_LIMIT_EXCEEDED` |
| Không phải chủ đồ | 403 | `FORBIDDEN` |
| Món đồ hoặc ảnh không tồn tại, hoặc ảnh thuộc món đồ khác | 404 | `ITEM_NOT_FOUND`, `IMAGE_NOT_FOUND` |
| Mã món đồ hoặc mã ảnh không phải UUID | 400 | `INVALID_ITEM_ID`, `INVALID_IMAGE_ID` |

Nếu một tệp trong lần tải bị từ chối, không tệp nào được lưu.

## 3. Thiết kế

- **Kiểm tra loại tệp theo nội dung.** Server đọc vài byte đầu của tệp (chữ ký JPEG, PNG, WebP), không tin tên tệp hay `Content-Type` do client gửi. Một tệp văn bản đổi tên thành `.png` vẫn bị từ chối.
- **Tên tệp do server đặt.** Mỗi ảnh được lưu với tên là một UUID mới cộng phần mở rộng theo loại đã phát hiện, nên client không chọn được đường dẫn lưu. Route phục vụ ảnh dùng `send_from_directory`, từ chối đường dẫn đi ra ngoài thư mục ảnh, và gửi kèm `X-Content-Type-Options: nosniff`.
- **Lưu trữ tách riêng.** Mọi thao tác với ổ đĩa nằm trong `backend/marketplace/modules/catalog/images.py`. Muốn chuyển sang lưu trữ đám mây (S3, Cloudinary) chỉ cần thay module này, không đổi API.
- **Nhất quán giữa tệp và database.** Tệp chỉ được ghi sau khi đã kiểm tra quyền và giới hạn số ảnh. Nếu ghi database thất bại, các tệp vừa ghi bị xóa. Khi xóa ảnh, bản ghi bị xóa trước; nếu tệp tạm thời không xóa được (ví dụ đang mở trên Windows), server ghi cảnh báo vào log thay vì trả lỗi.
- **Hiệu năng danh sách.** `GET /items` tải ảnh của cả trang bằng một truy vấn thêm (`selectinload`), không phải một truy vấn cho mỗi món đồ.
- **Cấu hình.** Thư mục lưu mặc định là `backend/uploads/` (đã bỏ qua trong Git), đổi được bằng biến môi trường `UPLOAD_FOLDER`.

Mã nguồn: `backend/marketplace/modules/catalog/images.py`, `service.py`, `routes.py`; `backend/marketplace/models/asset_image.py`; `frontend/src/components/ItemImages.jsx`.

## 4. Giao diện web

- **Form đăng và sửa món đồ:** khu "Ảnh món đồ" để chọn nhiều ảnh, xem trước, bỏ ảnh chưa tải. Ảnh đầu tiên được đánh dấu "Ảnh bìa". Trình duyệt kiểm tra trước loại tệp, dung lượng và số lượng để báo lỗi ngay. Ở trang sửa, chủ đồ xóa được ảnh đã lưu.
- **Danh sách:** mỗi thẻ hiện ảnh bìa; món chưa có ảnh hiện ô "Chưa có ảnh".
- **Trang chi tiết:** ảnh lớn và hàng ảnh thu nhỏ để chuyển ảnh.
- Nếu món đồ đã lưu nhưng tải ảnh lỗi, trang chuyển sang form sửa của món đồ đó, báo lỗi và giữ các ảnh đã chọn để thử lại.

Khi chạy `npm run dev`, Vite chuyển tiếp cả `/api` và `/uploads` tới backend ở cổng 5000.

## 5. Kiểm thử

| Tệp | Số test | Nội dung |
|---|---:|---|
| `tests/unit/test_item_images.py` | 14 | Nhận diện JPEG, PNG, WebP; từ chối GIF, PDF, SVG, WAV, tệp cụt; loại tệp theo nội dung chứ không theo tên; biên 5 MB |
| `tests/test_api_item_images.py` | 28 | Tải lên, thứ tự ảnh, hiện trong chi tiết và danh sách, phục vụ tệp, sai quyền, thiếu đăng nhập, sai mã, không có tệp, tệp sai loại, một tệp lỗi thì không lưu tệp nào, quá dung lượng, giới hạn 8 ảnh, dọn tệp khi lưu lỗi, xóa và đánh số lại, ảnh của món khác, chặn đường dẫn ra ngoài thư mục |

Toàn bộ: 263 đạt, 0 lỗi. Module ảnh: `catalog/service.py` 100%, `catalog/images.py` 91%.

**Postman.** Nhóm "Items" có thêm 7 request: tải ảnh, xem món đồ có ảnh, tải tệp ảnh, tệp không phải ảnh (400), không phải chủ đồ (403), xóa ảnh (204), tệp đã xóa (404). Tệp mẫu nằm ở `postman/fixtures/`. Chạy bằng Newman trên database mới: 41 request, 68 kiểm tra, 0 lỗi. CI chạy các request này tự động.

**Trình duyệt.** Một kịch bản tự động trên Chromium đã chạy qua: đăng nhập chủ đồ, chọn 3 ảnh và 1 tệp văn bản (trình duyệt báo lỗi tệp văn bản), đăng đồ, xem bộ ảnh ở trang chi tiết và ảnh bìa ở danh sách, xóa ảnh bìa ở trang sửa, và tải một tệp văn bản đổi đuôi `.png` (server từ chối, trang báo lỗi). Ở chiều rộng 390 px, trang chi tiết không bị tràn ngang.

## 6. Cách demo

1. Chạy backend và frontend như hướng dẫn trong README.
2. Đăng nhập `owner1@rentmate.invalid` (mật khẩu `RentMate-Demo-2026!`), bấm **Đăng đồ**, điền thông tin, bấm **Thêm ảnh** và chọn vài ảnh.
3. Bấm **Đăng đồ** để thấy bộ ảnh ở trang chi tiết, rồi về **Khám phá** để thấy ảnh bìa.
4. Bấm **Chỉnh sửa**, xóa ảnh bìa để thấy ảnh kế tiếp trở thành ảnh bìa.

## 7. Hạn chế

- Dữ liệu mẫu (`seed-data`) chưa có ảnh, nên các món có sẵn hiện ô "Chưa có ảnh".
- Chưa đổi được thứ tự ảnh; muốn đổi ảnh bìa phải xóa rồi tải lại.
- Ảnh được lưu nguyên bản, chưa nén hay tạo ảnh thu nhỏ ở server.
- Ảnh lưu trên ổ đĩa của máy chạy backend; khi triển khai nhiều máy chủ cần chuyển sang lưu trữ dùng chung.
- Khi ngừng đăng món đồ, ảnh vẫn được giữ lại.
