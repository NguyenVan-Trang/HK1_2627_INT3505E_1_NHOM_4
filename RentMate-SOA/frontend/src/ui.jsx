import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

const P = {
  Cameras: <><rect x="3" y="7" width="18" height="12" rx="2.5" /><circle cx="12" cy="13" r="3.6" /><path d="M8 7l1.5-2h5L16 7" /></>,
  Laptops: <><rect x="4.5" y="5" width="15" height="11" rx="1.6" /><path d="M2.5 19h19" /></>,
  Vehicles: <><circle cx="6" cy="17" r="2.6" /><circle cx="18" cy="17" r="2.6" /><path d="M8.6 17h6.8M18 17l-2.6-9.5M13.5 7.5h4M9 17l2.5-5h4" /></>,
  Drones: <><rect x="9" y="10" width="6" height="4" rx="1.2" /><path d="M9 10 6.5 7.5M15 10l2.5-2.5M9 14l-2.5 2.5M15 14l2.5 2.5" /><circle cx="5" cy="6" r="2" /><circle cx="19" cy="6" r="2" /><circle cx="5" cy="18" r="2" /><circle cx="19" cy="18" r="2" /></>,
  Projectors: <><rect x="3" y="8" width="18" height="9" rx="2.2" /><circle cx="15.5" cy="12.5" r="2.6" /><path d="M6 17v2M18 17v2M6.5 12h3" /></>,
  "Camping Equipment": <><path d="M3 20 12 5l9 15H3z" /><path d="M12 20l-3.2-6M12 20l3.2-6" /></>,
  Tools: <><path d="M14.5 6.2a4.2 4.2 0 0 1 5.2 5.2l-8.9 8.9a2.1 2.1 0 0 1-3-3l8.9-8.9" /><path d="M13.5 6.5l4 4" /></>,
  "Musical Instruments": <><path d="M9 18V6.5l10-2V16" /><circle cx="7" cy="18" r="2.2" /><circle cx="17" cy="16" r="2.2" /></>,
  "Gaming Equipment": <><rect x="2.5" y="8" width="19" height="9.5" rx="4.7" /><path d="M7.5 11v3.2M5.9 12.6h3.2" /><circle cx="15.3" cy="11.7" r=".9" /><circle cx="17.6" cy="14" r=".9" /></>,
  "Sports Equipment": <><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c3.2 3 3.2 15 0 18M12 3c-3.2 3-3.2 15 0 18" /></>,
  search: <><circle cx="11" cy="11" r="6.5" /><path d="m20 20-4.2-4.2" /></>,
  plus: <path d="M12 5v14M5 12h14" />,
  user: <><circle cx="12" cy="8.5" r="3.8" /><path d="M4.5 20c.8-3.6 3.8-5.5 7.5-5.5s6.7 1.9 7.5 5.5" /></>,
  box: <><path d="M3.5 7.5 12 3l8.5 4.5v9L12 21l-8.5-4.5z" /><path d="M3.5 7.5 12 12l8.5-4.5M12 12v9" /></>,
  inbox: <><path d="M3 13l2.5-7.5h13L21 13v6H3z" /><path d="M3 13h5.5l1 2.5h5l1-2.5H21" /></>,
  copy: <><rect x="8.5" y="8.5" width="11" height="11" rx="2" /><path d="M15.5 8.5v-2a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h2" /></>,
  check: <path d="m5 12.5 4.5 4.5L19 7.5" />,
  x: <path d="M6 6l12 12M18 6 6 18" />,
  arrow: <path d="M5 12h14M13 6l6 6-6 6" />,
  back: <path d="M19 12H5M11 6l-6 6 6 6" />,
  calendar: <><rect x="3.5" y="5" width="17" height="15" rx="2.2" /><path d="M3.5 10h17M8 3v4M16 3v4" /></>,
  shield: <path d="M12 3 4.5 6v5.5c0 4.4 3.1 8 7.5 9.5 4.4-1.5 7.5-5.1 7.5-9.5V6z" />,
  bolt: <path d="M13 3 5 13.5h6L10 21l8-10.5h-6z" />,
  edit: <><path d="M4 20h4L19 9l-4-4L4 16z" /><path d="m13.5 6.5 4 4" /></>,
  trash: <><path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13" /></>,
  grid: <><rect x="4" y="4" width="6.5" height="6.5" rx="1.2" /><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.2" /><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.2" /><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.2" /></>,
  heart: <path d="M12 20s-7.5-4.6-7.5-10.2A4.2 4.2 0 0 1 12 7.4a4.2 4.2 0 0 1 7.5 2.4C19.5 15.4 12 20 12 20z" />,
  chevron: <path d="m9 6 6 6-6 6" />,
  logout: <><path d="M9.5 4.5h-4a1 1 0 0 0-1 1v13a1 1 0 0 0 1 1h4M15 8l4 4-4 4M19 12H9.5" /></>,
};

export function Icon({ name, size = 20, className = "" }) {
  return (
    <svg
      className={`icon ${className}`}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {P[name] || P.box}
    </svg>
  );
}

const TONES = {
  Cameras: ["#E6ECFF", "#2543E6"],
  Laptops: ["#DFF3EE", "#0E7C66"],
  Vehicles: ["#FFEFD0", "#A9650A"],
  Drones: ["#EAE5FF", "#5A3DD0"],
  Projectors: ["#FFE3E9", "#C2294B"],
  "Camping Equipment": ["#E1F4DF", "#2D7A31"],
  Tools: ["#E8ECF1", "#3B4859"],
  "Musical Instruments": ["#FCE6F4", "#AE2F7E"],
  "Gaming Equipment": ["#DEF3FB", "#0A74A3"],
  "Sports Equipment": ["#FFEADB", "#C0501A"],
};

export const CATEGORY_LABEL = {
  Cameras: "Máy ảnh",
  Laptops: "Laptop",
  Vehicles: "Xe cộ",
  Drones: "Flycam",
  Projectors: "Máy chiếu",
  "Camping Equipment": "Đồ cắm trại",
  Tools: "Dụng cụ",
  "Musical Instruments": "Nhạc cụ",
  "Gaming Equipment": "Đồ chơi game",
  "Sports Equipment": "Thể thao",
};

export const categoryLabel = (name) => CATEGORY_LABEL[name] || name;

export function CategoryArt({ category, size = "md" }) {
  const [bg, fg] = TONES[category] || ["#E8ECF1", "#3B4859"];
  return (
    <div className={`art art-${size}`} style={{ "--art-bg": bg, "--art-fg": fg }}>
      <Icon name={category} size={size === "lg" ? 96 : 52} />
    </div>
  );
}

export function ItemArt({ item, size = "md" }) {
  const cover = item.images?.[0];
  if (!cover) return <CategoryArt category={item.category} size={size} />;
  return (
    <div className={`art art-photo art-${size}`}>
      <img src={cover.url} alt={item.name} loading="lazy" />
    </div>
  );
}

export function Skeleton({ className = "" }) {
  return <div className={`skeleton ${className}`} />;
}

export function Empty({ icon = "box", title, children, action }) {
  return (
    <div className="empty">
      <div className="empty-icon">
        <Icon name={icon} size={28} />
      </div>
      <h3>{title}</h3>
      {children && <p>{children}</p>}
      {action}
    </div>
  );
}

const ToastContext = createContext(() => {});

export function ToastProvider({ children }) {
  const [items, setItems] = useState([]);
  const push = useCallback((message, tone = "ok") => {
    const id = Math.random().toString(36).slice(2);
    setItems((list) => [...list, { id, message, tone }]);
    setTimeout(() => setItems((list) => list.filter((t) => t.id !== id)), 3800);
  }, []);
  const value = useMemo(() => push, [push]);
  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {items.map((t) => (
          <div key={t.id} className={`toast toast-${t.tone}`}>
            <Icon name={t.tone === "ok" ? "check" : "x"} size={18} />
            {t.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export const useToast = () => useContext(ToastContext);

export function CopyChip({ value, label }) {
  const toast = useToast();
  return (
    <button
      type="button"
      className="copychip"
      title="Sao chép"
      onClick={() => {
        navigator.clipboard?.writeText(value);
        toast("Đã sao chép " + (label || "mã"));
      }}
    >
      <span>{value}</span>
      <Icon name="copy" size={15} />
    </button>
  );
}

export function useTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} · RentMate` : "RentMate – Thuê đồ ngang hàng";
  }, [title]);
}

export function Brand({ light = false }) {
  return (
    <span className={`brand-mark ${light ? "light" : ""}`}>
      <svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true">
        <path d="M5 4h14l7 7v15a1.5 1.5 0 0 1-1.5 1.5h-19A1.5 1.5 0 0 1 4 26V5.5A1.5 1.5 0 0 1 5 4z" fill="#FFC53D" />
        <circle cx="12" cy="10" r="2.3" fill="#0E1A2B" />
        <path d="M9 18h12M9 22h8" stroke="#0E1A2B" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
      RentMate
    </span>
  );
}

const FAV_KEY = "rentmate.favorites";
const readFavs = () => {
  try {
    return JSON.parse(localStorage.getItem(FAV_KEY)) || [];
  } catch {
    return [];
  }
};

export function useFavorites() {
  const [ids, setIds] = useState(readFavs);
  useEffect(() => {
    const sync = () => setIds(readFavs());
    window.addEventListener("rentmate:favorites", sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener("rentmate:favorites", sync);
      window.removeEventListener("storage", sync);
    };
  }, []);
  const toggle = useCallback((id) => {
    const current = readFavs();
    const next = current.includes(id) ? current.filter((x) => x !== id) : [id, ...current];
    try {
      localStorage.setItem(FAV_KEY, JSON.stringify(next));
    } catch {
      return;
    }
    window.dispatchEvent(new Event("rentmate:favorites"));
  }, []);
  return { ids, has: (id) => ids.includes(id), toggle };
}

export function HeartButton({ itemId, className = "" }) {
  const { has, toggle } = useFavorites();
  const on = has(itemId);
  return (
    <button
      type="button"
      className={`heart ${on ? "on" : ""} ${className}`}
      aria-pressed={on}
      aria-label={on ? "Bỏ khỏi yêu thích" : "Thêm vào yêu thích"}
      onClick={(e) => {
        e.preventDefault();
        e.stopPropagation();
        toggle(itemId);
      }}
    >
      <Icon name="heart" size={20} />
    </button>
  );
}
