import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, errorText } from "../api.js";
import { useAuth } from "../auth.jsx";
import { Stars } from "../components/Reviews.jsx";
import { Empty, Icon, Skeleton, useTitle } from "../ui.jsx";
import { ItemCard } from "./ItemsPage.jsx";

export default function OwnerProfilePage() {
  const { userId } = useParams();
  const { user } = useAuth();
  const [state, setState] = useState({ loading: true, items: [], reviews: [], meta: null, error: "" });
  const isMe = user?.userId === userId;
  useTitle(isMe ? "Hồ sơ của tôi" : "Hồ sơ chủ đồ");

  useEffect(() => {
    let active = true;
    setState((s) => ({ ...s, loading: true }));
    (async () => {
      try {
        const reviews = await api.listUserReviews(userId, { page: 1, limit: 10 });
        const items = [];
        for (let page = 1; page <= 10; page += 1) {
          const r = await api.listItems({ page: String(page), limit: "100" });
          items.push(...r.data.filter((i) => i.ownerId === userId));
          if (page * r.meta.limit >= r.meta.total) break;
        }
        if (active) setState({ loading: false, items, reviews: reviews.data, meta: reviews.meta, error: "" });
      } catch (e) {
        if (active) setState({ loading: false, items: [], reviews: [], meta: null, error: errorText(e) });
      }
    })();
    return () => {
      active = false;
    };
  }, [userId]);

  const { meta } = state;
  return (
    <div className="container">
      <Link to="/" className="back">
        <Icon name="back" size={16} /> Khám phá
      </Link>
      <div className="profile-head">
        <span className="avatar avatar-lg">{isMe ? user.fullName.slice(0, 1).toUpperCase() : <Icon name="user" size={30} />}</span>
        <div>
          <h1>{isMe ? user.fullName : "Chủ đồ"}</h1>
          {meta && meta.total > 0 ? (
            <p className="rating-summary">
              <strong>{meta.averageRating.toLocaleString("vi-VN", { maximumFractionDigits: 1 })}</strong>
              <Stars value={meta.averageRating} />
              <span className="muted small">{meta.total} đánh giá</span>
            </p>
          ) : (
            <p className="muted">Chưa có đánh giá</p>
          )}
        </div>
      </div>

      {state.error && <div className="alert alert-error">{state.error}</div>}

      <h2 className="section-title">Đang cho thuê</h2>
      {state.loading ? (
        <div className="grid">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="sk-card" />
          ))}
        </div>
      ) : state.items.length === 0 ? (
        <Empty icon="box" title="Chưa có món nào đang cho thuê">Người này hiện không có món đồ nào được đăng.</Empty>
      ) : (
        <div className="grid">
          {state.items.map((item) => (
            <ItemCard key={item.itemId} item={item} />
          ))}
        </div>
      )}

      {state.reviews.length > 0 && (
        <>
          <h2 className="section-title">Đánh giá về chủ đồ</h2>
          <ul className="list panel">
            {state.reviews.map((r) => (
              <li key={r.reviewId}>
                <div>
                  <strong>{r.reviewerName}</strong>{" "}
                  <span className="muted small">{new Date(r.createdAt).toLocaleDateString("vi-VN")}</span>
                  {r.comment && <p className="review-comment">{r.comment}</p>}
                </div>
                <Stars value={r.rating} />
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
