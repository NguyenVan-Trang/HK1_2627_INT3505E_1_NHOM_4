import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, errorText, formatPrice } from "../api.js";
import { useAuth } from "../auth.jsx";
import { ItemGallery } from "../components/ItemImages.jsx";
import { ItemReviews, OwnerRating } from "../components/Reviews.jsx";
import RangeCalendar, { isBooked } from "../components/RangeCalendar.jsx";
import { CategoryArt, HeartButton, Icon, Skeleton, categoryLabel, useTitle, useToast } from "../ui.jsx";

const pad = (n) => String(n).padStart(2, "0");
const iso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const today = () => iso(new Date());
const addDays = (date, n) => {
  const d = new Date(`${date}T00:00:00`);
  d.setDate(d.getDate() + n);
  return iso(d);
};
const dayCount = (a, b) => Math.round((new Date(b) - new Date(a)) / 86400000);

export default function ItemDetailPage() {
  const { itemId } = useParams();
  const { user, token } = useAuth();
  const navigate = useNavigate();
  const [item, setItem] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [form, setForm] = useState({ startDate: "", endDate: "", message: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const [unavailable, setUnavailable] = useState([]);
  useTitle(item?.name);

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

  useEffect(() => {
    let active = true;
    api
      .getAvailability(itemId)
      .then((r) => active && setUnavailable(r.data.unavailable))
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [itemId]);

  if (loadError) {
    return (
      <div className="container narrow">
        <div className="alert alert-error">{loadError}</div>
        <Link className="btn btn-ghost" to="/">
          <Icon name="back" size={16} /> Về danh sách
        </Link>
      </div>
    );
  }
  if (!item)
    return (
      <div className="container detail">
        <Skeleton className="sk-art" />
        <Skeleton className="sk-side" />
      </div>
    );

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
      toast("Đã gửi yêu cầu thuê");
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
      toast("Đã ngừng đăng món đồ");
      navigate("/my-items", { replace: true });
    } catch (err) {
      setError(errorText(err));
    }
  }

  const rent = days * item.pricePerDay;

  function preset(n) {
    let start = form.startDate || today();
    while (isBooked(start, unavailable)) start = addDays(start, 1);
    const end = addDays(start, n);
    if (unavailable.some((r) => start <= r.endDate && r.startDate <= end)) {
      setError("Khoảng ngày này có ngày đã có người thuê. Hãy chọn ngày khác trên lịch.");
      return;
    }
    setError("");
    setForm({ ...form, startDate: start, endDate: end });
  }

  return (
    <div className="container">
      <Link to="/" className="back">
        <Icon name="back" size={16} /> Khám phá
      </Link>
      <div className="detail">
        <div className="detail-main">
          {item.images?.length ? (
            <ItemGallery key={item.itemId} item={item} />
          ) : (
            <CategoryArt category={item.category} size="lg" />
          )}
          <div className="detail-head">
            <div className="head-row">
              <span className="tag-cat">{categoryLabel(item.category)}</span>
              <HeartButton itemId={item.itemId} className="heart-inline" />
            </div>
            <h1>{item.name}</h1>
            <p className="detail-desc">{item.description || "Chủ đồ chưa thêm mô tả."}</p>
          </div>
          <dl className="facts">
            <div>
              <dt>Giá thuê</dt>
              <dd>{formatPrice(item.pricePerDay)} mỗi ngày</dd>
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
                <OwnerRating ownerId={item.ownerId} />{" "}
                <Link to={`/users/${item.ownerId}`}>Xem hồ sơ</Link>
              </dd>
            </div>
          </dl>
          <div className="assure">
            <div>
              <Icon name="shield" size={22} />
              <span>Chỉ chủ đồ mới duyệt được yêu cầu thuê của bạn.</span>
            </div>
            <div>
              <Icon name="calendar" size={22} />
              <span>Hệ thống chặn thuê trùng ngày với giao dịch đã xác nhận.</span>
            </div>
          </div>
          <ItemReviews key={item.itemId} itemId={item.itemId} />
        </div>

        <aside className="book">
          {isOwner ? (
            <div className="book-card">
              <h2>Đây là đồ của bạn</h2>
              <p className="muted">Bạn không thể tự thuê món đồ của mình.</p>
              {error && <div className="alert alert-error">{error}</div>}
              <Link className="btn btn-primary btn-block" to={`/items/${item.itemId}/edit`}>
                <Icon name="edit" size={18} /> Chỉnh sửa
              </Link>
              <button className="btn btn-danger btn-block" onClick={deactivate}>
                <Icon name="trash" size={18} /> Ngừng đăng
              </button>
            </div>
          ) : !user ? (
            <div className="book-card">
              <div className="book-price">
                <strong>{formatPrice(item.pricePerDay)}</strong> <span>/ ngày</span>
              </div>
              <p className="muted">Đăng nhập để chọn ngày và gửi yêu cầu thuê.</p>
              <Link className="btn btn-primary btn-block" to="/login" state={{ from: `/items/${item.itemId}` }}>
                Đăng nhập để thuê
              </Link>
              <Link className="btn btn-ghost btn-block" to="/register">
                Tạo tài khoản
              </Link>
            </div>
          ) : (
            <form className="book-card" onSubmit={submit}>
              <div className="book-price">
                <strong>{formatPrice(item.pricePerDay)}</strong> <span>/ ngày</span>
              </div>
              <RangeCalendar
                unavailable={unavailable}
                start={form.startDate}
                end={form.endDate}
                onChange={(startDate, endDate) => {
                  setError("");
                  setForm({ ...form, startDate, endDate });
                }}
              />
              <div className="picked" aria-live="polite">
                <span>
                  <small>Nhận đồ</small>
                  <b>{form.startDate ? new Date(form.startDate).toLocaleDateString("vi-VN") : "Chọn ngày"}</b>
                </span>
                <Icon name="arrow" size={16} />
                <span>
                  <small>Trả đồ</small>
                  <b>{form.endDate ? new Date(form.endDate).toLocaleDateString("vi-VN") : "Chọn ngày"}</b>
                </span>
              </div>
              <div className="presets">
                {[1, 3, 7].map((n) => (
                  <button type="button" key={n} onClick={() => preset(n)}>
                    {n} ngày
                  </button>
                ))}
              </div>
              <label>
                Lời nhắn cho chủ đồ
                <textarea rows={3} maxLength={500} placeholder="Ví dụ: mình cần dùng cho chuyến đi Đà Lạt" value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} />
              </label>
              {days > 0 && (
                <div className="breakdown">
                  <div>
                    <span>
                      {formatPrice(item.pricePerDay)} × {days} ngày
                    </span>
                    <b>{formatPrice(rent)}</b>
                  </div>
                  <div>
                    <span>Tiền cọc chủ đồ yêu cầu</span>
                    <b>{formatPrice(item.deposit)}</b>
                  </div>
                  <div className="total">
                    <span>Dự kiến khi nhận đồ</span>
                    <b>{formatPrice(rent + item.deposit)}</b>
                  </div>
                </div>
              )}
              {error && <div className="alert alert-error">{error}</div>}
              <button className="btn btn-primary btn-block" disabled={busy || !form.startDate || !form.endDate}>
                {busy ? "Đang gửi..." : "Gửi yêu cầu thuê"}
              </button>
              <p className="muted small">Bạn chưa bị tính tiền. Chủ đồ sẽ duyệt hoặc từ chối yêu cầu.</p>
            </form>
          )}
        </aside>
      </div>
    </div>
  );
}
