import { CategoryArt, Icon } from "../ui.jsx";

export default function AuthShell({ title, lead, children, footer }) {
  return (
    <div className="auth">
      <aside className="auth-side">
        <span aria-hidden="true" />
        <div>
          <h2>Đồ bạn cần có thể đang nằm trong tủ của người khác.</h2>
          <ul>
            <li><Icon name="search" size={20} /> Tìm đồ theo danh mục và giá thuê theo ngày</li>
            <li><Icon name="calendar" size={20} /> Chọn ngày, gửi yêu cầu, chờ chủ đồ duyệt</li>
            <li><Icon name="box" size={20} /> Có đồ ít dùng? Đăng lên để cho thuê</li>
          </ul>
        </div>
        <div className="auth-tags" aria-hidden="true">
          <CategoryArt category="Cameras" size="sm" />
          <CategoryArt category="Camping Equipment" size="sm" />
          <CategoryArt category="Gaming Equipment" size="sm" />
        </div>
      </aside>
      <section className="auth-form">
        <div className="auth-box">
          <h1>{title}</h1>
          <p className="muted">{lead}</p>
          {children}
          <p className="auth-foot">{footer}</p>
        </div>
      </section>
    </div>
  );
}
