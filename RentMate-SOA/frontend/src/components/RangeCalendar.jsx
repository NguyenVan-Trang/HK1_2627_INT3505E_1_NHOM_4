import { useMemo, useState } from "react";
import { Icon } from "../ui.jsx";

const pad = (n) => String(n).padStart(2, "0");
const iso = (y, m, d) => `${y}-${pad(m + 1)}-${pad(d)}`;
const MONTHS = ["Tháng 1", "Tháng 2", "Tháng 3", "Tháng 4", "Tháng 5", "Tháng 6", "Tháng 7", "Tháng 8", "Tháng 9", "Tháng 10", "Tháng 11", "Tháng 12"];
const WEEK = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];

export function todayIso() {
  const d = new Date();
  return iso(d.getFullYear(), d.getMonth(), d.getDate());
}

// Ngày đã kín: unavailable = [{startDate, endDate}] (gồm cả hai đầu).
export function isBooked(day, unavailable) {
  return unavailable.some((r) => day >= r.startDate && day <= r.endDate);
}

function rangeHasBooked(a, b, unavailable) {
  return unavailable.some((r) => a <= r.endDate && r.startDate <= b);
}

export default function RangeCalendar({ unavailable = [], start, end, onChange }) {
  const now = new Date();
  const [cursor, setCursor] = useState({ y: now.getFullYear(), m: now.getMonth() });
  const today = todayIso();

  const cells = useMemo(() => {
    const first = new Date(cursor.y, cursor.m, 1);
    const lead = (first.getDay() + 6) % 7;
    const count = new Date(cursor.y, cursor.m + 1, 0).getDate();
    return [...Array(lead).fill(null), ...Array.from({ length: count }, (_, i) => iso(cursor.y, cursor.m, i + 1))];
  }, [cursor]);

  function move(delta) {
    const d = new Date(cursor.y, cursor.m + delta, 1);
    setCursor({ y: d.getFullYear(), m: d.getMonth() });
  }

  function pick(day) {
    if (!start || (start && end) || day < start) {
      onChange(day, "");
    } else if (day === start || rangeHasBooked(start, day, unavailable)) {
      onChange(day, "");
    } else {
      onChange(start, day);
    }
  }

  const atCurrentMonth = cursor.y === now.getFullYear() && cursor.m === now.getMonth();

  return (
    <div className="cal">
      <div className="cal-head">
        <button type="button" className="icon-btn-light" onClick={() => move(-1)} disabled={atCurrentMonth} aria-label="Tháng trước">
          <Icon name="back" size={18} />
        </button>
        <strong>
          {MONTHS[cursor.m]} {cursor.y}
        </strong>
        <button type="button" className="icon-btn-light" onClick={() => move(1)} aria-label="Tháng sau">
          <Icon name="chevron" size={18} />
        </button>
      </div>
      <div className="cal-grid cal-week">
        {WEEK.map((w) => (
          <span key={w}>{w}</span>
        ))}
      </div>
      <div className="cal-grid" role="grid">
        {cells.map((day, i) => {
          if (!day) return <span key={`e${i}`} />;
          const booked = isBooked(day, unavailable);
          const past = day < today;
          const disabled = booked || past;
          const isStart = day === start;
          const isEnd = day === end;
          const inside = start && end && day > start && day < end;
          return (
            <button
              key={day}
              type="button"
              disabled={disabled}
              onClick={() => pick(day)}
              className={`cal-day${booked ? " booked" : ""}${isStart || isEnd ? " edge" : ""}${inside ? " inside" : ""}${day === today ? " today" : ""}`}
              aria-label={`${day}${booked ? ", đã có người thuê" : ""}`}
              aria-pressed={isStart || isEnd}
            >
              {Number(day.slice(8))}
            </button>
          );
        })}
      </div>
      <div className="cal-legend">
        <span><i className="dot dot-free" /> Còn trống</span>
        <span><i className="dot dot-booked" /> Đã có người thuê</span>
        <span><i className="dot dot-pick" /> Bạn chọn</span>
      </div>
    </div>
  );
}
