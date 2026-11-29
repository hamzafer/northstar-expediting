BUCKET = "hidden_step_slip"

SPECS = [
dict(po=7058, item="Generator breaker switchgear", vendor="Summit Electric Assemblies", region="NA", eq="switchgear",
     dur=(10, 20, 3, 5), promised="06/15/2026", need="2026-06-17", F=2, sent="2026-05-12",
     sender="paul.greer@summitelectric.com", subject="PO-7058 - still targeting 6/15",
     body="""Hi team,

Hope all is well over there. Just a friendly reminder that we are still waiting on your engineering group's comments on the Rev B GA and single-line drawings we sent April 20 for PO-7058. Once those come back we can release the enclosure steel to fabrication.

On our side everything is staged and we are still targeting the 6/15 ship date in your system.

Thanks!
Paul Greer
Application Engineer
Summit Electric Assemblies, Charlotte NC""",
     step="drawing_approval", blocked=True, owner="northstar_internal", claimed=None, done=None, prec="none",
     quote="we are still waiting on your engineering group's comments on the Rev B GA and single-line drawings we sent April 20"),

dict(po=7030, item="Cooling water booster pumps", vendor="Pompes Vallée S.A.S.", region="EU", eq="pumps",
     dur=(8, 24, 4, 6), promised="10/06/2026", need="2026-06-12", F=2, sent="2026-05-11",
     sender="c.moreau@pompesvallee.fr", subject="PO-7030 avancement",
     body="""Hello,

Good progress this month on PO-7030: the motors are here, the baseplates are painted and the mechanical seals are in stock.

The impeller castings are still at the foundry in Lyon. They confirm shipment to us on 29 May, and the assembly will take about ten days after the castings arrive, so assembly is finished on 8 June. We are then ready for the performance test.

Bien cordialement,
Camille Moreau
Chargée d'affaires
Pompes Vallée S.A.S., Saint-Étienne""",
     step="manufacture", blocked=True, owner="vendor_sub_supplier", claimed=None, done="2026-06-08", prec="exact",
     quote="so assembly is finished on 8 June"),

dict(po=7021, item="Diesel generator sets for reefer yard", vendor="Bahrain Power Machinery W.L.L.", region="ME", eq="generator",
     dur=(10, 20, 5, 10), promised="05/06/2026", need="2026-06-14", F=3, sent="2026-05-10",
     sender="n.alansari@bpm-bahrain.com", subject="PO-7021 - FAT witness date",
     body="""Dear Team,

The reefer yard gensets are fully assembled and pre-tested internally, all good. We are only waiting the FAT witness.

Your third party inspection agency informed us that their engineer is now available on 8th to 10th June instead of the slot we had in May. We accepted the new slot and the FAT will close on 10/06/2026. Everything is ready from our side.

Best regards,
Nasser Al-Ansari
Project Engineer
Bahrain Power Machinery W.L.L., Sitra""",
     step="inspection", blocked=True, owner="third_party_inspector", claimed=None, done="2026-06-10", prec="exact",
     quote="the FAT will close on 10/06/2026"),

dict(po=7088, item="Step-up transformer 40 MVA", vendor="Zhejiang Liyuan Transformer Co., Ltd.", region="APAC", eq="transformer",
     dur=(12, 26, 5, 9), promised="01/06/2026", need="2026-06-08", F=3, sent="2026-05-13",
     sender="zhao.min@liyuantrafo.com", subject="PO-7088 test status - on track",
     body="""Dear Sir,

PO-7088 is on track. Most routine tests on the 40 MVA unit passed this week: ratio, winding resistance, impedance and losses are all inside guarantee.

Partial discharge on the HV winding measured a little above the limit, so we are doing a re-drying and re-impregnation of the active part. The retest will be completed on 05/06/2026, then we ship.

Thank you for your understanding.

Zhao Min
Project Manager, Export Division
Zhejiang Liyuan Transformer Co., Ltd., Shaoxing""",
     step="inspection", blocked=True, owner="vendor", claimed=None, done="2026-06-05", prec="exact",
     quote="The retest will be completed on 05/06/2026, then we ship."),

dict(po=7035, item="Motor operated valves", vendor="Delta Actuation & Valve", region="NA", eq="valves",
     dur=(8, 18, 4, 5), promised="05/16/2026", need="2026-05-18", F=0, sent="2026-05-14",
     sender="s.whitaker@deltaactuation.com", subject="PO-7035 shipment",
     body="""Hi,

Quick note on PO-7035. The valves left our Monterrey assembly shop on time. At the border the truck was pulled for a CBP document exam and the broker is answering a question about the actuator country of origin. Customs has not given us a release time.

Everything else on this order is on schedule and the paperwork is in good order, so we expect it to clear.

Sam Whitaker
Logistics, Delta Actuation & Valve, San Antonio""",
     step="shipping", blocked=True, owner="external_customs", claimed=None, done=None, prec="none",
     quote="At the border the truck was pulled for a CBP document exam"),

dict(po=7061, item="Heavy-duty cable ladder", vendor="Staalwerk Brabant B.V.", region="EU", eq="cable_trays",
     dur=(6, 20, 2, 6), promised="12/06/2026", need="2026-06-15", F=1, sent="2026-05-13",
     sender="r.dekker@staalwerkbrabant.nl", subject="PO-7061 layout approval",
     body="""Dear NorthStar,

All is fine on our side for PO-7061. We submitted the routing layout and support spacing for approval and the material is reserved in our warehouse.

As soon as your site team signs the layout we will start cutting. Until we have that signature, the production cannot begin.

Met vriendelijke groeten,
Ruud Dekker
Werkvoorbereiding
Staalwerk Brabant B.V., Eindhoven""",
     step="drawing_approval", blocked=True, owner="northstar_internal", claimed=None, done=None, prec="none",
     quote="As soon as your site team signs the layout we will start cutting."),

dict(po=7032, item="Desalination feed pumps", vendor="Saudi Fluid Engineering Co.", region="Middle East", eq="pumps",
     dur=(8, 28, 4, 6), promised="04/06/2026", need="2026-06-10", F=4, sent="2026-05-09",
     sender="k.alharbi@saudifluid.com.sa", subject="PO-7032 production report",
     body="""Dear Sir,

Weekly production report for the desalination feed pumps:

- Casings: machined
- Rotors: balanced
- Mechanical seals: our seal supplier in Germany confirms they arrive to us on 2nd June
- Final assembly: completed 06/06/2026 after the seals arrive

The program after assembly is as per contract.

Best regards,
Khalid Al-Harbi
Planning Engineer
Saudi Fluid Engineering Co., Dammam""",
     step="manufacture", blocked=True, owner="vendor_sub_supplier", claimed=None, done="2026-06-06", prec="exact",
     quote="Final assembly: completed 06/06/2026 after the seals arrive"),

dict(po=7014, item="Container terminal substation switchgear", vendor="Vina Electric Equipment JSC", region="APAC", eq="switchgear",
     dur=(10, 18, 3, 10), promised="25/05/2026", need="2026-05-27", F=1, sent="2026-05-14",
     sender="nguyen.thao@vinaelectric.vn", subject="PO-7014 export clearance",
     body="""Dear valued partner,

PO-7014 switchgear is packed and at Hai Phong port. Export customs ask additional HS code clarification for the protection relays, our agent is handling. We expect release on 20 May and the vessel takes 10 days, so arrival at your site is 30/05/2026.

Thank you for your patience.

Best regards,
Nguyen Thi Thao
Export Department
Vina Electric Equipment JSC, Hanoi""",
     step="shipping", blocked=True, owner="external_customs", claimed="2026-05-30", done=None, prec="exact",
     quote="so arrival at your site is 30/05/2026"),

dict(po=7064, item="Admin building standby generator", vendor="Blue Ridge Power Systems", region="NA", eq="generator",
     dur=(10, 22, 5, 8), promised="06/01/2026", need="2026-06-05", F=2, sent="2026-05-12",
     sender="hank.miller@blueridgepower.com", subject="PO-7064 load bank test",
     body="""Morning,

The admin building genset is built and ready. The engineer of record's inspector had to move our witnessed load bank test, the new booking is June 1 and 2. That's the first slot their office could give us.

We'll ship as soon as the inspector signs off.

Hank Miller
Blue Ridge Power Systems
Asheville, NC""",
     step="inspection", blocked=True, owner="third_party_inspector", claimed=None, done="2026-06-02", prec="exact",
     quote="the new booking is June 1 and 2"),

dict(po=7004, item="Ventilation fans for terminal building", vendor="Lüftungstechnik Rhein GmbH", region="EU", eq="hvac",
     dur=(7, 16, 3, 6), promised="08.06.2026", need="2026-06-12", F=2, sent="2026-05-11",
     sender="s.weber@lueftung-rhein.de", subject="PO-7004 offene Punkte",
     body="""Dear Mr. or Ms.,

Thank you for the nice cooperation so far. For PO-7004 we have one open point: we still need the confirmed duct connection dimensions from your MEP lead. Our design department can only finalize the fan housings with this information, and the drawings stay open until then.

When we receive the dimensions, we will send the final drawings within one day.

Freundliche Grüße
Sabine Weber
Technischer Vertrieb
Lüftungstechnik Rhein GmbH, Köln""",
     step="drawing_approval", blocked=True, owner="northstar_internal", claimed=None, done=None, prec="none",
     quote="we still need the confirmed duct connection dimensions from your MEP lead"),

dict(po=7057, item="Ball valves for fuel line", vendor="Penang Valve Industries Sdn Bhd", region="Asia Pacific", eq="valves",
     dur=(8, 18, 4, 5), promised="12/06/2026", need="2026-06-15", F=3, sent="2026-05-12",
     sender="ravi.krishnan@penangvalve.com.my", subject="PO-7057 forged body status",
     body="""Hi,

Update for PO-7057. Our forging house had to repeat the heat treatment on the valve bodies because the hardness check was not uniform. The bodies come back to us next week.

Machining and assembly then follow, and we finish manufacturing on 12/06/2026. Trim and seats are ready in our stores.

Thanks,
Ravi Krishnan
Sales and Service, Penang Valve Industries Sdn Bhd, Bayan Lepas""",
     step="manufacture", blocked=True, owner="vendor_sub_supplier", claimed=None, done="2026-06-12", prec="exact",
     quote="we finish manufacturing on 12/06/2026"),

dict(po=7087, item="11 kV switchgear for berth 4", vendor="Kuwait Electrical Panels Co.", region="ME", eq="switchgear",
     dur=(10, 20, 3, 6), promised="30/05/2026", need="2026-06-04", F=2, sent="2026-05-08",
     sender="y.alenezi@kepco-kw.com", subject="PO-7087 inspection call",
     body="""Dear Sir,

We have raised the inspection call for berth 4 switchgear. The client's appointed inspector has replied that the earliest availability is 1st June, and the witness test will take three days, finishing on 03/06/2026.

The panels are tested internally and fully ready, we will dispatch on the same day the inspection release note is issued.

Regards,
Yousef Al-Enezi
QC Engineer
Kuwait Electrical Panels Co., Shuwaikh""",
     step="inspection", blocked=True, owner="third_party_inspector", claimed=None, done="2026-06-03", prec="exact",
     quote="finishing on 03/06/2026"),

dict(po=7046, item="Earthing transformers x 2", vendor="Elektrometal Polska Sp. z o.o.", region="EU", eq="transformer",
     dur=(12, 24, 5, 8), promised="05.06.2026", need="2026-06-09", F=1, sent="2026-05-14",
     sender="k.nowak@elektrometal.pl", subject="PO-7046 test results",
     body="""Dear Sirs,

On unit 1 of PO-7046 the applied voltage test was not successful, a flashover on one bushing. We replace the bushing and repeat the full test sequence, the retest will be ready on 04/06/2026 and finished one day later. Unit 2 passed all tests.

Both units will travel together.

Z poważaniem,
Krzysztof Nowak
Kierownik Projektu
Elektrometal Polska Sp. z o.o., Bydgoszcz""",
     step="inspection", blocked=True, owner="vendor", claimed=None, done="2026-06-05", prec="exact",
     quote="the retest will be ready on 04/06/2026 and finished one day later"),

dict(po=7063, item="Fiberglass cable tray for wharf", vendor="Gulf Coast Composites", region="USA", eq="cable_trays",
     dur=(6, 22, 2, 5), promised="06/08/2026", need="2026-06-12", F=2, sent="2026-05-13",
     sender="d.lafleur@gulfcoastcomposites.com", subject="PO-7063 production update",
     body="""Hello NorthStar,

Your FRP tray on PO-7063 is in our schedule. Our resin supplier put us on allocation this spring, and the vinyl ester batch for your order lands here May 26. Pultrusion and fitting work will be complete by June 9.

Other than the resin, we're in good shape.

Denise LaFleur
Gulf Coast Composites, Lake Charles LA""",
     step="manufacture", blocked=True, owner="vendor_sub_supplier", claimed=None, done="2026-06-09", prec="exact",
     quote="Pultrusion and fitting work will be complete by June 9."),

dict(po=7059, item="Diesel-driven fire pumps", vendor="Queensland Fire Pump Pty Ltd", region="APAC", eq="pumps",
     dur=(8, 24, 4, 8), promised="03/06/2026", need="2026-06-08", F=2, sent="2026-05-11",
     sender="s.whitlam@qldfirepump.com.au", subject="PO-7059 witness test",
     body="""Hi all,

The fire pump sets for PO-7059 are skid mounted and run in. The insurer's witness engineer has rebooked our acceptance test, they can now attend from 2 June and the test wraps up on 5 June.

Nothing else outstanding from us, packing crates are built.

Regards,
Steve Whitlam
Projects, Queensland Fire Pump Pty Ltd, Toowoomba""",
     step="inspection", blocked=True, owner="third_party_inspector", claimed=None, done="2026-06-05", prec="exact",
     quote="they can now attend from 2 June and the test wraps up on 5 June"),

dict(po=7024, item="Generator for e-house", vendor="Generatori Adriatica S.p.A.", region="EMEA", eq="generator",
     dur=(10, 20, 5, 10), promised="20/06/2026", need="2026-06-25", F=2, sent="2026-05-12",
     sender="l.russo@generatoriadriatica.it", subject="PO-7024 - SLD comments",
     body="""Dear Sirs,

We remain at disposal for PO-7024. We wait your comments on the single line diagram and control philosophy since 22 April. Without these comments our engineering is in stand-by and we cannot release the order of the alternator.

Please let us know when we can expect them.

Distinti saluti,
Luca Russo
Project Engineer
Generatori Adriatica S.p.A., Ancona""",
     step="drawing_approval", blocked=True, owner="northstar_internal", claimed=None, done=None, prec="none",
     quote="We wait your comments on the single line diagram and control philosophy since 22 April."),

dict(po=7093, item="Seawater butterfly valves", vendor="Emirates Valve Works LLC", region="MENA", eq="valves",
     dur=(8, 18, 4, 6), promised="17/05/2026", need="2026-05-19", F=1, sent="2026-05-13",
     sender="ops@emiratesvalveworks.ae", subject="PO-7093 shipment at port",
     body="""Dear Sir,

The seawater butterfly valves for PO-7093 arrived at the destination port on time. The container is now selected for customs inspection and our clearing agent is waiting for the inspection appointment, customs did not give a date yet.

All the documents are complete.

Thanks & Regards,
Imran Siddiqui
Operations, Emirates Valve Works LLC, Ajman""",
     step="shipping", blocked=True, owner="external_customs", claimed=None, done=None, prec="none",
     quote="The container is now selected for customs inspection"),

dict(po=7041, item="Makeup air units", vendor="Northwind Mechanical Products", region="NA", eq="hvac",
     dur=(7, 18, 3, 6), promised="06/05/2026", need="2026-06-10", F=1, sent="2026-05-14",
     sender="grace.kim@northwindmech.com", subject="PO-7041 MAU status",
     body="""Hi there,

The makeup air units for PO-7041 are coming along. During our in-house leak test two of the hot water coils lost pressure, so we're rebuilding those coils in our shop. The units will be finished on June 5 after the rebuild.

The cabinets and controls are complete.

Grace Kim
Project Coordinator, Northwind Mechanical Products, Minneapolis MN""",
     step="manufacture", blocked=True, owner="vendor", claimed=None, done="2026-06-05", prec="exact",
     quote="The units will be finished on June 5 after the rebuild."),

dict(po=7037, item="Unit substation transformers", vendor="Daehan Power Transformer Co.", region="AP", eq="transformer",
     dur=(12, 24, 5, 8), promised="26/06/2026", need="2026-06-30", F=1, sent="2026-05-13",
     sender="sm.lee@daehanpower.kr", subject="PO-7037 drawing approval",
     body="""Dear Sir,

Thank you for your continued interest. For PO-7037 we resubmitted the outline drawing Rev.2 on 28 April. Until now we did not receive the approval or comments from NorthStar side, so the core cutting is on hold.

Kindly check with your engineering team.

Best Regards,
S.M. Lee
Sales Engineer
Daehan Power Transformer Co., Cheongju""",
     step="drawing_approval", blocked=True, owner="northstar_internal", claimed=None, done=None, prec="none",
     quote="Until now we did not receive the approval or comments from NorthStar side, so the core cutting is on hold."),

dict(po=7068, item="Harbour perimeter palisade fencing", vendor="Securifence Ireland Ltd", region="EU", eq="fencing",
     dur=(4, 10, 2, 4), promised="30/05/2026", need="2026-06-03", F=1, sent="2026-05-12",
     sender="ciaran.walsh@securifence.ie", subject="PO-7068 palisade - coating",
     body="""Hi lads,

Palisade pales and rails for PO-7068 are all fabricated. They're now at our powder coater in Athlone who had a burner fault last week. They've given us 1 June to have everything coated and back here.

From there it's the usual checks and the boat over.

Ciarán Walsh
Securifence Ireland Ltd, Mullingar""",
     step="manufacture", blocked=True, owner="vendor_sub_supplier", claimed=None, done="2026-06-01", prec="exact",
     quote="They've given us 1 June to have everything coated and back here."),

dict(po=7072, item="Cable trays for crane rails", vendor="Doha Metal Industries", region="ME", eq="cable_trays",
     dur=None, promised="27/05/2026", need="2026-05-30", F=2, sent="2026-05-10",
     sender="h.ibrahim@dohametal.qa", subject="PO-7072 inspection",
     body="""Dear NorthStar,

Crane rail trays are galvanized and stacked. The coating thickness inspection by the TPI is now fixed on 28/05/2026, as the inspector was busy with another project in our yard.

We dispatch after the release.

Regards,
Hassan Ibrahim
Doha Metal Industries, Mesaieed""",
     step="inspection", blocked=True, owner="third_party_inspector", claimed=None, done="2026-05-28", prec="exact",
     quote="The coating thickness inspection by the TPI is now fixed on 28/05/2026"),

dict(po=7081, item="Lighting transformers", vendor="Heartland Magnetics", region="NA", eq="transformer",
     dur=(12, 20, 4, 6), promised="05/18/2026", need="2026-05-20", F=0, sent="2026-05-14",
     sender="jen.ortiz@heartlandmagnetics.com", subject="PO-7081 transit",
     body="""Hi,

Your lighting transformers on PO-7081 are on the truck from our Reynosa plant. The load is sitting at the Laredo crossing on a customs hold, and our broker can't say when it'll be released.

We'll keep you posted.

Jen Ortiz
Heartland Magnetics, Wichita KS""",
     step="shipping", blocked=True, owner="external_customs", claimed=None, done=None, prec="none",
     quote="The load is sitting at the Laredo crossing on a customs hold"),
]
