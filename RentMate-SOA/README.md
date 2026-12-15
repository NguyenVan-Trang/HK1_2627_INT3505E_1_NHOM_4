
# RentMate – Nền tảng cho thuê peer-to-peer

RentMate là nền tảng cho thuê tài sản theo mô hình ngang hàng (Peer-to-Peer Rental Marketplace), cho phép người dùng đăng tài sản cần cho thuê, tìm kiếm tài sản, gửi yêu cầu thuê và quản lý các giao dịch cho thuê.

Dự án được phát triển trong khuôn khổ học phần Kiến trúc hướng dịch vụ (Service-Oriented Architecture – SOA).

## 1. Tổng quan dự án

RentMate cung cấp nền tảng kết nối người cho thuê và người thuê tài sản.

Các chức năng chính:

- Đăng ký và đăng nhập tài khoản.
- Xác thực và phân quyền người dùng bằng JWT.
- Đăng tin tài sản cho thuê.
- Tìm kiếm, lọc và phân trang danh sách tài sản.
- Xem chi tiết, cập nhật và ngừng cung cấp tài sản.
- Tạo yêu cầu thuê tài sản.
- Người sở hữu tài sản có thể chấp nhận hoặc từ chối yêu cầu thuê.
- Xem thông tin chi tiết giao dịch thuê.
- Kiểm soát quyền truy cập đối với các tài nguyên được bảo vệ.
- Cung cấp tài liệu API theo chuẩn OpenAPI.

## 2. Công nghệ sử dụng

### Backend

- Python 3
- Flask
- Flask-SQLAlchemy
- Flask-Migrate
- Flask-JWT-Extended
- SQLite

### Frontend

- React
- JavaScript
- Node.js và npm

### Kiểm thử và tài liệu API

- pytest
- pytest-cov
- Postman
- OpenAPI 3.0.3

### Công cụ phát triển

- Git và GitHub
- Visual Studio Code

## 3. Cấu trúc dự án

```text
RentMate-SOA/
├── backend/
│   ├── app.py
│   ├── rentmate.sqlite3
│   └── marketplace/
│       ├── __init__.py
│       ├── extensions.py
│       ├── auth.py
│       ├── seed_data.py
│       ├── models/
│       │   ├── __init__.py
│       │   ├── user.py
│       │   ├── category.py
│       │   ├── asset.py
│       │   ├── asset_image.py
│       │   ├── rental_request.py
│       │   ├── rental.py
│       │   └── review.py
│       └── modules/
│           ├── auth/
│           │   ├── routes.py
│           │   └── service.py
│           ├── catalog/
│           │   ├── routes.py
│           │   ├── service.py
│           │   ├── repository.py
│           │   └── validation.py
│           ├── rental/
│           │   ├── routes.py
│           │   └── service.py
│           └── review/
│               ├── routes.py
│               └── service.py
├── frontend/
├── migrations/
├── api/
│   └── openapi.yaml
├── tests/
│   └── test_api_smoke.py
├── postman/
├── requirements.txt
├── .gitignore
└── README.md
```

## 4. Yêu cầu môi trường

Trước khi cài đặt dự án, cần chuẩn bị:

- Python 3.10 trở lên.
- Node.js và npm.
- Git.

## 5. Cài đặt dự án

### 5.1. Tải mã nguồn

```bash
git clone https://github.com/NguyenVan-Trang/HK1_2627_INT3505E_1_NHOM_4.git
cd HK1_2627_INT3505E_1_NHOM_4/RentMate-SOA
```

### 5.2. Cài đặt Backend

Tạo môi trường ảo Python:

```powershell
python -m venv .venv
```

Kích hoạt môi trường ảo trên Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Cài đặt các thư viện cần thiết:

```powershell
python -m pip install -r requirements.txt
```

### 5.3. Cấu hình cơ sở dữ liệu

Backend sử dụng SQLite làm hệ quản trị cơ sở dữ liệu mặc định.

Đường dẫn cơ sở dữ liệu mặc định:

```text
backend/rentmate.sqlite3
```

Có thể thay đổi kết nối cơ sở dữ liệu thông qua biến môi trường `DATABASE_URL`.

Ví dụ trên Windows PowerShell:

```powershell
$env:DATABASE_URL = "sqlite:///rentmate.sqlite3"
```

Khởi tạo hoặc cập nhật cấu trúc cơ sở dữ liệu bằng Flask-Migrate:

```powershell
python -m flask --app backend.app:create_app db upgrade
```

### 5.4. Khởi tạo dữ liệu mẫu

Chạy lệnh sau để khởi tạo danh mục và dữ liệu mẫu phục vụ phát triển, kiểm thử:

```powershell
python -m flask --app backend.app:create_app seed-data
```

## 6. Khởi chạy ứng dụng

### 6.1. Khởi chạy Backend

Tại thư mục gốc của dự án, chạy:

```powershell
python -m flask --app backend.app:create_app run --host 127.0.0.1 --port 5000
```

Backend sẽ hoạt động tại địa chỉ:

```text
http://localhost:5000
```

Kiểm tra trạng thái hoạt động của Backend:

```text
GET http://localhost:5000/health
```

Địa chỉ gốc của các API:

```text
http://localhost:5000/api/v1
```

### 6.2. Khởi chạy Frontend

Mở một cửa sổ terminal khác:

```powershell
cd frontend
npm install
npm run dev
```

Sau khi khởi chạy thành công, truy cập địa chỉ được hiển thị trong terminal.

## 7. Danh sách API

Các API nghiệp vụ sử dụng tiền tố `/api/v1`.

| Phân hệ | Phương thức | Endpoint | Chức năng |
|---|---|---|---|
| Xác thực | POST | `/auth/register` | Đăng ký tài khoản |
| Xác thực | POST | `/auth/login` | Đăng nhập và nhận JWT |
| Tài sản | GET | `/items` | Lấy danh sách tài sản |
| Tài sản | GET | `/items/{itemId}` | Xem chi tiết tài sản |
| Tài sản | POST | `/items` | Tạo tài sản mới |
| Tài sản | PATCH | `/items/{itemId}` | Cập nhật tài sản |
| Tài sản | DELETE | `/items/{itemId}` | Ngừng cung cấp tài sản |
| Ảnh tài sản | POST | `/items/{itemId}/images` | Tải lên ảnh (multipart, trường `images`) |
| Ảnh tài sản | DELETE | `/items/{itemId}/images/{imageId}` | Xóa một ảnh |
| Yêu cầu thuê | GET | `/rental-requests` | Yêu cầu mình đã gửi (`role=renter`) hoặc nhận được (`role=owner`), lọc theo `status` |
| Yêu cầu thuê | POST | `/rental-requests` | Tạo yêu cầu thuê |
| Yêu cầu thuê | PATCH | `/rental-requests/{requestId}` | Chấp nhận hoặc từ chối yêu cầu |
| Giao dịch thuê | GET | `/rentals` | Danh sách giao dịch thuê của người đang đăng nhập (lọc theo `role`) |
| Giao dịch thuê | GET | `/rentals/{rentalId}` | Xem chi tiết giao dịch thuê |
| Giao dịch thuê | PATCH | `/rentals/{rentalId}` | Chủ sở hữu đánh dấu giao dịch đã hoàn tất (`COMPLETED`) |
| Đánh giá | POST | `/rentals/{rentalId}/reviews` | Người thuê đánh giá tài sản (`ITEM`) hoặc chủ sở hữu (`OWNER`) |
| Đánh giá | GET | `/items/{itemId}/reviews` | Xem danh sách đánh giá và điểm trung bình của tài sản |
| Đánh giá | GET | `/users/{userId}/reviews` | Xem đánh giá mà chủ sở hữu nhận được |

### 7.1. Xác thực

Các API yêu cầu đăng nhập cần được cung cấp JWT Access Token trong HTTP Header:

```http
Authorization: Bearer <access_token>
```

Access Token được trả về sau khi người dùng đăng nhập thành công.

### 7.2. Phân quyền

Hệ thống thực hiện kiểm soát quyền truy cập đối với các thao tác:

- Chỉ người dùng đã xác thực mới được thực hiện các thao tác yêu cầu JWT.
- Chỉ chủ sở hữu tài sản mới được cập nhật hoặc ngừng cung cấp tài sản của mình.
- Chỉ chủ sở hữu tài sản mới được thêm hoặc xóa ảnh của tài sản. Ảnh nhận JPG, PNG hoặc WebP (kiểm tra theo nội dung tệp), tối đa 5 MB mỗi ảnh và 8 ảnh mỗi tài sản.
- Chỉ chủ sở hữu tài sản mới được chấp nhận hoặc từ chối yêu cầu thuê.
- Chỉ người thuê hoặc chủ sở hữu tài sản mới được xem thông tin giao dịch thuê tương ứng.
- Chỉ chủ sở hữu tài sản mới được đánh dấu giao dịch thuê là đã hoàn tất.
- Chỉ người thuê mới được gửi đánh giá, và chỉ khi giao dịch đã hoàn tất (`COMPLETED`). Mỗi giao dịch, người thuê gửi tối đa một đánh giá cho mỗi loại (`ITEM`, `OWNER`); điểm từ 1 đến 5.

### 7.3. Định dạng lỗi

Mọi lỗi đều trả về cùng một dạng JSON:

```json
{ "code": "RENTAL_NOT_FOUND", "message": "Rental not found" }
```

Điều này áp dụng cả cho các lỗi không do code nghiệp vụ trả về:

| HTTP | `code` | Trường hợp |
|---|---|---|
| 401 | `UNAUTHORIZED` | Không gửi token |
| 401 | `INVALID_TOKEN` | Token sai định dạng hoặc sai chữ ký |
| 401 | `TOKEN_EXPIRED` | Token hết hạn |
| 404 | `NOT_FOUND` | Đường dẫn không tồn tại |
| 405 | `METHOD_NOT_ALLOWED` | Sai phương thức HTTP (header `Allow` cho biết phương thức hợp lệ) |
| 500 | `INTERNAL_SERVER_ERROR` | Lỗi không mong đợi; chi tiết chỉ ghi vào log, không trả về client |

## 8. Tài liệu API

Đặc tả API được lưu tại:

```text
api/openapi.yaml
```

Tài liệu sử dụng chuẩn OpenAPI 3.0.3, mô tả các API thuộc các phân hệ:

- Xác thực và quản lý tài khoản.
- Quản lý tài sản.
- Quản lý yêu cầu thuê.
- Quản lý giao dịch thuê.
- Đánh giá sau giao dịch.

Có thể mở tệp YAML bằng Swagger Editor hoặc các công cụ tương thích OpenAPI để xem tài liệu và kiểm tra thiết kế API.

## 9. Kiểm thử tự động

Dự án sử dụng pytest để thực hiện kiểm thử API tự động.

Chạy toàn bộ bộ kiểm thử tại thư mục gốc:

```powershell
python -m pytest
```

Chạy kiểm thử đồng thời đo độ bao phủ mã nguồn:

```powershell
python -m pytest --cov=backend --cov-report=term-missing --cov-report=html
```

Sau khi chạy, báo cáo độ bao phủ dạng HTML được tạo trong thư mục:

```text
htmlcov/index.html
```

Mở tệp `index.html` bằng trình duyệt để xem chi tiết độ bao phủ của từng mô-đun.

### 9.1. Phạm vi kiểm thử

Bộ kiểm thử tự động hiện có 263 trường hợp, tập trung vào:

- Kiểm tra trạng thái hoạt động của hệ thống.
- Đăng ký và đăng nhập tài khoản.
- Kiểm tra xác thực JWT và phân quyền.
- Tạo, xem, cập nhật và ngừng cung cấp tài sản.
- Tải lên, hiển thị và xóa ảnh tài sản; từ chối tệp không phải ảnh, ảnh quá lớn, vượt số lượng, sai quyền.
- Tạo yêu cầu thuê tài sản.
- Chấp nhận và từ chối yêu cầu thuê.
- Kiểm tra quyền truy cập thông tin giao dịch thuê.
- Kiểm tra dữ liệu đầu vào không hợp lệ.
- Kiểm tra các trường hợp xung đột trong quy trình thuê.
- Hoàn tất giao dịch, gửi và xem đánh giá.
- Danh sách yêu cầu thuê theo vai trò và trạng thái.
- Định dạng lỗi thống nhất cho 401, 404, 405 và 500.

### 9.2. Kết quả kiểm thử gần nhất

| Chỉ số | Kết quả |
|---|---:|
| Tổng số kiểm thử | 263 |
| Kiểm thử thành công | 263 |
| Kiểm thử thất bại | 0 |
| Độ bao phủ mã nguồn | 93% |

Kết quả chạy ngày 15/12/2026. Cần cài `pytest` và `pytest-cov` trước khi chạy: `python -m pip install pytest pytest-cov`.

## 10. Kiểm thử API bằng Postman

Postman Collection được sử dụng để kiểm thử thủ công và trình diễn các luồng nghiệp vụ của hệ thống.

Các nhóm kiểm thử chính:

**1. Xác thực**

- Đăng ký tài khoản Chủ sở hữu, Người thuê và Người dùng bên ngoài.
- Đăng nhập và nhận JWT Access Token.

**2. Quản lý tài sản**

- Lấy danh sách tài sản.
- Tìm kiếm và lọc tài sản.
- Tạo tài sản mới.
- Xem chi tiết tài sản.
- Tải lên, xem và xóa ảnh tài sản; kiểm tra lỗi tệp không phải ảnh và sai quyền.
- Cập nhật thông tin tài sản.

**3. Quy trình thuê tài sản**

- Người thuê gửi yêu cầu thuê.
- Chủ sở hữu chấp nhận yêu cầu thuê.
- Người thuê xem thông tin giao dịch.
- Kiểm tra quyền truy cập của người dùng không liên quan.

**4. Đánh giá sau giao dịch**

- Chủ sở hữu hoàn tất giao dịch, người thuê gửi đánh giá.
- Kiểm tra lỗi: giao dịch chưa hoàn tất, điểm không hợp lệ, gửi trùng, sai quyền.
- Xem giao dịch của mình và các đánh giá công khai.

**5. Định dạng lỗi**

- Token sai, thiếu token, đường dẫn không tồn tại, sai phương thức HTTP.

Collection cũng bao gồm các trường hợp kiểm tra lỗi xác thực và phân quyền, tiêu biểu là HTTP `401 Unauthorized` và `403 Forbidden`.

Địa chỉ API sử dụng trong Postman:

```text
http://localhost:5000/api/v1
```

Cần khởi chạy Backend trước khi thực hiện các request.

Các request tải ảnh dùng tệp mẫu trong `postman/fixtures/` theo đường dẫn tương đối. Khi chạy bằng Newman, chạy lệnh từ thư mục `RentMate-SOA/`. Khi dùng ứng dụng Postman, đặt Working Directory (Settings → General) là thư mục `RentMate-SOA/`, hoặc chọn lại tệp trong tab Body.

## 11. Quy trình nghiệp vụ chính

Một giao dịch thuê tài sản điển hình diễn ra như sau:

1. Chủ sở hữu đăng ký hoặc đăng nhập hệ thống.
2. Chủ sở hữu tạo thông tin tài sản cần cho thuê.
3. Người thuê tìm kiếm và lựa chọn tài sản phù hợp.
4. Người thuê gửi yêu cầu thuê kèm thời gian bắt đầu và kết thúc.
5. Chủ sở hữu xem xét và chấp nhận hoặc từ chối yêu cầu.
6. Nếu yêu cầu được chấp nhận, hệ thống tạo bản ghi giao dịch thuê.
7. Người thuê và chủ sở hữu có thể xem thông tin giao dịch theo quyền được cấp.
8. Sau khi nhận lại đồ, chủ sở hữu đánh dấu giao dịch là đã hoàn tất.
9. Người thuê gửi đánh giá cho tài sản và cho chủ sở hữu; đánh giá tài sản được hiển thị công khai kèm điểm trung bình.

## 12. Một số lưu ý

- Cần khởi chạy Backend trước khi gửi các yêu cầu API.
- Các API được bảo vệ yêu cầu JWT Access Token hợp lệ.
- Có thể sử dụng lệnh seed-data để khởi tạo dữ liệu mẫu.
- SQLite được sử dụng làm cơ sở dữ liệu mặc định trong môi trường phát triển.
- Ảnh tài sản được lưu tại `backend/uploads/` (đã bỏ qua trong Git) và phục vụ qua đường dẫn `/uploads/items/...`. Có thể đổi thư mục bằng biến môi trường `UPLOAD_FOLDER`.
- Không đưa tệp cơ sở dữ liệu cá nhân, môi trường ảo hoặc thông tin bí mật vào GitHub.

## 13. Kho mã nguồn

GitHub Repository:

https://github.com/NguyenVan-Trang/HK1_2627_INT3505E_1_NHOM_4

## 14. API Lifecycle & Developer Quickstart

Tài liệu hướng dẫn tích hợp API, xác thực JWT,
workflow nghiệp vụ và kế hoạch quản lý vòng đời API:

- [API Lifecycle & Developer Quickstart](docs/API_Lifecycle_and_Quickstart.md)