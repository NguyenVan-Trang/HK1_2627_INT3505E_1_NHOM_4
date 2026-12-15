import { useEffect, useState } from "react";
import { api, errorText } from "../api.js";

const PAGE_SIZE = 5;
const MAX_COMMENT = 1000;

export function Stars({ value }) {
  const full = Math.round(value);
  return (
    <span className="stars" role="img" aria-label={`${value} trên 5 sao`}>
      {"★".repeat(full)}
      <span className="stars-empty">{"★".repeat(5 - full)}</span>
    </span>
  );
}

function formatAverage(value) {
  return value.toLocaleString("vi-VN", { maximumFractionDigits: 1 });
}

export function OwnerRating({ ownerId }) {
  const [meta, setMeta] = useState(null);

  useEffect(() => {
    let active = true;
    setMeta(null);
    api
      .listUserReviews(ownerId, { page: 1, limit: 1 })
      .then((result) => active && setMeta(result.meta))
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [ownerId]);

  if (!meta) return "—";
  if (meta.total === 0) return "Chưa có đánh giá";
  return `${formatAverage(meta.averageRating)}/5 (${meta.total} đánh giá)`;
}

export function ItemReviews({ itemId }) {
  const [reviews, setReviews] = useState([]);
  const [meta, setMeta] = useState(null);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);

  useEffect(() => {
    let active = true;
    setError("");
    api
      .listItemReviews(itemId, { page, limit: PAGE_SIZE })
      .then((result) => {
        if (!active) return;
        setReviews(result.data);
        setMeta(result.meta);
      })
      .catch((err) => active && setError(errorText(err)));
    return () => {
      active = false;
    };
  }, [itemId, page]);

  const pages = meta ? Math.ceil(meta.total / PAGE_SIZE) : 0;

  return (
    <section className="panel">
      <h2>Đánh giá</h2>
      {error && <div className="alert alert-error">{error}</div>}
      {!meta && !error && <p className="muted">Đang tải...</p>}
      {meta && meta.total === 0 && (
        <p className="muted">Món đồ này chưa có đánh giá nào.</p>
      )}
      {meta && meta.total > 0 && (
        <>
          <p className="rating-summary">
            <strong>{formatAverage(meta.averageRating)}</strong>
            <Stars value={meta.averageRating} />
            <span className="muted small">{meta.total} đánh giá</span>
          </p>
          <ul className="list">
            {reviews.map((review) => (
              <li key={review.reviewId}>
                <div>
                  <strong>{review.reviewerName}</strong>{" "}
                  <span className="muted small">
                    {new Date(review.createdAt).toLocaleDateString("vi-VN")}
                  </span>
                  {review.comment && (
                    <p className="review-comment">{review.comment}</p>
                  )}
                </div>
                <Stars value={review.rating} />
              </li>
            ))}
          </ul>
          {pages > 1 && (
            <div className="review-pages">
              <button
                className="btn btn-ghost"
                disabled={page <= 1}
                onClick={() => setPage(page - 1)}
              >
                Trước
              </button>
              <span className="muted small">
                Trang {page}/{pages}
              </span>
              <button
                className="btn btn-ghost"
                disabled={page >= pages}
                onClick={() => setPage(page + 1)}
              >
                Sau
              </button>
            </div>
          )}
        </>
      )}
    </section>
  );
}

export function ReviewForm({ rentalId, reviewType, token, onDone, onCancel }) {
  const [rating, setRating] = useState(0);
  const [comment, setComment] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await api.createReview(
        rentalId,
        { reviewType, rating, comment: comment.trim() },
        token
      );
      onDone();
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  return (
    <form className="form review-form" onSubmit={submit}>
      <fieldset className="star-input">
        <legend>
          {reviewType === "ITEM" ? "Chấm điểm món đồ" : "Chấm điểm chủ đồ"}
        </legend>
        {[1, 2, 3, 4, 5].map((value) => (
          <button
            key={value}
            type="button"
            className={value <= rating ? "star on" : "star"}
            aria-label={`${value} sao`}
            aria-pressed={value === rating}
            onClick={() => setRating(value)}
          >
            ★
          </button>
        ))}
      </fieldset>
      <label>
        Nhận xét (không bắt buộc)
        <textarea
          rows={3}
          maxLength={MAX_COMMENT}
          value={comment}
          onChange={(e) => setComment(e.target.value)}
        />
      </label>
      {error && <div className="alert alert-error">{error}</div>}
      <div className="actions">
        <button className="btn btn-primary" disabled={rating === 0 || busy}>
          {busy ? "Đang gửi..." : "Gửi đánh giá"}
        </button>
        <button type="button" className="btn btn-ghost" onClick={onCancel}>
          Đóng
        </button>
      </div>
    </form>
  );
}
