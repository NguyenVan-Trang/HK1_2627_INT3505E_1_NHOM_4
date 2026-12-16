import { Link, NavLink, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useEffect, useState } from "react";
import { api } from "./api.js";
import { useAuth } from "./auth.jsx";
import { Brand, Icon } from "./ui.jsx";
import ItemsPage from "./pages/ItemsPage.jsx";
import ItemDetailPage from "./pages/ItemDetailPage.jsx";
import ItemFormPage from "./pages/ItemFormPage.jsx";
import MyItemsPage from "./pages/MyItemsPage.jsx";
import OwnerProfilePage from "./pages/OwnerProfilePage.jsx";
import FavoritesPage from "./pages/FavoritesPage.jsx";
import RequestsPage from "./pages/RequestsPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import RegisterPage from "./pages/RegisterPage.jsx";

function RequireAuth({ children }) {
  const { token } = useAuth();
  const location = useLocation();
  if (!token) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return children;
}

function initials(name = "") {
  const parts = name.trim().split(/\s+/);
  return ((parts[0]?.[0] || "") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
}

function usePendingCount(token) {
  const location = useLocation();
  const [count, setCount] = useState(0);
  useEffect(() => {
    if (!token) {
      setCount(0);
      return undefined;
    }
    let active = true;
    const load = () =>
      api
        .listRequests({ role: "owner", status: "PENDING", page: 1, limit: 1 }, token)
        .then((r) => active && setCount(r.meta.total))
        .catch(() => {});
    load();
    const timer = setInterval(load, 60000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [token, location.pathname]);
  return count;
}

function Header() {
  const { user, token, logout } = useAuth();
  const pending = usePendingCount(token);
  return (
    <header className="header">
      <div className="header-inner">
        <Link to="/" className="brand" aria-label="RentMate – trang chủ">
          <Brand light />
        </Link>
        <nav className="nav" aria-label="Điều hướng chính">
          <NavLink to="/" end>
            <Icon name="grid" size={18} />
            Khám phá
          </NavLink>
          {user && (
            <NavLink to="/my-items">
              <Icon name="box" size={18} />
              Đồ của tôi
            </NavLink>
          )}
          {user && (
            <NavLink to="/requests">
              <Icon name="inbox" size={18} />
              Yêu cầu thuê
              {pending > 0 && (
                <span className="badge" aria-label={`${pending} yêu cầu đang chờ duyệt`}>
                  {pending > 99 ? "99+" : pending}
                </span>
              )}
            </NavLink>
          )}
          <NavLink to="/favorites">
            <Icon name="heart" size={18} />
            Yêu thích
          </NavLink>
        </nav>
        <div className="account">
          {user ? (
            <>
              <Link to="/items/new" className="btn btn-sun btn-sm">
                <Icon name="plus" size={16} />
                Đăng đồ
              </Link>
              <span className="avatar" title={user.fullName}>
                {initials(user.fullName)}
              </span>
              <button className="icon-btn" onClick={logout} title="Đăng xuất" aria-label="Đăng xuất">
                <Icon name="logout" size={19} />
              </button>
            </>
          ) : (
            <>
              <Link className="btn btn-dark-ghost btn-sm" to="/login">
                Đăng nhập
              </Link>
              <Link className="btn btn-sun btn-sm" to="/register">
                Tạo tài khoản
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

function Footer() {
  return (
    <footer className="footer">
      <div className="footer-inner">
        <Brand />
        <p>Nền tảng cho thuê đồ ngang hàng. Đồ dùng ít, không cần mua mới.</p>
        <p className="footer-small">Nhóm 4 · INT3505E Kiến trúc hướng dịch vụ · UET</p>
      </div>
    </footer>
  );
}

function NotFound() {
  return (
    <div className="empty empty-page">
      <h1>404</h1>
      <p>Trang này không tồn tại hoặc đã bị di chuyển.</p>
      <Link className="btn btn-primary" to="/">
        Về trang khám phá
      </Link>
    </div>
  );
}

function ScrollTop() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return null;
}

export default function App() {
  return (
    <>
      <ScrollTop />
      <a className="skip" href="#main">
        Bỏ qua điều hướng
      </a>
      <Header />
      <main id="main">
        <Routes>
          <Route path="/" element={<ItemsPage />} />
          <Route path="/items/new" element={<RequireAuth><ItemFormPage /></RequireAuth>} />
          <Route path="/items/:itemId" element={<ItemDetailPage />} />
          <Route path="/items/:itemId/edit" element={<RequireAuth><ItemFormPage /></RequireAuth>} />
          <Route path="/my-items" element={<RequireAuth><MyItemsPage /></RequireAuth>} />
          <Route path="/requests" element={<RequireAuth><RequestsPage /></RequireAuth>} />
          <Route path="/users/:userId" element={<OwnerProfilePage />} />
          <Route path="/favorites" element={<FavoritesPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
      <Footer />
    </>
  );
}
