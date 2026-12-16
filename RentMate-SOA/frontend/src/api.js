const BASE = "/api/v1";

export class ApiError extends Error {
  constructor(status, code, message) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request(path, { method = "GET", body, token } = {}) {
  const headers = {};
  // FormData sets its own multipart Content-Type (with the boundary).
  const isForm = body instanceof FormData;
  if (body !== undefined && !isForm) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body: body === undefined || isForm ? body : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", "Không kết nối được tới máy chủ");
  }

  if (response.status === 204) return null;

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const message = payload?.message || payload?.msg || "Yêu cầu không thành công";
    const code = payload?.code || "ERROR";
    throw new ApiError(response.status, code, message);
  }

  return payload;
}

export const api = {
  register: (data) => request("/auth/register", { method: "POST", body: data }),
  login: (data) => request("/auth/login", { method: "POST", body: data }),
  listItems: (query) => request(`/items?${new URLSearchParams(query)}`),
  getItem: (id) => request(`/items/${id}`),
  createItem: (data, token) =>
    request("/items", { method: "POST", body: data, token }),
  updateItem: (id, data, token) =>
    request(`/items/${id}`, { method: "PATCH", body: data, token }),
  deactivateItem: (id, token) =>
    request(`/items/${id}`, { method: "DELETE", token }),
  uploadItemImages: (id, files, token) => {
    const form = new FormData();
    for (const file of files) form.append("images", file);
    return request(`/items/${id}/images`, { method: "POST", body: form, token });
  },
  deleteItemImage: (id, imageId, token) =>
    request(`/items/${id}/images/${imageId}`, { method: "DELETE", token }),
  createRequest: (data, token) =>
    request("/rental-requests", { method: "POST", body: data, token }),
  listRequests: (query, token) =>
    request(`/rental-requests?${new URLSearchParams(query)}`, { token }),
  decideRequest: (id, decision, token) =>
    request(`/rental-requests/${id}`, {
      method: "PATCH",
      body: { decision },
      token,
    }),
  getRental: (id, token) => request(`/rentals/${id}`, { token }),
  listRentals: (query, token) =>
    request(`/rentals?${new URLSearchParams(query)}`, { token }),
  completeRental: (id, token) =>
    request(`/rentals/${id}`, {
      method: "PATCH",
      body: { status: "COMPLETED" },
      token,
    }),
  updateRentalStatus: (id, status, token) =>
    request(`/rentals/${id}`, { method: "PATCH", body: { status }, token }),
  getAvailability: (itemId) => request(`/items/${itemId}/availability`),
  createReview: (rentalId, data, token) =>
    request(`/rentals/${rentalId}/reviews`, { method: "POST", body: data, token }),
  listItemReviews: (itemId, query) =>
    request(`/items/${itemId}/reviews?${new URLSearchParams(query)}`),
  listUserReviews: (userId, query) =>
    request(`/users/${userId}/reviews?${new URLSearchParams(query)}`),
};

export const CATEGORIES = [
  "Cameras",
  "Laptops",
  "Vehicles",
  "Drones",
  "Projectors",
  "Camping Equipment",
  "Tools",
  "Musical Instruments",
  "Gaming Equipment",
  "Sports Equipment",
];

// Same limits as the backend (catalog/images.py).
export const IMAGE_RULES = {
  maxCount: 8,
  maxBytes: 5 * 1024 * 1024,
  types: ["image/jpeg", "image/png", "image/webp"],
};

export function formatPrice(value) {
  return `${new Intl.NumberFormat("vi-VN").format(value)} ₫`;
}

const ERROR_MESSAGES = {
  INVALID_CREDENTIALS: "Email hoặc mật khẩu không đúng",
  EMAIL_ALREADY_EXISTS: "Email này đã được đăng ký",
  ITEM_NOT_FOUND: "Không tìm thấy món đồ hoặc món đồ đã ngừng đăng",
  INVALID_ITEM_ID: "Mã món đồ không hợp lệ",
  INVALID_RENTAL: "Bạn không thể thuê món đồ của chính mình",
  INVALID_DATE: "Ngày phải có dạng năm-tháng-ngày",
  INVALID_DATE_RANGE: "Ngày thuê phải từ hôm nay trở đi và ngày kết thúc phải sau ngày bắt đầu",
  RENTAL_PERIOD_UNAVAILABLE: "Món đồ đã có người thuê trong khoảng ngày này",
  RENTAL_PERIOD_CONFLICT: "Khoảng ngày này trùng với một giao dịch thuê khác",
  RENTAL_REQUEST_CONFLICT: "Bạn đã có một yêu cầu đang chờ duyệt trùng khoảng ngày này",
  REQUEST_NOT_FOUND: "Không tìm thấy yêu cầu thuê",
  REQUEST_ALREADY_PROCESSED: "Yêu cầu này đã được xử lý",
  RENTAL_NOT_FOUND: "Không tìm thấy giao dịch thuê",
  RENTAL_NOT_COMPLETED: "Chỉ đánh giá được khi giao dịch thuê đã hoàn tất",
  REVIEW_ALREADY_EXISTS: "Bạn đã gửi đánh giá này rồi",
  INVALID_STATUS_TRANSITION: "Giao dịch không còn ở trạng thái cho phép thao tác này",
  INVALID_DECISION: "Quyết định không hợp lệ",
  NO_IMAGES: "Chưa chọn ảnh nào",
  INVALID_IMAGE: "Chỉ nhận ảnh JPG, PNG hoặc WebP",
  IMAGE_TOO_LARGE: "Mỗi ảnh tối đa 5 MB",
  IMAGE_LIMIT_EXCEEDED: "Mỗi món đồ có tối đa 8 ảnh",
  IMAGE_NOT_FOUND: "Không tìm thấy ảnh",
  REQUEST_ENTITY_TOO_LARGE: "Tổng dung lượng ảnh quá lớn",
  FORBIDDEN: "Bạn không có quyền thực hiện thao tác này",
};

export function errorText(error) {
  if (error.status === 401) return "Phiên đăng nhập đã hết hạn hoặc chưa đăng nhập";
  if (error.status === 403 && !ERROR_MESSAGES[error.code]) return ERROR_MESSAGES.FORBIDDEN;
  return ERROR_MESSAGES[error.code] || error.message;
}
