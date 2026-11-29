BUCKET = "ooo_noise"

N = dict(step=None, blocked=False, owner="none", claimed=None, done=None, prec="none", vws=None, vwe=None, noise=True)

SPECS = [
dict(N, po=7075, item="Reefer plug distribution boards", vendor="Westbrook Panel Builders", region="NA", eq="switchgear",
     dur=(10, 18, 3, 4), promised="06/18/2026", need="2026-06-24", F=2, sent="2026-05-11",
     sender="karen.hollis@westbrookpanels.com", subject="Automatic reply: PO-7075 status request",
     body="""Thank you for your email. I am out of the office from May 11 through May 18 with limited access to email. For anything on active orders please contact our project desk at projects@westbrookpanels.com.

Karen Hollis""",
     quote="I am out of the office from May 11 through May 18 with limited access to email."),

dict(N, po=7047, item="Seawater cooling pumps for e-house", vendor="Fjordteknikk Pumper AS", region="EU", eq="pumps",
     dur=(8, 24, 4, 7), promised="19.06.2026", need="2026-06-26", F=3, sent="2026-05-12",
     sender="ole.strand@fjordteknikk.no", subject="Fraværsmelding: RE: PO-7047",
     body="""Hei,

Jeg er på ferie til og med 25. mai og har ikke tilgang til e-post. Henvendelser om ordre kan sendes til ordre@fjordteknikk.no.

Vennlig hilsen
Ole Strand""",
     quote="Jeg er på ferie til og med 25. mai og har ikke tilgang til e-post."),

dict(N, po=7013, item="Dry-type transformers for workshop", vendor="Elektro Sauer GmbH", region="EU", eq="transformer",
     dur=(12, 20, 4, 6), promised="30.06.2026", need="2026-07-08", F=4, sent="2026-05-13",
     sender="t.sauer@elektro-sauer.de", subject="Abwesenheitsnotiz: PO-7013 Statusabfrage",
     body="""Sehr geehrte Damen und Herren,

vielen Dank für Ihre Nachricht. Ich bin bis einschließlich 22.05.2026 nicht im Büro. Ihre E-Mail wird nicht weitergeleitet. In dringenden Fällen wenden Sie sich bitte an unsere Zentrale unter +49 711 555 2300.

Mit freundlichen Grüßen
Thomas Sauer""",
     quote="Ich bin bis einschließlich 22.05.2026 nicht im Büro."),

dict(N, po=7069, item="Gate barrier control valves", vendor="Al Rawabi Valves Trading", region="ME", eq="valves",
     dur=(8, 18, 4, 6), promised="15/06/2026", need="2026-06-20", F=2, sent="2026-05-14",
     sender="khalid@alrawabivalves.ae", subject="Out of Office: PO-7069",
     body="""As-salamu alaykum,

Shukran for your message. Ana khaarij al-maktab (I am out of the office) until Sunday 24 May for Eid holidays. Your email will be answered when I am back, insha'Allah. For urgent matters call the office.

Ma'a salama,
Khalid""",
     quote="Ana khaarij al-maktab (I am out of the office) until Sunday 24 May for Eid holidays."),

dict(N, po=7010, item="Office block VRF system", vendor="Coastal Comfort Systems", region="NA", eq="hvac",
     dur=(7, 16, 3, 6), promised="06/22/2026", need="2026-06-29", F=1, sent="2026-05-12",
     sender="noreply@coastalcomfort.com", subject="Read: PO-7010 weekly status",
     body="""Your message

To: Luis Mendez
Subject: PO-7010 weekly status
Sent: Monday, May 11, 2026 4:02 PM

was read on Tuesday, May 12, 2026 8:47 AM.""",
     quote="was read on Tuesday, May 12, 2026 8:47 AM."),

dict(N, po=7007, item="Hydraulic power pack valves", vendor="Rotterdam Valve Supply B.V.", region="Europe", eq="valves",
     dur=(8, 18, 4, 5), promised="12/06/2026", need="2026-06-19", F=2, sent="2026-05-09",
     sender="MAILER-DAEMON@mail.northstar-construct.com", subject="Undeliverable: PO-7007 expediting query",
     body="""Delivery has failed to these recipients or groups:

h.devries@rotterdamvalve.nl
The email address you entered couldn't be found. Please check the recipient's email address and try to resend the message.

Diagnostic information for administrators:
Remote server returned '550 5.1.1 RESOLVER.ADR.RecipNotFound; not found'""",
     quote="Delivery has failed to these recipients or groups:"),

dict(N, po=7084, item="Mooring winch drive transformers", vendor="Kyushu Heavy Electric Ltd", region="APAC", eq="transformer",
     dur=(12, 24, 5, 10), promised="10/07/2026", need="2026-07-20", F=3, sent="2026-05-10",
     sender="support@kyushuheavy.jp", subject="[Ticket #KHE-88213] Thanks, received - PO-7084",
     body="""Thank you for contacting Kyushu Heavy Electric customer support.

Your request has been received and logged as ticket KHE-88213. A member of our team will respond within two business days. Please keep the ticket number in the subject line of any reply.

This is an automated message, please do not reply.""",
     quote="Your request has been received and logged as ticket KHE-88213."),

dict(N, po=7051, item="Stainless security bollards and fencing", vendor="Hekwerk Vlaanderen NV", region="EU", eq="fencing",
     dur=(4, 10, 2, 4), promised="05/06/2026", need="2026-06-10", F=0, sent="2026-05-14",
     sender="e.peeters@hekwerkvlaanderen.be", subject="Afwezig: PO-7051 vraag over levering",
     body="""Beste,

Ik ben afwezig tot en met maandag 18 mei. Uw bericht wordt niet doorgestuurd. Voor dringende vragen kunt u terecht bij mijn collega Bart Claes, b.claes@hekwerkvlaanderen.be.

Met vriendelijke groeten,
Els Peeters""",
     quote="Ik ben afwezig tot en met maandag 18 mei."),

dict(N, po=7020, item="Container stack lighting generator", vendor="Pacific Rim Generators Ltd", region="Asia Pacific", eq="generator",
     dur=(10, 20, 5, 10), promised="20/06/2026", need="2026-06-30", F=2, sent="2026-05-13",
     sender="postmaster@pacificrimgen.co.nz", subject="Delivered: PO-7020 status update request",
     body="""Your message has been delivered to the following recipients:

andrew.liu@pacificrimgen.co.nz

Subject: PO-7020 status update request""",
     quote="Your message has been delivered to the following recipients:"),

dict(N, po=7042, item="Galvanised cable ladder for quay 3", vendor="Chemins de Câbles Rhône SARL", region="EU", eq="cable_trays",
     dur=(6, 20, 2, 6), promised="15/06/2026", need="2026-06-22", F=1, sent="2026-05-12",
     sender="contact@cheminscables-rhone.fr", subject="Accusé de réception - PO-7042",
     body="""Bonjour,

Nous accusons réception de votre message concernant la commande PO-7042. Notre service commercial vous répondra dans les meilleurs délais.

Ceci est un message automatique, merci de ne pas y répondre.

Chemins de Câbles Rhône SARL""",
     quote="Nous accusons réception de votre message concernant la commande PO-7042."),
]
