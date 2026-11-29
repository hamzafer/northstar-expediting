BUCKET = "vague_date"

SPECS = [
# --- even the earliest plausible date breaks the float -> escalate
dict(po=7073, item="Harbor crane feeder switchgear", vendor="Patriot Switchgear Corp.", region="NA", eq="switchgear",
     dur=(10, 20, 3, 5), promised="06/05/2026", need="2026-06-12", F=3, sent="2026-05-12",
     sender="r.castellano@patriotswitchgear.com", subject="RE: PO-7073 ship date?",
     body="""Hi,

Thanks for checking in on PO-7073. The bus duct section is taking longer than our planners figured and I don't want to give you a date I can't stand behind. Honestly I'd plan on late next month for delivery.

I'll firm it up once the bus work is done.

Rick Castellano
Patriot Switchgear Corp., Newark NJ""",
     step="manufacture", blocked=False, owner="none", claimed=None, done=None, prec="vague",
     vws="2026-06-20", vwe="2026-06-30", quote="Honestly I'd plan on late next month for delivery."),

dict(po=7090, item="Fire water ring main pumps", vendor="Pompe Lombarde S.p.A.", region="EU", eq="pumps",
     dur=(8, 26, 4, 7), promised="01/06/2026", need="2026-06-08", F=2, sent="2026-05-11",
     sender="g.ferrari@pompelombarde.it", subject="PO-7090 consegna",
     body="""Dear Sirs,

We have had to change the motor supplier for the fire water pumps on PO-7090. With the new supplier we believe the delivery will be by end of Q2. We will be more precise when the motors are confirmed.

Kind regards,
Giulia Ferrari
Customer Service
Pompe Lombarde S.p.A., Brescia""",
     step="manufacture", blocked=False, owner="none", claimed=None, done=None, prec="vague",
     vws="2026-06-15", vwe="2026-06-30", quote="we believe the delivery will be by end of Q2"),

dict(po=7055, item="Container yard lighting generators", vendor="Al Fajr Engineering Est.", region="Middle East", eq="generator",
     dur=(10, 20, 5, 10), promised="31/05/2026", need="2026-06-05", F=4, sent="2026-05-10",
     sender="m.darwish@alfajr-eng.sa", subject="PO-7055 status",
     body="""Dear Customer,

We are working on the lighting generators of PO-7055 with full team. The canopy fabrication took more time than expected. Delivery is expected sometime in the second half of June, insha'Allah, and we will confirm exact date after the load test.

Regards,
Mahmoud Darwish
Al Fajr Engineering Est., Dammam""",
     step="manufacture", blocked=False, owner="none", claimed=None, done=None, prec="vague",
     vws="2026-06-15", vwe="2026-06-30", quote="Delivery is expected sometime in the second half of June"),

dict(po=7071, item="Reach stacker charging transformer", vendor="Shenyang Northern Electric Co.", region="APAC", eq="transformer",
     dur=(12, 24, 5, 8), promised="20/06/2026", need="2026-06-26", F=3, sent="2026-05-13",
     sender="wang.jun@sy-northern.cn", subject="PO-7071 production issue",
     body="""Dear Sir,

The core cutting line in our workshop is under repair, and production of your transformer is stopped until the machine is fixed. Our maintenance team says delivery to you will probably be early July.

We are sorry and will update when the machine runs again.

Wang Jun
Overseas Sales, Shenyang Northern Electric Co.""",
     step="manufacture", blocked=True, owner="vendor", claimed=None, done=None, prec="vague",
     vws="2026-07-01", vwe="2026-07-10", quote="Our maintenance team says delivery to you will probably be early July."),

dict(po=7086, item="Gatehouse heat pump units", vendor="Solent Heating & Cooling Ltd", region="UK", eq="hvac",
     dur=(7, 16, 3, 6), promised="15/05/2026", need="2026-05-22", F=2, sent="2026-05-12",
     sender="tom.price@solentheating.co.uk", subject="PO-7086 heat pumps",
     body="""Hello,

The gatehouse heat pumps aren't quite finished, the controls boards came in short. We're looking at a few more weeks before they're with you, I'm afraid.

Tom Price
Solent Heating & Cooling Ltd, Southampton""",
     step="manufacture", blocked=False, owner="none", claimed=None, done=None, prec="vague",
     vws="2026-05-26", vwe="2026-06-09", quote="We're looking at a few more weeks before they're with you, I'm afraid."),

dict(po=7031, item="Cable tray for reefer racks", vendor="Buckeye Strut & Tray", region="USA", eq="cable_trays",
     dur=(6, 18, 2, 5), promised="05/19/2026", need="2026-05-21", F=1, sent="2026-05-14",
     sender="d.kowalski@buckeyestrut.com", subject="PO-7031",
     body="""Hi,

Our galvanizer is backed up so the reefer rack tray on PO-7031 will go out around Memorial Day, maybe the week after. I'll know better next week.

Dave Kowalski
Buckeye Strut & Tray, Columbus OH""",
     step="manufacture", blocked=False, owner="none", claimed=None, done=None, prec="vague",
     vws="2026-05-25", vwe="2026-06-05", quote="will go out around Memorial Day, maybe the week after"),

# --- window fits or straddles need-by + float -> chase_vendor
dict(po=7009, item="Dock fire hydrant valves", vendor="Armaturen Fischer GmbH", region="EU", eq="valves",
     dur=(8, 18, 4, 5), promised="22/06/2026", need="2026-06-26", F=2, sent="2026-05-13",
     sender="p.fischer@armaturen-fischer.de", subject="PO-7009 Liefertermin",
     body="""Dear colleagues,

Regarding PO-7009 we are still waiting the final confirmation from our foundry for the hydrant bodies. If all goes well we deliver towards the end of June.

We will give the exact week when we have the foundry confirmation.

Freundliche Grüße
Peter Fischer
Vertriebsinnendienst
Armaturen Fischer GmbH, Mannheim""",
     step="manufacture", blocked=False, owner="none", claimed=None, done=None, prec="vague",
     vws="2026-06-20", vwe="2026-06-30", quote="If all goes well we deliver towards the end of June."),

dict(po=7054, item="Substation compound fencing", vendor="Lion City Fencing Pte Ltd", region="Asia Pacific", eq="fencing",
     dur=(4, 10, 2, 5), promised="15/06/2026", need="2026-06-18", F=0, sent="2026-05-11",
     sender="kumar@lioncityfencing.sg", subject="RE: PO-7054 delivery",
     body="""Hi,

Noted your request. Fence panels and gates for PO-7054 should reach you mid-June. Our production plan for June is not fixed yet, so I cannot promise a day.

Thanks,
Kumar Selvam
Lion City Fencing Pte Ltd""",
     step="manufacture", blocked=False, owner="none", claimed=None, done=None, prec="vague",
     vws="2026-06-10", vwe="2026-06-20", quote="Fence panels and gates for PO-7054 should reach you mid-June."),

dict(po=7056, item="RMU switchgear for pump station", vendor="Gulf Switchgear Industries", region="GCC", eq="switchgear",
     dur=(10, 18, 3, 6), promised="05/06/2026", need="2026-06-10", F=3, sent="2026-05-09",
     sender="f.alhashimi@gulfswitchgear.ae", subject="PO-7056 delivery plan",
     body="""Dear Sir,

Please be informed that the RMUs of PO-7056 are in final assembly. We plan the delivery in the first half of next month, and the exact date will be fixed after the routine test.

Best regards,
Faisal Al Hashimi
Gulf Switchgear Industries, Abu Dhabi""",
     step="manufacture", blocked=False, owner="none", claimed=None, done=None, prec="vague",
     vws="2026-06-01", vwe="2026-06-15", quote="We plan the delivery in the first half of next month"),

dict(po=7012, item="Warehouse rooftop units", vendor="Sunbelt HVAC Manufacturing", region="NA", eq="hvac",
     dur=(7, 16, 3, 6), promised="06/12/2026", need="2026-06-25", F=2, sent="2026-05-12",
     sender="m.okafor@sunbelthvac.com", subject="PO-7012 timing",
     body="""Hi,

Rooftop units on PO-7012 are in the queue behind a big school district order. Our planner says end of Q2 for delivery, I'll push for a real date.

Michael Okafor
Sunbelt HVAC Manufacturing, Fort Worth TX""",
     step="manufacture", blocked=False, owner="none", claimed=None, done=None, prec="vague",
     vws="2026-06-15", vwe="2026-06-30", quote="Our planner says end of Q2 for delivery"),

dict(po=7005, item="Quay lighting tower generators", vendor="Agregaty Mazury Sp. z o.o.", region="EU", eq="generator",
     dur=(10, 20, 5, 10), promised="10/06/2026", need="2026-06-20", F=0, sent="2026-05-14",
     sender="a.wisniewska@agregaty-mazury.pl", subject="PO-7005",
     body="""Good afternoon,

For PO-7005 the lighting tower generators will be delivered next month sometime, we are waiting for the engines from our distributor and cannot fix the day now.

Best regards,
Agnieszka Wiśniewska
Agregaty Mazury Sp. z o.o., Olsztyn""",
     step="manufacture", blocked=False, owner="none", claimed=None, done=None, prec="vague",
     vws="2026-06-01", vwe="2026-06-30", quote="will be delivered next month sometime"),

# --- no window can be inferred -> chase_vendor
dict(po=7028, item="Bilge and drainage pumps", vendor="Chesapeake Marine Pumps", region="NA", eq="pumps",
     dur=(8, 28, 4, 6), promised="06/10/2026", need="2026-06-15", F=0, sent="2026-05-13",
     sender="info@chesapeakemarinepumps.com", subject="Re: PO-7028",
     body="""Hi,

The bilge pumps are coming along and should be with you sometime soon. Let me know if you need anything else.

Wes Thornton
Chesapeake Marine Pumps""",
     step="manufacture", blocked=False, owner="none", claimed=None, done=None, prec="vague",
     vws=None, vwe=None, quote="should be with you sometime soon"),

dict(po=7065, item="Instrument isolation valves", vendor="Kaohsiung Valve Manufacturing Co.", region="APAC", eq="valves",
     dur=(8, 18, 3, 5), promised="22/05/2026", need="2026-05-29", F=1, sent="2026-05-12",
     sender="chen.yuting@khvalve.com.tw", subject="PO-7065 inspection waiting",
     body="""Dear Sir,

Valves for PO-7065 are ready for the final inspection. The inspector from the certification body has many jobs now, and we will do the inspection as soon as the inspector is free.

Best regards,
Chen Yu-Ting
Kaohsiung Valve Manufacturing Co.""",
     step="inspection", blocked=True, owner="third_party_inspector", claimed=None, done=None, prec="vague",
     vws=None, vwe=None, quote="we will do the inspection as soon as the inspector is free"),

dict(po=7008, item="Trunking and tray for gate complex", vendor="Sharjah Steel Products LLC", region="ME", eq="cable_trays",
     dur=(6, 16, 2, 6), promised="2026-06-08", need="2026-06-15", F=2, sent="2026-05-11",
     sender="planning@sharjahsteel.ae", subject="PO-7008 galvanizing",
     body="""Dear Sir,

The trays of PO-7008 are fabricated and waiting at the galvanizer. They have a backlog and we can't say yet when our batch goes in the bath. When it is done we will finish the order.

Regards,
Planning Department
Sharjah Steel Products LLC""",
     step="manufacture", blocked=True, owner="vendor_sub_supplier", claimed=None, done=None, prec="vague",
     vws=None, vwe=None, quote="They have a backlog and we can't say yet when our batch goes in the bath."),
]
