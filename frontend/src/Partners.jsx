import React, { useState } from "react";
import { CloudSun, ReceiptText, Handshake, ArrowUpRight } from "lucide-react";
const info = {
  fund: [
    Handshake,
    "Find potential sponsors",
    "Describe the event, audience, location and funding goal. Verify sources before outreach.",
  ],
  weather: [
    CloudSun,
    "Check current weather",
    "Enter a city or airport code. Reports show current airport conditions, not a forecast.",
  ],
  invoice: [
    ReceiptText,
    "Audit vendor prices",
    "Enter anonymized quantities, previous and current prices, and deliveries. Omit billing and account details.",
  ],
};
export function PartnerCards({ partners = {}, search, open }) {
  return (
    <>
      {Object.entries(partners)
        .filter(([k, p]) =>
          (p.name + " " + info[k][1] + " " + p.seller)
            .toLowerCase()
            .includes(search.toLowerCase()),
        )
        .map(([k, p]) => {
          let [Icon, title] = info[k];
          return (
            <button
              className="card lib"
              key={k}
              onClick={() => open({ title: p.name, partner: k })}
            >
              <span className="badge partner">
                <Icon size={19} />
              </span>
              <h2>{title}</h2>
              <p>
                {p.name} · @{p.seller}
              </p>
              <span className="link">
                Open Agentverse tool <ArrowUpRight size={15} />
              </span>
            </button>
          );
        })}
    </>
  );
}
export function PartnerTool({ api, agent, id }) {
  const [text, set] = useState(""),
    [busy, B] = useState(false),
    [answer, A] = useState(""),
    [error, E] = useState("");
  async function send() {
    B(true);
    E("");
    A("");
    try {
      A((await api("partner", { key: id, text })).text);
    } catch (e) {
      E(e.message);
    } finally {
      B(false);
    }
  }
  return (
    <>
      <p>{info[id][2]}</p>
      <textarea
        aria-label="Partner prompt"
        maxLength={1200}
        placeholder={agent.example}
        value={text}
        onChange={(e) => set(e.target.value)}
        disabled={busy}
      />
      <p>
        Only the text above goes to{" "}
        <a
          href={
            "https://agentverse.ai/agents/details/" + agent.address + "/profile"
          }
          target="_blank"
          rel="noreferrer"
        >
          {agent.name}
        </a>{" "}
        by @{agent.seller}. Use public or fictional data.
      </p>
      <div className="actions">
        <button
          className="secondary"
          disabled={busy}
          onClick={() => set(agent.example)}
        >
          Fill example
        </button>
        <button
          className="primary"
          onClick={send}
          disabled={busy || !text.trim()}
        >
          {busy ? "Waiting for agent…" : "Send to agent"}
        </button>
      </div>
      {busy && (
        <div className="tool-loading" role="status" aria-live="polite">
          <span className="loading-orbit" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
          <span>
            <b>Waiting for {agent.name}</b>
            <small>
              The reply will appear here. This agent may take up to a minute.
            </small>
          </span>
          <span className="loading-dots" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
        </div>
      )}
      {error && <p role="alert">{error}</p>}
      {answer && (
        <section className="tool-result" aria-live="polite">
          <div>
            <b>Result</b>
            <small>From {agent.name}</small>
          </div>
          <pre>{answer}</pre>
        </section>
      )}
    </>
  );
}
export function Checks({ partners = {} }) {
  return (
    <details className="partners">
      <summary>Optional marketplace checks</summary>
      <p>
        Each selected agent receives only its own message. The club can see
        replies in the proposal. BAND receives a review reminder. Use public or
        fictional data.
      </p>
      {Object.entries(partners).map(([k, p]) => (
        <Check key={k} id={k} agent={p} />
      ))}
    </details>
  );
}
function Check({ id, agent }) {
  const [on, toggle] = useState(false);
  return (
    <div>
      <label className="check">
        <input
          type="checkbox"
          checked={on}
          onChange={(e) => toggle(e.target.checked)}
        />
        {agent.name} · @{agent.seller}
      </label>
      {on && (
        <>
          <small>{info[id][2]}</small>
          <textarea
            name={"partner_" + id}
            aria-label={agent.name}
            maxLength={1200}
            required
            placeholder={agent.example}
          />
        </>
      )}
    </div>
  );
}
export function Results({ job, partners = {}, open }) {
  return Object.entries(job.partners || {}).map(([k, r]) => (
    <details key={k} className="step">
      <summary>
        {partners[k]?.name} ·{" "}
        {r.pending
          ? job.state === "running"
            ? "Waiting"
            : "Interrupted"
          : r.error
            ? "Unavailable"
            : "Received"}
      </summary>
      {r.at && (
        <small>
          {new Date(r.at).toLocaleString()} · @{partners[k]?.seller}
        </small>
      )}
      <pre>{r.text || r.error || "No result yet."}</pre>
      <button
        className="link"
        onClick={() => open({ title: partners[k].name, partner: k })}
      >
        Run a separate check <ArrowUpRight size={15} />
      </button>
    </details>
  ));
}
