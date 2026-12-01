// Rich "full pharmacy" design: home, search, detail -> .superdesign/rich/
const fs = require('fs');
const path = require('path');
const out = path.join(__dirname, 'rich');
fs.mkdirSync(out, { recursive: true });
const IMG = id => `https://onemg.gumlet.io/a_ignore,w_380,h_380,c_fit,q_auto,f_auto/${id}`;
const P = {
  dolo: IMG('ko6rsu9xwrdb7hrmmszr.jpg'), pan: IMG('rhqxp1hutcnkcdjbeapd.jpg'), allegra: IMG('f88f5978671d49a2b5d14aad3f7158ce.jpg'),
  telma: IMG('pharmacy-production-rxs%2F1739773530_tel0017_2.png'), augmentin: IMG('eluna27m2ptghojxlawz.png'), azithral: IMG('gbliwoki0x2rzz6ipnz9.jpg'),
  calpol: IMG('clpmvl3fpvnn4s3epnm6.jpg'), dolopar: IMG('xoe2swanlikn9mkfzbjg.jpg'), dolomed: IMG('f8240d2eb2c4419cbb0461a728fba6e3.jpg'), glycomet: IMG('utyaqcplcvlw6shx3lmm.jpg'),
};
const DISC = 'Same recorded ingredients and strength does not make two medicines interchangeable for you. Ask your doctor or pharmacist before switching.';
const S = (d) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
const I = {
  search: S('<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>'),
  scan: S('<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3M7 12h10"/>'),
  book: S('<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 21V5"/>'),
  chat: S('<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>'),
  check: S('<path d="m5 12 5 5 9-10"/>'),
  info: S('<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>'),
  back: S('<path d="M15 18l-6-6 6-6"/>'),
  right: S('<path d="m9 18 6-6-6-6"/>'),
  upload: S('<path d="M12 16V4M7 9l5-5 5 5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/>'),
  pill: S('<path d="M10.5 20.5 3.5 13.5a5 5 0 0 1 7-7l7 7a5 5 0 0 1-7 7z"/><path d="m8.5 8.5 7 7"/>'),
  flask: S('<path d="M9 3h6M10 3v6L4.5 18.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3"/><path d="M7 15h10"/>'),
  shield: S('<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"/><path d="m9 12 2 2 4-4"/>'),
  cal: S('<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>'),
  gov: S('<path d="M3 21h18M5 21V10M19 21V10M9 21V10M15 21V10M2 10l10-6 10 6z"/>'),
  thermo: S('<path d="M14 14.8V4a2 2 0 0 0-4 0v10.8a4 4 0 1 0 4 0z"/>'),
  wind: S('<path d="M3 8h11a3 3 0 1 0-3-3M3 12h16a3 3 0 1 1-3 3M3 16h7"/>'),
  flame: S('<path d="M12 22c4 0 7-3 7-7 0-4-3-6-4-10-2 2-3 4-3 6-1-1-2-2-2-4-2 2-5 5-5 8 0 4 3 7 7 7z"/>'),
  drop: S('<path d="M12 3s7 7.5 7 12a7 7 0 0 1-14 0c0-4.5 7-12 7-12z"/>'),
  heart: S('<path d="M20.8 5.6a5.5 5.5 0 0 0-7.8 0L12 6.6l-1-1a5.5 5.5 0 0 0-7.8 7.8l8.8 8.8 8.8-8.8a5.5 5.5 0 0 0 0-7.8z"/>'),
  flower: S('<circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M5 19l3-3M16 8l3-3"/>'),
  bolt: S('<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>'),
  bug: S('<rect x="7" y="8" width="10" height="12" rx="5"/><path d="M12 8V5M9 4l1.5 2M15 4l-1.5 2M3 13h4M17 13h4M4 19l3-2M20 19l-3-2"/>'),
  map: S('<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>'),
  ext: S('<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>'),
  plus: S('<path d="M12 5v14M5 12h14"/>'),
  doc: S('<path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>'),
};
const ic = (k, c = 'ic') => `<span class="${c}" aria-hidden="true">${I[k]}</span>`;

const css = `
*{box-sizing:border-box}html,body{margin:0}
:root{--teal:#0F4C5C;--teal-2:#14617A;--teal-d:#0A3743;--sage:#EEF3EF;--sage-2:#E2EBE5;--mint:#D8EDE1;--ink:#142024;--ink-2:#33413F;--muted:#5E6B6E;--line:#E2E8E4;--mari:#F2A93B;--mari-bg:#FDF1DD;--green:#1F8A4C;--green-bg:#E3F3E8;--amber:#B26B00;--red:#C8102E}
body{font-family:Onest,system-ui,sans-serif;color:var(--ink);background:#fff;font-size:15px;-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums}
a{color:inherit;text-decoration:none}input,button{font:inherit}
h1,h2,h3,.d{font-family:"Bricolage Grotesque",sans-serif;letter-spacing:-.02em}
.ic{display:inline-flex;width:18px;height:18px;flex:none}.ic svg{width:100%;height:100%}
.w{max-width:1312px;margin:0 auto;padding:0 32px}
/* utility + header */
.util{background:var(--teal-d);color:#CFE0DD;font-size:13px}.util .w{display:flex;justify-content:space-between;height:36px;align-items:center}.util b{color:#fff;font-weight:600}
.head{border-bottom:1px solid var(--line);background:#fff}
.hrow{display:flex;align-items:center;gap:32px;height:76px}
.logo{display:flex;gap:10px;align-items:center;font-family:"Bricolage Grotesque";font-weight:700;font-size:22px;color:var(--teal)}
.cross{width:34px;height:34px;border-radius:10px;background:var(--teal);display:grid;place-items:center}.cross:after{content:"";width:18px;height:18px;background:var(--mari);clip-path:polygon(33% 0,67% 0,67% 33%,100% 33%,100% 67%,67% 67%,67% 100%,33% 100%,33% 67%,0 67%,0 33%,33% 33%)}
.hsearch{flex:1;display:flex;align-items:center;gap:10px;height:48px;border:1.5px solid var(--line);border-radius:12px;padding:0 6px 0 16px;color:var(--muted);max-width:640px}
.hsearch span.t{flex:1}.hsearch .go{height:36px;padding:0 16px;border-radius:8px;background:var(--teal);color:#fff;font-weight:600;display:flex;align-items:center}
.hlinks{display:flex;gap:22px;margin-left:auto;font-weight:600;color:var(--ink-2);align-items:center}.hlinks a{display:flex;gap:7px;align-items:center}
.nav{display:flex;gap:6px;height:48px;align-items:center}.nav a{padding:8px 14px;border-radius:8px;font-weight:500;color:var(--ink-2);display:flex;gap:7px;align-items:center}.nav a.on{background:var(--sage);color:var(--teal);font-weight:600}.nav .ic{width:17px;height:17px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:50px;padding:0 24px;border-radius:12px;background:var(--teal);color:#fff;font-weight:600;border:0;white-space:nowrap}
.btn.o{background:#fff;color:var(--teal);border:1.5px solid var(--teal)}.btn.s{height:40px;padding:0 16px;border-radius:10px;font-size:14px}
.btn.m{background:var(--mari);color:var(--ink)}
/* home hero */
.hero{padding:28px 0 0}
.hbox{background:var(--sage);border-radius:28px;display:grid;grid-template-columns:1fr 600px;gap:32px;padding:56px 56px 56px 64px;position:relative;overflow:hidden}
.hbox:before{content:"";position:absolute;right:-80px;top:-120px;width:420px;height:420px;border-radius:50%;background:var(--mint);opacity:.7}
.hbox>*{position:relative}
.kick{display:inline-flex;gap:8px;align-items:center;background:#fff;border-radius:999px;padding:6px 14px 6px 8px;font-weight:600;font-size:14px;color:var(--teal);margin-bottom:22px}.kick .dot{width:22px;height:22px;border-radius:50%;background:var(--green-bg);color:var(--green);display:grid;place-items:center}.kick .dot .ic{width:13px;height:13px}
h1{font-size:68px;line-height:1;margin:0 0 20px;font-weight:700}
.lead{font-size:19px;line-height:1.55;color:var(--ink-2);max-width:30em;margin:0 0 28px}
.bigsearch{display:flex;align-items:center;background:#fff;border-radius:16px;padding:8px 8px 8px 20px;max-width:600px;box-shadow:0 2px 0 var(--sage-2)}
.bigsearch input{flex:1;border:0;outline:0;font-size:17px;background:none;padding:0 10px}.bigsearch .ic{color:var(--muted)}
.or{display:flex;gap:14px;align-items:center;margin-top:16px;flex-wrap:wrap}.or .chip{background:#fff;border-radius:999px;padding:8px 14px;font-weight:500;font-size:14px}
.or .scanlink{display:flex;gap:8px;align-items:center;font-weight:600;color:var(--teal);margin-left:6px}
.stage{display:grid;grid-template-columns:1fr 1fr;gap:16px;align-content:center}
.pcard{background:#fff;border-radius:20px;padding:18px;box-shadow:0 1px 0 var(--sage-2)}
.pcard .ph{height:150px;display:grid;place-items:center;background:#fff}.pcard img{max-height:140px;max-width:100%}
.pcard b{display:block;font-family:"Bricolage Grotesque";font-size:19px;margin-top:6px}.pcard small{color:var(--muted);display:block}
.pcard .pr{display:flex;justify-content:space-between;align-items:baseline;margin-top:12px}.pcard .pr strong{font-family:"Bricolage Grotesque";font-size:26px}.pcard .pr span{color:var(--muted);font-size:13px}
.pcard.alt{outline:2px solid var(--green)}
.notile{height:150px;display:grid;place-items:center;background:var(--sage);border-radius:14px}
.carton{width:160px;height:96px;border:1.5px solid var(--ink);border-radius:4px;background:#fff;display:flex;flex-direction:column;justify-content:center;padding:0 14px;overflow:hidden}
.carton:before{content:"";height:9px;margin:0 -14px 12px;background:#5C8FD6}.carton b{font-family:"Bricolage Grotesque";font-size:20px;line-height:1;margin:0}.carton small{color:var(--muted);font-size:11px;margin-top:5px}
.verdict{grid-column:1/-1;display:flex;align-items:center;gap:16px;background:var(--green);color:#fff;border-radius:18px;padding:16px 20px}
.verdict .big{font-family:"Bricolage Grotesque";font-size:30px;font-weight:700;line-height:1}.verdict p{margin:0;font-size:14px;opacity:.92;line-height:1.4}
.verdict .vs{margin-left:auto;text-align:right;font-weight:600}.verdict .vs s{opacity:.7;font-weight:400}
/* trust strip */
.trust{display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--line);border-radius:20px;margin-top:20px}
.trust>div{display:flex;gap:14px;align-items:center;padding:20px 22px}.trust>div+div{border-left:1px solid var(--line)}
.trust .ic{width:44px;height:44px;padding:11px;border-radius:12px;background:var(--sage);color:var(--teal)}
.trust b{display:block;font-family:"Bricolage Grotesque";font-size:20px}.trust span{color:var(--muted);font-size:13px;line-height:1.35;display:block}
/* sections */
.sec{padding:72px 0 0}.sh{display:flex;justify-content:space-between;align-items:flex-end;margin-bottom:24px}
.sh h2{font-size:38px;margin:0 0 6px;font-weight:700}.sh p{margin:0;color:var(--muted);font-size:16px}.sh a{font-weight:600;color:var(--teal);display:flex;gap:4px;align-items:center}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.step{border:1px solid var(--line);border-radius:22px;padding:26px;position:relative}
.step .n{font-family:"Bricolage Grotesque";font-weight:700;font-size:15px;color:var(--teal);background:var(--sage);border-radius:999px;width:34px;height:34px;display:grid;place-items:center}
.step h3{font-size:22px;margin:18px 0 8px}.step p{margin:0;color:var(--muted);line-height:1.55}
.step .vis{margin-top:20px;background:var(--sage);border-radius:14px;padding:14px;font-size:13px}
.vis .row{display:flex;justify-content:space-between;align-items:center;background:#fff;border-radius:10px;padding:9px 12px;margin-top:6px}
.vis .row:first-child{margin-top:0}.vis .ok{color:var(--green);font-weight:700;display:flex;gap:4px;align-items:center}.vis .ok .ic{width:14px;height:14px}
.prods{display:grid;grid-template-columns:repeat(4,1fr);gap:18px}
.prod{border:1px solid var(--line);border-radius:20px;overflow:hidden;display:flex;flex-direction:column;background:#fff}
.prod .im{height:190px;display:grid;place-items:center;position:relative;border-bottom:1px solid var(--line)}.prod .im img{max-height:160px;max-width:80%}
.save{position:absolute;top:12px;left:12px;background:var(--green);color:#fff;font-weight:700;font-size:13px;border-radius:999px;padding:5px 11px}
.rxb{position:absolute;top:12px;right:12px;background:#fff;color:var(--red);border:1px solid #F3C2C9;font-weight:700;font-size:11px;border-radius:6px;padding:2px 7px}
.prod .bd{padding:16px 18px;flex:1}.prod b{font-family:"Bricolage Grotesque";font-size:19px;display:block}.prod .c{color:var(--muted);font-size:13.5px;margin:3px 0 12px}
.prod .pp{display:flex;align-items:baseline;gap:8px}.prod .pp strong{font-size:21px;font-family:"Bricolage Grotesque"}.prod .pp span{color:var(--muted);font-size:13px}
.prod .ft{padding:12px 18px;border-top:1px solid var(--line);display:flex;justify-content:space-between;font-size:13px;color:var(--muted);align-items:center}.prod .ft a{color:var(--teal);font-weight:600}
.scanband{display:grid;grid-template-columns:520px 1fr;gap:56px;background:var(--teal);color:#fff;border-radius:28px;padding:48px 56px;align-items:center}
.rxsheet{background:#FFFDF8;color:var(--ink);border-radius:8px;padding:24px 26px;transform:rotate(-2deg);box-shadow:0 18px 40px -18px rgba(0,0,0,.45);font-size:14px;position:relative}
.rxsheet .hdr{display:flex;justify-content:space-between;border-bottom:2px solid var(--ink);padding-bottom:10px;margin-bottom:12px}
.rxsheet .hdr b{font-family:"Bricolage Grotesque";font-size:18px}.rxsheet .hdr span{color:var(--muted);font-size:12px;text-align:right}
.rxsheet .rx{font-family:"Bricolage Grotesque";font-size:30px;font-weight:700;color:var(--teal);margin-bottom:6px}
.rxline{display:flex;justify-content:space-between;align-items:center;padding:9px 10px;border-radius:8px;margin:4px -10px;font-family:"Segoe Print","Bradley Hand",cursive}
.rxline.hit{background:var(--mari-bg);outline:1.5px solid var(--mari)}.rxline .tag{font-family:Onest;font-size:12px;font-weight:700;color:var(--green);background:var(--green-bg);border-radius:6px;padding:2px 8px}
.rxsheet .sig{margin-top:16px;text-align:right;font-family:"Segoe Print",cursive;color:var(--muted)}
.scanband h2{font-size:40px;margin:0 0 12px}.scanband p{opacity:.85;line-height:1.6;font-size:17px;margin:0 0 22px}
.sl{list-style:none;padding:0;margin:0 0 28px;display:grid;gap:12px}.sl li{display:flex;gap:12px;align-items:center}.sl .ic{width:26px;height:26px;padding:5px;border-radius:50%;background:rgba(255,255,255,.14);color:var(--mari)}
.conds{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.cond{display:flex;gap:14px;align-items:center;border:1px solid var(--line);border-radius:16px;padding:16px 18px}
.cond .ic{width:46px;height:46px;padding:12px;border-radius:14px;background:var(--sage);color:var(--teal)}.cond b{display:block;font-weight:600;font-size:16px}.cond>span>span{color:var(--muted);font-size:13px}
.cond:nth-child(4n+2) .ic{background:var(--mari-bg);color:var(--amber)}.cond:nth-child(4n+3) .ic{background:#E7EEF9;color:#2E5AAC}.cond:nth-child(4n+4) .ic{background:#F6E7EA;color:#A3243B}
.ja{display:grid;grid-template-columns:1fr 1fr;gap:0;border-radius:28px;overflow:hidden;border:1px solid var(--line)}
.ja .l{background:var(--mari-bg);padding:44px 48px}.ja .l h2{font-size:34px;margin:0 0 12px}.ja .l p{color:var(--ink-2);line-height:1.6;margin:0 0 20px}
.ja .r{padding:36px 40px}
.jrow{display:grid;grid-template-columns:1fr 90px 90px 110px;gap:10px;align-items:center;padding:13px 0;border-bottom:1px solid var(--line);font-size:14px}.jrow.h{color:var(--muted);font-size:12.5px;font-weight:600;padding-top:0}
.jrow b{font-weight:600}.jrow .e{color:var(--amber);border:1.5px dashed var(--amber);border-radius:6px;padding:2px 8px;font-weight:700;font-size:12.5px;justify-self:end}
.faq{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.q{border:1px solid var(--line);border-radius:16px;padding:20px 22px}.q b{display:flex;justify-content:space-between;font-size:16.5px;font-weight:600}.q p{margin:10px 0 0;color:var(--muted);line-height:1.55}.q .ic{color:var(--teal)}
.foot{margin-top:80px;background:var(--teal-d);color:#CFE0DD}
.fgrid{display:grid;grid-template-columns:1.4fr 1fr 1fr 1fr;gap:40px;padding:56px 0 40px}
.foot .logo{color:#fff;display:flex}.foot p{line-height:1.6;font-size:14px;margin:14px 0 0;max-width:30em}
.foot h4{color:#fff;margin:0 0 14px;font-size:15px}.foot a{display:block;margin-bottom:10px;font-size:14px}
.fbot{border-top:1px solid rgba(255,255,255,.12);padding:20px 0;font-size:13px;display:flex;justify-content:space-between}
/* search page */
.crumb{display:flex;gap:6px;align-items:center;color:var(--muted);font-size:14px;padding:18px 0}.crumb .ic{width:14px;height:14px}
.slay{display:grid;grid-template-columns:260px 1fr;gap:28px}
.fil{border:1px solid var(--line);border-radius:18px;padding:6px 18px;align-self:start}
.fg{padding:16px 0;border-bottom:1px solid var(--line)}.fg:last-child{border:0}.fg h4{margin:0 0 10px;font-size:14px}
.cb{display:flex;gap:10px;align-items:center;padding:5px 0;font-size:14px;color:var(--ink-2)}.cb i{width:18px;height:18px;border:1.5px solid #B9C4BE;border-radius:5px;flex:none}.cb i.on{background:var(--teal);border-color:var(--teal);position:relative}.cb i.on:after{content:"";position:absolute;left:5px;top:1px;width:5px;height:10px;border:solid #fff;border-width:0 2px 2px 0;transform:rotate(45deg)}
.cb em{margin-left:auto;font-style:normal;color:var(--muted);font-size:12px}
.meta{display:flex;justify-content:space-between;align-items:center;margin-bottom:16px}.meta h1{font-size:30px;margin:0}.meta span{color:var(--muted)}
.sort{border:1.5px solid var(--line);border-radius:10px;padding:8px 14px;font-weight:500;font-size:14px}
.best{border:2px solid var(--teal);border-radius:24px;overflow:hidden}
.btop{display:grid;grid-template-columns:200px 1fr 220px;gap:24px;padding:22px 24px;align-items:center}
.btop .im{height:160px;display:grid;place-items:center;border:1px solid var(--line);border-radius:16px}.btop img{max-height:140px;max-width:90%}
.lbl{display:inline-flex;gap:6px;align-items:center;font-size:12.5px;font-weight:700;color:var(--teal);background:var(--sage);border-radius:6px;padding:3px 9px}
.btop h2{font-size:30px;margin:8px 0 4px}.btop .c{color:var(--muted)}
.chips2{display:flex;gap:6px;margin-top:12px;flex-wrap:wrap}.chips2 span{border:1px solid var(--line);border-radius:999px;padding:4px 10px;font-size:13px;color:var(--ink-2)}.chips2 .g{background:var(--green-bg);border-color:var(--green-bg);color:var(--green);font-weight:600}
.bprice{text-align:right}.bprice strong{font-family:"Bricolage Grotesque";font-size:36px;display:block}.bprice span{color:var(--muted);font-size:14px;display:block}.bprice .chk{color:var(--green);font-weight:600;font-size:13px;margin-top:8px;display:flex;gap:5px;justify-content:flex-end;align-items:center}.bprice .chk .ic{width:14px;height:14px}
.bcmp{background:var(--sage);padding:20px 24px}
.bcmp h3{margin:0 0 14px;font-size:19px;display:flex;justify-content:space-between;align-items:baseline}.bcmp h3 span{font-family:Onest;font-size:13px;color:var(--muted);font-weight:500;letter-spacing:0}
.acs{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.ac{background:#fff;border-radius:16px;padding:14px;display:flex;flex-direction:column}
.ac .tile{height:70px;display:grid;place-items:center;background:var(--sage);border-radius:10px;font-family:"Bricolage Grotesque";font-weight:700;color:var(--teal);font-size:15px;text-align:center;line-height:1.1;padding:0 6px}
.ac b{margin-top:10px;font-weight:600}.ac small{color:var(--muted);font-size:12.5px}
.ac .u{display:flex;justify-content:space-between;align-items:center;margin-top:10px}.ac .u strong{font-family:"Bricolage Grotesque";font-size:24px}.ac .u em{font-style:normal;font-size:12px;color:var(--muted)}
.sv{background:var(--green);color:#fff;border-radius:999px;font-weight:700;font-size:12.5px;padding:3px 9px}.ev{color:var(--amber);border:1.5px dashed var(--amber);border-radius:999px;font-weight:700;font-size:12px;padding:2px 8px}
.bfoot{display:flex;justify-content:space-between;align-items:center;padding:14px 24px;font-size:13.5px;color:var(--muted);border-top:1px solid var(--line)}.bfoot .ic{color:var(--teal)}
.others h3{font-size:20px;margin:30px 0 12px}
.orow{display:grid;grid-template-columns:96px 1fr 150px 150px 110px;gap:18px;align-items:center;border:1px solid var(--line);border-radius:18px;padding:12px 18px 12px 12px;margin-bottom:10px}
.orow .im{height:80px;display:grid;place-items:center;border-radius:12px;background:#fff;border:1px solid var(--line)}.orow img{max-height:70px;max-width:86px}
.orow b{font-weight:600;font-size:16px}.orow .c{color:var(--muted);font-size:13.5px}.orow .p strong{font-family:"Bricolage Grotesque";font-size:20px;display:block}.orow .p span{color:var(--muted);font-size:12.5px}
.orow .ev2{font-size:12.5px;color:var(--muted);line-height:1.35}.orow .ev2 b{font-size:12.5px;color:var(--ink-2)}
.pag{display:flex;gap:6px;justify-content:center;margin:24px 0 0}.pag span{width:38px;height:38px;border-radius:10px;border:1px solid var(--line);display:grid;place-items:center;font-weight:600}.pag span.on{background:var(--teal);color:#fff;border-color:var(--teal)}
.note{display:flex;gap:10px;background:var(--sage);border-radius:14px;padding:14px 16px;color:var(--ink-2);font-size:14px;line-height:1.5;margin-top:18px}.note .ic{color:var(--teal);margin-top:1px}
/* detail */
.dl{display:grid;grid-template-columns:480px 1fr 340px;gap:36px;align-items:start}
.gal{border:1px solid var(--line);border-radius:24px;padding:24px}.gal .main{height:340px;display:grid;place-items:center}.gal .main img{max-height:300px;max-width:96%}
.gal .src{text-align:center;color:var(--muted);font-size:12.5px;margin-top:10px}
.dinfo h1{font-size:46px;margin:10px 0 6px}.dinfo .comp{font-size:18px;color:var(--ink-2)}
.dinfo .chips2 span{font-size:14px;padding:6px 12px}
.facts{display:grid;grid-template-columns:1fr 1fr;border:1px solid var(--line);border-radius:16px;margin-top:22px;overflow:hidden}
.facts div{padding:14px 18px;border-bottom:1px solid var(--line)}.facts div:nth-child(odd){border-right:1px solid var(--line)}.facts div:nth-last-child(-n+2){border-bottom:0}.facts small{display:block;color:var(--muted);font-size:12.5px}.facts b{font-weight:600}
.uses{margin-top:22px}.uses h3{font-size:18px;margin:0 0 8px}.uses p{margin:0;color:var(--ink-2);line-height:1.6}.uses .links{display:flex;gap:8px;margin-top:12px}.uses .links a{background:var(--sage);color:var(--teal);font-weight:600;border-radius:999px;padding:6px 12px;font-size:13.5px;display:flex;gap:6px;align-items:center}.uses .links .ic{width:15px;height:15px}
.buy{border:1px solid var(--line);border-radius:22px;overflow:hidden;position:sticky;top:0}
.buy .t{padding:22px}.buy .big{font-family:"Bricolage Grotesque";font-size:44px;font-weight:700;line-height:1}.buy .per{color:var(--muted);margin-top:4px}
.buy .chk{display:flex;gap:8px;align-items:center;color:var(--green);font-weight:600;font-size:14px;margin:14px 0 18px}.buy .chk .ic{width:16px;height:16px}
.buy .btn{width:100%;margin-top:8px}
.buy .best2{background:var(--green-bg);padding:18px 22px;border-top:1px solid var(--line)}.best2 small{color:var(--green);font-weight:700;display:block}.best2 b{display:block;font-size:16px;margin-top:4px}.best2 .x{font-family:"Bricolage Grotesque";font-size:30px;color:var(--green);font-weight:700;margin-top:2px}
.tabs{display:flex;gap:4px;border-bottom:1px solid var(--line);margin-top:48px}.tabs span{padding:14px 16px;font-weight:600;color:var(--muted)}.tabs span.on{color:var(--teal);box-shadow:inset 0 -2.5px 0 var(--teal)}
.ladder{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-top:24px}
.rung{border:1px solid var(--line);border-radius:20px;overflow:hidden;display:flex;flex-direction:column}
.rung .im{height:130px;display:grid;place-items:center;background:#fff;border-bottom:1px solid var(--line);position:relative}.rung .im img{max-height:110px;max-width:80%}
.rung .im .tile{width:150px;height:84px;border:1.5px solid var(--ink);border-radius:4px;display:flex;flex-direction:column;justify-content:center;padding:0 12px;overflow:hidden;background:#fff}.rung .im .tile:before{content:"";height:8px;margin:0 -12px 10px;background:var(--mari)}.rung .im .tile b{font-family:"Bricolage Grotesque";font-size:18px;line-height:1}.rung .im .tile small{color:var(--muted);font-size:10.5px;margin-top:4px}
.rung .bd{padding:16px 18px;flex:1}.rung .bd>b{font-family:"Bricolage Grotesque";font-size:20px;display:block}.rung .c{color:var(--muted);font-size:13px;margin:2px 0 14px}
.rung .u{font-family:"Bricolage Grotesque";font-size:34px;font-weight:700}.rung .u small{font-family:Onest;font-size:14px;color:var(--muted);font-weight:500}
.rung .bar{height:8px;background:var(--sage);border-radius:4px;margin:10px 0 4px;position:relative}.rung .bar i{position:absolute;inset:0 auto 0 0;border-radius:4px;background:var(--green)}.rung.est .bar i{background:repeating-linear-gradient(90deg,var(--amber) 0 6px,transparent 6px 9px)}
.rung .bar s{position:absolute;top:-4px;width:2px;height:16px;background:var(--ink)}
.rung .ft{padding:12px 18px;border-top:1px solid var(--line);display:flex;justify-content:space-between;align-items:center;font-size:13px;color:var(--muted)}
.more{display:flex;justify-content:space-between;align-items:center;border:1px dashed #B9C4BE;border-radius:16px;padding:16px 20px;margin-top:16px;color:var(--ink-2)}.more a{color:var(--teal);font-weight:600}
`;
const head = (on) => `<div class="util"><div class="w"><span>Prices from <b>PharmEasy listings</b> and the <b>Jan Aushadhi</b> government list, each shown with the date it was checked.</span><span>We compare prices. We don’t sell medicines.</span></div></div>
<header class="head"><div class="w"><div class="hrow"><a class="logo" href="#home"><span class="cross"></span>Med Finder</a>
<div class="hsearch">${ic('search')}<span class="t">Search by brand or salt, e.g. Dolo 650</span><span class="go">Search</span></div>
<div class="hlinks"><a href="#scan">${ic('upload')}Upload prescription</a></div></div>
<nav class="nav">${[['pill', 'Medicines'], ['scan', 'Scan prescription'], ['book', 'Conditions'], ['chat', 'Ask about a medicine'], ['gov', 'Jan Aushadhi prices']].map(([i, n]) => `<a class="${n === on ? 'on' : ''}" href="#${n}">${ic(i)}${n}</a>`).join('')}</nav></div></header>`;
const foot = `<footer class="foot"><div class="w"><div class="fgrid"><div><a class="logo" href="#home"><span class="cross"></span>Med Finder</a><p>Find brands with the same recorded ingredients and strength as your medicine, compared per tablet with dated prices. Information only, not medical advice.</p></div>
<div><h4>Find</h4><a href="#a">Search medicines</a><a href="#b">Scan a prescription</a><a href="#c">Jan Aushadhi prices</a><a href="#d">Conditions guide</a></div>
<div><h4>How it works</h4><a href="#e">How we match medicines</a><a href="#f">Where prices come from</a><a href="#g">Verified vs estimated savings</a><a href="#h">Restricted medicines</a></div>
<div><h4>About</h4><a href="#i">About Med Finder</a><a href="#j">Medical disclaimer</a><a href="#k">Privacy</a><a href="#l">Contact</a></div></div>
<div class="fbot"><span>© 2026 Med Finder. Not a pharmacy and not medical advice.</span><span>Product photos courtesy of the listing source.</span></div></div></footer>`;
const doc = (t, body) => `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${t}</title>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700&family=Onest:wght@400;500;600;700&display=swap" rel="stylesheet"><style>${css}</style></head><body><div>${body}</div></body></html>`;

/* HOME */
const deals = [
  { n: 'Allegra 120mg Tablet', c: 'Fexofenadine 120 mg · 10 tablets', p: '234.15', u: '23.42', s: 'up to 88% less', img: P.allegra, rx: 1, k: 3 },
  { n: 'Pan 40 Tablet', c: 'Pantoprazole 40 mg · 15 tablets', p: '146.53', u: '9.77', s: 'up to 78% less', img: P.pan, rx: 1, k: 1 },
  { n: 'Telma 40 Tablet', c: 'Telmisartan 40 mg · 15 tablets', p: '83.44', u: '5.56', s: 'up to 67% less', img: P.telma, rx: 1, k: 3 },
  { n: 'Dolo 650 Tablet', c: 'Paracetamol 650 mg · 15 tablets', p: '25.18', u: '1.68', s: 'up to 48% less', img: P.dolo, rx: 0, k: 3 },
];
const home = head('Medicines') + `<main class="w">
<section class="hero"><div class="hbox"><div>
<span class="kick"><span class="dot">${ic('check')}</span>Matched by ingredients and strength, never by name</span>
<h1>Same medicine.<br>Smaller bill.</h1>
<p class="lead">Search the brand on your strip. We show brands with the same recorded composition, priced per tablet, with the date each price was checked.</p>
<form class="bigsearch">${ic('search')}<input placeholder="e.g. Dolo 650, Pan 40, Augmentin 625"><button class="btn" type="button">Find cheaper</button></form>
<div class="or"><a class="chip" href="#1">Dolo 650</a><a class="chip" href="#2">Pan 40</a><a class="chip" href="#3">Allegra 120</a><a class="chip" href="#4">Telma 40</a><a class="scanlink" href="#5">${ic('upload')}or upload a prescription</a></div></div>
<div class="stage">
<div class="pcard"><div class="ph"><img src="${P.dolo}" alt="Dolo 650 pack"></div><b>Dolo 650</b><small>Paracetamol 650 mg · 15 tablets</small><div class="pr"><strong>₹1.68</strong><span>per tablet</span></div></div>
<div class="pcard alt"><div class="notile"><div class="carton"><b>Reximol 650</b><small>Paracetamol 650 mg</small></div></div><b>Reximol 650</b><small>Paracetamol 650 mg · 10 tablets</small><div class="pr"><strong style="color:var(--green)">₹0.87</strong><span>per tablet</span></div></div>
<div class="verdict"><div class="big">48%<br>less</div><p>Same recorded ingredients and strength.<br>Both prices checked 16 Nov 2026.</p><div class="vs">15 tablets: ₹13.05<br><s>₹25.18</s></div></div>
</div></div>
<div class="trust"><div>${ic('pill')}<div><b>3.48 lakh</b><span>medicines in the catalog</span></div></div><div>${ic('flask')}<div><b>4-point match</b><span>ingredients, strength, form and release</span></div></div><div>${ic('cal')}<div><b>Dated prices</b><span>savings shown only when both prices are recent</span></div></div><div>${ic('gov')}<div><b>3,455 Jan Aushadhi</b><span>government generic list prices</span></div></div></div></section>

<section class="sec"><div class="sh"><div><h2>How it works</h2><p>Three steps from the strip in your hand to a cheaper option to ask about.</p></div></div>
<div class="steps">
<div class="step"><span class="n">1</span><h3>Search or scan</h3><p>Type the brand, or upload a prescription and confirm each medicine we read.</p><div class="vis"><div class="row"><span>Dolo 650 Tablet</span><span class="ok">${ic('check')}Found</span></div><div class="row"><span>Pan 40 Tablet</span><span class="ok">${ic('check')}Found</span></div></div></div>
<div class="step"><span class="n">2</span><h3>We match the composition</h3><p>Only products with the same ingredients, strength, form and release type are compared.</p><div class="vis"><div class="row"><span>Paracetamol</span><span class="ok">${ic('check')}same</span></div><div class="row"><span>650 mg · tablet</span><span class="ok">${ic('check')}same</span></div></div></div>
<div class="step"><span class="n">3</span><h3>Compare per tablet</h3><p>Pack sizes differ, so every price is also shown per tablet, with where and when it was checked.</p><div class="vis"><div class="row"><span>Reximol 650</span><b>₹0.87 / tablet</b></div><div class="row"><span>Dolo 650</span><b>₹1.68 / tablet</b></div></div></div>
</div></section>

<section class="sec"><div class="sh"><div><h2>Biggest verified savings right now</h2><p>Brands with a cheaper same-composition option, both prices checked in November 2026.</p></div><a href="#all">See all ${ic('right')}</a></div>
<div class="prods">${deals.map(d => `<article class="prod"><div class="im"><img src="${d.img}" alt="${d.n} pack"><span class="save">${d.s}</span>${d.rx ? '<span class="rxb">Rx</span>' : ''}</div><div class="bd"><b>${d.n}</b><div class="c">${d.c}</div><div class="pp"><strong>₹${d.p}</strong><span>₹${d.u} per tablet</span></div></div><div class="ft"><span>${d.k} cheaper brand${d.k > 1 ? 's' : ''}</span><a href="#${d.n}">Compare</a></div></article>`).join('')}</div></section>

<section class="sec"><div class="scanband"><div class="rxsheet"><div class="hdr"><b>Dr. A. Sharma, MBBS</b><span>General physician<br>16 Nov 2026</span></div><div class="rx">Rx</div>
<div class="rxline hit"><span>Tab. Dolo 650 — 1 tab SOS</span><span class="tag">3 cheaper</span></div><div class="rxline hit"><span>Tab. Pan 40 — 1 tab before breakfast</span><span class="tag">1 cheaper</span></div><div class="rxline"><span>Tab. Augmentin 625 Duo — 1 tab BD × 5 days</span><span class="tag" style="color:var(--muted);background:var(--sage)">checking</span></div><div class="sig">Sample prescription</div></div>
<div><h2>Got a prescription? Scan it.</h2><p>Upload a clear photo or PDF. We read the printed names and strengths, you confirm each one, then compare them all at once. The file is deleted right after reading.</p>
<ul class="sl"><li>${ic('check')}Works best with printed prescriptions</li><li>${ic('check')}You approve every match before anything is compared</li><li>${ic('check')}Wrong reading? Pick the right medicine from suggestions</li></ul>
<a class="btn m" href="#scan">${ic('upload')}Upload a prescription</a></div></div></section>

<section class="sec"><div class="sh"><div><h2>Browse by condition</h2><p>Plain-language notes on symptoms, when to see a doctor, and related medicines in the catalog.</p></div><a href="#conds">All 30 conditions ${ic('right')}</a></div>
<div class="conds">${[['thermo', 'Fever', 'Viral fever, flu'], ['wind', 'Cold and cough', 'Common cold, sore throat'], ['flame', 'Acidity', 'Heartburn, gastritis'], ['drop', 'Diabetes', 'Type 2 diabetes'], ['heart', 'Blood pressure', 'Hypertension'], ['flower', 'Allergy', 'Allergic rhinitis, hives'], ['bolt', 'Pain', 'Headache, back pain'], ['bug', 'Infections', 'UTI, skin infections']].map(c => `<a class="cond" href="#${c[1]}">${ic(c[0])}<span><b>${c[1]}</b><span>${c[2]}</span></span></a>`).join('')}</div></section>

<section class="sec"><div class="ja"><div class="l"><h2>Jan Aushadhi prices, side by side</h2><p>Pradhan Mantri Bhartiya Janaushadhi Pariyojana sells generic medicines at government list prices. Where the list has the same composition, we show it next to your brand. These are list prices, so the saving is marked as an estimate.</p><a class="btn" href="#ja">${ic('gov')}Browse Jan Aushadhi prices</a></div>
<div class="r"><div class="jrow h"><span>Your brand</span><span>Brand / tab</span><span>Generic / tab</span><span></span></div>
<div class="jrow"><b>Dolo 650</b><span>₹1.68</span><span>₹1.03</span><span class="e">Est. 39% less</span></div>
<div class="jrow"><b>Pan 40</b><span>₹9.77</span><span>₹1.25</span><span class="e">Est. 87% less</span></div>
<div class="jrow"><b>Telma 40</b><span>₹5.56</span><span>₹1.24</span><span class="e">Est. 78% less</span></div>
<p style="color:var(--muted);font-size:13px;margin:14px 0 0">Jan Aushadhi list prices dated 16 Nov 2026. Availability varies by Kendra.</p></div></div></section>

<section class="sec"><div class="sh"><div><h2>Common questions</h2></div></div><div class="faq">
<div class="q"><b>Can I switch to a cheaper brand on my own? ${ic('plus')}</b><p>No. Same recorded composition is a starting point for a conversation with your doctor or pharmacist, not a substitution decision.</p></div>
<div class="q"><b>Why do some prices say “catalog price”? ${ic('plus')}</b><p>When a price has not been checked in the last 30 days we still show it, but we don’t claim a saving from it.</p></div>
<div class="q"><b>Why are some medicines not compared? ${ic('plus')}</b><p>Medicines like warfarin, thyroid tablets, inhalers, injections and extended-release products need a doctor’s judgement, so we don’t list alternatives.</p></div>
<div class="q"><b>Do you sell medicines? ${ic('plus')}</b><p>No. Med Finder compares listed prices. Buy from a licensed pharmacy.</p></div></div></section>
</main>${foot}`;

/* SEARCH */
const alts = [
  { n: 'Reximol 650', c: '10 tablets · ₹8.70', u: '0.87', s: 'Save 48%', d: 'checked 16 Nov' },
  { n: 'Nofemol 650', c: '10 tablets · ₹12.41', u: '1.24', s: 'Save 26%', d: 'checked 31 Oct' },
  { n: 'Pyracron 650', c: '10 tablets · ₹14.40', u: '1.44', s: 'Save 14%', d: 'checked 16 Nov' },
];
const others = [
  { n: 'Calpol 650mg Tablet', c: 'Paracetamol 650 mg · 15 tablets', p: '31.00', u: '2.07', img: P.calpol },
  { n: 'Dolopar 650 Tablet', c: 'Paracetamol 650 mg · 15 tablets', p: '32.00', u: '2.13', img: P.dolopar },
  { n: 'Dolomed 650mg Tablet', c: 'Paracetamol 650 mg · 15 tablets', p: '31.00', u: '2.07', img: P.dolomed },
];
const search = head('Medicines') + `<main class="w"><div class="crumb"><a href="#h">Home</a>${ic('right')}<span>Search results</span></div>
<div class="slay"><aside class="fil">
<div class="fg"><h4>Dosage form</h4>${[['Tablet', 1, 16], ['Capsule', 0, 0], ['Syrup', 0, 2], ['Drops', 0, 0], ['Injection', 0, 0]].map(([n, o, c]) => `<div class="cb"><i class="${o ? 'on' : ''}"></i>${n}</div>`).join('')}</div>
<div class="fg"><h4>Price evidence</h4><div class="cb"><i class="on"></i>Show catalog prices too</div><div class="cb"><i></i>Only prices checked in 30 days</div></div>
<div class="fg"><h4>Prescription</h4><div class="cb"><i></i>No prescription needed</div><div class="cb"><i></i>Prescription needed</div></div>
<div class="fg"><h4>Composition</h4><div class="cb"><i class="on"></i>Paracetamol 650 mg</div><div class="cb"><i></i>Paracetamol + others</div></div>
</aside>
<section><div class="meta"><div><h1>“dolo 650”</h1><span>20 products · Paracetamol 650 mg tablets first</span></div><span class="sort">Sort: Best match ▾</span></div>
<article class="best"><div class="btop"><div class="im"><img src="${P.dolo}" alt="Dolo 650 pack"></div><div><span class="lbl">${ic('check')}Best match</span><h2>Dolo 650 Tablet</h2><div class="c">Paracetamol 650 mg</div><div class="chips2"><span>Tablet</span><span>15 tablets</span><span>Immediate release</span><span class="g">No prescription needed</span></div></div>
<div class="bprice"><strong>₹25.18</strong><span>₹1.68 per tablet</span><span class="chk">${ic('check')}PharmEasy, checked 16 Nov 2026</span></div></div>
<div class="bcmp"><h3>3 cheaper brands with the same composition <span>sorted by price per tablet</span></h3><div class="acs">
${alts.map(a => `<div class="ac"><div class="tile">${a.n}</div><b>${a.n}</b><small>${a.c} · ${a.d}</small><div class="u"><strong>₹${a.u}</strong><span class="sv">${a.s}</span></div></div>`).join('')}
<div class="ac"><div class="tile" style="background:var(--mari-bg);color:var(--amber)">Jan Aushadhi</div><b>Paracetamol IP 650</b><small>15 tablets · ₹15.47 · govt list</small><div class="u"><strong>₹1.03</strong><span class="ev">Est. 39%</span></div></div></div></div>
<div class="bfoot"><span style="display:flex;gap:8px;align-items:center">${ic('info')}${DISC}</span><a class="btn s" href="#d">Open Dolo 650</a></div></article>
<div class="others"><h3>More Paracetamol 650 mg tablets</h3>
${others.map(o => `<div class="orow"><div class="im"><img src="${o.img}" alt="${o.n} pack"></div><div><b>${o.n}</b><div class="c">${o.c}</div></div><div class="p"><strong>₹${o.p}</strong><span>₹${o.u} per tablet</span></div><div class="ev2"><b>Catalog price</b><br>not checked recently, no saving claimed</div><a class="btn o s" href="#${o.n}">View</a></div>`).join('')}
<div class="orow"><div class="im" style="background:var(--sage)"><span class="lbl" style="background:#fff">Rx</span></div><div><b>Dolojoy Tablet</b><div class="c">Codeine 30 mg + Paracetamol 650 mg · 10 tablets</div></div><div class="p"><strong>₹145.00</strong><span>₹14.50 per tablet</span></div><div class="ev2"><b>Different composition</b><br>contains codeine, not compared</div><a class="btn o s" href="#j">View</a></div>
</div><div class="pag"><span class="on">1</span><span>2</span><span>${ic('right')}</span></div></section></div></main>${foot}`;

/* DETAIL */
const detail = head('Medicines') + `<main class="w"><div class="crumb"><a href="#h">Home</a>${ic('right')}<a href="#s">Search “dolo 650”</a>${ic('right')}<span>Dolo 650 Tablet</span></div>
<div class="dl"><div class="gal"><div class="main"><img src="${P.dolo}" alt="Dolo 650 pack"></div><div class="src">Pack image from the listing source. Check your own strip.</div></div>
<div class="dinfo"><span class="lbl">${ic('check')}No prescription needed</span><h1>Dolo 650 Tablet</h1><div class="comp">Paracetamol 650 mg</div>
<div class="chips2"><span>Tablet</span><span>15 tablets</span><span>Immediate release</span><span>Oral</span></div>
<div class="facts"><div><small>Composition</small><b>Paracetamol 650 mg</b></div><div><small>Pack</small><b>Strip of 15 tablets</b></div><div><small>Dosage form</small><b>Tablet</b></div><div><small>Release type</small><b>Immediate</b></div></div>
<div class="uses"><h3>What paracetamol is commonly used for</h3><p>Paracetamol is widely used for fever and mild to moderate pain such as headache and body ache. Your doctor or pharmacist will tell you the right dose for you.</p><div class="links"><a href="#f">${ic('thermo')}Fever</a><a href="#h2">${ic('bolt')}Headache</a><a href="#c">${ic('wind')}Common cold</a></div></div></div>
<aside class="buy"><div class="t"><div class="big">₹25.18</div><div class="per">₹1.68 per tablet · 15 tablets</div><div class="chk">${ic('check')}PharmEasy price, checked 16 Nov 2026</div><a class="btn" href="#m">${ic('map')}Find a pharmacy near me</a><a class="btn o" href="#p">${ic('ext')}View on PharmEasy</a></div>
<div class="best2"><small>Biggest verified saving</small><b>Reximol 650 at ₹0.87 a tablet</b><div class="x">48% less</div></div></aside></div>
<div class="tabs"><span class="on">Cheaper brands (3)</span><span>Jan Aushadhi price</span><span>More same-composition options (5)</span></div>
<div class="ladder">
${alts.map((a, i) => `<div class="rung"><div class="im"><div class="tile"><b>${a.n}</b><small>Paracetamol 650 mg</small></div></div><div class="bd"><b>${a.n}</b><div class="c">${a.c}</div><div class="u">₹${a.u} <small>a tablet</small></div><div class="bar"><i style="width:${(+a.u / 1.68 * 100).toFixed(0)}%"></i></div></div><div class="ft"><span>${a.d.replace('checked', 'Checked')} 2026</span><span class="sv">${a.s}</span></div></div>`).join('')}
<div class="rung est"><div class="im" style="background:var(--mari-bg)"><div class="tile"><b>Paracetamol IP 650</b><small>Jan Aushadhi generic</small></div></div><div class="bd"><b>Paracetamol Tablets IP 650</b><div class="c">15 tablets · ₹15.47 · government list</div><div class="u">₹1.03 <small>a tablet</small></div><div class="bar"><i style="width:61%"></i></div></div><div class="ft"><span>Govt list, 16 Nov 2026</span><span class="ev">Est. 39%</span></div></div></div>
<div class="more"><span>5 more brands share this composition, but their prices haven’t been checked recently, so no saving is claimed.</span><a href="#more">Show them</a></div>
<div class="note">${ic('info')}<span>${DISC} Bars show price per tablet against Dolo 650 (₹1.68).</span></div></main>${foot}`;

for (const [n, b] of Object.entries({ home, search, detail })) fs.writeFileSync(path.join(out, `rich-${n}.html`), doc(`Med Finder · ${n}`, b));
console.log('ok');
