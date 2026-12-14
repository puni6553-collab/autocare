import { useEffect, useState } from "react";
import { Link, Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { currentUser, logout } from "./services/api";
import api from "./services/api";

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
  { to: "/hybrid", label: "Hybrid RAG" },
  { to: "/agents", label: "Agent Proposal" },
  { to: "/bookings", label: "Bookings" },
  { to: "/safety", label: "Safety" },
];

const STAFF_NAV = [
  ...CUSTOMER_NAV,
  { to: "/dashboard", label: "Dashboard" },
];

export default function App() {
  const [user, setUser] = useState(currentUser());
  const [layout, setLayout] = useState(null);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    if (user) {
      api
        .get("/api/layout/config")
        .then((r) => setLayout(r.data))
        .catch(() => setLayout(null));
    } else {
      setLayout(null);
    }
  }, [user, location.pathname]);

  const isStaff = layout?.is_staff;
  const nav = isStaff ? STAFF_NAV : CUSTOMER_NAV;

  function handleLogout() {
    logout();
    setUser(null);
    navigate("/login");
  }

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="logo">🔧</span>
          <div>
            <strong>AutoCare AI</strong>
            <small>Intelligent Vehicle Service Management</small>
          </div>
        </div>
        {user && (
          <nav className="nav">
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
                {user.name} · {user.role}
              </span>
              <button className="btn ghost" onClick={handleLogout}>
                Logout
              </button>
            </>
          ) : (
            <Link to="/login" className="btn">
              Sign in
            </Link>
          )}
        </div>
      </header>

      <main className="content">
        <Routes>
          <Route path="/login" element={<Iteration1Auth onLogin={setUser} />} />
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
            element={user ? <Iteration8Dashboard /> : <Navigate to="/login" replace />}
          />
          <Route
            path="*"
            element={<Navigate to={user ? "/vehicles" : "/login"} replace />}
          />
        </Routes>
      </main>

      <footer className="footer">
        Prototype with synthetic data — AI suggestions never replace a qualified
        mechanic's inspection.
      </footer>
    </div>
  );
}
