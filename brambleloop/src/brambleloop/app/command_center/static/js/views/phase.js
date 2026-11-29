// COMPANY PHASE (ENG-PHASE-BUTTON): one owner step at a time, preview and press behind a fresh
// step-up; the server re-checks everything. Railway variables are shown, never written.
import { h } from "../dom.js";
import { api, stepUp, authState, ApiError } from "../api.js";
import { card, statusPill, guardedAction, stepUpDialog, toast } from "../components.js";

let last = null;
const U = (p) => (p ? String(p).toUpperCase() : "UNKNOWN");
const li = (t) => h("li", { class: "row" }, h("p", { class: "row-detail" }, String(t)));
const RW = "After each recorded step set BRAMBLELOOP_PHASE to the same value in Railway (Variables); from limited production also BRAMBLELOOP_PUBLISH_AUTHORISED=1 for publishing.";

function railway(rw) {
  if (!rw) return null;
  const st = rw.manual_steps || [];
  return card({ title: "Remaining step in Railway", cls: st.length ? "card-danger" : null,
    actions: statusPill(st.length ? "BLOCKED" : "OK", st.length ? "Set by hand" : "Matches") },
  h("p", null, `Recorded ${U(rw.recorded_phase)} · BRAMBLELOOP_PHASE=${rw.env_phase ?? "unset"} · running as ${U(rw.effective_phase)}`),
  st.length ? h("ol", { class: "rows" }, st.map((s) => h("li", { class: "row" },
    h("p", { class: "row-title" }, h("code", null, `${s.variable}=${s.set_to}`)), h("p", { class: "row-detail" }, s.why))))
    : h("p", { class: "muted" }, "Railway agrees. Nothing to set."),
  h("p", { class: "muted small" }, `${rw.how || ""} ${rw.order_note || ""}`));
}

function press(label, to, title, lines, danger, rerender, disabled) {
  return h("button", { class: ["btn", danger ? "btn-danger" : "btn-primary", "btn-block"], type: "button",
    disabled: !!disabled, data: { control: `phase:${to}` },
    onclick: async () => {
      const out = await guardedAction({ title, lines, confirmLabel: label, danger, requiresStepUp: true,
        reasonLabel: "Why now?", reasonRequired: true, run: (r) => api.phaseTransition(to, r), success: `Recorded: ${U(to)}.`,
        onError: (e) => { last = { refused: e.message, failing: (e.body && e.body.failing) || [] }; rerender(); } });
      if (out) { last = out; rerender(); }
    } }, label);
}

function lastCard() {
  if (!last) return null;
  if (last.refused) return card({ title: "Last press refused", cls: "card-danger", actions: statusPill("BAD", "Not recorded") },
    h("p", null, last.refused), last.failing.length ? h("ul", { class: "rows" }, last.failing.map(li)) : null);
  return h("div", { class: "stack" }, card({ title: `Recorded ${U(last.from)} → ${U(last.to)}`, actions: statusPill("OK", `#${last.transition_id}`) },
    h("p", null, "That press used your step-up; the next step needs a new one.")), railway(last.railway));
}

export async function render({ rerender }) {
  let pv;
  try { pv = (await api.phasePreview()).data || {}; } catch (err) {
    if (!(err instanceof ApiError && err.code === "STEP_UP_REQUIRED")) throw err;
    return h("div", { class: "stack" }, lastCard(), card({ title: "Step up to see the next step" },
      h("p", null, "Checking and moving the phase both need your passphrase (and authenticator code)."),
      h("button", { class: "btn btn-primary btn-block", type: "button", data: { control: "phase-stepup" },
        onclick: async () => {
          const c = await stepUpDialog({ totpRequired: authState().totpRequired });
          if (!c) { toast("Cancelled. Nothing changed."); return; }
          try { await stepUp(c.passphrase, c.totp); rerender(); } catch (e) { toast(`${e.message || "Refused"}${e.code ? ` (${e.code})` : ""}`, "bad"); }
        } }, "Step up"), h("p", { class: "muted small" }, RW)));
  }
  const f = pv.failing || [], nxt = pv.next, ev = Object.entries((pv.evidence && pv.evidence.rows) || {});
  const here = U(pv.recorded_phase);
  return h("div", { class: "stack" }, lastCard(),
    card({ title: "Company phase", actions: statusPill(here === "SHADOW" ? "INFO" : "DEGRADED", here) },
      h("p", null, `Recorded ${here} · running as ${U(pv.railway && pv.railway.effective_phase)} · next ${nxt ? U(nxt) : "none"}`)),
    nxt ? card({ title: `Next step: ${U(nxt)}`, actions: statusPill(pv.ready ? "OK" : "BLOCKED", pv.ready ? "Ready" : "Not ready") },
      f.length ? h("p", { class: "callout callout-warn" }, `Not ready: ${f.length} failing. The button stays off until they pass.`)
        : h("p", { class: "muted" }, "Every check passes now; the server checks again when you press."),
      f.length ? h("ul", { class: "rows" }, f.map(li)) : null,
      ev.length ? h("p", { class: "muted small" }, "Cites " + ev.map(([k, r]) => `${k} #${r.id} (${r.age_days} d)`).join(", ")) : null,
      press(`Move to ${U(nxt)}`, nxt, `Move from ${here} to ${U(nxt)}?`, ["Records one owner phase step citing the newest passing readiness and rollback evidence.",
        `It takes effect only once Railway's BRAMBLELOOP_PHASE is also ${nxt}.`], false, rerender, !pv.ready)) : null,
    (pv.down_options || []).length ? card({ title: "Move down (rollback)" }, h("p", { class: "muted" }, "Always allowed with a reason."),
      ...pv.down_options.slice().reverse().map((p) => press(`Back to ${U(p)}`, p, `Move down to ${U(p)}?`,
        [`Then set Railway's BRAMBLELOOP_PHASE to ${p}.`], true, rerender))) : null,
    railway(pv.railway));
}
