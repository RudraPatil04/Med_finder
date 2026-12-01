# Med Finder — design brief and content rules

## Product
Med Finder is an Indian medicine price-comparison site (Flask web app, desktop-first, must work on mobile).
A person types the brand on their strip (e.g. "Dolo 650"). The site shows other brands with the SAME recorded
active ingredients, strength, dosage form and release type, priced per tablet, with the date each price was checked.
Other pages: prescription scanner (upload a photo, confirm each matched medicine), condition guide (30 common
conditions), and an "Ask" assistant that answers from catalog data.

Audience: Indian patients and families buying medicines at a chemist or online, plus a university professor
evaluating the project. Must feel like a trustworthy, modern pharmacy / health product, NOT an AI startup page.

## Jobs to be done
1. Find a cheaper brand with the same composition, and see exactly how much cheaper per tablet.
2. Trust the price: see where it came from and when it was checked.
3. Scan a prescription and check each medicine.

## Hard content rules (never break)
- Never say products are interchangeable. Always: "Same recorded ingredients and strength. Ask your doctor or pharmacist before switching."
- Verified savings ("Save 48%") only when both prices were checked recently; show the check date.
- Estimated savings (Jan Aushadhi government list price, or old catalog prices) are labelled "Est." and styled
  differently from verified savings (e.g. dashed outline, amber), never merged with verified ones.
- No ratings, reviews, testimonials, "trusted by 10,000 users", confidence scores, fake counts, or "popular this week".
- No developer wording (no "database", "SQLite", "OCR backend", "API").
- Prices in rupees with the ₹ sign, per-tablet price shown alongside pack price.

## Real example data (use this, do not invent other numbers)
Searched: Dolo 650 Tablet — Paracetamol 650 mg, tablet, 15 tablets, ₹25.18 (₹1.68 per tablet), PharmEasy price checked 16 Nov 2026, no prescription needed.
Cheaper, same composition:
- Reximol 650 — 10 tablets, ₹8.70, ₹0.87/tablet, checked 16 Nov 2026, Save 48%
- Nofemol 650 — 10 tablets, ₹12.41, ₹1.24/tablet, checked 31 Oct 2026, Save 26%
- Pyracron 650 — 10 tablets, ₹14.40, ₹1.44/tablet, checked 16 Nov 2026, Save 14%
- Paracetamol Tablets IP 650 (Jan Aushadhi government list price) — 15 tablets, ₹15.47, ₹1.03/tablet, Est. 39% less
Other searchable examples: Pan 40 (Pantoprazole 40 mg, 15 tablets, ₹146.53, prescription needed), Augmentin 625 Duo
(Amoxycillin 500 mg + Clavulanic acid 125 mg, 10 tablets, ₹195).
Only Dolo 650 has a real product photo: https://onemg.gumlet.io/a_ignore,w_380,h_380,c_fit,q_auto,f_auto/ko6rsu9xwrdb7hrmmszr.jpg
Other products have no photo: design an honest no-photo state (e.g. a typographic pack tile with name + strength), never a fake photo.

## Navigation
Search · Scan prescription · Conditions · Ask

## Visual direction (open for exploration, but these are banned)
Banned: gradient text or highlighting one word in a headline, glassmorphism / frosted cards, blurred gradient blobs,
teal-to-blue gradient buttons, ALL-CAPS eyebrow labels above every heading, "Powered by AI" pills, 6-tile feature grids,
emoji icons, identical rounded cards with soft grey shadows everywhere, cream background with terracotta accent,
black background with neon accent, the Inter/Poppins pairing.
Wanted: modern, confident, advanced-feeling product UI (think a well-made health app or a serious retail pharmacy),
real hierarchy, the per-tablet price comparison as the hero moment, accessible contrast, visible focus states.
