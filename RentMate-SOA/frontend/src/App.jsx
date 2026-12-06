import { Link, NavLink, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./auth.jsx";
import ItemsPage from "./pages/ItemsPage.jsx";
import ItemDetailPage from "./pages/ItemDetailPage.jsx";
import ItemFormPage from "./pages/ItemFormPage.jsx";
import RequestsPage from "./pages/RequestsPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import RegisterPage from "./pages/RegisterPage.jsx";

function RequireAuth({ children }) {
  const { token } = useAuth();
  const location = useLocation();
  if (!token) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }
  return children;
}

function Header() {
  const { user, logout } = useAuth();
  return (
    <header className="header">
      <div className="header-inner">
        <Link to="/" className="brand">
          Rent<span>Mate</span>
        </Link>
        <nav className="nav">
          <NavLink to="/" end>
            Khám phá
          </NavLink>
          {user && <NavLink to="/items/new">Đăng đồ</NavLink>}
          {user && <NavLink to="/requests">Yêu cầu thuê</NavLink>}
        </nav>
        <div className="account">
          {user ? (
            <>
              <span className="account-name">{user.fullName}</span>
              <button className="btn btn-ghost" onClick={logout}>
                Đăng xuất
              </button>
            </>
          ) : (
            <>
              <Link className="btn btn-ghost" to="/login">
                Đăng nhập
              </Link>
              <Link className="btn btn-primary" to="/register">
                Đăng ký
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

export default function App() {
  return (
    <>
      <Header />
      <main className="page">
        <Routes>
          <Route path="/" element={<ItemsPage />} />
          <Route path="/items/new" element={<RequireAuth><ItemFormPage /></RequireAuth>} />
          <Route path="/items/:itemId" element={<ItemDetailPage />} />
          <Route path="/items/:itemId/edit" element={<RequireAuth><ItemFormPage /></RequireAuth>} />
          <Route path="/requests" element={<RequireAuth><RequestsPage /></RequireAuth>} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  );
}
