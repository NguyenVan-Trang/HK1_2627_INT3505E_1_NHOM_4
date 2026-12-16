import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, errorText, formatPrice } from "../api.js";
import { useAuth } from "../auth.jsx";
import { ItemArt, Empty, Icon, Skeleton, categoryLabel, useTitle, useToast } from "../ui.jsx";

export default function MyItemsPage() {
  useTitle("Đồ của tôi");
  const { user, token } = useAuth();
  const toast = useToast();
  const [state, setState] = useState({ loading: true, items: [], error: "" });

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const mine = [];
        for (let page = 1; page <= 10; page += 1) {
          const r = await api.listItems({ page: String(page), limit: "100" });
          mine.push(...r.data.filter((i) => i.ownerId === user.userId));
          if (page * r.meta.limit >= r.meta.total) break;
        }
        if (active) setState({ loading: false, items: mine, error: "" });
      } catch (e) {
        if (active) setState({ loading: false, items: [], error: errorText(e) });
      }
    })();
    return () => {
      active = false;
    };
  }, [user.userId]);

  async function deactivate(item) {
    if (!window.confirm(`Ngừng đăng “${item.name}”?`)) return;
    try {
      await api.deactivateItem(item.itemId, token);
      setState((s) => ({ ...s, items: s.items.filter((i) => i.itemId !== item.itemId) }));
      toast("Đã ngừng đăng món đồ");
    } catch (e) {
      toast(errorText(e), "error");
    }
  }

  return (
    <div className="container">
      <div className="page-head">
        <div>
          <h1>Đồ của tôi</h1>
          <p className="muted">Các món bạn đang cho thuê. Món đã ngừng đăng sẽ không hiện ở đây.</p>
        </div>
        <Link className="btn btn-primary" to="/items/new">
          <Icon name="plus" size={18} /> Đăng đồ mới
        </Link>
      </div>
      {state.error && <div className="alert alert-error">{state.error}</div>}
      {state.loading ? (
        <div className="rows">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="sk-row" />
          ))}
        </div>
      ) : state.items.length === 0 && !state.error ? (
        <Empty
          icon="box"
          title="Bạn chưa đăng món đồ nào"
          action={
            <Link className="btn btn-primary" to="/items/new">
              Đăng món đầu tiên
            </Link>
          }
        >
          Đồ nằm không dùng có thể mang lại thu nhập. Đăng chỉ mất một phút.
        </Empty>
      ) : (
        <ul className="rows">
          {state.items.map((item) => (
            <li key={item.itemId} className="row-card">
              <ItemArt item={item} size="sm" />
              <div className="row-main">
                <Link to={`/items/${item.itemId}`}>
                  <h3>{item.name}</h3>
                </Link>
                <span className="muted small">
                  {categoryLabel(item.category)} · {formatPrice(item.pricePerDay)} / ngày · cọc {formatPrice(item.deposit)}
                </span>
              </div>
              <div className="row-actions">
                <Link className="btn btn-ghost btn-sm" to={`/items/${item.itemId}/edit`}>
                  <Icon name="edit" size={16} /> Sửa
                </Link>
                <button className="btn btn-danger-ghost btn-sm" onClick={() => deactivate(item)}>
                  <Icon name="trash" size={16} /> Ngừng đăng
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
