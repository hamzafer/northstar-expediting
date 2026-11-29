"""The held-out eval set is internally consistent and does not leak into prompts or baselines.

Risks: a wrong answer key (labels that the domain rules would not produce), auto-reply
detection drifting, and the prompt or keyword rule quoting eval wording (which inflates scores).
"""

import json
import re
from pathlib import Path

from northstar.config import REPO_ROOT, load_project_config
from northstar.extraction import is_ooo_noise
from northstar.extraction.service import DRAFT_PROMPT, EXTRACT_PROMPT, PROMPTS_DIR
from northstar.ingestion import clean_pos
from northstar.schedule import engine, recompute_schedule
from northstar.schemas import EmailExtraction, VendorEmail

EVAL = REPO_ROOT / "data" / "eval"


def _load(name: str) -> list[dict]:
    return json.loads((EVAL / name).read_text(encoding="utf-8"))


def test_engine_on_perfect_reads_reproduces_every_label() -> None:
    cfg = load_project_config()
    pos = {p.po_id: p for p in clean_pos(_load("raw_pos.json"), cfg).cleaned}
    facts = {f["email_id"]: f for f in _load("oracle_facts.json")}
    for gt in _load("ground_truth.json"):
        if gt["is_ooo_noise"]:
            continue
        f = facts[gt["email_id"]]
        ext = EmailExtraction(
            po_id=gt["po_id"],
            current_step=f["current_step"],
            step_blocked=f["step_blocked"],
            blocker_owner=f["blocker_owner"],
            claimed_delivery_date=f["claimed_delivery_date"],
            step_expected_done_date=f["step_expected_done_date"],
            date_precision=f["date_precision"],
            vague_window_start=f["vague_window_start"],
            vague_window_end=f["vague_window_end"],
            evidence_quote=f["evidence_quote"],
            confidence=1.0,
            quote_verified=True,
        )
        res = recompute_schedule(pos[gt["po_id"]], ext, cfg.reference_today, cfg)
        assert res.action == gt["expected_action"], gt["email_id"]
        assert (res.remaining_float_days < 0) == gt["is_critical_slip"], gt["email_id"]


def test_noise_gate_never_skips_a_real_update() -> None:
    emails = {e["email_id"]: VendorEmail.model_validate(e) for e in _load("emails.json")}
    for gt in _load("ground_truth.json"):
        if not gt["is_ooo_noise"]:
            assert not is_ooo_noise(emails[gt["email_id"]]), gt["email_id"]


def _shingles(text: str, n: int = 6) -> set[str]:
    words = re.findall(r"[a-z0-9']+", text.lower())
    return {" ".join(words[i : i + n]) for i in range(len(words) - n + 1)}


def test_prompts_and_keyword_rule_do_not_quote_eval_emails() -> None:
    eval_text = set().union(*(_shingles(e["body"]) for e in _load("emails.json")))
    for name in (EXTRACT_PROMPT, DRAFT_PROMPT):
        leaked = _shingles((PROMPTS_DIR / name).read_text(encoding="utf-8")) & eval_text
        assert not leaked, f"{name} shares wording with the eval set: {sorted(leaked)[:3]}"
    keyword_source = Path(engine.__file__).read_text(encoding="utf-8")
    phrases = re.findall(
        r"\b[a-z][a-z ]{12,}\b",
        " ".join([engine._REGEX_LATE_RE, engine._REGEX_VAGUE_RE, engine._REGEX_NOISE_RE]),
    )
    for phrase in phrases:
        assert phrase not in " ".join(e["body"].lower() for e in _load("emails.json")), phrase
    assert keyword_source  # module readable
