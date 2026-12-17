import { Link } from "react-router-dom";
import { Wrench } from "lucide-react";

export function LogoMark() {
  return (
    <span className="logo-mark" aria-hidden="true">
      <Wrench />
    </span>
  );
}

export default function Logo({ to = "/", subtitle = "Intelligent Vehicle Service" }) {
  return (
    <Link to={to} className="brand">
      <LogoMark />
      <span>
        <strong>Velocore AI</strong>
        {subtitle && <small>{subtitle}</small>}
      </span>
    </Link>
  );
}
