import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, errorText } from "../api.js";
import Status from "./Status.jsx";

const PAGE_SIZE = 10;
const FILTERS = [
  ["", "Tất cả"],
  ["PENDING", "Chờ duyệt"],
  ["APPROVED", "Đã duyệt"],
  ["REJECTED", "Bị từ chối"],
];

// role "owner": requests sent to me, with approve/reject buttons.
// role "renter": requests I sent.
export default function RequestList({
  title,
  role,
  token,
  emptyText,
  defaultStatus = "",
  highlightId,
  refreshKey,
  onDecided,
}) {
  const [status, setStatus] = useState(defaultStatus);
  const [page, setPage] = useState(1);
  const [requests, setRequests] = useState(null);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busyId, setBusyId] = useState("");
  const [reloads, setReloads] = useState(0);

  useEffect(() => {
    let active = true;
    const query = { role, page, limit: PAGE_SIZE };
    if (status) query.status = status;
    api
      .listRequests(query, token)
      .then((result) => {
        if (!active) return;
        setRequests(result.data);
        setTotal(result.meta.total);
        setError("");
      })
      .catch((err) => active && setError(errorText(err)));
    return () => {
      active = false;
    };
  }, [role, status, page, token, reloads, refreshKey]);

  async function decide(request, decision) {
    setError("");
    setNotice("");
    setBusyId(request.requestId);
    try {
      await api.decideRequest(request.requestId, decision, token);
      setNotice(
        decision === "APPROVED"
          ? `Đã duyệt yêu cầu của ${request.renterName}. Giao dịch thuê đã được tạo.`
          : `Đã từ chối yêu cầu của ${request.renterName}.`
      );
      setReloads((n) => n + 1);
      onDecided?.();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusyId("");
    }
  }

  const pages = Math.ceil(total / PAGE_SIZE);
  const isOwner = role === "owner";

  return (
    <section className="panel">
      <div className="panel-head">
        <h2>{title}</h2>
        <label className="filter-inline">
          Trạng thái
          <select
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
          >
            {FILTERS.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </div>
      {error && <div className="alert alert-error">{error}</div>}
      {notice && <div className="alert alert-ok">{notice}</div>}
      {!requests && !error && <p className="muted">Đang tải...</p>}
      {requests && requests.length === 0 && <p className="muted">{emptyText}</p>}
      {requests && requests.length > 0 && (
        <ul className="list">
          {requests.map((request) => (
            <li
              key={request.requestId}
              className={request.requestId === highlightId ? "highlight" : ""}
            >
              <div className="rental-body">
                <Link to={`/items/${request.itemId}`}>
                  <strong>{request.itemName}</strong>
                </Link>
                <div className="muted small">
                  {request.startDate} → {request.endDate}
                  {isOwner && <> · Người thuê: {request.renterName}</>}
                </div>
                {request.message && (
                  <p className="review-comment">“{request.message}”</p>
                )}
                {isOwner && request.status === "PENDING" && (
                  <div className="actions">
                    <button
                      className="btn btn-primary"
                      disabled={busyId === request.requestId}
                      onClick={() => decide(request, "APPROVED")}
                    >
                      Duyệt
                    </button>
                    <button
                      className="btn btn-danger"
                      disabled={busyId === request.requestId}
                      onClick={() => decide(request, "REJECTED")}
                    >
                      Từ chối
                    </button>
                  </div>
                )}
              </div>
              <Status value={request.status} />
            </li>
          ))}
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
