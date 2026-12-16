import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import { errorText } from "../api.js";
import { useTitle, useToast } from "../ui.jsx";
import AuthShell from "./AuthShell.jsx";

export default function RegisterPage() {
  useTitle("Tạo tài khoản");
  const { register } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const [form, setForm] = useState({ fullName: "", email: "", phone: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    const payload = { ...form };
    if (!payload.phone.trim()) delete payload.phone;
    try {
      await register(payload);
      toast("Đã tạo tài khoản");
      navigate("/", { replace: true });
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell
      title="Tạo tài khoản"
      lead="Miễn phí. Bạn có thể vừa thuê đồ vừa cho thuê đồ."
      footer={<>Đã có tài khoản? <Link to="/login">Đăng nhập</Link></>}
    >
      <form onSubmit={submit} className="form">
        <label>
          Họ và tên
          <input value={form.fullName} onChange={update("fullName")} autoComplete="name" required autoFocus />
        </label>
        <label>
          Email
          <input type="email" value={form.email} onChange={update("email")} autoComplete="email" required />
        </label>
        <label>
          Số điện thoại <span className="opt">không bắt buộc</span>
          <input value={form.phone} onChange={update("phone")} autoComplete="tel" />
        </label>
        <label>
          Mật khẩu
          <input type="password" value={form.password} onChange={update("password")} minLength={8} autoComplete="new-password" required />
          <span className="hint">Tối thiểu 8 ký tự</span>
        </label>
        {error && <div className="alert alert-error">{error}</div>}
        <button className="btn btn-primary btn-block" disabled={busy}>
          {busy ? "Đang tạo..." : "Tạo tài khoản"}
        </button>
      </form>
    </AuthShell>
  );
}
