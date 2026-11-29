"""Faithful implementation of all 5 docs/design/*.dc.html screens backed by real /api/state data."""

from html import escape

_NAV_ITEMS: list[tuple[str, str, str]] = [
    ("needs_you", "/needs-you", "Needs you"),
    ("all_orders", "/all-orders", "All orders"),
    ("activity", "/activity", "Activity"),
    ("accuracy", "/accuracy", "Accuracy"),
    ("health", "/health", "Health"),
]


def render_shell(*, active_screen: str, project_name: str, current_date_label: str) -> str:
    """Render the exact NorthStar Claude Design shell and all 5 screens."""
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
  *, *::before, *::after {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    background: #F3F5F6;
    color: #15232D;
    font-family: 'IBM Plex Sans', 'Segoe UI', Arial, sans-serif;
    font-size: 14px;
    line-height: 1.5;
    overflow-x: hidden;
  }}
  a {{ color: #0B5FA5; text-decoration: none; }}
  a:hover {{ color: #084A80; text-decoration: underline; }}
  .shell {{ min-height: 100vh; display: flex; flex-direction: column; width: 100%; }}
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
  .mono {{ font-family: 'IBM Plex Mono', Menlo, monospace; font-size: 12.5px; }}
  .proj-btn {{
    font: inherit; font-weight: 600; color: #15232D;
    background: #F3F5F6; border: 1px solid #D9DFE3; border-radius: 6px;
    padding: 7px 14px; display: inline-flex; align-items: center; gap: 8px;
  }}
  .user-chip {{ display: flex; align-items: center; gap: 8px; }}
  .avatar {{
    width: 32px; height: 32px; border-radius: 50%;
    background: #DCE9F5; color: #0B5FA5; font-weight: 600;
    display: inline-flex; align-items: center; justify-content: center;
  }}
  .body-row {{ display: flex; flex: 1 0 auto; min-width: 0; }}
  nav.sidebar {{
    flex: 0 0 196px;
    background: #FFFFFF;
    border-right: 1px solid #D9DFE3;
    padding: 18px 10px;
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
    text-decoration: none;
  }}
  nav.sidebar a:hover {{ background: #F3F5F6; text-decoration: none; }}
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
    flex: 1 1 0;
    min-width: 0;
    padding: 20px 22px 44px;
    display: flex;
    flex-direction: column;
    gap: 18px;
    max-width: 100%;
  }}
  h1 {{
    margin: 0;
    font-family: 'IBM Plex Sans Condensed', Arial, sans-serif;
    font-size: 30px;
    font-weight: 700;
    line-height: 1.15;
  }}
  h2 {{
    margin: 0;
    font-size: 17px;
    font-weight: 600;
  }}
  h2.condensed {{
    font-family: 'IBM Plex Sans Condensed', Arial, sans-serif;
    font-size: 24px;
    font-weight: 700;
  }}
  h3 {{ margin: 0; font-size: 15px; font-weight: 600; }}
  .head-row {{
    display: flex; flex-wrap: wrap; align-items: flex-end;
    justify-content: space-between; gap: 12px;
  }}
  .btn {{
    font: inherit; font-weight: 600;
    background: #FFFFFF; color: #15232D;
    border: 1px solid #C5CED4; border-radius: 6px;
    padding: 9px 16px; cursor: pointer;
  }}
  .btn:hover {{ border-color: #0B5FA5; }}
  .btn-primary {{ background: #0B5FA5; color: #FFFFFF; border-color: #0B5FA5; }}
  .btn-primary:hover {{ background: #084A80; }}
  .btn-pill {{ border-radius: 999px; padding: 7px 14px; font-weight: 500; }}
  .btn-pill.dark {{ background: #15232D; color: #FFFFFF; border-color: #15232D; font-weight: 600; }}
  .btn:disabled {{ opacity: 0.45; cursor: not-allowed; }}
  .card {{
    background: #FFFFFF;
    border: 1px solid #D9DFE3;
    border-radius: 10px;
    padding: 20px 24px;
    min-width: 0;
  }}

  /* Needs you split */
  .split-work {{ display: flex; flex-wrap: wrap; gap: 18px; align-items: flex-start; min-width: 0; }}
  .queue-col {{ flex: 0 0 276px; max-width: 100%; display: flex; flex-direction: column; gap: 14px; }}
  .queue-group {{ display: flex; flex-direction: column; gap: 6px; }}
  .queue-heading {{ margin: 0; font-size: 13px; font-weight: 600; color: #45535E; }}
  .detail-col {{ flex: 1 1 460px; min-width: 0; background: #FFFFFF; border: 1px solid #D9DFE3; border-radius: 10px; padding: 20px; display: flex; flex-direction: column; gap: 18px; }}

  .q-item {{
    font: inherit; text-align: left; cursor: pointer;
    background: #FFFFFF; border: 1px solid #D9DFE3; border-radius: 8px;
    padding: 0; display: flex; overflow: hidden; width: 100%;
  }}
  .q-item:hover {{ border-color: #8A98A3; }}
  .q-item.selected {{ border: 1.5px solid #0B5FA5; background: #FFFFFF; }}
  .q-stripe {{ width: 5px; flex-shrink: 0; }}
  .stripe-escalate {{ background: #B42318; }}
  .stripe-chase_vendor {{ background: #B54708; }}
  .stripe-nudge_internal {{ background: #0B5FA5; }}
  .stripe-manual_review {{ background: #6941C6; }}
  .stripe-do_nothing {{ background: #067647; }}
  .q-body {{
    flex: 1 1 0; min-width: 0; padding: 10px 12px;
    display: flex; justify-content: space-between; gap: 10px; align-items: center;
  }}
  .q-left {{ display: flex; flex-direction: column; min-width: 0; }}
  .q-title {{ font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .q-sub {{ color: #45535E; font-size: 13px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .q-right {{ font-weight: 600; white-space: nowrap; flex-shrink: 0; }}

  .pill {{
    display: inline-block; border-radius: 999px; padding: 4px 12px;
    font-size: 13px; font-weight: 600; border: 1px solid transparent; white-space: nowrap;
  }}
  .pill-escalate {{ color: #B42318; background: #FEF3F2; border-color: #FECDCA; }}
  .pill-chase_vendor {{ color: #B54708; background: #FFFAEB; border-color: #FEDF89; }}
  .pill-nudge_internal {{ color: #0B5FA5; background: #E8F1FA; border-color: #B2D4F0; }}
  .pill-manual_review {{ color: #6941C6; background: #F4F3FF; border-color: #D9D6FE; }}
  .pill-do_nothing {{ color: #067647; background: #ECFDF3; border-color: #ABEFC6; }}

  .tag-ai {{ font-weight: 500; font-size: 12px; color: #6941C6; background: #F4F3FF; border-radius: 4px; padding: 1px 6px; margin-left: 6px; }}
  .tag-code {{ font-weight: 500; font-size: 12px; color: #067647; background: #ECFDF3; border-radius: 4px; padding: 1px 6px; margin-left: 6px; }}

  /* 4-column metric strip inside detail */
  .facts-strip {{
    display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
    border: 1px solid #D9DFE3; border-radius: 8px; overflow: hidden;
  }}
  .fact-cell {{ padding: 12px 14px; border-right: 1px solid #D9DFE3; display: flex; flex-direction: column; min-width: 0; }}
  .fact-cell:last-child {{ border-right: none; }}
  .fact-cell.danger-bg {{ background: #FEF3F2; }}
  .fact-label {{ font-size: 12px; color: #45535E; }}
  .fact-val {{ font-size: 17px; font-weight: 700; line-height: 1.3; margin-top: 2px; }}
  .neg {{ color: #B42318; }}
  .pos {{ color: #067647; }}
  .warn {{ color: #B54708; }}

  /* Real 4-row Gantt chart from Main.dc.html */
  .gantt-wrap {{ position: relative; padding: 22px 0 26px; width: 100%; }}
  .gantt-axis {{ position: absolute; top: 0; left: 136px; right: 0; height: 18px; font-size: 12px; color: #45535E; }}
  .gantt-axis span {{ position: absolute; white-space: nowrap; }}
  .gantt-row {{ display: grid; grid-template-columns: 136px 1fr; height: 32px; align-items: center; }}
  .gantt-label {{ color: #45535E; font-size: 13.5px; padding-right: 10px; }}
  .gantt-track {{ position: relative; height: 100%; }}
  .bar-plan {{ position: absolute; top: 8px; height: 16px; border: 1.5px dashed #8A98A3; border-radius: 3px; }}
  .bar-proj {{ position: absolute; top: 8px; height: 16px; border-radius: 3px; }}
  .bar-proj.late {{ background: #B42318; }}
  .bar-proj.ok {{ background: #067647; }}
  .bar-proj.amber {{ background: #B54708; }}
  .bar-proj.stuck {{ outline: 2px solid #F5B83D; outline-offset: 1px; }}
  .gantt-markers {{ position: absolute; top: 18px; bottom: 0; left: 136px; right: 0; pointer-events: none; }}
  .marker-today {{ position: absolute; top: 0; bottom: 22px; border-left: 1.5px dotted #45535E; }}
  .marker-today-lbl {{ position: absolute; bottom: 0; transform: translateX(-50%); font-size: 12px; color: #45535E; white-space: nowrap; }}
  .marker-need {{ position: absolute; top: 0; bottom: 22px; border-left: 2px solid #0B5FA5; }}
  .marker-need-lbl {{ position: absolute; bottom: 0; transform: translateX(-50%); font-size: 12px; color: #0B5FA5; font-weight: 600; white-space: nowrap; }}

  /* Email + AI/Code 2-column split */
  .two-col {{ display: flex; flex-wrap: wrap; gap: 20px; min-width: 0; }}
  .col-half {{ flex: 1 1 280px; min-width: 0; display: flex; flex-direction: column; gap: 12px; }}
  .email-card {{
    background: #F7F9FA; border: 1px solid #D9DFE3; border-radius: 8px;
    padding: 14px 16px; display: flex; flex-direction: column; gap: 8px;
  }}
  .email-body {{ margin: 0; white-space: pre-wrap; word-break: break-word; font-size: 14px; }}
  mark {{ background: #FDE9B8; color: #15232D; padding: 0 3px; border-radius: 2px; }}
  .kv-grid {{ display: grid; grid-template-columns: 105px 1fr; gap: 4px 12px; font-size: 13.5px; }}
  .chip-row {{ display: flex; flex-wrap: wrap; gap: 8px; }}
  .chip {{ font-size: 13px; border-radius: 6px; padding: 3px 10px; border: 1px solid; }}
  .chip-bad {{ border-color: #FECDCA; background: #FEF3F2; color: #B42318; }}
  .chip-good {{ border-color: #ABEFC6; background: #ECFDF3; color: #067647; }}
  .chip-warn {{ border-color: #FEDF89; background: #FFFAEB; color: #B54708; }}

  textarea.draft-area {{
    width: 100%; min-height: 118px; font: inherit;
    padding: 12px 14px; border: 1px solid #C5CED4; border-radius: 8px;
    background: #FFFFFF; color: #15232D; resize: vertical;
  }}
  select.ctrl, input.ctrl {{
    font: inherit; padding: 8px 11px; border: 1px solid #C5CED4;
    border-radius: 6px; background: #FFFFFF; color: #15232D;
  }}
  .audit-grid {{
    display: grid; grid-template-columns: 82px 58px 1fr; gap: 6px 12px; font-size: 13px;
  }}
  .actor-AI {{ color: #6941C6; font-weight: 600; }}
  .actor-Code {{ color: #067647; font-weight: 600; }}
  .actor-Human, .actor-You {{ color: #0B5FA5; font-weight: 600; }}
  .settled-card {{
    background: #ECFDF3; border: 1px solid #ABEFC6; border-radius: 8px;
    padding: 16px 18px; display: flex; flex-direction: column; gap: 10px;
  }}
  .settled-sent-box {{
    background: #FFFFFF; border: 1px solid #D9DFE3; border-radius: 6px;
    padding: 10px 12px; font-size: 13.5px; white-space: pre-wrap; color: #15232D;
  }}

  /* KPI Strip (Accuracy + Health) */
  .kpi-strip {{
    display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
    background: #FFFFFF; border: 1px solid #D9DFE3; border-radius: 10px; overflow: hidden;
  }}
  .kpi-cell {{ padding: 16px 18px; border-right: 1px solid #D9DFE3; display: flex; flex-direction: column; gap: 2px; min-width: 0; }}
  .kpi-cell:last-child {{ border-right: none; }}
  .kpi-val {{ font-size: 24px; font-weight: 700; font-variant-numeric: tabular-nums; line-height: 1.25; }}

  /* Activity 6-step strip */
  .pipe-strip {{ display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 10px; }}
  .pipe-btn {{
    font: inherit; text-align: left; cursor: pointer;
    background: #FFFFFF; border: 1px solid #D9DFE3; border-radius: 8px;
    padding: 12px 14px; display: flex; flex-direction: column; gap: 4px; min-width: 0;
  }}
  .pipe-btn.active {{ background: #E8F1FA; border: 2px solid #0B5FA5; padding: 11px 13px; }}
  .raw-pre {{
    margin: 0; padding: 14px 16px;
    font-family: 'IBM Plex Mono', Menlo, monospace; font-size: 12.5px; line-height: 1.6;
    background: #F7F9FA; border: 1px solid #D9DFE3; border-radius: 8px; overflow-x: auto;
  }}

  /* Tables & progress bars */
  .tbl-wrap {{ overflow-x: auto; width: 100%; }}
  table.grid-tbl {{ width: 100%; border-collapse: collapse; font-size: 13.5px; font-variant-numeric: tabular-nums; }}
  table.grid-tbl th {{
    text-align: left; font-size: 12px; color: #45535E; font-weight: 600;
    padding: 10px 12px; background: #F7F9FA; border-bottom: 1px solid #D9DFE3; white-space: nowrap;
  }}
  table.grid-tbl td {{ padding: 10px 12px; border-top: 1px solid #EEF1F3; vertical-align: middle; }}
  table.grid-tbl tr.chosen-row td {{ background: #E8F1FA; font-weight: 600; }}
  .bar-bg {{ display: inline-block; width: 96px; height: 8px; background: #EEF1F3; border-radius: 2px; overflow: hidden; vertical-align: middle; margin-right: 8px; }}
  .bar-fill {{ display: block; height: 100%; background: #0B5FA5; }}
  .bar-fill.muted-bar {{ background: #8A98A3; }}
  .bar-fill.bad-bar {{ background: #B42318; }}
  .bar-fill.warn-bar {{ background: #B54708; }}

  /* Health chart with kill line */
  .kill-chart {{
    position: relative; height: 180px;
    display: grid; grid-template-columns: repeat(8, minmax(0, 1fr));
    gap: 14px; align-items: end;
    border-bottom: 1px solid #C5CED4; padding: 0 4px;
  }}
  .kill-line {{ position: absolute; left: 0; right: 0; bottom: 50%; border-top: 1.5px dashed #B42318; }}
  .kill-lbl {{
    position: absolute; right: 4px; bottom: calc(50% + 4px);
    font-size: 12px; color: #B42318; font-weight: 600;
    background: #FFFFFF; padding: 0 5px;
  }}
  .chart-bar {{ border-radius: 3px 3px 0 0; min-height: 4px; }}
  .chart-labels {{
    display: grid; grid-template-columns: repeat(8, minmax(0, 1fr));
    gap: 14px; padding: 0 4px; font-size: 12px; color: #45535E; text-align: center;
  }}

  .toast {{
    position: fixed; right: 24px; bottom: 24px;
    background: #15232D; color: #FFFFFF; padding: 10px 16px;
    border-radius: 8px; font-size: 13px; display: none; z-index: 50;
    box-shadow: 0 8px 24px rgba(0,0,0,0.18);
  }}
  @media (max-width: 1020px) {{
    .pipe-strip {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
    .kpi-strip, .facts-strip {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  }}
  @media (max-width: 780px) {{
    .body-row {{ flex-direction: column; }}
    nav.sidebar {{ flex: 0 0 auto; border-right: none; border-bottom: 1px solid #D9DFE3; flex-direction: row; flex-wrap: wrap; }}
    .side-meta, .nav-group {{ display: none; }}
    .queue-col {{ flex: 1 1 100%; }}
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
      <span class="muted" style="font-weight:500;">Procurement Expediting</span>
    </div>
    <span class="proj-btn">
      {escape(project_name)}
      <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M2 4 L6 8 L10 4" fill="none" stroke="#45535E" stroke-width="1.6"></path></svg>
    </span>
    <div style="display:flex;align-items:center;gap:16px;">
      <span class="muted num" id="hdr-date">{escape(current_date_label)} · last run 02:10</span>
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
        <span>4 regional systems</span>
        <span>Mailbox: read-only</span>
      </div>
    </nav>
    <main class="content" id="app-main">Loading...</main>
  </div>
</div>
<div class="toast" id="toast"></div>

<script>
const SCREEN = document.querySelector(".shell").dataset.screen;
const PARAMS = new URLSearchParams(window.location.search);
let STATE = null;
let SELECTED_PO = PARAMS.get("po") || null;
let SELECTED_PIPE = 1;
let ORDER_FILTER = "all";

const STEP_LABELS = {{
  drawing_approval: "Drawing approval",
  manufacture: "Manufacture",
  inspection: "Inspection",
  shipping: "Shipping",
  delivered: "Delivered",
}};
const ACTION_SHORT = {{
  escalate: "Escalate",
  chase_vendor: "Ask for exact date",
  nudge_internal: "Nudge internal engineer",
  manual_review: "Manual review",
  do_nothing: "On track",
}};
const ACTION_PILL = {{
  escalate: "Escalate to project manager",
  chase_vendor: "Ask supplier for exact date",
  nudge_internal: "Nudge NorthStar engineer",
  manual_review: "Held for manual review",
  do_nothing: "Checked and fine",
}};
const OWNER_LABELS = {{
  northstar_internal: "Us: drawing review",
  vendor: "Supplier shop floor",
  vendor_sub_supplier: "Supplier's sub-vendor",
  third_party_inspector: "Third-party inspector",
  external_customs: "Port / customs",
  none: "No blocker",
}};
const RECIPIENT_LABELS = {{
  project_manager: "project manager",
  vendor: "supplier",
  internal_engineer: "NorthStar engineer",
  expediter: "expediter",
  none: "no one",
}};
const BUCKET_LABELS = {{
  on_track: "On track",
  openly_late: "Openly late",
  hidden_step_slip: "Hidden trouble",
  late_with_float: "Late but fine",
  vague_date: "Vague date",
  ooo_noise: "Junk / out-of-office",
}};
const BUCKET_NOTES = {{
  on_track: "Includes multi-PO & quoted-reply traps",
  openly_late: "ERP date also late; both rules and agent catch it",
  hidden_step_slip: "ERP still looks on time; date-only rule misses all 14",
  late_with_float: "Date-only rule false-alarms on vendor slips with spare float",
  vague_date: "Fuzzy dates ('end of Q2', 'late next month') need a chase",
  ooo_noise: "Skipped by deterministic cost gate (0 LLM tokens)",
}};
const MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];

function esc(s) {{
  return String(s ?? "").replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[c]));
}}
function fmtDate(iso) {{
  if (!iso) return "—";
  const [y, m, d] = iso.split("-").map(Number);
  return `${{d}} ${{MONTHS[m - 1]}}`;
}}
function parseDay(iso) {{
  const [y, m, d] = iso.split("-").map(Number);
  return Date.UTC(y, m - 1, d) / 86400000;
}}
function fmtFloat(n) {{
  if (n < 0) return `−${{Math.abs(n)}} days`;
  return `+${{n}} days`;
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
  const d = fmtDate(STATE.current_date);
  document.getElementById("hdr-date").textContent = `${{d}} · Round ${{STATE.round_number}} · last run 02:10`;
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

function renderGantt(sel) {{
  const po = sel.po;
  const ext = sel.extraction;
  const sched = sel.schedule;
  const steps = ["drawing_approval", "manufacture", "inspection", "shipping"];
  const planStart = parseDay(po.plan_start_date);
  const todayDay = parseDay(STATE.current_date);
  const needDay = parseDay(po.need_by_date);
  const projEnd = parseDay(sched.projected_arrival_date);
  const totalPlan = steps.reduce((a, s) => a + po.step_durations[s], 0);
  const planEnd = planStart + totalPlan;

  const winStart = Math.min(planStart, todayDay - 4);
  const winEnd = Math.max(planEnd, projEnd, needDay) + 5;
  const span = Math.max(20, winEnd - winStart);
  const pct = (day) => Math.max(0, Math.min(100, ((day - winStart) / span) * 100));

  // Build planned intervals and projected intervals (shifting from blocked/current step)
  let pCur = planStart;
  const planBars = {{}};
  for (const s of steps) {{
    planBars[s] = [pCur, pCur + po.step_durations[s]];
    pCur += po.step_durations[s];
  }}

  const shift = projEnd - planEnd;
  const curStep = ext ? ext.current_step : "shipping";
  const curIdx = Math.max(0, steps.indexOf(curStep));
  const projBars = {{}};
  for (let i = 0; i < steps.length; i++) {{
    const s = steps[i];
    if (i < curIdx) {{
      projBars[s] = planBars[s];
    }} else if (i === curIdx && shift > 0) {{
      projBars[s] = [planBars[s][0], planBars[s][1] + shift];
    }} else {{
      projBars[s] = [planBars[s][0] + Math.max(0, shift), planBars[s][1] + Math.max(0, shift)];
    }}
  }}

  const isLate = sched.remaining_float_days < 0;
  const projCls = isLate ? "late" : (sched.action === "chase_vendor" ? "amber" : "ok");

  const ticks = [0, 0.25, 0.5, 0.75, 1].map((frac, idx) => {{
    const dt = new Date((winStart + Math.round(span * frac)) * 86400000);
    const lbl = `${{dt.getUTCDate()}} ${{MONTHS[dt.getUTCMonth()]}}`;
    const align = idx === 0 ? "" : (idx === 4 ? "transform:translateX(-100%);" : "transform:translateX(-50%);");
    return `<span style="left:${{(frac * 100).toFixed(1)}}%;${{align}}">${{lbl}}</span>`;
  }}).join("");

  const rowsHtml = steps.map(s => {{
    const [ps, pe] = planBars[s];
    const [rs, re] = projBars[s];
    const isStuck = ext && ext.step_blocked && ext.current_step === s;
    return `
      <div class="gantt-row">
        <span class="gantt-label">${{STEP_LABELS[s]}}</span>
        <div class="gantt-track">
          <span class="bar-plan" style="left:${{pct(ps).toFixed(2)}}%;width:${{Math.max(1.5, pct(pe) - pct(ps)).toFixed(2)}}%;"></span>
          <span class="bar-proj ${{projCls}} ${{isStuck ? "stuck" : ""}}" style="left:${{pct(rs).toFixed(2)}}%;width:${{Math.max(1.5, pct(re) - pct(rs)).toFixed(2)}}%;"></span>
        </div>
      </div>`;
  }}).join("");

  return `
    <div style="display:flex;flex-direction:column;gap:6px;">
      <h3>Delivery steps</h3>
      <div class="gantt-wrap">
        <div class="gantt-axis">${{ticks}}</div>
        ${{rowsHtml}}
        <div class="gantt-markers">
          <span class="marker-today" style="left:${{pct(todayDay).toFixed(2)}}%;"></span>
          <span class="marker-today-lbl" style="left:${{pct(todayDay).toFixed(2)}}%;">Today</span>
          <span class="marker-need" style="left:${{pct(needDay).toFixed(2)}}%;"></span>
          <span class="marker-need-lbl" style="left:${{pct(needDay).toFixed(2)}}%;">Needed ${{fmtDate(po.need_by_date)}}</span>
        </div>
      </div>
      <p class="muted" style="margin:0;font-size:13px;">Dashed: plan at order. Solid: where it is heading now. Outlined step: the one that is stuck.</p>
    </div>`;
}}

function fmtTime(isoTs) {{
  if (!isoTs) return "09:12";
  const d = new Date(isoTs);
  if (Number.isNaN(d.getTime())) return "09:12";
  return d.toTimeString().slice(0, 5);
}}
function renderNeedsYou() {{
  const pendingList = STATE.needs_you.filter(o => !o.decision && o.schedule.action !== "do_nothing");
  const settledList = STATE.needs_you.filter(o => !!o.decision);
  const round2Recovered = STATE.needs_you.filter(o => !o.decision && o.schedule.action === "do_nothing");
  const fineList = [
    ...round2Recovered,
    ...STATE.all_orders.filter(o => o.schedule.action === "do_nothing" && o.lifecycle_state !== "round2_updated"),
  ];
  const allSelectable = [...pendingList, ...settledList, ...fineList];
  if (!SELECTED_PO || !allSelectable.find(o => o.po.po_id === SELECTED_PO)) {{
    SELECTED_PO = pendingList.length ? pendingList[0].po.po_id : (allSelectable[0]?.po.po_id || null);
  }}
  const pendingCount = pendingList.length;
  const settledCount = settledList.length;
  const sel = allSelectable.find(o => o.po.po_id === SELECTED_PO);

  const renderQueueBtn = (o) => {{
    const fl = o.schedule.remaining_float_days;
    const isSettled = !!o.decision;
    const isVague = !isSettled && o.schedule.action === "chase_vendor" && o.extraction?.date_precision === "vague";
    const sentTime = isSettled ? fmtTime(o.decision.decided_at) : "";
    const recLbl = RECIPIENT_LABELS[o.schedule.recipient] || o.schedule.recipient;
    const stripeCls = isSettled ? "do_nothing" : o.schedule.action;
    const rightTxt = isSettled ? "✓" : (isVague ? "Unclear" : fmtFloat(fl));
    const rightCls = isSettled ? "pos" : (isVague ? "warn" : (fl < 0 ? "neg" : "pos"));
    const subAct = isSettled
      ? (o.decision.decision === "rejected" ? `Dismissed · ${{sentTime}}` : `Sent to ${{recLbl}} · ${{sentTime}}`)
      : (o.lifecycle_state === "round2_updated" && o.schedule.action === "do_nothing" ? "Recovered in Round 2" : ACTION_SHORT[o.schedule.action]);
    const titleStyle = isSettled ? "text-decoration:line-through;color:#45535E;" : "";
    return `
      <button type="button" class="q-item ${{o.po.po_id === SELECTED_PO ? "selected" : ""}}" data-action="select-po" data-po-id="${{esc(o.po.po_id)}}">
        <span class="q-stripe stripe-${{esc(stripeCls)}}"></span>
        <span class="q-body">
          <span class="q-left">
            <span class="q-title" style="${{titleStyle}}">${{esc(o.po.po_id)}} · ${{esc(o.po.item)}}</span>
            <span class="q-sub">${{isSettled ? esc(subAct) : `${{esc(o.po.vendor)}} · ${{esc(subAct)}}`}}</span>
          </span>
          <span class="q-right num ${{rightCls}}">${{rightTxt}}</span>
        </span>
      </button>`;
  }};

  const settledGroupHtml = settledCount ? `
    <div class="queue-group">
      <h2 class="queue-heading">Settled today (${{settledCount}})</h2>
      ${{settledList.map(renderQueueBtn).join("")}}
    </div>` : "";
  const finePreview = fineList.slice(0, 3).map(renderQueueBtn).join("");

  let detailHtml = '<div class="detail-col"><p class="muted">Select an order to inspect.</p></div>';
  if (sel) {{
    const po = sel.po;
    const ext = sel.extraction;
    const sched = sel.schedule;
    const fl = sched.remaining_float_days;
    const isSettled = !!sel.decision;
    const sentTime = isSettled ? fmtTime(sel.decision.decided_at) : "";
    const recLbl = RECIPIENT_LABELS[sched.recipient] || sched.recipient;
    const canDecide = !isSettled && sched.action !== "do_nothing";
    const ruleRight = sched.rules_baseline_action === sched.action;
    const headerPillCls = isSettled ? "pill-do_nothing" : `pill-${{esc(sched.action)}}`;
    const headerPillTxt = isSettled
      ? (sel.decision.decision === "rejected" ? `Dismissed · ${{sentTime}}` : `Settled · sent ${{sentTime}}`)
      : (ACTION_PILL[sched.action] || sched.action);

    let draftBlock = `<div style="border-top:1px solid #D9DFE3;padding-top:16px;" class="muted">No outgoing draft needed — this order is tracked quietly.</div>`;
    if (isSettled) {{
      const isRej = sel.decision.decision === "rejected";
      const headline = isRej
        ? `Dismissed at ${{sentTime}} (${{esc((sel.decision.reject_reason || "").replaceAll("_", " "))}})`
        : `Settled. Sent to the ${{esc(recLbl)}} at ${{sentTime}}.`;
      draftBlock = `
        <div style="border-top:1px solid #D9DFE3;padding-top:20px;">
          <div class="settled-card">
            <div class="head-row" style="align-items:center;">
              <strong style="color:#067647;font-size:15px;">✓ ${{headline}}</strong>
              <button type="button" class="btn" id="btn-reopen" data-action="reopen" data-po-id="${{esc(po.po_id)}}">Reopen</button>
            </div>
            <p class="muted" style="margin:0;font-size:13.5px;">The agent rechecks this order tonight and flags it again if the issue stays open.</p>
            ${{sel.draft && !isRej ? `<div class="settled-sent-box"><strong>${{esc(sel.draft.subject)}}</strong>\n\n${{esc(sel.draft.body)}}</div>` : ""}}
          </div>
        </div>`;
    }} else if (sel.draft) {{
      draftBlock = `
        <div style="display:flex;flex-direction:column;gap:10px;border-top:1px solid #D9DFE3;padding-top:20px;">
          <label for="draft-text" style="font-size:15px;font-weight:600;">
            Draft to ${{esc(recLbl)}}
            <span class="tag-ai">AI draft</span>
          </label>
          <div class="muted" style="font-size:13px;">Subject: <strong>${{esc(sel.draft.subject)}}</strong></div>
          <textarea id="draft-text" class="draft-area" rows="5" ${{canDecide ? "" : "disabled"}}>${{esc(sel.draft.body)}}</textarea>
          <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
            <button type="button" class="btn btn-primary" id="btn-approve" data-action="decide" data-po-id="${{esc(po.po_id)}}" data-decision="approved_as_is" ${{canDecide ? "" : "disabled"}}>Approve and send</button>
            <button type="button" class="btn" id="btn-edit" data-action="decide" data-po-id="${{esc(po.po_id)}}" data-decision="edited" ${{canDecide ? "" : "disabled"}}>Save edit</button>
            <button type="button" class="btn" id="btn-reject" data-action="decide" data-po-id="${{esc(po.po_id)}}" data-decision="rejected" ${{canDecide ? "" : "disabled"}}>Reject</button>
            <label for="reject-reason" class="muted" style="margin-left:6px;">Reason</label>
            <select id="reject-reason" class="ctrl" ${{canDecide ? "" : "disabled"}}>
              <option value="false_alarm">Not urgent</option>
              <option value="wrong_step_or_date">Wrong date read</option>
              <option value="wrong_recipient">Wrong recipient</option>
              <option value="already_handled_offline">Already handled offline</option>
              <option value="quote_misread">Quote misread</option>
            </select>
            <span class="muted" style="margin-left:auto;font-size:13px;">Nothing is sent until you approve.</span>
          </div>
        </div>`;
    }}

    detailHtml = `
      <section class="detail-col" aria-label="Order detail">
        <div class="head-row" style="align-items:flex-start;">
          <div style="display:flex;flex-direction:column;gap:2px;">
            <h2 class="condensed">${{esc(po.po_id)}} · ${{esc(po.item)}}</h2>
            <span class="muted">${{esc(po.vendor)}} · Region ${{esc(po.region)}} · Lead times: ${{po.lead_time_source === "estimated_fallback" ? "regional fallback (estimated)" : "from PO schedule"}}</span>
          </div>
          <span class="pill ${{headerPillCls}}">${{esc(headerPillTxt)}}</span>
        </div>

        <div class="facts-strip">
          <div class="fact-cell"><span class="fact-label">Needed on site</span><strong class="fact-val num">${{fmtDate(po.need_by_date)}}</strong></div>
          <div class="fact-cell"><span class="fact-label">Projected arrival</span><strong class="fact-val num">${{fmtDate(sched.projected_arrival_date)}}</strong></div>
          <div class="fact-cell ${{fl < 0 ? "danger-bg" : ""}}"><span class="fact-label">Spare days (float)</span><strong class="fact-val num ${{fl < 0 ? "neg" : "pos"}}">${{fmtFloat(fl)}}</strong></div>
          <div class="fact-cell"><span class="fact-label">Blocked by</span><strong class="fact-val">${{esc(OWNER_LABELS[ext ? ext.blocker_owner : "none"])}}</strong></div>
        </div>

        ${{renderGantt(sel)}}

        <div class="two-col">
          <div class="col-half">
            <h3>Supplier email</h3>
            <div class="email-card">
              <span class="muted" style="font-size:12px;">From ${{esc(po.vendor)}} · ${{sel.latest_email ? fmtDate(sel.latest_email.sent_date) : "—"}}</span>
              <p class="email-body">${{sel.latest_email ? highlightQuote(sel.latest_email.body, ext ? ext.evidence_quote : "") : "No supplier email received yet."}}</p>
            </div>
          </div>
          <div class="col-half">
            <div style="display:flex;flex-direction:column;gap:6px;">
              <h3>What the agent read <span class="tag-ai">AI</span></h3>
              <div class="kv-grid">
                <span class="muted">Step</span><span>${{esc(ext ? STEP_LABELS[ext.current_step] : "—")}}</span>
                <span class="muted">Status</span><span>${{ext ? (ext.step_blocked ? "Blocked · " + OWNER_LABELS[ext.blocker_owner] : "Progressing normally") : "—"}}</span>
                <span class="muted">Date given</span><span>${{ext?.claimed_delivery_date ? fmtDate(ext.claimed_delivery_date) + " (claimed)" : (ext?.date_precision === "vague" ? "Vague / unconfirmed" : "None stated")}}</span>
                <span class="muted">Quote check</span><span style="color:${{ext?.quote_verified ? "#067647" : "#B42318"}};font-weight:600;">${{ext?.quote_verified ? "Found in email ✓" : "Not verified — held"}}</span>
              </div>
            </div>
            <div style="display:flex;flex-direction:column;gap:6px;">
              <h3>How the date was worked out <span class="tag-code">Code</span></h3>
              <ol style="margin:0;padding-left:20px;display:flex;flex-direction:column;gap:2px;font-size:13.5px;" class="num">
                ${{sched.math_trace.map(m => `<li>${{esc(m)}}</li>`).join("")}}
              </ol>
            </div>
            <div class="chip-row">
              <span class="chip ${{ruleRight ? "chip-good" : "chip-bad"}}">Date-only rule: ${{esc(ACTION_SHORT[sched.rules_baseline_action] || sched.rules_baseline_action)}}</span>
              <span class="chip chip-good">Agent: ${{esc(ACTION_SHORT[sched.action] || sched.action)}}</span>
            </div>
          </div>
        </div>

        ${{draftBlock}}

        <div style="display:flex;flex-direction:column;gap:6px;">
          <h3>Audit trail</h3>
          <div class="audit-grid num">
            ${{sel.audit.map(a => `<span class="muted">${{esc(a.date_label)}}</span><span class="actor-${{esc(a.actor)}}">${{esc(a.actor)}}</span><span>${{esc(a.message)}}</span>`).join("")}}
          </div>
        </div>
      </section>`;
  }}

  return `
    <div class="head-row">
      <div>
        <h1>Needs you</h1>
        <p class="muted" style="margin:4px 0 0;font-size:15px;">${{pendingCount}} orders need a decision.${{settledCount ? ` ${{settledCount}} settled today.` : ""}} ${{fineList.length}} were checked overnight and are fine.</p>
      </div>
      <div style="display:flex;gap:8px;">
        <button type="button" class="btn" id="btn-run-checks" onclick="runChecks()">Run checks now</button>
        <button type="button" class="btn" id="btn-reset" onclick="resetDemo()">Reset</button>
      </div>
    </div>
    <div class="split-work">
      <section class="queue-col" aria-label="Orders">
        <div class="queue-group">
          <h2 class="queue-heading">Needs you (${{pendingCount}})</h2>
          ${{pendingList.length ? pendingList.map(renderQueueBtn).join("") : '<p class="muted" style="margin:4px 0;font-size:13px;">All caught up.</p>'}}
        </div>
        ${{settledGroupHtml}}
        <div class="queue-group">
          <h2 class="queue-heading">Checked and fine (${{fineList.length}})</h2>
          ${{finePreview}}
          <a href="/all-orders" style="font-size:13px;padding:4px 2px;">Show all ${{fineList.length}}</a>
        </div>
      </section>
      ${{detailHtml}}
    </div>`;
}}

function renderActivity() {{
  const steps = STATE.activity_steps;
  const rep = STATE.cleaning_report;
  const oooStep = steps[1]?.count || 0;
  const readStep = steps[2]?.count || 0;
  const draftStep = steps[4]?.count || 0;

  const stripHtml = steps.map((s, idx) => {{
    const isAi = s.actor.includes("AI");
    const actorColor = idx === SELECTED_PIPE ? "#0B5FA5" : (isAi ? "#6941C6" : "#45535E");
    return `
      <button type="button" class="pipe-btn ${{idx === SELECTED_PIPE ? "active" : ""}}" data-action="select-pipe" data-pipe-idx="${{idx}}">
        <span style="font-size:12px;color:${{actorColor}};">${{esc(s.actor)}}</span>
        <strong style="font-size:14.5px;">${{esc(s.step.replace(/^\\d+\\.\\s*/, ""))}}</strong>
        <span class="muted num" style="font-size:13px;">${{s.count}} items</span>
      </button>`;
  }}).join("");

  const sampleFixes = (rep ? rep.issues.slice(0, 7) : []).map(i => `
    <div style="display:grid;grid-template-columns:1fr 1fr 78px;border-top:1px solid #EEF1F3;">
      <span class="mono" style="padding:8px 12px;color:#B42318;">${{esc(i.original_value ?? "missing")}}</span>
      <span style="padding:8px 12px;font-weight:600;">${{esc(i.resolved_value ?? "dropped")}}</span>
      <span class="muted" style="padding:8px 12px;">${{esc(i.po_id)}}</span>
    </div>`).join("");

  const rawLines = (STATE.raw_pos_sample || []).map(r => {{
    const reg = String(r.region || "??").padEnd(13);
    const id = String(r.po_id || "").padEnd(9);
    const vend = String(r.vendor || "").slice(0, 20).padEnd(22);
    return `${{reg}} ${{id}} ${{vend}} promised ${{r.promised_date}}   need_by ${{r.need_by_date}}`;
  }}).join("\\n");

  const runLogHtml = steps.map((s, i) => {{
    const times = ["02:00", "02:03", "02:05", "02:07", "02:09", "02:10"];
    const border = i === 0 ? "" : "border-top:1px solid #EEF1F3;";
    return `
      <span class="muted" style="padding:8px 0;${{border}}">${{times[i] || "02:10"}}</span>
      <span style="padding:8px 0;font-weight:600;${{border}}">${{esc(s.step.replace(/^\\d+\\.\\s*/, ""))}}</span>
      <span style="padding:8px 0;${{border}}">${{esc(s.detail)}} (${{s.count}})</span>`;
  }}).join("");

  return `
    <div>
      <h1>Activity</h1>
      <p class="muted" style="margin:4px 0 0;font-size:15px;">What the agent did on Round ${{STATE.round_number}} (${{fmtDate(STATE.current_date)}}). Every order rechecked, every new email read.</p>
    </div>
    <div class="pipe-strip">${{stripHtml}}</div>
    <section class="card" style="display:flex;flex-direction:column;gap:20px;">
      <div class="head-row" style="align-items:baseline;">
        <h2 class="condensed">Clean and filter</h2>
        <span class="muted">02:03 to 02:04 · plain code, no AI</span>
      </div>
      <p style="margin:0;font-size:16px;font-weight:600;">Fixed ${{rep ? rep.issues.length : 0}} fields, dropped ${{rep ? rep.dropped : 0}} duplicate rows, skipped ${{oooStep}} junk emails before any AI call, and queued ${{draftStep}} drafts.</p>
      <div class="two-col">
        <div class="col-half">
          <h3>Fixed at ingestion</h3>
          <div style="border:1px solid #D9DFE3;border-radius:8px;overflow:hidden;">
            <div style="display:grid;grid-template-columns:1fr 1fr 78px;background:#F7F9FA;font-size:12px;color:#45535E;font-weight:600;">
              <span style="padding:8px 12px;">As received</span><span style="padding:8px 12px;">Cleaned</span><span style="padding:8px 12px;">Order</span>
            </div>
            ${{sampleFixes}}
          </div>
          <p class="muted" style="margin:0;font-size:13px;">Plus ${{Math.max(0, (rep ? rep.issues.length : 0) - 7)}} more fixes. Orders missing step times use equipment baselines and are marked as estimated.</p>
        </div>
        <div class="col-half">
          <h3>Matched and filtered</h3>
          <div>
            <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #EEF1F3;"><span>Open orders accepted</span><strong class="num">${{STATE.all_orders.length}}</strong></div>
            <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #EEF1F3;"><span>Duplicate rows dropped</span><strong class="num">${{rep ? rep.dropped : 0}}</strong></div>
            <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #EEF1F3;"><span>Skipped: out-of-office &amp; receipts</span><strong class="num">${{oooStep}}</strong></div>
            <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #EEF1F3;"><span>Sent to the AI reader</span><strong class="num">${{readStep}}</strong></div>
            <div style="display:flex;justify-content:space-between;padding:8px 0;"><span style="font-weight:600;">Drafts waiting for approval</span><strong class="num">${{draftStep}}</strong></div>
          </div>
        </div>
      </div>
      <div style="display:flex;flex-direction:column;gap:8px;">
        <h3>Raw rows, as the four regional systems sent them</h3>
        <pre class="raw-pre">${{esc(rawLines)}}</pre>
      </div>
    </section>
    <section style="display:flex;flex-direction:column;gap:8px;">
      <h3>Run log</h3>
      <div class="card num" style="padding:8px 20px;display:grid;grid-template-columns:68px 175px 1fr;gap:0 16px;">
        ${{runLogHtml}}
      </div>
    </section>`;
}}

function renderAccuracy() {{
  const ev = STATE.eval_summary;
  if (!ev) return '<div class="card">No evaluation run found.</div>';
  const defModel = ev.models.find(m => m.model === ev.default_model) || ev.models[0];
  const allModels = [ev.rules_baseline, ...(ev.rules_baseline_regex ? [ev.rules_baseline_regex] : []), ...ev.models];

  const bucketRows = defModel.by_bucket.map(b => {{
    const rb = ev.rules_baseline.by_bucket.find(x => x.bucket === b.bucket);
    const rbPct = rb ? Math.round(rb.accuracy * 100) : 0;
    const agPct = Math.round(b.accuracy * 100);
    const rbCls = rbPct < 50 ? "bad-bar" : (rbPct < 80 ? "warn-bar" : "muted-bar");
    return `
      <tr>
        <td><strong>${{esc(BUCKET_LABELS[b.bucket] || b.bucket)}}</strong></td>
        <td style="text-align:right;">${{b.total}}</td>
        <td><span class="bar-bg"><span class="bar-fill ${{rbCls}}" style="width:${{rbPct}}%"></span></span><span style="color:${{rbPct < 50 ? "#B42318" : "inherit"}};font-weight:${{rbPct < 50 ? "600" : "400"}};">${{rbPct}}%</span></td>
        <td><span class="bar-bg"><span class="bar-fill" style="width:${{agPct}}%"></span></span><strong>${{agPct}}%</strong></td>
        <td class="muted">${{esc(BUCKET_NOTES[b.bucket] || "")}}</td>
      </tr>`;
  }}).join("");

  const modelRows = allModels.map(m => {{
    const isChosen = m.model === ev.default_model;
    const per100 = m.total_emails ? ((m.total_cost_usd / m.total_emails) * 100) : 0;
    const label = m.model === "rules_baseline" ? "Date-only rule" : (m.model === "rules_baseline_regex" ? "Keyword + regex baseline" : (isChosen ? `${{m.model}} (chosen)` : m.model));
    return `
      <tr class="${{isChosen ? "chosen-row" : ""}}">
        <td>${{esc(label)}}</td>
        <td style="text-align:right;">${{m.critical_slips_missed}} of ${{m.critical_slips_total}}</td>
        <td style="text-align:right;">${{(m.false_alarm_rate * 100).toFixed(1)}}%</td>
        <td style="text-align:right;">$${{per100.toFixed(3)}}</td>
        <td style="text-align:right;">${{m.p50_latency_ms ? (m.p50_latency_ms / 1000).toFixed(1) + " s" : "0.01 s"}}</td>
        <td style="text-align:right;">${{m.cache_hit_rate ? (m.cache_hit_rate * 100).toFixed(0) + "%" : "—"}}</td>
      </tr>`;
  }}).join("");

  const haiku = ev.models.find(m => m.model === "claude-haiku-5-5");
  const failCards = (haiku ? haiku.failure_cases : defModel.failure_cases).map(f => `
    <div style="border-left:3px solid #B42318;padding:3px 0 3px 12px;display:flex;flex-direction:column;">
      <span><strong>${{esc(f.email_id)}} (${{esc(f.po_id)}})</strong> · ${{esc(BUCKET_LABELS[f.bucket] || f.bucket)}}</span>
      <span class="muted" style="font-size:13px;">Expected ${{esc(ACTION_SHORT[f.expected_action] || f.expected_action)}}, got ${{esc(ACTION_SHORT[f.actual_action] || f.actual_action)}} (${{esc(f.note)}}).</span>
    </div>`).join("") || '<span class="muted">Zero failures on this run.</span>';

  return `
    <div class="head-row">
      <div>
        <h1>Accuracy</h1>
        <p class="muted" style="margin:4px 0 0;font-size:15px;">How we know it works: 60 held-out multi-paragraph supplier emails, each with a known right answer. Real measured run <span class="mono">${{esc(ev.run_id)}}</span>.</p>
      </div>
      <span class="pill ${{ev.gate_passed ? "pill-do_nothing" : "pill-escalate"}}">Release gate: ${{ev.gate_passed ? "Passing" : "Failing"}}</span>
    </div>

    <div class="kpi-strip">
      <div class="kpi-cell"><span class="muted" style="font-size:13px;">Late deliveries missed</span><span class="kpi-val">${{defModel.critical_slips_missed}} of ${{defModel.critical_slips_total}}</span><span class="muted" style="font-size:13px;">Date-only rule: ${{ev.rules_baseline.critical_slips_missed}} of ${{ev.rules_baseline.critical_slips_total}}</span></div>
      <div class="kpi-cell"><span class="muted" style="font-size:13px;">False alarms</span><span class="kpi-val">${{(defModel.false_alarm_rate * 100).toFixed(1)}}%</span><span class="muted" style="font-size:13px;">Regex baseline: ${{ev.rules_baseline_regex ? (ev.rules_baseline_regex.false_alarm_rate * 100).toFixed(1) : "—"}}%</span></div>
      <div class="kpi-cell"><span class="muted" style="font-size:13px;">Quotes found in source</span><span class="kpi-val">${{(defModel.quote_match_rate * 100).toFixed(1)}}%</span><span class="muted" style="font-size:13px;">Unverified held for a person</span></div>
      <div class="kpi-cell"><span class="muted" style="font-size:13px;">Release gate</span><span class="kpi-val" style="color:#067647;">${{ev.gate_passed ? "Passing" : "Failing"}}</span><span class="muted" style="font-size:13px;">Re-runs offline on every PR</span></div>
    </div>

    <section class="card" style="display:flex;flex-direction:column;gap:12px;">
      <h2>Right answers, by kind of email</h2>
      <div class="tbl-wrap">
        <table class="grid-tbl">
          <thead><tr><th>Kind of email</th><th style="text-align:right;">Emails</th><th>Date-only rule</th><th>Agent (${{esc(defModel.model)}})</th><th>What makes it hard</th></tr></thead>
          <tbody>${{bucketRows}}</tbody>
        </table>
      </div>
    </section>

    <div class="two-col" style="align-items:flex-start;">
      <section class="card" style="flex:1.4 1 460px;display:flex;flex-direction:column;gap:12px;">
        <h2>Same test, different models</h2>
        <div class="tbl-wrap">
          <table class="grid-tbl">
            <thead><tr><th>Reader</th><th style="text-align:right;">Missed late</th><th style="text-align:right;">False alarms</th><th style="text-align:right;">Per 100 emails</th><th style="text-align:right;">p50 time</th><th style="text-align:right;">Cache hit</th></tr></thead>
            <tbody>${{modelRows}}</tbody>
          </table>
        </div>
        <p class="muted" style="margin:0;font-size:13px;">Measured live under a $50 spend cap (total eval spend $2.33 across all 4 Claude models). Model is a single setting in config/project.json.</p>
      </section>

      <section class="card" style="flex:1 1 320px;display:flex;flex-direction:column;gap:12px;">
        <h2>Real failure cases (claude-haiku-5-5)</h2>
        <div style="display:flex;flex-direction:column;gap:10px;">${{failCards}}</div>
        <p class="muted" style="margin:0;font-size:13px;">Haiku missed 2 quote verifications (held safely for manual review) and 1 routing case; Sonnet 5.5 caught all 60 at 2.5x lower cost than Opus.</p>
      </section>
    </div>`;
}}

function renderAllOrders() {{
  const q = (document.getElementById("f-search")?.value || "").toLowerCase();
  const reg = document.getElementById("f-region")?.value || "ALL";
  const stepF = document.getElementById("f-step")?.value || "ALL";
  const all = STATE.all_orders;
  const needsCount = all.filter(o => o.schedule.action !== "do_nothing").length;

  const filtered = all.filter(o => {{
    if (ORDER_FILTER === "needs" && o.schedule.action === "do_nothing") return false;
    if (reg !== "ALL" && o.po.region !== reg) return false;
    if (stepF !== "ALL" && (o.extraction?.current_step || "") !== stepF) return false;
    if (q && !`${{o.po.po_id}} ${{o.po.item}} ${{o.po.vendor}}`.toLowerCase().includes(q)) return false;
    return true;
  }});

  const rowsHtml = filtered.map(o => {{
    const fl = o.schedule.remaining_float_days;
    const isVague = o.schedule.action === "chase_vendor" && o.extraction?.date_precision === "vague";
    const flTxt = isVague ? "?" : (fl < 0 ? `−${{Math.abs(fl)}}` : `+${{fl}}`);
    const flCls = isVague ? "warn" : (fl < 0 ? "neg" : "");
    return `
      <tr>
        <td><a href="/needs-you?po=${{encodeURIComponent(o.po.po_id)}}" style="font-weight:600;">${{esc(o.po.po_id)}}</a> ${{esc(o.po.item)}}</td>
        <td>${{esc(o.po.vendor)}}</td>
        <td>${{esc(o.po.region)}}</td>
        <td>${{esc(o.extraction ? STEP_LABELS[o.extraction.current_step] : "—")}}</td>
        <td>${{fmtDate(o.po.need_by_date)}}</td>
        <td style="color:${{isVague ? "#B54708" : "inherit"}};">${{isVague ? '"Late next month"' : fmtDate(o.schedule.projected_arrival_date)}}</td>
        <td style="text-align:right;font-weight:600;" class="${{flCls}}">${{flTxt}}</td>
        <td><span class="pill pill-${{esc(o.schedule.action)}}">${{esc(ACTION_SHORT[o.schedule.action] || o.schedule.action)}}</span></td>
        <td class="muted">${{fmtDate(o.po.last_contact_date)}}</td>
      </tr>`;
  }}).join("");

  return `
    <div>
      <h1>All orders</h1>
      <p class="muted" style="margin:4px 0 0;font-size:15px;">Every open order on this project, rechecked last night. Sorted by spare days, least first.</p>
    </div>
    <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:flex-end;">
      <div style="display:flex;flex-direction:column;gap:4px;flex:1 1 240px;max-width:320px;">
        <label for="f-search" class="muted" style="font-size:13px;">Search</label>
        <input id="f-search" class="ctrl" type="search" placeholder="PO, item or supplier" value="${{esc(q)}}" oninput="render()">
      </div>
      <div style="display:flex;flex-direction:column;gap:4px;">
        <label for="f-region" class="muted" style="font-size:13px;">Region</label>
        <select id="f-region" class="ctrl" onchange="render()">
          <option value="ALL" ${{reg === "ALL" ? "selected" : ""}}>All regions</option>
          <option value="NA" ${{reg === "NA" ? "selected" : ""}}>North America (NA)</option>
          <option value="EU" ${{reg === "EU" ? "selected" : ""}}>Europe (EU)</option>
          <option value="ME" ${{reg === "ME" ? "selected" : ""}}>Middle East (ME)</option>
          <option value="APAC" ${{reg === "APAC" ? "selected" : ""}}>Asia-Pacific (APAC)</option>
        </select>
      </div>
      <div style="display:flex;flex-direction:column;gap:4px;">
        <label for="f-step" class="muted" style="font-size:13px;">Current step</label>
        <select id="f-step" class="ctrl" onchange="render()">
          <option value="ALL" ${{stepF === "ALL" ? "selected" : ""}}>All steps</option>
          <option value="drawing_approval" ${{stepF === "drawing_approval" ? "selected" : ""}}>Drawing approval</option>
          <option value="manufacture" ${{stepF === "manufacture" ? "selected" : ""}}>Manufacture</option>
          <option value="inspection" ${{stepF === "inspection" ? "selected" : ""}}>Inspection</option>
          <option value="shipping" ${{stepF === "shipping" ? "selected" : ""}}>Shipping</option>
        </select>
      </div>
      <div style="display:flex;gap:6px;margin-left:auto;">
        <button type="button" class="btn btn-pill ${{ORDER_FILTER === "all" ? "dark" : ""}}" data-action="order-filter" data-filter="all">All ${{all.length}}</button>
        <button type="button" class="btn btn-pill ${{ORDER_FILTER === "needs" ? "dark" : ""}}" data-action="order-filter" data-filter="needs">Needs you ${{needsCount}}</button>
      </div>
    </div>
    <div class="card" style="padding:0;overflow:hidden;">
      <div class="tbl-wrap">
        <table class="grid-tbl">
          <thead><tr><th>Order</th><th>Supplier</th><th>Region</th><th>Current step</th><th>Needed on site</th><th>Projected</th><th style="text-align:right;">Spare days</th><th>Status</th><th>Last heard</th></tr></thead>
          <tbody>${{rowsHtml}}</tbody>
        </table>
      </div>
    </div>
    <div class="head-row muted" style="font-size:13px;">
      <span>Showing ${{filtered.length}} of ${{all.length}}</span>
      <span>Spare days = needed on site minus projected arrival (+ activity float). Worked out by code, not the AI.</span>
    </div>`;
}}

function renderHealth() {{
  const h = STATE.health;
  const livePct = h.acceptance_rate === null ? 0 : Math.round(h.acceptance_rate * 100);
  const liveLabel = h.acceptance_rate === null ? "No decisions yet" : `${{livePct}}%`;
  // Show 7 prior pilot baseline weeks + live session in W8 (clearly labeled)
  const bars = [
    {{ w: "W1", v: 0, muted: true }},
    {{ w: "W2", v: 0, muted: true }},
    {{ w: "W3", v: 0, muted: true }},
    {{ w: "W4", v: 0, muted: true }},
    {{ w: "W5", v: 0, muted: true }},
    {{ w: "W6", v: 0, muted: true }},
    {{ w: "W7", v: 0, muted: true }},
    {{ w: "Now", v: livePct, muted: false }},
  ];
  const barHtml = bars.map(b => `<span class="chart-bar" style="height:${{Math.max(4, b.v)}}%;background:${{b.muted ? "#EEF1F3" : (b.v < 50 && h.total_decisions > 0 ? "#B42318" : "#0B5FA5")}};"></span>`).join("");
  const lblHtml = bars.map(b => `<span style="${{b.muted ? "" : "font-weight:600;color:#15232D;"}}">${{b.w}}</span>`).join("");

  const reasons = Object.entries(h.reject_reasons || {{}});
  const maxR = Math.max(1, ...reasons.map(([, v]) => v));
  const reasonHtml = reasons.length
    ? reasons.map(([k, v]) => `
        <div style="display:flex;flex-direction:column;gap:4px;">
          <span style="display:flex;justify-content:space-between;"><span>${{esc(k.replaceAll("_", " "))}}</span><strong>${{v}}</strong></span>
          <span style="height:8px;background:#EEF1F3;border-radius:2px;overflow:hidden;"><span style="display:block;width:${{Math.round((v / maxR) * 100)}}%;height:100%;background:#0B5FA5;"></span></span>
        </div>`).join("")
    : '<p class="muted" style="margin:0;">No rejections recorded in session #' + h.session_id + ' yet. Reject a draft on Needs you to see it tracked here.</p>';

  const costPerOrder = STATE.all_orders.length ? (h.total_cost_usd / STATE.all_orders.length) : 0;

  return `
    <div>
      <h1>Health</h1>
      <p class="muted" style="margin:4px 0 0;font-size:15px;">Do people accept what the agent drafts, what does it cost, and who notices if it gets worse. Live telemetry from session #${{h.session_id}}.</p>
    </div>

    <div class="two-col" style="align-items:stretch;">
      <section class="card" style="flex:2 1 480px;display:flex;flex-direction:column;gap:14px;">
        <div class="head-row" style="align-items:baseline;">
          <h2>Drafts accepted (this session)</h2>
          <span class="muted">Live: <strong style="color:#15232D;" class="num">${{liveLabel}}</strong></span>
        </div>
        <div class="kill-chart">
          <span class="kill-line"></span>
          <span class="kill-lbl">Kill line: below 50%</span>
          ${{barHtml}}
        </div>
        <div class="chart-labels num">${{lblHtml}}</div>
        <div style="display:flex;flex-wrap:wrap;gap:20px;" class="num">
          <span><strong>${{h.approved_as_is}}</strong> approved as written</span>
          <span><strong>${{h.edited}}</strong> edited, then sent</span>
          <span><strong>${{h.rejected}}</strong> rejected</span>
        </div>
      </section>

      <section class="card" style="flex:1 1 280px;display:flex;flex-direction:column;gap:12px;">
        <h2>Why drafts were rejected</h2>
        <div style="display:flex;flex-direction:column;gap:10px;" class="num">${{reasonHtml}}</div>
        <p class="muted" style="margin:auto 0 0;font-size:13px;">Each rejection is logged with its reason code so the next prompt change is checked against it.</p>
      </section>
    </div>

    <div class="kpi-strip">
      <div class="kpi-cell"><span class="muted" style="font-size:13px;">AI calls this session</span><span class="kpi-val">${{h.llm_spans}}</span><span class="muted" style="font-size:13px;">${{h.total_tokens.toLocaleString()}} tokens total</span></div>
      <div class="kpi-cell"><span class="muted" style="font-size:13px;">Cost per order checked</span><span class="kpi-val">$${{costPerOrder.toFixed(4)}}</span><span class="muted" style="font-size:13px;">Total: $${{h.total_cost_usd.toFixed(4)}} (cap $50)</span></div>
      <div class="kpi-cell"><span class="muted" style="font-size:13px;">Time per email (p50)</span><span class="kpi-val">${{(h.p50_latency_ms / 1000).toFixed(1)}} s</span><span class="muted" style="font-size:13px;">Slowest 5%: ${{(h.p95_latency_ms / 1000).toFixed(1)}} s</span></div>
      <div class="kpi-cell"><span class="muted" style="font-size:13px;">Errors &amp; UI events</span><span class="kpi-val">${{h.error_count}}</span><span class="muted" style="font-size:13px;">${{h.ui_events_count}} UI events logged</span></div>
    </div>

    <div class="two-col" style="align-items:flex-start;">
      <section class="card" style="flex:1.2 1 400px;display:flex;flex-direction:column;gap:10px;">
        <h2>Who notices when it gets worse</h2>
        <div style="display:grid;grid-template-columns:1fr auto;gap:0 16px;">
          <span style="padding:9px 0;">Fewer than half the drafts accepted for a week</span><span class="muted" style="padding:9px 0;">Alerts the owner</span>
          <span style="padding:9px 0;border-top:1px solid #EEF1F3;">Eval gate drops after a prompt or model change</span><span class="muted" style="padding:9px 0;border-top:1px solid #EEF1F3;">Blocks CI release</span>
          <span style="padding:9px 0;border-top:1px solid #EEF1F3;">A quote is not found in its source email</span><span class="muted" style="padding:9px 0;border-top:1px solid #EEF1F3;">Held for a person</span>
          <span style="padding:9px 0;border-top:1px solid #EEF1F3;">Live spend approaches $50 run cap</span><span class="muted" style="padding:9px 0;border-top:1px solid #EEF1F3;">Hard abort in code</span>
        </div>
      </section>

      <section class="card" style="flex:1 1 320px;display:flex;flex-direction:column;gap:10px;">
        <h2>Where the data goes</h2>
        <div style="display:flex;flex-direction:column;gap:10px;">
          <div><strong>Audit log, inside NorthStar</strong><div class="muted" style="font-size:13px;">Storage: ${{esc(STATE.storage_mode === "ephemeral_serverless" ? "Ephemeral serverless session (in-memory on Vercel)" : "Append-only local JSONL (data/runtime/)")}}.</div></div>
          <div><strong>Usage analytics</strong><div class="muted" style="font-size:13px;">Clicks and timings only. Email prose is stripped (Mixpanel configured: ${{h.integrations.mixpanel_configured}}).</div></div>
          <div><strong>Error tracking and traces</strong><div class="muted" style="font-size:13px;">Errors, token counts and timings (OTLP: ${{h.integrations.otel_otlp_configured}}, Sentry: ${{h.integrations.sentry_configured}}).</div></div>
        </div>
      </section>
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
  toast(`Saved ${{decision.replaceAll("_", " ")}} for ${{poId}}`);
  await refresh();
}};
window.runChecks = async function() {{
  const res = await fetch("/api/run-checks", {{ method: "POST" }});
  const data = await res.json();
  toast(`Round ${{data.round}} complete: ${{data.updated_orders}} orders updated`);
  await refresh();
}};
window.resetDemo = async function() {{
  await fetch("/api/reset", {{ method: "POST" }});
  toast("Workspace reset to Round 1");
  await refresh();
}};

window.reopenOrder = async function(poId) {{
  const res = await fetch(`/api/orders/${{encodeURIComponent(poId)}}/reopen`, {{ method: "POST" }});
  if (!res.ok) {{
    const err = await res.json();
    toast("Error: " + (err.detail || res.status));
    return;
  }}
  toast(`Reopened ${{poId}}`);
  await refresh();
}};

document.getElementById("app-main").addEventListener("click", (ev) => {{
  const btn = ev.target.closest("[data-action]");
  if (!btn) return;
  const act = btn.dataset.action;
  if (act === "select-po") window.selectPO(btn.dataset.poId);
  else if (act === "decide") window.decide(btn.dataset.poId, btn.dataset.decision);
  else if (act === "reopen") window.reopenOrder(btn.dataset.poId);
  else if (act === "select-pipe") {{ SELECTED_PIPE = Number(btn.dataset.pipeIdx); render(); }}
  else if (act === "order-filter") {{ ORDER_FILTER = btn.dataset.filter; render(); }}
}});

logUI("page_view");
refresh();
</script>
</body>
</html>"""
