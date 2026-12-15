# RENTMATE – BÁO CÁO RÀ SOÁT BẢO MẬT

## 1. Mục tiêu

Đánh giá các cơ chế bảo mật hiện có của hệ thống RentMate, tập trung vào:

- Xác thực người dùng và quản lý phiên truy cập.
- Phân quyền và kiểm soát quyền sở hữu tài nguyên.
- Kiểm tra và xác thực dữ liệu đầu vào.
- Xử lý các request không có quyền truy cập.
- Bảo vệ thông tin nhạy cảm.
- Logging, monitoring và giới hạn tần suất request.

Phạm vi rà soát chủ yếu dựa trên việc kiểm tra mã nguồn backend và cấu hình ứng dụng. Đây không phải là một cuộc kiểm thử xâm nhập (penetration testing) toàn diện.

## 2. Phạm vi kiểm tra

Các thành phần được rà soát:

| Thành phần | Nội dung |
|---|---|
| Authentication | Đăng ký, đăng nhập, JWT |
| Authorization | Quyền sở hữu tài sản và quyền thao tác |
| Catalog | Tạo, sửa, xóa tài sản và quản lý hình ảnh |
| Rental | Tạo yêu cầu thuê, phê duyệt và quản lý giao dịch |
| Review | Quyền tạo đánh giá và kiểm tra dữ liệu |
| Configuration | Secret key, JWT expiration, CORS, debug |
| Logging | Ghi nhận lỗi và hoạt động quan trọng |
| Rate limiting | Kiểm tra cơ chế giới hạn request |

## 3. Kết quả rà soát

### 3.1. Authentication

Hệ thống sử dụng Flask-JWT-Extended để xác thực người dùng.

Các chức năng đã được ghi nhận:

- Người dùng đăng ký bằng thông tin tài khoản hợp lệ.
- Mật khẩu có yêu cầu tối thiểu 8 ký tự.
- Mật khẩu được xử lý thông qua các phương thức `set_password()` và `check_password()`.
- Đăng nhập thất bại trả về HTTP 401.
- Các API yêu cầu đăng nhập sử dụng `@jwt_required()`.
- JWT có thời hạn 3600 giây theo cấu hình hiện tại.

**Đánh giá:** Đã triển khai cơ chế xác thực JWT ở các API cần bảo vệ.

### 3.2. Authorization

Các API thay đổi dữ liệu được bảo vệ bằng JWT và có kiểm tra quyền thao tác.

Một số cơ chế cụ thể:

- Chủ sở hữu tài sản mới được phép cập nhật hoặc xóa tài sản.
- Các thao tác thêm và xóa hình ảnh có kiểm tra quyền sở hữu.
- Người thuê chỉ được xem các giao dịch mà họ tham gia.
- Chủ tài sản được phép xử lý yêu cầu thuê thuộc tài sản của mình.
- Chỉ người thuê mới được tạo đánh giá tương ứng.
- Người dùng không có quyền thao tác nhận phản hồi từ chối truy cập.

**Đánh giá:** Có cơ chế kiểm soát quyền truy cập ở cả tầng route và service đối với các nghiệp vụ quan trọng.

### 3.3. Input Validation

Hệ thống thực hiện kiểm tra dữ liệu đầu vào tại nhiều chức năng:

- Kiểm tra JSON request.
- Kiểm tra UUID của tài nguyên.
- Kiểm tra các trường bắt buộc.
- Giới hạn page và limit khi phân trang.
- Giới hạn giá trị sort và order.
- Kiểm tra ngày bắt đầu, ngày kết thúc và điều kiện thuê.
- Kiểm tra rating trong khoảng 1–5.
- Giới hạn độ dài nội dung đánh giá.
- Kiểm tra số lượng, định dạng và kích thước hình ảnh.

**Đánh giá:** Đã có các lớp kiểm tra dữ liệu đầu vào nhằm hạn chế request không hợp lệ.

### 3.4. Unauthorized Access

Các API ghi dữ liệu và thao tác nghiệp vụ quan trọng yêu cầu JWT.

Các trường hợp được xử lý trong mã nguồn gồm:

- Không có token hoặc token không hợp lệ.
- Người dùng không phải chủ sở hữu tài sản.
- Người dùng không thuộc giao dịch đang truy cập.
- Người dùng không có quyền phê duyệt hoặc cập nhật trạng thái giao dịch.
- Người dùng không đủ điều kiện tạo đánh giá.

**Đánh giá:** Hệ thống đã có cơ chế bảo vệ các thao tác quan trọng khỏi truy cập trái phép ở cấp ứng dụng.

### 3.5. Logging và Monitoring

Hệ thống đã có logging tại một số thành phần:

- Ghi nhận lỗi trong quá trình xử lý nghiệp vụ thuê.
- Ghi nhận lỗi trong quá trình xử lý đánh giá.
- Ghi nhận lỗi liên quan đến hình ảnh.
- Ghi nhận lỗi thông qua error handlers.

Tuy nhiên, chưa có bằng chứng về một hệ thống monitoring chuyên biệt hoặc cơ chế cảnh báo tập trung.

**Đánh giá:** Đã có logging cơ bản, nhưng khả năng giám sát vận hành vẫn còn hạn chế.

## 4. Các rủi ro và hạn chế được phát hiện

| Mã | Vấn đề | Mức độ | Nhận xét |
|---|---|---|---|
| SEC-01 | Secret key có giá trị mặc định | Cao | Không an toàn nếu sử dụng cấu hình mặc định khi triển khai production |
| SEC-02 | CORS chưa giới hạn rõ origin trong cấu hình hiện tại | Trung bình | Cần cấu hình danh sách origin được phép |
| SEC-03 | Có `debug=True` trong nhánh chạy trực tiếp | Cao | Không nên sử dụng debug mode trong production |
| SEC-04 | Chưa tìm thấy rate limiting | Trung bình | Có nguy cơ bị lạm dụng request hoặc brute-force |
| SEC-05 | Chưa có monitoring và cảnh báo tập trung | Trung bình | Khó phát hiện sớm sự cố vận hành |

Lưu ý: Mức độ rủi ro là đánh giá sơ bộ dựa trên cấu hình và phạm vi rà soát mã nguồn, không phải kết quả của một cuộc đánh giá bảo mật độc lập.

## 5. Đề xuất cải thiện

### 5.1. Configuration Security

- Bắt buộc thiết lập `SECRET_KEY` và `JWT_SECRET_KEY` thông qua biến môi trường.
- Không sử dụng secret mặc định khi triển khai production.
- Tắt debug mode trong môi trường production.
- Giới hạn CORS theo domain của frontend được phép truy cập.

### 5.2. Authentication và Authorization

- Tiếp tục duy trì JWT cho các API yêu cầu đăng nhập.
- Rà soát quyền truy cập mỗi khi bổ sung endpoint mới.
- Bổ sung kiểm thử cho các trường hợp truy cập trái phép.
- Xem xét cơ chế thu hồi token và quản lý vòng đời token khi hệ thống phát triển.

### 5.3. Rate Limiting

- Bổ sung giới hạn request cho endpoint đăng nhập và đăng ký.
- Xem xét giới hạn request theo IP hoặc tài khoản.
- Trả về HTTP 429 khi vượt quá giới hạn.

### 5.4. Logging và Monitoring

- Chuẩn hóa cấu trúc log.
- Không ghi mật khẩu, JWT hoặc thông tin xác thực nhạy cảm vào log.
- Bổ sung theo dõi tỷ lệ lỗi, latency và số lượng request.
- Xem xét cơ chế cảnh báo khi phát sinh lỗi bất thường.

## 6. Đánh giá tổng quan

| Hạng mục | Kết quả |
|---|---|
| JWT Authentication | Đã triển khai |
| Password Handling | Có xử lý mật khẩu thông qua model |
| Authorization | Đã triển khai kiểm tra quyền nghiệp vụ |
| Input Validation | Đã triển khai |
| Unauthorized Access Handling | Đã có cơ chế xử lý |
| Logging | Có logging cơ bản |
| Rate Limiting | Chưa tìm thấy |
| Production Configuration | Cần hoàn thiện |
| Centralized Monitoring | Chưa có bằng chứng triển khai |

## 7. Kết luận

RentMate đã xây dựng được các cơ chế bảo mật nền tảng cho một MVP, bao gồm xác thực JWT, kiểm soát quyền truy cập, kiểm tra quyền sở hữu tài nguyên và xác thực dữ liệu đầu vào.

Tuy nhiên, hệ thống vẫn cần cải thiện cấu hình bảo mật khi triển khai production, đặc biệt là secret key, CORS, debug mode, rate limiting và monitoring.

Trong phạm vi Week 15, nhóm thực hiện rà soát và ghi nhận các vấn đề trên, đồng thời đề xuất hướng cải thiện cho giai đoạn tiếp theo. Các đề xuất chưa được triển khai không được xem là tính năng đã hoàn thành.

## 8. Giới hạn rà soát

- Chủ yếu rà soát mã nguồn và cấu hình hiện có.
- Chưa thực hiện penetration testing chuyên sâu.
- Chưa có kiểm thử tải chuyên biệt cho endpoint đăng nhập.
- Chưa đánh giá bảo mật hạ tầng triển khai production.
- Chưa thực hiện đánh giá độc lập về khả năng chống các cuộc tấn công phổ biến.