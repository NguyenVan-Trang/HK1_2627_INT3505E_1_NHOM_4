import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { Empty, Skeleton, useFavorites, useTitle } from "../ui.jsx";
import { ItemCard } from "./ItemsPage.jsx";

export default function FavoritesPage() {
  useTitle("Yêu thích");
  const { ids } = useFavorites();
  const [items, setItems] = useState(null);

  useEffect(() => {
    let active = true;
    Promise.all(ids.map((id) => api.getItem(id).then((r) => r.data).catch(() => null))).then((list) => {
      if (active) setItems(list.filter(Boolean));
    });
    return () => {
      active = false;
    };
  }, [ids.join(",")]);

  return (
    <div className="container">
      <div className="page-head">
        <div>
          <h1>Yêu thích</h1>
          <p className="muted">Các món bạn đã lưu trên trình duyệt này. Món đã ngừng đăng sẽ tự ẩn.</p>
        </div>
      </div>
      {items === null ? (
        <div className="grid">
          <Skeleton className="sk-card" />
          <Skeleton className="sk-card" />
        </div>
      ) : items.length === 0 ? (
        <Empty icon="heart" title="Chưa có món yêu thích" action={<Link className="btn btn-primary" to="/">Khám phá đồ</Link>}>
          Bấm biểu tượng trái tim trên thẻ món đồ để lưu lại xem sau.
        </Empty>
      ) : (
        <div className="grid">
          {items.map((item) => (
            <ItemCard key={item.itemId} item={item} />
          ))}
        </div>
      )}
    </div>
  );
}
