import { Star } from "lucide-react";

export default function StarRating({ value = 0, onChange, size = 15, caption }) {
  const interactive = typeof onChange === "function";

  if (!interactive) {
    return (
      <span
        className="stars"
        role="img"
        aria-label={`${value} out of 5 stars`}
        title={caption || `${value} out of 5 stars`}
      >
        {[1, 2, 3, 4, 5].map((n) => (
          <Star
            key={n}
            size={size}
            className={`star ${n <= value ? "on" : ""}`}
            aria-hidden="true"
          />
        ))}
        <span className="stars-value">{value || "—"}</span>
      </span>
    );
  }

  return (
    <span className="stars" role="group" aria-label="Choose a rating">
      {[1, 2, 3, 4, 5].map((n) => (
        <button
          key={n}
          type="button"
          className={`star-btn ${n <= value ? "on" : ""}`}
          aria-label={`${n} star${n > 1 ? "s" : ""}`}
          onClick={() => onChange(n)}
        >
          <Star size={size} aria-hidden="true" />
        </button>
      ))}
      <span className="stars-value">{value ? `${value}/5` : "rate"}</span>
    </span>
  );
}
