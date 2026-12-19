import { PartnerCards, PartnerTool, Checks, Results } from "./Partners";
import { Gate, Team, Brand } from "./Accounts";
import { LogOut } from "lucide-react";
import React, { useState as use, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  CalendarDays,
  BookOpen,
  Handshake,
  Settings,
  Plus,
  ArrowUp,
  ChevronRight,
  ChevronDown,
  Check,
  Clock3,
  Users,
  Wallet,
  CalendarCheck,
  ArrowUpRight,
  X,
  PanelLeft,
  Sparkles,
  FolderOpen,
  ChartNoAxesCombined,
  CalendarRange,
  ClipboardList,
  MessagesSquare,
  Search,
  Trash2,
  Sun,
  Network,
  Activity,
  Settings2,
  School,
} from "lucide-react";
import "@fontsource-variable/dm-sans";
import "@fontsource-variable/manrope";
import "./style.css";
import { Campus, Poster } from "./Art";
const roles = {
  organizer: ["Organizer", FolderOpen, "#ffdfc2", "#ae4b16"],
  statistics: ["Statistics", ChartNoAxesCombined, "#d9e8ff", "#2a5ca3"],
  calendar: ["Calendar", CalendarRange, "#e6e0ff", "#6a50ba"],
  event_planner: ["Event Planner", CalendarCheck, "#ffdfce", "#b64b22"],
  sponsor_finder: ["Sponsor Finder", Handshake, "#d3efdf", "#177653"],
  handoff: ["Officer Handoff", ClipboardList, "#faebbf", "#986013"],
  onboarding: ["Onboarding", MessagesSquare, "#f8dbeb", "#ac427b"],
};
const nav = [
  ["Overview", LayoutDashboard],
  ["Events", CalendarDays],
  ["Agent activity", Activity],
  ["Knowledge base", BookOpen],
  ["Sponsors", Handshake],
  ["Agent library", Network],
];
const date = (d, opt = { month: "short", day: "numeric" }) =>
  new Date(d.replace(" ", "T")).toLocaleDateString("en-US", opt);
const time = (d) =>
  new Date(d.replace(" ", "T")).toLocaleTimeString("en-US", {
    hour: "numeric",
    minute: "2-digit",
  });
const local = (d) =>
  new Date(+d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
const future = (n, h = 17) => {
  let d = new Date();
  d.setDate(d.getDate() + n);
  d.setHours(h, 0);
  return local(d);
};
const samples = [
  "Design & Coffee",
  "AI Builders Workshop",
  "Founder Mixer",
].map((goal, i) => ({
  goal,
  start: future([3, 8, 15][i], i === 1 ? 16 : 18),
  location: ["Student Union", "Innovation Lab", "Campus Center"][i],
  people: [35, 60, 85][i],
  budget: [200, 650, 1000][i],
  id: "sample" + i,
  sample: true,
  poster: i,
}));
const examples = [
  ["event_planner", "Created a plan for Design & Coffee", "4 min ago"],
  ["calendar", "Checked for scheduling conflicts", "12 min ago"],
  ["sponsor_finder", "Matched 3 potential sponsors", "28 min ago"],
  ["statistics", "Calculated attendance costs", "1 hr ago"],
];
const money = (n) =>
  "$" + Number(n).toLocaleString("en-US", { maximumFractionDigits: 2 });
function saved(k, init) {
  let [v, set] = use(
    () => JSON.parse(localStorage.getItem(k) ?? "null") ?? init,
  );
  return [
    v,
    (x) => {
      localStorage.setItem(k, JSON.stringify(x));
      set(x);
    },
  ];
}
async function api(path, body, method = "POST") {
  let res = await fetch(
    "/api/" + path,
    body || method !== "POST"
      ? {
          method,
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  let data = await res.json();
  if (res.status === 401 && path !== "login") location.reload();
  if (!res.ok) throw Error(data.detail || "Please try again");
  return data;
}
function Badge({ role }) {
  let [, Icon, bg, color] = roles[role] || ["", Sparkles, "#ffeadb", "#a94418"];
  return (
    <span className="badge" style={{ background: bg, color }}>
      <Icon size={19} />
    </span>
  );
}
function Metric({ icon: Icon, label, value, index, onClick, events }) {
  let colors = ["#ea6b38", "#8664cc", "#258563"],
    c = colors[index],
    amounts = events.map((e) => [1, e.people, e.budget][index]),
    total = amounts.reduce((x, y) => x + y, 0) || 1,
    sum = 0,
    line =
      "M0 39" +
      amounts
        .map((x, i) => {
          sum += x;
          return (
            " L" +
            (96 * (i + 1)) / amounts.length +
            " " +
            (39 - (35 * sum) / total)
          );
        })
        .join("") +
      (!amounts.length ? " L96 39" : "");
  return (
    <button className="metric card" onClick={onClick}>
      <div>
        <span>
          <Icon size={17} />
          {label}
        </span>
        <strong>{value}</strong>
      </div>
      <svg viewBox="-2 -2 100 46" aria-hidden="true">
        <defs>
          <linearGradient id={"g" + index} x2="0" y2="1">
            <stop stopColor={c} stopOpacity=".25" />
            <stop offset="1" stopColor={c} stopOpacity="0" />
          </linearGradient>
        </defs>
        <path d={line + "V44H0Z"} fill={"url(#g" + index + ")"} />
        <path
          d={line}
          stroke={c}
          strokeWidth="2.4"
          strokeLinejoin="round"
          strokeLinecap="round"
          fill="none"
        />
      </svg>
    </button>
  );
}
function Tool({ role }) {
  let [q, Q] = use(""),
    [out, O] = use(""),
    [loading, L] = use(false);
  async function ask(text) {
    L(true);
    try {
      O((await api("tool", { role, text })).text);
    } catch (e) {
      O(e.message);
    } finally {
      L(false);
    }
  }
  useEffect(() => {
    ask("help");
  }, [role]);
  return (
    <>
      {loading ? (
        <div className="tool-loading" role="status" aria-live="polite">
          <span className="loading-orbit" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
          <span>
            <b>Working on your request</b>
            <small>The result will appear here.</small>
          </span>
          <span className="loading-dots" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
        </div>
      ) : out ? (
        <section className="tool-result" aria-live="polite">
          <div>
            <b>Result</b>
            <small>From {roles[role]?.[0] || role.replaceAll("_", " ")}</small>
          </div>
          <pre>{out}</pre>
        </section>
      ) : null}
      <textarea
        placeholder="Enter a question or formatted records…"
        value={q}
        onChange={(e) => Q(e.target.value)}
      />
      <div className="actions">
        <button className="secondary" onClick={() => ask("help")}>
          Help
        </button>
        <button
          className="secondary"
          onClick={() => ask(role === "handoff" ? "demo president" : "demo")}
        >
          Try example
        </button>
        <button
          className="primary"
          disabled={loading || !q.trim()}
          onClick={() => ask(q)}
        >
          {loading ? "Working…" : "Run tool"} <ArrowUpRight size={16} />
        </button>
      </div>
    </>
  );
}
function App({ initial }) {
  let [page, P] = use("Overview"),
    [modal, M] = use(null),
    [data, D] = use({ jobs: {}, roles: Object.keys(roles), tools: {} }),
    [menu, U] = use(false),
    [q, Q] = use(""),
    user = data.user || initial,
    manager = ["President", "Admin"].includes(user.role),
    canApprove = manager || user.role === "Eboard",
    club = data.club || "Club Ops",
    [sample, S] = saved("samples", true),
    approved = data.approved || {},
    [busy, B] = use(false),
    [error, E] = use(""),
    [search, F] = use(""),
    [offline, O] = use(false),
    [compact, K] = use(false);
  let all = Object.entries(data.jobs)
      .reverse()
      .map(([id, j], i) => ({ ...j, id, poster: i % 4 })),
    events = [
      ...all.filter((j) => approved[j.id]),
      ...(sample ? samples : []),
    ].sort((a, b) => a.start.localeCompare(b.start)),
    upcoming = events.filter(
      (e) => new Date(e.start.replace(" ", "T")) >= new Date(),
    ),
    live = data.ready && !offline,
    active = all.find((j) => j.id === modal?.id) || modal?.sample;
  async function refresh() {
    try {
      const next = await api("state");
      if (next.user.id !== initial.id || next.user.role !== initial.role) {
        location.reload();
        return;
      }
      D(next);
      O(false);
    } catch {
      O(true);
    }
  }
  useEffect(() => {
    refresh();
    let id = setInterval(refresh, 2000);
    let esc = (e) => {
      if (e.key === "Escape") {
        M(null);
        U(false);
      }
    };
    window.addEventListener("keydown", esc);
    return () => {
      clearInterval(id);
      window.removeEventListener("keydown", esc);
    };
  }, []);
  function open(x) {
    E("");
    M(x);
    U(false);
  }
  function go(name) {
    P(name);
    U(false);
    M(null);
    F("");
  }
  function plan(text = "", item) {
    let n = text.match(
        /(\d+)\s*(?:students|people|attendees|guests|members|seats)/i,
      ),
      b = text.match(/\$([\d,]+)/),
      dt = text.match(/\d{4}-\d\d-\d\d/);
    open({
      title: "Plan an event",
      plan: true,
      goal:
        item?.goal ||
        text
          .replace(/^(plan|organize|create|host) (an? )?/i, "")
          .split(/ for \d| with \$| on \d|,|\$/i)[0]
          .trim(),
      people: item?.people || n?.[1] || 60,
      budget: item?.budget ?? b?.[1].replaceAll(",", "") ?? 500,
      start:
        item?.start.replace(" ", "T") || (dt ? dt[0] + "T17:00" : future(30)),
      edit: item?.id,
    });
  }
  async function submit(e) {
    e.preventDefault();
    let f = Object.fromEntries(new FormData(e.target));
    B(true);
    E("");
    try {
      let records = events
        .filter((j) => j.id !== modal.edit)
        .map(
          (j) => "BUSY " + j.goal + " | " + j.start.replace("T", " ") + " | 90",
        );
      let text = [
        "PLAN " +
          [f.goal, f.when.replace("T", " "), f.people, f.budget].join(" | "),
        ...records,
        f.notes.trim(),
      ]
        .filter(Boolean)
        .join("\n");
      let partners = Object.fromEntries(
        Object.entries(f)
          .filter(([k]) => k.startsWith("partner_"))
          .map(([k, v]) => [k.slice(8), v]),
      );
      let r = await api("plan", { text, partners });
      await refresh();
      Q("");
      open({ id: r.id, title: "Event proposal" });
    } catch (err) {
      E(err.message);
    } finally {
      B(false);
    }
  }
  async function deleteProposal(item) {
    if (
      !window.confirm(
        `Delete the proposal “${item.goal}”? This removes it from the club dashboard.`,
      )
    )
      return;
    try {
      await api("proposal/" + encodeURIComponent(item.id), null, "DELETE");
    } catch (err) {
      E(err.message);
      return;
    }
    await refresh();
    M(null);
  }
  const show = (e) =>
    open({
      id: e.id,
      sample: e.sample ? e : null,
      title: e.sample ? "Sample event" : "Event proposal",
    });
  const tool = (r) =>
    open({ title: roles[r]?.[0] || r.replaceAll("_", " "), role: r });
  const eventRow = (e) => (
    <button className="event row" key={e.id} onClick={() => show(e)}>
      <Poster i={e.poster} />
      <div className="grow">
        <b>{e.goal}</b>
        <small>
          <CalendarDays size={14} />
          {date(e.start)} · {time(e.start)}
        </small>
      </div>
      <span className="capacity">
        <Users size={15} />
        {e.people}
      </span>
      <ChevronRight size={17} />
    </button>
  );
  const activity = all
    .flatMap((j) => j.steps.map((s) => ({ ...s, j })))
    .sort((a, b) => b.at.localeCompare(a.at));
  const activityRow = ({ role, text, at, j, ago }, i) => (
    <button
      key={i}
      className="row activity"
      onClick={() => (j ? show(j) : tool(role))}
    >
      <Badge role={role} />
      <div className="grow">
        <b>{roles[role][0]}</b>
        <small>{j ? j.goal : text}</small>
      </div>
      <time>{ago || date(at) + " · " + time(at)}</time>
    </button>
  );
  const feed = activity.length
    ? activity
    : sample
      ? examples.map(([role, text, ago]) => ({ role, text, ago }))
      : [];
  const panel = (title, dest, content) => (
    <section className="card panel">
      <div className="panelhead">
        <h2>{title}</h2>
        {dest && (
          <button className="link" onClick={() => go(dest)}>
            View all <ArrowUpRight size={15} />
          </button>
        )}
      </div>
      {content.length ? (
        content
      ) : (
        <p className="empty">No {title.toLowerCase()} yet.</p>
      )}
    </section>
  );
  const newBtn = (
    <button className="primary" onClick={() => plan()}>
      <Plus size={18} />
      New event
    </button>
  );
  const settings = () => open({ title: "Workspace settings", settings: true });
  return (
    <div
      className={
        "shell " + (compact ? "compact " : "") + (menu ? "mobile" : "")
      }
    >
      {menu && (
        <button
          className="shade"
          aria-label="Close sidebar"
          onClick={() => U(false)}
        />
      )}
      <aside>
        <Brand />
        <button className="workspace" onClick={settings}>
          <span className="clubicon">
            <School size={19} />
          </span>
          <div className="grow">
            <b>{club}</b>
            <small>Club workspace</small>
          </div>
          <ChevronDown size={16} />
        </button>
        <label>Workspace</label>
        {nav.map(([n, I], i) => (
          <React.Fragment key={n}>
            {i === 3 && <label>Resources</label>}
            <button
              className={"nav " + (page === n ? "selected" : "")}
              onClick={() => go(n)}
            >
              <I size={19} />
              {n}
            </button>
          </React.Fragment>
        ))}
        <div className="bottom">
          <button className="band" onClick={() => go("Agent activity")}>
            <i className={live ? "on" : ""} />
            <span>BAND {live ? "connected" : "offline"}</span>
          </button>
          {manager && (
            <button
              className="nav"
              onClick={() => open({ title: "Manage team", team: true })}
            >
              <Users size={18} />
              Manage team
            </button>
          )}
          <button className="nav" onClick={settings}>
            <Settings size={18} />
            Settings
          </button>
          <button className="profile" onClick={settings}>
            <span>{user.name[0].toUpperCase()}</span>
            <div>
              <b>{user.name}</b>
              <small>{user.role}</small>
            </div>
            <Settings2 size={16} />
          </button>
        </div>
      </aside>
      <div className="main">
        <header>
          <button
            className="bare"
            aria-label="Toggle sidebar"
            onClick={() => (innerWidth < 860 ? U(!menu) : K(!compact))}
          >
            <PanelLeft size={19} />
          </button>
          <span className="divider" />
          <span className="crumb">{club}</span>
          <ChevronRight className="crumb" size={15} />
          <b>{page}</b>
          <div className="grow" />
          {sample && (
            <button className="sample" onClick={settings}>
              Sample data
            </button>
          )}
          {newBtn}
        </header>
        <main>
          {page === "Overview" ? (
            <>
              <section className="hero">
                <Campus />
                <div className="intro">
                  <div className="today">
                    <Sun size={17} />
                    {date(local(new Date()), {
                      weekday: "long",
                      month: "long",
                      day: "numeric",
                    })}
                  </div>
                  <h1>
                    Good{" "}
                    {new Date().getHours() < 12
                      ? "morning"
                      : new Date().getHours() < 18
                        ? "afternoon"
                        : "evening"}
                    , {user.name.split(" ")[0]}!
                  </h1>
                  <p>What would you like to plan today?</p>
                  <form
                    className="prompt"
                    onSubmit={(e) => {
                      e.preventDefault();
                      plan(q);
                    }}
                  >
                    <Sparkles size={20} />
                    <input
                      aria-label="Plan with Club Ops"
                      value={q}
                      onChange={(e) => Q(e.target.value)}
                      placeholder="Plan a workshop for 60 students with $500…"
                    />
                    <button aria-label="Review event">
                      <ArrowUp size={21} />
                    </button>
                  </form>
                </div>
              </section>
              <div className="stats">
                {[
                  [CalendarDays, "Upcoming events", upcoming.length],
                  [
                    Users,
                    "Planned attendees",
                    upcoming.reduce((a, j) => a + j.people, 0),
                  ],
                  [
                    Wallet,
                    "Planned budget",
                    money(upcoming.reduce((a, j) => a + j.budget, 0)),
                  ],
                ].map(([icon, label, value], i) => (
                  <Metric
                    key={i}
                    {...{
                      icon,
                      label,
                      value,
                      events: upcoming,
                      index: i,
                      onClick: () => go("Events"),
                    }}
                  />
                ))}
              </div>
              {all.some((j) => !approved[j.id]) && (
                <button
                  className="notice"
                  onClick={() => show(all.find((j) => !approved[j.id]))}
                >
                  <Sparkles size={17} />
                  Latest proposal · {all.find((j) => !approved[j.id]).goal}
                  <ChevronRight size={16} />
                </button>
              )}
              <div className="grid">
                {panel(
                  "Upcoming events",
                  "Events",
                  upcoming.slice(0, 3).map(eventRow),
                )}
                {panel(
                  "Agent activity",
                  "Agent activity",
                  feed.slice(0, 4).map(activityRow),
                )}
              </div>
            </>
          ) : (
            <>
              <div className="title">
                <h1>{page}</h1>
              </div>
              {page === "Events" && (
                <div className="grid">
                  {panel("Event calendar", null, events.map(eventRow))}
                  {panel(
                    "Proposals",
                    null,
                    all.filter((j) => !approved[j.id]).map(eventRow),
                  )}
                </div>
              )}
              {page === "Agent activity" && (
                <>
                  {panel(
                    activity.length
                      ? "BAND workflow history"
                      : "Agent activity",
                    null,
                    feed.map(activityRow),
                  )}
                </>
              )}
              {page === "Agent library" && (
                <>
                  <div className="search">
                    <Search size={18} />
                    <input
                      placeholder="Search agents and tools"
                      value={search}
                      onChange={(e) => F(e.target.value)}
                    />
                  </div>
                  <div className="library">
                    <PartnerCards
                      partners={data.partners}
                      open={open}
                      search={search}
                    />
                    {[
                      ...Object.keys(roles),
                      ...Object.keys(data.tools).filter((r) => !roles[r]),
                    ]
                      .filter((r) =>
                        (r.replaceAll("_", " ") + " " + data.tools[r])
                          .toLowerCase()
                          .includes(search.toLowerCase()),
                      )
                      .map((r) => (
                        <button
                          key={r}
                          className="card lib"
                          onClick={() => tool(r)}
                        >
                          <Badge role={r} />
                          <h2>{roles[r]?.[0] || r.replaceAll("_", " ")}</h2>
                          <p>
                            {data.tools[r] ||
                              "Build an incoming officer checklist."}
                          </p>
                          <span className="link">
                            Open tool <ArrowUpRight size={15} />
                          </span>
                        </button>
                      ))}
                  </div>
                </>
              )}
              {["Knowledge base", "Sponsors"].includes(page) && (
                <div className="card work">
                  {page === "Sponsors" && data.partners && (
                    <>
                      <h2>Research new leads</h2>
                      <PartnerTool
                        api={api}
                        id="fund"
                        agent={data.partners.fund}
                      />
                      <hr />
                    </>
                  )}
                  <h2>
                    {page === "Sponsors"
                      ? "Find a sponsor match"
                      : "Organize club notes"}
                  </h2>
                  <p>
                    Use public or fictional information only. These tools run
                    locally.
                  </p>
                  <Tool
                    role={page === "Sponsors" ? "sponsor_finder" : "organizer"}
                  />
                  {page === "Knowledge base" && (
                    <div className="actions">
                      <button
                        className="secondary"
                        onClick={() => tool("onboarding")}
                      >
                        Ask about notes
                      </button>
                      <button
                        className="secondary"
                        onClick={() => tool("fact_checker")}
                      >
                        Check a claim
                      </button>
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </main>
      </div>
      {modal && (
        <div className="overlay" onClick={() => !busy && M(null)}>
          <section
            role="dialog"
            aria-modal="true"
            className="dialog"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="panelhead">
              <h2>{modal.title}</h2>
              <button
                className="bare"
                aria-label="Close"
                onClick={() => M(null)}
              >
                <X size={21} />
              </button>
            </div>
            {modal.team && manager && <Team api={api} user={user} />}
            {modal.settings && (
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  let f = new FormData(e.target);
                  if (manager)
                    try {
                      await api("team", {
                        action: "rename",
                        club: f.get("club"),
                      });
                      await refresh();
                    } catch (x) {
                      E(x.message);
                      return;
                    }
                  S(f.has("sample"));
                  M(null);
                }}
              >
                <label>
                  Club name
                  <input
                    name="club"
                    disabled={!manager}
                    required
                    defaultValue={club}
                    maxLength={38}
                  />
                </label>
                <label className="check">
                  <input
                    type="checkbox"
                    name="sample"
                    defaultChecked={sample}
                  />
                  Show fictional events and sample activity
                </label>
                <p>
                  Sample events are included in conflict checks when enabled.
                  Approvals are shared with the club. This preference stays in
                  this browser.
                </p>
                {error && <p role="alert">{error}</p>}
                <div className="actions">
                  <button className="primary">Save changes</button>
                  <button
                    type="button"
                    className="secondary"
                    onClick={async () => {
                      try {
                        await api("logout", {});
                        location.reload();
                      } catch (x) {
                        E(x.message);
                      }
                    }}
                  >
                    <LogOut size={16} />
                    Sign out
                  </button>
                </div>
              </form>
            )}
            {modal.plan && (
              <form onSubmit={submit}>
                <label>
                  Event name or goal
                  <input
                    autoFocus
                    name="goal"
                    required
                    maxLength={100}
                    pattern="[^|]+"
                    defaultValue={modal.goal}
                    placeholder="Robotics workshop"
                  />
                </label>
                <label>
                  Preferred date and time
                  <input
                    name="when"
                    type="datetime-local"
                    min={local(new Date())}
                    required
                    defaultValue={modal.start}
                  />
                </label>
                <div className="pair">
                  <label>
                    Attendance
                    <input
                      name="people"
                      type="number"
                      min="1"
                      max="999999"
                      required
                      defaultValue={modal.people}
                    />
                  </label>
                  <label>
                    Budget ($)
                    <input
                      name="budget"
                      type="number"
                      min="0"
                      step=".01"
                      required
                      defaultValue={modal.budget}
                    />
                  </label>
                </div>
                <details>
                  <summary>Past events, conflicts & sponsor leads</summary>
                  <p>Optional · one record per line. Use the formats below.</p>
                  <textarea
                    name="notes"
                    placeholder={
                      "PAST Social | 60 | 45 | 180\nBUSY Board meeting | 2027-04-15 17:30 | 60\nLEAD Circuit Co | robotics education"
                    }
                  />
                </details>
                <Checks partners={data.partners} />
                <p>
                  Shares this brief and calendar conflicts with your BAND room.
                  Only use public or fictional data. No bookings or outreach.
                </p>
                {error && <p role="alert">{error}</p>}
                <button className="primary" disabled={!live || busy}>
                  {!live
                    ? "BAND offline"
                    : busy
                      ? "Sending…"
                      : "Plan with BAND"}
                  <ArrowUpRight size={17} />
                </button>
              </form>
            )}
            {modal.partner && (
              <PartnerTool
                api={api}
                id={modal.partner}
                agent={data.partners[modal.partner]}
              />
            )}
            {modal.role && <Tool role={modal.role} />}
            {active && (
              <>
                <h1>{active.goal}</h1>
                <p>
                  {date(active.start, {
                    month: "long",
                    day: "numeric",
                    year: "numeric",
                  })}{" "}
                  · {time(active.start)} · {active.people} seats ·{" "}
                  {money(active.budget)}
                </p>
                {active.location && <p>{active.location}</p>}
                {!active.sample && (
                  <>
                    <div className="status">
                      {active.steps.length} of 7 agents ·{" "}
                      {active.state === "running" &&
                      Date.now() - Date.parse(active.created) > 90000
                        ? "Delayed — check BAND"
                        : active.state}
                    </div>
                    <Results
                      job={active}
                      partners={data.partners}
                      open={open}
                    />
                    {data.roles.map((r, i) => (
                      <details
                        key={r}
                        className="step"
                        open={i === 6 && active.state === "complete"}
                      >
                        <summary>
                          <Badge role={r} />
                          {roles[r][0]}
                          {active.steps[i] ? (
                            <Check size={17} />
                          ) : (
                            <Clock3 size={16} />
                          )}
                        </summary>
                        <pre>
                          {active.steps[i]?.text ||
                            "Waiting for the previous step."}
                        </pre>
                      </details>
                    ))}
                  </>
                )}
                <div className="actions">
                  {!active.sample && active.state !== "running" && (
                    <button
                      className="secondary danger"
                      onClick={() => deleteProposal(active)}
                    >
                      <Trash2 size={16} /> Delete proposal
                    </button>
                  )}
                  <button
                    className="secondary"
                    onClick={() => plan("", active)}
                  >
                    Revise plan
                  </button>
                  {error && <p role="alert">{error}</p>}
                  {active.state === "complete" && !canApprove && (
                    <small>Approval requires Eboard, President or Admin.</small>
                  )}
                  {canApprove && active.state === "complete" && (
                    <button
                      className="primary"
                      onClick={async () => {
                        try {
                          await api("approval", {
                            id: active.id,
                            approved: !approved[active.id],
                          });
                          await refresh();
                        } catch (x) {
                          E(x.message);
                          return;
                        }
                        go("Events");
                      }}
                    >
                      {approved[active.id]
                        ? "Move to proposals"
                        : "Approve event"}
                    </button>
                  )}
                </div>
              </>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")).render(
  <Gate api={api}>{(user) => <App initial={user} />}</Gate>,
);
