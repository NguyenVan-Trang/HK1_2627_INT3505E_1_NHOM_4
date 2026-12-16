import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { api, CATEGORIES, errorText } from "../api.js";
import { useAuth } from "../auth.jsx";
import { ImagePicker } from "../components/ItemImages.jsx";
import { Icon, categoryLabel, useTitle } from "../ui.jsx";

const EMPTY = {
  name: "",
  description: "",
  category: CATEGORIES[0],
  pricePerDay: "",
  deposit: "0",
  status: "ACTIVE",
};

export default function ItemFormPage() {
  useTitle("Đăng đồ");
  const { itemId } = useParams();
  const editing = Boolean(itemId);
  const { token, user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState(EMPTY);
  const [loading, setLoading] = useState(editing);
  // Set when the item was created but its photos failed to upload.
  const [error, setError] = useState(location.state?.uploadError || "");
  const [busy, setBusy] = useState(false);
  const [images, setImages] = useState([]);
  const [pendingFiles, setPendingFiles] = useState([]);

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
        setImages(item.images || []);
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
    let savedId = editing ? itemId : null;
    try {
      if (editing) {
        payload.status = form.status;
        await api.updateItem(itemId, payload, token);
      } else {
        savedId = (await api.createItem(payload, token)).data.itemId;
      }
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
      return;
    }

    if (pendingFiles.length) {
      try {
        await api.uploadItemImages(savedId, pendingFiles, token);
      } catch (err) {
        const message = `Đã lưu món đồ nhưng chưa tải được ảnh: ${errorText(err)}`;
        setBusy(false);
        setError(message);
        if (!editing) {
          // The item exists now: continue on its edit page to retry the photos.
          // The router may keep this component mounted, so the message is set
          // above as well as passed in the navigation state.
          navigate(`/items/${savedId}/edit`, {
            replace: true,
            state: { uploadError: message },
          });
        }
        return;
      }
    }
    navigate(`/items/${savedId}`, { replace: true });
  }

  async function deleteImage(image) {
    if (!window.confirm("Xóa ảnh này?")) return;
    setError("");
    try {
      await api.deleteItemImage(itemId, image.imageId, token);
      setImages((current) => current.filter((i) => i.imageId !== image.imageId));
    } catch (err) {
      setError(errorText(err));
    }
  }

  if (loading)
    return (
      <div className="container narrow">
        <div className="skeleton sk-side" />
      </div>
    );

  return (
    <div className="container narrow">
      <Link to={editing ? `/items/${itemId}` : "/my-items"} className="back">
        <Icon name="back" size={16} /> Quay lại
      </Link>
      <div className="form-card">
      <h1>{editing ? "Chỉnh sửa món đồ" : "Đăng đồ cho thuê"}</h1>
      <p className="muted">Ảnh thật và mô tả rõ tình trạng giúp người thuê yên tâm hơn.</p>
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
                {categoryLabel(name)}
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
        <ImagePicker
          existing={images}
          onDeleteExisting={deleteImage}
          pending={pendingFiles}
          onPendingChange={setPendingFiles}
        />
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
          {busy
            ? pendingFiles.length
              ? "Đang lưu và tải ảnh..."
              : "Đang lưu..."
            : editing
              ? "Lưu thay đổi"
              : "Đăng đồ"}
        </button>
      </form>
      </div>
    </div>
  );
}
