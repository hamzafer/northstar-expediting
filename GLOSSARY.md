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
- **Rules Baseline (date and float rule):** The best non-AI rule from structured data alone: escalate if `(need_by_date - promised_date) + activity_float_days < 0`, chase if `today - last_contact_date` exceeds the region's quiet days, else nothing. It never reads emails.
- **Keyword Baseline:** The date and float rule plus generic delay, vague-date and auto-reply keywords over the email text. Its word lists are general expediting vocabulary and are checked not to quote the eval set.
- **Vague Window:** For vague timing ("end of Q2"), the LLM reads the earliest and latest day the phrase can mean. Code treats the earliest day as the best case: if even that misses need-by plus float, it escalates; otherwise it asks the supplier for a firm date and shows spare days as "?".
- **Blocked Until:** The date a blocker clears (parts released, approval due). Code adds the full current step and the steps after it from that date.
- **Demo Snapshot / Event Log:** The pipeline output for both rounds is built once (`make snapshot`, `data/snapshot/demo.json`). People's actions are append-only events (Redis on Vercel, a local file otherwise). Every page is `apply_events(snapshot, events)`.
- **Offline Replay:** Committed `model-output/` cache keyed by `(email_id, call_kind, model_name, prompt_hash)` where `call_kind` is `extract | draft` and Round 2 replies have their own `email_id`s.
