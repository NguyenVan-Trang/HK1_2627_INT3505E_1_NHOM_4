import { useEffect, useRef, useState } from "react";
import { IMAGE_RULES } from "../api.js";

function Placeholder({ label }) {
  return (
    <div className="photo-placeholder" role="img" aria-label={label}>
      <span>Chưa có ảnh</span>
    </div>
  );
}

// Cover photo on an item card: the first image, or a placeholder.
export function ItemCover({ item }) {
  const cover = item.images?.[0];
  return (
    <div className="card-photo">
      {cover ? (
        <img src={cover.url} alt={item.name} loading="lazy" />
      ) : (
        <Placeholder label={`${item.name}: chưa có ảnh`} />
      )}
    </div>
  );
}

// Main photo with clickable thumbnails on the item detail page.
export function ItemGallery({ item }) {
  const images = item.images || [];
  const [index, setIndex] = useState(0);
  const current = images[Math.min(index, images.length - 1)];

  if (!current) {
    return (
      <div className="gallery-main">
        <Placeholder label={`${item.name}: chưa có ảnh`} />
      </div>
    );
  }

  return (
    <div className="gallery">
      <div className="gallery-main">
        <img src={current.url} alt={`${item.name}, ảnh ${index + 1}`} />
      </div>
      {images.length > 1 && (
        <div className="gallery-thumbs">
          {images.map((image, i) => (
            <button
              key={image.imageId}
              type="button"
              className={i === index ? "thumb active" : "thumb"}
              onClick={() => setIndex(i)}
              aria-label={`Xem ảnh ${i + 1}`}
              aria-pressed={i === index}
            >
              <img src={image.url} alt="" />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function checkFile(file) {
  if (!IMAGE_RULES.types.includes(file.type)) {
    return `${file.name}: chỉ nhận ảnh JPG, PNG hoặc WebP`;
  }
  if (file.size > IMAGE_RULES.maxBytes) {
    return `${file.name}: ảnh lớn hơn 5 MB`;
  }
  return "";
}

/*
 * Photo picker for the item form.
 * - existing: photos already saved ({imageId, url}); onDeleteExisting removes one.
 * - pending: files chosen but not uploaded yet; onPendingChange replaces the list.
 */
export function ImagePicker({ existing = [], onDeleteExisting, pending, onPendingChange }) {
  const inputRef = useRef(null);
  const [error, setError] = useState("");
  const [previews, setPreviews] = useState([]);

  // One object URL per pending file, revoked when the list changes.
  useEffect(() => {
    const urls = pending.map((file) => URL.createObjectURL(file));
    setPreviews(urls);
    return () => urls.forEach((url) => URL.revokeObjectURL(url));
  }, [pending]);

  const room = IMAGE_RULES.maxCount - existing.length - pending.length;

  function choose(event) {
    const chosen = Array.from(event.target.files || []);
    event.target.value = "";
    const problems = [];
    const accepted = [];
    for (const file of chosen) {
      const problem = checkFile(file);
      if (problem) problems.push(problem);
      else accepted.push(file);
    }
    if (accepted.length > room) {
      problems.push(`Mỗi món đồ có tối đa ${IMAGE_RULES.maxCount} ảnh; đã bỏ bớt ${accepted.length - room} ảnh`);
      accepted.length = Math.max(room, 0);
    }
    setError(problems.join(". "));
    if (accepted.length) onPendingChange([...pending, ...accepted]);
  }

  function removePending(i) {
    onPendingChange(pending.filter((_, j) => j !== i));
  }

  return (
    <fieldset className="photo-picker">
      <legend>Ảnh món đồ</legend>
      <p className="muted small">
        JPG, PNG hoặc WebP, tối đa 5 MB mỗi ảnh, {IMAGE_RULES.maxCount} ảnh mỗi món. Ảnh đầu
        tiên là ảnh bìa.
      </p>
      <div className="photo-grid">
        {existing.map((image, i) => (
          <figure key={image.imageId} className="photo-tile">
            <img src={image.url} alt={`Ảnh ${i + 1}`} />
            {i === 0 && <span className="photo-badge">Ảnh bìa</span>}
            <button
              type="button"
              className="photo-remove"
              onClick={() => onDeleteExisting(image)}
              aria-label={`Xóa ảnh ${i + 1}`}
            >
              ×
            </button>
          </figure>
        ))}
        {pending.map((file, i) => (
          <figure key={`${file.name}-${file.lastModified}-${i}`} className="photo-tile pending">
            {previews[i] && <img src={previews[i]} alt={file.name} />}
            {existing.length === 0 && i === 0 && <span className="photo-badge">Ảnh bìa</span>}
            <span className="photo-new">Chưa tải lên</span>
            <button
              type="button"
              className="photo-remove"
              onClick={() => removePending(i)}
              aria-label={`Bỏ ảnh ${file.name}`}
            >
              ×
            </button>
          </figure>
        ))}
        {room > 0 && (
          <button
            type="button"
            className="photo-add"
            onClick={() => inputRef.current?.click()}
          >
            <span aria-hidden="true">+</span>
            Thêm ảnh
          </button>
        )}
      </div>
      <input
        ref={inputRef}
        type="file"
        accept={IMAGE_RULES.types.join(",")}
        multiple
        hidden
        onChange={choose}
      />
      {error && <div className="alert alert-error">{error}</div>}
    </fieldset>
  );
}
