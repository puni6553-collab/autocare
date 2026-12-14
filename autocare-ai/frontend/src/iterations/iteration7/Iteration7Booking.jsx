import { useEffect, useState } from "react";
import api, { currentUser, errText } from "../../services/api";

function nextWeekday(offsetDays = 1) {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  while (d.getDay() === 0 || d.getDay() === 6) d.setDate(d.getDate() + 1);
  return d.toISOString().slice(0, 10);
}

export default function Iteration7Booking() {
  const user = currentUser();
  const isStaff = user && user.role !== "customer";
  const [day, setDay] = useState(nextWeekday());
  const [slots, setSlots] = useState([]);
  const [selected, setSelected] = useState(null);
  const [appointments, setAppointments] = useState([]);
  const [parts, setParts] = useState([]);
  const [vehicles, setVehicles] = useState([]);
  const [vehicleId, setVehicleId] = useState("");
  const [msg, setMsg] = useState(null);

  async function load() {
    try {
      const [av, ap, pt, vh] = await Promise.all([
        api.get(`/api/appointments/availability?date=${day}`),
        api.get("/api/appointments"),
        api.get("/api/parts"),
        api.get("/api/vehicles"),
      ]);
      setSlots(av.data.slots);
      setAppointments(ap.data);
      setParts(pt.data);
      setVehicles(vh.data);
      setSelected(null);
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    }
  }

  useEffect(() => {
    load();
  }, [day]);

  async function book() {
    if (!selected) return;
    try {
      const r = await api.post("/api/appointments/proposals", {
        vehicle_id: vehicleId ? Number(vehicleId) : null,
        branch_id: selected.branch_id,
        service_type: "general",
        starts_at: selected.starts_at,
        duration_minutes: 60,
      });
      const ok = await api.post(`/api/appointments/${r.data.id}/confirm`);
      setMsg({
        type: "success",
        text: `Appointment confirmed for ${new Date(ok.data.starts_at).toLocaleString()} (tech #${ok.data.technician_id}, bay #${ok.data.bay_id}).`,
      });
      load();
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    }
  }

  async function act(id, action) {
    try {
      await api.post(`/api/appointments/${id}/${action}`);
      setMsg({ type: "success", text: `Appointment ${action}ed.` });
      load();
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    }
  }

  async function adjust(part, delta) {
    try {
      await api.post(`/api/parts/${part.id}/adjust`, { delta, reason: "manual adjustment" });
      load();
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    }
  }

  const statusColor = (s) =>
    s === "confirmed" ? "green" : s === "cancelled" || s === "conflict" ? "red" : "blue";

  return (
    <div>
      <h1>📅 Booking & inventory</h1>
      <p className="subtitle">
        Iteration 7 — availability by skill/bay, booking confirmation with
        transactional recheck (no double booking), rescheduling, cancellation,
        stock checks and audit trail.
      </p>
      {msg && <div className={`alert ${msg.type}`}>{msg.text}</div>}

      <div className="grid two">
        <div className="card">
          <h2>Availability</h2>
          <div className="row">
            <label className="mt0" style={{ margin: 0 }}>Date</label>
            <input
              type="date"
              value={day}
              onChange={(e) => setDay(e.target.value)}
              style={{ width: 180 }}
            />
          </div>
          <div className="row mt">
            {slots.map((s, i) => (
              <div
                key={i}
                className={`slot ${selected === s ? "selected" : ""}`}
                onClick={() => setSelected(s)}
              >
                <strong>{new Date(s.starts_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</strong>
                <div className="muted" style={{ fontSize: 11 }}>
                  tech #{s.technician_id} · bay #{s.bay_id}
                </div>
              </div>
            ))}
            {!slots.length && <span className="muted">No open slots on this date.</span>}
          </div>

          {selected && (
            <div className="mt">
              {vehicles.length > 0 && (
                <>
                  <label>Vehicle</label>
                  <select value={vehicleId} onChange={(e) => setVehicleId(e.target.value)}>
                    <option value="">Select…</option>
                    {vehicles.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.make} {v.model} ({v.year})
                      </option>
                    ))}
                  </select>
                </>
              )}
              <button className="btn success mt" onClick={book}>
                Book & confirm {new Date(selected.starts_at).toLocaleString()}
              </button>
            </div>
          )}
        </div>

        <div className="card">
          <h2>Appointments</h2>
          <table>
            <thead>
              <tr><th>#</th><th>When</th><th>Status</th><th>Actions</th></tr>
            </thead>
            <tbody>
              {appointments.map((a) => (
                <tr key={a.id}>
                  <td>{a.id}</td>
                  <td>{new Date(a.starts_at).toLocaleString()}</td>
                  <td><span className={`badge ${statusColor(a.status)}`}>{a.status}</span></td>
                  <td>
                    <div className="row">
                      {a.status === "proposed" && (
                        <button className="btn small success" onClick={() => act(a.id, "confirm")}>
                          Confirm
                        </button>
                      )}
                      {a.status === "confirmed" && (
                        <>
                          <button className="btn small" onClick={() => act(a.id, "cancel")}>
                            Cancel
                          </button>
                          {isStaff && (
                            <button className="btn small ghost" onClick={() => act(a.id, "complete")}>
                              Complete
                            </button>
                          )}
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {!appointments.length && (
                <tr><td colSpan={4} className="muted">No appointments.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card mt">
        <h2>Parts inventory</h2>
        <table>
          <thead>
            <tr>
              <th>Part</th><th>Compatible</th><th>Stock</th><th>Level</th>
              {isStaff && <th>Adjust</th>}
            </tr>
          </thead>
          <tbody>
            {parts.map((p) => (
              <tr key={p.id}>
                <td>
                  <strong>{p.name}</strong>
                  <div className="mono muted">{p.part_number}</div>
                </td>
                <td className="muted">
                  {(p.compatible_models || []).join(", ") || "universal"}
                </td>
                <td>
                  <span className={`badge ${p.stock_qty <= p.reorder_level ? "red" : "green"}`}>
                    {p.stock_qty}
                  </span>
                </td>
                <td className="muted">{p.reorder_level}</td>
                {isStaff && (
                  <td>
                    <div className="row">
                      <button className="btn small" onClick={() => adjust(p, 1)}>+1</button>
                      <button className="btn small ghost" onClick={() => adjust(p, -1)}>-1</button>
                    </div>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
