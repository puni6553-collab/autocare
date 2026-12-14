import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { login, register, errText } from "../../services/api";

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
  const navigate = useNavigate();

  function set(key, value) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  async function submit(e) {
    e.preventDefault();
    setError("");
    try {
      const user =
        mode === "login"
          ? await login(form.email, form.password)
          : await register(form);
      onLogin(user);
      navigate("/vehicles");
    } catch (err) {
      setError(errText(err));
    }
  }

  return (
    <div className="auth-card card">
      <h1>🔐 {mode === "login" ? "Sign in" : "Create account"}</h1>
      <p className="subtitle">
        Iteration 1 — registration, login, JWT sessions and role-based access.
      </p>

      <div className="tabs">
        <button className={mode === "login" ? "active" : ""} onClick={() => setMode("login")}>
          Login
        </button>
        <button
          className={mode === "register" ? "active" : ""}
          onClick={() => setMode("register")}
        >
          Register
        </button>
      </div>

      {error && <div className="alert error">{error}</div>}

      <form onSubmit={submit}>
        {mode === "register" && (
          <>
            <label>Full name</label>
            <input value={form.name} onChange={(e) => set("name", e.target.value)} required />
            <label>Role</label>
            <select value={form.role} onChange={(e) => set("role", e.target.value)}>
              <option value="customer">Customer</option>
              <option value="advisor">Service Advisor</option>
              <option value="technician">Technician</option>
              <option value="inventory">Inventory Manager</option>
              <option value="admin">Administrator</option>
            </select>
            <label>Phone (optional)</label>
            <input value={form.phone} onChange={(e) => set("phone", e.target.value)} />
          </>
        )}
        <label>Email</label>
        <input
          type="email"
          value={form.email}
          onChange={(e) => set("email", e.target.value)}
          required
        />
        <label>Password</label>
        <input
          type="password"
          value={form.password}
          onChange={(e) => set("password", e.target.value)}
          required
          minLength={6}
        />
        <button className="btn" type="submit">
          {mode === "login" ? "Sign in" : "Register"}
        </button>
      </form>

      <p className="muted mt" style={{ fontSize: 13 }}>
        Demo accounts: customer@demo.com · advisor@demo.com · admin@demo.com —
        password <span className="mono">Password123!</span>
      </p>
    </div>
  );
}
