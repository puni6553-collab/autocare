import { useEffect, useState } from "react";
import api, { currentUser, errText } from "../../services/api";

const EMPTY = {
  make: "",
  model: "",
  year: new Date().getFullYear(),
  registration_no: "",
  odometer: 0,
};

const REQUEST_EMPTY = {
  vehicle_id: "",
  description: "",
  warning_lights: "",
  noises: "",
  odours: "",
  vibration: "",
  driving_conditions: "",
};

export default function Iteration2Vehicles() {
  const user = currentUser();
  const isStaff = user && user.role !== "customer";
  const [vehicles, setVehicles] = useState([]);
  const [requests, setRequests] = useState([]);
  const [vehicle, setVehicle] = useState(EMPTY);
  const [request, setRequest] = useState(REQUEST_EMPTY);
  const [msg, setMsg] = useState(null);

  async function load() {
    try {
      const [v, r] = await Promise.all([
        api.get("/api/vehicles"),
        api.get("/api/service-requests"),
      ]);
      setVehicles(v.data);
      setRequests(r.data);
    } catch (e) {
      setMsg({ type: "error", text: errText(e) });
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function addVehicle(e) {
    e.preventDefault();
    try {
      await api.post("/api/vehicles", vehicle);
      setVehicle(EMPTY);
      setMsg({ type: "success", text: "Vehicle registered." });
      load();
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    }
  }

  async function addRequest(e) {
    e.preventDefault();
    try {
      await api.post("/api/service-requests", {
        ...request,
        vehicle_id: Number(request.vehicle_id),
      });
      setRequest(REQUEST_EMPTY);
      setMsg({ type: "success", text: "Service request submitted." });
      load();
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    }
  }

  async function setStatus(id, status) {
    try {
      await api.patch(`/api/service-requests/${id}/status`, { status });
      load();
    } catch (err) {
      setMsg({ type: "error", text: errText(err) });
    }
  }

  const statusColor = (s) =>
    s === "completed" ? "green" : s === "cancelled" ? "red" : s === "triaged" ? "amber" : "blue";

  return (
    <div>
      <h1>🚗 Vehicles & Service Requests</h1>
      <p className="subtitle">
        Iteration 2 — customer profiles, vehicle CRUD with ownership checks, guided
        symptom intake, request status and service history.
      </p>
      {msg && <div className={`alert ${msg.type}`}>{msg.text}</div>}

      <div className="grid two">
        <div className="card">
          <h2>Register a vehicle</h2>
          <form onSubmit={addVehicle}>
            <label>Make</label>
            <input value={vehicle.make} onChange={(e) => setVehicle({ ...vehicle, make: e.target.value })} required />
            <label>Model</label>
            <input value={vehicle.model} onChange={(e) => setVehicle({ ...vehicle, model: e.target.value })} required />
            <div className="row">
              <div style={{ flex: 1 }}>
                <label>Year</label>
                <input type="number" value={vehicle.year} onChange={(e) => setVehicle({ ...vehicle, year: Number(e.target.value) })} required />
              </div>
              <div style={{ flex: 1 }}>
                <label>Registration</label>
                <input value={vehicle.registration_no} onChange={(e) => setVehicle({ ...vehicle, registration_no: e.target.value })} />
              </div>
              <div style={{ flex: 1 }}>
                <label>Odometer (km)</label>
                <input type="number" value={vehicle.odometer} onChange={(e) => setVehicle({ ...vehicle, odometer: Number(e.target.value) })} />
              </div>
            </div>
            <button className="btn mt" type="submit">Add vehicle</button>
          </form>

          <h2 className="mt">My vehicles</h2>
          <table>
            <thead>
              <tr><th>Vehicle</th><th>Year</th><th>Reg</th><th>Odometer</th></tr>
            </thead>
            <tbody>
              {vehicles.map((v) => (
                <tr key={v.id}>
                  <td>{v.make} {v.model}</td>
                  <td>{v.year}</td>
                  <td className="mono">{v.registration_no || "—"}</td>
                  <td>{v.odometer.toLocaleString()} km</td>
                </tr>
              ))}
              {!vehicles.length && (
                <tr><td colSpan={4} className="muted">No vehicles yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="card">
          <h2>Guided symptom intake</h2>
          <form onSubmit={addRequest}>
            <label>Vehicle</label>
            <select
              value={request.vehicle_id}
              onChange={(e) => setRequest({ ...request, vehicle_id: e.target.value })}
              required
            >
              <option value="">Select vehicle…</option>
              {vehicles.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.make} {v.model} ({v.year})
                </option>
              ))}
            </select>
            <label>Describe the concern</label>
            <textarea
              value={request.description}
              onChange={(e) => setRequest({ ...request, description: e.target.value })}
              placeholder="What is happening, and when did you notice it?"
              required
            />
            <div className="row">
              <div style={{ flex: 1 }}>
                <label>Warning lights</label>
                <input value={request.warning_lights} onChange={(e) => setRequest({ ...request, warning_lights: e.target.value })} placeholder="e.g. check engine" />
              </div>
              <div style={{ flex: 1 }}>
                <label>Noises</label>
                <input value={request.noises} onChange={(e) => setRequest({ ...request, noises: e.target.value })} placeholder="e.g. grinding" />
              </div>
            </div>
            <div className="row">
              <div style={{ flex: 1 }}>
                <label>Odours</label>
                <input value={request.odours} onChange={(e) => setRequest({ ...request, odours: e.target.value })} placeholder="e.g. fuel smell" />
              </div>
              <div style={{ flex: 1 }}>
                <label>Vibration</label>
                <input value={request.vibration} onChange={(e) => setRequest({ ...request, vibration: e.target.value })} placeholder="e.g. shudder" />
              </div>
            </div>
            <label>Driving conditions</label>
            <input
              value={request.driving_conditions}
              onChange={(e) => setRequest({ ...request, driving_conditions: e.target.value })}
              placeholder="e.g. city traffic, highway"
            />
            <button className="btn mt" type="submit">Submit request</button>
            <p className="muted" style={{ fontSize: 12 }}>
              Summary is informational only — not a diagnosis.
            </p>
          </form>
        </div>
      </div>

      <div className="card mt">
        <h2>Service requests</h2>
        <table>
          <thead>
            <tr>
              <th>#</th><th>Summary</th><th>Status</th><th>Created</th>
              {isStaff && <th>Action</th>}
            </tr>
          </thead>
          <tbody>
            {requests.map((r) => (
              <tr key={r.id}>
                <td>{r.id}</td>
                <td style={{ maxWidth: 480 }}>{r.summary || r.description}</td>
                <td><span className={`badge ${statusColor(r.status)}`}>{r.status}</span></td>
                <td className="muted">{new Date(r.created_at).toLocaleString()}</td>
                {isStaff && (
                  <td>
                    <select
                      value={r.status}
                      onChange={(e) => setStatus(r.id, e.target.value)}
                      style={{ width: 150 }}
                    >
                      {["submitted", "triaged", "in_progress", "completed", "cancelled"].map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </td>
                )}
              </tr>
            ))}
            {!requests.length && (
              <tr><td colSpan={5} className="muted">No requests yet.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
