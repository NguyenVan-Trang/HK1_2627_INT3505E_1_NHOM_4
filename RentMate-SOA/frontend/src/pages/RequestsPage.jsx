import { useState } from "react";
import { useLocation } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import MyRentals from "../components/MyRentals.jsx";
import RequestList from "../components/RequestList.jsx";

export default function RequestsPage() {
  const { user, token } = useAuth();
  const location = useLocation();
  const created = location.state?.created;
  // Bumped after the owner approves or rejects, so other lists reload.
  const [decisions, setDecisions] = useState(0);

  return (
    <div className="stack">
      <h1>Yêu cầu thuê</h1>

      {created && (
        <div className="alert alert-ok">
          Đã gửi yêu cầu thuê. Chủ đồ sẽ thấy yêu cầu này và duyệt hoặc từ chối.
        </div>
      )}

      <RequestList
        title="Yêu cầu gửi tới tôi"
        role="owner"
        token={token}
        defaultStatus="PENDING"
        emptyText="Không có yêu cầu nào cho đồ của bạn."
        onDecided={() => setDecisions((n) => n + 1)}
      />

      <RequestList
        title="Yêu cầu tôi đã gửi"
        role="renter"
        token={token}
        emptyText="Bạn chưa gửi yêu cầu thuê nào."
        highlightId={created}
      />

      <MyRentals user={user} token={token} refreshKey={decisions} />
    </div>
  );
}
