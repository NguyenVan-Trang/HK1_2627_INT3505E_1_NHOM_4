import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, errorText } from "../api.js";
import { ReviewForm } from "./Reviews.jsx";
import Status from "./Status.jsx";

const PAGE_SIZE = 10;
const REVIEW_ACTIONS = [
  { type: "ITEM", label: "Đánh giá món đồ", done: "Đã đánh giá món đồ" },
  { type: "OWNER", label: "Đánh giá chủ đồ", done: "Đã đánh giá chủ đồ" },
];

// refreshKey: change it to reload the list (e.g. after approving a request).
export default function MyRentals({ user, token, refreshKey }) {
  const [rentals, setRentals] = useState(null);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [reloads, setReloads] = useState(0);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [openForm, setOpenForm] = useState(null);
  const [completing, setCompleting] = useState("");

  useEffect(() => {
    let active = true;
    api
      .listRentals({ page, limit: PAGE_SIZE }, token)
      .then((result) => {
        if (!active) return;
        setRentals(result.data);
        setTotal(result.meta.total);
      })
      .catch((err) => active && setError(errorText(err)));
    return () => {
      active = false;
    };
  }, [token, page, reloads, refreshKey]);

  async function changeStatus(rental, status, confirmText, doneText) {
    if (!window.confirm(confirmText)) return;
    setError("");
    setNotice("");
    setCompleting(rental.rentalId);
    try {
      await api.updateRentalStatus(rental.rentalId, status, token);
      setNotice(doneText);
      setReloads((n) => n + 1);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setCompleting("");
    }
  }

  async function complete(rental) {
    if (!window.confirm("Xác nhận đã nhận lại đồ và hoàn tất giao dịch này?")) return;
    setError("");
    setNotice("");
    setCompleting(rental.rentalId);
    try {
      await api.completeRental(rental.rentalId, token);
      setNotice("Đã hoàn tất giao dịch. Người thuê có thể gửi đánh giá.");
      setReloads((n) => n + 1);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setCompleting("");
    }
  }

  function reviewDone() {
    setOpenForm(null);
    setNotice("Cảm ơn bạn đã gửi đánh giá.");
    setReloads((n) => n + 1);
  }

  const pages = Math.ceil(total / PAGE_SIZE);

  return (
    <section className="panel">
      <h2>Giao dịch thuê của tôi</h2>
      {error && <div className="alert alert-error">{error}</div>}
      {notice && <div className="alert alert-ok">{notice}</div>}
      {!rentals && !error && <p className="muted">Đang tải...</p>}
      {rentals && rentals.length === 0 && (
        <p className="muted">Bạn chưa có giao dịch thuê nào.</p>
      )}
      {rentals && rentals.length > 0 && (
        <ul className="list">
          {rentals.map((rental) => {
            const isOwner = rental.ownerId === user.userId;
            const canComplete =
              isOwner && ["CONFIRMED", "ACTIVE"].includes(rental.status);
            const canHandOver = isOwner && rental.status === "CONFIRMED";
            const canCancel = rental.status === "CONFIRMED";
            const canReview = !isOwner && rental.status === "COMPLETED";
            const formType =
              openForm?.rentalId === rental.rentalId ? openForm.type : null;
            return (
              <li key={rental.rentalId}>
                <div className="rental-body">
                  <Link to={`/items/${rental.itemId}`}>
                    <strong>{rental.itemName}</strong>
                  </Link>
                  <div className="muted small">
                    {rental.startDate} → {rental.endDate} ·{" "}
                    {isOwner ? "Bạn cho thuê" : "Bạn thuê"}
                  </div>
                  {(canComplete || canCancel) && (
                    <div className="actions">
                      {canHandOver && (
                        <button
                          className="btn btn-primary"
                          disabled={completing === rental.rentalId}
                          onClick={() =>
                            changeStatus(
                              rental,
                              "ACTIVE",
                              "Xác nhận đã bàn giao đồ cho người thuê?",
                              "Đã ghi nhận bàn giao. Giao dịch chuyển sang Đang thuê."
                            )
                          }
                        >
                          Bàn giao đồ
                        </button>
                      )}
                      {canComplete && (
                      <button
                        className="btn btn-primary"
                        disabled={completing === rental.rentalId}
                        onClick={() => complete(rental)}
                      >
                        Hoàn tất giao dịch
                      </button>
                      )}
                      {canCancel && (
                        <button
                          className="btn btn-danger"
                          disabled={completing === rental.rentalId}
                          onClick={() =>
                            changeStatus(
                              rental,
                              "CANCELLED",
                              "Hủy giao dịch này? Ngày thuê sẽ được trả lại cho người khác.",
                              "Đã hủy giao dịch."
                            )
                          }
                        >
                          Hủy giao dịch
                        </button>
                      )}
                    </div>
                  )}
                  {canReview && (
                    <div className="actions">
                      {REVIEW_ACTIONS.map(({ type, label, done }) =>
                        rental.reviewedTypes.includes(type) ? (
                          <span key={type} className="muted small">
                            ✓ {done}
                          </span>
                        ) : (
                          <button
                            key={type}
                            className="btn btn-ghost"
                            aria-expanded={formType === type}
                            onClick={() => {
                              setNotice("");
                              setOpenForm({ rentalId: rental.rentalId, type });
                            }}
                          >
                            {label}
                          </button>
                        )
                      )}
                    </div>
                  )}
                  {formType && (
                    <ReviewForm
                      key={`${rental.rentalId}-${formType}`}
                      rentalId={rental.rentalId}
                      reviewType={formType}
                      token={token}
                      onDone={reviewDone}
                      onCancel={() => setOpenForm(null)}
                    />
                  )}
                </div>
                <Status value={rental.status} />
              </li>
            );
          })}
        </ul>
      )}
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
    </section>
  );
}
