import { useEffect, useState } from "react";
import { CalendarDays, CalendarClock, Package, Wrench } from "lucide-react";
import api, { currentUser, errText } from "../../services/api";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Modal,
  PageHeader,
  Skeleton,
  useToast,
} from "../../components";

function nextWeekday(offsetDays = 1) {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  while (d.getDay() === 0 || d.getDay() === 6) d.setDate(d.getDate() + 1);
  return d.toISOString().slice(0, 10);
}

const STATUS_TONE = {
  confirmed: "green",
  cancelled: "red",
  conflict: "red",
  proposed: "amber",
  completed: "blue",
};

export default function Iteration7Booking() {
  const user = currentUser();
  const isStaff = user && user.role !== "customer";
  const toast = useToast();
  const [day, setDay] = useState(nextWeekday());
  const [slots, setSlots] = useState([]);
  const [selected, setSelected] = useState(null);
  const [appointments, setAppointments] = useState([]);
  const [parts, setParts] = useState([]);
  const [vehicles, setVehicles] = useState([]);
  const [vehicleId, setVehicleId] = useState("");
  const [loading, setLoading] = useState(true);
  const [confirming, setConfirming] = useState(false);
  const [cancelTarget, setCancelTarget] = useState(null);
  const [busy, setBusy] = useState(false);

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
      toast.push("error", errText(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [day]);

  async function book() {
    if (!selected) return;
    setBusy(true);
    try {
      const r = await api.post("/api/appointments/proposals", {
        vehicle_id: vehicleId ? Number(vehicleId) : null,
        branch_id: selected.branch_id,
        service_type: "general",
        starts_at: selected.starts_at,
        duration_minutes: 60,
      });
      const ok = await api.post(`/api/appointments/${r.data.id}/confirm`);
      toast.push(
        "success",
        `Appointment confirmed for ${new Date(ok.data.starts_at).toLocaleString()} (tech #${ok.data.technician_id}, bay #${ok.data.bay_id}).`,
        7000
      );
      setConfirming(false);
      load();
    } catch (err) {
      toast.push("error", errText(err));
    } finally {
      setBusy(false);
    }
  }

  async function act(id, action) {
    setBusy(true);
    try {
      await api.post(`/api/appointments/${id}/${action}`);
      toast.push("success", `Appointment ${action}ed.`);
      setCancelTarget(null);
      load();
    } catch (err) {
      toast.push("error", errText(err));
    } finally {
      setBusy(false);
    }
  }

  async function adjust(part, delta) {
    try {
      await api.post(`/api/parts/${part.id}/adjust`, {
        delta,
        reason: "manual adjustment",
      });
      toast.push(
        "success",
        `${part.name}: stock ${part.stock_qty} → ${part.stock_qty + delta}.`
      );
      load();
    } catch (err) {
      toast.push("error", errText(err));
    }
  }

  return (
    <div>
      <PageHeader
        icon={CalendarDays}
        title="Bookings & inventory"
        description="Pick an open slot, confirm with a transactional re-check — no double bookings — and keep parts stock audited."
      />

      <div className="grid two">
        <Card title="Availability" icon={CalendarClock}>
          <div className="row">
            <label className="plain" htmlFor="bk-day">
              Date
            </label>
            <input
              id="bk-day"
              type="date"
              value={day}
              onChange={(e) => setDay(e.target.value)}
              style={{ width: 180 }}
            />
          </div>

          <div className="row mt">
            {loading &&
              Array.from({ length: 4 }).map((_, i) => (
                <Skeleton key={i} height={58} width={120} />
              ))}
            {slots.map((s, i) => (
              <button
                key={i}
                type="button"
                className={`slot ${selected === s ? "selected" : ""}`}
                onClick={() => setSelected(s)}
                aria-pressed={selected === s}
              >
                <span className="slot-time">
                  {new Date(s.starts_at).toLocaleTimeString([], {
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                </span>
                <div className="slot-meta">
                  tech #{s.technician_id} · bay #{s.bay_id}
                </div>
              </button>
            ))}
            {!loading && !slots.length && (
              <span className="muted text-sm">
                No open slots on this date — try another day.
              </span>
            )}
          </div>

          {selected && (
            <div className="mt">
              {vehicles.length > 0 && (
                <>
                  <label htmlFor="bk-vehicle">Vehicle</label>
                  <select
                    id="bk-vehicle"
                    value={vehicleId}
                    onChange={(e) => setVehicleId(e.target.value)}
                  >
                    <option value="">Select…</option>
                    {vehicles.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.make} {v.model} ({v.year})
                      </option>
                    ))}
                  </select>
                </>
              )}
              <Button
                className="mt"
                variant="success"
                onClick={() => setConfirming(true)}
              >
                Book {new Date(selected.starts_at).toLocaleString()}
              </Button>
            </div>
          )}
        </Card>

        <Card
          title="Appointments"
          icon={CalendarDays}
          action={<Badge tone="blue">{appointments.length}</Badge>}
        >
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>When</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {loading &&
                  Array.from({ length: 3 }).map((_, i) => (
                    <tr key={i}>
                      <td colSpan={4}>
                        <Skeleton height={14} />
                      </td>
                    </tr>
                  ))}
                {appointments.map((a) => (
                  <tr key={a.id}>
                    <td className="mono">{a.id}</td>
                    <td>{new Date(a.starts_at).toLocaleString()}</td>
                    <td>
                      <Badge tone={STATUS_TONE[a.status] || "blue"}>
                        {a.status}
                      </Badge>
                    </td>
                    <td>
                      <div className="row">
                        {a.status === "proposed" && (
                          <Button
                            size="sm"
                            variant="success"
                            onClick={() => act(a.id, "confirm")}
                          >
                            Confirm
                          </Button>
                        )}
                        {a.status === "confirmed" && (
                          <>
                            <Button
                              size="sm"
                              variant="danger"
                              onClick={() => setCancelTarget(a)}
                            >
                              Cancel
                            </Button>
                            {isStaff && (
                              <Button
                                size="sm"
                                variant="ghost"
                                onClick={() => act(a.id, "complete")}
                              >
                                Complete
                              </Button>
                            )}
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {!loading && !appointments.length && (
                  <tr>
                    <td colSpan={4}>
                      <EmptyState
                        icon={CalendarDays}
                        title="No appointments"
                        hint="Pick an open slot to book the first one."
                      />
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      <Card
        className="mt"
        title="Parts inventory"
        icon={Package}
        action={<Badge tone="blue">{parts.length} parts</Badge>}
      >
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Part</th>
                <th>Compatible</th>
                <th>Stock</th>
                <th>Reorder at</th>
                {isStaff && <th>Adjust</th>}
              </tr>
            </thead>
            <tbody>
              {loading &&
                Array.from({ length: 3 }).map((_, i) => (
                  <tr key={i}>
                    <td colSpan={5}>
                      <Skeleton height={14} />
                    </td>
                  </tr>
                ))}
              {parts.map((p) => (
                <tr key={p.id}>
                  <td>
                    <strong>{p.name}</strong>
                    <div className="mono muted text-xs">{p.part_number}</div>
                  </td>
                  <td className="muted">
                    {(p.compatible_models || []).join(", ") || "universal"}
                  </td>
                  <td>
                    <Badge tone={p.stock_qty <= p.reorder_level ? "red" : "green"}>
                      {p.stock_qty}
                    </Badge>
                  </td>
                  <td className="muted">{p.reorder_level}</td>
                  {isStaff && (
                    <td>
                      <div className="row">
                        <Button size="sm" onClick={() => adjust(p, 1)}>
                          +1
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => adjust(p, -1)}
                        >
                          −1
                        </Button>
                      </div>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Modal
        open={confirming}
        title="Confirm booking"
        confirmLabel="Book & confirm"
        busy={busy}
        onConfirm={book}
        onClose={() => setConfirming(false)}
      >
        You’re about to book{" "}
        <strong>{selected && new Date(selected.starts_at).toLocaleString()}</strong>
        {vehicleId ? " for the selected vehicle" : ""}. Availability is
        re-checked transactionally — if the slot was taken, you’ll see a clear
        error instead of a double booking.
      </Modal>

      <Modal
        open={!!cancelTarget}
        title="Cancel appointment"
        confirmLabel="Cancel appointment"
        danger
        busy={busy}
        onConfirm={() => act(cancelTarget.id, "cancel")}
        onClose={() => setCancelTarget(null)}
      >
        Cancel appointment <strong>#{cancelTarget?.id}</strong> at{" "}
        {cancelTarget &&
          new Date(cancelTarget.starts_at).toLocaleString()}
        ? This frees the slot for other customers.
      </Modal>
    </div>
  );
}
