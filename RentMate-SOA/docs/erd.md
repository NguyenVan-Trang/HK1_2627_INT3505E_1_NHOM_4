# RentMate — Entity Relationship Diagram (ERD)

**Tuần 12 — Phân tích yêu cầu và thiết kế API (Design Review)**

---

## 1. Tổng quan

ERD (Entity Relationship Diagram) mô tả cấu trúc dữ liệu và mối quan hệ giữa các thực thể trong hệ thống RentMate.

ERD mô tả các thực thể marketplace và các luồng nghiệp vụ thuê. Trong database, API resource `items` được lưu bằng bảng `assets`.

- User
- Category
- Asset
- AssetImage
- RentalRequest
- Rental
- Review

Mục tiêu của ERD là xác định cấu trúc dữ liệu, khóa chính (Primary Key), khóa ngoại (Foreign Key) và các ràng buộc giữa những thực thể trong hệ thống.

## 2. Danh sách thực thể

| Entity | Primary Key | Description |
|---|---|---|
| users | user_id | Lưu thông tin tài khoản người dùng |
| categories | category_id | Lưu danh mục tài sản |
| assets | asset_id | Lưu tài sản cho thuê; API resource là `items` |
| asset_images | image_id | Lưu ảnh của tài sản |
| rental_requests | request_id | Lưu các yêu cầu thuê |
| rentals | rental_id | Lưu các giao dịch thuê đã được xác nhận |
| reviews | review_id | Lưu đánh giá sau giao dịch |

## 3. Các mối quan hệ

| Entity A | Relationship | Entity B | Description |
|---|---|---|---|
| users | 1:N | assets | Một User có thể sở hữu nhiều Asset |
| categories | 1:N | assets | Một Category có nhiều Asset |
| assets | 1:N | asset_images | Một Asset có thể có nhiều ảnh |
| users | 1:N | rental_requests | Một User có thể gửi nhiều yêu cầu thuê |
| assets | 1:N | rental_requests | Một Asset có thể nhận nhiều yêu cầu thuê |
| rental_requests | 1:0..1 | rentals | Một yêu cầu tạo tối đa một Rental |
| assets | 1:N | rentals | Một Asset có thể có nhiều giao dịch thuê |
| users | 1:N | rentals (renter) | Một User có thể tham gia nhiều giao dịch với vai trò Renter |
| users | 1:N | rentals (owner) | Một User có thể tham gia nhiều giao dịch với vai trò Owner |
| rentals | 1:N | reviews | Một Rental có thể có nhiều Review |
| users | 1:N | reviews | Một User có thể viết nhiều Review |

## 4. ERD Diagram

Sơ đồ dưới đây thể hiện các thực thể, thuộc tính chính và mối quan hệ giữa chúng.

```mermaid
%%{init: {'theme': 'base', 'flowchart': {'nodeSpacing': 20, 'rankSpacing': 40}}}%%
erDiagram
    direction LR

    USERS ||--o{ ASSETS : owns
    CATEGORIES ||--o{ ASSETS : classifies
    ASSETS ||--o{ ASSET_IMAGES : has
    USERS ||--o{ RENTAL_REQUESTS : creates
    ASSETS ||--o{ RENTAL_REQUESTS : receives
    RENTAL_REQUESTS ||--o| RENTALS : generates

    ASSETS ||--o{ RENTALS : rented_in
    USERS ||--o{ RENTALS : rents
    USERS ||--o{ RENTALS : owns

    RENTALS ||--o{ REVIEWS : receives
    USERS ||--o{ REVIEWS : writes
    ASSETS o|--o{ REVIEWS : target_asset
    USERS o|--o{ REVIEWS : target_user

    USERS {
        string user_id PK
        string full_name
        string email UK
        string password_hash
        string phone
        string role
        datetime created_at
        datetime updated_at
    }

    CATEGORIES {
        string category_id PK
        string name UK
        datetime created_at
    }

    ASSETS {
        string asset_id PK
        string owner_id FK
        string category_id FK
        string name
        text description
        decimal price_per_day
        decimal deposit
        string status
        datetime created_at
        datetime updated_at
    }

    ASSET_IMAGES {
        string image_id PK
        string asset_id FK
        string image_url
        int position
        datetime created_at
    }

    RENTAL_REQUESTS {
        string request_id PK
        string asset_id FK
        string renter_id FK
        date start_date
        date end_date
        text message
        string status
        text owner_note
        datetime created_at
        datetime updated_at
    }

    RENTALS {
        string rental_id PK
        string request_id FK
        string asset_id FK
        string renter_id FK
        string owner_id FK
        date start_date
        date end_date
        decimal total_price
        string status
        datetime created_at
        datetime updated_at
    }

    REVIEWS {
        string review_id PK
        string rental_id FK
        string reviewer_id FK
        string target_asset_id FK
        string target_user_id FK
        string review_type
        int rating
        text comment
        datetime created_at
    }
```

## 5. Chi tiết các thực thể

### 5.1. Users

Lưu trữ thông tin tài khoản người dùng.

| Attribute | Data Type | Constraint | Description |
|---|---|---|---|
| user_id | UUID | PK | Định danh người dùng |
| full_name | VARCHAR | NOT NULL | Họ và tên |
| email | VARCHAR | UNIQUE, NOT NULL | Email đăng nhập |
| password_hash | VARCHAR | NOT NULL | Mật khẩu đã được băm |
| phone | VARCHAR | NULL | Số điện thoại |
| role | VARCHAR | NOT NULL | USER hoặc ADMIN |
| created_at | DATETIME | NOT NULL | Thời điểm tạo |
| updated_at | DATETIME | NOT NULL | Thời điểm cập nhật |

### 5.2. Categories

| Attribute | Data Type | Constraint | Description |
|---|---|---|---|
| category_id | UUID | PK | Định danh danh mục |
| name | VARCHAR | UNIQUE, NOT NULL | Tên danh mục |
| created_at | DATETIME | NOT NULL | Thời điểm tạo |

### 5.3. Assets

Asset là model/table lưu dữ liệu; API serialize tài sản thành resource `Item` tại `/api/v1/items`.

Lưu trữ tài sản được đăng tải để cho thuê.

| Attribute | Data Type | Constraint | Description |
|---|---|---|---|
| asset_id | UUID | PK | Định danh tài sản |
| owner_id | UUID | FK, NOT NULL | Người sở hữu tài sản |
| category_id | UUID | FK, NOT NULL | Danh mục tài sản |
| name | VARCHAR | NOT NULL | Tên tài sản |
| description | TEXT | NULL | Mô tả |
| price_per_day | DECIMAL | NOT NULL | Giá thuê mỗi ngày |
| deposit | DECIMAL | NOT NULL | Tiền đặt cọc |
| status | VARCHAR | NOT NULL | ACTIVE hoặc INACTIVE |
| created_at | DATETIME | NOT NULL | Thời điểm đăng tải |
| updated_at | DATETIME | NOT NULL | Thời điểm cập nhật |

Foreign Key:

- owner_id references users(user_id).
- category_id references categories(category_id).

### 5.4. Asset Images

| Attribute | Data Type | Constraint | Description |
|---|---|---|---|
| image_id | UUID | PK | Định danh ảnh |
| asset_id | UUID | FK, NOT NULL | Tài sản được minh họa |
| image_url | VARCHAR | NOT NULL | Đường dẫn ảnh |
| position | INTEGER | NOT NULL | Thứ tự hiển thị |
| created_at | DATETIME | NOT NULL | Thời điểm thêm ảnh |

Foreign Key:

- asset_id references assets(asset_id).

### 5.5. Rental Requests

Lưu trữ các yêu cầu thuê đồ dùng do người thuê gửi đến chủ sở hữu.

| Attribute | Data Type | Constraint | Description |
|---|---|---|---|
| request_id | UUID | PK | Định danh yêu cầu |
| asset_id | UUID | FK, NOT NULL | Tài sản được yêu cầu thuê |
| renter_id | UUID | FK, NOT NULL | Người gửi yêu cầu |
| start_date | DATE | NOT NULL | Ngày bắt đầu thuê |
| end_date | DATE | NOT NULL | Ngày kết thúc thuê |
| message | TEXT | NULL | Lời nhắn |
| status | VARCHAR | NOT NULL | PENDING, APPROVED hoặc REJECTED |
| owner_note | TEXT | NULL | Ghi chú của Owner |
| created_at | DATETIME | NOT NULL | Thời điểm tạo |
| updated_at | DATETIME | NOT NULL | Thời điểm cập nhật |

Foreign Keys:

- asset_id references assets(asset_id).
- renter_id references users(user_id).

### 5.6. Rentals

Lưu trữ thông tin giao dịch thuê sau khi yêu cầu được Owner chấp nhận.

| Attribute | Data Type | Constraint | Description |
|---|---|---|---|
| rental_id | UUID | PK | Định danh giao dịch |
| request_id | UUID | FK, UNIQUE, NOT NULL | Yêu cầu thuê ban đầu |
| asset_id | UUID | FK, NOT NULL | Tài sản được thuê |
| renter_id | UUID | FK, NOT NULL | Người thuê |
| owner_id | UUID | FK, NOT NULL | Người cho thuê |
| start_date | DATE | NOT NULL | Ngày bắt đầu |
| end_date | DATE | NOT NULL | Ngày kết thúc |
| total_price | DECIMAL | NOT NULL | Tổng giá thuê dự kiến |
| status | VARCHAR | NOT NULL | CONFIRMED, ACTIVE, COMPLETED hoặc CANCELLED |
| created_at | DATETIME | NOT NULL | Thời điểm tạo |
| updated_at | DATETIME | NOT NULL | Thời điểm cập nhật |

Foreign Keys:

- request_id references rental_requests(request_id).
- asset_id references assets(asset_id).
- renter_id references users(user_id).
- owner_id references users(user_id).

### 5.7. Reviews

Lưu trữ đánh giá của người dùng sau khi giao dịch thuê hoàn tất.

| Attribute | Data Type | Constraint | Description |
|---|---|---|---|
| review_id | UUID | PK | Định danh đánh giá |
| rental_id | UUID | FK, NOT NULL | Giao dịch được đánh giá |
| reviewer_id | UUID | FK, NOT NULL | Người viết đánh giá |
| target_asset_id | UUID | FK, NULL | Tài sản được đánh giá |
| target_user_id | UUID | FK, NULL | Người dùng được đánh giá |
| review_type | VARCHAR | NOT NULL | ITEM hoặc OWNER |
| rating | INTEGER | NOT NULL | Điểm từ 1 đến 5 |
| comment | TEXT | NULL | Nội dung đánh giá |
| created_at | DATETIME | NOT NULL | Thời điểm tạo |

Foreign Keys:

- rental_id references rentals(rental_id).
- reviewer_id references users(user_id).
- target_asset_id references assets(asset_id).
- target_user_id references users(user_id).

Lưu ý:

- Review loại ITEM phải có target_asset_id và không có target_user_id.
- Review loại OWNER phải có target_user_id và không có target_item_id.
- Mỗi người chỉ được gửi một đánh giá cho cùng một Rental và cùng một review_type.

## 6. Các ràng buộc dữ liệu

| Entity | Constraint | Purpose |
|---|---|---|
| users | email UNIQUE, NOT NULL | Đảm bảo email không trùng |
| assets | owner_id, category_id FK | Asset phải tham chiếu User và Category hợp lệ |
| assets | price_per_day >= 0 | Giá thuê không âm |
| assets | deposit >= 0 | Tiền đặt cọc không âm |
| rental_requests | asset_id, renter_id FK | Đảm bảo dữ liệu tham chiếu hợp lệ |
| rental_requests | end_date >= start_date | Đảm bảo thời gian thuê hợp lệ |
| rentals | request_id UNIQUE, FK | Một yêu cầu chỉ tạo tối đa một giao dịch |
| rentals | asset_id, renter_id, owner_id FK | Đảm bảo liên kết giao dịch hợp lệ |
| reviews | rating BETWEEN 1 AND 5 | Điểm đánh giá hợp lệ |
| reviews | UNIQUE(rental_id, reviewer_id, review_type) | Ngăn đánh giá trùng loại |

Các quy tắc nghiệp vụ phức tạp như kiểm tra quyền Owner, ngăn trùng lịch thuê và chỉ cho phép đánh giá giao dịch đã hoàn tất sẽ được xử lý trong Service Layer.

## 7. Lưu ý thiết kế

- UUID được sử dụng làm Primary Key cho các thực thể.
- Rental lưu lại asset_id, renter_id, owner_id và khoảng thời gian thuê để giữ thông tin giao dịch tại thời điểm xác nhận.
- request_id trong bảng rentals là UNIQUE để đảm bảo mỗi RentalRequest chỉ tạo tối đa một Rental.
- Bảng reviews sử dụng target_asset_id và target_user_id để tạo Foreign Key rõ ràng cho hai loại đánh giá.
- Mỗi Review chỉ được tham chiếu đến một đối tượng: Item hoặc User, tùy theo review_type.
- Các trạng thái nghiệp vụ được kiểm soát tại Service Layer.

## 8. Kết luận

ERD của RentMate mô tả các thực thể marketplace và các mối quan hệ phản ánh quy trình cho thuê tài sản. Database dùng bảng `assets`; API giữ tên resource `items`.

Mô hình này là cơ sở để triển khai Database Schema bằng SQLAlchemy trong giai đoạn phát triển backend.