import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  BookOpen,
  CalendarCheck,
  ShieldCheck,
} from "lucide-react";
import { login, register, errText } from "../../services/api";
import { Alert, Button, LogoMark } from "../../components";

export default function Iteration1Auth({ onLogin }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    role: "customer",
    phone: "",
    address: "",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  function set(key, value) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const user =
        mode === "login"
          ? await login(form.email, form.password)
          : await register(form);
      onLogin(user);
      navigate("/vehicles");
    } catch (err) {
      setError(errText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-brand">
        <div className="row" style={{ marginBottom: 26 }}>
          <LogoMark />
          <strong style={{ fontSize: 16 }}>Velocore AI</strong>
        </div>
        <h1>
          Service management that keeps a{" "}
          <span className="gradient-text">human in the loop</span>
        </h1>
        <p>
          Sign in to manage vehicles, ask the document-grounded assistant, book
          appointments, and review AI proposals — all checked by deterministic
          safety rules.
        </p>
        <ul className="auth-points">
          <li>
            <ShieldCheck />
            Safety rules run before any AI response
          </li>
          <li>
            <BookOpen />
            Answers cited from approved manuals
          </li>
          <li>
            <CalendarCheck />
            Transactional booking — no double reservations
          </li>
        </ul>
      </div>

      <div className="auth-form-wrap">
        <div className="auth-card card">
          <h1>{mode === "login" ? "Welcome back" : "Create your account"}</h1>
          <p className="subtitle" style={{ marginBottom: 18 }}>
            {mode === "login"
              ? "Sign in to continue to your workspace."
              : "Register to start managing vehicles and service requests."}
          </p>

          <div className="tabs" role="tablist">
            <button
              className={mode === "login" ? "active" : ""}
              onClick={() => setMode("login")}
              type="button"
            >
              Sign in
            </button>
            <button
              className={mode === "register" ? "active" : ""}
              onClick={() => setMode("register")}
              type="button"
            >
              Register
            </button>
          </div>

          {error && <Alert type="error">{error}</Alert>}

          <form onSubmit={submit}>
            {mode === "register" && (
              <>
                <label htmlFor="name">Full name</label>
                <input
                  id="name"
                  value={form.name}
                  onChange={(e) => set("name", e.target.value)}
                  required
                  autoComplete="name"
                />
                <label htmlFor="role">Role</label>
                <select
                  id="role"
                  value={form.role}
                  onChange={(e) => set("role", e.target.value)}
                >
                  <option value="customer">Customer</option>
                  <option value="advisor">Service Advisor</option>
                  <option value="technician">Technician</option>
                  <option value="inventory">Inventory Manager</option>
                  <option value="admin">Administrator</option>
                </select>
                <label htmlFor="phone">Phone (optional)</label>
                <input
                  id="phone"
                  value={form.phone}
                  onChange={(e) => set("phone", e.target.value)}
                  autoComplete="tel"
                />
              </>
            )}
            <label htmlFor="email">Email</label>
            <input
              id="email"
              type="email"
              value={form.email}
              onChange={(e) => set("email", e.target.value)}
              required
              autoComplete="email"
            />
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              value={form.password}
              onChange={(e) => set("password", e.target.value)}
              required
              minLength={6}
              autoComplete={mode === "login" ? "current-password" : "new-password"}
            />
            <Button type="submit" loading={busy} className="mt">
              {mode === "login" ? "Sign in" : "Create account"}
              {!busy && <ArrowRight />}
            </Button>
          </form>

          <details className="demo-hint">
            <summary>Demo accounts</summary>
            <ul>
              <li>
                <span className="mono">customer@demo.com</span> — customer
              </li>
              <li>
                <span className="mono">advisor@demo.com</span> — service advisor
              </li>
              <li>
                <span className="mono">admin@demo.com</span> — administrator
              </li>
              <li>
                password: <span className="mono">Password123!</span>
              </li>
            </ul>
          </details>

          <p className="hint center" style={{ marginTop: 16 }}>
            <Link to="/">← Back to home</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
