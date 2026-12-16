import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, CATEGORIES, errorText, formatPrice } from "../api.js";
import { CategoryArt, Empty, HeartButton, Icon, ItemArt, Skeleton, categoryLabel, useTitle } from "../ui.jsx";

const SORTS = {
  "": "Mặc định",
  "createdAt:desc": "Mới đăng",
  "pricePerDay:asc": "Giá thấp đến cao",
  "pricePerDay:desc": "Giá cao đến thấp",
};

export function ItemCard({ item }) {
  return (
    <Link to={`/items/${item.itemId}`} className="tag-card">
      <ItemArt item={item} />
      <HeartButton itemId={item.itemId} />
      <div className="tag-body">
        <span className="tag-cat">{categoryLabel(item.category)}</span>
        <h3>{item.name}</h3>
        <p>{item.description || "Chủ đồ chưa thêm mô tả."}</p>
      </div>
      <div className="tag-stub">
        <div>
          <strong>{formatPrice(item.pricePerDay)}</strong>
          <span> / ngày</span>
        </div>
        <small>Cọc {formatPrice(item.deposit)}</small>
      </div>
    </Link>
  );
}

export default function ItemsPage() {
  useTitle("");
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
      .then((r) => active && setState({ loading: false, items: r.data, meta: r.meta, error: "" }))
      .catch((e) => active && setState({ loading: false, items: [], meta: null, error: errorText(e) }));
    return () => {
      active = false;
    };
  }, [q, category, sort, page]);

  function change(next) {
    const merged = { q, category, sort, page: "1", ...next };
    const clean = {};
    for (const [k, v] of Object.entries(merged)) if (v && !(k === "page" && v === "1")) clean[k] = v;
    setParams(clean);
  }

  const totalPages = state.meta ? Math.max(1, Math.ceil(state.meta.total / state.meta.limit)) : 1;
  const filtered = q || category;

  return (
    <>
      <section className="hero">
        <div className="hero-inner">
          <div className="hero-copy">
            <h1>Cần món đồ nào, thuê của người ở gần bạn</h1>
            <p>Máy ảnh cho chuyến đi cuối tuần, laptop cho đợt deadline, xe cho một ngày. Thuê theo ngày, trả lại khi xong.</p>
            <form
              className="searchbar"
              role="search"
              onSubmit={(e) => {
                e.preventDefault();
                change({ q: search.trim() });
              }}
            >
              <Icon name="search" size={21} />
              <input
                aria-label="Tìm món đồ"
                placeholder="Tìm theo tên, ví dụ: Sony, GoPro"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <button className="btn btn-primary">Tìm đồ</button>
            </form>
          </div>
          <div className="hero-stack" aria-hidden="true">
            <div className="hero-tag t1"><CategoryArt category="Cameras" /><b>Máy ảnh</b></div>
            <div className="hero-tag t2"><CategoryArt category="Drones" /><b>Flycam</b></div>
            <div className="hero-tag t3"><CategoryArt category="Vehicles" /><b>Xe cộ</b></div>
          </div>
        </div>
      </section>

      <div className="container">
        <div className="cats" role="tablist" aria-label="Danh mục">
          <button className={`cat ${!category ? "on" : ""}`} onClick={() => change({ category: "" })}>
            <Icon name="grid" size={20} />
            Tất cả
          </button>
          {CATEGORIES.map((name) => (
            <button
              key={name}
              className={`cat ${category === name ? "on" : ""}`}
              onClick={() => change({ category: category === name ? "" : name })}
            >
              <Icon name={name} size={20} />
              {categoryLabel(name)}
            </button>
          ))}
        </div>

        <div className="toolbar">
          <h2>
            {q ? `Kết quả cho “${q}”` : category ? categoryLabel(category) : "Mới đăng gần đây"}
            {state.meta && <span className="count">{state.meta.total} món</span>}
          </h2>
          <label className="sort">
            Sắp xếp
            <select value={sort} onChange={(e) => change({ sort: e.target.value })}>
              {Object.entries(SORTS).map(([v, l]) => (
                <option key={v} value={v}>
                  {l}
                </option>
              ))}
            </select>
          </label>
        </div>

        {state.error && <div className="alert alert-error">{state.error}</div>}

        {state.loading && state.items.length === 0 ? (
          <div className="grid">
            {Array.from({ length: 8 }, (_, i) => (
              <Skeleton key={i} className="sk-card" />
            ))}
          </div>
        ) : !state.error && state.items.length === 0 ? (
          <Empty
            icon="search"
            title="Chưa có món đồ phù hợp"
            action={
              filtered && (
                <button className="btn btn-ghost" onClick={() => setParams({})}>
                  Xóa bộ lọc
                </button>
              )
            }
          >
            Thử từ khóa ngắn hơn hoặc chọn danh mục khác.
          </Empty>
        ) : (
          <div className={`grid ${state.loading ? "is-loading" : ""}`}>
            {state.items.map((item) => (
              <ItemCard key={item.itemId} item={item} />
            ))}
          </div>
        )}

        {state.meta && totalPages > 1 && (
          <nav className="pager" aria-label="Phân trang">
            <button className="btn btn-ghost btn-sm" disabled={page <= 1} onClick={() => change({ page: String(page - 1) })}>
              <Icon name="back" size={16} />
              Trước
            </button>
            <span>
              Trang {page} / {totalPages}
            </span>
            <button className="btn btn-ghost btn-sm" disabled={page >= totalPages} onClick={() => change({ page: String(page + 1) })}>
              Sau
              <Icon name="arrow" size={16} />
            </button>
          </nav>
        )}
      </div>

      <section className="how">
        <div className="container how-inner">
          <h2>Thuê đồ trong ba bước</h2>
          <ol>
            <li>
              <b>Gửi yêu cầu</b>
              <span>Chọn ngày thuê và nhắn cho chủ đồ.</span>
            </li>
            <li>
              <b>Chủ đồ duyệt</b>
              <span>Yêu cầu được duyệt thì giao dịch thuê được tạo ngay.</span>
            </li>
            <li>
              <b>Nhận và trả đồ</b>
              <span>Hai bên gặp nhau, bàn giao đồ và thỏa thuận tiền cọc.</span>
            </li>
          </ol>
        </div>
      </section>
    </>
  );
}
