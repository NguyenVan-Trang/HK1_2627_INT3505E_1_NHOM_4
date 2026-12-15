# RENTMATE – BÁO CÁO KIỂM THỬ HIỆU NĂNG API


## 1. Mục tiêu

Đánh giá hiệu năng của API đọc danh sách tài sản có phân trang thông qua các chỉ số:

- **Latency:** Thời gian phản hồi P50, P90, P95 và P99.
- **Throughput:** Số request xử lý trung bình mỗi giây.
- **HTTP error rate:** Tỷ lệ request HTTP thất bại.
- **API check failure rate:** Tỷ lệ phản hồi không đáp ứng các điều kiện kiểm tra.

Mục tiêu bổ sung là quan sát sự thay đổi hiệu năng khi tăng số lượng Virtual Users (VUs).


## 2. Môi trường kiểm thử

| Thành phần | Cấu hình |
| :--- | :--- |
| **Backend** | Flask |
| **Database** | SQLite |
| **Công cụ kiểm thử** | k6 v2.2.0 |
| **Endpoint** | `GET /api/v1/items?page=1&limit=10` |
| **HTTP method** | `GET` |
| **Workload** | Read-only |
| **Địa chỉ kiểm thử** | `http://127.0.0.1:5000` |

- Các lần kiểm thử được thực hiện trên môi trường local, sử dụng cùng endpoint và cùng kịch bản kiểm thử.
- Kịch bản sử dụng mô hình **closed workload**: mỗi Virtual User gửi request tiếp theo sau khi request trước hoàn tất.


## 3. Phương pháp kiểm thử

Sử dụng kịch bản `performance/k6-items.js`. Mỗi request được kiểm tra các điều kiện:

- HTTP status bằng `200`.
- `Content-Type` là JSON.
- Response có trường `data` dạng mảng.
- Response có metadata phân trang hợp lệ gồm `page`, `limit`, `total`.

### Các mức tải thực tế

| Lần chạy | Virtual Users | Thời lượng |
| :---: | :---: | :---: |
| 1 | 1 | 15 giây |
| 2 | 5 | 30 giây |
| 3 | 10 | 30 giây |
| 4 | 20 | 30 giây |
| 5 | 30 | 30 giây |

> **Lưu ý:** Các lần kiểm thử không sử dụng cùng thời lượng. Vì vậy, kết quả được dùng để quan sát xu hướng hiệu năng trong môi trường thực nghiệm, không phải phép đo benchmark chuẩn hóa.


## 4. Kết quả kiểm thử

### 4.1. Tổng hợp số liệu

| VUs | Requests | Throughput (req/s) | Avg (ms) | P50 (ms) | P95 (ms) | P99 (ms) | HTTP errors |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | 1.461 | 97,31 | 8,67 | 8,56 | 16,36 | 23,56 | 0% |
| 5 | 2.928 | 97,35 | 48,79 | 45,55 | 85,24 | 141,42 | 0% |
| 10 | 2.854 | 94,87 | 102,61 | 99,08 | 181,16 | 247,63 | 0% |
| 20 | 3.186 | 105,04 | 187,33 | 176,52 | 333,16 | 548,02 | 0% |
| 30 | 4.517 | 150,11 | 198,14 | 158,08 | 384,92 | 536,39 | 0% |

- **Tổng số request được thực hiện:** 14.946.
- **Tỷ lệ API check failure:** 0% ở tất cả các mức tải.

### 4.2. Phân tích latency

Khi số lượng Virtual Users tăng, thời gian phản hồi có xu hướng tăng rõ rệt:

- Ở mức **1 VU**, P95 đạt `16,36 ms`.
- Ở mức **10 VUs**, P95 tăng lên `181,16 ms`.
- Ở mức **20 VUs**, P95 đạt `333,16 ms`.
- Ở mức **30 VUs**, P95 đạt `384,92 ms`.

Điều này cho thấy độ trễ của API tăng đáng kể khi có nhiều request đồng thời. Tại 30 VUs, P99 đạt `536,39 ms`, cho thấy một số request có thời gian phản hồi cao hơn đáng kể so với mức trung vị.

### 4.3. Phân tích throughput

- Throughput không tăng tuyến tính theo số lượng Virtual Users.
- Ở mức **1–10 VUs**, throughput dao động khoảng `94,87–97,35 req/s`. Khi tăng lên **20 VUs**, throughput đạt khoảng `105,04 req/s`. Ở mức **30 VUs**, throughput đạt `150,11 req/s`.
- Kết quả cho thấy hệ thống vẫn xử lý được lượng request lớn hơn khi tăng concurrency, nhưng tốc độ xử lý không tăng tỷ lệ thuận với số lượng người dùng ảo.
- Không đủ dữ liệu để kết luận chính xác ngưỡng bão hòa của hệ thống.

### 4.4. Phân tích error rate và tính đúng đắn

Trong toàn bộ các lần kiểm thử:

- Không ghi nhận HTTP request thất bại theo thống kê k6.
- Tất cả các điều kiện kiểm tra response đều thành công.
- API luôn trả về cấu trúc JSON có dữ liệu dạng mảng và metadata phân trang hợp lệ.

Điều này cho thấy API duy trì được tính đúng đắn của phản hồi trong phạm vi các mức tải đã thử nghiệm.


## 5. Đánh giá chung

### Kết quả đạt được

- API hoạt động ổn định trong các lần kiểm thử từ 1 đến 30 VUs.
- Tổng cộng 14.946 request được thực hiện.
- Không ghi nhận HTTP error hoặc API check failure.
- Throughput cao nhất quan sát được là khoảng `150,11 req/s`.
- Các response đều đáp ứng cấu trúc dữ liệu và metadata phân trang mong đợi.

### Những điểm cần lưu ý

- Latency tăng đáng kể khi concurrency tăng.
- P95 tại 30 VUs đạt `384,92 ms`.
- Throughput chưa thể hiện mức tăng tuyến tính theo số lượng VUs.
- Chưa thực hiện kiểm thử dài hạn, kiểm thử spike hoặc kiểm thử trên môi trường production.


## 6. Vấn đề hiệu năng và hướng cải tiến

Kết quả cho thấy cần tiếp tục theo dõi latency khi số lượng request đồng thời tăng. Các hướng cải tiến có thể xem xét trong tương lai:

1. Kiểm tra và tối ưu truy vấn database, đặc biệt là truy vấn danh sách và phân trang.
2. Đánh giá chỉ mục database dựa trên truy vấn thực tế.
3. Giảm số lượng truy vấn không cần thiết trong quá trình lấy dữ liệu.
4. Nghiên cứu caching cho dữ liệu ít thay đổi.
5. Thực hiện profiling để xác định chính xác thành phần ảnh hưởng đến latency.

> *Các nội dung trên là đề xuất cải tiến, không được xem là những tối ưu đã triển khai trong phiên bản hiện tại.*


## 7. Giới hạn thực nghiệm

- Kiểm thử được thực hiện trên môi trường local với Flask và SQLite.
- Kết quả có thể khác biệt khi triển khai trên server hoặc database production.
- Các mức tải không có cùng thời lượng chạy.
- Chưa có giai đoạn warm-up riêng được ghi nhận trong số liệu.
- Chưa kiểm thử nhiều endpoint đồng thời.
- Chưa thực hiện kiểm thử với số lượng dữ liệu lớn hoặc tải kéo dài.

Do đó, các kết quả chỉ phản ánh hiệu năng trong điều kiện thực nghiệm đã mô tả, không đại diện cho năng lực chịu tải production.


## 8. Kết luận

API lấy danh sách tài sản có phân trang của RentMate đã vượt qua các bài kiểm thử với mức tải từ 1 đến 30 Virtual Users. Toàn bộ 14.946 request không ghi nhận HTTP error và các điều kiện kiểm tra response đều thành công.

Tuy nhiên, latency tăng rõ rệt khi concurrency tăng. Đây là cơ sở để nhóm tiếp tục nghiên cứu tối ưu truy vấn, caching và profiling trong các giai đoạn phát triển tiếp theo.

*Báo cáo này là bằng chứng kiểm thử hiệu năng của phiên bản RentMate trong phạm vi Week 15.*