import { useState } from "react";
import { useLocation } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import MyRentals from "../components/MyRentals.jsx";
import RequestList from "../components/RequestList.jsx";
import { Icon, useTitle } from "../ui.jsx";

const TABS = [
  ["owner", "Gửi tới tôi", "inbox"],
  ["renter", "Tôi đã gửi", "arrow"],
  ["rentals", "Giao dịch thuê", "check"],
];

export default function RequestsPage() {
  useTitle("Yêu cầu thuê");
  const { user, token } = useAuth();
  const location = useLocation();
  const created = location.state?.created;
  const [tab, setTab] = useState(created ? "renter" : "owner");
  const [decisions, setDecisions] = useState(0);

  return (
    <div className="container">
      <div className="page-head">
        <div>
          <h1>Yêu cầu thuê</h1>
          <p className="muted">Duyệt yêu cầu gửi tới bạn, theo dõi yêu cầu bạn đã gửi và quản lý giao dịch thuê.</p>
        </div>
      </div>

      {created && (
        <div className="alert alert-ok">
          <Icon name="check" size={18} />
          <span>Đã gửi yêu cầu thuê. Chủ đồ sẽ thấy yêu cầu này và duyệt hoặc từ chối.</span>
        </div>
      )}

      <div className="tabs" role="tablist">
        {TABS.map(([key, label, icon]) => (
          <button key={key} role="tab" aria-selected={tab === key} className={tab === key ? "on" : ""} onClick={() => setTab(key)}>
            <Icon name={icon} size={18} />
            {label}
          </button>
        ))}
      </div>

      {tab === "owner" && (
        <RequestList
          title="Yêu cầu gửi tới tôi"
          role="owner"
          token={token}
          defaultStatus="PENDING"
          emptyText="Chưa có yêu cầu nào cho đồ của bạn."
          onDecided={() => setDecisions((n) => n + 1)}
        />
      )}
      {tab === "renter" && (
        <RequestList
          title="Yêu cầu tôi đã gửi"
          role="renter"
          token={token}
          emptyText="Bạn chưa gửi yêu cầu thuê nào."
          highlightId={created}
        />
      )}
      {tab === "rentals" && <MyRentals user={user} token={token} refreshKey={decisions} />}
    </div>
  );
}
