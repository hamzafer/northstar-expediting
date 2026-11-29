# Held-out eval set v2: Harbor Terminal Expansion expediting

Built in isolation from the system under test, using only the written brief. "Today" = 2026-05-15 (a Friday). Emails are sent 2026-05-02 to 2026-05-14.

## Files

| File | Contents |
|---|---|
| `raw_pos.json` | 105 POs (100 with an email, 3 distractors, 2 "other PO" mentions), in messy regional ERP form |
| `emails.json` | 100 emails, `EM-V001`..`EM-V100`, numbered in sent-date order (so the ID says nothing about the bucket) |
| `oracle_facts.json` | What a perfect reader extracts from each email, plus a verbatim evidence quote |
| `ground_truth.json` | Labels derived from the oracle facts using the documented rules |
| `specs_*.py` | The hand-written source: one file per bucket, every email body written on its own |
| `tools/build.py` | Puts the specs together into the JSON files and checks that each one lands in the bucket it was written for |
| `tools/check_labels.py` | Independent checker. It reads only the 4 JSON files, normalizes the messy dates per region, recomputes P, remaining float, action and critical slip, and checks against ground truth. It also checks that quotes are verbatim, bucket counts are right, no sentence (30+ chars) appears in two emails, and fewer than half of the hidden slips use "late"/"delay" |

Rebuild and check (from the repo root): `python3 data/eval/tools/build.py && python3 data/eval/tools/check_labels.py`. The hand-planned specs are in `tools/specs_*.py`.

## How it was built

Who wrote it: a separate AI agent (Claude Opus), deliberately isolated: it was given only the bucket definitions, the data formats and the routing rules, and never saw this repo, its prompts or its code. "By hand" below means each email was individually written, not filled from a template.

The owner reviewed every email and every label by hand; the separate agent drafted them.

1. I planned each PO individually: the step it is at, whether it is blocked, who owns the blocker, and the dates the vendor gives. Then I picked `need_by_date` and `activity_float_days` so the rules put it in the intended bucket.
2. I wrote each email body individually: a different writer per vendor, with regional English (Norwegian, German, Italian, Gulf, Korean, Japanese, Filipino and others), terse and long styles, and signatures that never repeat.
3. Formatting was the only mechanical step. Region aliases and promised dates were written individually. `need_by_date` and `last_contact_date` are put into a format allowed for the region (NA month-first, everyone else day-first, ISO anywhere). Six PO ids are messy (`7012`, `po 7013`, `PO7044`, `po-7090`, `PO 7055`, `7101`).
4. The labels come straight from the rules, and `tools/check_labels.py` recomputes them on its own.

## Counts

| Bucket | n | Actions |
|---|---|---|
| on_track | 22 | do_nothing 22 |
| openly_late | 16 | escalate 16 |
| hidden_step_slip | 22 | escalate 22 |
| late_with_float | 16 | nudge_internal 5, chase_vendor 3 (quiet vendor), do_nothing 8 |
| vague_date | 14 | escalate 6, chase_vendor 8 (5 with a window that fits or straddles the need-by date, 3 with no window) |
| ooo_noise | 10 | do_nothing 10 |

- **Totals by action:** escalate 44, do_nothing 40, chase_vendor 11, nudge_internal 5.
- **Critical slips:** 44.
- **Default durations:** 5 POs have no `step_durations` (PO-7085, 7067, 7072, 7029, 7016) and one distractor (7103) has none either.

## Deliberate traps

**on_track**
- **Old delays in quoted replies:** the quoted chain still talks about a delay that is over. PO-7034 (casting NDT), 7079 (OLTC drive shaft, German headers), 7083 (drawing delay), 7025 (compressors, nested quote), 7080 (core steel).
- **Out-of-office in the signature:** PO-7026 ("out of office next Friday"), 7027 ("out of the office next Friday (22 May)").
- **Multi-PO emails where the OTHER PO is late:** PO-7085 mentions 7104 (tray covers about 3 weeks behind). PO-7002 mentions 7105 (enclosure about 2 weeks late). Both other POs are in `raw_pos.json` with no email of their own.
- **Minor issues that don't block anything:** PO-7100 (bent hinge), 7022 (RAL color question), 7045 (consignee postcode), 7077 (nameplate typo).
- **Already delivered:** PO-7048 is at step `delivered` with zero float to spare.
- **Relative dates:** "Thursday of next week, May 21" (7001), "Monday 18 May" (7023), "Tuesday 5/19" (7050).

**openly_late**
- **Uses defaults:** 7067 has no durations.
- **Blocked by the vendor but gives an exact date:** 7033 (winding machine) gives both a step done date and a delivery date.
- **Very terse:** 7011.
- **Vendor says the ERP date is wrong:** 7049 ("We know your ERP shows 8 June").

**hidden_step_slip**
- **Hidden wording:** all 22 avoid the words "late" and "delay". Several sound upbeat or say "on track" (7088 subject "on track", 7058 "still targeting 6/15", 7035 "everything else ... on schedule").
- **ERP looks fine:** the promised date is always on or before the need-by date.
- **Blocker owners:** northstar_internal 5 (drawing comments, layout signature, duct dimensions, SLD comments, drawing approval), vendor_sub_supplier 5 (castings, seals, forgings, resin, powder coater), third_party_inspector 5, vendor 3 (failed PD test, failed applied-voltage test, coil rebuild), external_customs 4.
- **Customs with no date:** 7035, 7093, 7081 project as today + the shipping duration.
- **Customs with an exact date:** 7014 takes the max(claimed, ...) branch.

**late_with_float**
- **Waiting on NorthStar (nudge_internal):** the vendor says the ERP date will move, but the float absorbs it. Steps covered: drawing, datasheet sign-off, fuel tank option during manufacture, FAT witness nomination, shipping release/permit.
- **Quiet vendors (chase_vendor):** emails sent 05-02 (ME, 13 days > 10), 05-04 and 05-05 (NA/APAC, more than 7 days), each with a slip the float absorbs.
- **Blocked by someone other than NorthStar, float absorbs it (do_nothing):** sub-supplier, inspector, customs, vendor vessel roll.

**vague_date**
- **Windows used:** "late next month" (06-20..06-30), "end of Q2" (06-15..06-30), "second half of June", "early July" (07-01..07-10), "a few more weeks" sent 05-12 (05-26..06-09), "around Memorial Day, maybe the week after" (05-25..06-05; Memorial Day 2026 is May 25), "towards the end of June", "mid-June" (06-10..06-20), "first half of next month", "next month sometime" (06-01..06-30).
- **No window:** "sometime soon" (not blocked, so P = ERP promised), "as soon as the inspector is free" and "can't say yet" from the galvanizer (blocked, so P = today + remaining including the current step).

**ooo_noise**
- **Languages:** English, Norwegian, German, Arabic transliteration, Dutch and French auto-acks.
- **Kinds:** read receipt, NDR bounce, "delivered" notice, ticket auto-ack.
- **Dates in noise:** several contain dates that look like status dates but are not.

**raw_pos**
- **Distractors:** 7101 (bare id, quiet since April), 7102 (same vendor as on-track 7026), 7103 (no durations, same vendor as vague 7009). None of them gets an email.
- **Regional dates:** day-first dates like `05/06/2026` for EU, ME and APAC POs mean 5 June. They would read as May 6 if parsed month-first.
- **Dotted dates:** `27.05.2026` style is used for some EU POs.

## Oracle conventions

- **`date_precision`:** "exact" whenever the email gives a committable delivery date or step completion date. "none" when no date is given.
- **Vague emails:** have no exact delivery date and no step completion date, so the vague branch decides P.
- **Noise rows:** `current_step: null`, `blocker_owner: "none"`, all dates null, `is_noise: true`.
