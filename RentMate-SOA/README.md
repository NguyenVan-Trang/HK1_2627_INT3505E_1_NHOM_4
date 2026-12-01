# RentMate — Peer-to-Peer Rental Platform

**RentMate** là nền tảng cho thuê đồ dùng giữa các cá nhân (*Peer-to-Peer Rental Platform*), cho phép người dùng đăng tải đồ dùng chưa có nhu cầu sử dụng, tìm kiếm và gửi yêu cầu thuê đồ từ những người dùng khác.

Dự án được thực hiện trong khuôn khổ học phần **Service-Oriented Architecture (SOA)**.

---

## 1. Project Overview

### 1.1. Problem Statement

Hiện nay, nhiều cá nhân sở hữu những đồ dùng chỉ sử dụng trong một khoảng thời gian ngắn. Trong khi đó, những người khác có nhu cầu sử dụng các đồ dùng này nhưng không nhất thiết phải mua mới.

RentMate hướng đến giải quyết vấn đề trên bằng cách xây dựng một nền tảng kết nối người có đồ dùng với người có nhu cầu thuê.

### 1.2. Main Objectives

- Cho phép người dùng đăng tải và quản lý đồ dùng cho thuê.
- Hỗ trợ tìm kiếm và lọc đồ dùng theo danh mục.
- Cho phép người dùng gửi yêu cầu thuê đồ.
- Hỗ trợ Owner chấp nhận hoặc từ chối yêu cầu thuê.
- Quản lý thông tin giao dịch thuê.
- Cho phép đánh giá sau khi giao dịch hoàn thành.

### 1.3. User Roles

| Đối tượng | Vai trò |
|---|---|
| Renter | Tìm kiếm đồ dùng và gửi yêu cầu thuê |
| Owner | Đăng tải đồ dùng và xử lý yêu cầu thuê |
| Admin | Quản trị và kiểm soát hệ thống |

Một tài khoản người dùng thông thường có thể vừa là Renter vừa là Owner.

---

## 2. MVP Scope

### 2.1. In Scope

Các chức năng chính thuộc phạm vi MVP:

- Đăng ký và đăng nhập tài khoản.
- Xác thực người dùng bằng JWT.
- Đăng tải, cập nhật và ngừng đăng đồ dùng.
- Tìm kiếm, lọc và xem chi tiết đồ dùng.
- Tạo yêu cầu thuê đồ.
- Owner chấp nhận hoặc từ chối yêu cầu thuê.
- Xem danh sách và chi tiết giao dịch thuê.
- Gửi đánh giá sau khi giao dịch hoàn thành.
- Kiểm tra quyền truy cập và dữ liệu đầu vào.

### 2.2. Out of Scope

Các chức năng chưa triển khai trong MVP:

- Thanh toán trực tuyến.
- Chat thời gian thực.
- Theo dõi quá trình giao nhận.
- Xác minh danh tính người dùng.
- Gợi ý đồ dùng bằng AI.
- Xử lý tranh chấp và bảo hiểm.
- Thông báo thời gian thực.

---

## 3. Technology Stack

| Thành phần | Công nghệ |
|---|---|
| Programming Language | Python |
| Backend Framework | Flask |
| API Architecture | REST API |
| Authentication | JWT |
| ORM | SQLAlchemy |
| Database | SQLite |
| API Specification | OpenAPI 3.0.3 |
| API Documentation | Swagger UI |
| API Testing | Postman |
| Version Control | Git / GitHub |

---

## 4. System Architecture

RentMate sử dụng mô hình **Modular Monolith kết hợp Layered Architecture**.

Backend được tổ chức thành các module nghiệp vụ và các tầng xử lý riêng biệt:

- **API / Controller Layer:** Tiếp nhận và xử lý HTTP Request.
- **Authentication & Authorization:** Xác thực JWT và kiểm soát quyền truy cập.
- **Service Layer:** Xử lý logic nghiệp vụ.
- **Repository Layer:** Truy vấn và thao tác dữ liệu.
- **Database Layer:** Lưu trữ dữ liệu bằng SQLite.

### Architecture Diagram

Xem chi tiết tại: `RentMate_Architecture.md`.

---

## 5. Resource Model & Database Design

Hệ thống sử dụng các tài nguyên chính:

| Resource | Mô tả |
|---|---|
| User | Thông tin tài khoản |
| Item | Đồ dùng được đăng cho thuê |
| Rental Request | Yêu cầu thuê đồ |
| Rental | Giao dịch thuê |
| Review | Đánh giá sau giao dịch |

### Main Relationships

- Một User có thể sở hữu nhiều Item.
- Một User có thể tạo nhiều Rental Request.
- Một Item có thể nhận nhiều Rental Request.
- Một Rental Request có thể tạo tối đa một Rental.
- Một Rental có thể có nhiều Review.

### ERD Diagram

Xem chi tiết tại: `RentMate_ERD.md`.

### Resource Model

Xem chi tiết tại: `RentMate_Resource_Model.md`.

---

## 6. API Design

### 6.1. API Base URL

```text
http://localhost:5000/api/v1
```

### 6.2. API Endpoints

API Contract mục tiêu của MVP gồm 12 endpoint:

| Module | Method | Endpoint | Description |
|---|---|---|---|
| Authentication | POST | `/auth/register` | Register account |
| Authentication | POST | `/auth/login` | Login |
| Items | GET | `/items` | List/search/filter items with pagination and sorting |
| Items | GET | `/items/{itemId}` | Get item details |
| Items | POST | `/items` | Create item |
| Items | PATCH | `/items/{itemId}` | Update item |
| Items | DELETE | `/items/{itemId}` | Deactivate item |
| Rental Requests | POST | `/rental-requests` | Create rental request |
| Rental Requests | PATCH | `/rental-requests/{requestId}` | Approve or reject request |
| Rentals | GET | `/rentals` | List user rentals |
| Rentals | GET | `/rentals/{rentalId}` | Get rental details |
| Reviews | POST | `/rentals/{rentalId}/reviews` | Submit review |

### 6.3. API Conventions

- API sử dụng JSON cho Request và Response.
- Endpoint sử dụng tiền tố `/api/v1`.
- ID sử dụng UUID.
- Tên thuộc tính JSON sử dụng `camelCase`.
- Authentication sử dụng JWT Bearer Token.
- Response thành công sử dụng trường `data`.
- Error Response sử dụng cấu trúc `error` gồm `code` và `message`.

### 6.4. OpenAPI Specification

File đặc tả API:

```text
openapi.yaml
```

OpenAPI Specification sử dụng phiên bản 3.0.3, mô tả các endpoint, Request/Response Schema, HTTP Status Code và cơ chế JWT Authentication.

Có thể sử dụng Swagger UI hoặc Swagger Editor để xem và thử nghiệm API Contract.

---

## 7. Current Implementation Status

Dự án được phát triển theo từng giai đoạn. Cần phân biệt giữa API Contract đã thiết kế và các API đã được triển khai thực tế.

| Thành phần | Trạng thái |
|---|---|
| Project Brief | Đã hoàn thành thiết kế |
| Resource Model | Đã hoàn thành thiết kế |
| ERD | Đã hoàn thành thiết kế |
| Architecture Diagram | Đã hoàn thành thiết kế |
| OpenAPI Specification | Đã xây dựng, cần tiếp tục kiểm thử |
| Flask Backend | Đã có bản demo |
| Item Listing API | Đã có bản demo |
| Item Detail API | Đã có bản demo |
| Create Rental Request API | Đã có bản demo |
| Process Rental Request API | Đã có bản demo |
| Get Rental Detail API | Đã có bản demo |
| Authentication thực tế bằng JWT | Chưa hoàn thành |
| Marketplace Database | Đã tích hợp SQLite/SQLAlchemy cho users, categories, assets và asset_images |
| Item CRUD | Dùng SQLAlchemy `Asset` trong bảng `assets`; API resource vẫn là `items` |
| Rental Listing API | Chưa hoàn thành |
| Review API | Chưa hoàn thành |

**Lưu ý về bản demo hiện tại:**

- Item API đọc/ghi dữ liệu từ SQLite; seed gồm 8 users, 10 categories và 30 assets.
- Rental requests và rentals hiện vẫn dùng dữ liệu in-memory, sẽ bị đặt lại khi khởi động lại server.
- Một số API sử dụng demo token để mô phỏng người dùng.
- JWT thực tế và persistence cho Rental/Review chưa hoàn thành.
- Seed Data chạy thủ công bằng lệnh `seed-data`; lệnh có thể chạy lại và không ghi đè user có sẵn.
- 12 endpoint trong OpenAPI là phạm vi API mục tiêu của MVP, không phải danh sách API đã hoàn thành triển khai.

---

## 8. Repository Structure

Cấu trúc thư mục dự kiến:

```text
RentMate/
│
├── backend/
│   ├── app.py
│   ├── migrations/
│   └── marketplace/
│       ├── extensions.py
│       ├── auth.py
│       ├── models/
│       ├── modules/catalog/
│       └── seed_data.py
├── instance/
│   └── rentmate.sqlite3
│
├── docs/
│   ├── RentMate_Project_Brief.md
│   ├── RentMate_Resource_Model.md
│   ├── RentMate_ERD.md
│   └── RentMate_Architecture.md
│
├── openapi.yaml
├── README.md
└── .gitignore
```

Cấu trúc có thể được điều chỉnh khi triển khai các module Backend trong những tuần tiếp theo.

---

## 9. Team Responsibilities

Dự án được thực hiện bởi nhóm 3 thành viên.

| Member | Main Responsibilities | Week 13 Implementation |
|---|---|---|
| Member 1 | API Design, Authentication & Security | Register/Login, JWT, Authentication, Authorization và Backend Integration |
| Member 2 | Item Management & Review | Item CRUD, Filtering, Ownership Validation, Seed Items và Review nếu còn thời gian |
| Member 3 | Rental Business Flow, Database & Testing | Rental Request, Rental, Approve/Reject, Database Relationships và E2E Testing |

Các thành viên cùng thống nhất Resource Model, ERD, OpenAPI Contract và phạm vi MVP trước khi triển khai.

---

## 10. Development Plan

| Tuần | Nội dung công việc | Kết quả mong đợi |
|---|---|---|
| Week 12 | Requirement Analysis & API Design | Project Brief, Resource Model, ERD, Architecture Diagram, OpenAPI |
| Week 13 | Core Backend Implementation | Các module chính và tích hợp Database |
| Week 14 | API Integration & Testing | Hoàn thiện luồng nghiệp vụ, kiểm thử API |
| Week 15 | Finalization & Presentation | Hoàn thiện sản phẩm, tài liệu và demo |

### Main Risks & Mitigation

| Rủi ro | Giải pháp |
|---|---|
| Không thống nhất API giữa các thành viên | Sử dụng OpenAPI làm API Contract chung |
| Xung đột khi tích hợp code | Phân chia module và quản lý Git Branch |
| Sai lệch dữ liệu giữa các module | Thống nhất Resource Model và ERD |
| Lỗi phân quyền | Kiểm thử các trường hợp truy cập trái phép |
| Không đủ thời gian triển khai | Ưu tiên các luồng nghiệp vụ cốt lõi của MVP |

---

## 11. Getting Started

### Prerequisites

- Python 3.x
- pip
- Git

### Run Backend

Chạy các lệnh sau từ thư mục `RentMate-SOA`:

Cài dependency:

```powershell
python -m pip install -r requirements.txt
```

Áp dụng migration và tạo dữ liệu mẫu (seed không tự chạy khi khởi động):

```powershell
python -m flask --app backend.app:app db upgrade
python -m flask --app backend.app:app seed-data
```

Khởi chạy backend:

```powershell
python -m backend.app
```

Backend chạy tại `http://localhost:5000`. Kiểm tra health:

```powershell
Invoke-RestMethod -Uri "http://localhost:5000/health" -Method Get
```

Có thể đặt `DATABASE_URL` để sử dụng database khác; mặc định SQLite nằm tại `instance/rentmate.sqlite3`.

Seed users dùng chung mật khẩu demo `RentMate-Demo-2026!` (được lưu dưới dạng hash). API hiện vẫn xác thực bằng demo Bearer token; đây chưa phải luồng đăng nhập production.

---

## 12. Project Deliverables

Các tài liệu chính của giai đoạn Design Review:

| File | Nội dung |
|---|---|
| `README.md` | Giới thiệu dự án và hướng dẫn |
| `RentMate_Project_Brief.md` | Tổng quan bài toán và phạm vi MVP |
| `RentMate_Resource_Model.md` | Mô hình tài nguyên |
| `RentMate_ERD.md` | Sơ đồ cơ sở dữ liệu |
| `RentMate_Architecture.md` | Sơ đồ kiến trúc |
| `openapi.yaml` | API Contract |

---

## 13. Conclusion

RentMate hướng đến xây dựng một nền tảng cho thuê đồ dùng giữa các cá nhân với các chức năng cốt lõi như quản lý đồ dùng, yêu cầu thuê, giao dịch và đánh giá.

Trong giai đoạn Design Review, nhóm đã xác định bài toán, đối tượng sử dụng, phạm vi MVP, Resource Model, ERD, Architecture và API Contract.

Các tài liệu thiết kế này sẽ là cơ sở để nhóm triển khai, tích hợp và kiểm thử hệ thống trong các tuần tiếp theo.