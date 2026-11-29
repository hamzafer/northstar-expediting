BUCKET = "late_with_float"

SPECS = [
# --- blocked on NorthStar, float absorbs -> nudge_internal
dict(po=7044, item="480 V switchboards for warehouse", vendor="Granite State Switchgear", region="NA", eq="switchgear",
     dur=(10, 18, 3, 4), promised="06/10/2026", need="2026-06-26", F=0, sent="2026-05-13",
     sender="ellen.bose@granitestatesg.com", subject="PO-7044 drawings - need your markups",
     body="""Hi NorthStar,

Our submittal package for the warehouse switchboards on PO-7044 has been with your electrical reviewer since May 1. We can't cut sheet metal until we get approval or markups back.

Our ship date will slide day for day with the approval, so the June 10 date in your ERP is no longer realistic. Could you check with your reviewer?

Thanks,
Ellen Bose
Submittals Coordinator, Granite State Switchgear, Manchester NH""",
     step="drawing_approval", blocked=True, owner="northstar_internal", claimed=None, done=None, prec="none",
     quote="We can't cut sheet metal until we get approval or markups back."),

dict(po=7053, item="Potable water transfer pumps", vendor="Aquadyn Pumpen AG", region="EU", eq="pumps",
     dur=(6, 22, 3, 5), promised="12/06/2026", need="2026-06-18", F=5, sent="2026-05-12",
     sender="u.keller@aquadyn.ch", subject="PO-7053 datasheet sign-off",
     body="""Dear Sir or Madam,

We have not yet received the signed datasheet for PO-7053. The flange rating question (PN16 or PN25) is still open on your side, and our production planning can only book the order once the datasheet is countersigned.

The original 12 June date will move accordingly. Please send us the decision.

Freundliche Grüsse
Urs Keller
Projektleitung Export
Aquadyn Pumpen AG, Winterthur""",
     step="drawing_approval", blocked=True, owner="northstar_internal", claimed=None, done=None, prec="none",
     quote="The flange rating question (PN16 or PN25) is still open on your side"),

dict(po=7036, item="Workshop standby generator 400 kVA", vendor="Arabian Gulf Generators Co.", region="GCC", eq="generator",
     dur=(10, 20, 5, 10), promised="10/06/2026", need="2026-06-25", F=2, sent="2026-05-11",
     sender="t.alzahrani@aggenerators.com", subject="PO-7036 fuel tank option",
     body="""Dear Sir,

For PO-7036, the engine and alternator are on the base frame. Production is stopped at the fuel tank, because we are waiting your confirmation if you want the 8-hour or the 24-hour belly tank. Our quotation had both options.

The schedule will move by the days we wait. Please confirm the option to us.

Best regards,
Turki Al-Zahrani
Sales Engineer
Arabian Gulf Generators Co., Jeddah""",
     step="manufacture", blocked=True, owner="northstar_internal", claimed=None, done=None, prec="none",
     quote="Production is stopped at the fuel tank, because we are waiting your confirmation if you want the 8-hour or the 24-hour belly tank."),

dict(po=7040, item="Precision cooling units for control room", vendor="Melbourne Air Engineering", region="APAC", eq="hvac",
     dur=(7, 16, 3, 6), promised="20/05/2026", need="2026-05-29", F=0, sent="2026-05-14",
     sender="kate.nguyen@melbair.com.au", subject="PO-7040 FAT witness - who is attending?",
     body="""Hi,

Units on PO-7040 are built and ready for FAT. We need NorthStar to nominate a witness or waive the witness point in writing, and until then the FAT can't be held. We asked on 6 May and again on 11 May.

Our ERP date of 20 May has passed the point of being achievable.

Kate Nguyen
Project Coordinator, Melbourne Air Engineering, Dandenong VIC""",
     step="inspection", blocked=True, owner="northstar_internal", claimed=None, done=None, prec="none",
     quote="We need NorthStar to nominate a witness or waive the witness point in writing, and until then the FAT can't be held."),

dict(po=7076, item="Knife gate valves for slurry line", vendor="Valvulas del Norte S.L.", region="Europe", eq="valves",
     dur=(8, 18, 4, 5), promised="18/05/2026", need="2026-05-22", F=1, sent="2026-05-13",
     sender="m.etxeberria@valvulasnorte.es", subject="PO-7076 shipping release",
     body="""Hello,

The knife gate valves are packed on pallets in Bilbao and the truck is booked. We are missing your shipping release and the site delivery permit for the harbour gate, without these the forwarder will not collect.

Please send them as soon as possible so we can move.

Saludos,
Miren Etxeberria
Logística, Válvulas del Norte S.L.""",
     step="shipping", blocked=True, owner="northstar_internal", claimed=None, done=None, prec="none",
     quote="We are missing your shipping release and the site delivery permit for the harbour gate"),

# --- quiet vendors -> chase_vendor
dict(po=7019, item="Wastewater transfer pumps", vendor="Mountain West Pump & Supply", region="NA", eq="pumps",
     dur=(8, 28, 4, 6), promised="05/29/2026", need="2026-06-15", F=3, sent="2026-05-04",
     sender="gil.navarro@mwpump.com", subject="PO-7019 new build completion",
     body="""Hello,

Small change on PO-7019. Our machine shop got behind on the volutes, so the pumps will finish manufacturing on June 1 rather than mid-May. Test and freight are as before.

Gil Navarro
Mountain West Pump & Supply, Salt Lake City""",
     step="manufacture", blocked=False, owner="none", claimed=None, done="2026-06-01", prec="exact",
     quote="the pumps will finish manufacturing on June 1 rather than mid-May"),

dict(po=7097, item="Auxiliary transformers for berth 2", vendor="Nile Delta Transformers S.A.E.", region="ME", eq="transformer",
     dur=(12, 24, 5, 8), promised="10/06/2026", need="2026-06-22", F=4, sent="2026-05-02",
     sender="a.fahmy@niledeltatrafo.com.eg", subject="PO-7097 - revised delivery date 20/06/2026",
     body="""Dear Sirs,

We inform you that the delivery of the berth 2 auxiliary transformers is revised from 10/06/2026 to 20/06/2026, because of the holiday period in our factory.

All other terms remain the same.

Best regards,
Ahmed Fahmy
Contracts Department
Nile Delta Transformers S.A.E., 10th of Ramadan City""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-20", done=None, prec="exact",
     quote="the delivery of the berth 2 auxiliary transformers is revised from 10/06/2026 to 20/06/2026"),

dict(po=7038, item="Temporary site hoarding fencing", vendor="Perth Fence Hire & Supply", region="APAC", eq="fencing",
     dur=(4, 10, 2, 5), promised="2026-05-22", need="2026-05-28", F=4, sent="2026-05-05",
     sender="jess@perthfence.com.au", subject="7038",
     body="""Hi,

Hoarding panels on 7038 will land 30 May, not 22 May. Truck availability.

Jess
Perth Fence Hire & Supply""",
     step="shipping", blocked=False, owner="none", claimed="2026-05-30", done=None, prec="exact",
     quote="Hoarding panels on 7038 will land 30 May, not 22 May."),

# --- slipped but float absorbs, no action
dict(po=7018, item="MV motor control centre", vendor="Schaltanlagen Bauer KG", region="EU", eq="switchgear",
     dur=(10, 18, 3, 4), promised="05.06.2026", need="2026-06-15", F=4, sent="2026-05-12",
     sender="j.bauer@schaltanlagen-bauer.at", subject="PO-7018 Leistungsschalter",
     body="""Dear colleagues,

The circuit breakers for the MCC on PO-7018 come from our supplier one week later than planned. The installation of the breakers is the last manufacturing step, so we finish manufacture on 5 June instead of 29 May.

FAT and delivery follow directly after.

Mit besten Grüßen
Johanna Bauer
Projektabwicklung
Schaltanlagen Bauer KG, Linz""",
     step="manufacture", blocked=True, owner="vendor_sub_supplier", claimed=None, done="2026-06-05", prec="exact",
     quote="we finish manufacture on 5 June instead of 29 May"),

dict(po=7006, item="Pump house generator 300 kW", vendor="Cumberland Engine & Power", region="NA", eq="generator",
     dur=(10, 22, 5, 9), promised="06/15/2026", need="2026-06-20", F=6, sent="2026-05-11",
     sender="a.burke@cumberlandpower.com", subject="PO-7006 revised delivery 6/24",
     body="""Hello,

PO-7006 delivery is moving from June 15 to June 24. The radiator vendor shipped the wrong core size and the correct one is on its way. Everything else on the unit is complete.

Apologies for the change.

Alan Burke
Cumberland Engine & Power, Knoxville TN""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-24", done=None, prec="exact",
     quote="PO-7006 delivery is moving from June 15 to June 24."),

dict(po=7091, item="Perforated cable trays for MCC rooms", vendor="Jaya Steel Works", region="APAC", eq="cable_trays",
     dur=(6, 18, 2, 6), promised="2026-05-24", need="2026-05-26", F=4, sent="2026-05-13",
     sender="arif.hidayat@jayasteel.co.id", subject="PO-7091 inspection rescheduled",
     body="""Dear Sir/Madam,

Our perforated trays for PO-7091 were ready for inspection this week, but the SGS inspector postponed the visit. New inspection date is 22 May 2026. After inspection we ship by sea, six days.

Regards,
Arif Hidayat
Marketing, Jaya Steel Works, Surabaya""",
     step="inspection", blocked=True, owner="third_party_inspector", claimed=None, done="2026-05-22", prec="exact",
     quote="New inspection date is 22 May 2026."),

dict(po=7096, item="Package AC units for admin block", vendor="Muscat Air Conditioning LLC", region="ME", eq="hvac",
     dur=(7, 16, 3, 6), promised="05/06/2026", need="2026-06-12", F=5, sent="2026-05-09",
     sender="r.pillai@muscataircon.om", subject="PO-7096 drawings resubmission",
     body="""Dear Sir,

Our consultant asked to add the fresh air damper to the drawings, so the drawing approval of PO-7096 takes longer than planned. We resubmit tomorrow and the approval is expected by 20/05/2026.

After this, the normal manufacturing time applies.

Regards,
Rajeev Pillai
Technical Office
Muscat Air Conditioning LLC, Ghala""",
     step="drawing_approval", blocked=False, owner="none", claimed=None, done="2026-05-20", prec="exact",
     quote="the approval is expected by 20/05/2026"),

dict(po=7098, item="Distribution transformers 1600 kVA", vendor="Trafo Hellas S.A.", region="EU", eq="transformer",
     dur=(12, 24, 5, 8), promised="26/05/2026", need="2026-05-29", F=7, sent="2026-05-14",
     sender="n.papadakis@trafohellas.gr", subject="PO-7098 vessel change",
     body="""Dear Team,

Our forwarder informed us that the container with the transformers of PO-7098 was rolled to the next vessel from Piraeus. The new arrival at your site is 2 June 2026.

Sorry for the extra week, it was outside our control.

Kind regards,
Nikos Papadakis
Logistics Manager
Trafo Hellas S.A., Inofyta""",
     step="shipping", blocked=True, owner="vendor", claimed="2026-06-02", done=None, prec="exact",
     quote="The new arrival at your site is 2 June 2026."),

dict(po=7078, item="Globe control valves", vendor="Badger State Valve Co.", region="North America", eq="valves",
     dur=(8, 18, 4, 5), promised="Jun 10 2026", need="2026-06-17", F=5, sent="2026-05-12",
     sender="n.schultz@badgerstatevalve.com", subject="PO-7078 now in production",
     body="""Hi,

After the drawing resubmittal we lost about a week, but PO-7078 is now in production. Machining and assembly finish June 10, then the usual test and transit.

Nora Schultz
Badger State Valve Co., Milwaukee""",
     step="manufacture", blocked=False, owner="none", claimed=None, done="2026-06-10", prec="exact",
     quote="Machining and assembly finish June 10, then the usual test and transit."),

dict(po=7029, item="Dewatering pumps", vendor="Manila Pump Corporation", region="AP", eq="pumps",
     dur=None, promised="20/05/2026", need="2026-05-25", F=3, sent="2026-05-14",
     sender="r.santos@manilapump.ph", subject="PO-7029 customs hold",
     body="""Good day!

The dewatering pumps for PO-7029 are held by import customs for valuation review. Our broker says release will take a few days and the confirmed delivery to site is 26/05/2026.

Thank you po.

Rodel Santos
Export Coordinator, Manila Pump Corporation, Valenzuela City""",
     step="shipping", blocked=True, owner="external_customs", claimed="2026-05-26", done=None, prec="exact",
     quote="the confirmed delivery to site is 26/05/2026"),

dict(po=7016, item="Chain link fencing for laydown yard", vendor="Zaunbau Nord GmbH", region="EU", eq="fencing",
     dur=None, promised="25/05/2026", need="2026-06-02", F=1, sent="2026-05-11",
     sender="h.petersen@zaunbau-nord.de", subject="PO-7016 Verzinkung",
     body="""Dear Sir or Madam,

The posts for PO-7016 are still at the galvanizing plant, which is running about one week behind. We do not have a new date from them yet. The mesh rolls are finished and waiting.

We will report as soon as the posts are back.

Mit freundlichen Grüßen
Hauke Petersen
Zaunbau Nord GmbH, Husum""",
     step="manufacture", blocked=True, owner="vendor_sub_supplier", claimed=None, done=None, prec="none",
     quote="The posts for PO-7016 are still at the galvanizing plant"),
]
