# RentMate — Resource Model

**Tuần 12 — Phân tích yêu cầu và thiết kế API (Design Review)**

---

## 1. Tổng quan

Resource Model mô tả các tài nguyên chính mà hệ thống RentMate quản lý và cung cấp thông qua RESTful API.

Mô hình này là cơ sở để thiết kế:
- ERD (Entity Relationship Diagram).
- Database Schema.
- API Contract và OpenAPI Specification.

RentMate sử dụng 5 Resource cốt lõi:

1. User
2. Item
3. RentalRequest
4. Rental
5. Review

## 2. Danh sách Resource

### 2.1. User

Đại diện cho tài khoản người dùng trong hệ thống.

| Attribute | Data Type | Description |
|---|---|---|
| userId | UUID | Định danh người dùng |
| fullName | String | Họ và tên |
| email | String | Email đăng nhập, duy nhất |
| passwordHash | String | Mật khẩu đã được băm |
| phone | String | Số điện thoại |
| role | Enum | USER hoặc ADMIN |
| createdAt | DateTime | Thời điểm tạo tài khoản |
| updatedAt | DateTime | Thời điểm cập nhật |

Business Rules:
- Email phải là duy nhất.
- Mật khẩu phải được băm trước khi lưu trữ.
- Một User thông thường có thể vừa là Renter vừa là Owner.
- Trường role dùng để phân biệt quyền quản trị hệ thống (USER, ADMIN).

### 2.2. Item

Đại diện cho đồ dùng được đăng tải để cho thuê.

API sử dụng resource `Item`; backend lưu resource này bằng SQLAlchemy model `Asset` trong bảng `assets`.

| Attribute | Data Type | Description |
|---|---|---|
| itemId | UUID | Định danh đồ dùng |
| ownerId | UUID | ID người sở hữu |
| name | String | Tên đồ dùng |
| description | Text | Mô tả đồ dùng |
| category | String | Danh mục |
| pricePerDay | Decimal | Giá thuê mỗi ngày |
| deposit | Decimal | Tiền đặt cọc |
| status | Enum | ACTIVE hoặc INACTIVE |
| createdAt | DateTime | Thời điểm đăng tải |
| updatedAt | DateTime | Thời điểm cập nhật |

Business Rules:
- ownerId tham chiếu đến User sở hữu đồ dùng.
- Chỉ Owner của Item mới được cập nhật hoặc ẩn Item đó.
- Chỉ Item có trạng thái ACTIVE mới xuất hiện trong kết quả tìm kiếm công khai.
- Giá thuê và tiền đặt cọc không được là số âm.

### 2.3. RentalRequest

Đại diện cho yêu cầu thuê đồ dùng do Renter gửi đến Owner.

| Attribute | Data Type | Description |
|---|---|---|
| requestId | UUID | Định danh yêu cầu thuê |
| itemId | UUID | Đồ dùng được yêu cầu thuê |
| renterId | UUID | Người gửi yêu cầu |
| startDate | Date | Ngày bắt đầu thuê |
| endDate | Date | Ngày kết thúc thuê |
| message | Text | Lời nhắn cho Owner |
| status | Enum | PENDING, APPROVED hoặc REJECTED |
| ownerNote | Text | Ghi chú của Owner khi xử lý |
| createdAt | DateTime | Thời điểm tạo yêu cầu |
| updatedAt | DateTime | Thời điểm cập nhật |

Business Rules:
- Người gửi yêu cầu không được là Owner của Item.
- endDate phải lớn hơn hoặc bằng startDate.
- Chỉ yêu cầu ở trạng thái PENDING mới được xử lý.
- Chỉ Owner của Item tương ứng mới được chấp nhận hoặc từ chối yêu cầu.
- Khi yêu cầu được chấp nhận, hệ thống tạo Rental tương ứng.

### 2.4. Rental

Đại diện cho giao dịch thuê được tạo sau khi Owner chấp nhận RentalRequest.

| Attribute | Data Type | Description |
|---|---|---|
| rentalId | UUID | Định danh giao dịch thuê |
| requestId | UUID | RentalRequest tạo ra giao dịch |
| itemId | UUID | Đồ dùng được thuê |
| renterId | UUID | Người thuê |
| ownerId | UUID | Người cho thuê |
| startDate | Date | Ngày bắt đầu thuê |
| endDate | Date | Ngày kết thúc thuê |
| totalPrice | Decimal | Tổng giá thuê dự kiến |
| status | Enum | CONFIRMED, ACTIVE, COMPLETED hoặc CANCELLED |
| createdAt | DateTime | Thời điểm tạo giao dịch |
| updatedAt | DateTime | Thời điểm cập nhật |

Business Rules:
- Một Rental được tạo từ một RentalRequest đã được chấp nhận.
- requestId là duy nhất để tránh tạo nhiều Rental từ cùng một yêu cầu.
- Chỉ Renter và Owner tham gia giao dịch mới được xem thông tin Rental.
- Không cho phép các Rental đã xác nhận có khoảng thời gian thuê bị trùng nhau đối với cùng một Item.

### 2.5. Review

Đại diện cho đánh giá của người dùng sau khi giao dịch thuê hoàn tất.

| Attribute | Data Type | Description |
|---|---|---|
| reviewId | UUID | Định danh đánh giá |
| rentalId | UUID | Giao dịch được đánh giá |
| reviewerId | UUID | Người viết đánh giá |
| revieweeId | UUID | Người hoặc đối tượng được đánh giá |
| reviewType | Enum | ITEM hoặc OWNER |
| rating | Integer | Điểm đánh giá từ 1 đến 5 |
| comment | Text | Nội dung đánh giá |
| createdAt | DateTime | Thời điểm tạo đánh giá |

Business Rules:
- Chỉ những người tham gia Rental đã hoàn tất mới được gửi Review.
- rating nằm trong khoảng từ 1 đến 5.
- Không cho phép người dùng tự đánh giá chính mình.
- Mỗi người chỉ được gửi một đánh giá cho cùng một Rental và cùng một reviewType.
- Trong MVP, ưu tiên đánh giá Item và Owner. Đánh giá Renter có thể được xem xét ở giai đoạn mở rộng.

## 3. Mối quan hệ giữa các Resource

Các quan hệ chính:

| Resource A | Relationship | Resource B | Description |
|---|---|---|---|
| User | 1 - N | Item | Một User có thể sở hữu nhiều Item |
| User | 1 - N | RentalRequest | Một User có thể gửi nhiều yêu cầu thuê |
| Item | 1 - N | RentalRequest | Một Item có thể nhận nhiều yêu cầu thuê |
| RentalRequest | 1 - 0..1 | Rental | Một yêu cầu được chấp nhận tạo tối đa một Rental |
| Item | 1 - N | Rental | Một Item có thể có nhiều giao dịch thuê theo thời gian |
| User | 1 - N | Rental (renter) | Một User có thể tham gia nhiều giao dịch với vai trò Renter |
| User | 1 - N | Rental (owner) | Một User có thể tham gia nhiều giao dịch với vai trò Owner |
| Rental | 1 - N | Review | Một giao dịch có thể có nhiều đánh giá |
| User | 1 - N | Review (reviewer) | Một User có thể viết nhiều đánh giá |

## 4. Quy ước định danh và đặt tên Resource

RentMate sử dụng các quy ước:

- Sử dụng UUID làm định danh cho các Resource.
- Tên Resource trong URL sử dụng danh từ số nhiều.
- Sử dụng chữ thường và dấu gạch ngang nếu tên Resource có nhiều từ.
- Sử dụng HTTP method để thể hiện hành động trên Resource.
- Các API được đặt dưới tiền tố `/api/v1`.

| Resource | Collection URL | Individual URL |
|---|---|---|
| User | `/users` | `/users/{userId}` |
| Item | `/items` | `/items/{itemId}` |
| RentalRequest | `/rental-requests` | `/rental-requests/{requestId}` |
| Rental | `/rentals` | `/rentals/{rentalId}` |
| Review | `/reviews` | `/reviews/{reviewId}` |

Các thao tác nghiệp vụ như chấp nhận hoặc từ chối RentalRequest sẽ được thể hiện bằng HTTP method và request body phù hợp.

## 5. Quy tắc trạng thái

### 5.1. Item Status

- ACTIVE: Đồ dùng đang được đăng tải và có thể được tìm kiếm.
- INACTIVE: Đồ dùng đã bị ẩn, không xuất hiện trong kết quả tìm kiếm công khai.

### 5.2. RentalRequest Status

- PENDING: Yêu cầu đang chờ Owner xử lý.
- APPROVED: Yêu cầu đã được Owner chấp nhận.
- REJECTED: Yêu cầu đã bị Owner từ chối.

Luồng trạng thái:

PENDING → APPROVED

PENDING → REJECTED

### 5.3. Rental Status

- CONFIRMED: Giao dịch đã được xác nhận.
- ACTIVE: Giao dịch đang diễn ra.
- COMPLETED: Giao dịch đã hoàn tất.
- CANCELLED: Giao dịch đã bị hủy.

Luồng trạng thái dự kiến:

CONFIRMED → ACTIVE → COMPLETED

CONFIRMED → CANCELLED

## 6. Kết luận

Resource Model của RentMate gồm 5 Resource chính: User, Item, RentalRequest, Rental và Review.

Các Resource được thiết kế dựa trên những nghiệp vụ cốt lõi của nền tảng cho thuê đồ dùng giữa các cá nhân.

Mô hình này sẽ được sử dụng làm cơ sở xây dựng ERD, xác định cấu trúc cơ sở dữ liệu và thiết kế RESTful API Contract trong các bước tiếp theo.