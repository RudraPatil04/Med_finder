// Builds 9 mockup pages (3 options x home/search/detail) into .superdesign/tmp/
const fs = require('fs');
const path = require('path');
const out = path.join(__dirname, 'tmp');
fs.mkdirSync(out, { recursive: true });

const DOLO_IMG = 'https://onemg.gumlet.io/a_ignore,w_380,h_380,c_fit,q_auto,f_auto/ko6rsu9xwrdb7hrmmszr.jpg';
const ALTS = [
  { n: 'Reximol 650', b: 'Reximol', pack: '10 tablets', price: '8.70', unit: 0.87, save: 48, chk: '16 Nov 2026' },
  { n: 'Nofemol 650', b: 'Nofemol', pack: '10 tablets', price: '12.41', unit: 1.24, save: 26, chk: '31 Oct 2026' },
  { n: 'Pyracron 650', b: 'Pyracron', pack: '10 tablets', price: '14.40', unit: 1.44, save: 14, chk: '16 Nov 2026' },
];
const JA = { n: 'Paracetamol Tablets IP 650', b: 'Jan Aushadhi list price', pack: '15 tablets', price: '15.47', unit: 1.03, est: 39 };
const REF = { unit: 1.68 };
const RESULTS = [
  { n: 'Dolo 650 Tablet', c: 'Paracetamol 650 mg', pack: '15 tablets', price: '25.18', unit: '1.68', chk: 'Checked 16 Nov 2026', img: DOLO_IMG, alts: 3 },
  { n: 'Dolopar 650 Tablet', c: 'Paracetamol 650 mg', pack: '15 tablets', price: '32.00', unit: '2.13', chk: 'Catalog price, not dated', alts: 0, unverified: true },
  { n: 'Dolomed 650mg Tablet', c: 'Paracetamol 650 mg', pack: '15 tablets', price: '31.00', unit: '2.07', chk: 'Catalog price, not dated', alts: 0, unverified: true },
  { n: 'Dolojoy Tablet', c: 'Codeine 30 mg + Paracetamol 650 mg', pack: '10 tablets', price: '145.00', unit: '14.50', chk: 'Catalog price, not dated', alts: 0, unverified: true, rx: true },
];
const DISCLAIMER = 'Same recorded ingredients and strength does not make two medicines interchangeable for you. Ask your doctor or pharmacist before switching.';

const ICON = {
  search: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
  scan: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3M7 12h10"/></svg>',
  book: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 21V5"/></svg>',
  chat: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/></svg>',
  check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="m5 12 5 5 9-10"/></svg>',
  info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></svg>',
  back: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M15 18l-6-6 6-6"/></svg>',
  upload: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 16V4M7 9l5-5 5 5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/></svg>',
};
const ic = (k, cls = 'ic') => `<span class="${cls}" aria-hidden="true">${ICON[k]}</span>`;

function page(title, fonts, css, body) {
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?${fonts}&display=swap" rel="stylesheet">
<style>*{box-sizing:border-box}html,body{margin:0}body{-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums}a{color:inherit;text-decoration:none}button,input{font:inherit}.ic{display:inline-flex;width:18px;height:18px;flex:none}.ic svg{width:100%;height:100%}
${css}</style></head><body>${body}</body></html>`;
}

/* ============ OPTION 1: Clinical ledger ============ */
const o1css = `
:root{--ink:#0F1720;--muted:#5B6675;--line:#E3E7EC;--surf:#F4F6F8;--blue:#1849A9;--blue-d:#123A87;--green:#0E7C4A;--green-bg:#E7F4EC;--amber:#B45309;--amber-bg:#FDF3E7}
body{font-family:Geist,system-ui,sans-serif;color:var(--ink);background:#fff;font-size:15px}
.top{height:64px;display:flex;align-items:center;gap:40px;padding:0 64px;border-bottom:1px solid var(--line)}
.logo{display:flex;align-items:center;gap:10px;font-weight:700;font-size:18px;letter-spacing:-.2px}
.mark{width:28px;height:14px;border-radius:7px;background:linear-gradient(90deg,var(--blue) 50%,#fff 50%);border:2px solid var(--blue);transform:rotate(-35deg)}
.nav{display:flex;gap:4px;flex:1}.nav a{padding:8px 14px;border-radius:8px;color:var(--muted);font-weight:500}.nav a.on{color:var(--ink);background:var(--surf)}
.kbd{border:1px solid var(--line);border-radius:6px;padding:1px 7px;font-size:12px;color:var(--muted);background:#fff}
.btn{display:inline-flex;align-items:center;gap:8px;height:44px;padding:0 20px;border-radius:10px;font-weight:600;border:1px solid var(--blue);background:var(--blue);color:#fff}
.btn.ghost{background:#fff;color:var(--blue)}
.wrap{padding:0 64px}
.hero{display:grid;grid-template-columns:1fr 560px;gap:72px;padding:80px 64px 72px;align-items:center}
h1{font-size:56px;line-height:1.04;letter-spacing:-1.8px;margin:0 0 20px;font-weight:700}
.lead{font-size:18px;line-height:1.55;color:var(--muted);max-width:30em;margin:0 0 32px}
.search{display:flex;align-items:center;gap:12px;height:60px;border:1.5px solid var(--ink);border-radius:12px;padding:0 8px 0 18px;max-width:560px}
.search input{flex:1;border:0;outline:0;font-size:17px;background:transparent}.search .ic{color:var(--muted)}
.chips{display:flex;gap:8px;margin-top:16px;align-items:center;color:var(--muted);font-size:14px}
.chip{border:1px solid var(--line);border-radius:999px;padding:6px 12px;color:var(--ink);font-weight:500;background:#fff}
.chart{border:1px solid var(--line);border-radius:14px;padding:24px 24px 20px}
.chart h3{margin:0;font-size:15px;font-weight:600}.chart .sub{color:var(--muted);font-size:13px;margin:4px 0 20px}
.bar{display:grid;grid-template-columns:200px 1fr 72px;gap:14px;align-items:center;padding:9px 0}
.bar .nm{font-weight:500}.bar .nm small{display:block;color:var(--muted);font-weight:400;font-size:12px}
.track{height:12px;border-radius:3px;background:var(--surf);position:relative}
.fill{position:absolute;inset:0 auto 0 0;border-radius:3px;background:var(--green)}
.fill.ref{background:#9AA4B1}.fill.est{background:repeating-linear-gradient(90deg,var(--amber) 0 6px,transparent 6px 9px)}
.bar .v{text-align:right;font-weight:600}
.tag{display:inline-block;font-size:12px;font-weight:600;border-radius:5px;padding:2px 7px}
.tag.s{background:var(--green-bg);color:var(--green)}.tag.e{color:var(--amber);border:1.5px dashed var(--amber);padding:1px 6px}
.foot{font-size:12px;color:var(--muted);border-top:1px solid var(--line);margin-top:12px;padding-top:12px}
.rules{background:var(--surf);padding:56px 64px;display:grid;grid-template-columns:320px 1fr;gap:56px}
.rules h2{font-size:28px;letter-spacing:-.6px;margin:0 0 8px}.rules p{color:var(--muted);margin:0;line-height:1.5}
.rgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}
.rule{background:#fff;border:1px solid var(--line);border-radius:12px;padding:18px}
.rule .ic{width:22px;height:22px;color:var(--green);background:var(--green-bg);border-radius:6px;padding:3px}
.rule b{display:block;margin:14px 0 4px}.rule span{color:var(--muted);font-size:14px;line-height:1.45}
.tools{display:grid;grid-template-columns:repeat(3,1fr);gap:0;padding:0 64px;margin:56px 0}
.tool{padding:8px 32px 8px 0;display:flex;gap:16px}.tool+.tool{padding-left:32px;border-left:1px solid var(--line)}
.tool .ic{width:22px;height:22px;color:var(--blue)}.tool b{display:block;font-size:17px;margin-bottom:6px}.tool p{margin:0;color:var(--muted);line-height:1.5}.tool a{display:inline-block;margin-top:10px;color:var(--blue);font-weight:600}
.legal{border-top:1px solid var(--line);padding:24px 64px;display:flex;justify-content:space-between;color:var(--muted);font-size:13px}
/* search */
.sbar{display:flex;gap:16px;align-items:center;padding:20px 64px;border-bottom:1px solid var(--line)}
.sbar .search{max-width:none;flex:1;height:52px}
.seg{display:flex;border:1px solid var(--line);border-radius:10px;padding:3px;gap:2px}.seg span{padding:7px 12px;border-radius:7px;color:var(--muted);font-weight:500;font-size:14px}.seg span.on{background:var(--ink);color:#fff}
.split{display:grid;grid-template-columns:440px 1fr;min-height:760px}
.list{border-right:1px solid var(--line)}
.lhead{padding:16px 24px;color:var(--muted);font-size:13px;display:flex;justify-content:space-between;border-bottom:1px solid var(--line)}
.row{padding:16px 24px;border-bottom:1px solid var(--line);display:grid;grid-template-columns:1fr auto;gap:4px 12px}
.row.on{background:#F1F5FD;box-shadow:inset 3px 0 0 var(--blue)}
.row b{font-weight:600}.row .c{color:var(--muted);font-size:13px}.row .p{text-align:right;font-weight:600}.row .p small{display:block;color:var(--muted);font-weight:400;font-size:12px}
.row .meta{grid-column:1/-1;display:flex;gap:8px;margin-top:6px;font-size:12px}
.pill{border:1px solid var(--line);border-radius:5px;padding:2px 7px;color:var(--muted)}
.pane{padding:32px 40px}
.phead{display:flex;gap:20px;align-items:flex-start;padding-bottom:24px;border-bottom:1px solid var(--line)}
.thumb{width:96px;height:96px;border:1px solid var(--line);border-radius:12px;display:grid;place-items:center;overflow:hidden;background:#fff}.thumb img{width:88%}
.phead h2{margin:0 0 6px;font-size:28px;letter-spacing:-.6px}.phead .c{color:var(--muted)}
.price{margin-left:auto;text-align:right}.price b{font-size:28px;letter-spacing:-.5px}.price small{display:block;color:var(--muted);font-size:13px}
table{width:100%;border-collapse:collapse;margin-top:8px}th{font-weight:500;color:var(--muted);font-size:13px;text-align:left;padding:12px 10px;border-bottom:1px solid var(--ink)}
td{padding:14px 10px;border-bottom:1px solid var(--line);vertical-align:middle}td.r,th.r{text-align:right}
.mini{width:120px;height:8px;background:var(--surf);border-radius:2px;position:relative;display:inline-block}
.note{display:flex;gap:10px;align-items:flex-start;margin-top:20px;padding:14px 16px;border-radius:10px;background:var(--surf);color:var(--muted);font-size:14px;line-height:1.45}.note .ic{color:var(--blue);margin-top:1px}
/* detail */
.crumb{padding:20px 64px;color:var(--muted);font-size:14px;display:flex;gap:6px;align-items:center}.crumb .ic{width:16px;height:16px}
.dhero{display:grid;grid-template-columns:360px 1fr 360px;gap:48px;padding:8px 64px 40px;border-bottom:1px solid var(--line)}
.photo{border:1px solid var(--line);border-radius:16px;aspect-ratio:1;display:grid;place-items:center}.photo img{width:82%}
.dhero h1{font-size:44px;margin:4px 0 8px}
.facts{display:grid;grid-template-columns:1fr 1fr;border:1px solid var(--line);border-radius:12px;margin-top:24px;overflow:hidden}
.facts div{padding:14px 16px;border-bottom:1px solid var(--line)}.facts div:nth-child(odd){border-right:1px solid var(--line)}.facts div:nth-last-child(-n+2){border-bottom:0}
.facts small{display:block;color:var(--muted);font-size:12px;margin-bottom:3px}.facts b{font-weight:600}
.buy{border:1px solid var(--line);border-radius:16px;padding:24px;align-self:start}
.buy .big{font-size:40px;font-weight:700;letter-spacing:-1px}.buy .per{color:var(--muted)}
.src{display:flex;gap:8px;align-items:center;margin:14px 0 20px;color:var(--green);font-size:14px;font-weight:500}.src .ic{width:16px;height:16px}
.buy .btn{width:100%;justify-content:center;margin-top:8px}
.dsec{padding:40px 64px}.dsec h2{font-size:24px;letter-spacing:-.4px;margin:0 0 4px}.dsec .sub{color:var(--muted);margin:0 0 16px}
`;
function o1bars() {
  const max = 1.8;
  const rows = [
    { nm: 'Dolo 650', s: 'your brand', v: REF.unit, cls: 'ref', tag: '' },
    ...ALTS.map(a => ({ nm: a.n, s: `checked ${a.chk.replace(' 2026', '')}`, v: a.unit, cls: '', tag: `<span class="tag s">Save ${a.save}%</span>` })),
    { nm: 'Paracetamol IP 650', s: 'Jan Aushadhi list price', v: JA.unit, cls: 'est', tag: `<span class="tag e">Est. ${JA.est}%</span>` },
  ];
  return rows.map(r => `<div class="bar"><div class="nm">${r.nm} ${r.tag}<small>${r.s}</small></div><div class="track"><div class="fill ${r.cls}" style="width:${(r.v / max * 100).toFixed(1)}%"></div></div><div class="v">₹${r.v.toFixed(2)}</div></div>`).join('');
}
const o1top = on => `<header class="top"><a class="logo"><span class="mark"></span>Med Finder</a><nav class="nav">${['Search', 'Scan prescription', 'Conditions', 'Ask'].map(n => `<a class="${n === on ? 'on' : ''}">${n}</a>`).join('')}</nav><a class="btn ghost">${ic('scan')}Scan prescription</a></header>`;
const o1legal = `<footer class="legal"><span>${DISCLAIMER}</span><span>About · Privacy · Terms</span></footer>`;
const o1home = o1top('Search') + `
<section class="hero"><div>
<h1>The same paracetamol costs ₹0.87 or ₹1.68 a tablet.</h1>
<p class="lead">Type the brand on your strip. Med Finder lists other brands with the same ingredients, strength and form, and shows what each costs per tablet, with the date the price was checked.</p>
<form class="search">${ic('search')}<input placeholder="Brand on your strip, e.g. Dolo 650"><span class="kbd">/</span><button class="btn" type="button">Search</button></form>
<div class="chips">Try <a class="chip">Dolo 650</a><a class="chip">Pan 40</a><a class="chip">Augmentin 625</a></div>
</div>
<div class="chart"><h3>Paracetamol 650 mg tablet, price per tablet</h3><p class="sub">Brands with the same recorded composition</p>${o1bars()}<div class="foot">Green: both prices checked within 30 days. Dashed amber: estimate from the government list price.</div></div>
</section>
<section class="rules"><div><h2>How a match is decided</h2><p>Two products are compared only when all four agree. A similar name is never treated as evidence.</p></div>
<div class="rgrid">${[['Same ingredients', 'Every active ingredient, not just the main one'], ['Same strength', '650 mg is never matched with 500 mg'], ['Same form', 'Tablet with tablet, syrup with syrup'], ['Same release', 'Extended-release products are kept apart']].map(r => `<div class="rule">${ic('check')}<b>${r[0]}</b><span>${r[1]}</span></div>`).join('')}</div></section>
<section class="tools">${[['scan', 'Scan a prescription', 'Upload a photo or PDF. You confirm each medicine before anything is compared.', 'Upload prescription'], ['book', 'Look up a condition', 'Plain-language notes on 30 common conditions and when to see a doctor.', 'Browse conditions'], ['chat', 'Ask about a medicine', 'What is in it, and which brands share its composition.', 'Ask a question']].map(t => `<div class="tool">${ic(t[0])}<div><b>${t[1]}</b><p>${t[2]}</p><a>${t[3]}</a></div></div>`).join('')}</section>
${o1legal}`;
const o1search = o1top('Search') + `
<div class="sbar"><form class="search">${ic('search')}<input value="dolo 650"><span class="kbd">/</span></form><div class="seg"><span class="on">All forms</span><span>Tablet</span><span>Syrup</span><span>Injection</span></div><div class="seg"><span class="on">Relevance</span><span>Price per unit</span></div></div>
<div class="split"><aside class="list"><div class="lhead"><span>20 products for “dolo 650”</span><span>Page 1 of 2</span></div>
${RESULTS.map((r, i) => `<div class="row ${i === 0 ? 'on' : ''}"><div><b>${r.n}</b><div class="c">${r.c} · ${r.pack}</div></div><div class="p">₹${r.price}<small>₹${r.unit}/tablet</small></div><div class="meta">${r.alts ? `<span class="tag s">${r.alts} cheaper brands</span>` : ''}${r.rx ? '<span class="pill">Rx</span>' : ''}<span class="pill">${r.chk}</span></div></div>`).join('')}
</aside>
<section class="pane"><div class="phead"><div class="thumb"><img src="${DOLO_IMG}" alt="Dolo 650 pack"></div><div><h2>Dolo 650 Tablet</h2><div class="c">Paracetamol 650 mg · Tablet · 15 tablets · No prescription needed</div><div class="src" style="margin:10px 0 0">${ic('check')}PharmEasy price, checked 16 Nov 2026</div></div><div class="price"><b>₹25.18</b><small>₹1.68 per tablet</small></div></div>
<h3 style="margin:28px 0 0;font-size:18px">3 cheaper brands with the same composition</h3>
<table><thead><tr><th>Brand</th><th>Pack</th><th class="r">Pack price</th><th>Per tablet</th><th class="r"></th><th>Checked</th><th class="r">Saving</th></tr></thead><tbody>
${ALTS.map(a => `<tr><td><b>${a.n}</b></td><td>${a.pack}</td><td class="r">₹${a.price}</td><td><span class="mini"><span class="fill" style="width:${a.unit / 1.8 * 100}%"></span></span></td><td class="r"><b>₹${a.unit.toFixed(2)}</b></td><td style="color:var(--muted)">${a.chk}</td><td class="r"><span class="tag s">Save ${a.save}%</span></td></tr>`).join('')}
<tr><td><b>${JA.n}</b><div style="color:var(--muted);font-size:13px">${JA.b}</div></td><td>${JA.pack}</td><td class="r">₹${JA.price}</td><td><span class="mini"><span class="fill est" style="width:${JA.unit / 1.8 * 100}%"></span></span></td><td class="r"><b>₹${JA.unit.toFixed(2)}</b></td><td style="color:var(--muted)">2026 edition</td><td class="r"><span class="tag e">Est. ${JA.est}%</span></td></tr>
</tbody></table>
<div class="note">${ic('info')}<span>${DISCLAIMER}</span></div>
<div style="margin-top:20px;display:flex;gap:10px"><a class="btn">Open Dolo 650 page</a><a class="btn ghost">Compare by pack price</a></div>
</section></div>`;
const o1detail = o1top('Search') + `
<div class="crumb">${ic('back')}<a>Search results for “dolo 650”</a></div>
<section class="dhero"><div class="photo"><img src="${DOLO_IMG}" alt="Dolo 650 pack"></div>
<div><span class="tag s">No prescription needed</span><h1>Dolo 650 Tablet</h1><div style="color:var(--muted);font-size:17px">Paracetamol 650 mg</div>
<div class="facts"><div><small>Form</small><b>Tablet</b></div><div><small>Pack</small><b>15 tablets</b></div><div><small>Release</small><b>Immediate</b></div><div><small>Composition</small><b>Paracetamol 650 mg</b></div></div>
<p style="color:var(--muted);line-height:1.55;margin-top:20px">Composition is taken from the catalog record. Check the strip in your hand: if it says something different, trust the strip.</p></div>
<aside class="buy"><div class="big">₹25.18</div><div class="per">₹1.68 per tablet · 15 tablets</div><div class="src">${ic('check')}PharmEasy price, checked 16 Nov 2026</div><a class="btn">Find a pharmacy near me</a><a class="btn ghost">View on PharmEasy</a></aside></section>
<section class="dsec"><h2>Cheaper brands with the same composition</h2><p class="sub">Paracetamol 650 mg tablet, sorted by price per tablet</p><div class="chart" style="max-width:760px">${o1bars()}</div><div class="note" style="max-width:760px">${ic('info')}<span>${DISCLAIMER}</span></div></section>
${o1legal}`;

/* ============ OPTION 2: Retail pharmacy, blister ============ */
const o2css = `
:root{--teal:#0F4C5C;--teal-d:#0B3A46;--sage:#EEF3EF;--sage-d:#DDE7E0;--ink:#142024;--muted:#5E6B6E;--line:#E2E8E4;--mari:#F2A93B;--green:#1F8A4C;--amber:#B26B00}
body{font-family:Onest,system-ui,sans-serif;color:var(--ink);background:#fff;font-size:15px}
h1,h2,h3,.disp{font-family:"Bricolage Grotesque",sans-serif;letter-spacing:-.02em}
.top{display:flex;align-items:center;gap:36px;padding:18px 56px}
.logo{display:flex;gap:10px;align-items:center;font-family:"Bricolage Grotesque";font-weight:700;font-size:21px;color:var(--teal)}
.cross{width:30px;height:30px;border-radius:9px;background:var(--teal);display:grid;place-items:center}.cross:after{content:"";width:16px;height:16px;background:var(--mari);clip-path:polygon(33% 0,67% 0,67% 33%,100% 33%,100% 67%,67% 67%,67% 100%,33% 100%,33% 67%,0 67%,0 33%,33% 33%)}
.nav{display:flex;gap:28px;flex:1;font-weight:500;color:var(--muted)}.nav .on{color:var(--teal)}
.mini-search{display:flex;align-items:center;gap:10px;height:42px;border-radius:999px;background:var(--sage);padding:0 18px;width:300px;color:var(--muted)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:52px;padding:0 26px;border-radius:999px;background:var(--teal);color:#fff;font-weight:600;border:0}
.btn.lite{background:#fff;color:var(--teal);border:1.5px solid var(--teal)}
.hero{margin:8px 24px 0;background:var(--sage);border-radius:28px;display:grid;grid-template-columns:1fr 560px;gap:40px;padding:64px 56px;align-items:center}
h1{font-size:76px;line-height:.98;margin:0 0 22px;font-weight:700}
.lead{font-size:19px;line-height:1.55;color:#33413F;max-width:28em;margin:0 0 30px}
.search{display:flex;align-items:center;background:#fff;border-radius:999px;padding:6px 6px 6px 22px;max-width:580px;box-shadow:0 1px 0 var(--sage-d)}
.search input{flex:1;border:0;outline:0;font-size:17px;background:none}.search .ic{color:var(--muted);margin-right:10px}
.chips{display:flex;gap:8px;margin-top:16px}.chip{background:#fff;border-radius:999px;padding:8px 14px;font-weight:500;font-size:14px}
.stage{background:#fff;border-radius:22px;padding:24px}
.stage .prod{display:flex;gap:18px;align-items:center;padding-bottom:18px;border-bottom:1px dashed var(--line)}
.stage img{width:120px}.stage .prod b{font-family:"Bricolage Grotesque";font-size:22px;display:block}.stage .prod span{color:var(--muted)}
.strip{margin-top:18px}.strip .lbl{display:flex;justify-content:space-between;font-weight:600;margin-bottom:8px}.strip .lbl span{color:var(--muted);font-weight:500}
.foil{display:grid;grid-template-columns:repeat(10,1fr);gap:6px;background:linear-gradient(180deg,#E9ECEE,#D5DADD);border-radius:12px;padding:10px}
.cell{background:#F4F6F7;border-radius:10px;height:54px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;box-shadow:inset 0 0 0 1px #C9CFD3}
.pillr{width:30px;height:16px;border-radius:9px;background:#5C8FD6;box-shadow:inset 0 -3px 0 rgba(0,0,0,.12)}
.pillr.w{background:#fff;box-shadow:inset 0 0 0 1px #C9CFD3,inset 0 -3px 0 rgba(0,0,0,.06)}
.cell small{font-size:10.5px;font-weight:700;color:#3C4A4F}
.verdict{margin-top:16px;display:flex;align-items:center;justify-content:space-between;background:var(--green);color:#fff;border-radius:14px;padding:14px 18px}
.verdict b{font-family:"Bricolage Grotesque";font-size:24px}.verdict span{font-size:13px;opacity:.9}
.sec{padding:64px 56px 24px}.sec h2{font-size:36px;margin:0 0 6px}.sec .sub{color:var(--muted);margin:0 0 24px}
.cartons{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.carton{border:1.5px solid var(--ink);border-radius:6px;overflow:hidden;background:#fff}
.band{height:14px}.carton .in{padding:20px 22px}
.carton b{font-family:"Bricolage Grotesque";font-size:30px;display:block;line-height:1}.carton .comp{color:var(--muted);margin:8px 0 18px;min-height:40px;line-height:1.4}
.carton .row{display:flex;justify-content:space-between;align-items:center;border-top:1px solid var(--line);padding-top:14px;font-weight:600}
.rx{background:#C8102E;color:#fff;font-weight:700;font-size:12px;border-radius:4px;padding:2px 7px;margin-left:8px;vertical-align:middle}
.band2{margin:48px 24px 0;background:var(--teal);color:#fff;border-radius:28px;padding:44px 56px;display:grid;grid-template-columns:repeat(3,1fr);gap:40px}
.band2 .ic{width:26px;height:26px;color:var(--mari)}.band2 b{display:block;font-family:"Bricolage Grotesque";font-size:22px;margin:14px 0 6px}.band2 p{margin:0;opacity:.82;line-height:1.5}
.legal{padding:28px 56px;color:var(--muted);font-size:13px;display:flex;justify-content:space-between}
/* search */
.shead{margin:8px 24px 0;background:var(--sage);border-radius:24px;padding:28px 32px;display:flex;gap:16px;align-items:center}
.shead .search{flex:1;max-width:none}
.filters{display:flex;gap:8px;padding:20px 56px 0}.f{border:1.5px solid var(--line);border-radius:999px;padding:8px 16px;font-weight:500;font-size:14px}.f.on{background:var(--ink);border-color:var(--ink);color:#fff}
.results{display:grid;grid-template-columns:1fr 400px;gap:32px;padding:24px 56px 40px}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:18px}
.card{border:1px solid var(--line);border-radius:20px;overflow:hidden;background:#fff;display:flex;flex-direction:column}
.card .img{height:170px;background:var(--sage);display:grid;place-items:center;position:relative}.card .img img{height:140px}
.tile{width:150px;height:100px;border:1.5px solid var(--ink);border-radius:4px;background:#fff;display:flex;flex-direction:column;justify-content:center;padding:0 14px}
.tile b{font-family:"Bricolage Grotesque";font-size:20px;line-height:1}.tile small{color:var(--muted);font-size:11px;margin-top:5px}
.tile:before{content:"";height:8px;margin:0 -14px 12px;background:var(--mari)}
.card .bd{padding:18px 20px;flex:1}.card .bd b{font-size:18px;font-family:"Bricolage Grotesque";display:block}.card .bd .c{color:var(--muted);font-size:14px;margin:4px 0 14px}
.card .pr{display:flex;align-items:baseline;gap:8px}.card .pr strong{font-size:24px;font-family:"Bricolage Grotesque"}.card .pr span{color:var(--muted);font-size:14px}
.card .ft{border-top:1px solid var(--line);padding:12px 20px;font-size:13px;color:var(--muted);display:flex;justify-content:space-between;align-items:center}
.ok{color:var(--green);font-weight:600}
.badge{position:absolute;top:12px;left:12px;background:var(--green);color:#fff;font-weight:700;font-size:13px;border-radius:999px;padding:5px 11px}
.tray{background:var(--teal);color:#fff;border-radius:24px;padding:24px;align-self:start}
.tray h3{margin:0 0 4px;font-size:24px}.tray .sub{opacity:.8;margin:0 0 18px;font-size:14px}
.trow{display:flex;justify-content:space-between;align-items:center;background:rgba(255,255,255,.08);border-radius:14px;padding:14px 16px;margin-bottom:8px}
.trow b{display:block}.trow small{opacity:.75;font-size:12px}.trow .s{background:#fff;color:var(--green);border-radius:999px;font-weight:700;font-size:13px;padding:4px 10px}
.trow .e{border:1.5px dashed var(--mari);color:var(--mari);border-radius:999px;font-weight:700;font-size:13px;padding:3px 9px}
.tray .warn{font-size:13px;opacity:.85;line-height:1.5;margin-top:14px}
/* detail */
.dwrap{display:grid;grid-template-columns:560px 1fr;gap:56px;padding:16px 56px 40px}
.gal{background:var(--sage);border-radius:28px;aspect-ratio:1/0.85;display:grid;place-items:center}.gal img{width:62%}
.dwrap h1{font-size:60px;margin:10px 0 6px}
.kv{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 26px}.kv span{background:var(--sage);border-radius:999px;padding:8px 14px;font-weight:500;font-size:14px}
.pricebox{border:1px solid var(--line);border-radius:22px;padding:24px;display:flex;justify-content:space-between;align-items:center}
.pricebox strong{font-family:"Bricolage Grotesque";font-size:44px;display:block;line-height:1}.pricebox small{color:var(--muted)}
.cmp{margin:0 24px;background:var(--sage);border-radius:28px;padding:44px 32px}
.cmp h2{font-size:36px;margin:0 0 6px;padding:0 24px}.cmp .sub{color:var(--muted);margin:0 0 24px;padding:0 24px}
.lad{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;padding:0 24px}
.rung{background:#fff;border-radius:20px;padding:20px}
.rung b{font-family:"Bricolage Grotesque";font-size:20px;display:block}.rung .c{color:var(--muted);font-size:13px;margin:2px 0 16px}
.rung .u{font-family:"Bricolage Grotesque";font-size:34px;font-weight:700}.rung .u small{font-size:14px;color:var(--muted);font-weight:500;font-family:Onest}
.rung .t{margin-top:14px;display:flex;justify-content:space-between;align-items:center;font-size:13px;color:var(--muted)}
.rung .s{background:var(--green);color:#fff;border-radius:999px;font-weight:700;padding:4px 10px}
.rung.est .s{background:#fff;color:var(--amber);border:1.5px dashed var(--amber)}
.warn2{margin:20px 24px 0;padding:0 24px;color:var(--muted);font-size:14px}
`;
function foil(price, white) { return `<div class="foil">${Array.from({ length: 10 }, () => `<div class="cell"><span class="pillr ${white ? 'w' : ''}"></span><small>₹${price}</small></div>`).join('')}</div>`; }
const o2top = on => `<header class="top"><a class="logo"><span class="cross"></span>Med Finder</a><nav class="nav">${['Search', 'Scan prescription', 'Conditions', 'Ask'].map(n => `<a class="${n === on ? 'on' : ''}">${n}</a>`).join('')}</nav><div class="mini-search">${ic('search')}Search medicines</div></header>`;
const o2legal = `<footer class="legal"><span>${DISCLAIMER}</span><span>About · Privacy · Terms</span></footer>`;
const o2home = o2top('Search') + `
<section class="hero"><div><h1>Same medicine. Smaller bill.</h1>
<p class="lead">Search the brand on your strip. We list brands with the same ingredients and strength, priced per tablet, with the date each price was checked.</p>
<form class="search">${ic('search')}<input placeholder="e.g. Dolo 650, Pan 40, Augmentin 625"><button class="btn" type="button">Find cheaper</button></form>
<div class="chips"><a class="chip">Dolo 650</a><a class="chip">Pan 40</a><a class="chip">Augmentin 625</a></div></div>
<div class="stage"><div class="prod"><img src="${DOLO_IMG}" alt="Dolo 650 pack"><div><b>Paracetamol 650 mg</b><span>Two brands, same composition</span></div></div>
<div class="strip"><div class="lbl">Dolo 650 <span>₹1.68 a tablet</span></div>${foil('1.68', true)}</div>
<div class="strip"><div class="lbl">Reximol 650 <span>₹0.87 a tablet</span></div>${foil('0.87')}</div>
<div class="verdict"><b>48% less per tablet</b><span>Both prices checked 16 Nov 2026</span></div></div></section>
<section class="sec"><h2>Try a search</h2><p class="sub">Real catalog entries, with today’s recorded prices.</p><div class="cartons">
<div class="carton"><div class="band" style="background:#5C8FD6"></div><div class="in"><b>Dolo 650</b><div class="comp">Paracetamol 650 mg · 15 tablets</div><div class="row"><span>₹25.18</span><span class="ok">3 cheaper brands</span></div></div></div>
<div class="carton"><div class="band" style="background:var(--mari)"></div><div class="in"><b>Pan 40<span class="rx">Rx</span></b><div class="comp">Pantoprazole 40 mg · 15 tablets</div><div class="row"><span>₹146.53</span><span class="ok">1 cheaper brand</span></div></div></div>
<div class="carton"><div class="band" style="background:#C8102E"></div><div class="in"><b>Augmentin 625 Duo<span class="rx">Rx</span></b><div class="comp">Amoxycillin 500 mg + Clavulanic acid 125 mg · 10 tablets</div><div class="row"><span>₹195.00</span><span style="color:var(--teal)">See options</span></div></div></div>
</div></section>
<section class="band2">${[['scan', 'Scan a prescription', 'Photo or PDF. You confirm every medicine we read before anything is compared.'], ['book', 'Look up a condition', '30 common conditions in plain language, with when to see a doctor.'], ['chat', 'Ask about a medicine', 'What is in it, and which brands share the same composition.']].map(t => `<div>${ic(t[0])}<b>${t[1]}</b><p>${t[2]}</p></div>`).join('')}</section>
${o2legal}`;
const o2search = o2top('Search') + `
<div class="shead"><form class="search">${ic('search')}<input value="dolo 650"><button class="btn" type="button">Search</button></form></div>
<div class="filters"><span class="f on">All</span><span class="f">Tablet</span><span class="f">Capsule</span><span class="f">Syrup</span><span class="f">Drops</span><span class="f">Cream / gel</span><span class="f" style="margin-left:auto">Sort: Price per tablet</span></div>
<div class="results"><div class="grid">
${RESULTS.map(r => `<article class="card"><div class="img">${r.img ? `<img src="${r.img}" alt="">` : `<div class="tile"><b>${r.n.split(' ').slice(0, 2).join(' ')}</b><small>${r.c}</small></div>`}${r.alts ? `<span class="badge">${r.alts} cheaper brands</span>` : ''}</div><div class="bd"><b>${r.n}${r.rx ? '<span class="rx">Rx</span>' : ''}</b><div class="c">${r.c} · ${r.pack}</div><div class="pr"><strong>₹${r.price}</strong><span>₹${r.unit} per tablet</span></div></div><div class="ft"><span class="${r.unverified ? '' : 'ok'}">${r.chk}</span><span style="color:var(--teal);font-weight:600">View</span></div></article>`).join('')}
</div>
<aside class="tray"><h3>Cheaper than Dolo 650</h3><p class="sub">Paracetamol 650 mg tablet · you pay ₹1.68 a tablet</p>
${ALTS.map(a => `<div class="trow"><div><b>${a.n}</b><small>₹${a.unit.toFixed(2)} a tablet · checked ${a.chk}</small></div><span class="s">Save ${a.save}%</span></div>`).join('')}
<div class="trow"><div><b>${JA.n}</b><small>₹${JA.unit.toFixed(2)} a tablet · ${JA.b}</small></div><span class="e">Est. ${JA.est}%</span></div>
<p class="warn">${DISCLAIMER}</p></aside></div>`;
const o2detail = o2top('Search') + `
<div class="dwrap"><div class="gal"><img src="${DOLO_IMG}" alt="Dolo 650 pack"></div>
<div><a style="color:var(--muted);display:flex;gap:6px;align-items:center">${ic('back')}Back to results</a><h1>Dolo 650 Tablet</h1><div style="font-size:19px;color:#33413F">Paracetamol 650 mg</div>
<div class="kv"><span>Tablet</span><span>15 tablets</span><span>Immediate release</span><span>No prescription needed</span></div>
<div class="pricebox"><div><strong>₹25.18</strong><small>₹1.68 per tablet · PharmEasy, checked 16 Nov 2026</small></div><a class="btn">Find a pharmacy</a></div>
<p style="color:var(--muted);line-height:1.55;margin-top:20px">Composition is taken from the catalog record. If the strip in your hand says something different, trust the strip.</p></div></div>
<section class="cmp"><h2>Same composition, lower price</h2><p class="sub">Sorted by price per tablet</p><div class="lad">
${ALTS.map(a => `<div class="rung"><b>${a.n}</b><div class="c">${a.b} · ${a.pack} · ₹${a.price}</div><div class="u">₹${a.unit.toFixed(2)} <small>a tablet</small></div><div class="t"><span>Checked ${a.chk}</span><span class="s">Save ${a.save}%</span></div></div>`).join('')}
<div class="rung est"><b>Paracetamol IP 650</b><div class="c">Jan Aushadhi list price · 15 tablets · ₹15.47</div><div class="u">₹1.03 <small>a tablet</small></div><div class="t"><span>Government list</span><span class="s">Est. 39%</span></div></div>
</div></section>
${o2legal}`;

/* ============ OPTION 3: Health workspace ============ */
const o3css = `
:root{--plum:#4B2A7B;--plum-d:#3A1F61;--lav:#F4F2F9;--lav-d:#E9E4F3;--ink:#1B1624;--muted:#6B6477;--line:#E6E2EE;--green:#127A4B;--green-bg:#E6F4EC;--amber:#A86400;--amber-bg:#FBF1E2}
body{font-family:Manrope,system-ui,sans-serif;color:var(--ink);background:#fff;font-size:15px}
.app{display:grid;grid-template-columns:248px 1fr;min-height:100vh}.gtag,.etag{white-space:nowrap}td{white-space:nowrap}td:nth-child(2){white-space:normal}
.side{background:var(--lav);padding:22px 16px;display:flex;flex-direction:column;gap:4px;border-right:1px solid var(--line)}
.logo{display:flex;gap:10px;align-items:center;font-weight:800;font-size:18px;padding:0 10px 22px}
.sq{width:30px;height:30px;border-radius:8px;background:var(--plum);display:grid;place-items:center}.sq:after{content:"";width:14px;height:14px;background:#fff;clip-path:polygon(33% 0,67% 0,67% 33%,100% 33%,100% 67%,67% 67%,67% 100%,33% 100%,33% 67%,0 67%,0 33%,33% 33%)}
.side a{display:flex;gap:12px;align-items:center;padding:10px 12px;border-radius:10px;color:var(--muted);font-weight:600}
.side a.on{background:#fff;color:var(--plum);box-shadow:inset 0 0 0 1px var(--line)}
.side .grow{flex:1}.side .disc{font-size:12px;color:var(--muted);line-height:1.5;padding:12px;border-top:1px solid var(--lav-d)}
.main{padding:28px 40px}
.title{display:flex;justify-content:space-between;align-items:center;margin-bottom:18px}.title h1{font-size:26px;margin:0;font-weight:800;letter-spacing:-.4px}
.search{display:flex;align-items:center;gap:12px;height:56px;border:1.5px solid var(--line);border-radius:14px;padding:0 8px 0 18px;background:#fff}
.search:focus-within,.search.f{border-color:var(--plum);box-shadow:0 0 0 4px var(--lav-d)}
.search input{flex:1;border:0;outline:0;font-size:16px}.search .ic{color:var(--muted)}
.btn{display:inline-flex;align-items:center;gap:8px;height:42px;padding:0 18px;border-radius:10px;background:var(--plum);color:#fff;font-weight:700;border:0}
.btn.out{background:#fff;color:var(--plum);border:1.5px solid var(--lav-d)}
.chips{display:flex;gap:8px;margin:12px 0 28px}.chip{background:var(--lav);border-radius:8px;padding:6px 12px;font-weight:600;font-size:13px;color:var(--plum)}
.grid{display:grid;grid-template-columns:1.25fr 1fr;gap:20px}
.panel{border:1px solid var(--line);border-radius:16px;background:#fff}
.ph{display:flex;justify-content:space-between;align-items:center;padding:18px 20px;border-bottom:1px solid var(--line)}.ph h2{font-size:17px;margin:0;font-weight:800}
.ex{font-size:12px;font-weight:700;color:var(--muted);background:var(--lav);border-radius:6px;padding:3px 8px}
.drop{margin:20px;border:1.5px dashed var(--lav-d);border-radius:14px;padding:22px;display:flex;align-items:center;gap:16px;background:var(--lav)}
.drop .ic{width:40px;height:40px;padding:9px;background:#fff;border-radius:10px;color:var(--plum)}.drop b{display:block}.drop span{color:var(--muted);font-size:14px}.drop .btn{margin-left:auto}
.rxline{display:grid;grid-template-columns:28px 1fr auto;gap:14px;align-items:center;padding:16px 20px;border-top:1px solid var(--line)}
.num{width:28px;height:28px;border-radius:8px;background:var(--lav);display:grid;place-items:center;font-weight:800;color:var(--plum);font-size:13px}
.rxline b{display:block}.rxline small{color:var(--muted)}
.rx{font-size:11px;font-weight:800;color:#B42318;border:1px solid #F3C7C2;border-radius:5px;padding:1px 6px;margin-left:6px}
.gtag{color:var(--green);background:var(--green-bg);font-weight:700;font-size:13px;border-radius:8px;padding:6px 10px}
.etag{color:var(--amber);border:1.5px dashed var(--amber);font-weight:700;font-size:12px;border-radius:7px;padding:3px 8px}
.link{color:var(--plum);font-weight:700}
.rank{padding:8px 20px 16px}
.rk{display:grid;grid-template-columns:1fr 110px 64px;gap:12px;align-items:center;padding:12px 0;border-bottom:1px solid var(--line)}
.rk:last-child{border:0}.rk b{display:block;font-size:14px}.rk small{color:var(--muted);font-size:12px}
.mb{height:8px;background:var(--lav);border-radius:4px;position:relative;overflow:hidden}.mb i{position:absolute;inset:0 auto 0 0;background:var(--green);border-radius:4px}
.mb i.r{background:#B9B2C6}.mb i.e{background:repeating-linear-gradient(90deg,var(--amber) 0 5px,transparent 5px 8px)}
.rk .v{text-align:right;font-weight:800}
.fn{padding:12px 20px;border-top:1px solid var(--line);font-size:12px;color:var(--muted)}
.conds{margin-top:20px}.conds h2{font-size:17px;font-weight:800;margin:0 0 12px}
.crow{display:flex;gap:10px}.cond{border:1px solid var(--line);border-radius:12px;padding:12px 16px;font-weight:700;display:flex;gap:10px;align-items:center}.cond .ic{color:var(--plum)}
/* search */
.toolbar{display:flex;gap:10px;align-items:center;margin:16px 0}
.seg{display:flex;background:var(--lav);border-radius:10px;padding:3px}.seg span{padding:7px 12px;border-radius:8px;font-weight:600;font-size:13px;color:var(--muted)}.seg span.on{background:#fff;color:var(--plum);box-shadow:0 0 0 1px var(--line)}
.count{margin-left:auto;color:var(--muted);font-size:14px}
table{width:100%;border-collapse:collapse}th{font-size:12px;font-weight:700;color:var(--muted);text-align:left;padding:12px 16px;background:var(--lav)}th:first-child{border-radius:10px 0 0 10px}th:last-child{border-radius:0 10px 10px 0}
td{padding:16px;border-bottom:1px solid var(--line);vertical-align:middle}td.r,th.r{text-align:right}
tr.sel td{background:#FBFAFE}
.pn{display:flex;gap:12px;align-items:center}.av{width:44px;height:44px;border-radius:10px;border:1px solid var(--line);display:grid;place-items:center;overflow:hidden;font-weight:800;font-size:11px;color:var(--plum);background:var(--lav);text-align:center;line-height:1.1}.av img{width:40px}
.expand{background:var(--lav);border-radius:14px;padding:16px 20px;margin:4px 0 8px}
.expand h3{font-size:14px;margin:0 0 10px;font-weight:800}
.alts{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.alt{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px}.alt b{font-size:14px;display:block}.alt .u{font-size:22px;font-weight:800;margin:8px 0 2px}.alt small{color:var(--muted);font-size:12px;display:block}.alt .gtag,.alt .etag{display:inline-block;margin-top:10px}
/* detail */
.dgrid{display:grid;grid-template-columns:1fr 380px;gap:20px;margin-top:16px}
.dh{display:flex;gap:20px;padding:24px;align-items:center}.dh .av{width:120px;height:120px;border-radius:16px;background:#fff}.dh .av img{width:110px}
.dh h1{font-size:32px;margin:0 0 6px;font-weight:800;letter-spacing:-.5px}.dh .c{color:var(--muted);font-size:16px}
.tabs{display:flex;gap:4px;padding:0 24px;border-bottom:1px solid var(--line)}.tabs span{padding:12px 14px;font-weight:700;color:var(--muted);font-size:14px}.tabs span.on{color:var(--plum);box-shadow:inset 0 -2px 0 var(--plum)}
.kv{display:grid;grid-template-columns:repeat(4,1fr);gap:0;padding:8px 24px 24px}.kv div{padding:14px 0}.kv small{display:block;color:var(--muted);font-size:12px;font-weight:600}.kv b{font-size:15px}
.side2 .big{font-size:36px;font-weight:800;letter-spacing:-.8px}.side2 .body{padding:22px}
.ok{display:flex;gap:8px;align-items:center;color:var(--green);font-weight:700;font-size:14px;margin:10px 0 18px}.ok .ic{width:16px;height:16px}
.side2 .btn{width:100%;justify-content:center;margin-top:8px}
.notice{display:flex;gap:10px;background:var(--lav);border-radius:12px;padding:14px 16px;color:var(--muted);font-size:14px;line-height:1.5;margin-top:20px}.notice .ic{color:var(--plum)}
`;
const o3side = on => `<aside class="side"><div class="logo"><span class="sq"></span>Med Finder</div>${[['search', 'Search'], ['scan', 'Scan prescription'], ['book', 'Conditions'], ['chat', 'Ask']].map(([i, n]) => `<a class="${n === on ? 'on' : ''}">${ic(i)}${n}</a>`).join('')}<div class="grow"></div><div class="disc">Not medical advice. Ask your doctor or pharmacist before switching brands.</div></aside>`;
const o3rank = () => {
  const rows = [
    { n: 'Reximol 650', s: 'checked 16 Nov', v: 0.87, c: '', t: '<span class="gtag">−48%</span>' },
    { n: 'Paracetamol IP 650', s: 'Jan Aushadhi list price', v: 1.03, c: 'e', t: '<span class="etag">Est. −39%</span>' },
    { n: 'Nofemol 650', s: 'checked 31 Oct', v: 1.24, c: '', t: '<span class="gtag">−26%</span>' },
    { n: 'Pyracron 650', s: 'checked 16 Nov', v: 1.44, c: '', t: '<span class="gtag">−14%</span>' },
    { n: 'Dolo 650', s: 'your brand', v: 1.68, c: 'r', t: '' },
  ];
  return rows.map(r => `<div class="rk"><div><b>${r.n} ${r.t}</b><small>${r.s}</small></div><div class="mb"><i class="${r.c}" style="width:${(r.v / 1.8 * 100).toFixed(0)}%"></i></div><div class="v">₹${r.v.toFixed(2)}</div></div>`).join('');
};
const o3home = `<div class="app">${o3side('Search')}<main class="main">
<div class="title"><h1>Search</h1><a class="btn out">${ic('scan')}Scan prescription</a></div>
<form class="search f">${ic('search')}<input placeholder="Search a brand or ingredient"><button class="btn" type="button">Search</button></form>
<div class="chips"><a class="chip">Dolo 650</a><a class="chip">Pan 40</a><a class="chip">Augmentin 625</a><a class="chip">Paracetamol</a></div>
<div class="grid"><section class="panel"><div class="ph"><h2>Check a prescription</h2><span class="ex">Example</span></div>
<div class="drop">${ic('upload')}<div><b>Upload a photo or PDF</b><span>You confirm each medicine before it is compared</span></div><a class="btn">Choose file</a></div>
<div class="rxline"><span class="num">1</span><div><b>Dolo 650 Tablet</b><small>Paracetamol 650 mg · 15 tablets · ₹25.18</small></div><span class="gtag">3 cheaper · up to 48% less</span></div>
<div class="rxline"><span class="num">2</span><div><b>Pan 40 Tablet<span class="rx">Rx</span></b><small>Pantoprazole 40 mg · 15 tablets · ₹146.53</small></div><span class="gtag">1 cheaper · up to 78% less</span></div>
<div class="rxline"><span class="num">3</span><div><b>Augmentin 625 Duo<span class="rx">Rx</span></b><small>Amoxycillin 500 mg + Clavulanic acid 125 mg · 10 tablets</small></div><a class="link">Check prices</a></div>
</section>
<section class="panel"><div class="ph"><h2>Dolo 650, per tablet</h2><a class="link" style="font-size:14px">Open</a></div><div class="rank">${o3rank()}</div><div class="fn">Prices checked 16 Nov 2026 (Nofemol 31 Oct). Dashed amber is an estimate from the government list.</div></section></div>
<section class="conds"><h2>Conditions</h2><div class="crow">${['Common cold', 'Fever', 'Acidity', 'Headache', 'Allergy'].map(c => `<a class="cond">${ic('book')}${c}</a>`).join('')}</div></section>
</main></div>`;
const o3search = `<div class="app">${o3side('Search')}<main class="main">
<form class="search f">${ic('search')}<input value="dolo 650"><button class="btn" type="button">Search</button></form>
<div class="toolbar"><div class="seg"><span class="on">All forms</span><span>Tablet</span><span>Syrup</span><span>Injection</span><span>Drops</span></div><div class="seg"><span>Any price</span><span class="on">Has cheaper brand</span></div><span class="count">20 products · page 1 of 2</span></div>
<table><thead><tr><th>Product</th><th>Composition</th><th>Pack</th><th class="r">Price</th><th class="r">Per tablet</th><th>Price evidence</th><th></th></tr></thead><tbody>
${RESULTS.map((r, i) => `<tr class="${i === 0 ? 'sel' : ''}"><td><div class="pn"><span class="av">${r.img ? `<img src="${r.img}" alt="">` : r.n.slice(0,2)}</span><b>${r.n}${r.rx ? '<span class="rx">Rx</span>' : ''}</b></div></td><td style="color:var(--muted)">${r.c}</td><td>${r.pack}</td><td class="r"><b>₹${r.price}</b></td><td class="r">₹${r.unit}</td><td style="color:${r.unverified ? 'var(--muted)' : 'var(--green)'};font-weight:${r.unverified ? 500 : 700};font-size:13px">${r.chk}</td><td class="r">${r.alts ? `<span class="gtag">${r.alts} cheaper</span>` : '<span style="color:var(--muted);font-size:13px">None verified</span>'}</td></tr>${i === 0 ? `<tr><td colspan="7" style="padding:0 0 8px;border:0"><div class="expand"><h3>Same composition as Dolo 650, cheaper per tablet</h3><div class="alts">${ALTS.map(a => `<div class="alt"><b>${a.n}</b><div class="u">₹${a.unit.toFixed(2)}</div><small>${a.pack} · ₹${a.price} · checked ${a.chk}</small><span class="gtag">Save ${a.save}%</span></div>`).join('')}<div class="alt"><b>Paracetamol IP 650</b><div class="u">₹1.03</div><small>15 tablets · ₹15.47 · Jan Aushadhi list</small><span class="etag">Est. 39% less</span></div></div></div></td></tr>` : ''}`).join('')}
</tbody></table>
<div class="notice">${ic('info')}<span>${DISCLAIMER}</span></div>
</main></div>`;
const o3detail = `<div class="app">${o3side('Search')}<main class="main">
<a style="display:flex;gap:6px;align-items:center;color:var(--muted);font-weight:600">${ic('back')}Results for “dolo 650”</a>
<div class="dgrid"><div><section class="panel"><div class="dh"><span class="av"><img src="${DOLO_IMG}" alt="Dolo 650 pack"></span><div><h1>Dolo 650 Tablet</h1><div class="c">Paracetamol 650 mg</div><div style="margin-top:10px;display:flex;gap:8px"><span class="gtag">No prescription needed</span><span class="ex">Tablet</span></div></div></div>
<div class="tabs"><span class="on">Overview</span><span>Cheaper brands (3)</span><span>Government price</span></div>
<div class="kv"><div><small>Form</small><b>Tablet</b></div><div><small>Pack</small><b>15 tablets</b></div><div><small>Release</small><b>Immediate</b></div><div><small>Strength</small><b>650 mg</b></div></div></section>
<section class="panel" style="margin-top:20px"><div class="ph"><h2>Cheaper brands with the same composition</h2><span class="ex">Sorted by price per tablet</span></div><div class="rank">${o3rank()}</div><div class="fn">Green: both prices checked within 30 days. Dashed amber: estimate from the government list price.</div></section>
<div class="notice">${ic('info')}<span>${DISCLAIMER}</span></div></div>
<aside><section class="panel side2"><div class="body"><small style="color:var(--muted);font-weight:700">Price</small><div class="big">₹25.18</div><div style="color:var(--muted)">₹1.68 per tablet · 15 tablets</div><div class="ok">${ic('check')}PharmEasy, checked 16 Nov 2026</div><a class="btn">Find a pharmacy near me</a><a class="btn out">View on PharmEasy</a></div></section>
<section class="panel" style="margin-top:20px"><div class="body" style="padding:20px"><b style="display:block;margin-bottom:6px">Biggest saving</b><div style="font-size:15px">Reximol 650 at <b>₹0.87</b> a tablet</div><div style="color:var(--green);font-weight:800;font-size:28px;margin-top:6px">48% less</div><small style="color:var(--muted)">Both prices checked 16 Nov 2026</small></div></section></aside></div>
</main></div>`;

const OPTS = [
  { k: '1-clinical', name: 'Option 1 · Clinical ledger', fonts: 'family=Geist:wght@400;500;600;700', css: o1css, pages: { home: o1home, search: o1search, detail: o1detail } },
  { k: '2-retail', name: 'Option 2 · Retail pharmacy', fonts: 'family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700&family=Onest:wght@400;500;600;700', css: o2css, pages: { home: o2home, search: o2search, detail: o2detail } },
  { k: '3-workspace', name: 'Option 3 · Health workspace', fonts: 'family=Manrope:wght@500;600;700;800', css: o3css, pages: { home: o3home, search: o3search, detail: o3detail } },
];
for (const o of OPTS) for (const [p, body] of Object.entries(o.pages)) {
  fs.writeFileSync(path.join(out, `${o.k}-${p}.html`), page(`${o.name} · ${p}`, o.fonts, o.css, body));
}
console.log('built', fs.readdirSync(out).join(' '));
