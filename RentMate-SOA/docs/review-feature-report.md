# Báo cáo chức năng đánh giá (UC-05 Submit Review)

Ngày cập nhật: 15/12/2026. Nhánh: `huy`.

## 1. Tóm tắt

Người thuê có thể đánh giá món đồ và chủ đồ sau khi giao dịch thuê hoàn tất. Chức năng chạy được từ đầu đến cuối qua API và trên giao diện web.

| Hạng mục | Kết quả |
|---|---|
| API | 5 endpoint mới |
| Cơ sở dữ liệu | Bảng `reviews`, migration `4f1c2d9e8b7a` |
| Giao diện web | Xem đánh giá, gửi đánh giá, hoàn tất giao dịch |
| Dữ liệu mẫu | 5 giao dịch thuê, 4 đánh giá |
| Kiểm thử tự động | 197/197 test đạt, trong đó 62 test nằm ở hai tệp kiểm thử của chức năng đánh giá; độ bao phủ backend 92% |
| Postman | 28 request, 45/45 kiểm tra đạt |
| OpenAPI | Đủ 5 endpoint mới, trình kiểm tra báo 0 lỗi |

Trước khi có chức năng này, UC-05 nằm trong phạm vi MVP ([project-brief.md](project-brief.md), mục 3 và 5.1) nhưng chưa có endpoint nào.

## 2. Luồng nghiệp vụ

1. Chủ đồ duyệt yêu cầu thuê, hệ thống tạo giao dịch `CONFIRMED`.
2. Sau khi nhận lại đồ, chủ đồ đánh dấu giao dịch `COMPLETED`.
3. Người thuê gửi tối đa hai đánh giá cho giao dịch đó: một cho món đồ (`ITEM`), một cho chủ đồ (`OWNER`).
4. Mọi người xem được đánh giá và điểm trung bình, không cần đăng nhập.

## 3. API

Tiền tố chung: `/api/v1`.

| Phương thức | Endpoint | Quyền | Chức năng |
|---|---|---|---|
| POST | `/rentals/{rentalId}/reviews` | Người thuê | Gửi đánh giá |
| GET | `/items/{itemId}/reviews` | Công khai | Đánh giá của món đồ, điểm trung bình |
| GET | `/users/{userId}/reviews` | Công khai | Đánh giá mà chủ đồ nhận được, điểm trung bình |
| PATCH | `/rentals/{rentalId}` | Chủ đồ | Hoàn tất giao dịch |
| GET | `/rentals` | Đã đăng nhập | Giao dịch của chính mình, kèm các loại đánh giá đã gửi |

Ba endpoint `GET` có phân trang bằng `page` và `limit` (tối đa 100).

Hai endpoint cuối không phải là đánh giá, nhưng chức năng cần chúng:

- Chỉ giao dịch `COMPLETED` mới được đánh giá, mà trước đó không API nào chuyển được sang trạng thái này.
- Người thuê cần biết `rentalId` để gửi đánh giá, mà trước đó không API nào liệt kê giao dịch của họ.

### Ví dụ

```http
POST /api/v1/rentals/{rentalId}/reviews
Authorization: Bearer <token của người thuê>
Content-Type: application/json

{"reviewType": "ITEM", "rating": 5, "comment": "Máy đẹp, pin tốt."}
```

```json
{
  "data": {
    "reviewId": "550e8400-e29b-41d4-a716-446655440006",
    "rentalId": "550e8400-e29b-41d4-a716-446655440005",
    "reviewerId": "550e8400-e29b-41d4-a716-446655440002",
    "reviewerName": "Nguyen Van B",
    "reviewType": "ITEM",
    "targetItemId": "550e8400-e29b-41d4-a716-446655440003",
    "targetUserId": null,
    "rating": 5,
    "comment": "Máy đẹp, pin tốt.",
    "createdAt": "2026-12-15T10:00:00+00:00"
  }
}
```

### Lỗi khi gửi đánh giá

| HTTP | Mã lỗi | Trường hợp |
|---|---|---|
| 400 | `INVALID_REQUEST` | Body không phải JSON object |
| 400 | `VALIDATION_ERROR` | Sai loại đánh giá, điểm không phải số nguyên từ 1 đến 5, nhận xét quá 1000 ký tự |
| 401 | `UNAUTHORIZED`, `INVALID_TOKEN`, `TOKEN_EXPIRED` | Thiếu token, token sai hoặc hết hạn |
| 403 | `FORBIDDEN` | Không phải người thuê của giao dịch |
| 404 | `RENTAL_NOT_FOUND` | Không có giao dịch |
| 409 | `RENTAL_NOT_COMPLETED` | Giao dịch chưa hoàn tất |
| 409 | `REVIEW_ALREADY_EXISTS` | Đã gửi loại đánh giá này cho giao dịch |

## 4. Thiết kế

**Phân lớp.** Module `review` gồm `routes.py` (HTTP, phân trang) và `service.py` (quy tắc nghiệp vụ, truy vấn), giống module `rental`.

**Chống trùng ở hai lớp.** Service kiểm tra trước để trả lỗi rõ ràng. Ràng buộc `UNIQUE (rental_id, reviewer_id, review_type)` trong database chặn trường hợp hai request đến cùng lúc; service đổi lỗi đó thành 409.

**Ràng buộc dữ liệu.** Database cũng kiểm tra điểm từ 1 đến 5, loại đánh giá hợp lệ, và đối tượng khớp với loại: `ITEM` chỉ trỏ tới món đồ, `OWNER` chỉ trỏ tới người dùng.

**Truy vấn danh sách.** Tên người đánh giá và tên món đồ được lấy bằng JOIN cùng truy vấn chính, nên số truy vấn không tăng theo số dòng.

## 5. Giao diện web

| Trang | Nội dung mới |
|---|---|
| Chi tiết món đồ | Điểm trung bình, danh sách đánh giá có phân trang, điểm của chủ đồ |
| Yêu cầu thuê | Mục "Giao dịch thuê của tôi": chủ đồ bấm "Hoàn tất giao dịch", người thuê bấm "Đánh giá món đồ" hoặc "Đánh giá chủ đồ" |

![Trang chi tiết món đồ với danh sách đánh giá](images/review-item-page.png)

![Form gửi đánh giá trong trang Yêu cầu thuê](images/review-form.png)

## 6. Kiểm thử

Kết quả ngày 15/12/2026, chạy bằng `python -m pytest`: **197 đạt, 0 lỗi**.

| Tệp | Số test |
|---|---:|
| `tests/unit/test_review_service.py` | 53 |
| `tests/test_api_review.py` | 9 |
| `tests/unit/test_rental_service.py` | 48 |
| `tests/unit/test_catalog_validation.py` | 42 |
| `tests/test_api_smoke.py` | 26 |
| `tests/unit/test_catalog_service.py` | 11 |
| `tests/unit/test_auth_service.py` | 8 |

Các nhóm đã kiểm tra: gửi thành công, sai dữ liệu, sai quyền, giao dịch chưa hoàn tất, gửi trùng, điểm trung bình, phân trang, chạy `seed-data` hai lần không tạo trùng.

**Độ bao phủ.** Toàn backend đạt 92%. Module đánh giá: `models/review.py` 100%, `review/routes.py` 100%, `review/service.py` 90%. Thấp nhất là `marketplace/auth.py` (58%, token demo cũ) và `catalog/repository.py` (77%).

**Postman.** Collection có thêm nhóm "Review Workflow" gồm 11 request. Chạy cả collection bằng Newman: 28 request, 45 kiểm tra, 0 lỗi. Request ngừng đăng món đồ được chuyển sang nhóm "Cleanup" để chạy cuối cùng.

**OpenAPI.** `openapi-spec-validator` báo 0 lỗi. Hai lỗi có từ trước ở `/auth/register` và `/auth/login` (`examples` đặt sai chỗ) đã được sửa.

**Trình duyệt.** Một kịch bản tự động trên Chromium đã chạy qua: chủ đồ hoàn tất giao dịch, người thuê gửi hai đánh giá, khách chưa đăng nhập xem được đánh giá mới. Ở chiều rộng 390 px, trang chi tiết không bị tràn ngang.

**Migration.** Đã chạy upgrade và downgrade trên database tạm; `flask db check` xác nhận model khớp với schema.

**Chưa kiểm thử tự động.** Trường hợp hai request trùng đến đúng cùng lúc, và component React (dự án chưa có bộ test frontend).

## 7. Cách chạy và demo

```powershell
python -m flask --app backend.app:create_app db upgrade
python -m flask --app backend.app:create_app seed-data
python -m flask --app backend.app:create_app run --port 5000
```

Mở terminal khác, chạy `npm install` và `npm run dev` trong `frontend/`, rồi mở `http://localhost:5173`. Mật khẩu chung của tài khoản demo: `RentMate-Demo-2026!`.

1. Đăng nhập `owner1@rentmate.invalid`, vào **Yêu cầu thuê**, bấm **Hoàn tất giao dịch** ở Canon EOS R50 (01/12 đến 03/12).
2. Đăng xuất, đăng nhập `owner2@rentmate.invalid`, vào **Yêu cầu thuê**, bấm **Đánh giá món đồ**, chấm sao và gửi.
3. Mở trang Canon EOS R50 để thấy đánh giá mới và điểm trung bình thay đổi.

Để demo lại từ đầu, dùng một database trống: đặt biến `DATABASE_URL` trỏ tới tệp SQLite mới rồi chạy lại các lệnh trên.

## 8. Hạn chế

- Chủ đồ hoàn tất được giao dịch trước ngày kết thúc, kể cả trước ngày bắt đầu. Nhóm cần quyết định có chặn hay không; nếu chặn, giao dịch mới tạo sẽ không demo được ngay.
- Chủ đồ chưa đánh giá được người thuê. Tài liệu thiết kế xếp phần này vào giai đoạn mở rộng.
- Đánh giá đã gửi không sửa hoặc xóa được, và chưa có kiểm duyệt nội dung.

Hai hạn chế từng ghi ở đây đã được khắc phục ở commit sau (xem [mvp-gap-fixes.md](mvp-gap-fixes.md)): chủ đồ nay thấy danh sách yêu cầu gửi tới mình, và lỗi token trả về đúng định dạng chung.

## 9. Tích hợp liên tục (CI)

Dự án có một workflow GitHub Actions tự chạy kiểm thử mỗi khi có push hoặc pull request thay đổi thư mục `RentMate-SOA/`; cũng có thể chạy tay từ tab **Actions**. Vì `RentMate-SOA/` là thư mục con của repo, tệp workflow nằm ở gốc repo: `.github/workflows/rentmate-ci.yml`.

| Job | Các bước | Điều kiện đạt |
|---|---|---|
| Backend tests | Cài `requirements.txt`, `pytest`, `pytest-cov`; chạy `python -m pytest --cov=backend` | Mọi test đạt |
| Frontend build | `npm ci` (hoặc `npm install` nếu chưa có `package-lock.json`); `npm run build` | Vite build không lỗi |
| API tests (Newman) | Tạo database SQLite trống, chạy `flask db upgrade` và `flask seed-data`, khởi động backend ở cổng 5000, chạy Postman collection bằng Newman | Mọi kiểm tra trong collection đạt |

Job Newman chỉ chạy khi job pytest đã đạt. Mỗi lần chạy dùng database mới, nên kết quả không phụ thuộc dữ liệu cũ. Khi lỗi, job in log backend. Kết quả Newman được lưu dưới dạng JUnit trong artifact `newman-report`, tải về được từ trang của lần chạy.

**Chạy thử tại máy (15/12/2026)** với đúng các bước trên: pytest 221 đạt, 0 lỗi; frontend build thành công; Newman 34 request, 57 kiểm tra, 0 lỗi.

**Chưa có.** Workflow chưa triển khai tự động (CD) lên máy chủ nào; việc này cần tài khoản dịch vụ ngoài. Workflow chỉ chạy trên GitHub sau khi tệp được push lên repo.

## 10. Bằng chứng

- Commit `82d82a7`: API gửi và xem đánh giá, hoàn tất giao dịch, migration, test.
- Commit `feat: complete review feature across API, web and docs`: danh sách giao dịch, đánh giá chủ đồ, giao diện web, dữ liệu mẫu, Postman, báo cáo.
- Mã nguồn: `backend/marketplace/modules/review/`, `backend/marketplace/models/review.py`, `frontend/src/components/`.
- Đặc tả API: `api/openapi.yaml`.
- Postman: `postman/RentMate-Week14.postman_collection.json`.
- CI: `.github/workflows/rentmate-ci.yml` (ở gốc repo).
