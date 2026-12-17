import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  CalendarCheck,
  Car,
  CheckCircle2,
  Lock,
  Package,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  TriangleAlert,
  Users,
  Wrench,
  Zap,
} from "lucide-react";

const FEATURES = [
  {
    icon: Car,
    title: "Vehicles & intake",
    text: "Customer profiles, vehicle ownership checks, and a guided symptom intake that structures what the driver notices.",
    tone: "",
  },
  {
    icon: BookOpen,
    title: "Document assistant",
    text: "Upload approved manuals, chunk and embed them, then ask questions with source citations — and honest abstention.",
    tone: "teal",
  },
  {
    icon: Search,
    title: "Hybrid search",
    text: "Keyword (BM25) and semantic retrieval fused with reciprocal-rank fusion, vehicle filters, and optional reranking.",
    tone: "violet",
  },
  {
    icon: ShieldCheck,
    title: "Safety first",
    text: "Deterministic red-flag rules run before any LLM. High-risk symptoms escalate to a human advisor — always.",
    tone: "amber",
  },
  {
    icon: Users,
    title: "Agent proposals",
    text: "A LangGraph workflow coordinates seven specialist agents into a structured proposal. Agents propose; the backend validates.",
    tone: "violet",
  },
  {
    icon: CalendarCheck,
    title: "Bookings",
    text: "Skill- and bay-aware availability, transactional confirmation with double-booking rechecks, rescheduling, and cancellation.",
    tone: "teal",
  },
  {
    icon: Package,
    title: "Inventory",
    text: "Parts catalogue with stock levels, reorder thresholds, compatibility, and audited manual adjustments.",
    tone: "",
  },
  {
    icon: BarChart3,
    title: "Analytics",
    text: "Operational KPIs, data-grounded narrative summaries, RAG and agent evaluation runs, and full audit visibility.",
    tone: "amber",
  },
];

const STEPS = [
  {
    title: "Describe the concern",
    text: "A driver reports symptoms through guided intake — warning lights, noises, odours, vibration, and driving conditions.",
  },
  {
    title: "AI assembles a proposal",
    text: "Retrieval, safety rules, and specialist agents produce a checklist, parts, and slot suggestions — each with its source.",
  },
  {
    title: "A human confirms",
    text: "An advisor reviews the proposal, books the appointment, and the backend re-checks availability before anything is confirmed.",
  },
];

function HeroMock() {
  return (
    <div className="hero-visual" aria-hidden="true">
      <div className="hv-bar">
        <span className="hv-dot" />
        <span className="hv-dot" />
        <span className="hv-dot" />
        <span className="hv-title">service proposal · request #1042</span>
      </div>
      <div className="hv-body">
        <div className="hv-pane">
          <div className="hv-label">Intake</div>
          <div className="hv-line">
            <Car />
            <span>2019 Toyota Corolla · 84,210 km</span>
          </div>
          <div className="hv-line hv-warn">
            <TriangleAlert />
            <span>Grinding noise when braking at low speed</span>
          </div>
          <div className="hv-line hv-warn">
            <ShieldAlert />
            <span>Safety rule matched: brake-system symptom</span>
          </div>
          <div className="hv-line hv-check">
            <CheckCircle2 />
            <span>Grounded in 3 manual citations</span>
          </div>
        </div>
        <div className="hv-pane">
          <div className="hv-label">Proposed checklist</div>
          <div className="hv-line hv-check">
            <CheckCircle2 />
            <span>Inspect front brake pads and rotors</span>
          </div>
          <div className="hv-line hv-check">
            <CheckCircle2 />
            <span>Measure pad thickness — replace below 3 mm</span>
          </div>
          <div className="hv-line hv-check">
            <CheckCircle2 />
            <span>Check brake fluid level and condition</span>
          </div>
          <div className="hv-line">
            <Wrench />
            <span>Parts: PADS-FR-204 · in stock (12)</span>
          </div>
          <div className="hv-line">
            <CalendarCheck />
            <span>Open slot: Tue 10:30 · bay #3 · tech #2</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function Landing({ user }) {
  return (
    <div className="landing">
      <section className="hero">
        <div className="hero-inner">
          <div className="hero-badge">
            <Sparkles />
            Capstone prototype · safety-first AI
          </div>
          <h1>
            Vehicle service management,{" "}
            <span className="gradient-text">powered by trustworthy AI</span>
          </h1>
          <p className="lede">
            Velocore AI combines a document-grounded assistant, deterministic
            safety rules, and multi-agent proposals — so advisors get faster
            answers without ever skipping the human check.
          </p>
          <div className="hero-cta">
            <Link to={user ? "/vehicles" : "/login"} className="btn lg">
              {user ? "Open the app" : "Sign in to the demo"}
              <ArrowRight />
            </Link>
            <a href="#features" className="btn lg ghost">
              Explore features
            </a>
          </div>
          <div className="hero-note">
            Demo accounts below · synthetic data · no real vehicles were harmed
          </div>
          <HeroMock />
        </div>

        <div className="stats-strip">
          <div className="item">
            <div className="num">8</div>
            <div className="cap">product iterations</div>
          </div>
          <div className="item">
            <div className="num">42</div>
            <div className="cap">API endpoints</div>
          </div>
          <div className="item">
            <div className="num">7</div>
            <div className="cap">specialist agents</div>
          </div>
          <div className="item">
            <div className="num">100%</div>
            <div className="cap">offline test suite</div>
          </div>
        </div>
      </section>

      <section className="section" id="features">
        <div className="section-head">
          <div className="eyebrow">Platform</div>
          <h2>Everything a service centre needs — with guardrails</h2>
          <p>
            From first symptom to final invoice, every step is grounded in
            approved documentation and checked by deterministic rules.
          </p>
        </div>
        <div className="features">
          {FEATURES.map((f) => (
            <div className={`feature ${f.tone}`} key={f.title}>
              <div className="f-icon">
                <f.icon />
              </div>
              <h3>{f.title}</h3>
              <p>{f.text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="section" id="how" style={{ paddingTop: 0 }}>
        <div className="section-head">
          <div className="eyebrow">How it works</div>
          <h2>Three steps, one human in the loop</h2>
        </div>
        <div className="steps">
          {STEPS.map((s, i) => (
            <div className="step" key={s.title}>
              <div className="step-num">{i + 1}</div>
              <h3>{s.title}</h3>
              <p>{s.text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="safety-band" id="safety">
        <div className="safety-inner">
          <div>
            <div className="eyebrow">Safety first</div>
            <h2>The AI never gets the last word</h2>
            <p>
              Deterministic red-flag rules run <strong>before</strong> any model
              is called. LLM output can never override them — high-risk symptoms
              always escalate to a qualified human.
            </p>
            <ul className="safety-list">
              <li>
                <CheckCircle2 />
                Rules evaluated before every LLM and agent call
              </li>
              <li>
                <CheckCircle2 />
                Escalations queued for advisor review with customer messaging
              </li>
              <li>
                <CheckCircle2 />
                Agents only propose — routes re-check permissions and inventory
              </li>
              <li>
                <CheckCircle2 />
                Full audit trail of every status change and adjustment
              </li>
            </ul>
          </div>
          <div className="safety-visual" aria-hidden="true">
            <div className="safety-rule">
              <span>Brake system symptoms</span>
              <span className="badge red">critical</span>
            </div>
            <div className="safety-rule">
              <span>Steering loss / vibration</span>
              <span className="badge red">critical</span>
            </div>
            <div className="safety-rule">
              <span>Fuel odour while driving</span>
              <span className="badge amber">high</span>
            </div>
            <div className="safety-rule">
              <span>Overheating indicators</span>
              <span className="badge amber">high</span>
            </div>
            <div className="safety-rule">
              <span>
                <Lock size={13} style={{ verticalAlign: "-2px", marginRight: 6 }} />
                LLM cannot clear an escalation
              </span>
              <span className="badge blue">enforced</span>
            </div>
          </div>
        </div>
      </section>

      <section className="cta-band">
        <div className="cta-inner">
          <h2>
            See it work on <span className="gradient-text">real workflows</span>
          </h2>
          <p>
            Sign in with a demo account and explore the assistant, safety
            escalations, bookings, and the manager dashboard — seeded with
            synthetic data.
          </p>
          <div className="hero-cta">
            <Link to={user ? "/vehicles" : "/login"} className="btn lg">
              <Zap />
              {user ? "Open the app" : "Launch demo"}
            </Link>
            {!user && (
              <Link to="/login" className="btn lg ghost">
                Create an account
              </Link>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
