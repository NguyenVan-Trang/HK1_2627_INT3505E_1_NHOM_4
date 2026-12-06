import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, CATEGORIES, errorText } from "../api.js";
import { useAuth } from "../auth.jsx";

const EMPTY = {
  name: "",
  description: "",
  category: CATEGORIES[0],
  pricePerDay: "",
  deposit: "0",
  status: "ACTIVE",
};

export default function ItemFormPage() {
  const { itemId } = useParams();
  const editing = Boolean(itemId);
  const { token, user } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState(EMPTY);
  const [loading, setLoading] = useState(editing);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!editing) return;
    let active = true;
    api
      .getItem(itemId)
      .then((result) => {
        if (!active) return;
        const item = result.data;
        if (item.ownerId !== user.userId) {
          setError("Chỉ chủ món đồ mới được chỉnh sửa");
        }
        setForm({
          name: item.name,
          description: item.description,
          category: item.category,
          pricePerDay: String(item.pricePerDay),
          deposit: String(item.deposit),
          status: item.status,
        });
        setLoading(false);
      })
      .catch((err) => {
        if (!active) return;
        setError(errorText(err));
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [editing, itemId, user.userId]);

  function update(field) {
    return (event) => setForm({ ...form, [field]: event.target.value });
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    const payload = {
      name: form.name.trim(),
      description: form.description.trim(),
      category: form.category,
      pricePerDay: Number(form.pricePerDay),
      deposit: Number(form.deposit || 0),
    };
    try {
      let result;
      if (editing) {
        payload.status = form.status;
        result = await api.updateItem(itemId, payload, token);
      } else {
        result = await api.createItem(payload, token);
      }
      navigate(`/items/${result.data.itemId}`, { replace: true });
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p className="muted">Đang tải...</p>;

  return (
    <div className="auth-card wide">
      <Link to={editing ? `/items/${itemId}` : "/"} className="back">
        ← Quay lại
      </Link>
      <h1>{editing ? "Chỉnh sửa món đồ" : "Đăng đồ cho thuê"}</h1>
      <form className="form" onSubmit={submit}>
        <label>
          Tên món đồ
          <input value={form.name} onChange={update("name")} required />
        </label>
        <label>
          Mô tả
          <textarea rows={4} value={form.description} onChange={update("description")} />
        </label>
        <label>
          Danh mục
          <select value={form.category} onChange={update("category")}>
            {CATEGORIES.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <div className="row">
          <label>
            Giá thuê mỗi ngày (₫)
            <input
              type="number"
              min="0"
              step="1000"
              value={form.pricePerDay}
              onChange={update("pricePerDay")}
              required
            />
          </label>
          <label>
            Tiền cọc (₫)
            <input
              type="number"
              min="0"
              step="1000"
              value={form.deposit}
              onChange={update("deposit")}
            />
          </label>
        </div>
        {editing && (
          <label>
            Trạng thái
            <select value={form.status} onChange={update("status")}>
              <option value="ACTIVE">Đang cho thuê</option>
              <option value="INACTIVE">Ngừng đăng</option>
            </select>
          </label>
        )}
        {error && <div className="alert alert-error">{error}</div>}
        <button className="btn btn-primary" disabled={busy}>
          {busy ? "Đang lưu..." : editing ? "Lưu thay đổi" : "Đăng đồ"}
        </button>
      </form>
    </div>
  );
}
