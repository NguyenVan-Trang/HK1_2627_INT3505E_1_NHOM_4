# RentMate — Product Backlog

**Project:** Peer-to-Peer Rental Platform  
**Course:** Service-Oriented Architecture (SOA)  
**Development Period:** Week 13 
**Team Size:** 3 Members

---

## 1. Overview

Tài liệu này mô tả Product Backlog của dự án RentMate trong giai đoạn triển khai từ tuần 13 đến tuần 15.

Backlog được xây dựng dựa trên:
- Project Brief.
- Resource Model.
- ERD.
- Architecture Diagram.
- OpenAPI Specification.

Mục tiêu là chia nhỏ các chức năng của MVP thành những công việc cụ thể, có người phụ trách và tiêu chí hoàn thành rõ ràng.

## 2. Team Responsibilities

| Member | Main Responsibility |
|---|---|
| Member 1 | API Design, Authentication & Security |
| Member 2 | Item Management & Review |
| Member 3 | Rental Business Flow, Database & Testing |

Các thành viên phối hợp trong quá trình tích hợp và kiểm thử hệ thống.

---

# 3. Week 13 — Core Backend Implementation

**Milestone:** Core Backend

**Objective:** Xây dựng nền tảng Backend, tích hợp Database và triển khai các chức năng cốt lõi đầu tiên.

## Issue 13.1 — Initialize Backend Project Structure

**Assignee:** Member 1  
**Priority:** High  
**Labels:** `backend`, `setup`

### Tasks
- Chuẩn hóa cấu trúc thư mục Backend.
- Thiết lập Flask Application.
- Cấu hình các module nghiệp vụ.
- Cấu hình biến môi trường.
- Thiết lập requirements.txt.
- Tích hợp Flask-CORS.

### Acceptance Criteria
- Backend có thể khởi chạy thành công.
- Các module được tổ chức rõ ràng.
- Có endpoint kiểm tra trạng thái `/health`.
- Các package được quản lý trong requirements.txt.

## Issue 13.2 — Setup Database and SQLAlchemy Models

**Assignee:** Member 3  
**Priority:** High  
**Labels:** `database`, `backend`

### Tasks
- Tích hợp SQLite và SQLAlchemy.
- Tạo các model User, Category, Asset và AssetImage; bảng lưu Item dùng tên `assets`.
- Khai báo Primary Key và Foreign Key.
- Thiết lập các quan hệ giữa các model.
- Thiết lập cơ chế khởi tạo database.

### Acceptance Criteria
- Database được khởi tạo thành công.
- Các bảng User, Category, Asset và AssetImage được tạo đúng theo ERD.
- Các quan hệ khóa ngoại hoạt động.
- Có thể thêm và truy vấn dữ liệu thông qua SQLAlchemy.

## Issue 13.3 — Implement User Registration and Login

**Assignee:** Member 1  
**Priority:** High  
**Labels:** `authentication`, `backend`

### Tasks
- Xây dựng API POST `/auth/register`.
- Xây dựng API POST `/auth/login`.
- Kiểm tra email hợp lệ và không trùng lặp.
- Hash password trước khi lưu database.
- Kiểm tra thông tin đăng nhập.
- Trả về JWT Access Token khi đăng nhập thành công.

### Acceptance Criteria
- Người dùng có thể đăng ký tài khoản.
- Không cho phép đăng ký email đã tồn tại.
- Password không được lưu dưới dạng plain text.
- Đăng nhập đúng thông tin trả về JWT.
- Đăng nhập sai trả về HTTP 401.

## Issue 13.4 — Implement JWT Authentication and Authorization

**Assignee:** Member 1  
**Priority:** High  
**Labels:** `authentication`, `security`

### Tasks
- Tích hợp JWT Middleware.
- Xác thực Bearer Token.
- Xác định userId từ Token.
- Kiểm tra quyền truy cập API.
- Xử lý Token hết hạn hoặc không hợp lệ.

### Acceptance Criteria
- API được bảo vệ yêu cầu JWT hợp lệ.
- Request không có Token trả về HTTP 401.
- Token không hợp lệ hoặc hết hạn bị từ chối.
- Người dùng không có quyền nhận HTTP 403.

## Issue 13.5 — Implement Item Management APIs

**Assignee:** Member 2  
**Priority:** High  
**Labels:** `items`, `backend`

### Tasks
- Xây dựng GET `/items`.
- Xây dựng GET `/items/{itemId}`.
- Xây dựng POST `/items`.
- Xây dựng PATCH `/items/{itemId}`.
- Xây dựng DELETE `/items/{itemId}`.
- Tích hợp model `Asset` với bảng `assets`; API giữ resource `Item`.
- Kiểm tra quyền sở hữu khi cập nhật hoặc ngừng đăng đồ dùng.

### Acceptance Criteria
- Người dùng có thể xem danh sách đồ dùng đang hoạt động.
- Có thể tìm kiếm theo tên và lọc theo danh mục.
- Có thể xem chi tiết một đồ dùng.
- Người dùng đã đăng nhập có thể tạo đồ dùng.
- Chỉ Owner mới được cập nhật hoặc ngừng đăng đồ dùng của mình.
- DELETE thực hiện chuyển trạng thái thành INACTIVE thay vì xóa vật lý.

## Issue 13.6 — Seed Initial Data

**Assignee:** Member 2  
**Priority:** Medium  
**Labels:** `database`, `items`, `testing`

### Tasks
- Chuẩn bị dữ liệu mẫu cho Users.
- Chuẩn bị dữ liệu mẫu cho Assets, liên kết User và Category hợp lệ.
- Tạo một số danh mục đồ dùng.
- Hash password của demo Users; không ghi đè tài khoản đã tồn tại.
- Chạy seed trong transaction và đảm bảo có thể chạy lặp an toàn.
- Kiểm tra dữ liệu mẫu với API GET `/items`.

### Acceptance Criteria
- Database có dữ liệu mẫu để kiểm thử.
- Có thể sử dụng dữ liệu mẫu trong Swagger UI hoặc Postman.
- Dữ liệu mẫu không vi phạm các ràng buộc của Database.
- Seed không xóa dữ liệu hiện có và không tạo bảng `items`.

## Issue 13.7 — Backend Integration Checkpoint

**Assignee:** Member 1  
**Collaborators:** Member 2, Member 3  
**Priority:** High  
**Labels:** `integration`, `backend`

### Tasks
- Tích hợp các module đã hoàn thành.
- Kiểm tra kết nối Database.
- Kiểm tra Authentication với các API được bảo vệ.
- Kiểm tra cấu trúc Response và Error Response.
- Đối chiếu API triển khai với OpenAPI Specification.

### Acceptance Criteria
- Backend có thể khởi chạy cùng các module đã tích hợp.
- Các API chính hoạt động với Database.
- Các API được bảo vệ kiểm tra JWT.
- Không có xung đột cấu trúc dữ liệu giữa các module.

---