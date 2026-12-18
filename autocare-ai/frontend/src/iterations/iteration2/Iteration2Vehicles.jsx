import { useEffect, useState } from "react";
import { Car, ClipboardList, Plus } from "lucide-react";
import api, { currentUser, errText } from "../../services/api";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  PageHeader,
  Skeleton,
  StarRating,
  useToast,
} from "../../components";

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

const STATUS_TONE = {
  completed: "green",
  cancelled: "red",
  triaged: "amber",
  submitted: "blue",
  in_progress: "blue",
};

export default function Iteration2Vehicles() {
  const user = currentUser();
  const isStaff = user && user.role !== "customer";
  const toast = useToast();
  const [vehicles, setVehicles] = useState([]);
  const [requests, setRequests] = useState([]);
  const [ratings, setRatings] = useState({});
  const [vehicle, setVehicle] = useState(EMPTY);
  const [request, setRequest] = useState(REQUEST_EMPTY);
  const [loading, setLoading] = useState(true);

  async function load() {
    try {
      const [v, r, rt] = await Promise.all([
        api.get("/api/vehicles"),
        api.get("/api/service-requests"),
        api.get("/api/ratings"),
      ]);
      setVehicles(v.data);
      setRequests(r.data);
      setRatings(
        Object.fromEntries(rt.data.map((x) => [x.request_id, x]))
      );
    } catch (e) {
      toast.push("error", errText(e));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function addVehicle(e) {
    e.preventDefault();
    try {
      await api.post("/api/vehicles", vehicle);
      setVehicle(EMPTY);
      toast.push("success", "Vehicle registered.");
      load();
    } catch (err) {
      toast.push("error", errText(err));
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
      toast.push("success", "Service request submitted — you'll see status updates below.");
      load();
    } catch (err) {
      toast.push("error", errText(err));
    }
  }

  async function setStatus(id, status) {
    try {
      await api.patch(`/api/service-requests/${id}/status`, { status });
      toast.push("success", `Request #${id} moved to ${status.replace("_", " ")}.`);
      load();
    } catch (err) {
      toast.push("error", errText(err));
    }
  }

  async function rate(id, value) {
    try {
      const r = await api.post(`/api/service-requests/${id}/rating`, {
        rating: value,
        comment: "",
      });
      setRatings((prev) => ({ ...prev, [id]: r.data }));
      toast.push("success", `Request #${id} rated ${value} star${value > 1 ? "s" : ""}.`);
    } catch (err) {
      toast.push("error", errText(err));
    }
  }

  function ratingCell(r) {
    const existing = ratings[r.id];
    if (r.status !== "completed") {
      return <span className="muted text-sm">—</span>;
    }
    if (existing) {
      return (
        <div>
          <StarRating value={existing.rating} caption={existing.comment} />
          {existing.comment && (
            <div className="rating-comment text-xs">{existing.comment}</div>
          )}
        </div>
      );
    }
    if (isStaff) {
      return <span className="muted text-sm">not rated</span>;
    }
    return <StarRating value={0} onChange={(n) => rate(r.id, n)} />;
  }

  return (
    <div>
      <PageHeader
        icon={Car}
        title="Vehicles & service requests"
        description="Register vehicles, report concerns through guided symptom intake, track every request from submission to completion, and rate the work once it is done."
      />

      <div className="grid two">
        <Card title="Register a vehicle" icon={Plus}>
          <form onSubmit={addVehicle}>
            <label htmlFor="v-make">Make</label>
            <input
              id="v-make"
              value={vehicle.make}
              onChange={(e) => setVehicle({ ...vehicle, make: e.target.value })}
              placeholder="Toyota"
              required
            />
            <label htmlFor="v-model">Model</label>
            <input
              id="v-model"
              value={vehicle.model}
              onChange={(e) => setVehicle({ ...vehicle, model: e.target.value })}
              placeholder="Corolla"
              required
            />
            <div className="row">
              <div className="col">
                <label htmlFor="v-year">Year</label>
                <input
                  id="v-year"
                  type="number"
                  value={vehicle.year}
                  onChange={(e) =>
                    setVehicle({ ...vehicle, year: Number(e.target.value) })
                  }
                  required
                />
              </div>
              <div className="col">
                <label htmlFor="v-reg">Registration</label>
                <input
                  id="v-reg"
                  value={vehicle.registration_no}
                  onChange={(e) =>
                    setVehicle({ ...vehicle, registration_no: e.target.value })
                  }
                  placeholder="ABC-123"
                />
              </div>
              <div className="col">
                <label htmlFor="v-odo">Odometer (km)</label>
                <input
                  id="v-odo"
                  type="number"
                  value={vehicle.odometer}
                  onChange={(e) =>
                    setVehicle({ ...vehicle, odometer: Number(e.target.value) })
                  }
                />
              </div>
            </div>
            <Button className="mt" type="submit">
              Add vehicle
            </Button>
          </form>

          <h2 className="mt">My vehicles</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Vehicle</th>
                  <th>Year</th>
                  <th>Reg</th>
                  <th>Odometer</th>
                </tr>
              </thead>
              <tbody>
                {loading &&
                  Array.from({ length: 2 }).map((_, i) => (
                    <tr key={i}>
                      <td colSpan={4}>
                        <Skeleton height={14} />
                      </td>
                    </tr>
                  ))}
                {vehicles.map((v) => (
                  <tr key={v.id}>
                    <td className="bold">
                      {v.make} {v.model}
                    </td>
                    <td>{v.year}</td>
                    <td className="mono">{v.registration_no || "—"}</td>
                    <td>{v.odometer.toLocaleString()} km</td>
                  </tr>
                ))}
                {!loading && !vehicles.length && (
                  <tr>
                    <td colSpan={4}>
                      <EmptyState
                        icon={Car}
                        title="No vehicles yet"
                        hint="Register your first vehicle to file service requests."
                      />
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Card>

        <Card title="Guided symptom intake" icon={ClipboardList}>
          <form onSubmit={addRequest}>
            <label htmlFor="r-vehicle">Vehicle</label>
            <select
              id="r-vehicle"
              value={request.vehicle_id}
              onChange={(e) =>
                setRequest({ ...request, vehicle_id: e.target.value })
              }
              required
            >
              <option value="">Select vehicle…</option>
              {vehicles.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.make} {v.model} ({v.year})
                </option>
              ))}
            </select>
            <label htmlFor="r-desc">Describe the concern</label>
            <textarea
              id="r-desc"
              value={request.description}
              onChange={(e) =>
                setRequest({ ...request, description: e.target.value })
              }
              placeholder="What is happening, and when did you notice it?"
              required
            />
            <div className="row">
              <div className="col">
                <label htmlFor="r-lights">Warning lights</label>
                <input
                  id="r-lights"
                  value={request.warning_lights}
                  onChange={(e) =>
                    setRequest({ ...request, warning_lights: e.target.value })
                  }
                  placeholder="e.g. check engine"
                />
              </div>
              <div className="col">
                <label htmlFor="r-noises">Noises</label>
                <input
                  id="r-noises"
                  value={request.noises}
                  onChange={(e) =>
                    setRequest({ ...request, noises: e.target.value })
                  }
                  placeholder="e.g. grinding"
                />
              </div>
            </div>
            <div className="row">
              <div className="col">
                <label htmlFor="r-odours">Odours</label>
                <input
                  id="r-odours"
                  value={request.odours}
                  onChange={(e) =>
                    setRequest({ ...request, odours: e.target.value })
                  }
                  placeholder="e.g. fuel smell"
                />
              </div>
              <div className="col">
                <label htmlFor="r-vib">Vibration</label>
                <input
                  id="r-vib"
                  value={request.vibration}
                  onChange={(e) =>
                    setRequest({ ...request, vibration: e.target.value })
                  }
                  placeholder="e.g. shudder"
                />
              </div>
            </div>
            <label htmlFor="r-conditions">Driving conditions</label>
            <input
              id="r-conditions"
              value={request.driving_conditions}
              onChange={(e) =>
                setRequest({ ...request, driving_conditions: e.target.value })
              }
              placeholder="e.g. city traffic, highway"
            />
            <Button className="mt" type="submit">
              Submit request
            </Button>
            <p className="hint">
              Your summary is informational only — not a diagnosis. Safety rules
              are checked automatically.
            </p>
          </form>
        </Card>
      </div>

      <Card
        className="mt"
        title="Service requests"
        icon={ClipboardList}
        action={
          <Badge tone="blue">{requests.length} total</Badge>
        }
      >
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>Summary</th>
                <th>Status</th>
                <th>Rating</th>
                <th>Created</th>
                {isStaff && <th>Action</th>}
              </tr>
            </thead>
            <tbody>
              {loading &&
                Array.from({ length: 3 }).map((_, i) => (
                  <tr key={i}>
                    <td colSpan={6}>
                      <Skeleton height={14} />
                    </td>
                  </tr>
                ))}
              {requests.map((r) => (
                <tr key={r.id}>
                  <td className="mono">{r.id}</td>
                  <td style={{ maxWidth: 480 }}>{r.summary || r.description}</td>
                  <td>
                    <Badge tone={STATUS_TONE[r.status] || "blue"}>
                      {r.status.replace("_", " ")}
                    </Badge>
                  </td>
                  <td>{ratingCell(r)}</td>
                  <td className="muted text-sm">
                    {new Date(r.created_at).toLocaleString()}
                  </td>
                  {isStaff && (
                    <td>
                      <select
                        value={r.status}
                        onChange={(e) => setStatus(r.id, e.target.value)}
                        style={{ width: 150 }}
                        aria-label={`Status for request ${r.id}`}
                      >
                        {[
                          "submitted",
                          "triaged",
                          "in_progress",
                          "completed",
                          "cancelled",
                        ].map((s) => (
                          <option key={s} value={s}>
                            {s.replace("_", " ")}
                          </option>
                        ))}
                      </select>
                    </td>
                  )}
                </tr>
              ))}
              {!loading && !requests.length && (
                <tr>
                  <td colSpan={6}>
                    <EmptyState
                      icon={ClipboardList}
                      title="No service requests yet"
                      hint="Use the guided intake form to report a concern."
                    />
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
