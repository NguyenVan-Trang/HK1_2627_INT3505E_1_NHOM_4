# RentMate Frontend

Giao diện React (Vite) gọi API Flask của RentMate.

## Chạy

Cần Node.js 18 trở lên và backend đang chạy tại `http://localhost:5000`.

Terminal 1, tại thư mục `RentMate-SOA`:

```powershell
python -m pip install -r requirements.txt
python -m flask --app backend.app:app db upgrade
python -m flask --app backend.app:app seed-data
python -m backend.app
```

Terminal 2, tại thư mục `RentMate-SOA/frontend`:

```powershell
npm install
npm run dev
```

Mở `http://localhost:5173`. Vite tự chuyển các request `/api` sang `http://localhost:5000`, nên không cần cấu hình CORS thêm.

## Tài khoản demo

Chủ đồ: `owner1@rentmate.invalid`, mật khẩu `RentMate-Demo-2026!`. Món đồ đầu danh sách thuộc tài khoản này.

Người thuê: `owner2@rentmate.invalid`, cùng mật khẩu (đã có giao dịch hoàn tất để thử đánh giá), hoặc tự đăng ký trên trang Đăng ký.

## Màn hình

| Đường dẫn | Chức năng | API |
|---|---|---|
| `/` | Danh sách đồ, tìm kiếm, lọc danh mục, sắp xếp, phân trang | `GET /items` |
| `/items/:itemId` | Chi tiết đồ, đánh giá, gửi yêu cầu thuê, chủ đồ sửa hoặc ngừng đăng | `GET /items/{id}`, `GET /items/{id}/reviews`, `GET /users/{id}/reviews`, `POST /rental-requests`, `DELETE /items/{id}` |
| `/items/new`, `/items/:itemId/edit` | Đăng đồ, chỉnh sửa đồ | `POST /items`, `PATCH /items/{id}` |
| `/requests` | Yêu cầu gửi tới tôi (duyệt hoặc từ chối), yêu cầu tôi đã gửi, giao dịch của tôi, hoàn tất giao dịch, gửi đánh giá | `GET /rental-requests`, `PATCH /rental-requests/{id}`, `GET /rentals`, `PATCH /rentals/{id}`, `POST /rentals/{id}/reviews` |
| `/login`, `/register` | Đăng nhập, đăng ký | `POST /auth/login`, `POST /auth/register` |
