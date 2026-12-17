import { useEffect, useState } from "react";
import { Link, Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { Menu, ShieldCheck, Sparkles, X } from "lucide-react";
import { currentUser, logout } from "./services/api";
import api from "./services/api";
import { CardSkeleton, Logo, ToastProvider } from "./components";

import Landing from "./pages/Landing";
import Iteration1Auth from "./iterations/iteration1/Iteration1Auth";
import Iteration2Vehicles from "./iterations/iteration2/Iteration2Vehicles";
import Iteration3Assistant from "./iterations/iteration3/Iteration3Assistant";
import Iteration4Hybrid from "./iterations/iteration4/Iteration4Hybrid";
import Iteration5Safety from "./iterations/iteration5/Iteration5Safety";
import Iteration6Agents from "./iterations/iteration6/Iteration6Agents";
import Iteration7Booking from "./iterations/iteration7/Iteration7Booking";
import Iteration8Dashboard from "./iterations/iteration8/Iteration8Dashboard";

const CUSTOMER_NAV = [
  { to: "/vehicles", label: "Vehicles" },
  { to: "/assistant", label: "AI Assistant" },
  { to: "/hybrid", label: "Hybrid Search" },
  { to: "/agents", label: "Proposals" },
  { to: "/bookings", label: "Bookings" },
  { to: "/safety", label: "Safety" },
];

const STAFF_NAV = [...CUSTOMER_NAV, { to: "/dashboard", label: "Dashboard" }];

function Footer() {
  return (
    <footer className="footer">
      <div className="footer-inner">
        <div>
          <Logo subtitle="Intelligent Vehicle Service" />
          <p className="muted text-sm" style={{ marginTop: 14, maxWidth: 300 }}>
            AI-assisted service management with safety-first guardrails — proposals
            are checked by the backend, never trusted blindly.
          </p>
        </div>
        <div>
          <h4>Product</h4>
          <ul>
            <li><Link to="/vehicles">Vehicles & requests</Link></li>
            <li><Link to="/assistant">AI assistant</Link></li>
            <li><Link to="/bookings">Bookings</Link></li>
            <li><Link to="/dashboard">Dashboard</Link></li>
          </ul>
        </div>
        <div>
          <h4>Safety</h4>
          <ul>
            <li><Link to="/safety">Red-flag rules</Link></li>
            <li><Link to="/agents">Agent proposals</Link></li>
            <li><a href="/api/health" target="_blank" rel="noreferrer">API health</a></li>
          </ul>
        </div>
        <div>
          <h4>Demo accounts</h4>
          <ul>
            <li><span className="muted text-sm">customer@demo.com</span></li>
            <li><span className="muted text-sm">advisor@demo.com</span></li>
            <li><span className="muted text-sm">admin@demo.com</span></li>
            <li><span className="muted text-sm">Password123!</span></li>
          </ul>
        </div>
        <div className="fine">
          <span>© 2026 Velocore AI — capstone prototype with synthetic data.</span>
          <span>AI suggestions never replace a qualified mechanic’s inspection.</span>
        </div>
      </div>
    </footer>
  );
}

function Shell() {
  const [user, setUser] = useState(currentUser());
  const [staffState, setStaffState] = useState(user ? "loading" : "anon"); // anon | loading | staff | customer
  const [navOpen, setNavOpen] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  const isLanding = location.pathname === "/";

  useEffect(() => {
    if (!user) {
      setStaffState("anon");
      return;
    }
    setStaffState("loading");
    api
      .get("/api/layout/config")
      .then((r) => setStaffState(r.data?.is_staff ? "staff" : "customer"))
      .catch(() => setStaffState("customer"));
  }, [user]);

  useEffect(() => {
    setNavOpen(false);
  }, [location.pathname]);

  const isStaff = staffState === "staff";
  const nav = isStaff ? STAFF_NAV : CUSTOMER_NAV;

  function handleLogout() {
    logout();
    setUser(null);
    navigate("/");
  }

  const header = (
    <header className="topbar">
      <Logo />
      {user && (
        <button
          className="nav-toggle"
          onClick={() => setNavOpen((v) => !v)}
          aria-expanded={navOpen}
          aria-label="Toggle navigation"
        >
          {navOpen ? <X size={17} /> : <Menu size={17} />}
        </button>
      )}
      {user && (
        <nav className={`nav ${navOpen ? "open" : ""}`}>
          {nav.map((n) => (
            <Link
              key={n.to}
              to={n.to}
              className={location.pathname === n.to ? "active" : ""}
            >
              {n.label}
            </Link>
          ))}
        </nav>
      )}
      <div className="userbox">
        {user ? (
          <>
            <span className="pill">
              <strong>{user.name}</strong> · {user.role}
            </span>
            <button className="btn ghost" onClick={handleLogout}>
              Sign out
            </button>
          </>
        ) : (
          <>
            {!isLanding && (
              <Link to="/" className="btn ghost">
                Home
              </Link>
            )}
            <Link to="/login" className="btn">
              Sign in
            </Link>
          </>
        )}
      </div>
    </header>
  );

  return (
    <div className="app">
      {header}

      <main
        className={
          isLanding || location.pathname === "/login" ? "" : "content"
        }
      >
        <Routes>
          <Route path="/" element={<Landing user={user} />} />

          <Route
            path="/login"
            element={
              user ? (
                <Navigate to="/vehicles" replace />
              ) : (
                <Iteration1Auth onLogin={setUser} />
              )
            }
          />

          <Route
            path="/vehicles"
            element={user ? <Iteration2Vehicles /> : <Navigate to="/login" replace />}
          />
          <Route
            path="/assistant"
            element={user ? <Iteration3Assistant /> : <Navigate to="/login" replace />}
          />
          <Route
            path="/hybrid"
            element={user ? <Iteration4Hybrid /> : <Navigate to="/login" replace />}
          />
          <Route
            path="/safety"
            element={user ? <Iteration5Safety /> : <Navigate to="/login" replace />}
          />
          <Route
            path="/agents"
            element={user ? <Iteration6Agents /> : <Navigate to="/login" replace />}
          />
          <Route
            path="/bookings"
            element={user ? <Iteration7Booking /> : <Navigate to="/login" replace />}
          />
          <Route
            path="/dashboard"
            element={
              !user ? (
                <Navigate to="/login" replace />
              ) : staffState === "loading" ? (
                <CardSkeleton rows={4} />
              ) : isStaff ? (
                <Iteration8Dashboard />
              ) : (
                <Navigate to="/vehicles" replace />
              )
            }
          />
          <Route
            path="*"
            element={<Navigate to={user ? "/vehicles" : "/"} replace />}
          />
        </Routes>
      </main>

      <Footer />
    </div>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <Shell />
    </ToastProvider>
  );
}
