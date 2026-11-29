BUCKET = "openly_late"

SPECS = [
dict(po=7052, item="Medium-voltage switchgear MV-2", vendor="Ironbridge Power Equipment", region="NA", eq="switchgear",
     dur=(10, 20, 3, 5), promised="06/12/2026", need="2026-06-20", F=5, sent="2026-05-12",
     sender="c.donnelly@ironbridgepower.com", subject="PO-7052 revised delivery",
     body="""Hello,

I have to give you some bad news on PO-7052. Our vacuum breaker deliveries for the MV-2 lineup were cut by our parent company to cover a hospital job, and we will not make the June 12 ship. Our new committed delivery to your site is July 10, 2026.

I realize this hurts your energization plan. If partial delivery of the incoming sections would help, I can look into that, but the full lineup will be July 10.

Sincerely,
Colleen Donnelly
Senior Project Manager
Ironbridge Power Equipment, Pittsburgh PA""",
     step="manufacture", blocked=False, owner="none", claimed="2026-07-10", done=None, prec="exact",
     quote="Our new committed delivery to your site is July 10, 2026."),

dict(po=7039, item="Ballast transfer pumps", vendor="Bombas Ibéricas S.A.", region="EU", eq="pumps",
     dur=(8, 26, 4, 7), promised="15/06/2026", need="2026-06-24", F=3, sent="2026-05-11",
     sender="javier.ortega@bombasibericas.es", subject="PO-7039 - nueva fecha de entrega / new delivery date",
     body="""Dear NorthStar team,

I regret to inform you that the ballast pumps for PO-7039 will be late. The production of the pump shafts needed to be repeated because the material certificate of the bar stock was not conform, and we only knew this last week.

The new delivery date at your site is 3 July 2026. We have already started the new shafts and this date includes the test and the transport.

We apologise for the inconvenience.

Un saludo,
Javier Ortega
Jefe de Proyectos
Bombas Ibéricas S.A., Zaragoza""",
     step="manufacture", blocked=False, owner="none", claimed="2026-07-03", done=None, prec="exact",
     quote="The new delivery date at your site is 3 July 2026."),

dict(po=7015, item="Prime power gensets 2 x 2 MW", vendor="Emirates Heavy Gen FZE", region="ME", eq="generator",
     dur=(10, 24, 5, 10), promised="04/06/2026", need="2026-06-12", F=4, sent="2026-05-10",
     sender="s.khan@emiratesheavygen.ae", subject="PO-7015: delivery moves to 20 June",
     body="""Dear all,

Please note that PO-7015 delivery moves to 20 June 2026. During the first FAT run the governor on genset no. 2 was hunting at 75% load and we have decided to replace the controller rather than tune it on site.

The replacement controller is in our store, so the retest is a formality. But with the retest, packing and the sea leg, 20/06/2026 is the earliest realistic arrival and that is the date I am giving you.

Regards,
Sameer Khan
Head of Project Execution
Emirates Heavy Gen FZE, Jebel Ali Free Zone""",
     step="inspection", blocked=False, owner="none", claimed="2026-06-20", done=None, prec="exact",
     quote="Please note that PO-7015 delivery moves to 20 June 2026."),

dict(po=7049, item="Process cooling AHUs", vendor="Guangzhou Huatai Air Equipment Co.", region="APAC", eq="hvac",
     dur=(7, 18, 3, 12), promised="2026-06-08", need="2026-06-15", F=2, sent="2026-05-13",
     sender="lily.chen@huatai-air.cn", subject="PO-7049 schedule change notice",
     body="""Dear Customer,

Sorry to bring this news. For PO-7049, our factory was closed four days by local power rationing and the AHU production schedule is pushed. The production will now finish 10/06/2026.

After test and sea shipment, the new arrival date to your site is 26 June 2026. We know your ERP shows 8 June, please update to the new date.

We will try our best to recover some days but please plan with 26 June.

Best regards
Lily Chen
International Business Dept.
Guangzhou Huatai Air Equipment Co., Ltd.""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-26", done="2026-06-10", prec="exact",
     quote="the new arrival date to your site is 26 June 2026"),

dict(po=7011, item="Check valves 8 in", vendor="Bayou Valve & Fitting LLC", region="USA", eq="valves",
     dur=(8, 16, 4, 4), promised="06/05/2026", need="2026-06-19", F=0, sent="2026-05-14",
     sender="orders@bayouvalve.com", subject="7011 ship date change",
     body="""PO 7011 ship date pushed to 6/22, delivery 6/26. Castings came in porous, recast in progress.

Sorry for the trouble.
Trey Boudreaux, Bayou Valve""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-26", done=None, prec="exact",
     quote="PO 7011 ship date pushed to 6/22, delivery 6/26."),

dict(po=7033, item="Grounding transformer", vendor="Transformadores Lusitânia, Lda.", region="Europe", eq="transformer",
     dur=(12, 26, 5, 8), promised="05/06/2026", need="2026-06-18", F=3, sent="2026-05-12",
     sender="ana.ferreira@lusitania-trafo.pt", subject="PO-7033 - production stopped, new plan",
     body="""Dear Sirs,

Our main winding machine broke down on 4 May and the spare spindle comes from Italy. Until it is repaired the winding of your grounding transformer is stopped, so I must inform a new schedule.

The supplier confirms the repair for next week. With this, the active part will be finished on 12/06/2026, then 5 days for tests and 8 days transport. The new delivery is 25/06/2026.

We are very sorry for this situation.

Com os melhores cumprimentos,
Ana Ferreira
Gestora de Encomendas
Transformadores Lusitânia, Lda., Porto""",
     step="manufacture", blocked=True, owner="vendor", claimed="2026-06-25", done="2026-06-12", prec="exact",
     quote="the active part will be finished on 12/06/2026, then 5 days for tests and 8 days transport. The new delivery is 25/06/2026."),

dict(po=7017, item="Vehicle barrier fencing", vendor="Keystone Perimeter Products", region="NA", eq="fencing",
     dur=(4, 12, 2, 4), promised="05/26/2026", need="2026-05-29", F=2, sent="2026-05-08",
     sender="m.zielinski@keystoneperimeter.com", subject="PO-7017 - we're going to miss 5/26",
     body="""Hi folks,

Being upfront with you: we are going to miss the May 26 delivery on PO-7017. Our crash-rated post supplier failed their own weld inspection and we had to re-order. Revised delivery to the harbor terminal is June 9.

I'll send weekly updates until it ships.

Mark Zielinski
Keystone Perimeter Products
Allentown, PA | (610) 555-0133""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-09", done=None, prec="exact",
     quote="Revised delivery to the harbor terminal is June 9."),

dict(po=7095, item="Cable trays for substation", vendor="Oman Steel Fabrication LLC", region="GCC", eq="cable_trays",
     dur=(6, 20, 2, 6), promised="12/06/2026", need="2026-06-14", F=5, sent="2026-05-07",
     sender="hilal.balushi@omansteelfab.om", subject="Delay notification - PO-7095",
     body="""Dear Sir,

This is to notify a delay for the substation cable trays, PO-7095. The galvanizing plant in Sohar has a big backlog after a breakdown, and our trays are waiting in queue.

Our revised delivery date is 28th June 2026. We have asked the galvanizer for priority and will inform if any improvement.

Yours faithfully,
Hilal Al Balushi
Production Planning
Oman Steel Fabrication LLC, Rusayl""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-28", done=None, prec="exact",
     quote="Our revised delivery date is 28th June 2026."),

dict(po=7066, item="GIS bay extension", vendor="Mahindra-Rao Switchgear Pvt Ltd", region="APAC", eq="switchgear",
     dur=(14, 30, 6, 12), promised="17/07/2026", need="2026-07-31", F=6, sent="2026-05-11",
     sender="vikram.rao@mrswitchgear.in", subject="PO-7066 GIS - Revised Delivery Schedule",
     body="""Respected Sir/Madam,

This is regarding the GIS bay extension under PO-7066. Due to a change in the SF6 enclosure design requested by our principal in Germany, the manufacturing will take additional weeks. We have revised the delivery date to 14-08-2026, which is about four weeks later than the current date in your system.

Kindly do the needful to update your schedule. We will send the revised manufacturing programme by this Friday.

Thanks and regards,
Vikram Rao
Deputy Manager - Projects
Mahindra-Rao Switchgear Pvt Ltd, Vadodara""",
     step="manufacture", blocked=False, owner="none", claimed="2026-08-14", done=None, prec="exact",
     quote="We have revised the delivery date to 14-08-2026"),

dict(po=7070, item="Harbour crane backup generator", vendor="Moravian Engines s.r.o.", region="EU", eq="generator",
     dur=(10, 20, 5, 10), promised="12/06/2026", need="2026-06-22", F=0, sent="2026-05-13",
     sender="t.novak@moravianengines.cz", subject="PO-7070 - FAT moved, delivery 30.6.",
     body="""Dear colleagues,

I need to inform you that we postponed the FAT of the crane backup generator. Our test bench is occupied by a warranty case and we cannot release it before end of May.

So the delivery of PO-7070 will be on 30.06.2026 and not in mid June. I am sorry for this.

With best regards,
Tomáš Novák
Sales Manager
Moravian Engines s.r.o., Olomouc""",
     step="inspection", blocked=False, owner="none", claimed="2026-06-30", done=None, prec="exact",
     quote="So the delivery of PO-7070 will be on 30.06.2026 and not in mid June."),

dict(po=7043, item="Stormwater lift station pumps", vendor="Columbia Basin Pump Co.", region="North America", eq="pumps",
     dur=(8, 28, 4, 6), promised="Jun 30 2026", need="2026-07-06", F=4, sent="2026-05-12",
     sender="j.harlan@columbiabasinpump.com", subject="PO-7043 new date",
     body="""Hi NorthStar team,

PO-7043 update. The large stormwater pumps need a bigger motor frame than we quoted, so the motors had to be re-ordered and the build is running behind. Our best committed date for delivery is now July 17, 2026, about two and a half weeks after the date you have.

If you'd like we can set up a call with our engineering lead to walk through it.

Regards,
Jenna Harlan
Columbia Basin Pump Co. | Spokane, WA""",
     step="manufacture", blocked=False, owner="none", claimed="2026-07-17", done=None, prec="exact",
     quote="Our best committed date for delivery is now July 17, 2026"),

dict(po=7060, item="Pressure relief valves", vendor="Thai Precision Valve Co., Ltd.", region="AP", eq="valves",
     dur=(8, 18, 4, 5), promised="06/06/2026", need="2026-06-10", F=1, sent="2026-05-14",
     sender="somchai.p@thaiprecisionvalve.co.th", subject="PO-7060 relief valve - late delivery",
     body="""Dear Khun,

For PO-7060 the relief valves will arrive late to you. The spring supplier gave us the wrong set pressure range and we wait the new springs.

New delivery date is 18/06/2026. Please accept our apology.

Best regards,
Somchai Phongsri
Export Sales
Thai Precision Valve Co., Ltd., Samut Prakan""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-18", done=None, prec="exact",
     quote="New delivery date is 18/06/2026."),

dict(po=7089, item="Server room CRAC units", vendor="Caledonian Climate Ltd", region="UK", eq="hvac",
     dur=(7, 16, 3, 6), promised="01/06/2026", need="2026-06-08", F=3, sent="2026-05-11",
     sender="fiona.mackay@caledonianclimate.co.uk", subject="PO-7089 CRAC units - slipping to 19 June",
     body="""Hi,

Sorry, this one is going to slip. The EC fans for the CRAC units on PO-7089 are stuck with the fan maker, who has quoted us 11 June to dispatch. Once those land we need about a week to finish and test.

Realistically the units reach you on 19 June. I've told our MD and we are looking for fans from another source, but please plan around the 19th.

Best wishes,
Fiona Mackay
Operations Coordinator
Caledonian Climate Ltd, Livingston""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-19", done=None, prec="exact",
     quote="Realistically the units reach you on 19 June."),

dict(po=7099, item="Shore power transformer 10 MVA", vendor="Levant Electric Industries SAL", region="MENA", eq="transformer",
     dur=(12, 28, 5, 10), promised="15/07/2026", need="2026-07-20", F=5, sent="2026-05-09",
     sender="g.khoury@levantelectric.com.lb", subject="PO-7099 – revised delivery 05/08/2026",
     body="""Dear Expediting Team,

We have reviewed the production plan for the 10 MVA shore power transformer. Because of the late arrival of the copper conductor, we are not able to keep the July date.

Our revised and committed delivery is 05/08/2026 to your site. We will share the weekly progress photos from now on.

Best regards,
Georges Khoury
Project Manager, Levant Electric Industries SAL, Beirut""",
     step="manufacture", blocked=False, owner="none", claimed="2026-08-05", done=None, prec="exact",
     quote="Our revised and committed delivery is 05/08/2026 to your site."),

dict(po=7067, item="Wire mesh cable basket", vendor="Mesa Wire Products", region="NA", eq="cable_trays",
     dur=None, promised="06/10/2026", need="2026-06-15", F=3, sent="2026-05-13",
     sender="tony.vasquez@mesawire.com", subject="RE: PO-7067 status?",
     body="""Hey,

Thanks for the nudge. I'll be straight with you, the basket tray for PO-7067 is behind. We lost two welders and the robot cell has been down. New delivery date is June 24.

I'll call you Friday with an update.

Tony Vasquez
Mesa Wire Products, Phoenix""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-24", done=None, prec="exact",
     quote="New delivery date is June 24."),

dict(po=7092, item="Port security fence and gates", vendor="Kiwi Boundary Systems Ltd", region="Asia Pacific", eq="fencing",
     dur=(5, 12, 2, 10), promised="30/05/2026", need="2026-06-05", F=2, sent="2026-05-12",
     sender="aroha.ngata@kiwiboundary.co.nz", subject="PO-7092 gates - late",
     body="""Kia ora,

The sliding gates on PO-7092 need a design change on the drive rail, and the fence and gates ship together, so the whole delivery moves out. The new date is 12 June 2026, landed at your site.

Happy to talk it through.

Ngā mihi,
Aroha Ngata
Customer Success, Kiwi Boundary Systems Ltd, Tauranga""",
     step="manufacture", blocked=False, owner="none", claimed="2026-06-12", done=None, prec="exact",
     quote="The new date is 12 June 2026, landed at your site."),
]
