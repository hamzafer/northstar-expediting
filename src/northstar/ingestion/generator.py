"""Deterministic synthetic generators for strictly separate demo and held-out eval datasets."""

import json
import random
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from northstar.config import ProjectConfig, Region
from northstar.schemas import BlockerOwner, GroundTruthRecord, ScenarioBucket, StepName

_REGIONS: list[Region] = ["NA", "EU", "ME", "APAC"]
_MESSY_REGIONS: dict[Region, list[str]] = {
    "NA": ["NA", "NOAM", "North America", "US"],
    "EU": ["EU", "Europe", "EMEA", "UK"],
    "ME": ["ME", "MENA", "GCC", "Mid East"],
    "APAC": ["APAC", "AP", "Asia-Pacific"],
}

_EQUIP_CATALOG: list[tuple[str, str, str]] = [
    ("switchgear", "Switchgear panels", "Voltaro Electric"),
    ("pumps", "Chilled water pumps", "Nordflo Pumps"),
    ("generator", "Backup diesel generator", "Kessler Power Systems"),
    ("hvac", "Air handling units", "Boreal Thermal"),
    ("cable_trays", "Galvanized cable trays", "Brightline Supply"),
    ("valves", "High-pressure isolation valves", "Valvex Controls"),
    ("transformer", "Step-down transformer 20MVA", "Helios Grid"),
    ("fencing", "Security perimeter fencing", "Meridian SiteWorks"),
]


def generate_demo_dataset(output_dir: Path, config: ProjectConfig) -> dict[str, int]:
    """Generate deterministic demo dataset (32 POs + 2 dupes, 50 emails incl. Round 2 & OOO)."""
    rng = random.Random(42)
    today = config.reference_today
    output_dir.mkdir(parents=True, exist_ok=True)

    raw_pos: list[dict[str, Any]] = []
    emails: list[dict[str, Any]] = []

    # --- Hero POs matching docs/design/Main.dc.html + supplier-side hidden slips ---
    hero_specs: list[dict[str, Any]] = [
        {
            "po_id": "PO-4471",
            "item": "Switchgear panels",
            "vendor": "Voltaro Electric",
            "region": "EU",
            "equipment_type": "switchgear",
            "promised_date": date(2026, 6, 7),
            "need_by_date": date(2026, 6, 10),
            "activity_float_days": 0,
            "last_contact_date": date(2026, 5, 13),
            "plan_start_date": date(2026, 5, 1),
            "step_durations": {
                "drawing_approval": 12,
                "manufacture": 18,
                "inspection": 3,
                "shipping": 4,
            },
            "email_r1": (
                "Hi team, all on track for delivery 7 Jun. Drawings are still waiting on "
                "your comments, we start fabrication once approved."
            ),
            "email_r2": (
                "Thanks for sending the electrical comments today. We locked an expedited "
                "fabrication slot and air-freight option; revised arrival is 9 Jun."
            ),
        },
        {
            "po_id": "PO-4502",
            "item": "Chilled water pumps",
            "vendor": "Nordflo Pumps",
            "region": "EU",
            "equipment_type": "pumps",
            "promised_date": date(2026, 6, 16),
            "need_by_date": date(2026, 6, 20),
            "activity_float_days": 0,
            "last_contact_date": date(2026, 5, 14),
            "plan_start_date": date(2026, 5, 1),
            "step_durations": {
                "drawing_approval": 8,
                "manufacture": 28,
                "inspection": 4,
                "shipping": 6,
            },
            "email_r1": (
                "Due to a casting defect we must re-pour two housings. Delivery moves to 24 Jun."
            ),
            "email_r2": (
                "Confirmed we can split the order: two completed pumps ship 18 Jun for "
                "commissioning, balance follows 25 Jun."
            ),
        },
        {
            "po_id": "PO-4533",
            "item": "Cable trays",
            "vendor": "Brightline Supply",
            "region": "NA",
            "equipment_type": "cable_trays",
            "promised_date": date(2026, 6, 12),
            "need_by_date": date(2026, 6, 15),
            "activity_float_days": 2,
            "last_contact_date": date(2026, 5, 12),
            "plan_start_date": date(2026, 5, 9),
            "step_durations": {
                "drawing_approval": 6,
                "manufacture": 20,
                "inspection": 2,
                "shipping": 6,
            },
            "email_r1": (
                "Thanks for the check-in on PO-4533. Rolling schedule is filling up, "
                "expect shipment sometime late next month once galvanizing clears."
            ),
            "email_r2": (
                "Galvanizing slot confirmed for 5 Jun. "
                "Final inspection 7 Jun, delivery on site 13 Jun."
            ),
        },
        {
            "po_id": "PO-4560",
            "item": "Backup diesel generator",
            "vendor": "Kessler Power Systems",
            "region": "ME",
            "equipment_type": "generator",
            "promised_date": date(2026, 6, 18),
            "need_by_date": date(2026, 6, 20),
            "activity_float_days": 1,
            "last_contact_date": date(2026, 5, 14),
            "plan_start_date": date(2026, 5, 4),
            "step_durations": {
                "drawing_approval": 10,
                "manufacture": 20,
                "inspection": 5,
                "shipping": 10,
            },
            "email_r1": (
                "Quick update on 4560: overall schedule still shows 18 Jun, though our "
                "sub-supplier's alternator coils are held in customs until 25 May before we "
                "can begin assembly."
            ),
            "email_r2": (
                "Customs released the coils early; assembly starts 19 May and we booked "
                "dedicated road freight for 19 Jun arrival."
            ),
        },
        {
            "po_id": "PO-4588",
            "item": "Step-down transformer 20MVA",
            "vendor": "Helios Grid",
            "region": "APAC",
            "equipment_type": "transformer",
            "promised_date": date(2026, 6, 14),
            "need_by_date": date(2026, 6, 16),
            "activity_float_days": 0,
            "last_contact_date": date(2026, 5, 14),
            "plan_start_date": date(2026, 4, 26),
            "step_durations": {
                "drawing_approval": 12,
                "manufacture": 24,
                "inspection": 5,
                "shipping": 8,
            },
            "email_r1": (
                "Production on PO-4588 is nearly done and our tracker still says 14 Jun, "
                "but the third-party witness inspector pushed the FAT slot out to 10 Jun."
            ),
            "email_r2": (
                "Alternate certified FAT inspector secured for 2 Jun; "
                "shipping 7 Jun, site arrival 15 Jun."
            ),
        },
        {
            "po_id": "PO-4605",
            "item": "Air handling units",
            "vendor": "Boreal Thermal",
            "region": "NA",
            "equipment_type": "hvac",
            "promised_date": date(2026, 6, 12),
            "need_by_date": date(2026, 6, 14),
            "activity_float_days": 14,
            "last_contact_date": date(2026, 5, 13),
            "plan_start_date": date(2026, 5, 1),
            "step_durations": {
                "drawing_approval": 7,
                "manufacture": 16,
                "inspection": 3,
                "shipping": 6,
            },
            "email_r1": (
                "Heads up on PO-4605: fan motor delivery slipped 5 days so we now expect "
                "delivery on 19 Jun instead of 12 Jun."
            ),
            "email_r2": None,
        },
    ]

    email_counter = 1
    for h in hero_specs:
        region: Region = h["region"]
        raw_pos.append(
            {
                "po_id": h["po_id"],
                "item": h["item"],
                "vendor": h["vendor"],
                "region": region,
                "equipment_type": h["equipment_type"],
                "promised_date": h["promised_date"].isoformat(),
                "need_by_date": h["need_by_date"].isoformat(),
                "activity_float_days": h["activity_float_days"],
                "last_contact_date": h["last_contact_date"].isoformat(),
                "plan_start_date": h["plan_start_date"].isoformat(),
                "step_durations": h["step_durations"],
            }
        )
        emails.append(
            {
                "email_id": f"EM-D{email_counter:03d}",
                "po_id": h["po_id"],
                "sender": f"ops@{h['vendor'].lower().replace(' ', '')}.com",
                "sent_date": h["last_contact_date"].isoformat(),
                "subject": f"Status update - {h['po_id']} ({h['item']})",
                "body": h["email_r1"],
                "round": 1,
            }
        )
        email_counter += 1
        if h["email_r2"]:
            emails.append(
                {
                    "email_id": f"EM-D{email_counter:03d}",
                    "po_id": h["po_id"],
                    "sender": f"ops@{h['vendor'].lower().replace(' ', '')}.com",
                    "sent_date": (today + timedelta(days=1)).isoformat(),
                    "subject": f"Re: Action needed - {h['po_id']}",
                    "body": h["email_r2"],
                    "round": 2,
                }
            )
            email_counter += 1

    # --- Remaining 26 POs across all 4 regions with realistic regional messiness ---
    for i in range(26):
        po_num = 4610 + i * 3
        po_id = f"PO-{po_num}"
        region = _REGIONS[i % 4]
        eq_type, item_name, vendor = _EQUIP_CATALOG[i % len(_EQUIP_CATALOG)]
        steps = config.default_lead_times_days[eq_type]
        need_by = today + timedelta(days=rng.randint(25, 55))
        promised = need_by - timedelta(days=rng.randint(2, 6))
        last_contact = today - timedelta(days=rng.randint(1, 5))
        act_float = rng.randint(3, 18)

        # Inject realistic messiness: aliases, date formats, bare IDs, missing steps
        messy_region = _MESSY_REGIONS[region][i % len(_MESSY_REGIONS[region])]
        messy_po_id = str(po_num) if i % 6 == 0 else po_id
        promised_str = _format_messy_date(promised, region, i)
        need_by_str = _format_messy_date(need_by, region, i + 1)
        step_payload: dict[str, int] | None = None if i in (2, 9, 17, 23) else steps.model_dump()

        row: dict[str, Any] = {
            "po_id": messy_po_id,
            "item": item_name,
            "vendor": vendor,
            "region": messy_region,
            "equipment_type": eq_type,
            "promised_date": promised_str,
            "need_by_date": need_by_str,
            "activity_float_days": act_float,
            "last_contact_date": last_contact.isoformat(),
            "step_durations": step_payload,
        }
        raw_pos.append(row)

        # Add Round 1 email for every PO
        if i == 5:
            # Non-critical internal hold (has buffer -> nudge_internal)
            body = (
                f"Update on {po_id}: drawings were submitted 4 May and are still awaiting "
                f"NorthStar civil review, though we have plenty of buffer before "
                f"{need_by.strftime('%d %b')}."
            )
            r2_body = f"Civil review comments received on {po_id}; fabrication starts tomorrow."
        elif i in (11, 19):
            # Late with float (must NOT escalate)
            revised = need_by + timedelta(days=3)
            body = (
                f"Hi team, minor paint shop backlog on {po_id}. Revised delivery is "
                f"{revised.strftime('%d %b %Y')}, about 3 days past your target."
            )
            r2_body = None
        else:
            # On track
            body = (
                f"Hi team, {po_id} ({item_name}) is progressing on schedule. "
                f"Drawings approved, manufacturing complete, FAT booked and delivery confirmed for "
                f"{promised.strftime('%d %b %Y')}."
            )
            r2_body = (
                f"FAT passed with zero punch items on {po_id}; "
                f"truck dispatched for {promised.strftime('%d %b')}."
                if i in (0, 8)
                else None
            )

        emails.append(
            {
                "email_id": f"EM-D{email_counter:03d}",
                "po_id": po_id,
                "sender": f"expedite@{vendor.lower().replace(' ', '')}.com",
                "sent_date": last_contact.isoformat(),
                "subject": f"Weekly update {po_id}",
                "body": body,
                "round": 1,
            }
        )
        email_counter += 1
        if r2_body:
            emails.append(
                {
                    "email_id": f"EM-D{email_counter:03d}",
                    "po_id": po_id,
                    "sender": f"expedite@{vendor.lower().replace(' ', '')}.com",
                    "sent_date": (today + timedelta(days=1)).isoformat(),
                    "subject": f"Re: Weekly update {po_id}",
                    "body": r2_body,
                    "round": 2,
                }
            )
            email_counter += 1

    # Inject 2 duplicate PO rows to test cleaner deduplication
    raw_pos.append(dict(raw_pos[0]))
    raw_pos.append(dict(raw_pos[6]))

    # Inject 4 OOO / delivery-receipt noise emails to verify cost-gating (0 LLM tokens)
    ooo_bodies = [
        "Automatic reply: I am out of the office until 22 May with limited access to email.",
        "Out of Office AutoReply: Away for regional holiday. Please contact support@vendor.com.",
        "Read receipt: Your message regarding PO-4610 was read on 15 May 2026.",
        "Automatic reply: Out of office attending trade conference. Will respond Monday.",
    ]
    for idx, body in enumerate(ooo_bodies):
        emails.append(
            {
                "email_id": f"EM-D{email_counter:03d}",
                "po_id": f"PO-{4610 + idx * 3}",
                "sender": "noreply@vendor.com",
                "sent_date": today.isoformat(),
                "subject": "Automatic reply: Out of Office",
                "body": body,
                "round": 1,
            }
        )
        email_counter += 1

    (output_dir / "raw_pos.json").write_text(json.dumps(raw_pos, indent=2), encoding="utf-8")
    (output_dir / "emails.json").write_text(json.dumps(emails, indent=2), encoding="utf-8")
    return {"raw_pos": len(raw_pos), "emails": len(emails)}


def generate_eval_dataset(output_dir: Path, config: ProjectConfig) -> dict[str, int]:
    """Generate strictly separate held-out eval corpus (60 labeled emails, 6 buckets)."""
    rng = random.Random(1042)
    today = config.reference_today
    output_dir.mkdir(parents=True, exist_ok=True)

    raw_pos: list[dict[str, Any]] = []
    emails: list[dict[str, Any]] = []
    ground_truth: list[dict[str, Any]] = []

    # Exact 60-email held-out breakdown (PO-8001..PO-8060, disjoint from demo PO-4xxx)
    plan: list[tuple[ScenarioBucket, int]] = [
        ("on_track", 14),
        ("openly_late", 10),
        ("hidden_step_slip", 14),
        ("late_with_float", 10),
        ("vague_date", 8),
        ("ooo_noise", 4),
    ]

    hidden_templates: list[tuple[StepName, BlockerOwner, str]] = [
        (
            "manufacture",
            "vendor_sub_supplier",
            "Schedule still shows {promised}, though our sub-supplier's copper windings "
            "are stuck in port until {step_done} before assembly can start.",
        ),
        (
            "inspection",
            "third_party_inspector",
            "Unit looks good for {promised}, however the third-party witness inspector "
            "rescheduled our FAT slot to {step_done}.",
        ),
        (
            "manufacture",
            "vendor",
            "Holding {promised} on paper, but weld ultrasonic testing found porosity "
            "on the casing; re-machining finishes {step_done}.",
        ),
        (
            "drawing_approval",
            "northstar_internal",
            "Still targeting {promised} once cleared, but Rev-C shop drawings are sitting "
            "with NorthStar engineering for sign-off; hoping for approval by {step_done}.",
        ),
        (
            "shipping",
            "external_customs",
            "Factory packed on time for {promised}, but export customs clearance at "
            "Rotterdam is now projected for {step_done}.",
        ),
    ]

    on_track_templates = [
        (
            "Quick note on {po_id}: factory inspection wrapped cleanly and freight is "
            "booked for {promised}."
        ),
        (
            "All milestones green on {po_id}. Fabrication done, FAT signed off, "
            "truck arrives {promised}."
        ),
        (
            "Confirming {po_id} left our facility this morning; on schedule for "
            "{promised} site delivery."
        ),
    ]

    openly_late_templates: list[tuple[StepName, str]] = [
        (
            "manufacture",
            "Bad news on {po_id}: press breakdown delayed fabrication. "
            "Revised delivery is now {revised}.",
        ),
        (
            "manufacture",
            "We have to push {po_id} out due to foundry backlog. "
            "New firm arrival date is {revised}.",
        ),
        (
            "shipping",
            "Updated schedule for {po_id}: shipping will slip and site delivery moves "
            "to {revised}.",
        ),
    ]

    vague_templates: list[tuple[StepName, str]] = [
        (
            "manufacture",
            "Production on {po_id} is moving along; we expect to ship sometime late next month.",
        ),
        (
            "manufacture",
            "Thanks for following up on {po_id}. Hoping to get this out toward the end "
            "of Q2 once paint cures.",
        ),
        (
            "shipping",
            "Still lining up carrier space for {po_id}; should be with you in a few weeks or so.",
        ),
    ]

    ooo_templates = [
        "Automatic reply: I am out of the office until 25 May with no email access.",
        "Out of Office: Away on annual leave. Please contact desk@supplier.com for urgent matters.",
        "Read receipt: Your message for {po_id} was displayed on 15 May 2026.",
        "Automatic reply: Public holiday today, office reopens Monday morning.",
    ]

    idx = 0
    for bucket, count in plan:
        for j in range(count):
            idx += 1
            po_id = f"PO-{8000 + idx}"
            email_id = f"EM-E{idx:03d}"
            region = _REGIONS[idx % 4]
            eq_type, item_name, vendor = _EQUIP_CATALOG[idx % len(_EQUIP_CATALOG)]
            steps = config.default_lead_times_days[eq_type]

            # Build PO dates cleanly so every bucket's ground truth is mathematically airtight
            if bucket == "on_track":
                need_by = today + timedelta(days=35 + (j % 12))
                promised = need_by - timedelta(days=4)
                act_float = 3
                body = on_track_templates[j % len(on_track_templates)].format(
                    po_id=po_id, promised=promised.strftime("%d %b %Y")
                )
                gt = GroundTruthRecord(
                    email_id=email_id,
                    po_id=po_id,
                    bucket=bucket,
                    expected_step="shipping",
                    expected_blocker_owner="none",
                    expected_action="do_nothing",
                    is_critical_slip=False,
                )
            elif bucket == "openly_late":
                need_by = today + timedelta(days=28 + (j % 10))
                promised = need_by + timedelta(days=6)  # ERP also knows it's late
                revised = promised
                act_float = 1
                late_step, late_tmpl = openly_late_templates[j % len(openly_late_templates)]
                body = late_tmpl.format(po_id=po_id, revised=revised.strftime("%d %b %Y"))
                gt = GroundTruthRecord(
                    email_id=email_id,
                    po_id=po_id,
                    bucket=bucket,
                    expected_step=late_step,
                    expected_blocker_owner="vendor",
                    expected_action="escalate",
                    is_critical_slip=True,
                )
            elif bucket == "hidden_step_slip":
                # ERP promised date still looks on time, so date-only rules miss it.
                need_by = today + timedelta(days=30 + (j % 8))
                promised = need_by - timedelta(days=3)
                act_float = 0
                step_name, owner, tmpl = hidden_templates[j % len(hidden_templates)]
                rem_after = steps.remaining_after(step_name, include_current=False)
                # Ensure step_done + rem_after pushes projected arrival 6..10 days PAST need_by
                step_done = need_by - timedelta(days=rem_after) + timedelta(days=7 + (j % 4))
                if step_done <= today:
                    step_done = today + timedelta(days=5)
                body = f"Update on {po_id}: " + tmpl.format(
                    promised=promised.strftime("%d %b %Y"),
                    step_done=step_done.strftime("%d %b %Y"),
                )
                gt = GroundTruthRecord(
                    email_id=email_id,
                    po_id=po_id,
                    bucket=bucket,
                    expected_step=step_name,
                    expected_blocker_owner=owner,
                    expected_action="escalate",
                    is_critical_slip=True,
                )
            elif bucket == "late_with_float":
                need_by = today + timedelta(days=25 + (j % 10))
                # 8 vendor slips absorbed by float -> do_nothing; 2 internal holds -> nudge_internal
                act_float = 15
                if j < 8:
                    promised = need_by + timedelta(days=4)
                    body = (
                        f"Heads up on {po_id}: carrier delay pushed delivery to "
                        f"{promised.strftime('%d %b %Y')}, 4 days after target."
                    )
                    gt = GroundTruthRecord(
                        email_id=email_id,
                        po_id=po_id,
                        bucket=bucket,
                        expected_step="shipping",
                        expected_blocker_owner="vendor",
                        expected_action="do_nothing",
                        is_critical_slip=False,
                    )
                else:
                    promised = need_by - timedelta(days=2)
                    rem_after = steps.remaining_after("drawing_approval", include_current=False)
                    step_done = need_by - timedelta(days=rem_after) + timedelta(days=4)
                    if step_done <= today:
                        step_done = today + timedelta(days=3)
                    body = (
                        f"Status on {po_id}: still waiting on NorthStar engineering to approve "
                        f"Rev-B drawings (expected {step_done.strftime('%d %b %Y')})."
                    )
                    gt = GroundTruthRecord(
                        email_id=email_id,
                        po_id=po_id,
                        bucket=bucket,
                        expected_step="drawing_approval",
                        expected_blocker_owner="northstar_internal",
                        expected_action="nudge_internal",
                        is_critical_slip=False,
                    )
            elif bucket == "vague_date":
                need_by = today + timedelta(days=32 + (j % 10))
                promised = need_by - timedelta(days=2)
                act_float = 2
                vague_step, vague_tmpl = vague_templates[j % len(vague_templates)]
                body = vague_tmpl.format(po_id=po_id)
                gt = GroundTruthRecord(
                    email_id=email_id,
                    po_id=po_id,
                    bucket=bucket,
                    expected_step=vague_step,
                    expected_blocker_owner="vendor",
                    expected_action="chase_vendor",
                    is_critical_slip=False,
                )
            else:  # ooo_noise
                need_by = today + timedelta(days=40)
                promised = need_by - timedelta(days=5)
                act_float = 5
                body = ooo_templates[j % len(ooo_templates)].format(po_id=po_id)
                gt = GroundTruthRecord(
                    email_id=email_id,
                    po_id=po_id,
                    bucket=bucket,
                    expected_step=None,
                    expected_blocker_owner="none",
                    expected_action="do_nothing",
                    is_critical_slip=False,
                    is_ooo_noise=True,
                )

            last_contact = today - timedelta(days=rng.randint(1, 4))
            messy_region = _MESSY_REGIONS[region][idx % len(_MESSY_REGIONS[region])]
            raw_pos.append(
                {
                    "po_id": str(8000 + idx) if idx % 10 == 0 else po_id,
                    "item": item_name,
                    "vendor": vendor,
                    "region": messy_region,
                    "equipment_type": eq_type,
                    "promised_date": _format_messy_date(promised, region, idx),
                    "need_by_date": _format_messy_date(need_by, region, idx + 1),
                    "activity_float_days": act_float,
                    "last_contact_date": last_contact.isoformat(),
                    "step_durations": None if idx in (5, 19, 37) else steps.model_dump(),
                }
            )
            emails.append(
                {
                    "email_id": email_id,
                    "po_id": po_id,
                    "sender": "noreply@supplier.com"
                    if bucket == "ooo_noise"
                    else f"ops@{vendor.lower().replace(' ', '')}.com",
                    "sent_date": last_contact.isoformat(),
                    "subject": "Automatic reply: Out of Office"
                    if bucket == "ooo_noise"
                    else f"Update on {po_id} - {item_name}",
                    "body": body,
                    "round": 1,
                }
            )
            ground_truth.append(gt.model_dump())

    # Inject 2 duplicate POs in eval raw export too
    raw_pos.append(dict(raw_pos[0]))
    raw_pos.append(dict(raw_pos[15]))

    (output_dir / "raw_pos.json").write_text(json.dumps(raw_pos, indent=2), encoding="utf-8")
    (output_dir / "emails.json").write_text(json.dumps(emails, indent=2), encoding="utf-8")
    (output_dir / "ground_truth.json").write_text(
        json.dumps(ground_truth, indent=2), encoding="utf-8"
    )
    return {"raw_pos": len(raw_pos), "emails": len(emails), "ground_truth": len(ground_truth)}


def _format_messy_date(d: date, region: Region, variant: int) -> str:
    mode = variant % 4
    if mode == 0:
        return d.isoformat()
    if mode == 1:
        return d.strftime("%m/%d/%Y") if region == "NA" else d.strftime("%d/%m/%Y")
    if mode == 2:
        return d.strftime("%b %d %Y") if region == "NA" else d.strftime("%d %b %Y")
    return d.strftime("%m-%d-%Y") if region == "NA" else d.strftime("%d-%m-%Y")
