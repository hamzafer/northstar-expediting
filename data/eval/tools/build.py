"""Assemble raw_pos.json, emails.json, oracle_facts.json, ground_truth.json from the hand-written specs.

Labels are derived mechanically from the oracle facts with the documented rules; the
builder also asserts each spec actually lands in the bucket it was written for.
"""
import hashlib
import json
import sys
import os
from datetime import date, datetime, timedelta

import specs_on_track, specs_openly_late, specs_hidden_slip, specs_late_float, specs_vague, specs_noise

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # data/eval/
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # specs_*.py live next to this file
TODAY = date(2026, 5, 15)
STEPS = ["drawing_approval", "manufacture", "inspection", "shipping"]
DEFAULTS = {"switchgear": (10, 18, 3, 4), "pumps": (8, 28, 4, 6), "generator": (10, 20, 5, 10),
            "hvac": (7, 16, 3, 6), "cable_trays": (6, 20, 2, 6), "valves": (8, 18, 4, 5),
            "transformer": (12, 24, 5, 8), "fencing": (4, 10, 2, 4)}
ALIASES = {"NA": "NA", "USA": "NA", "North America": "NA",
           "EU": "EU", "Europe": "EU", "EMEA": "EU", "UK": "EU",
           "ME": "ME", "GCC": "ME", "MENA": "ME", "Middle East": "ME",
           "APAC": "APAC", "Asia Pacific": "APAC", "AP": "APAC"}
NA_FMTS = ["%m/%d/%Y", "%b %d %Y", "%Y-%m-%d"]
DF_FMTS = ["%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%Y-%m-%d", "%d.%m.%Y"]
MESSY_IDS = {7012: "7012", 7013: "po 7013", 7044: "PO7044", 7090: "po-7090", 7055: "PO 7055", 7101: "7101"}

EXTRA_POS = [
    dict(po=7101, item="Temporary site office HVAC", vendor="Desert Breeze Cooling LLC", region="MENA", eq="hvac",
         dur=(7, 14, 3, 5), promised="20/06/2026", need="2026-06-30", F=3, last="2026-04-22"),
    dict(po=7102, item="Spare breaker trucks", vendor="Ridgeline Electrical Mfg.", region="USA", eq="switchgear",
         dur=(10, 18, 3, 5), promised="07/15/2026", need="2026-07-24", F=5, last="2026-04-30"),
    dict(po=7103, item="Quay wall drainage valves", vendor="Armaturen Fischer GmbH", region="EMEA", eq="valves",
         dur=None, promised="10/07/2026", need="2026-07-17", F=2, last="2026-05-04"),
    dict(po=7104, item="Fire-rated cable tray covers", vendor="Sunrise Metalworks Pte Ltd", region="APAC", eq="cable_trays",
         dur=(6, 22, 2, 6), promised="05/06/2026", need="2026-06-12", F=1, last="2026-05-13"),
    dict(po=7105, item="Sound-attenuated generator enclosure", vendor="Prairie Diesel Works", region="NA", eq="generator",
         dur=(8, 18, 3, 9), promised="06/30/2026", need="2026-07-08", F=0, last="2026-05-08"),
]


def canon(region):
    return ALIASES[region]


def parse(s, region):
    for f in (NA_FMTS if canon(region) == "NA" else DF_FMTS):
        try:
            return datetime.strptime(s.strip(), f).date()
        except ValueError:
            pass
    raise ValueError(f"unparseable {s!r} for {region}")


def fmt(iso, region, salt):
    d = date.fromisoformat(iso)
    fmts = NA_FMTS if canon(region) == "NA" else DF_FMTS[:4]
    h = int(hashlib.md5(salt.encode()).hexdigest(), 16)
    return d.strftime(fmts[h % len(fmts)])


def remaining(dur, step, include):
    if step == "delivered":
        return 0
    i = STEPS.index(step)
    return sum(dur[i:] if include else dur[i + 1:])


def project(f, dur, promised):
    d = lambda x: date.fromisoformat(x) if x else None
    claimed, done, vws = d(f["claimed_delivery_date"]), d(f["step_expected_done_date"]), d(f["vague_window_start"])
    step, prec = f["current_step"], f["date_precision"]
    if f["step_blocked"]:
        if done:
            return max(TODAY, done) + timedelta(remaining(dur, step, False))
        if claimed and prec == "exact" and f["blocker_owner"] != "northstar_internal":
            return max(claimed, TODAY + timedelta(remaining(dur, step, False)))
        if prec == "vague" and vws:
            return vws
        return TODAY + timedelta(remaining(dur, step, True))
    if claimed and prec == "exact":
        p = claimed
        if done and done + timedelta(remaining(dur, step, False)) > claimed:
            p = done + timedelta(remaining(dur, step, False))
        return p
    if done:
        return done + timedelta(remaining(dur, step, False))
    if prec == "vague" and vws:
        return vws
    return promised


def route(f, rf, region, last):
    quiet = 10 if canon(region) == "ME" else 7
    if rf < 0:
        return "escalate"
    if f["step_blocked"] and f["blocker_owner"] == "northstar_internal":
        return "nudge_internal"
    if f["date_precision"] == "vague":
        return "chase_vendor"
    if (TODAY - last).days > quiet:
        return "chase_vendor"
    return "do_nothing"


def raw_po(s):
    o = {"po_id": MESSY_IDS.get(s["po"], f"PO-{s['po']}"), "item": s["item"], "vendor": s["vendor"],
         "region": s["region"], "equipment_type": s["eq"], "promised_date": s["promised"],
         "need_by_date": fmt(s["need"], s["region"], f"need{s['po']}"),
         "activity_float_days": s["F"],
         "last_contact_date": fmt(s.get("last") or s["sent"], s["region"], f"last{s['po']}")}
    if s["dur"] is not None:
        o["step_durations"] = dict(zip(STEPS, s["dur"]))
    return o


def main():
    mods = [specs_on_track, specs_openly_late, specs_hidden_slip, specs_late_float, specs_vague, specs_noise]
    specs = [(m.BUCKET, s) for m in mods for s in m.SPECS]
    assert len(specs) == 100, len(specs)
    pos = [s for _, s in specs] + EXTRA_POS
    assert len({s["po"] for s in pos}) == len(pos), "duplicate PO"
    for s in pos:
        parse(s["promised"], s["region"])  # validates regional format
        assert canon(s["region"])

    specs.sort(key=lambda bs: (bs[1]["sent"], bs[1]["po"]))
    emails, facts, gts = [], [], []
    for n, (bucket, s) in enumerate(specs, 1):
        eid = f"EM-V{n:03d}"
        po = f"PO-{s['po']}"
        assert s["quote"] in s["body"], (po, s["quote"])
        assert len(s["quote"]) <= 200, po
        emails.append({"email_id": eid, "po_id": po, "sender": s["sender"], "sent_date": s["sent"],
                       "subject": s["subject"], "body": s["body"], "round": 1})
        noise = s.get("noise", False)
        f = {"email_id": eid, "current_step": s["step"], "step_blocked": s["blocked"], "blocker_owner": s["owner"],
             "claimed_delivery_date": s["claimed"], "step_expected_done_date": s["done"],
             "date_precision": s["prec"], "vague_window_start": s.get("vws"), "vague_window_end": s.get("vwe"),
             "evidence_quote": s["quote"], "is_noise": noise}
        facts.append(f)
        if noise:
            gts.append({"email_id": eid, "po_id": po, "bucket": bucket, "expected_step": None,
                        "expected_blocker_owner": "none", "expected_action": "do_nothing",
                        "is_critical_slip": False, "is_ooo_noise": True})
            continue
        dur = s["dur"] or DEFAULTS[s["eq"]]
        promised = parse(s["promised"], s["region"])
        need = date.fromisoformat(s["need"])
        last = date.fromisoformat(s.get("last") or s["sent"])
        P = project(f, dur, promised)
        rf = (need - P).days + s["F"]
        act = route(f, rf, s["region"], last)
        crit = rf < 0
        # bucket design assertions
        tag = f"{po} {bucket} P={P} rf={rf} act={act}"
        if bucket == "on_track":
            assert act == "do_nothing" and not s["blocked"] and s["prec"] != "vague", tag
        elif bucket == "openly_late":
            assert act == "escalate", tag
        elif bucket == "hidden_step_slip":
            assert act == "escalate" and s["blocked"] and promised <= need, tag
        elif bucket == "late_with_float":
            assert rf >= 0 and s["prec"] != "vague", tag
        elif bucket == "vague_date":
            assert s["prec"] == "vague", tag
        print(tag)
        gts.append({"email_id": eid, "po_id": po, "bucket": bucket, "expected_step": s["step"],
                    "expected_blocker_owner": s["owner"], "expected_action": act,
                    "is_critical_slip": crit, "is_ooo_noise": False})

    raw = [raw_po(s) for s in sorted(pos, key=lambda s: s["po"])]
    for name, data in [("raw_pos.json", raw), ("emails.json", emails), ("oracle_facts.json", facts),
                       ("ground_truth.json", gts)]:
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
    print("wrote", len(raw), "POs,", len(emails), "emails")


if __name__ == "__main__":
    main()
