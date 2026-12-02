"""Browser end-to-end tests: every action on every screen, as a person would click it.

Runs against BASE_URL if set (e.g. the Vercel preview), else starts the app locally the way
Vercel runs it (api/index.py, two workers, shared event log). Uses the installed Chrome.

Risks covered: an action that does not stick, state that differs between server instances,
code words or ISO dates leaking onto the screen, a design element missing, a slow first paint.
"""

import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Browser, Page, expect, sync_playwright

pytestmark = pytest.mark.e2e
ROOT = Path(__file__).resolve().parents[2]
SCREENS = ["/needs-you", "/all-orders", "/activity", "/accuracy", "/health"]
CODE_WORDS = re.compile(
    r"\b(do_nothing|chase_vendor|nudge_internal|manual_review|northstar_internal|"
    r"vendor_sub_supplier|third_party_inspector|external_customs|approved_as_is|"
    r"wrong_step_or_date|quote_verified|blocked=|drawing_approval|project_manager|"
    r"configured: (true|false))\b"
)
ISO_DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b")


def _auth_headers() -> dict[str, str]:
    """Protected Vercel previews: pass the short-lived dev OIDC token (never printed)."""
    token = os.environ.get("VERCEL_OIDC_TOKEN")
    if os.environ.get("BASE_URL") and token:
        return {"x-vercel-trusted-oidc-idp-token": token}
    return {}


def _open(url: str, method: str = "GET") -> Any:
    req = urllib.request.Request(url, method=method, headers=_auth_headers())
    return urllib.request.urlopen(req, timeout=15)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def base_url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    external = os.environ.get("BASE_URL")
    if external:
        yield external.rstrip("/")
        return
    port = _free_port()
    env = {
        **os.environ,
        "NORTHSTAR_STORE": "local",
        "NORTHSTAR_RUNTIME_DIR": str(tmp_path_factory.mktemp("runtime")),
    }
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api.index:app", "--port", str(port), "--workers", "2"],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(f"{url}/healthz", timeout=1)
            break
        except OSError:
            time.sleep(0.1)
    yield url
    proc.terminate()
    proc.wait(timeout=10)


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        yield b
        b.close()


@pytest.fixture
def page(browser: Browser, base_url: str) -> Iterator[Page]:
    _open(f"{base_url}/api/reset", method="POST")
    ctx = browser.new_context(
        viewport={"width": 1440, "height": 1000},
        base_url=base_url,
        extra_http_headers=_auth_headers(),
    )
    pg = ctx.new_page()
    yield pg
    ctx.close()


def _state(base_url: str) -> dict:
    with _open(f"{base_url}/api/state") as r:
        return json.loads(r.read())


def _summary(page: Page) -> str:
    return page.locator("#summary").inner_text()


# --- Every screen: renders filled on first paint, plain language only ------------------------


@pytest.mark.parametrize("path", SCREENS)
def test_screen_renders_filled_with_no_code_words(page: Page, path: str) -> None:
    resp = page.goto(path)
    assert resp is not None and resp.status == 200
    html = resp.text()
    assert "Loading" not in html, "screen must arrive filled (server-rendered)"
    text = page.evaluate(
        "() => { const m = document.querySelector('main').cloneNode(true);"
        " m.querySelectorAll('.raw-pre, .trace').forEach(e => e.remove()); return m.innerText; }"
    )
    assert not CODE_WORDS.search(text), CODE_WORDS.search(text)
    assert not ISO_DATE.search(text), ISO_DATE.search(text)
    expect(page.locator("#nav-badge")).not_to_have_text("0")


def test_favicon_and_health_endpoint(page: Page, base_url: str) -> None:
    assert _open(f"{base_url}/favicon.ico").status == 200
    assert _open(f"{base_url}/healthz").status == 200


# --- Needs you ---------------------------------------------------------------------------


def test_needs_you_shows_the_hero_order_like_the_design(page: Page) -> None:
    page.goto("/needs-you")
    expect(page.locator("section.detail-col h2")).to_have_text("PO-4471 · Switchgear panels")
    expect(page.locator(".gantt-row")).to_have_count(4)
    expect(page.locator(".bar-proj.stuck")).to_have_count(1)
    expect(page.locator("#chip-rule")).to_have_text("Date-only rule: On track")
    expect(page.locator("#chip-agent")).to_have_text("Agent: Escalate")
    expect(page.locator(".email-body mark")).to_contain_text("waiting on your comments")
    expect(page.locator(".fact-val").nth(2)).to_have_text("−11 days")


def test_needs_you_leads_with_money_at_risk_and_four_tiles(page: Page) -> None:
    page.goto("/needs-you")
    expect(page.locator("#money-line")).to_have_text(
        "7 orders need you, $4.4M of equipment, 4 will delay the project (no spare days left)."
    )
    tiles = page.locator("#needs-tiles .kpi-cell")
    expect(tiles).to_have_count(4)
    expect(tiles.nth(0)).to_contain_text("Open orders")
    expect(tiles.nth(0).locator(".kpi-val")).to_have_text("33")


def test_approve_settles_and_reopen_restores(page: Page, base_url: str) -> None:
    page.goto("/needs-you")
    before = int(page.locator("#nav-badge").inner_text())
    page.locator("#btn-approve").click()
    expect(page.locator("#detail-pill")).to_contain_text("Settled · sent")
    expect(page.locator("#nav-badge")).to_have_text(str(before - 1))
    expect(page.locator(".queue-heading", has_text="Settled today (1)")).to_be_visible()
    expect(page.locator("#settled-card")).to_contain_text("Sent to the project manager")
    expect(page.locator("#audit")).to_contain_text("Approved as written and sent.")
    page.reload()
    expect(page.locator("#detail-pill")).to_contain_text("Settled · sent")
    page.locator("#btn-reopen").click()
    expect(page.locator("#nav-badge")).to_have_text(str(before))
    expect(page.locator("#btn-approve")).to_be_visible()
    expect(page.locator("#audit")).to_contain_text("Reopened for another look.")


def test_edit_sends_the_edited_text(page: Page) -> None:
    page.goto("/needs-you?po=PO-4502")
    page.locator("#draft-text").fill("E2E edited message for the project manager.")
    page.locator("#btn-edit").click()
    expect(page.locator("#settled-card")).to_contain_text("E2E edited message")
    expect(page.locator("#audit")).to_contain_text("Edited the draft and sent it.")


def test_dismiss_shows_the_chosen_reason_and_is_not_a_success(page: Page) -> None:
    page.goto("/needs-you?po=PO-4560")
    page.locator("#reject-reason").select_option(label="Wrong date read")
    page.locator("#btn-reject").click()
    card = page.locator("#settled-card")
    expect(card).to_contain_text("Reason: Wrong date read")
    expect(card).to_contain_text("Nothing was sent")
    expect(card).to_have_class(re.compile(r"\bneutral\b"))
    expect(page.locator("#detail-pill")).to_have_class(re.compile(r"pill-neutral"))
    expect(page.locator("#audit")).to_contain_text("Dismissed: wrong date or step read.")


def test_failed_draft_is_shown_honestly_and_can_be_written_by_hand(page: Page) -> None:
    page.goto("/needs-you?po=PO-4588")
    expect(page.locator(".draft-failed")).to_be_visible()
    expect(page.locator("#btn-approve")).to_have_count(0)
    page.locator("#draft-text").fill("Hand-written escalation for PO-4588.")
    page.locator("#btn-edit").click()
    expect(page.locator("#settled-card")).to_contain_text("Hand-written escalation")


def test_vague_date_shows_the_quote_and_unknown_spare_days(page: Page) -> None:
    page.goto("/needs-you?po=PO-4533")
    expect(page.locator(".fact-val").nth(1)).to_have_text('"end of Q2"')
    expect(page.locator(".fact-val").nth(2)).to_have_text("?")
    expect(page.locator("#detail-pill")).to_have_text("Ask supplier for exact date")


def test_run_checks_moves_to_the_reply_round_once(page: Page) -> None:
    page.goto("/needs-you")
    expect(page.locator("#hdr-date")).to_contain_text("Fri 15 May · last run 02:10")
    page.locator("#btn-run-checks").click()
    expect(page.locator("#hdr-date")).to_contain_text("Sat 16 May")
    expect(page.locator("#hdr-date")).not_to_contain_text("02:10")
    expect(page.locator(".toast")).to_contain_text("supplier replies read")
    page.locator("#btn-run-checks").click()
    expect(page.locator(".toast")).to_contain_text("no new replies")


def test_reset_returns_the_clean_demo(page: Page) -> None:
    page.goto("/needs-you")
    clean = _summary(page)
    page.locator("#btn-approve").click()
    page.locator("#btn-run-checks").click()
    page.locator("#btn-reset").click()
    expect(page.locator("#summary")).to_have_text(clean)
    expect(page.locator("#hdr-date")).to_contain_text("Fri 15 May")


def test_every_server_instance_shows_the_same_state(page: Page, base_url: str) -> None:
    page.goto("/needs-you")
    page.locator("#btn-approve").click()
    expect(page.locator("#detail-pill")).to_contain_text("Settled")
    seen = {
        (s["round_number"], len(s["needs_you"]), len(s["settled"]))
        for s in (_state(base_url) for _ in range(12))
    }
    assert len(seen) == 1, seen


# --- All orders --------------------------------------------------------------------------


def test_all_orders_filters_chips_and_links(page: Page) -> None:
    page.goto("/all-orders")
    rows = page.locator("table.orders-tbl tbody tr")
    total = rows.count()
    assert total >= 30
    page.locator("#f-search").fill("Voltaro")
    expect(rows.first).to_contain_text("Voltaro")
    page.goto("/all-orders?region=NA")
    for cell in page.locator("table.orders-tbl tbody tr td:nth-child(3)").all_inner_texts():
        assert cell == "NA"
    page.goto("/all-orders?q=zzzz-no-match")
    expect(rows).to_have_count(1)
    expect(rows.first).to_contain_text("No orders match")
    page.goto("/all-orders?view=quiet")
    expect(rows.first).to_contain_text("PO-4540")
    expect(rows.first).to_contain_text("quiet")
    page.goto("/all-orders?view=needs")
    expect(page.locator("table.orders-tbl")).to_contain_text('"end of Q2"')
    page.locator("table.orders-tbl a", has_text="PO-4471").click()
    expect(page.locator("section.detail-col h2")).to_contain_text("PO-4471")


# --- Activity ----------------------------------------------------------------------------


def test_activity_step_cards_switch_the_panel(page: Page) -> None:
    page.goto("/activity")
    expect(page.locator("#step-panel h2")).to_have_text("Ingest")
    page.goto("/activity?step=clean")
    expect(page.locator("#step-panel h2")).to_have_text("Clean and filter")
    expect(page.locator(".held-box")).to_contain_text("Held for you: 1 email")
    titles = {
        "ingest": "Ingest",
        "read": "Read emails",
        "recompute": "Recompute dates",
        "draft": "Draft messages",
        "approve": "Approve",
    }
    for key, title in titles.items():
        page.locator(f'.pipe-btn[data-step="{key}"]').click()
        expect(page.locator("#step-panel h2")).to_have_text(title)
        expect(page.locator(f'.pipe-btn[data-step="{key}"]')).to_have_class(re.compile("active"))


# --- Accuracy and Health -----------------------------------------------------------------


def test_accuracy_shows_measured_numbers_and_kept_failures(page: Page) -> None:
    page.goto("/accuracy")
    expect(page.locator(".kpi-cell")).to_have_count(4)
    expect(page.locator("section.card").nth(1).locator("tr.chosen-row")).to_have_count(1)
    expect(page.locator("main")).not_to_contain_text("Sample numbers")
    history = page.locator("#history tbody tr")
    expect(history).to_have_count(2)
    expect(history.first).to_contain_text("Held-out v2")
    expect(history.nth(1)).to_contain_text("Inflated")


def test_ai_trace_shows_input_output_tokens_and_cost(page: Page) -> None:
    page.goto("/needs-you")
    trace = page.locator("#trace")
    trace.locator("summary").click()
    calls = trace.locator(".trace-call")
    expect(calls).to_have_count(2)
    expect(calls.first).to_contain_text("extract_v2")
    expect(calls.first).to_contain_text("tokens")
    expect(calls.first.locator("pre").first).to_contain_text("PO-4471")
    expect(calls.nth(1)).to_contain_text("draft_v2")
    expect(trace.locator("summary")).to_contain_text("model calls · $")


def test_buttons_show_a_busy_state_while_sending(page: Page) -> None:
    page.goto("/needs-you")
    page.route("**/actions/decide", lambda route: (time.sleep(0.6), route.continue_()))
    page.locator("#btn-approve").click()
    expect(page.locator("#btn-approve")).to_contain_text("Sending…")
    expect(page.locator("#detail-pill")).to_contain_text("Settled")


def test_health_dashboards_have_no_empty_weeks(page: Page) -> None:
    page.goto("/health")
    expect(page.locator(".chart-bar")).to_have_count(8)
    expect(page.locator(".chart-bar.sample")).to_have_count(7)
    expect(page.locator("main")).to_contain_text("sample numbers for illustration")
    expect(page.locator("main")).to_contain_text("gen_ai.request.model")


# --- Phone width -------------------------------------------------------------------------


@pytest.mark.parametrize("path", SCREENS)
def test_no_sideways_scroll_on_a_phone(browser: Browser, base_url: str, path: str) -> None:
    ctx = browser.new_context(
        viewport={"width": 400, "height": 850},
        base_url=base_url,
        extra_http_headers=_auth_headers(),
    )
    pg = ctx.new_page()
    pg.goto(path)
    width = pg.evaluate("document.documentElement.scrollWidth")
    ctx.close()
    assert width <= 400
