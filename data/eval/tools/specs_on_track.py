BUCKET = "on_track"

SPECS = [
dict(po=7034, item="Seawater intake pumps, 2 x duty", vendor="Brekke Pumpeservice AS", region="EU", eq="pumps",
     dur=(8, 26, 4, 7), promised="2026-06-18", need="2026-06-22", F=4, sent="2026-05-11",
     sender="sigrid.haugland@brekke-pumpe.no", subject="RE: PO-7034 intake pumps - status",
     body="""Hi Expediting team,

Quick status on PO-7034 (2 x seawater intake pumps). Both pump casings are machined and the rotating assemblies went into balancing on Friday. Manufacture should be complete on 5 June, after which the hydro and performance test takes about four days in our Stavanger test bay. Road transport to the harbour is roughly a week, so delivery to site lands on 16 June.

The casting problem from March is behind us, the replacement castings passed NDT without remarks.

Med vennlig hilsen
Sigrid Haugland
Project Coordinator | Brekke Pumpeservice AS
+47 51 88 40 12

-----Original Message-----
From: NorthStar Expediting
Sent: 18 March 2026 09:14
> Sigrid, can you confirm the impact of the casting rejection on the schedule?

> From: Sigrid Haugland
> Unfortunately the volute casting failed NDT and we expect a delay of approx. 3 weeks on manufacture. We will revert with a recovery plan.""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-16", done="2026-06-05", prec="exact",
     quote="Manufacture should be complete on 5 June"),

dict(po=7026, item="15 kV metal-clad switchgear lineup", vendor="Ridgeline Electrical Mfg.", region="NA", eq="switchgear",
     dur=(10, 20, 3, 5), promised="05/29/2026", need="2026-06-05", F=3, sent="2026-05-12",
     sender="dwight.mcallister@ridgeline-elec.com", subject="PO-7026 FAT dates confirmed",
     body="""Good morning,

Wanted to let you know the factory acceptance test for the 15 kV lineup on PO-7026 is locked in for May 20 and 21 at our Tulsa plant. Your inspector has the agenda and the test procedure rev C. All sections are wired and the internal pre-test came back clean.

Assuming the FAT goes as planned we will crate on the 22nd and the freight carrier is booked to deliver on May 29.

Let me know if anyone from NorthStar wants to attend in person, we can arrange badges.

Dwight McAllister
Project Manager, Ridgeline Electrical Mfg.
Direct 918-555-0147
Heads up: I'm out of office next Friday, Tom Reyes will cover any FAT questions.""",
     step="inspection", blocked=False, owner="none", claimed="2026-05-29", done="2026-05-21", prec="exact",
     quote="the freight carrier is booked to deliver on May 29"),

dict(po=7100, item="1500 kVA standby diesel generator", vendor="Al Noor Power Systems LLC", region="ME", eq="generator",
     dur=(10, 20, 5, 10), promised="28/05/2026", need="2026-06-10", F=2, sent="2026-05-10",
     sender="r.menon@alnoorpower.ae", subject="PO 7100 - Genset dispatched",
     body="""Dear Sir/Madam,

We are pleased to inform that the 1500 kVA generator under PO 7100 left our Sharjah yard yesterday on a low-bed trailer and is now in transit. ETA at your harbour site is 28-05-2026, the driver will call the site 24 hours before.

One small point: during final walkdown our QC found one canopy door hinge slightly bent. A replacement hinge is packed in the spares box and our technician will fit it during commissioning. This does not affect the set or the delivery.

Best regards,
Rajesh Menon
Logistics Executive
Al Noor Power Systems LLC, Sharjah, UAE""",
     step="shipping", blocked=False, owner="none", claimed="2026-05-28", done=None, prec="exact",
     quote="ETA at your harbour site is 28-05-2026"),

dict(po=7085, item="Hot-dip galvanized ladder cable trays", vendor="Sunrise Metalworks Pte Ltd", region="APAC", eq="cable_trays",
     dur=None, promised="08/06/2026", need="2026-06-12", F=5, sent="2026-05-13",
     sender="weiling.tan@sunrisemetal.sg", subject="Update on PO-7085 and PO-7104",
     body="""Hello team,

Two items from us this week.

PO-7085, ladder trays: fabrication is about 70% done and the galvanizing bath is reserved for our batch. We will finish manufacture on 29 May, then do the coating thickness checks (two days) and ship, transit is about six days so you get it in the first week of June. No concerns on this one.

PO-7104, the fire-rated tray covers, is a different story. Our mineral board supplier has not delivered, so the covers will be roughly three weeks behind the original date. I will send a separate recovery schedule for 7104 on Monday.

Regards,
Tan Wei Ling
Sales Coordinator
Sunrise Metalworks Pte Ltd | 12 Tuas Avenue 3, Singapore""",
     step="manufacture", blocked=False, owner="none", claimed=None, done="2026-05-29", prec="exact",
     quote="We will finish manufacture on 29 May"),

dict(po=7079, item="33/11 kV 20 MVA power transformer", vendor="Kessler Transformatorenwerk GmbH", region="EU", eq="transformer",
     dur=(12, 24, 5, 8), promised="27.05.2026", need="2026-06-01", F=6, sent="2026-05-13",
     sender="m.brandt@kessler-trafo.de", subject="AW: PO-7079 Trafo FAT / Versand",
     body="""Dear colleagues,

FAT for the 20 MVA unit was completed yesterday and all routine tests are passed, including the tap changer operation that caused us trouble earlier. The signed FAT report is attached.

The transformer is now being drained and prepared for transport with nitrogen filling. Heavy haulage is booked, arrival at site on 27 May 2026. Our supervisor will be present for offloading.

Mit freundlichen Grüßen
Markus Brandt
Auftragsabwicklung
Kessler Transformatorenwerk GmbH, Regensburg

> Von: NorthStar Expediting
> Gesendet: Montag, 20. April 2026
> Markus, what does the OLTC issue mean for the FAT?
>
> Von: Markus Brandt
> The tap changer supplier sent a wrong drive shaft, FAT is postponed until we receive the correct part, I cannot give you a new date yet.""",
     step="shipping", blocked=False, owner="none", claimed="2026-05-27", done=None, prec="exact",
     quote="arrival at site on 27 May 2026"),

dict(po=7082, item="Butterfly isolation valves DN600", vendor="Cascade Flow Controls Inc.", region="NA", eq="valves",
     dur=(8, 18, 4, 5), promised="Jun 17 2026", need="2026-06-26", F=0, sent="2026-05-11",
     sender="k.oduya@cascadeflow.com", subject="PO-7082",
     body="""Drawings came back approved Friday, thanks for the quick turnaround.

Valve bodies are in machining now. Manufacturing complete 6/8, then 4 days hydrotest and seat leak, then 5 days truck. Same as the schedule we sent in April.

Kemi Oduya
Cascade Flow Controls | Order Desk""",
     step="manufacture", blocked=False, owner="none", claimed=None, done="2026-06-08", prec="exact",
     quote="Manufacturing complete 6/8, then 4 days hydrotest and seat leak, then 5 days truck."),

dict(po=7022, item="Rooftop air handling units AHU-1 to AHU-4", vendor="Pennine Air Systems Ltd", region="UK", eq="hvac",
     dur=(7, 16, 3, 6), promised="01/06/2026", need="2026-06-12", F=2, sent="2026-05-14",
     sender="gareth.lowe@pennineair.co.uk", subject="PO-7022 AHUs - progress and a colour query",
     body="""Hi all,

Progress on the four rooftop AHUs is good. Casings are assembled, fans and coils are fitted on units 1 to 3 and unit 4 follows next week. We'll be finished in the shop on 22 May, run the factory tests and load for delivery on 1 June as per the PO.

One question that does not hold anything up: the spec says RAL 7035 for the casing but the roof drawing notes RAL 7040. We are painting 7035 unless you tell us otherwise by the end of next week. Either shade is in stock.

Cheers,
Gareth Lowe
Contracts Engineer
Pennine Air Systems Ltd, Halifax""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-01", done="2026-05-22", prec="exact",
     quote="We'll be finished in the shop on 22 May, run the factory tests and load for delivery on 1 June as per the PO."),

dict(po=7094, item="Perimeter security fencing, 1.2 km", vendor="Gulf Shield Fencing Co. W.L.L.", region="GCC", eq="fencing",
     dur=(5, 9, 2, 5), promised="24/05/2026", need="2026-06-15", F=3, sent="2026-05-07",
     sender="sales@gulfshield.bh", subject="PO-7094 fencing material loading",
     body="""Dear NorthStar Team,

Kindly note all fencing panels, posts and the razor wire for PO-7094 is completed and inspection done by our QA on 5th May. Material is loading in containers today, two 40ft.

Vessel sailing from Khalifa bin Salman port on 12th May and the containers reach to your site by 24/05/2026 as per forwarder schedule. BL copy we will share after sailing.

Thanks and regards
Mohammed Al-Sayed
Sales Department
Gulf Shield Fencing Co. W.L.L.
Manama, Kingdom of Bahrain""",
     step="shipping", blocked=False, owner="none", claimed="2026-05-24", done=None, prec="exact",
     quote="the containers reach to your site by 24/05/2026 as per forwarder schedule"),

dict(po=7083, item="Fire water jockey pumps", vendor="Hanseong Pump Industries Co., Ltd.", region="AP", eq="pumps",
     dur=(8, 24, 3, 8), promised="27/05/2026", need="2026-06-03", F=2, sent="2026-05-12",
     sender="jh.park@hanseongpump.co.kr", subject="RE: RE: PO-7083 jockey pump schedule",
     body="""Dear Sir,

Thank you for your mail. Jockey pumps for PO-7083 are now in performance test. Test will be finished on 19th May and then we pack in wooden case. Sea freight from Busan is 8 days.

Test curve and NPSH data will be send to you after test finish.

Best Regards,
J.H. Park
Overseas Sales Team
Hanseong Pump Industries Co., Ltd. / Changwon, Korea

---- Original message ----
From: J.H. Park
Date: 2026-04-08
Sorry for delay of drawing submission, our engineer was sick. Drawing will be sent this Friday.""",
     step="inspection", blocked=False, owner="none", claimed=None, done="2026-05-19", prec="exact",
     quote="Test will be finished on 19th May and then we pack in wooden case. Sea freight from Busan is 8 days."),

dict(po=7002, item="Black-start generator 750 kW", vendor="Prairie Diesel Works", region="USA", eq="generator",
     dur=(10, 22, 5, 9), promised="06/30/2026", need="2026-07-08", F=0, sent="2026-05-08",
     sender="lpetersen@prairiediesel.com", subject="Status: PO-7002 genset / PO-7105 enclosure",
     body="""Hello NorthStar,

Here's where things stand on your two orders with us.

PO-7002, the 750 kW black-start unit: engine and alternator are coupled on the skid and wiring is underway. We expect to finish the build June 12, load bank test right after, and we are holding a delivery date of June 30. Nothing has changed there.

PO-7105, the sound-attenuated enclosure, is running behind. The panel line had a press failure and those enclosures are about two weeks late. I know they go together on site, so I'll ask our shop to ship the generator on its own skid so you can set it first.

Thanks,
Lars Petersen
Customer Service Lead
Prairie Diesel Works, Fargo ND""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-30", done="2026-06-12", prec="exact",
     quote="we are holding a delivery date of June 30"),

dict(po=7023, item="LV switchboards MSB-01/02", vendor="Elettroquadri Bianchi S.r.l.", region="EMEA", eq="switchgear",
     dur=(9, 18, 3, 4), promised="22/05/2026", need="2026-05-29", F=1, sent="2026-05-14",
     sender="f.bianchi@elettroquadribianchi.it", subject="PO-7023 quadri MSB - spedizione",
     body="""Good morning,

I confirm you that the two switchboards MSB-01 and MSB-02 have passed the test yesterday with your inspector present, the report is signed from both parts.

The truck is coming to load on Monday 18 May and the delivery at the harbour site is fixed on 22/05/2026. Please inform us the name of the person for receive the goods.

Best regards / Cordiali saluti
Federica Bianchi
Ufficio Commerciale Estero
Elettroquadri Bianchi S.r.l. - Bergamo""",
     step="shipping", blocked=False, owner="none", claimed="2026-05-22", done=None, prec="exact",
     quote="the delivery at the harbour site is fixed on 22/05/2026"),

dict(po=7001, item="Aluminum cable tray, 24 in wide", vendor="Lone Star Tray & Strut", region="NA", eq="cable_trays",
     dur=(6, 18, 2, 5), promised="05/28/2026", need="2026-06-05", F=2, sent="2026-05-11",
     sender="betsy.ramirez@lonestartray.com", subject="PO-7001 aluminum tray - on schedule",
     body="""Hi there,

Just checking in on PO-7001. Extrusions arrived from the mill last week and the welding crew is about halfway through the straight sections. Fittings are cut.

We should wrap up production on Thursday of next week, May 21. Then a quick two-day dimensional and finish check and it goes on our own flatbed, five days to you. That keeps us on the 5/28 date in your system.

Have a great week,
Betsy Ramirez
Inside Sales | Lone Star Tray & Strut | Houston, TX""",
     step="manufacture", blocked=False, owner="none", claimed="2026-05-28", done="2026-05-21", prec="exact",
     quote="We should wrap up production on Thursday of next week, May 21."),

dict(po=7062, item="Auxiliary transformer 2.5 MVA", vendor="Kaigan Denki K.K.", region="Asia Pacific", eq="transformer",
     dur=(12, 22, 4, 10), promised="03/07/2026", need="2026-07-15", F=3, sent="2026-05-13",
     sender="h.sato@kaigandenki.co.jp", subject="[PO-7062] Notice of drawing approval and production start",
     body="""Dear NorthStar Expediting Department,

We sincerely thank you for the approval of the outline drawings for the 2.5 MVA auxiliary transformer (PO-7062), which we received on 11 May.

Based on this approval we have released the order to our Hamamatsu factory. Production is planned to be completed on 19 June 2026. After that, routine testing is about four days and ocean transport is about ten days.

We will report the progress again at the end of May. We kindly ask for your continued support.

Sincerely yours,
Hiroshi Sato
Overseas Project Section
Kaigan Denki K.K.""",
     step="manufacture", blocked=False, owner="none", claimed=None, done="2026-06-19", prec="exact",
     quote="Production is planned to be completed on 19 June 2026."),

dict(po=7074, item="Gate valves 12 in Class 300", vendor="Petra Valve Manufacturing", region="MENA", eq="valves",
     dur=(8, 18, 4, 6), promised="26/05/2026", need="2026-06-02", F=0, sent="2026-05-12",
     sender="o.haddad@petravalve.jo", subject="PO-7074 - Inspection progress",
     body="""Dear Team,

Witness inspection by the third party inspector started today for PO-7074 gate valves. Shell and seat tests on the first eight valves are accepted. The remaining valves will be tested tomorrow and the day after, so all inspection will close on 17/05/2026.

Delivery to site remains 26/05/2026 by road through Aqaba.

Kind regards,
Omar Haddad
QA/QC and Expediting
Petra Valve Manufacturing, Sahab Industrial Estate, Amman""",
     step="inspection", blocked=False, owner="none", claimed="2026-05-26", done="2026-05-17", prec="exact",
     quote="Delivery to site remains 26/05/2026 by road through Aqaba."),

dict(po=7025, item="Chilled water chillers 2 x 800 kW", vendor="Frigotherm Nederland B.V.", region="Europe", eq="hvac",
     dur=(7, 20, 3, 5), promised="11-06-2026", need="2026-06-20", F=4, sent="2026-05-08",
     sender="j.vandijk@frigotherm.nl", subject="RE: PO-7025 chillers",
     body="""Hello,

Both chillers for PO-7025 are on the assembly line with compressors installed. Refrigerant piping and the control panels are next, and the build will be done on 3 June. Factory run test is three days and transport to the harbour five days.

So we stay with 11 June for delivery.

Met vriendelijke groet,
Joost van Dijk
Projectleider
Frigotherm Nederland B.V. | Tilburg

> On 2 April, Joost van Dijk wrote:
> The compressors from our supplier are three weeks late, we are working on a recovery plan and will advise.
> > On 1 April, NorthStar Expediting wrote:
> > Please confirm compressor status.""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-11", done="2026-06-03", prec="exact",
     quote="So we stay with 11 June for delivery."),

dict(po=7050, item="Anti-climb mesh fence panels", vendor="Great Lakes Fence Supply", region="North America", eq="fencing",
     dur=(4, 8, 2, 3), promised="05/19/2026", need="2026-05-29", F=0, sent="2026-05-13",
     sender="dispatch@greatlakesfence.com", subject="PO 7050 shipped",
     body="""PO 7050 shipped this morning, 3 trucks. Delivery Tuesday 5/19. Tracking numbers below.

GLF-55120, GLF-55121, GLF-55122

Great Lakes Fence Supply - Dispatch""",
     step="shipping", blocked=False, owner="none", claimed="2026-05-19", done=None, prec="exact",
     quote="Delivery Tuesday 5/19."),

dict(po=7027, item="Emergency generator 500 kVA with ATS", vendor="Thames Gen-Power Ltd", region="UK", eq="generator",
     dur=(10, 18, 5, 8), promised="05/06/2026", need="2026-06-12", F=2, sent="2026-05-12",
     sender="priya.shah@thamesgenpower.co.uk", subject="PO-7027 500kVA set - FAT booked",
     body="""Dear NorthStar,

Good news on PO-7027. The set is fully built and the ATS panel has been through our internal checks. We have booked the FAT for 26 to 28 May in Dartford, including the four hour load bank run.

Following the FAT the set will be loaded and should arrive on site on 5 June.

Kind regards,
Priya Shah
Project Administrator, Thames Gen-Power Ltd

I'll be out of the office next Friday (22 May). For anything urgent please call the main line on 01322 555 018.""",
     step="inspection", blocked=False, owner="none", claimed="2026-06-05", done="2026-05-28", prec="exact",
     quote="We have booked the FAT for 26 to 28 May in Dartford"),

dict(po=7045, item="33 kV ring main units x 6", vendor="Southern Cross Switchgear Pty Ltd", region="APAC", eq="switchgear",
     dur=(10, 18, 3, 7), promised="15/06/2026", need="2026-06-19", F=2, sent="2026-05-14",
     sender="b.oconnell@southerncross-sg.com.au", subject="PO-7045 RMU update",
     body="""G'day team,

All six RMUs for PO-7045 are through the tank welding and gas filling. Final assembly finishes 2 June and our shipping booking holds a 15 June delivery.

Minor admin thing: our export docs person needs the final consignee address with a postcode for the certificate of origin. Can someone send that across when convenient? It won't hold the build or the booking.

Cheers,
Brendan O'Connell
Project Delivery
Southern Cross Switchgear Pty Ltd, Brisbane""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-15", done="2026-06-02", prec="exact",
     quote="Final assembly finishes 2 June and our shipping booking holds a 15 June delivery."),

dict(po=7077, item="Submersible sump pumps", vendor="Riyadh Industrial Pumps Est.", region="Middle East", eq="pumps",
     dur=(8, 20, 3, 7), promised="04/06/2026", need="2026-06-08", F=3, sent="2026-05-06",
     sender="a.qahtani@riyadhpumps.sa", subject="PO-7077 Sump Pumps Status",
     body="""Dear Valued Customer,

With reference to PO-7077, we would like to update you that the motors are wound and the pumps assembly is going on. The manufacturing will be finished on 25th May 2026, and the testing and transportation follow the plan.

We noticed one spelling mistake in the nameplate drawing (the tag number has an extra zero). We correct it in the engraving, no change in the program.

Best regards,
Abdullah Al-Qahtani
Sales Engineer
Riyadh Industrial Pumps Est., 2nd Industrial City""",
     step="manufacture", blocked=False, owner="none", claimed=None, done="2026-05-25", prec="exact",
     quote="The manufacturing will be finished on 25th May 2026"),

dict(po=7080, item="Pad-mount transformers 2000 kVA x 3", vendor="Appalachian Transformer Co.", region="NA", eq="transformer",
     dur=(12, 24, 5, 8), promised="06/02/2026", need="2026-06-10", F=0, sent="2026-05-11",
     sender="r.whitfield@appalachiantx.com", subject="Re: PO-7080 pad-mounts",
     body="""Hi,

All three pad-mounts passed routine test last week and are on the trucks as of this morning. Delivery is set for June 2.

Rob Whitfield
Appalachian Transformer Co.
Roanoke, VA

On Mon, Mar 9, 2026, Rob Whitfield wrote:
> Our core steel shipment is held up at the mill. Expect delay of 2-3 weeks to the build, I'll know more once the coils land.""",
     step="shipping", blocked=False, owner="none", claimed="2026-06-02", done=None, prec="exact",
     quote="Delivery is set for June 2."),

dict(po=7048, item="Stainless cable ladder for marine wharf", vendor="Havnekabel ApS", region="EU", eq="cable_trays",
     dur=(6, 20, 2, 6), promised="2026-05-20", need="2026-05-20", F=0, sent="2026-05-13",
     sender="mette.lund@havnekabel.dk", subject="PO-7048 delivered",
     body="""Hej,

The stainless cable ladder on PO-7048 was delivered to your laydown area this morning, 13 May. Your storeman signed the delivery note for 46 bundles, a scan is attached.

Thank you for the order.

Venlig hilsen
Mette Lund
Ordrekontor, Havnekabel ApS, Esbjerg""",
     step="delivered", blocked=False, owner="none", claimed="2026-05-13", done=None, prec="exact",
     quote="was delivered to your laydown area this morning, 13 May"),

dict(po=7003, item="Split DX units for gatehouse", vendor="Qatar Cooling Solutions W.L.L.", region="GCC", eq="hvac",
     dur=(7, 14, 3, 5), promised="11/06/2026", need="2026-06-25", F=1, sent="2026-05-11",
     sender="projects@qcs-qatar.com", subject="PO-7003 revised submittal",
     body="""Dear Sir,

As discussed, we are revising the gatehouse split unit submittal to include the condensate pump detail. Revised drawings go to you on 18 May and our consultant expects final approval by 20/05/2026.

Production slot of 14 days is already reserved with the factory, so after approval the plan is unchanged. We are confident for the June date.

Regards,
Fatima Rahman
Projects Coordinator
Qatar Cooling Solutions W.L.L.
Industrial Area Street 24, Doha""",
     step="drawing_approval", blocked=False, owner="none", claimed=None, done="2026-05-20", prec="exact",
     quote="Revised drawings go to you on 18 May and our consultant expects final approval by 20/05/2026."),
]
