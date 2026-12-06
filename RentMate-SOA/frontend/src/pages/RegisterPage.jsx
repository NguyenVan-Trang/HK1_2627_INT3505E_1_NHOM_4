import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import { errorText } from "../api.js";

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    fullName: "",
    email: "",
    phone: "",
    password: "",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function update(field) {
    return (event) => setForm({ ...form, [field]: event.target.value });
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    const payload = { ...form };
    if (!payload.phone.trim()) delete payload.phone;
    try {
      await register(payload);
      navigate("/", { replace: true });
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-card">
      <h1>Tạo tài khoản</h1>
      <p className="muted">Một tài khoản vừa thuê được đồ, vừa đăng được đồ cho thuê.</p>
      <form onSubmit={submit} className="form">
        <label>
          Họ và tên
          <input value={form.fullName} onChange={update("fullName")} required autoFocus />
        </label>
        <label>
          Email
          <input type="email" value={form.email} onChange={update("email")} required />
        </label>
        <label>
          Số điện thoại (không bắt buộc)
          <input value={form.phone} onChange={update("phone")} />
        </label>
        <label>
          Mật khẩu (ít nhất 8 ký tự)
          <input
            type="password"
            value={form.password}
            onChange={update("password")}
            minLength={8}
            required
          />
        </label>
        {error && <div className="alert alert-error">{error}</div>}
        <button className="btn btn-primary" disabled={busy}>
          {busy ? "Đang tạo..." : "Đăng ký"}
        </button>
      </form>
      <p className="muted">
        Đã có tài khoản? <Link to="/login">Đăng nhập</Link>
      </p>
    </div>
  );
}
