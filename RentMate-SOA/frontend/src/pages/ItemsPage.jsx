import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, CATEGORIES, errorText, formatPrice } from "../api.js";
import { ItemCover } from "../components/ItemImages.jsx";

const SORTS = {
  "": { label: "Mặc định" },
  "pricePerDay:asc": { label: "Giá tăng dần" },
  "pricePerDay:desc": { label: "Giá giảm dần" },
  "createdAt:desc": { label: "Mới nhất" },
};

export default function ItemsPage() {
  const [params, setParams] = useSearchParams();
  const q = params.get("q") || "";
  const category = params.get("category") || "";
  const sort = params.get("sort") || "";
  const page = Number(params.get("page") || "1");

  const [search, setSearch] = useState(q);
  const [state, setState] = useState({ loading: true, items: [], meta: null, error: "" });

  useEffect(() => {
    setSearch(q);
  }, [q]);

  useEffect(() => {
    let active = true;
    const query = { page: String(page), limit: "12" };
    if (q) query.q = q;
    if (category) query.category = category;
    if (sort) {
      const [sortBy, order] = sort.split(":");
      query.sortBy = sortBy;
      query.order = order;
    }
    setState((s) => ({ ...s, loading: true, error: "" }));
    api
      .listItems(query)
      .then((result) => {
        if (active) setState({ loading: false, items: result.data, meta: result.meta, error: "" });
      })
      .catch((err) => {
        if (active) setState({ loading: false, items: [], meta: null, error: errorText(err) });
      });
    return () => {
      active = false;
    };
  }, [q, category, sort, page]);

  function change(next) {
    const merged = { q, category, sort, page: "1", ...next };
    const clean = {};
    for (const [key, value] of Object.entries(merged)) {
      if (value && !(key === "page" && value === "1")) clean[key] = value;
    }
    setParams(clean);
  }

  function submitSearch(event) {
    event.preventDefault();
    change({ q: search.trim() });
  }

  const totalPages = state.meta ? Math.max(1, Math.ceil(state.meta.total / state.meta.limit)) : 1;

  return (
    <>
      <section className="hero">
        <h1>Thuê đồ cần dùng, không phải mua mới</h1>
        <p>Máy ảnh, flycam, đồ cắm trại và hơn thế nữa, từ những người ở gần bạn.</p>
        <form className="searchbar" onSubmit={submitSearch}>
          <input
            placeholder="Tìm theo tên, ví dụ: Sony, GoPro"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <button className="btn btn-accent">Tìm kiếm</button>
        </form>
      </section>

      <div className="filters">
        <label>
          Danh mục
          <select value={category} onChange={(e) => change({ category: e.target.value })}>
            <option value="">Tất cả</option>
            {CATEGORIES.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Sắp xếp
          <select value={sort} onChange={(e) => change({ sort: e.target.value })}>
            {Object.entries(SORTS).map(([value, { label }]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        {state.meta && (
          <span className="muted result-count">{state.meta.total} món đồ</span>
        )}
      </div>

      {state.error && <div className="alert alert-error">{state.error}</div>}
      {state.loading && <p className="muted">Đang tải...</p>}
      {!state.loading && !state.error && state.items.length === 0 && (
        <div className="empty">Không tìm thấy món đồ phù hợp.</div>
      )}

      <div className="grid">
        {state.items.map((item) => (
          <Link key={item.itemId} to={`/items/${item.itemId}`} className="card">
            <ItemCover item={item} />
            <span className="chip">{item.category}</span>
            <h3>{item.name}</h3>
            <p className="card-desc">{item.description || "Chưa có mô tả"}</p>
            <div className="card-foot">
              <strong>{formatPrice(item.pricePerDay)}</strong>
              <span className="muted">/ngày</span>
            </div>
            <span className="muted small">Cọc {formatPrice(item.deposit)}</span>
          </Link>
        ))}
      </div>

      {state.meta && totalPages > 1 && (
        <div className="pager">
          <button
            className="btn btn-ghost"
            disabled={page <= 1}
            onClick={() => change({ page: String(page - 1) })}
          >
            Trước
          </button>
          <span>
            Trang {page} / {totalPages}
          </span>
          <button
            className="btn btn-ghost"
            disabled={page >= totalPages}
            onClick={() => change({ page: String(page + 1) })}
          >
            Sau
          </button>
        </div>
      )}
    </>
  );
}
