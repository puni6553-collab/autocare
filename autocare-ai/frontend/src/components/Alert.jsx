import { CircleAlert, CircleCheck, Info, TriangleAlert } from "lucide-react";

const ICONS = {
  error: CircleAlert,
  success: CircleCheck,
  warn: TriangleAlert,
  info: Info,
};

export default function Alert({ type = "info", children, className = "" }) {
  const Icon = ICONS[type] || Info;
  return (
    <div className={`alert ${type} ${className}`} role="alert">
      <Icon aria-hidden="true" />
      <div>{children}</div>
    </div>
  );
}
