"""Realistic held-out eval corpus generator (60 emails: threads, multi-PO, buried slips)."""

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
_EQUIP_CATALOG: list[tuple[str, str, str, str]] = [
    ("switchgear", "Switchgear panels", "Voltaro Electric", "Lukas Weber"),
    ("pumps", "Chilled water pumps", "Nordflo Pumps", "Astrid Lindholm"),
    ("generator", "Backup diesel generator", "Kessler Power Systems", "Tariq Al-Mansoor"),
    ("hvac", "Air handling units", "Boreal Thermal", "Hannah Brooks"),
    ("cable_trays", "Galvanized cable trays", "Brightline Supply", "Devon Carter"),
    ("valves", "High-pressure isolation valves", "Valvex Controls", "Kenji Sato"),
    ("transformer", "Step-down transformer 20MVA", "Helios Grid", "Priya Nair"),
    ("fencing", "Security perimeter fencing", "Meridian SiteWorks", "Mateo Silva"),
]

_GREETINGS = [
    "Hi Mara,",
    "Hello NorthStar expediting team,",
    "Good morning Mara,",
    "Hi team,",
]
_SIGNATURES = [
    "Best regards,\n{rep}\nProject Coordinator | {vendor}\nTel: +44 20 7946 0192",
    (
        "Kind regards,\n{rep}\nAccount Manager, {vendor}\n"
        "Please consider the environment before printing."
    ),
    "Thanks,\n{rep}\nSupply Chain Operations — {vendor}",
    "Regards,\n{rep}\nExpediting Desk | {vendor}",
]


def _fmt_email_date(d: date, region: Region, variant: int) -> str:
    mode = variant % 4
    if mode == 0:
        return d.strftime("%d %b %Y")
    if mode == 1:
        return d.strftime("%m/%d/%Y") if region == "NA" else d.strftime("%d/%m/%Y")
    if mode == 2:
        return d.strftime("%B %d, %Y") if region == "NA" else d.strftime("%d %B %Y")
    return d.strftime("%d %b")


def _fmt_erp_date(d: date, region: Region, variant: int) -> str:
    mode = variant % 4
    if mode == 0:
        return d.isoformat()
    if mode == 1:
        return d.strftime("%m/%d/%Y") if region == "NA" else d.strftime("%d/%m/%Y")
    if mode == 2:
        return d.strftime("%b %d %Y") if region == "NA" else d.strftime("%d %b %Y")
    return d.strftime("%m-%d-%Y") if region == "NA" else d.strftime("%d-%m-%Y")


def _po_ref(po_num: int, variant: int) -> str:
    # Mix full PO-8014 and bare 8014 references to expose prefix-matching pitfalls.
    return str(po_num) if variant % 3 == 0 else f"PO-{po_num}"


def generate_eval_dataset(output_dir: Path, config: ProjectConfig) -> dict[str, int]:
    """Generate realistic held-out eval corpus (60 emails: threads, multi-PO, buried slips)."""
    rng = random.Random(1042)
    today = config.reference_today
    output_dir.mkdir(parents=True, exist_ok=True)

    raw_pos: list[dict[str, Any]] = []
    emails: list[dict[str, Any]] = []
    ground_truth: list[dict[str, Any]] = []

    # 60 held-out emails across 6 buckets (including 9 internal-blocker cases total)
    plan: list[tuple[ScenarioBucket, int]] = [
        ("on_track", 14),
        ("openly_late", 10),
        ("hidden_step_slip", 14),  # 9 supplier-side + 5 internal drawing holds
        (
            "late_with_float",
            10,
        ),  # 6 vendor slips w/ float (do_nothing) + 4 internal (nudge_internal)
        ("vague_date", 8),
        ("ooo_noise", 4),
    ]

    idx = 0
    for bucket, count in plan:
        for j in range(count):
            idx += 1
            po_num = 8000 + idx
            po_id = f"PO-{po_num}"
            email_id = f"EM-E{idx:03d}"
            region = _REGIONS[idx % 4]
            eq_type, item_name, vendor, rep = _EQUIP_CATALOG[idx % len(_EQUIP_CATALOG)]
            steps = config.default_lead_times_days[eq_type]
            ref = _po_ref(po_num, idx)
            greeting = _GREETINGS[idx % len(_GREETINGS)]
            sig = _SIGNATURES[idx % len(_SIGNATURES)].format(rep=rep, vendor=vendor)
            other_po = f"PO-{8900 + idx}"

            if bucket == "on_track":
                need_by = today + timedelta(days=34 + (j % 12))
                promised = need_by - timedelta(days=4)
                act_float = 4
                body = _build_on_track_email(
                    greeting=greeting,
                    sig=sig,
                    ref=ref,
                    item_name=item_name,
                    promised_str=_fmt_email_date(promised, region, j),
                    old_warn_str=_fmt_email_date(need_by + timedelta(days=10), region, j + 1),
                    other_po=other_po,
                    variant=j,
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
                need_by = today + timedelta(days=26 + (j % 10))
                promised = need_by + timedelta(days=6 + (j % 4))
                act_float = 1
                step_name: StepName = "shipping" if j % 3 == 2 else "manufacture"
                body = _build_openly_late_email(
                    greeting=greeting,
                    sig=sig,
                    ref=ref,
                    item_name=item_name,
                    revised_str=_fmt_email_date(promised, region, j),
                    old_ok_str=_fmt_email_date(need_by - timedelta(days=3), region, j + 1),
                    other_po=other_po,
                    step_name=step_name,
                    variant=j,
                )
                gt = GroundTruthRecord(
                    email_id=email_id,
                    po_id=po_id,
                    bucket=bucket,
                    expected_step=step_name,
                    expected_blocker_owner="vendor",
                    expected_action="escalate",
                    is_critical_slip=True,
                )
            elif bucket == "hidden_step_slip":
                # ERP promised date still looks on time; bad news is buried in prose/threads.
                need_by = today + timedelta(days=30 + (j % 8))
                promised = need_by - timedelta(days=3)
                act_float = 0
                step_name, owner, body = _build_hidden_slip_email(
                    greeting=greeting,
                    sig=sig,
                    ref=ref,
                    item_name=item_name,
                    promised=promised,
                    need_by=need_by,
                    today=today,
                    steps=steps,
                    region=region,
                    other_po=other_po,
                    variant=j,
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
                act_float = 16
                if j < 6:
                    promised = need_by + timedelta(days=4 + (j % 3))
                    body = _build_late_with_float_vendor_email(
                        greeting=greeting,
                        sig=sig,
                        ref=ref,
                        item_name=item_name,
                        revised_str=_fmt_email_date(promised, region, j),
                        other_po=other_po,
                        variant=j,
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
                    # 4 non-critical internal holds with spare buffer -> nudge_internal
                    promised = need_by - timedelta(days=2)
                    rem_after = steps.remaining_after("drawing_approval", include_current=False)
                    step_done = max(
                        today + timedelta(days=3),
                        need_by - timedelta(days=rem_after) + timedelta(days=3),
                    )
                    body = _build_internal_nudge_email(
                        greeting=greeting,
                        sig=sig,
                        ref=ref,
                        item_name=item_name,
                        step_done_str=_fmt_email_date(step_done, region, j),
                        promised_str=_fmt_email_date(promised, region, j + 1),
                        variant=j,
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
                vague_step: StepName = "shipping" if j % 3 == 2 else "manufacture"
                body = _build_vague_email(
                    greeting=greeting,
                    sig=sig,
                    ref=ref,
                    item_name=item_name,
                    old_plan_str=_fmt_email_date(promised, region, j),
                    other_po=other_po,
                    step_name=vague_step,
                    variant=j,
                )
                gt = GroundTruthRecord(
                    email_id=email_id,
                    po_id=po_id,
                    bucket=bucket,
                    expected_step=vague_step,
                    expected_blocker_owner="vendor",
                    expected_action="chase_vendor",
                    is_critical_slip=False,
                )
            else:
                need_by = today + timedelta(days=40)
                promised = need_by - timedelta(days=5)
                act_float = 5
                body = _build_ooo_email(po_id, rep, vendor, j)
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
                    "po_id": str(po_num) if idx % 10 == 0 else po_id,
                    "item": item_name,
                    "vendor": vendor,
                    "region": messy_region,
                    "equipment_type": eq_type,
                    "promised_date": _fmt_erp_date(promised, region, idx),
                    "need_by_date": _fmt_erp_date(need_by, region, idx + 1),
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
                    else f"{rep.split()[0].lower()}@{vendor.lower().replace(' ', '')}.com",
                    "sent_date": "Automatic reply: Out of Office"
                    if False
                    else last_contact.isoformat(),
                    "subject": "Automatic reply: Out of Office"
                    if bucket == "ooo_noise"
                    else f"Re: Weekly expediting check-in — {ref} ({item_name})",
                    "body": body,
                    "round": 1,
                }
            )
            ground_truth.append(gt.model_dump())

    raw_pos.append(dict(raw_pos[0]))
    raw_pos.append(dict(raw_pos[15]))

    (output_dir / "raw_pos.json").write_text(json.dumps(raw_pos, indent=2), encoding="utf-8")
    (output_dir / "emails.json").write_text(json.dumps(emails, indent=2), encoding="utf-8")
    (output_dir / "ground_truth.json").write_text(
        json.dumps(ground_truth, indent=2), encoding="utf-8"
    )
    return {"raw_pos": len(raw_pos), "emails": len(emails), "ground_truth": len(ground_truth)}


def _build_on_track_email(
    *,
    greeting: str,
    sig: str,
    ref: str,
    item_name: str,
    promised_str: str,
    old_warn_str: str,
    other_po: str,
    variant: int,
) -> str:
    if variant % 3 == 0:
        # Multi-PO trap: OTHER PO is delayed, target PO is completely on track!
        return (
            f"{greeting}\n\n"
            f"Quick combined update on our two active packages for Harbor Terminal.\n\n"
            f"1) {other_po} is currently delayed at customs and will not arrive "
            f"until {old_warn_str}.\n"
            f"2) For {ref} ({item_name}), all shop tests passed yesterday with zero punch items, "
            f"and our carrier confirmed site arrival on {promised_str} as planned.\n\n"
            f"Let us know if gate access paperwork is needed before dispatch.\n\n{sig}"
        )
    if variant % 3 == 1:
        # Quoted thread trap: earlier message worried about a delay, latest reply confirms resolved.
        return (
            f"{greeting}\n\n"
            f"Good news closing the loop on {ref}: the sub-vendor backlog we mentioned last week "
            f"was cleared over the weekend. Final inspection is signed off and the {item_name} "
            f"loaded onto the truck for delivery on {promised_str}.\n\n"
            f"{sig}\n\n"
            f"> On 08 May 2026, Mara K. wrote:\n"
            f"> Hearing rumours of a 10-day delay pushing arrival to {old_warn_str}. "
            f"Please confirm."
        )
    return (
        f"{greeting}\n\n"
        f"Following up on your weekly tracker check for {ref} ({item_name}). "
        f"No issues on our side: drawings were approved weeks ago, assembly wrapped Monday, "
        f"witness inspection passed, and freight is booked to arrive on site {promised_str}.\n\n"
        f"{sig}"
    )


def _build_openly_late_email(
    *,
    greeting: str,
    sig: str,
    ref: str,
    item_name: str,
    revised_str: str,
    old_ok_str: str,
    other_po: str,
    step_name: StepName,
    variant: int,
) -> str:
    if step_name == "shipping":
        detail = (
            f"Port congestion hit our container booking for {ref} ({item_name}). "
            f"Freight is rolled to the next vessel, moving firm site delivery to {revised_str}."
        )
    elif variant % 2 == 0:
        detail = (
            f"Apologies for the late notice on {ref} ({item_name}). A CNC spindle failure "
            f"halted machining for four days; our revised firm delivery date is now {revised_str}."
        )
    else:
        detail = (
            f"Combined note: {other_po} is on schedule for {old_ok_str}, however {ref} "
            f"({item_name}) hit a foundry backlog and firm site arrival moves out to {revised_str}."
        )
    return (
        f"{greeting}\n\n"
        f"Thanks for checking in before the weekly project controls cutoff.\n\n"
        f"{detail}\n\n"
        f"Please advise if you want us to quote partial air freight.\n\n"
        f"{sig}\n\n"
        f"> On 04 May 2026, Supplier Desk wrote:\n"
        f"> Previously tracking {old_ok_str} for {ref}."
    )


def _build_hidden_slip_email(
    *,
    greeting: str,
    sig: str,
    ref: str,
    item_name: str,
    promised: date,
    need_by: date,
    today: date,
    steps: Any,
    region: Region,
    other_po: str,
    variant: int,
) -> tuple[StepName, BlockerOwner, str]:
    # 5 internal drawing holds (variants 0, 3, 6, 9, 12) + 9 supplier-side hidden slips
    promised_str = _fmt_email_date(promised, region, variant)
    if variant % 3 == 0:
        step_name: StepName = "drawing_approval"
        owner: BlockerOwner = "northstar_internal"
        rem_after = steps.remaining_after("drawing_approval", include_current=False)
        step_done = max(
            today + timedelta(days=5), need_by - timedelta(days=rem_after) + timedelta(days=8)
        )
        sd_str = _fmt_email_date(step_done, region, variant + 1)
        body = (
            f"{greeting}\n\n"
            f"Overall our ERP tracker for {ref} ({item_name}) still shows {promised_str} and "
            f"our shop floor has reserved the bay.\n\n"
            f"One small catch before we cut steel: Rev-C shop drawings are still sitting with "
            f"NorthStar engineering for sign-off comments. Assuming your engineers return "
            f"comments by {sd_str}, we will start fabrication immediately afterward.\n\n"
            f"Also confirming {other_po} shipped on time yesterday.\n\n{sig}"
        )
        return step_name, owner, body

    supplier_cases: list[tuple[StepName, BlockerOwner, str]] = [
        (
            "manufacture",
            "vendor_sub_supplier",
            "On paper {ref} ({item}) is still holding {promised} in our portal. "
            "In practice, our sub-supplier's specialty windings are stuck awaiting port release "
            "until {sd}, and we cannot finish assembly until those arrive.",
        ),
        (
            "inspection",
            "third_party_inspector",
            "Fabrication on {ref} ({item}) looks tidy and the baseline sheet still lists "
            "{promised}, though the third-party witness inspector moved our mandatory FAT to {sd}.",
        ),
        (
            "manufacture",
            "vendor",
            "Good progress on {ref} ({item}) and we are still showing {promised} in the tracker. "
            "During NDT this morning we found weld porosity on housing #2; rework and stress "
            "relief will complete on {sd} before inspection.",
        ),
        (
            "shipping",
            "external_customs",
            "The {item} under {ref} passed factory pack-out on time for {promised}. "
            "However, export customs clearance at the departure terminal is backed up and "
            "vessel release is now scheduled for {sd}.",
        ),
    ]
    step_name, owner, tmpl = supplier_cases[variant % len(supplier_cases)]
    rem_after = steps.remaining_after(step_name, include_current=False)
    step_done = max(
        today + timedelta(days=5), need_by - timedelta(days=rem_after) + timedelta(days=8)
    )
    sd_str = _fmt_email_date(step_done, region, variant + 1)
    core = tmpl.format(ref=ref, item=item_name, promised=promised_str, sd=sd_str)
    body = (
        f"{greeting}\n\n"
        f"Here is the Friday status note ahead of your controls meeting.\n\n"
        f"{core}\n\n"
        f"Let us know if you need anything else for the weekly log.\n\n{sig}"
    )
    return step_name, owner, body


def _build_late_with_float_vendor_email(
    *,
    greeting: str,
    sig: str,
    ref: str,
    item_name: str,
    revised_str: str,
    other_po: str,
    variant: int,
) -> str:
    return (
        f"{greeting}\n\n"
        f"Quick heads-up on {ref} ({item_name}): our paint booth ran a few days behind, "
        f"so truck arrival shifts slightly to {revised_str}. We know you have schedule buffer "
        f"on this package, so we did not book costly air freight.\n\n"
        f"Separate note: {other_po} drawings are signed off.\n\n{sig}"
    )


def _build_internal_nudge_email(
    *,
    greeting: str,
    sig: str,
    ref: str,
    item_name: str,
    step_done_str: str,
    promised_str: str,
    variant: int,
) -> str:
    return (
        f"{greeting}\n\n"
        f"Checking in on {ref} ({item_name}). Our baseline delivery is {promised_str} and "
        f"we still have comfortable schedule buffer, but our Rev-B submittal is waiting on "
        f"NorthStar internal civil engineering review. If your team clears comments by "
        f"{step_done_str}, we can hold the shop slot cleanly.\n\n{sig}"
    )


def _build_vague_email(
    *,
    greeting: str,
    sig: str,
    ref: str,
    item_name: str,
    old_plan_str: str,
    other_po: str,
    step_name: StepName,
    variant: int,
) -> str:
    if step_name == "shipping":
        msg = (
            f"Freight booking for {ref} ({item_name}) is still being lined up with our forwarder; "
            f"we should have it on site in a few weeks or so once carrier space opens."
        )
    elif variant % 2 == 0:
        msg = (
            f"Shop floor work on {ref} ({item_name}) is moving along nicely — hoping to get "
            f"this shipped sometime late next month once coating cures."
        )
    else:
        msg = (
            f"Thanks for chasing {ref} ({item_name}). We are aiming for toward the end of Q2 "
            f"depending on how sub-assembly testing goes (meanwhile {other_po} is confirmed for "
            f"{old_plan_str})."
        )
    return (
        f"{greeting}\n\n"
        f"{msg}\n\n"
        f"Will share a firmer date once we hear back from the floor.\n\n"
        f"{sig}\n\n"
        f"> On 02 May 2026, Mara K. wrote:\n"
        f"> Original PO target was {old_plan_str}. Please confirm exact milestone dates."
    )


def _build_ooo_email(po_id: str, rep: str, vendor: str, variant: int) -> str:
    domain = vendor.lower().replace(" ", "")
    templates = [
        (
            f"Automatic reply: I am out of the office until 25 May with no email access.\n\n"
            f"{rep} | {vendor}"
        ),
        (
            f"Out of Office AutoReply: Away on annual leave. For urgent {po_id} matters "
            f"email desk@{domain}.com."
        ),
        f"Read receipt: Your message regarding {po_id} was displayed on 15 May 2026.",
        f"Automatic reply: Public holiday today, {vendor} office reopens Monday morning.",
    ]
    return templates[variant % len(templates)]
