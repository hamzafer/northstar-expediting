# Glossary

Shared terms across code, prompts, tests, and docs.

- **Purchase Order (PO):** Equipment order with `po_id`, `vendor`, `region`, `equipment_type`, ERP `promised_date`, schedule `need_by_date`, `activity_float_days`, `last_contact_date`, and 4-step durations.
- **Need-By Date:** Date equipment must arrive on site so construction can start.
- **Float:** `activity_float_days` (input) is the schedule buffer on the linked construction activity. `remaining_float_days` (computed in code) is `(need_by_date - projected_arrival_date).days + activity_float_days`. Negative `remaining_float_days` = critical-path slip. (Avoid "slack".)
- **4-Step Chain:** Sequential milestones behind delivery: `drawing_approval -> manufacture -> inspection (FAT) -> shipping`.
- **Blocker Owner:** Who is holding up the step: `vendor`, `vendor_sub_supplier`, `third_party_inspector`, `northstar_internal`, `external_customs`, or `none`.
- **Evidence Quote:** Verbatim substring from the raw email supporting an extraction. Code checks `quote in email_body`; fabricated quotes are rejected and held for review.
- **Hidden Step Slip:** ERP `promised_date` still looks on time, but an email reveals an upstream step is stuck so recomputed arrival makes `remaining_float_days < 0`.
- **Action Policy:** Code-only decision: `do_nothing`, `chase_vendor`, `nudge_internal`, or `escalate`.
- **Rules Baseline:** Deterministic benchmark using only structured ERP dates (`promised_date` vs. `need_by_date`) and `today - last_contact_date` (no LLM).
- **Offline Replay:** Committed `model-output/` cache keyed by `(email_id, call_kind, model_name, prompt_hash)` where `call_kind` is `extract | draft` and Round 2 replies have their own `email_id`s.
