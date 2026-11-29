# Glossary

Shared terms across code, prompts, tests, and docs.

- **Purchase Order (PO):** Equipment order with `po_id`, `vendor`, `region`, `equipment_type`, ERP `promised_date`, schedule `need_by_date`, `float_days`, and 4-step durations.
- **Need-By Date:** Date equipment must arrive on site so construction can start.
- **Float:** Calendar days a PO can slip before delaying the project finish date. Negative float = critical-path slip. (Avoid "slack".)
- **4-Step Chain:** Sequential milestones behind delivery: `drawing_approval -> manufacture -> inspection (FAT) -> shipping`.
- **Blocker Owner:** Who is holding up the step: `vendor`, `vendor_sub_supplier`, `third_party_inspector`, `northstar_internal`, `external_customs`, or `none`.
- **Evidence Quote:** Verbatim substring from the raw email supporting an extraction. Code checks `quote in email_body`; fabricated quotes are rejected and held for review.
- **Hidden Step Slip:** ERP `promised_date` still looks on time, but an email reveals an upstream step is stuck so recomputed arrival exhausts `float`.
- **Action Policy:** Code-only decision: `do_nothing`, `chase_vendor`, `nudge_internal`, or `escalate`.
- **Rules Baseline:** Deterministic benchmark using only structured ERP dates and days since last contact (no LLM).
- **Offline Replay:** Committed `model-output/` cache keyed by `(email_id, model_name, prompt_hash)` so everything runs with zero API key.
