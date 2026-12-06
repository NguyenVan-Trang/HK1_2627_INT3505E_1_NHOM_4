import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { api, errorText } from "../api.js";
import { useAuth } from "../auth.jsx";
import { loadRequests, updateRequestStatus } from "../requestStore.js";

const STATUS_LABEL = {
  PENDING: "Chờ duyệt",
  APPROVED: "Đã duyệt",
  REJECTED: "Bị từ chối",
  CONFIRMED: "Đã xác nhận",
  ACTIVE: "Đang thuê",
  COMPLETED: "Hoàn tất",
  CANCELLED: "Đã hủy",
};

function Status({ value }) {
  return <span className={`status status-${value.toLowerCase()}`}>{STATUS_LABEL[value] || value}</span>;
}

function copy(text) {
  navigator.clipboard?.writeText(text);
}

export default function RequestsPage() {
  const { user, token } = useAuth();
  const location = useLocation();
  const created = location.state?.created;
  const [mine, setMine] = useState(() => loadRequests(user.userId));

  const [requestId, setRequestId] = useState("");
  const [decision, setDecision] = useState(null);
  const [decideError, setDecideError] = useState("");
  const [deciding, setDeciding] = useState(false);

  const [rentalId, setRentalId] = useState("");
  const [rental, setRental] = useState(null);
  const [rentalError, setRentalError] = useState("");

  async function decide(value) {
    setDecideError("");
    setDecision(null);
    setDeciding(true);
    try {
      const result = await api.decideRequest(requestId.trim(), value, token);
      setDecision(result.data);
      updateRequestStatus(
        result.data.request.requestId,
        result.data.request.status,
        result.data.rental?.rentalId
      );
      setMine(loadRequests(user.userId));
      if (result.data.rental) setRentalId(result.data.rental.rentalId);
    } catch (err) {
      setDecideError(errorText(err));
    } finally {
      setDeciding(false);
    }
  }

  async function lookup(event) {
    event.preventDefault();
    setRentalError("");
    setRental(null);
    try {
      const result = await api.getRental(rentalId.trim(), token);
      setRental(result.data);
    } catch (err) {
      setRentalError(errorText(err));
    }
  }

  return (
    <div className="stack">
      <h1>Yêu cầu thuê</h1>

      {created && (
        <div className="alert alert-ok">
          Đã gửi yêu cầu thuê. Gửi mã yêu cầu bên dưới cho chủ đồ để họ duyệt.
        </div>
      )}

      <section className="panel">
        <h2>Yêu cầu tôi đã gửi</h2>
        {mine.length === 0 ? (
          <p className="muted">
            Chưa có yêu cầu nào trên trình duyệt này. <Link to="/">Khám phá đồ để thuê</Link>
          </p>
        ) : (
          <ul className="list">
            {mine.map((entry) => (
              <li key={entry.requestId} className={entry.requestId === created ? "highlight" : ""}>
                <div>
                  <Link to={`/items/${entry.itemId}`}>
                    <strong>{entry.itemName}</strong>
                  </Link>
                  <div className="muted small">
                    {entry.startDate} → {entry.endDate}
                  </div>
                  <div className="mono small">
                    {entry.requestId}{" "}
                    <button className="link-btn" onClick={() => copy(entry.requestId)}>
                      Sao chép
                    </button>
                  </div>
                  {entry.rentalId && (
                    <div className="mono small">
                      Giao dịch: {entry.rentalId}{" "}
                      <button
                        className="link-btn"
                        onClick={() => {
                          setRentalId(entry.rentalId);
                          window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
                        }}
                      >
                        Tra cứu
                      </button>
                    </div>
                  )}
                </div>
                <Status value={entry.status} />
              </li>
            ))}
          </ul>
        )}
        <p className="muted small">
          Danh sách này lưu trên trình duyệt. Trạng thái cập nhật khi bạn xử lý yêu cầu từ trang này.
        </p>
      </section>

      <section className="panel">
        <h2>Xử lý yêu cầu (dành cho chủ đồ)</h2>
        <p className="muted">Nhập mã yêu cầu mà người thuê gửi cho bạn.</p>
        <div className="inline-form">
          <input
            placeholder="Mã yêu cầu (UUID)"
            value={requestId}
            onChange={(e) => setRequestId(e.target.value)}
          />
          <button
            className="btn btn-primary"
            disabled={!requestId.trim() || deciding}
            onClick={() => decide("APPROVED")}
          >
            Duyệt
          </button>
          <button
            className="btn btn-danger"
            disabled={!requestId.trim() || deciding}
            onClick={() => decide("REJECTED")}
          >
            Từ chối
          </button>
        </div>
        {decideError && <div className="alert alert-error">{decideError}</div>}
        {decision && (
          <div className="alert alert-ok">
            <div>
              Yêu cầu <Status value={decision.request.status} />
            </div>
            {decision.rental && (
              <div className="mono small">
                Đã tạo giao dịch thuê: {decision.rental.rentalId} (
                {STATUS_LABEL[decision.rental.status]})
              </div>
            )}
          </div>
        )}
      </section>

      <section className="panel">
        <h2>Tra cứu giao dịch thuê</h2>
        <form className="inline-form" onSubmit={lookup}>
          <input
            placeholder="Mã giao dịch (UUID)"
            value={rentalId}
            onChange={(e) => setRentalId(e.target.value)}
          />
          <button className="btn btn-primary" disabled={!rentalId.trim()}>
            Tra cứu
          </button>
        </form>
        {rentalError && <div className="alert alert-error">{rentalError}</div>}
        {rental && (
          <dl className="facts">
            <div>
              <dt>Trạng thái</dt>
              <dd>
                <Status value={rental.status} />
              </dd>
            </div>
            <div>
              <dt>Thời gian</dt>
              <dd>
                {rental.startDate} → {rental.endDate}
              </dd>
            </div>
            <div>
              <dt>Món đồ</dt>
              <dd>
                <Link to={`/items/${rental.itemId}`}>Xem món đồ</Link>
              </dd>
            </div>
            <div>
              <dt>Vai trò của bạn</dt>
              <dd>{rental.ownerId === user.userId ? "Chủ đồ" : "Người thuê"}</dd>
            </div>
          </dl>
        )}
      </section>
    </div>
  );
}
