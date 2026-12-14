export default function Button({
  variant = "primary",
  size,
  loading = false,
  className = "",
  children,
  ...rest
}) {
  const cls = [
    "btn",
    variant !== "primary" ? variant : "",
    size === "sm" ? "small" : "",
    size === "lg" ? "lg" : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <button className={cls} disabled={loading || rest.disabled} {...rest}>
      {loading && <span className="spinner" aria-hidden="true" />}
      {children}
    </button>
  );
}
