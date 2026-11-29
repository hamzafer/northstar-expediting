"""Single-shell HTML UI matching docs/design/ (Needs you, All orders, Activity, Accuracy, Health)."""

from html import escape

_NAV_ITEMS: list[tuple[str, str, str]] = [
    ("needs_you", "/needs-you", "Needs you"),
    ("all_orders", "/all-orders", "All orders"),
    ("activity", "/activity", "Activity"),
    ("accuracy", "/accuracy", "Accuracy"),
    ("health", "/health", "Health"),
]


def render_shell(*, active_screen: str, project_name: str, current_date_label: str) -> str:
    """Render the NorthStar enterprise light UI shell backed by live /api/* endpoints."""
    title_map = {k: label for k, _, label in _NAV_ITEMS}
    page_title = title_map.get(active_screen, "Needs you")

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(page_title)} · NorthStar Procurement Expediting</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Sans+Condensed:wght@500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: #F3F5F6;
    color: #15232D;
    font-family: 'IBM Plex Sans', 'Segoe UI', Arial, sans-serif;
    font-size: 14px;
    line-height: 1.5;
  }}
  a {{ color: #0B5FA5; text-decoration: none; }}
  a:hover {{ color: #084A80; }}
  .shell {{ min-height: 100vh; display: flex; flex-direction: column; }}
  header.topbar {{
    background: #FFFFFF;
    border-bottom: 1px solid #D9DFE3;
    padding: 12px 24px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px 24px;
  }}
  .brand {{ display: flex; align-items: center; gap: 14px; }}
  .brand-name {{
    font-family: 'IBM Plex Sans Condensed', Arial, sans-serif;
    font-weight: 700;
    font-size: 18px;
    letter-spacing: 0.01em;
  }}
  .sep {{ width: 1px; height: 22px; background: #D9DFE3; }}
  .muted {{ color: #45535E; }}
  .num {{ font-variant-numeric: tabular-nums; }}
  .mono {{ font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 12.5px; }}
  .proj-pill {{
    font-weight: 600;
    background: #F3F5F6;
    border: 1px solid #D9DFE3;
    border-radius: 6px;
    padding: 6px 14px;
  }}
  .user-chip {{ display: flex; align-items: center; gap: 8px; }}
  .avatar {{
    width: 32px; height: 32px; border-radius: 50%;
    background: #DCE9F5; color: #0B5FA5; font-weight: 600;
    display: inline-flex; align-items: center; justify-content: center;
  }}
  .body-row {{ display: flex; flex-wrap: wrap; flex-grow: 1; }}
  nav.sidebar {{
    flex: 0 0 220px;
    background: #FFFFFF;
    border-right: 1px solid #D9DFE3;
    padding: 20px 12px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }}
  nav.sidebar a {{
    color: #15232D;
    border-radius: 6px;
    padding: 10px 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-weight: 500;
  }}
  nav.sidebar a.active {{
    color: #0B5FA5;
    background: #E8F1FA;
    font-weight: 600;
  }}
  .nav-group {{
    margin-top: 16px;
    padding: 12px 12px 4px;
    border-top: 1px solid #D9DFE3;
    font-size: 12px;
    color: #45535E;
  }}
  .badge-red {{
    background: #B42318; color: #FFFFFF;
    border-radius: 999px; font-size: 12px; font-weight: 600; padding: 0 8px;
  }}
  .side-meta {{
    margin-top: 24px;
    padding: 12px;
    border-top: 1px solid #D9DFE3;
    display: flex;
    flex-direction: column;
    gap: 4px;
    font-size: 13px;
    color: #45535E;
  }}
  main.content {{
    flex: 1 1 560px;
    min-width: 0;
    padding: 24px 32px 48px;
    display: flex;
    flex-direction: column;
    gap: 20px;
  }}
  h1 {{
    margin: 0;
    font-family: 'IBM Plex Sans Condensed', Arial, sans-serif;
    font-size: 30px;
    font-weight: 700;
    line-height: 1.15;
  }}
  h2 {{ margin: 0; font-size: 17px; font-weight: 600; }}
  h3 {{ margin: 0; font-size: 14px; font-weight: 600; }}
  .head-row {{
    display: flex; flex-wrap: wrap; align-items: flex-end;
    justify-content: space-between; gap: 12px;
  }}
  .btn {{
    font: inherit; font-weight: 600;
    background: #FFFFFF; color: #15232D;
    border: 1px solid #C5CED4; border-radius: 6px;
    padding: 8px 14px; cursor: pointer;
  }}
  .btn:hover {{ border-color: #0B5FA5; }}
  .btn-primary {{ background: #0B5FA5; color: #FFFFFF; border-color: #0B5FA5; }}
  .btn-primary:hover {{ background: #084A80; }}
  .btn-danger {{ background: #FFFFFF; color: #B42318; border-color: #F3B3AE; }}
  .btn:disabled {{ opacity: 0.45; cursor: not-allowed; }}
  .card {{
    background: #FFFFFF;
    border: 1px solid #D9DFE3;
    border-radius: 10px;
    padding: 20px 24px;
  }}
  .split-work {{ display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start; }}
  .queue-col {{ flex: 1 1 320px; max-width: 380px; display: flex; flex-direction: column; gap: 8px; }}
  .detail-col {{ flex: 2 1 480px; min-width: 0; display: flex; flex-direction: column; gap: 16px; }}
  .q-item {{
    font: inherit; text-align: left; cursor: pointer;
    background: #FFFFFF; border: 1px solid #D9DFE3; border-radius: 8px;
    padding: 0; display: flex; overflow: hidden; width: 100%;
  }}
  .q-item.selected {{ border: 1.5px solid #0B5FA5; background: #F7FBFF; }}
  .q-stripe {{ width: 5px; flex-shrink: 0; }}
  .stripe-escalate {{ background: #B42318; }}
  .stripe-chase_vendor {{ background: #B54708; }}
  .stripe-nudge_internal {{ background: #0B5FA5; }}
  .stripe-manual_review {{ background: #6941C6; }}
  .stripe-do_nothing {{ background: #067647; }}
  .q-body {{
    flex-grow: 1; padding: 10px 12px;
    display: flex; justify-content: space-between; gap: 12px; align-items: center;
  }}
  .pill {{
    display: inline-block; border-radius: 999px; padding: 2px 10px;
    font-size: 12px; font-weight: 600; border: 1px solid;
  }}
  .pill-escalate {{ color: #B42318; background: #FEF3F2; border-color: #FECDCA; }}
  .pill-chase_vendor {{ color: #B54708; background: #FFFAEB; border-color: #FEDF89; }}
  .pill-nudge_internal {{ color: #0B5FA5; background: #E8F1FA; border-color: #B2D4F0; }}
  .pill-manual_review {{ color: #6941C6; background: #F4F3FF; border-color: #D9D6FE; }}
  .pill-do_nothing {{ color: #067647; background: #ECFDF3; border-color: #ABEFC6; }}
  .facts-grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(135px, 1fr));
    gap: 10px 16px; padding: 12px 14px;
    background: #F8FAFB; border: 1px solid #E5EAED; border-radius: 8px;
  }}
  .fact-label {{ font-size: 12px; color: #45535E; display: block; }}
  .fact-val {{ font-weight: 600; font-size: 14px; }}
  .neg {{ color: #B42318; }}
  .pos {{ color: #067647; }}
  .email-box {{
    background: #F8FAFB; border: 1px solid #D9DFE3; border-radius: 8px;
    padding: 12px 14px; white-space: pre-wrap; font-size: 13.5px;
  }}
  mark {{ background: #FEF0C7; color: #15232D; padding: 1px 3px; border-radius: 2px; border-bottom: 2px solid #B54708; }}
  .steps-bar {{
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px;
  }}
  .step-box {{
    padding: 8px 10px; border-radius: 6px; border: 1px solid #D9DFE3;
    background: #F8FAFB; font-size: 12.5px;
  }}
  .step-box.active-step {{ border-color: #B42318; background: #FEF3F2; }}
  .step-box.ok-step {{ border-color: #ABEFC6; background: #ECFDF3; }}
  textarea.draft-area {{
    width: 100%; min-height: 115px; font: inherit;
    padding: 10px 12px; border: 1px solid #C5CED4; border-radius: 6px;
    background: #FFFFFF; color: #15232D; resize: vertical;
  }}
  select.ctrl, input.ctrl {{
    font: inherit; padding: 8px 10px; border: 1px solid #C5CED4;
    border-radius: 6px; background: #FFFFFF; color: #15232D;
  }}
  .kpi-strip {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    background: #FFFFFF; border: 1px solid #D9DFE3; border-radius: 10px; overflow: hidden;
  }}
  .kpi-cell {{ padding: 16px 20px; border-right: 1px solid #EEF1F3; display: flex; flex-direction: column; gap: 2px; }}
  .kpi-cell:last-child {{ border-right: none; }}
  .kpi-val {{ font-size: 24px; font-weight: 700; font-variant-numeric: tabular-nums; }}
  .pipe-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; }}
  .pipe-card {{ background: #FFFFFF; border: 1px solid #D9DFE3; border-radius: 8px; padding: 14px; display: flex; flex-direction: column; gap: 4px; }}
  table.grid-tbl {{ width: 100%; border-collapse: collapse; font-size: 13.5px; }}
  table.grid-tbl th {{
    text-align: left; font-size: 12px; color: #45535E; font-weight: 600;
    padding: 8px 10px; border-bottom: 1px solid #D9DFE3;
  }}
  table.grid-tbl td {{ padding: 10px; border-bottom: 1px solid #EEF1F3; vertical-align: top; }}
  .bar-bg {{ display: inline-block; width: 90px; height: 8px; background: #EEF1F3; border-radius: 2px; overflow: hidden; vertical-align: middle; margin-right: 6px; }}
  .bar-fill {{ display: block; height: 100%; background: #0B5FA5; }}
  .bar-fill.muted-bar {{ background: #8A98A3; }}
  .bar-fill.bad-bar {{ background: #B42318; }}
  .toast {{
    position: fixed; right: 24px; bottom: 24px;
    background: #15232D; color: #FFFFFF; padding: 10px 16px;
    border-radius: 8px; font-size: 13px; display: none; z-index: 50;
  }}
  @media (max-width: 780px) {{
    nav.sidebar {{ flex: 1 1 100%; border-right: none; border-bottom: 1px solid #D9DFE3; flex-direction: row; flex-wrap: wrap; }}
    .side-meta, .nav-group {{ display: none; }}
  }}
</style>
</head>
<body>
<div class="shell" data-screen="{escape(active_screen)}">
  <header class="topbar">
    <div class="brand">
      <svg width="26" height="26" viewBox="0 0 26 26" role="img" aria-label="NorthStar"><path d="M13 1 L15.6 10.4 L25 13 L15.6 15.6 L13 25 L10.4 15.6 L1 13 L10.4 10.4 Z" fill="#0B5FA5"></path></svg>
      <span class="brand-name">NorthStar</span>
      <span class="sep"></span>
      <span class="muted">Procurement Expediting</span>
    </div>
    <span class="proj-pill">{escape(project_name)}</span>
    <div style="display:flex;align-items:center;gap:16px;">
      <span class="muted num" id="hdr-date">{escape(current_date_label)} · Offline replay</span>
      <div class="user-chip">
        <span class="avatar">MK</span>
        <span style="font-weight:500;">Mara K., expediter</span>
      </div>
    </div>
  </header>

  <div class="body-row">
    <nav class="sidebar" aria-label="Main">
      <a href="/needs-you" class="{"active" if active_screen == "needs_you" else ""}">Needs you <span class="badge-red" id="nav-badge">0</span></a>
      <a href="/all-orders" class="{"active" if active_screen == "all_orders" else ""}">All orders</a>
      <a href="/activity" class="{"active" if active_screen == "activity" else ""}">Activity</a>
      <span class="nav-group">For the team running it</span>
      <a href="/accuracy" class="{"active" if active_screen == "accuracy" else ""}">Accuracy</a>
      <a href="/health" class="{"active" if active_screen == "health" else ""}">Health</a>
      <div class="side-meta">
        <strong style="color:#15232D;">This project</strong>
        <span id="meta-orders">32 open orders</span>
        <span>4 regional systems (NA/EU/ME/APAC)</span>
        <span>Mailbox: read-only</span>
      </div>
    </nav>
    <main class="content" id="app-main">Loading...</main>
  </div>
</div>
<div class="toast" id="toast"></div>

<script>
const SCREEN = document.querySelector(".shell").dataset.screen;
let STATE = null;
let SELECTED_PO = null;

function esc(s) {{
  return String(s ?? "").replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[c]));
}}
function toast(msg) {{
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.style.display = "block";
  clearTimeout(window._tt);
  window._tt = setTimeout(() => {{ el.style.display = "none"; }}, 2600);
}}
async function logUI(action, poId=null) {{
  try {{
    await fetch("/api/telemetry/ui", {{
      method: "POST",
      headers: {{"Content-Type": "application/json"}},
      body: JSON.stringify({{ screen: SCREEN, action, po_id: poId }}),
    }});
  }} catch (_) {{}}
}}
async function refresh() {{
  const res = await fetch("/api/state");
  STATE = await res.json();
  document.getElementById("hdr-date").textContent = `${{STATE.current_date}} · Round ${{STATE.round_number}} · Offline replay`;
  const pending = STATE.needs_you.filter(o => !o.decision && o.schedule.action !== "do_nothing").length;
  document.getElementById("nav-badge").textContent = String(pending);
  document.getElementById("meta-orders").textContent = `${{STATE.all_orders.length}} open orders`;
  render();
}}

function highlightQuote(body, quote) {{
  if (!quote || !body.includes(quote)) return esc(body);
  const idx = body.indexOf(quote);
  return esc(body.slice(0, idx)) + "<mark>" + esc(quote) + "</mark>" + esc(body.slice(idx + quote.length));
}}

function renderNeedsYou() {{
  const list = STATE.needs_you;
  if (!SELECTED_PO || !list.find(o => o.po.po_id === SELECTED_PO)) {{
    SELECTED_PO = list.length ? list[0].po.po_id : null;
  }}
  const pendingCount = list.filter(o => !o.decision && o.schedule.action !== "do_nothing").length;
  const fineCount = STATE.all_orders.length - pendingCount;
  const sel = list.find(o => o.po.po_id === SELECTED_PO);

  const queueHtml = list.map(o => {{
    const fl = o.schedule.remaining_float_days;
    const flClass = fl < 0 ? "neg" : "pos";
    const statusNote = o.decision ? ` · ${{o.decision.decision}}` : (o.lifecycle_state === "round2_updated" ? " · Round 2 updated" : "");
    return `
      <button class="q-item ${{o.po.po_id === SELECTED_PO ? "selected" : ""}}" data-action="select-po" data-po-id="${{esc(o.po.po_id)}}">
        <span class="q-stripe stripe-${{esc(o.schedule.action)}}"></span>
        <span class="q-body">
          <span>
            <strong>${{esc(o.po.po_id)}} · ${{esc(o.po.item)}}</strong><br>
            <span class="muted" style="font-size:12.5px;">${{esc(o.po.vendor)}} · ${{esc(o.schedule.action)}}${{esc(statusNote)}}</span>
          </span>
          <span class="num ${{flClass}}" style="font-weight:700;">${{fl >= 0 ? "+" + fl : fl}}d</span>
        </span>
      </button>`;
  }}).join("");

  let detailHtml = '<div class="card"><p class="muted">No orders waiting for review.</p></div>';
  if (sel) {{
    const ext = sel.extraction;
    const sched = sel.schedule;
    const steps = ["drawing_approval", "manufacture", "inspection", "shipping"];
    const stepLabels = {{ drawing_approval: "1. Drawings", manufacture: "2. Manufacture", inspection: "3. Inspection", shipping: "4. Shipping" }};
    const stepsHtml = steps.map(s => {{
      const isCur = ext && ext.current_step === s;
      const cls = isCur && ext.step_blocked ? "active-step" : (isCur ? "ok-step" : "");
      return `<div class="step-box ${{cls}}"><strong>${{stepLabels[s]}}</strong><div class="muted num">${{sel.po.step_durations[s]}} days</div></div>`;
    }}).join("");

    const draftSection = sel.draft ? `
      <div style="display:flex;flex-direction:column;gap:8px;">
        <h3>Draft message (to ${{esc(sel.draft.recipient)}})</h3>
        <div class="muted" style="font-size:13px;">Subject: <strong>${{esc(sel.draft.subject)}}</strong></div>
        <textarea id="draft-text" class="draft-area" ${{sel.decision ? "disabled" : ""}}>${{esc(sel.draft.body)}}</textarea>
        <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
          <button class="btn btn-primary" id="btn-approve" data-action="decide" data-po-id="${{esc(sel.po.po_id)}}" data-decision="approved_as_is" ${{sel.decision ? "disabled" : ""}}>Approve &amp; send</button>
          <button class="btn" id="btn-edit" data-action="decide" data-po-id="${{esc(sel.po.po_id)}}" data-decision="edited" ${{sel.decision ? "disabled" : ""}}>Save edit &amp; send</button>
          <select id="reject-reason" class="ctrl" ${{sel.decision ? "disabled" : ""}}>
            <option value="false_alarm">Reject: False alarm</option>
            <option value="wrong_step_or_date">Reject: Wrong step or date</option>
            <option value="wrong_recipient">Reject: Wrong recipient</option>
            <option value="already_handled_offline">Reject: Already handled offline</option>
            <option value="quote_misread">Reject: Quote misread</option>
          </select>
          <button class="btn btn-danger" id="btn-reject" data-action="decide" data-po-id="${{esc(sel.po.po_id)}}" data-decision="rejected" ${{sel.decision ? "disabled" : ""}}>Reject</button>
        </div>
        ${{sel.decision ? `<div class="muted" style="font-size:13px;">Decision recorded: <strong>${{esc(sel.decision.decision)}}</strong> by ${{esc(sel.decision.reviewer)}}.</div>` : ""}}
      </div>` : `<div class="muted" style="font-size:13px;">No outgoing draft for state <strong>${{esc(sched.action)}}</strong>.</div>`;

    detailHtml = `
      <div class="card" style="display:flex;flex-direction:column;gap:16px;">
        <div class="head-row">
          <div>
            <h2>${{esc(sel.po.po_id)}} · ${{esc(sel.po.item)}}</h2>
            <span class="muted">${{esc(sel.po.vendor)}} · Region ${{esc(sel.po.region)}} · Lead times: ${{esc(sel.po.lead_time_source)}}</span>
          </div>
          <span class="pill pill-${{esc(sched.action)}}">${{esc(sched.action)}}</span>
        </div>
        <div class="facts-grid">
          <div><span class="fact-label">ERP promised</span><span class="fact-val num">${{esc(sel.po.promised_date)}}</span></div>
          <div><span class="fact-label">Code projected</span><span class="fact-val num">${{esc(sched.projected_arrival_date)}}</span></div>
          <div><span class="fact-label">Need-by date</span><span class="fact-val num">${{esc(sel.po.need_by_date)}}</span></div>
          <div><span class="fact-label">Spare days (float)</span><span class="fact-val num ${{sched.remaining_float_days < 0 ? "neg" : "pos"}}">${{sched.remaining_float_days >= 0 ? "+" : ""}}${{sched.remaining_float_days}} days</span></div>
          <div><span class="fact-label">Date-only rule</span><span class="fact-val">${{esc(sched.rules_baseline_action)}}</span></div>
          <div><span class="fact-label">Blocker owner</span><span class="fact-val">${{esc(ext ? ext.blocker_owner : "none")}}</span></div>
        </div>
        <div>
          <h3 style="margin-bottom:8px;">4-step chain (Code computes arrival)</h3>
          <div class="steps-bar">${{stepsHtml}}</div>
        </div>
        <div>
          <h3 style="margin-bottom:6px;">Supplier email (quote verified: ${{ext && ext.quote_verified ? "YES" : "NO"}})</h3>
          <div class="email-box">${{sel.latest_email ? highlightQuote(sel.latest_email.body, ext ? ext.evidence_quote : "") : "No email."}}</div>
        </div>
        <div>
          <h3 style="margin-bottom:6px;">Deterministic schedule math (Python)</h3>
          <ul style="margin:0;padding-left:18px;font-size:13px;" class="muted">
            ${{sched.math_trace.map(m => `<li>${{esc(m)}}</li>`).join("")}}
          </ul>
        </div>
        ${{draftSection}}
        <div>
          <h3 style="margin-bottom:6px;">Audit trail</h3>
          <ul style="margin:0;padding-left:18px;font-size:12.5px;" class="muted">
            ${{sel.audit.map(a => `<li><strong>[${{esc(a.date_label)}} · ${{esc(a.actor)}}]</strong> ${{esc(a.message)}}</li>`).join("")}}
          </ul>
        </div>
      </div>`;
  }}

  return `
    <div class="head-row">
      <div>
        <h1>Needs you</h1>
        <p class="muted" style="margin:4px 0 0;">${{pendingCount}} orders need a decision. ${{fineCount}} were checked and need no action.</p>
      </div>
      <div style="display:flex;gap:8px;">
        <button class="btn btn-primary" id="btn-run-checks" onclick="runChecks()">Run checks now (Round 2)</button>
        <button class="btn" id="btn-reset" onclick="resetDemo()">Reset</button>
      </div>
    </div>
    <div class="split-work">
      <section class="queue-col">${{queueHtml}}</section>
      <section class="detail-col">${{detailHtml}}</section>
    </div>`;
}}

function renderActivity() {{
  const cards = STATE.activity_steps.map(s => `
    <div class="pipe-card">
      <span class="muted" style="font-size:12px;">${{esc(s.actor)}}</span>
      <strong>${{esc(s.step)}}</strong>
      <span class="kpi-val num" style="font-size:20px;color:#0B5FA5;">${{s.count}}</span>
      <span class="muted" style="font-size:12.5px;">${{esc(s.detail)}}</span>
    </div>`).join("");
  const rep = STATE.cleaning_report;
  const issuesHtml = (rep ? rep.issues.slice(0, 20) : []).map(i => `
    <tr>
      <td class="mono">${{esc(i.po_id)}}</td>
      <td>${{esc(i.field)}}</td>
      <td><span class="pill pill-nudge_internal">${{esc(i.issue_type)}}</span></td>
      <td class="mono">${{esc(i.original_value)}} → ${{esc(i.resolved_value)}}</td>
      <td class="muted">${{esc(i.detail)}}</td>
    </tr>`).join("");
  return `
    <div>
      <h1>Activity</h1>
      <p class="muted" style="margin:4px 0 0;">Step-by-step trace of the latest expediting run (Round ${{STATE.round_number}}, ${{STATE.current_date}}).</p>
    </div>
    <div class="pipe-grid">${{cards}}</div>
    <div class="card">
      <h2 style="margin-bottom:10px;">Data cleaning audit (${{rep ? rep.accepted : 0}} accepted, ${{rep ? rep.dropped : 0}} dropped, ${{rep ? rep.issues.length : 0}} fixes)</h2>
      <div style="overflow-x:auto;">
        <table class="grid-tbl">
          <thead><tr><th>PO</th><th>Field</th><th>Type</th><th>Change</th><th>Detail</th></tr></thead>
          <tbody>${{issuesHtml}}</tbody>
        </table>
      </div>
    </div>`;
}}

function renderAccuracy() {{
  const ev = STATE.eval_summary;
  if (!ev) return '<div class="card">No evaluation run found in runs/latest.json.</div>';
  const defModel = ev.models.find(m => m.model === ev.default_model) || ev.models[0];
  const allRows = [ev.rules_baseline, ...(ev.rules_baseline_regex ? [ev.rules_baseline_regex] : []), ...ev.models];

  const modelRows = allRows.map(m => `
    <tr style="${{m.model === ev.default_model ? "background:#F7FBFF;font-weight:600;" : ""}}">
      <td class="mono">${{esc(m.model)}}</td>
      <td class="num">${{m.llm_calls_made}}</td>
      <td class="num">${{(m.action_accuracy * 100).toFixed(1)}}%</td>
      <td class="num">${{(m.critical_slip_recall * 100).toFixed(1)}}%</td>
      <td class="num">${{(m.false_alarm_rate * 100).toFixed(1)}}%</td>
      <td class="num">${{(m.quote_match_rate * 100).toFixed(1)}}%</td>
      <td class="num">${{m.truncated_calls}} / ${{m.parse_errors}}</td>
      <td class="num">${{Math.round(m.p50_latency_ms)}} / ${{Math.round(m.p95_latency_ms)}}</td>
      <td class="num">${{(m.cache_hit_rate * 100).toFixed(1)}}%</td>
      <td class="num">$${{m.total_cost_usd.toFixed(4)}}</td>
    </tr>`).join("");

  const bucketRows = defModel.by_bucket.map(b => {{
    const rb = ev.rules_baseline.by_bucket.find(x => x.bucket === b.bucket);
    const rbPct = rb ? Math.round(rb.accuracy * 100) : 0;
    const agPct = Math.round(b.accuracy * 100);
    return `
      <tr>
        <td><strong>${{esc(b.bucket)}}</strong></td>
        <td class="num">${{b.total}}</td>
        <td><span class="bar-bg"><span class="bar-fill ${{rbPct < 50 ? "bad-bar" : "muted-bar"}}" style="width:${{rbPct}}%"></span></span><span class="num">${{rbPct}}%</span></td>
        <td><span class="bar-bg"><span class="bar-fill" style="width:${{agPct}}%"></span></span><span class="num">${{agPct}}%</span></td>
      </tr>`;
  }}).join("");

  const haiku = ev.models.find(m => m.model === "claude-haiku-5-5");
  const failRows = (haiku ? haiku.failure_cases : defModel.failure_cases).map(f => `
    <tr>
      <td class="mono">${{esc(f.email_id)}}</td>
      <td class="mono">${{esc(f.po_id)}}</td>
      <td>${{esc(f.bucket)}}</td>
      <td>${{esc(f.expected_action)}} → <strong>${{esc(f.actual_action)}}</strong></td>
      <td class="muted">${{esc(f.note)}}</td>
    </tr>`).join("") || '<tr><td colspan="5" class="muted">Zero failures on default model.</td></tr>';

  return `
    <div class="head-row">
      <div>
        <h1>Accuracy</h1>
        <p class="muted" style="margin:4px 0 0;">Real measured results from committed run <span class="mono">${{esc(ev.run_id)}}</span> (60 held-out emails, 4 OOO skipped).</p>
      </div>
      <span class="pill ${{ev.gate_passed ? "pill-do_nothing" : "pill-escalate"}}">CI release gate: ${{ev.gate_passed ? "PASSING" : "FAILING"}}</span>
    </div>
    <div class="kpi-strip">
      <div class="kpi-cell"><span class="muted">Critical slips missed (${{esc(defModel.model)}})</span><span class="kpi-val">${{defModel.critical_slips_missed}} of ${{defModel.critical_slips_total}}</span><span class="muted">Date-only rule: ${{ev.rules_baseline.critical_slips_missed}} of ${{ev.rules_baseline.critical_slips_total}}</span></div>
      <div class="kpi-cell"><span class="muted">False alarms</span><span class="kpi-val">${{(defModel.false_alarm_rate * 100).toFixed(1)}}%</span><span class="muted">Regex baseline: ${{ev.rules_baseline_regex ? (ev.rules_baseline_regex.false_alarm_rate * 100).toFixed(1) : "—"}}%</span></div>
      <div class="kpi-cell"><span class="muted">Quotes verified in source</span><span class="kpi-val">${{(defModel.quote_match_rate * 100).toFixed(1)}}%</span><span class="muted">Unverified held for manual_review</span></div>
      <div class="kpi-cell"><span class="muted">Cost for 60-email eval</span><span class="kpi-val">$${{defModel.total_cost_usd.toFixed(4)}}</span><span class="muted">Prompt cache hit: ${{(defModel.cache_hit_rate * 100).toFixed(1)}}%</span></div>
    </div>
    <div class="card">
      <h2 style="margin-bottom:10px;">Model benchmark (Rules vs Regex vs 4 Claude models)</h2>
      <div style="overflow-x:auto;">
        <table class="grid-tbl">
          <thead><tr><th>Model</th><th>Calls</th><th>Acc</th><th>CritRec</th><th>FalseAl</th><th>QuoteOK</th><th>Trunc/Parse</th><th>p50/p95 ms</th><th>CacheHit</th><th>Cost</th></tr></thead>
          <tbody>${{modelRows}}</tbody>
        </table>
      </div>
    </div>
    <div class="card">
      <h2 style="margin-bottom:10px;">By kind of email (Date-only rule vs ${{esc(defModel.model)}})</h2>
      <table class="grid-tbl">
        <thead><tr><th>Bucket</th><th>Emails</th><th>Date-only rule</th><th>${{esc(defModel.model)}}</th></tr></thead>
        <tbody>${{bucketRows}}</tbody>
      </table>
    </div>
    <div class="card">
      <h2 style="margin-bottom:10px;">Observed failure cases (claude-haiku-5-5 vs claude-sonnet-5-5)</h2>
      <table class="grid-tbl">
        <thead><tr><th>Email</th><th>PO</th><th>Bucket</th><th>Expected → Actual</th><th>Reason</th></tr></thead>
        <tbody>${{failRows}}</tbody>
      </table>
    </div>`;
}}

function renderAllOrders() {{
  const q = (document.getElementById("f-search")?.value || "").toLowerCase();
  const reg = document.getElementById("f-region")?.value || "ALL";
  const rows = STATE.all_orders.filter(o => {{
    if (reg !== "ALL" && o.po.region !== reg) return false;
    if (q && !`${{o.po.po_id}} ${{o.po.item}} ${{o.po.vendor}}`.toLowerCase().includes(q)) return false;
    return true;
  }}).map(o => {{
    const fl = o.schedule.remaining_float_days;
    return `
      <tr>
        <td class="mono"><strong>${{esc(o.po.po_id)}}</strong></td>
        <td>${{esc(o.po.item)}}</td>
        <td>${{esc(o.po.vendor)}}</td>
        <td>${{esc(o.po.region)}}</td>
        <td>${{esc(o.extraction ? o.extraction.current_step : "—")}}</td>
        <td class="num">${{esc(o.schedule.projected_arrival_date)}}</td>
        <td class="num">${{esc(o.po.need_by_date)}}</td>
        <td class="num ${{fl < 0 ? "neg" : "pos"}}" style="font-weight:700;">${{fl >= 0 ? "+" + fl : fl}}d</td>
        <td><span class="pill pill-${{esc(o.schedule.action)}}">${{esc(o.schedule.action)}}</span></td>
      </tr>`;
  }}).join("");
  return `
    <div>
      <h1>All orders</h1>
      <p class="muted" style="margin:4px 0 0;">Every open order on this project, sorted by spare days (least first).</p>
    </div>
    <div style="display:flex;gap:10px;flex-wrap:wrap;">
      <input id="f-search" class="ctrl" placeholder="Search PO, item, or supplier..." value="${{esc(q)}}" oninput="render()" style="min-width:260px;">
      <select id="f-region" class="ctrl" onchange="render()">
        <option value="ALL" ${{reg === "ALL" ? "selected" : ""}}>All regions</option>
        <option value="NA" ${{reg === "NA" ? "selected" : ""}}>North America (NA)</option>
        <option value="EU" ${{reg === "EU" ? "selected" : ""}}>Europe (EU)</option>
        <option value="ME" ${{reg === "ME" ? "selected" : ""}}>Middle East (ME)</option>
        <option value="APAC" ${{reg === "APAC" ? "selected" : ""}}>Asia-Pacific (APAC)</option>
      </select>
    </div>
    <div class="card" style="overflow-x:auto;">
      <table class="grid-tbl">
        <thead><tr><th>PO</th><th>Item</th><th>Supplier</th><th>Region</th><th>Step</th><th>Projected</th><th>Need-by</th><th>Spare days</th><th>Status</th></tr></thead>
        <tbody>${{rows}}</tbody>
      </table>
    </div>`;
}}

function renderHealth() {{
  const h = STATE.health;
  const accPct = h.acceptance_rate === null ? "No decisions yet" : `${{(h.acceptance_rate * 100).toFixed(0)}}%`;
  const killStatus = h.acceptance_rate === null ? "Waiting for decisions" : (h.acceptance_rate < 0.5 ? "BELOW KILL LINE (<50%)" : "Healthy (>=50%)");
  const reasons = Object.entries(h.reject_reasons || {{}});
  const reasonHtml = reasons.length
    ? reasons.map(([k, v]) => `<li><strong>${{esc(k)}}</strong>: ${{v}}</li>`).join("")
    : "<li class='muted'>No rejections recorded in this session yet.</li>";
  return `
    <div>
      <h1>Health</h1>
      <p class="muted" style="margin:4px 0 0;">Live telemetry from session #${{h.session_id}}: draft acceptance, cost, latency, and kill line.</p>
    </div>
    <div class="kpi-strip">
      <div class="kpi-cell"><span class="muted">Draft acceptance (approve + edit)</span><span class="kpi-val">${{accPct}}</span><span class="muted">${{h.total_decisions}} decisions (${{h.approved_as_is}} as-is, ${{h.edited}} edited, ${{h.rejected}} rejected)</span></div>
      <div class="kpi-cell"><span class="muted">Kill line status</span><span class="kpi-val" style="font-size:18px;color:${{h.acceptance_rate !== null && h.acceptance_rate < 0.5 ? "#B42318" : "#067647"}};">${{killStatus}}</span><span class="muted">Kill threshold: &lt;50% accepted</span></div>
      <div class="kpi-cell"><span class="muted">LLM spans &amp; cost</span><span class="kpi-val">$${{h.total_cost_usd.toFixed(4)}}</span><span class="muted">${{h.llm_spans}} spans · ${{h.total_tokens}} tokens</span></div>
      <div class="kpi-cell"><span class="muted">Latency (p50 / p95)</span><span class="kpi-val">${{Math.round(h.p50_latency_ms)}} / ${{Math.round(h.p95_latency_ms)}} ms</span><span class="muted">${{h.ui_events_count}} UI events · ${{h.error_count}} errors</span></div>
    </div>
    <div class="card">
      <h2 style="margin-bottom:8px;">Reject reasons (feeds next eval set)</h2>
      <ul style="margin:0;padding-left:18px;">${{reasonHtml}}</ul>
    </div>
    <div class="card">
      <h2 style="margin-bottom:8px;">Observability &amp; kill criteria hooks</h2>
      <ul style="margin:0;padding-left:18px;font-size:13.5px;" class="muted">
        <li>OTel GenAI spans: local JSONL active (OTLP env configured: ${{h.integrations.otel_otlp_configured}})</li>
        <li>Product telemetry (Mixpanel-style): local JSONL active (Mixpanel env configured: ${{h.integrations.mixpanel_configured}})</li>
        <li>Error tracking (Sentry-safe, PII off): local JSONL active (Sentry env configured: ${{h.integrations.sentry_configured}})</li>
        <li>Storage mode: <strong>${{esc(STATE.storage_mode === "ephemeral_serverless" ? "Ephemeral serverless session (in-memory on Vercel)" : "Persistent local JSONL (data/runtime/)")}}</strong></li>
        <li>Hard spend cap: <strong>$50.00</strong> enforced before and after every live LLM call.</li>
      </ul>
    </div>`;
}}

function render() {{
  const main = document.getElementById("app-main");
  if (SCREEN === "needs_you") main.innerHTML = renderNeedsYou();
  else if (SCREEN === "activity") main.innerHTML = renderActivity();
  else if (SCREEN === "accuracy") main.innerHTML = renderAccuracy();
  else if (SCREEN === "all_orders") main.innerHTML = renderAllOrders();
  else if (SCREEN === "health") main.innerHTML = renderHealth();
}}

window.selectPO = function(poId) {{
  SELECTED_PO = poId;
  logUI("select_po", poId);
  render();
}};

window.decide = async function(poId, decision) {{
  const payload = {{ decision }};
  if (decision === "edited") payload.edited_body = document.getElementById("draft-text").value;
  if (decision === "rejected") payload.reject_reason = document.getElementById("reject-reason").value;
  const res = await fetch(`/api/orders/${{encodeURIComponent(poId)}}/decide`, {{
    method: "POST",
    headers: {{"Content-Type": "application/json"}},
    body: JSON.stringify(payload),
  }});
  if (!res.ok) {{
    const err = await res.json();
    toast("Error: " + (err.detail || res.status));
    return;
  }}
  toast(`Saved ${{decision}} for ${{poId}}`);
  await refresh();
}};

window.runChecks = async function() {{
  const res = await fetch("/api/run-checks", {{ method: "POST" }});
  const data = await res.json();
  toast(`Round ${{data.round}} complete: ${{data.updated_orders}} orders updated (${{data.date}})`);
  await refresh();
}};

window.resetDemo = async function() {{
  await fetch("/api/reset", {{ method: "POST" }});
  toast("Workspace reset to Round 1");
  await refresh();
}};

document.getElementById("app-main").addEventListener("click", (ev) => {{
  const btn = ev.target.closest("[data-action]");
  if (!btn) return;
  const act = btn.dataset.action;
  if (act === "select-po") window.selectPO(btn.dataset.poId);
  else if (act === "decide") window.decide(btn.dataset.poId, btn.dataset.decision);
}});

logUI("page_view");
refresh();
</script>
</body>
</html>"""
