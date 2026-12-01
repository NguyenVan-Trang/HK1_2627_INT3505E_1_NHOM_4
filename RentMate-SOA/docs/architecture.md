# RentMate — Architecture Design

## 1. Tổng quan kiến trúc

RentMate sử dụng kiến trúc Modular Monolith kết hợp Layered Architecture và Flask Application Factory. Hệ thống được triển khai dưới dạng một ứng dụng Backend thống nhất, chia thành các module nghiệp vụ và các tầng xử lý riêng biệt.

API resource `items` được lưu trong SQLAlchemy model `Asset` và bảng `assets`; không có bảng `items`.

## 2. Architecture Diagram

Sơ đồ dưới đây mô tả luồng giao tiếp giữa người dùng, các tầng xử lý Backend và cơ sở dữ liệu của hệ thống **RentMate**.

```mermaid
flowchart LR
    CLIENT["<b>API Consumers</b><br/>Web Frontend · Swagger UI · Postman"]

    subgraph BACKEND["<b>RentMate Backend</b> (Flask Application)"]
        direction TB

        API["<b>API / Controller Layer</b><br/>Auth · Items · Rental Requests · Rentals · Reviews"]
        AUTH["<b>Auth & Authorization</b><br/>JWT Middleware"]
        SERVICE["<b>Service Layer</b><br/>Auth · Catalog/Asset · Rental · Review Services"]
        REPO["<b>Repository Layer</b><br/>User · Category · Asset · Rental Repositories"]

        API -->|"Xác thực token"| AUTH
        AUTH -->|"Hợp lệ"| SERVICE
        SERVICE -->|"Truy vấn dữ liệu"| REPO
    end

    DB[("<b>SQLite Database</b><br/>Users · Categories · Assets · Asset Images<br/>Rental Requests · Rentals · Reviews")]

    CLIENT -->|"HTTP / REST API (JSON)"| API
    REPO -->|"SQLAlchemy ORM"| DB
```

## 3. Mô tả các thành phần

### 3.1. API / Controller Layer

Đây là tầng tiếp nhận các yêu cầu HTTP từ API consumers.

Các module chính:

- **Auth:** Đăng ký và đăng nhập.
- **Items:** API resource cho việc quản lý/tìm kiếm; dữ liệu được lưu qua module Catalog dưới dạng Asset.
- **Rental Requests:** Tạo và xử lý yêu cầu thuê.
- **Rentals:** Quản lý giao dịch thuê.
- **Reviews:** Quản lý đánh giá.

Tầng này chịu trách nhiệm tiếp nhận Request, kiểm tra dữ liệu đầu vào cơ bản và trả Response theo định dạng JSON.

### 3.2. Authentication & Authorization

Thành phần này chịu trách nhiệm xác thực và kiểm soát quyền truy cập.

- Xác thực JWT Token được gửi trong HTTP Header.
- Xác định danh tính người dùng thực hiện yêu cầu.
- Kiểm tra quyền truy cập trước khi thực hiện các nghiệp vụ cần bảo vệ.
- Trả về lỗi phù hợp nếu Token không hợp lệ hoặc người dùng không đủ quyền.

### 3.3. Service Layer

Đây là tầng xử lý logic nghiệp vụ chính của hệ thống.

Các service tương ứng với những module:

- **Auth Service:** Xử lý đăng ký, đăng nhập và xác thực tài khoản.
- **Catalog/Asset Service:** Xử lý nghiệp vụ đăng và quản lý tài sản.
- **Rental Service:** Xử lý yêu cầu thuê và giao dịch thuê.
- **Review Service:** Xử lý đánh giá sau giao dịch.

Ví dụ: Khi Owner chấp nhận một Rental Request, Rental Service kiểm tra trạng thái yêu cầu, kiểm tra lịch thuê và tạo Rental tương ứng nếu hợp lệ.

### 3.4. Repository Layer

Tầng Repository chịu trách nhiệm giao tiếp với cơ sở dữ liệu.

- Thực hiện truy vấn dữ liệu.
- Thêm, cập nhật và xóa bản ghi.
- Tách biệt logic truy cập dữ liệu khỏi logic nghiệp vụ.
- Sử dụng SQLAlchemy ORM để thao tác với SQLite.

### 3.5. Database Layer

Hệ thống sử dụng SQLite để lưu trữ dữ liệu.

Các bảng dữ liệu chính:

- Users
- Categories
- Assets
- Asset Images
- Rental Requests
- Rentals
- Reviews

Cấu trúc các bảng và mối quan hệ giữa chúng được mô tả trong ERD tại mục 4 của tài liệu thiết kế.

Trong backend hiện tại, SQLite/SQLAlchemy đã được tích hợp cho Users, Categories, Assets và Asset Images. Rental Requests và Rentals vẫn đang dùng dữ liệu in-memory.

## 4. Công nghệ sử dụng

| Thành phần | Công nghệ |
|---|---|
| Backend Framework | Python Flask |
| API Style | REST API |
| Authentication | JWT |
| ORM | SQLAlchemy |
| Database | SQLite |
| API Documentation | OpenAPI 3.0.3 / Swagger UI |
| API Testing | Postman |
| Version Control | Git / GitHub |

## 5. Luồng xử lý một API Request

Ví dụ: Renter gửi yêu cầu thuê một đồ dùng.

1. Renter gửi HTTP POST Request đến `/api/v1/rental-requests`.
2. API Layer tiếp nhận Request và kiểm tra dữ liệu đầu vào.
3. JWT Middleware xác thực Token và xác định người dùng.
4. Rental Service kiểm tra các quy tắc nghiệp vụ như ngày thuê, trạng thái đồ dùng và quyền của người thuê.
5. Rental Repository truy vấn và lưu Rental Request thông qua SQLAlchemy.
6. Kết quả được trả về API Layer.
7. Backend gửi HTTP Response dạng JSON cho Client.

## 6. Kết luận

Kiến trúc Modular Monolith kết hợp Layered Architecture giúp RentMate có cấu trúc rõ ràng, dễ phát triển và bảo trì. Việc phân chia các module nghiệp vụ và các tầng xử lý giúp hạn chế sự phụ thuộc giữa các thành phần, đồng thời tạo điều kiện thuận lợi cho việc kiểm thử và mở rộng hệ thống trong các giai đoạn tiếp theo.