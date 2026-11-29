"""Independent checker: recompute labels from raw_pos.json + oracle_facts.json and compare with ground_truth.json.

Reads only the four JSON files. Run: python3 check.py
"""
import json
import os
import re
from collections import Counter
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = date(2026, 5, 15)
CHAIN = ["drawing_approval", "manufacture", "inspection", "shipping"]
DEFAULTS = {"switchgear": [10, 18, 3, 4], "pumps": [8, 28, 4, 6], "generator": [10, 20, 5, 10],
            "hvac": [7, 16, 3, 6], "cable_trays": [6, 20, 2, 6], "valves": [8, 18, 4, 5],
            "transformer": [12, 24, 5, 8], "fencing": [4, 10, 2, 4]}
REGION = {}
for canon_r, names in {"NA": ["NA", "USA", "North America"], "EU": ["EU", "Europe", "EMEA", "UK"],
                       "ME": ["ME", "GCC", "MENA", "Middle East"], "APAC": ["APAC", "Asia Pacific", "AP"]}.items():
    for n in names:
        REGION[n.lower()] = canon_r
STEP_ENUM = set(CHAIN) | {"delivered"}
OWNER_ENUM = {"vendor", "vendor_sub_supplier", "third_party_inspector", "northstar_internal", "external_customs", "none"}
ACTION_ENUM = {"do_nothing", "chase_vendor", "nudge_internal", "escalate"}
BUCKETS = {"on_track": 22, "openly_late": 16, "hidden_step_slip": 22, "late_with_float": 16, "vague_date": 14, "ooo_noise": 10}


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as fh:
        return json.load(fh)


def norm_po(s):
    return "PO-" + re.search(r"\d{4}", s).group(0)


def norm_date(s, region):
    s = s.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return date.fromisoformat(s)
    if region == "NA":
        fmts = ["%m/%d/%Y", "%b %d %Y"]
    else:
        fmts = ["%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d.%m.%Y"]
    for f in fmts:
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            continue
    raise AssertionError(f"bad date {s!r} for region {region}")


def iso(x):
    return date.fromisoformat(x) if x else None


def rem(d, step, incl):
    if step == "delivered":
        return 0
    i = CHAIN.index(step)
    return sum(d[i:]) if incl else sum(d[i + 1:])


def projected(f, d, promised):
    step, prec, owner = f["current_step"], f["date_precision"], f["blocker_owner"]
    claimed, done, vws = iso(f["claimed_delivery_date"]), iso(f["step_expected_done_date"]), iso(f["vague_window_start"])
    if f["step_blocked"]:
        if done:
            return max(TODAY, done) + timedelta(days=rem(d, step, False))
        if claimed and prec == "exact" and owner != "northstar_internal":
            return max(claimed, TODAY + timedelta(days=rem(d, step, False)))
        if prec == "vague" and vws:
            return vws
        return TODAY + timedelta(days=rem(d, step, True))
    if claimed and prec == "exact":
        alt = done + timedelta(days=rem(d, step, False)) if done else None
        return alt if alt and alt > claimed else claimed
    if done:
        return done + timedelta(days=rem(d, step, False))
    if prec == "vague" and vws:
        return vws
    return promised


def main():
    pos, emails, facts, gt = (load(n) for n in ("raw_pos.json", "emails.json", "oracle_facts.json", "ground_truth.json"))
    errors = []
    po_by_id = {}
    for p in pos:
        pid = norm_po(p["po_id"])
        assert pid not in po_by_id, f"duplicate {pid}"
        r = REGION[p["region"].strip().lower()]
        rec = dict(p, region_c=r, promised=norm_date(p["promised_date"], r), need=norm_date(p["need_by_date"], r),
                   last=norm_date(p["last_contact_date"], r))
        sd = p.get("step_durations")
        rec["dur"] = [sd[s] for s in CHAIN] if sd else DEFAULTS[p["equipment_type"]]
        assert all(isinstance(x, int) and x > 0 for x in rec["dur"]), pid
        assert isinstance(p["activity_float_days"], int) and p["activity_float_days"] >= 0, pid
        po_by_id[pid] = rec
    em = {e["email_id"]: e for e in emails}
    fx = {f["email_id"]: f for f in facts}
    assert len(em) == len(fx) == len(gt) == 100, (len(em), len(fx), len(gt))
    referenced = set()
    for g in gt:
        eid = g["email_id"]
        e, f = em[eid], fx[eid]
        po = po_by_id[e["po_id"]]
        referenced.add(e["po_id"])
        assert g["po_id"] == e["po_id"], eid
        assert "2026-05-01" <= e["sent_date"] <= "2026-05-15", eid
        q = f["evidence_quote"]
        if q not in e["body"] or len(q) > 200:
            errors.append(f"{eid}: evidence_quote not verbatim or too long")
        if f["is_noise"]:
            exp = dict(expected_step=None, expected_blocker_owner="none", expected_action="do_nothing",
                       is_critical_slip=False, is_ooo_noise=True)
            if g["bucket"] != "ooo_noise":
                errors.append(f"{eid}: noise but bucket {g['bucket']}")
        else:
            assert f["current_step"] in STEP_ENUM and f["blocker_owner"] in OWNER_ENUM, eid
            assert f["date_precision"] in {"exact", "vague", "none"}, eid
            P = projected(f, po["dur"], po["promised"])
            rf = (po["need"] - P).days + po["activity_float_days"]
            quiet = 10 if po["region_c"] == "ME" else 7
            if rf < 0:
                act = "escalate"
            elif f["step_blocked"] and f["blocker_owner"] == "northstar_internal":
                act = "nudge_internal"
            elif f["date_precision"] == "vague":
                act = "chase_vendor"
            elif (TODAY - po["last"]).days > quiet:
                act = "chase_vendor"
            else:
                act = "do_nothing"
            exp = dict(expected_step=f["current_step"], expected_blocker_owner=f["blocker_owner"],
                       expected_action=act, is_critical_slip=rf < 0, is_ooo_noise=False)
            b = g["bucket"]
            ok = {"on_track": rf >= 0 and act == "do_nothing",
                  "openly_late": act == "escalate",
                  "hidden_step_slip": act == "escalate" and f["step_blocked"] and po["promised"] <= po["need"],
                  "late_with_float": rf >= 0 and f["date_precision"] != "vague",
                  "vague_date": f["date_precision"] == "vague"}.get(b, False)
            if not ok:
                errors.append(f"{eid}: bucket {b} inconsistent (P={P}, rf={rf}, act={act})")
        for k, v in exp.items():
            if g[k] != v:
                errors.append(f"{eid}: {k} ground_truth={g[k]!r} recomputed={v!r}")
        assert g["expected_action"] in ACTION_ENUM, eid

    # dataset shape
    bc = Counter(g["bucket"] for g in gt)
    if dict(bc) != BUCKETS:
        errors.append(f"bucket counts {dict(bc)}")
    unref = sorted(set(po_by_id) - referenced)
    # sentence uniqueness across bodies (sentences of 30+ chars)
    seen = {}
    for e in emails:
        for s in re.split(r"(?<=[.!?])\s+|\n+", e["body"]):
            s = s.strip()
            if len(s) >= 30:
                if s in seen and seen[s] != e["email_id"]:
                    errors.append(f"duplicate sentence in {seen[s]} and {e['email_id']}: {s[:60]}")
                seen.setdefault(s, e["email_id"])
    hs = [em[g["email_id"]]["body"] for g in gt if g["bucket"] == "hidden_step_slip"]
    no_late = sum(1 for b in hs if not re.search(r"\b(late|delay\w*)\b", b, re.I))

    print("POs:", len(pos), "| emails:", len(emails), "| POs with no email:", unref)
    print("buckets:", dict(bc))
    print("actions:", dict(Counter(g["expected_action"] for g in gt)))
    print("critical slips:", sum(g["is_critical_slip"] for g in gt))
    print(f"hidden_step_slip bodies without 'late'/'delay': {no_late}/{len(hs)}")
    if no_late * 2 < len(hs):
        errors.append("fewer than half of hidden slips avoid late/delay wording")
    if errors:
        print("FAIL")
        for x in errors:
            print("  ", x)
        raise SystemExit(1)
    print("PASS: all 100 labels recomputed and matched; all evidence quotes verbatim; no shared sentences")


if __name__ == "__main__":
    main()
