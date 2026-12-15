# RentMate -- API Lifecycle & Developer Quickstart

Tài liệu này bổ sung hướng dẫn tích hợp và kế hoạch quản lý vòng đời cho
RentMate API. API hiện tại vẫn giữ nguyên phiên bản `/api/v1`; nội dung
v2 bên dưới là kịch bản quản trị thay đổi trong tương lai, không phải
endpoint đã được triển khai.

## 1. API Quickstart

### 1.1. Yêu cầu

- Python environment và backend RentMate đang chạy.
- Postman (tùy chọn) hoặc Windows PowerShell.
- Base URL mặc định: `http://localhost:5000/api/v1`.
- Các thao tác ghi dữ liệu cần JWT Access Token.

Khởi chạy backend theo hướng dẫn trong `README.md`, sau đó kiểm tra:

```powershell
Invoke-RestMethod -Method Get -Uri "http://localhost:5000/health"
```

### 1.2. Đăng ký và đăng nhập

Tạo tài khoản chủ sở hữu:

```powershell
$baseUrl = "http://localhost:5000/api/v1"

$ownerBody = @{
    fullName = "RentMate Owner"
    email    = "owner.demo@example.com"
    password = "Password123"
    phone    = "0900000001"
} | ConvertTo-Json

Invoke-RestMethod -Method Post `
    -Uri "$baseUrl/auth/register" `
    -ContentType "application/json" `
    -Body $ownerBody
```

Đăng nhập và lấy JWT:

```powershell
$loginBody = @{
    email    = "owner.demo@example.com"
    password = "Password123"
} | ConvertTo-Json

$ownerLogin = Invoke-RestMethod -Method Post `
    -Uri "$baseUrl/auth/login" `
    -ContentType "application/json" `
    -Body $loginBody

$ownerToken = $ownerLogin.data.accessToken
```

Tạo một tài khoản thứ hai với email khác để đóng vai trò người thuê, sau
đó đăng nhập và lưu token vào `$renterToken` theo cách tương tự.

### 1.3. Gọi API công khai

Lấy danh sách tài sản:

```powershell
$items = Invoke-RestMethod -Method Get `
    -Uri "$baseUrl/items?page=1&limit=10"

$items.data
$items.meta
```

Endpoint danh sách hỗ trợ các query parameter như `q`, `category`,
`page`, `limit`, `sortBy` và `order`.

### 1.4. Workflow tích hợp: đăng tài sản → gửi yêu cầu thuê → chủ sở hữu duyệt

**Bước 1 -- Chủ sở hữu tạo tài sản**

```powershell
$itemBody = @{
    name        = "Canon Camera Demo"
    description = "Camera for RentMate API demo"
    category    = "Electronics"
    pricePerDay = 200000
    deposit     = 1000000
} | ConvertTo-Json

$item = Invoke-RestMethod -Method Post `
    -Uri "$baseUrl/items" `
    -Headers @{ Authorization = "Bearer $ownerToken" } `
    -ContentType "application/json" `
    -Body $itemBody

$itemId = $item.data.itemId
```

**Bước 2 -- Người thuê tạo yêu cầu**

```powershell
$startDate = (Get-Date).AddDays(30).ToString("yyyy-MM-dd")
$endDate   = (Get-Date).AddDays(32).ToString("yyyy-MM-dd")

$requestBody = @{
    itemId    = $itemId
    startDate = $startDate
    endDate   = $endDate
    message   = "Rental request from API quickstart"
} | ConvertTo-Json

$rentalRequest = Invoke-RestMethod -Method Post `
    -Uri "$baseUrl/rental-requests" `
    -Headers @{ Authorization = "Bearer $renterToken" } `
    -ContentType "application/json" `
    -Body $requestBody

$requestId = $rentalRequest.data.requestId
```

**Bước 3 -- Chủ sở hữu chấp nhận yêu cầu**

```powershell
$decisionBody = @{ decision = "APPROVED" } | ConvertTo-Json

$decision = Invoke-RestMethod -Method Patch `
    -Uri "$baseUrl/rental-requests/$requestId" `
    -Headers @{ Authorization = "Bearer $ownerToken" } `
    -ContentType "application/json" `
    -Body $decisionBody

$decision.data.request.status
$decision.data.rental.status
```

Kết quả nghiệp vụ mong đợi: yêu cầu có trạng thái `APPROVED` và giao
dịch thuê mới có trạng thái `CONFIRMED`. Nếu gặp xung đột lịch thuê, API
có thể trả về HTTP `409`.

### 1.5. Quy tắc xác thực và xử lý lỗi

- Gửi token trong header `Authorization: Bearer <access_token>` đối
  với endpoint yêu cầu đăng nhập.
- `401`: thiếu hoặc token không hợp lệ/hết hạn.
- `403`: đã xác thực nhưng không có quyền thực hiện thao tác.
- `404`: không tìm thấy tài nguyên hoặc đường dẫn.
- `409`: xung đột nghiệp vụ, ví dụ yêu cầu đã xử lý hoặc khoảng thời
  gian thuê không khả dụng.
- Response lỗi có cấu trúc thống nhất gồm `code` và `message`.

Tài liệu hợp đồng đầy đủ, schema và ví dụ request/response nằm trong
`api/openapi.yaml`. Postman Collection tại `postman/` là workflow kiểm
thử tham khảo khác.

---

## 2. API Lifecycle Plan

### 2.1. Chiến lược versioning

- Phiên bản hiện tại: `/api/v1`.
- Phiên bản trong metadata OpenAPI hiện tại: `1.0.0` (đây là phiên bản
  tài liệu/API release, khác với phiên bản chuẩn OpenAPI `3.0.3`).
- Duy trì v1 cho các thay đổi tương thích.
- Chỉ tạo `/api/v2` khi có thay đổi phá vỡ tương thích (breaking
  change).
- Không đổi tên hoặc xóa field/endpoint trong v1 theo cách khiến
  consumer hiện tại ngừng hoạt động.

### 2.2. Backward compatibility

Các thay đổi thường tương thích trong v1:

- Thêm endpoint mới.
- Thêm field response tùy chọn.
- Thêm query parameter tùy chọn với giá trị mặc định an toàn.
- Bổ sung mã lỗi mới mà không thay đổi ý nghĩa các mã lỗi hiện có.

Các thay đổi có nguy cơ phá vỡ tương thích:

- Xóa hoặc đổi tên endpoint, field, query parameter.
- Đổi kiểu dữ liệu hoặc cấu trúc response.
- Thay đổi ý nghĩa của trạng thái nghiệp vụ hoặc quy tắc xác thực.
- Biến một field tùy chọn thành bắt buộc.
- Thay đổi cơ chế authentication theo cách consumer phải sửa tích hợp.

### 2.3. Kịch bản minh họa v1 → v2

Giả sử nhóm muốn đổi field `pricePerDay` thành `dailyRate` trong tài
nguyên Item.

| Nội dung | v1 | v2 |
|---|---|---|
| Endpoint | `/api/v1/items` | `/api/v2/items` |
| Field giá thuê | `pricePerDay` | `dailyRate` |
| Consumer cũ | Tiếp tục dùng `pricePerDay` | Không bắt buộc nâng cấp ngay |
| Consumer mới | Không dùng field mới trong v1 | Dùng `dailyRate` |

Đây là kịch bản minh họa cho một breaking change; hiện tại không khẳng
định `/api/v2` đã tồn tại hoặc đã được triển khai.

### 2.4. Migration và deprecation

1. Công bố tài liệu v2, nêu rõ thay đổi, endpoint và schema mới.
2. Cung cấp hướng dẫn ánh xạ field cũ sang field mới, ví dụ
   `pricePerDay` → `dailyRate`.
3. Cập nhật Postman Collection và ví dụ tích hợp cho v2.
4. Duy trì v1 trong giai đoạn chuyển tiếp đã thông báo; không ngừng v1
   đột ngột.
5. Thông báo deprecation qua README/changelog, tài liệu API và kênh
   liên lạc của nhóm.
6. Trước khi kết thúc hỗ trợ v1, thông báo mốc thời gian và xác nhận
   consumer đã chuyển đổi.
7. Chỉ gỡ v1 sau khi kết thúc giai đoạn chuyển tiếp và có quyết định
   phát hành rõ ràng.

Thời hạn hỗ trợ cụ thể cần được xác định theo quy mô consumer và khả
năng vận hành; MVP hiện tại chưa có chính sách SLA/public deprecation đã
cam kết.

### 2.5. Quy trình release

1. Tạo issue mô tả thay đổi và đánh giá ảnh hưởng đến consumer.
2. Cập nhật OpenAPI và README/Quickstart.
3. Kiểm tra tính hợp lệ của YAML và rà soát breaking changes.
4. Chạy pytest, coverage, Postman/Newman và các kiểm thử bảo mật liên
   quan.
5. Kiểm thử workflow chính: đăng nhập, tạo tài sản, gửi yêu cầu, duyệt
   yêu cầu và xem giao dịch.
6. Cập nhật changelog và version.
7. Tạo Git tag/release, đính kèm mã nguồn và tài liệu tương ứng.
8. Sau phát hành, theo dõi lỗi HTTP, latency, throughput và phản hồi
   consumer.

### 2.6. Vận hành, sự cố và bảo trì

| Tình huống | Hướng xử lý đề xuất |
|---|---|
| Tăng HTTP 5xx | Kiểm tra log, xác định endpoint/lỗi, rollback hoặc phát hành hotfix |
| Tăng HTTP 401/403 bất thường | Kiểm tra cấu hình JWT, thời hạn token và quy tắc phân quyền |
| Latency tăng | Đối chiếu p50/p95, tải đồng thời và truy vấn cơ sở dữ liệu |
| Consumer bị ảnh hưởng sau release | Ghi nhận phiên bản, tái hiện lỗi, thông báo và cung cấp bản sửa |
| Lỗi dữ liệu/migration | Sao lưu, kiểm tra migration và thực hiện kế hoạch khôi phục |

Các chỉ số vận hành nên theo dõi: request rate, tỷ lệ HTTP 4xx/5xx,
p50/p95 latency, số lần xác thực thất bại và tình trạng database. Đây là
đề xuất vận hành; backend hiện tại mới có logging cơ bản, chưa có hệ
thống monitoring chuyên biệt hoặc rate limiting được xác nhận.

---

## 3. API as a Product & Developer Experience

### 3.1. Consumer và giá trị

| Consumer | Nhu cầu | Giá trị API cung cấp |
|---|---|---|
| Frontend web | Hiển thị danh sách, chi tiết tài sản và giao dịch | REST endpoint và JSON response nhất quán |
| Người thuê | Tìm tài sản, gửi và theo dõi yêu cầu thuê | Workflow thuê có kiểm tra trạng thái và xung đột |
| Chủ sở hữu | Quản lý tài sản, xử lý yêu cầu | Kiểm soát quyền sở hữu và thao tác theo JWT |
| Công cụ kiểm thử/tích hợp | Gọi API có thể lặp lại | OpenAPI, ví dụ và Postman Collection |

### 3.2. Chỉ số thành công đề xuất

- Thời gian để lập trình viên mới chạy được backend và thực hiện
  request đầu tiên.
- Tỷ lệ endpoint có mô tả, schema và ví dụ request/response.
- Tỷ lệ workflow tích hợp chính chạy thành công.
- Tỷ lệ lỗi API và p95 latency trong workload xác định.
- Số lỗi tích hợp do tài liệu không rõ hoặc thay đổi không tương
  thích.

### 3.3. Hiện trạng và hướng cải thiện

Đã có: README hướng dẫn cài đặt/chạy, OpenAPI 3.0.3, JWT Bearer
Authentication, schema và ví dụ cho các luồng quan trọng, Postman
Collection và bộ kiểm thử tự động.

Nên cải thiện tiếp: bổ sung quickstart ngắn theo workflow hoàn chỉnh,
giữ README liên kết đến tài liệu API/lifecycle, bổ sung changelog theo
release và công bố chính sách deprecation trước khi có consumer bên
ngoài.

## 4. Phạm vi và giới hạn

RentMate hiện là MVP phục vụ học phần và demo local. Kế hoạch
versioning, deprecation, monitoring và hỗ trợ consumer trong tài liệu
này là quy trình đề xuất cho các lần phát hành tiếp theo, không phải
tuyên bố rằng hệ thống đã có môi trường production, SLA, public API
program hoặc `/api/v2`.