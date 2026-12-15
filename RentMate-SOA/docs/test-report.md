# RENTMATE – AUTOMATED TESTING REPORT

## 1. Mục tiêu

Báo cáo trình bày kết quả kiểm thử tự động của hệ thống RentMate trong giai đoạn Week 15.

Các mục tiêu chính:

- Đánh giá tính đúng đắn của các chức năng backend.
- Kiểm tra hoạt động của API và các nghiệp vụ chính.
- Đo lường mức độ bao phủ mã nguồn (test coverage).
- Xác định những phần mã nguồn chưa được kiểm thử đầy đủ.
- Cung cấp bằng chứng đánh giá chất lượng phần mềm trước khi phát hành.

## 2. Môi trường kiểm thử

| Thành phần | Cấu hình |
|---|---|
| Ngôn ngữ | Python 3.12.10 |
| Framework | Flask |
| Test framework | pytest 9.2.0 |
| Coverage plugin | pytest-cov 7.1.0 |
| Database | SQLite |
| Tổng số test | 263 |

Kiểm thử được thực hiện trên môi trường Windows với Python virtual environment của dự án.

## 3. Phạm vi kiểm thử

### 3.1. API-level testing

Các nhóm kiểm thử API được tổ chức trong thư mục `tests/`:

| Test module | Số test |
|---|---:|
| `test_api_errors.py` | 11 |
| `test_api_item_images.py` | 28 |
| `test_api_rental_requests.py` | 13 |
| `test_api_review.py` | 9 |
| `test_api_smoke.py` | 26 |
| **Tổng** | **87** |

Các nhóm kiểm thử tập trung vào:

- Xử lý lỗi API và response.
- Quản lý hình ảnh tài sản.
- Quy trình tạo và xử lý yêu cầu thuê.
- Chức năng đánh giá.
- Kiểm tra các luồng API cơ bản.

### 3.2. Unit testing

Các kiểm thử đơn vị được tổ chức trong `tests/unit/`:

| Test module | Số test |
|---|---:|
| `test_auth_service.py` | 8 |
| `test_catalog_service.py` | 11 |
| `test_catalog_validation.py` | 42 |
| `test_item_images.py` | 14 |
| `test_rental_service.py` | 48 |
| `test_review_service.py` | 53 |
| **Tổng** | **176** |

Các nhóm unit test tập trung vào:

- Authentication service.
- Catalog service và validation.
- Xử lý hình ảnh tài sản.
- Rental service.
- Review service.

## 4. Kết quả thực thi

Kết quả chạy toàn bộ test suite:

| Chỉ số | Kết quả |
|---|---:|
| Total tests | 263 |
| Passed | 263 |
| Failed | 0 |
| Error | 0 |
| Pass rate | 100% |
| Execution time | 60,50 giây |

**Kết luận:** Toàn bộ 263 test đã vượt qua trong lần chạy được ghi nhận. Không có trường hợp test thất bại.

## 5. Kết quả Test Coverage

### 5.1. Tổng quan

| Chỉ số | Giá trị |
|---|---:|
| Total statements | 1.061 |
| Covered statements | 992 |
| Missing statements | 69 |
| Overall coverage | 93% |

Coverage được đo bằng pytest-cov.

### 5.2. Coverage theo module

| Module | Coverage |
|---|---:|
| `backend/app.py` | 91% |
| `marketplace/auth.py` | 58% |
| `marketplace/errors.py` | 100% |
| `marketplace/extensions.py` | 100% |
| `models/` | 100% |
| `modules/auth/routes.py` | 88% |
| `modules/auth/service.py` | 100% |
| `modules/catalog/images.py` | 91% |
| `modules/catalog/repository.py` | 77% |
| `modules/catalog/routes.py` | 86% |
| `modules/catalog/service.py` | 100% |
| `modules/catalog/validation.py` | 100% |
| `modules/rental/routes.py` | 100% |
| `modules/rental/service.py` | 91% |
| `modules/review/routes.py` | 100% |
| `modules/review/service.py` | 90% |
| `seed_data.py` | 98% |

Các module model, validation và một số service quan trọng đạt 100% coverage.

### 5.3. Phân tích phần chưa được kiểm thử

Tổng cộng còn 69 statements chưa được thực thi.

Một số module cần chú ý:

- `marketplace/auth.py`: coverage 58%, còn 5 statements chưa được thực thi.
- `catalog/repository.py`: coverage 77%, còn 5 statements.
- `catalog/routes.py`: coverage 86%, còn 19 statements.
- `auth/routes.py`: coverage 88%, còn 5 statements.
- `rental/service.py`: coverage 91%, còn 16 statements.
- `review/service.py`: coverage 90%, còn 8 statements.

Các dòng chưa được thực thi tập trung ở một số nhánh xử lý điều kiện, ngoại lệ và các trường hợp phụ.

Đối với `marketplace/auth.py`, cần lưu ý module có chứa cơ chế demo token cũ. Coverage thấp tại đây không đồng nghĩa với việc cơ chế JWT đang được sử dụng trong các API chính bị lỗi.

Coverage 93% thể hiện mức độ thực thi statements trong phạm vi kiểm thử, không chứng minh tuyệt đối rằng mọi tình huống nghiệp vụ hoặc mọi lỗ hổng đều đã được phát hiện.

## 6. Phân tích giới hạn kiểm thử

Mặc dù toàn bộ test suite đã vượt qua, vẫn còn một số giới hạn:

1. Một số nhánh xử lý ngoại lệ và điều kiện phụ chưa được thực thi.
2. Coverage chưa đạt 100% ở toàn bộ backend.
3. Chưa có bằng chứng về kiểm thử bảo mật chuyên sâu hoặc penetration testing.
4. Kiểm thử hiệu năng được thực hiện riêng bằng k6, không thay thế cho unit test hoặc integration test.
5. Kết quả kiểm thử phản ánh môi trường local, chưa đại diện hoàn toàn cho môi trường production.

Các nội dung này cần được xem xét trong những giai đoạn phát triển tiếp theo.

## 7. Liên kết với các báo cáo kiểm thử khác

Bộ bằng chứng kiểm thử Week 15 bao gồm:

| Loại kiểm thử | Tài liệu/bằng chứng |
|---|---|
| Automated testing | `reports/test-report.md` |
| Test coverage | `reports/coverage.xml` nếu được tạo thành công; HTML report trong `htmlcov/` |
| Performance testing | `reports/performance-report.md` |
| Performance test script | `performance/k6-items.js` |
| Security review | `reports/security-review.md` |
| API workflow testing | Postman collection |

Lưu ý: Security review hiện là kết quả rà soát mã nguồn và cấu hình; cần bổ sung bằng chứng chạy thực tế cho kịch bản truy cập trái phép.

## 8. Kết luận

Kết quả kiểm thử cho thấy backend RentMate có mức độ bao phủ kiểm thử đạt 93%, với 263/263 test thành công trong lần chạy được ghi nhận.

Các chức năng authentication, catalog, rental, review, validation và xử lý lỗi đã có các nhóm kiểm thử tương ứng.

Bên cạnh kết quả tích cực, hệ thống vẫn còn 69 statements chưa được thực thi. Nhóm cần tiếp tục xem xét các nhánh xử lý chưa được bao phủ, đồng thời kết hợp kết quả functional testing, security review và performance testing để đánh giá chất lượng tổng thể.

Báo cáo này là một phần bằng chứng kiểm thử tự động phục vụ đánh giá và phát hành phiên bản RentMate Week 15.