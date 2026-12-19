import React, { useState, useEffect } from "react";
import { Campus } from "./Art";
import { ArrowRight, Copy, Trash2, UserPlus, LogOut } from "lucide-react";
const levels = ["Officer", "Eboard", "President", "Admin"];
export function Brand() {
  return (
    <div className="brand">
      <svg width="33" height="33" viewBox="0 0 36 36">
        {[0, 90, 180, 270].map((a) => (
          <path
            key={a}
            transform={"rotate(" + a + " 18 18)"}
            fill="#ed602d"
            d="M17 17H9a8 8 0 1 1 8-8Z"
          />
        ))}
      </svg>
      Club Ops
    </div>
  );
}
export function Gate({ api, children }) {
  const [session, set] = useState(null),
    [error, err] = useState(""),
    [busy, B] = useState(false),
    [mode, change] = useState("login");
  useEffect(() => {
    api("session")
      .then((s) => {
        set(s);
        if (s.setup) change("setup");
      })
      .catch(() => err("Could not reach Club Ops. Refresh to reconnect."));
  }, []);
  if (session?.user) return children(session.user);
  const setup = mode === "setup",
    join = mode === "join";
  async function submit(e) {
    e.preventDefault();
    B(true);
    err("");
    try {
      await api("login", {
        mode,
        ...Object.fromEntries(new FormData(e.currentTarget)),
      });
      location.reload();
    } catch (x) {
      err(x.message);
      B(false);
    }
  }
  return (
    <div className="auth">
      <section>
        <div className="scene">
          <Campus />
          <Brand />
        </div>
        <form onSubmit={submit} key={mode}>
          <h1>
            {!session
              ? "Club Ops"
              : setup
                ? "Set up your club"
                : join
                  ? "Join your club"
                  : "Welcome back"}
          </h1>
          {session && (
            <>
              <p>
                {setup
                  ? "Create the first Admin account for this workspace."
                  : join
                    ? "Use the email and invitation code from your club."
                    : "Sign in to your club workspace."}
              </p>
              {setup && (
                <label>
                  Club name
                  <input
                    name="club"
                    maxLength={38}
                    defaultValue={
                      localStorage.getItem("club")
                        ? JSON.parse(localStorage.getItem("club"))
                        : "Builders Club"
                    }
                    required
                  />
                </label>
              )}
              {(setup || join) && (
                <label>
                  Your name
                  <input
                    name="name"
                    autoComplete="name"
                    maxLength={50}
                    required
                  />
                </label>
              )}
              <label>
                Email
                <input
                  name="email"
                  type="email"
                  autoComplete="username"
                  placeholder="you@university.edu"
                  required
                />
              </label>
              {join && (
                <label>
                  Invitation code
                  <input name="code" autoComplete="off" required />
                </label>
              )}
              <label>
                Password
                <input
                  type="password"
                  autoComplete={
                    mode === "login" ? "current-password" : "new-password"
                  }
                  name="password"
                  placeholder={
                    mode === "login"
                      ? "Enter your password"
                      : "At least 12 characters"
                  }
                  minLength={mode === "login" ? 1 : 12}
                  maxLength={256}
                  required
                />
              </label>
              <button className="primary" disabled={busy}>
                {busy
                  ? "Please wait…"
                  : setup
                    ? "Create admin account"
                    : join
                      ? "Join workspace"
                      : "Sign in"}
                <ArrowRight size={18} />
              </button>
              {!setup && (
                <button
                  type="button"
                  className="link"
                  onClick={() => {
                    err("");
                    change(join ? "login" : "join");
                  }}
                >
                  {join
                    ? "Back to sign in"
                    : "Have an invitation? Join your club"}
                </button>
              )}
            </>
          )}
          {error && <p role="alert">{error}</p>}
        </form>
      </section>
    </div>
  );
}
export function Team({ api, user }) {
  const [team, T] = useState({ members: [], pending: [] }),
    [code, C] = useState(""),
    [error, E] = useState(""),
    [busy, B] = useState(false),
    [copied, K] = useState(false);
  async function refresh() {
    T(await api("team"));
  }
  useEffect(() => {
    refresh().catch((x) => E(x.message));
  }, []);
  async function act(body) {
    E("");
    B(true);
    try {
      let r = await api("team", body);
      if (r.code) {
        C(r.code);
        K(false);
      }
      if (body.action === "cancel") C("");
      await refresh();
    } catch (x) {
      E(x.message);
    } finally {
      B(false);
    }
  }
  const options = levels.map((r) => <option key={r}>{r}</option>);
  return (
    <div className="team">
      <p>
        Officers can draft events and read notes. Eboard can also approve events
        and edit notes. Presidents and Admins have full access, including team
        management.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          act({
            action: "invite",
            ...Object.fromEntries(new FormData(e.currentTarget)),
          });
        }}
      >
        <label>
          Invite by email
          <input
            type="email"
            placeholder="officer@university.edu"
            name="email"
            required
          />
        </label>
        <label>
          Role<select name="role">{options}</select>
        </label>
        <button className="primary" disabled={busy}>
          <UserPlus size={16} />
          Create code
        </button>
      </form>
      {code && (
        <div className="invite">
          <b>Share this code privately</b>
          <p>Valid for one use within 24 hours. No email was sent.</p>
          <button
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(code);
                K(true);
              } catch {
                E("Select and copy the code manually.");
              }
            }}
          >
            <code>{code}</code>
            <Copy size={15} />
            {copied ? "Copied" : ""}
          </button>
        </div>
      )}
      {error && <p role="alert">{error}</p>}
      <h3>Club members</h3>
      {team.members.map((m) => (
        <div key={m.id} className="member">
          <div className="grow">
            <b>
              {m.name}
              {m.id === user.id ? " (you)" : ""}
            </b>
            <small>{m.email}</small>
          </div>
          {m.id === user.id ? (
            <b>{m.role}</b>
          ) : (
            <>
              <select
                disabled={busy}
                aria-label={"Role for " + m.email}
                value={m.role}
                onChange={(e) => {
                  if (
                    confirm("Change " + m.name + " to " + e.target.value + "?")
                  )
                    act({ action: "role", id: m.id, role: e.target.value });
                }}
              >
                {options}
              </select>
              <button
                disabled={busy}
                aria-label={"Remove " + m.email}
                onClick={() =>
                  confirm("Remove " + m.name + " and sign them out?") &&
                  act({ action: "remove", id: m.id })
                }
              >
                <Trash2 size={17} />
              </button>
            </>
          )}
        </div>
      ))}
      {team.pending.length > 0 && <h3>Pending invitations</h3>}
      {team.pending.map((m) => (
        <div key={m.email} className="member">
          <div className="grow">
            {m.email}
            <small>{m.role}</small>
          </div>
          <button
            className="link"
            disabled={busy}
            onClick={() => act({ action: "cancel", email: m.email })}
          >
            Revoke
          </button>
        </div>
      ))}
    </div>
  );
}
