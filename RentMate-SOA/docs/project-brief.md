# RentMate — Project Brief

**Tuần 12 — Phân tích yêu cầu và thiết kế API (Design Review)**

---

## 1. Tổng quan dự án

**RentMate** là nền tảng cho thuê đồ dùng giữa các cá nhân (*Peer-to-Peer Rental Platform*), kết nối những người sở hữu đồ dùng chưa có nhu cầu sử dụng thường xuyên với những người có nhu cầu thuê trong một khoảng thời gian nhất định.

Hệ thống cung cấp các chức năng chính như đăng ký, đăng nhập, quản lý đồ dùng, tìm kiếm đồ dùng, gửi yêu cầu thuê, xử lý yêu cầu thuê và đánh giá sau giao dịch.

Mục tiêu của RentMate là giúp quá trình cho thuê đồ dùng trở nên thuận tiện, minh bạch và có thể quản lý thông qua các API thống nhất.

## 2. Người dùng và API Consumers

### 2.1. Nhóm người dùng

Hệ thống có ba nhóm người dùng chính:

- **Renter (Người thuê):** Tìm kiếm đồ dùng, xem thông tin chi tiết, gửi yêu cầu thuê và đánh giá sau khi hoàn tất giao dịch.
- **Owner (Người cho thuê):** Đăng tải, cập nhật, ẩn đồ dùng và xử lý các yêu cầu thuê từ người dùng khác.
- **Admin (Quản trị viên):** Quản lý và giám sát hoạt động của hệ thống.

Một tài khoản có thể đồng thời đóng vai trò Renter và Owner tùy theo hoạt động của người dùng.

### 2.2. API Consumers

Các thành phần tiêu thụ API của hệ thống bao gồm:

- **Frontend Web:** Giao diện chính để người dùng tương tác với hệ thống.
- **Swagger UI:** Công cụ trực quan hóa và kiểm thử API trong quá trình phát triển.
- **Postman:** Công cụ kiểm thử API độc lập, hỗ trợ kiểm tra request và response.

## 3. Các Use Cases chính

Trong phạm vi MVP, hệ thống tập trung vào 5 Use Cases:

| Mã | Use Case | Mô tả |
|---|---|---|
| UC-01 | Browse Items | Người dùng xem danh sách, tìm kiếm, lọc và xem chi tiết đồ dùng. |
| UC-02 | Manage Items | Owner tạo mới, cập nhật và ẩn đồ dùng của mình. |
| UC-03 | Create Rental Request | Renter gửi yêu cầu thuê một đồ dùng trong khoảng thời gian xác định. |
| UC-04 | Manage Rental Request | Owner chấp nhận hoặc từ chối yêu cầu thuê. |
| UC-05 | Submit Review | Người dùng gửi đánh giá sau khi giao dịch thuê hoàn tất. |

## 4. Quy trình nghiệp vụ cốt lõi

Quy trình thuê đồ dùng được mô tả như sau:

1. Owner đăng tải thông tin đồ dùng lên hệ thống.
2. Renter tìm kiếm và xem chi tiết đồ dùng.
3. Renter gửi yêu cầu thuê, bao gồm ngày bắt đầu và ngày kết thúc.
4. Hệ thống kiểm tra tính hợp lệ của yêu cầu và tạo Rental Request với trạng thái `PENDING`.
5. Owner xem và quyết định chấp nhận hoặc từ chối yêu cầu.
6. Nếu được chấp nhận, hệ thống tạo Rental với trạng thái `CONFIRMED`.
7. Sau khi quá trình thuê hoàn tất, những người tham gia có thể gửi đánh giá.

Trạng thái cơ bản:

- Rental Request: `PENDING`, `APPROVED`, `REJECTED`.
- Rental: `CONFIRMED`, `ACTIVE`, `COMPLETED`, `CANCELLED`.

## 5. Phạm vi MVP

### 5.1. Chức năng nằm trong MVP

- Đăng ký tài khoản và đăng nhập.
- Xác thực người dùng bằng JWT.
- Xem danh sách và chi tiết đồ dùng.
- Tìm kiếm và lọc đồ dùng theo các tiêu chí cơ bản.
- Owner tạo, cập nhật và ẩn đồ dùng của mình.
- Renter tạo yêu cầu thuê.
- Owner chấp nhận hoặc từ chối yêu cầu thuê.
- Người dùng xem thông tin các giao dịch thuê có liên quan.
- Người dùng gửi đánh giá sau khi giao dịch hoàn tất.
- Kiểm tra quyền truy cập và dữ liệu đầu vào đối với các API.

### 5.2. Chức năng ngoài phạm vi MVP

Để đảm bảo tiến độ phát triển, các chức năng sau chưa được triển khai trong phiên bản MVP:

- Thanh toán trực tuyến.
- Nhắn tin thời gian thực giữa Renter và Owner.
- Theo dõi quá trình giao và nhận đồ dùng.
- Xác minh danh tính bằng giấy tờ.
- Hệ thống gợi ý đồ dùng bằng AI.
- Xử lý tranh chấp và bảo hiểm giao dịch.
- Thông báo thời gian thực.

## 6. Quy tắc nghiệp vụ và bảo mật

### 6.1. Quy tắc nghiệp vụ

- Người dùng không được gửi yêu cầu thuê đồ dùng do chính mình sở hữu.
- Ngày kết thúc thuê phải lớn hơn hoặc bằng ngày bắt đầu thuê.
- Không cho phép các giao dịch đã được xác nhận bị trùng thời gian đối với cùng một đồ dùng.
- Chỉ Rental Request có trạng thái `PENDING` mới được chấp nhận hoặc từ chối.
- Chỉ giao dịch đã hoàn tất mới được phép đánh giá.
- Điểm đánh giá nằm trong khoảng từ 1 đến 5.
- Người dùng không được tự đánh giá chính mình.
- Một người dùng không được gửi nhiều đánh giá trùng lặp cho cùng một giao dịch theo cùng loại đánh giá.

### 6.2. Yêu cầu bảo mật

- Mật khẩu phải được mã hóa bằng thuật toán băm an toàn trước khi lưu trữ.
- API yêu cầu đăng nhập phải sử dụng JWT để xác thực.
- JWT cần có thời hạn sử dụng.
- Chỉ Owner sở hữu đồ dùng mới được cập nhật hoặc ẩn đồ dùng đó.
- Chỉ Owner của đồ dùng mới được chấp nhận hoặc từ chối yêu cầu thuê tương ứng.
- Chỉ những người tham gia giao dịch mới được xem thông tin chi tiết giao dịch.
- Các chức năng quản trị chỉ dành cho Admin.
- Hệ thống phải kiểm tra dữ liệu đầu vào và quyền truy cập trước khi xử lý request.

## 7. Công nghệ dự kiến

| Thành phần | Công nghệ |
|---|---|
| Backend | Python Flask |
| Database | SQLite |
| ORM | SQLAlchemy |
| API Style | RESTful API |
| API Specification | OpenAPI 3.0.3 |
| API Documentation | Swagger UI |
| API Testing | Postman |
| Authentication | JWT |
| Version Control | Git và GitHub |

## 8. Kiến trúc hệ thống

RentMate sử dụng kiến trúc **Modular Monolith kết hợp Layered Architecture**.

Hệ thống được tổ chức thành các tầng chính:

- **Controller / Route Layer:** Tiếp nhận HTTP request, kiểm tra dữ liệu đầu vào cơ bản và trả về HTTP response.
- **Service Layer:** Xử lý logic nghiệp vụ, kiểm tra quy tắc thuê đồ dùng và điều phối các thao tác.
- **Repository Layer:** Đảm nhiệm việc truy xuất và thao tác với dữ liệu.
- **Database Layer:** Lưu trữ thông tin người dùng, đồ dùng, yêu cầu thuê, giao dịch thuê và đánh giá.

Các module nghiệp vụ chính:

- Authentication & User Management.
- Item Management.
- Rental Management.
- Review Management.

Cách tổ chức này giúp hệ thống có cấu trúc rõ ràng, dễ kiểm thử và thuận tiện mở rộng trong các giai đoạn tiếp theo.

## 9. Kế hoạch phát triển

| Tuần | Nội dung công việc |
|---|---|
| Tuần 12 | Phân tích yêu cầu, xác định MVP, thiết kế Resource Model, ERD, Architecture và OpenAPI Contract. |
| Tuần 13 | Xây dựng cấu trúc backend, database, Authentication, Authorization và các API quản lý đồ dùng. |
| Tuần 14 | Hoàn thiện nghiệp vụ thuê đồ dùng, xử lý yêu cầu thuê, chức năng Review và kiểm thử API. |
| Tuần 15 | Kiểm thử End-to-End, hoàn thiện tài liệu API, chuẩn bị Swagger Demo, báo cáo và thuyết trình. |

---

**Kết luận:** RentMate tập trung xây dựng một nền tảng cho thuê đồ dùng giữa các cá nhân với các nghiệp vụ cốt lõi được xác định rõ ràng. Phạm vi MVP được giới hạn để đảm bảo nhóm có thể triển khai, kiểm thử và trình diễn các API quan trọng trong thời gian thực hiện dự án.