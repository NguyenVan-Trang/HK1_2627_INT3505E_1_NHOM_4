export const STATUS_LABEL = {
  PENDING: "Chờ duyệt",
  APPROVED: "Đã duyệt",
  REJECTED: "Bị từ chối",
  CONFIRMED: "Đã xác nhận",
  ACTIVE: "Đang thuê",
  COMPLETED: "Hoàn tất",
  CANCELLED: "Đã hủy",
};

export default function Status({ value }) {
  return (
    <span className={`status status-${value.toLowerCase()}`}>
      {STATUS_LABEL[value] || value}
    </span>
  );
}
