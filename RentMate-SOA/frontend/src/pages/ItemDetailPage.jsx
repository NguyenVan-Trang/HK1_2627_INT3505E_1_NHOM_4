import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, errorText, formatPrice } from "../api.js";
import { useAuth } from "../auth.jsx";
import { ItemReviews, OwnerRating } from "../components/Reviews.jsx";
import { saveRequest } from "../requestStore.js";

function today() {
  return new Date().toISOString().slice(0, 10);
}

function dayCount(start, end) {
  const ms = new Date(end) - new Date(start);
  return Math.round(ms / 86400000);
}

export default function ItemDetailPage() {
  const { itemId } = useParams();
  const { user, token } = useAuth();
  const navigate = useNavigate();
  const [item, setItem] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [form, setForm] = useState({ startDate: "", endDate: "", message: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    api
      .getItem(itemId)
      .then((result) => active && setItem(result.data))
      .catch((err) => active && setLoadError(errorText(err)));
    return () => {
      active = false;
    };
  }, [itemId]);

  if (loadError) {
    return (
      <div className="panel">
        <div className="alert alert-error">{loadError}</div>
        <Link to="/">Quay lại danh sách</Link>
      </div>
    );
  }
  if (!item) return <p className="muted">Đang tải...</p>;

  const isOwner = user && user.userId === item.ownerId;
  const days =
    form.startDate && form.endDate ? dayCount(form.startDate, form.endDate) : 0;

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const payload = {
        itemId: item.itemId,
        startDate: form.startDate,
        endDate: form.endDate,
      };
      if (form.message.trim()) payload.message = form.message.trim();
      const result = await api.createRequest(payload, token);
      saveRequest({
        userId: user.userId,
        requestId: result.data.requestId,
        itemId: item.itemId,
        itemName: item.name,
        startDate: result.data.startDate,
        endDate: result.data.endDate,
        status: result.data.status,
        createdAt: new Date().toISOString(),
      });
      navigate("/requests", { state: { created: result.data.requestId } });
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  async function deactivate() {
    if (!window.confirm("Ngừng đăng món đồ này?")) return;
    setError("");
    try {
      await api.deactivateItem(item.itemId, token);
      navigate("/", { replace: true });
    } catch (err) {
      setError(errorText(err));
    }
  }

  return (
    <div className="detail">
      <div className="stack">
        <div className="panel detail-main">
          <Link to="/" className="back">
            ← Danh sách
          </Link>
          <span className="chip">{item.category}</span>
          <h1>{item.name}</h1>
          <p className="detail-desc">{item.description || "Chưa có mô tả."}</p>
          <dl className="facts">
            <div>
              <dt>Giá thuê</dt>
              <dd>{formatPrice(item.pricePerDay)} / ngày</dd>
            </div>
            <div>
              <dt>Tiền cọc</dt>
              <dd>{formatPrice(item.deposit)}</dd>
            </div>
            <div>
              <dt>Đăng ngày</dt>
              <dd>{new Date(item.createdAt).toLocaleDateString("vi-VN")}</dd>
            </div>
            <div>
              <dt>Đánh giá chủ đồ</dt>
              <dd>
                <OwnerRating ownerId={item.ownerId} />
              </dd>
            </div>
          </dl>
        </div>
        <ItemReviews key={item.itemId} itemId={item.itemId} />
      </div>

      <aside className="panel detail-side">
        {isOwner ? (
          <>
            <h2>Đồ của bạn</h2>
            <p className="muted">Bạn là chủ món đồ này nên không thể tự thuê.</p>
            {error && <div className="alert alert-error">{error}</div>}
            <Link className="btn btn-primary" to={`/items/${item.itemId}/edit`}>
              Chỉnh sửa
            </Link>
            <button className="btn btn-danger" onClick={deactivate}>
              Ngừng đăng
            </button>
          </>
        ) : !user ? (
          <>
            <h2>Thuê món đồ này</h2>
            <p className="muted">Đăng nhập để gửi yêu cầu thuê.</p>
            <Link
              className="btn btn-primary"
              to="/login"
              state={{ from: `/items/${item.itemId}` }}
            >
              Đăng nhập
            </Link>
          </>
        ) : (
          <form className="form" onSubmit={submit}>
            <h2>Gửi yêu cầu thuê</h2>
            <label>
              Ngày bắt đầu
              <input
                type="date"
                min={today()}
                value={form.startDate}
                onChange={(e) => setForm({ ...form, startDate: e.target.value })}
                required
              />
            </label>
            <label>
              Ngày kết thúc
              <input
                type="date"
                min={form.startDate || today()}
                value={form.endDate}
                onChange={(e) => setForm({ ...form, endDate: e.target.value })}
                required
              />
            </label>
            <label>
              Lời nhắn cho chủ đồ
              <textarea
                rows={3}
                value={form.message}
                onChange={(e) => setForm({ ...form, message: e.target.value })}
              />
            </label>
            {days > 0 && (
              <div className="summary">
                <span>
                  {days} ngày × {formatPrice(item.pricePerDay)}
                </span>
                <strong>{formatPrice(days * item.pricePerDay)}</strong>
              </div>
            )}
            {error && <div className="alert alert-error">{error}</div>}
            <button className="btn btn-primary" disabled={busy}>
              {busy ? "Đang gửi..." : "Gửi yêu cầu"}
            </button>
            <p className="muted small">
              Chủ đồ sẽ duyệt hoặc từ chối. Ngày kết thúc phải sau ngày bắt đầu.
            </p>
          </form>
        )}
      </aside>
    </div>
  );
}
