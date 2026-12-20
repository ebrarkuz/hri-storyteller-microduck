"use strict";
// Experimenter area (/): PIN login, participant list, one participant's results,
// gesture vs static comparison. Data comes from screen/results.py.

const app = document.getElementById("app");
const tip = document.getElementById("tip");
const COND = { gesture: "hareketli", static: "hareketsiz" };
const COLOR = { gesture: "#257de0", static: "#f47230" };
const INK = "#191919", INK2 = "#666666", GRID = "#e7e7e7", AXIS = "#c2c2c2";
const GOOD = "#0aac23", CRITICAL = "#dc3c3d";
const SVGNS = "http://www.w3.org/2000/svg";

// ---------- helpers ----------
function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2).toLowerCase(), v);
    else if (k === "class") el.className = v;
    else if (k === "style") el.style.cssText = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}

function s(tag, attrs, ...kids) {
  const el = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v !== null && v !== undefined) el.setAttribute(k, v);
  for (const kid of kids.flat()) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}

const num = (v, d = 1) => (v === null || v === undefined ? "–"
  : Number(v).toLocaleString("tr-TR", { minimumFractionDigits: d, maximumFractionDigits: d }));
const pct = (v) => (v === null || v === undefined ? "–" : `%${Math.round(v * 100)}`);
const when = (iso) => (iso ? new Date(iso).toLocaleString("tr-TR", {
  day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "–");
const key = (condition, text) => h("span", { class: `key ${condition}` }, text ?? COND[condition]);
const statusPill = (st) => h("span", { class: "pill " + (st === "bitti" ? "done" : st === "durduruldu" ? "stop" : "") }, st);
const PREF = { gesture: "hareketli", static: "hareketsiz", same: "eşit" };
const TIP_LABEL = { hareket: "hareket anı", hareketsiz: "hareketsiz an", neden: "neden", sira: "sıra", anafikir: "ana fikir" };

async function api(path) {
  const r = await fetch(path);
  if (r.status === 401) { login(); throw new Error("login"); }
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || `HTTP ${r.status}`);
  return r.json();
}

function showTip(evt, nodes) {
  tip.replaceChildren(...nodes);
  tip.hidden = false;
  const pad = 14, w = tip.offsetWidth, ht = tip.offsetHeight;
  let x = evt.clientX + pad, y = evt.clientY + pad;
  if (x + w > innerWidth - 8) x = evt.clientX - pad - w;
  if (y + ht > innerHeight - 8) y = evt.clientY - pad - ht;
  tip.style.left = `${x}px`;
  tip.style.top = `${y}px`;
}
const hideTip = () => { tip.hidden = true; };
const tipRow = (color, value, label) => h("div", { class: "r" },
  color ? h("i", { style: `--c:${color}` }) : null, h("span", { class: "v" }, value), h("span", { class: "k" }, label));

function table(headers, rows, numeric = []) {
  return h("table", {},
    h("thead", {}, h("tr", {}, headers.map((t, i) => h("th", { class: numeric.includes(i) ? "n" : null }, t)))),
    h("tbody", {}, rows.map((r) => h("tr", {}, r.map((c, i) => h("td", { class: numeric.includes(i) ? "n" : null }, c))))));
}

// ---------- login / routing ----------
function login() {
  document.getElementById("top").hidden = true;
  const pin = h("input", { type: "password", inputmode: "numeric", autocomplete: "off", "aria-label": "PIN" });
  const err = h("p", { class: "error" });
  const go = async () => {
    const r = await fetch("/api/admin/login", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ pin: pin.value }),
    });
    if (r.ok) return route();
    err.textContent = "PIN yanlış.";
    pin.value = "";
    pin.focus();
  };
  pin.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
  app.replaceChildren(h("div", { class: "card login" },
    h("h1", {}, "Deneyci bölümü"),
    h("p", { class: "muted" }, "PIN, sunucuyu başlatan terminalde ve data/admin_pin.txt dosyasında yazar."),
    pin, err, h("button", { class: "primary", onclick: go }, "Giriş")));
  pin.focus();
}

async function route() {
  hideTip();
  const me = await (await fetch("/api/admin/me")).json();
  if (!me.authed) return login();
  document.getElementById("top").hidden = false;
  const hash = location.hash || "#/";
  const page = hash.startsWith("#/karsilastirma") ? "compare" : "list";
  document.querySelectorAll("[data-nav]").forEach((a) => a.classList.toggle("active", a.dataset.nav === page));
  app.replaceChildren(h("p", { class: "muted" }, "Yükleniyor… (ilk açılışta kamera kayıtları okunur, birkaç saniye sürebilir)"));
  try {
    const m = hash.match(/^#\/katilimci\/([A-Za-z0-9_-]+)$/);
    if (m) await detailPage(m[1]);
    else if (page === "compare") await comparePage(hash.endsWith("/hepsi"));
    else await listPage();
    window.scrollTo(0, 0);
  } catch (e) {
    if (e.message !== "login") {
      app.replaceChildren(h("div", { class: "card" }, h("h2", {}, "Bir sorun oluştu"), h("p", {}, String(e.message || e)),
        h("p", { class: "muted" }, "Sunucunun açık olduğunu kontrol edip sayfayı yenileyin.")));
    }
  }
}

document.getElementById("lock").addEventListener("click", async () => {
  await fetch("/api/admin/lock", { method: "POST" });
  login();
});
window.addEventListener("hashchange", route);

// Correct answers without the main-idea question (H1 total in v4); older
// sessions without question types show their plain total.
function score(x) {
  if (x.quiz_main !== null && x.quiz_main !== undefined && x.by_tip && x.by_tip.anafikir) {
    return `${x.quiz_main}/${x.quiz_main_total} doğru`;
  }
  return x.quiz_correct === null || x.quiz_correct === undefined ? "quiz yok" : `${x.quiz_correct}/${x.quiz_total} doğru`;
}

// ---------- participant list ----------
function videoCell(session) {
  if (!session) return "–";
  const a = session.attention;
  return [
    h("span", {}, `Hikâye ${session.story} · `, score(session)),
    h("span", { class: "sub" }, `canlılık ${num(session.animacy)} · sevimlilik ${num(session.likeability)} · ekran ${a ? pct(a.screen_ratio) : "–"}`),
  ];
}

async function listPage() {
  const data = await api("/api/admin/participants");
  const people = data.participants;
  const inStudy = people.filter((p) => p.study_code && p.status === "bitti").length;
  const rows = people.map((p) => {
    const by = (c) => p.sessions.find((x) => x.condition === c);
    const cam = p.camera.skipped ? "kamerasız" : !p.camera.log ? "yok"
      : p.camera.calibrated ? "✓ var" : "var, kalibrasyon yok";
    const tr = h("tr", { class: "link", tabindex: "0", onclick: () => { location.hash = `#/katilimci/${p.file_id}`; } },
      h("td", {}, h("strong", {}, p.participant), p.study_code ? null : h("span", { class: "sub" }, "deneme")),
      h("td", { class: "num" }, when(p.started_at)),
      h("td", {}, p.group || "–", h("span", { class: "sub" }, p.experimenter || "")),
      h("td", {}, statusPill(p.status)),
      h("td", {}, videoCell(by("gesture"))),
      h("td", {}, videoCell(by("static"))),
      h("td", {}, PREF[p.preference] || "–"),
      h("td", {}, cam),
      h("td", {}, p.warnings.length ? h("span", { title: p.warnings.join("\n") }, `⚠ ${p.warnings.length}`) : ""));
    tr.addEventListener("keydown", (e) => { if (e.key === "Enter") tr.click(); });
    return tr;
  });
  app.replaceChildren(
    h("div", { class: "headline" },
      h("div", {}, h("h1", {}, "Katılımcılar"),
        h("p", { class: "muted" }, `${people.length} kayıt · analize girecek (P ile başlayan, tamamlanmış): ${inStudy}`))),
    h("div", { class: "card" }, people.length === 0
      ? h("p", { class: "muted" }, "Henüz kayıt yok. “Yeni deney başlat” ile ilk oturumu açın.")
      : h("table", {},
        h("thead", {}, h("tr", {}, ["Kod", "Tarih", "Grup", "Durum"].map((t) => h("th", {}, t)),
          h("th", {}, key("gesture", "Hareketli video")), h("th", {}, key("static", "Hareketsiz video")),
          ["Tercih", "Kamera", "Uyarı"].map((t) => h("th", {}, t)))),
        h("tbody", {}, rows))),
    data.unlinked_logs.length ? h("details", { class: "card" },
      h("summary", {}, `Hiçbir cevap kaydıyla eşleşmeyen kamera kayıtları (${data.unlinked_logs.length})`),
      h("ul", {}, data.unlinked_logs.map((n) => h("li", { class: "num" }, n)))) : "");
}

// ---------- one participant ----------
function tile(label, value, unit = "") {
  return h("div", { class: "tile" }, h("div", { class: "label" }, label),
    h("div", { class: "value" }, value, unit ? h("small", {}, ` ${unit}`) : null));
}

function godspeedRows(items) {
  return items.map((it) => h("div", { class: "scale5" },
    h("span", { class: "l" }, it.left),
    h("span", { class: "dots", title: `${it.value} / 5` },
      [1, 2, 3, 4, 5].map((v) => h("span", { class: v === it.value ? "on" : null }))),
    h("span", { class: "r" }, it.right)));
}

async function detailPage(fileId) {
  const d = await api(`/api/admin/participant/${encodeURIComponent(fileId)}`);
  const order = d.sessions.map((x) => `${x.story} ${COND[x.condition]}`).join(" → ");
  const parts = [
    h("p", {}, h("a", { href: "#/" }, "← Katılımcılar")),
    h("div", { class: "headline" }, h("div", {},
      h("h1", {}, d.participant, " ", statusPill(d.status)),
      h("p", { class: "muted num" }, `${when(d.started_at)} · ${d.group}: ${order} · deneyci ${d.experimenter}`))),
  ];
  if (d.warnings.length) parts.push(h("ul", { class: "warnings" }, d.warnings.map((w) => h("li", {}, w))));

  const cal = d.calibration || {};
  parts.push(h("div", { class: "two" },
    h("div", { class: "card" }, h("h2", {}, "Katılımcı"),
      table(["Soru", "Cevap"], [...d.demographics.map((x) => [x.q, x.a || "–"]),
        ["Hangi anlatımı daha çok beğendi", d.preference_answer ? `${d.preference_answer} (${PREF[d.preference] || "–"})` : "–"],
        ["Neden / yorum", d.comment || "–"],
        ...d.closing.map((x) => [x.q, x.a || "–"])])),
    h("div", { class: "card" }, h("h2", {}, "Kamera"),
      table(["", ""], [
        ["Kamera kaydı", d.camera.log || (d.camera.skipped ? "kamerasız devam edildi" : "bulunamadı")],
        ["Eşleştirme", d.camera.matched_by === "kod" ? "aynı kod" : d.camera.matched_by === "saat" ? "başlama saatine göre" : "–"],
        ["Kalibrasyon", d.camera.calibrated ? "✓ başarılı" : "yok"],
        ["Kalibrasyon denemesi", cal.calibration_attempts ?? "–"],
        ["Mola", d.break_s ? `${d.break_s} sn` : "–"]]))));

  for (const x of d.sessions) parts.push(sessionCard(x));
  app.replaceChildren(...parts);
}

function sessionCard(x) {
  const a = x.attention;
  const tips = x.by_tip || {};
  const main = tips.anafikir;
  const tiles = [
    main ? tile("Doğru cevap, ana fikir hariç", x.quiz_main, `/ ${x.quiz_main_total}`)
      : tile("Doğru cevap", x.quiz_correct ?? "–", x.quiz_total ? `/ ${x.quiz_total}` : ""),
    ...Object.entries(TIP_LABEL).filter(([t]) => tips[t]).map(([t, label]) =>
      (t === "anafikir" ? tile("Ana fikir", tips[t][0] === tips[t][1] ? "✓ doğru" : "✗ yanlış")
        : tile(`Doğru: ${label}`, tips[t][0], `/ ${tips[t][1]}`))),
    tile("Canlılık", num(x.animacy), "/ 5"),
    tile("Sevimlilik", num(x.likeability), "/ 5"),
    tile("Ne kadar hareket etti", x.movement ?? "–", "/ 5"),
  ];
  if (x.condition === "gesture") tiles.push(tile("Hareket–anlatım uyumu", x.fit ?? "–", "/ 5"));
  if (x.effort !== null && x.effort !== undefined) tiles.push(tile("Zihinsel çaba", x.effort, "/ 9"));
  if (x.interest !== null && x.interest !== undefined) tiles.push(tile("İlgi", x.interest, "/ 7"));
  if (a) {
    tiles.push(tile("Ekrana bakma, tüm video", pct(a.screen_ratio)),
      tile("Ekrana bakma, jest anlarında", pct(a.window_ratio)),
      tile("Bakışı kaçırma", a.lookaways, "kez"),
      tile("Yüzün görüldüğü süre", pct(a.face_share)));
  }
  const card = h("div", { class: "card" },
    h("h2", {}, `${x.session}. video · Hikâye ${x.story} · `, key(x.condition)),
    h("div", { class: "tiles" }, tiles));

  if (a && a.face_share < a.min_face_share) {
    card.append(h("p", { class: "bad" }, `⚠ Yüz sürenin yalnızca ${pct(a.face_share)} kadarında görüldü; `
      + `Musab'ın analizi bu oturumu dışarıda bırakır (eşik ${pct(a.min_face_share)}).`));
  }
  if (a && a.series) {
    const points = smooth(a.series.filter((p) => p.t >= 0).map((p) => ({ t: p.t, v: p.facing * 100 })));
    const xMax = Math.max(Math.ceil(a.duration), ...points.map((p) => p.t));
    const marks = x.quiz.filter((q) => q.time !== null && q.time !== undefined)
      .map((q) => ({ t: q.time, ok: q.correct === 1, label: `${q.id}: ${q.q}` }));
    card.append(
      h("h3", {}, "Ekrana bakma, saniye saniye"),
      h("div", { class: "legend" },
        h("span", { class: `key line ${x.condition}` }, "ekrana bakılan oran (5 sn kayan ortalama)"),
        h("span", { class: "key band" }, x.condition === "gesture" ? "Pıtır'ın hareket ettiği anlar" : "hareketli videoda Pıtır'ın hareket ettiği anlar (bu videoda durdu)"),
        marks.length ? h("span", {}, "● sorulan anlar: ✓ doğru, ✗ yanlış") : null),
      lineChart({
        lines: [{ name: "ekrana bakma", color: COLOR[x.condition], points }],
        xMax, bands: x.gestures, marks,
      }),
      h("details", {}, h("summary", {}, "Tablo olarak göster"),
        table(["Saniye", "Ekrana bakma", "Yüz görünüyor"],
          a.series.filter((p) => p.t >= 0).map((p) => [p.t, pct(p.facing), pct(p.face)]), [0, 1, 2])));
  } else if (!a) {
    card.append(h("p", { class: "muted" }, "Bu video için kamera verisi yok."));
  }

  if (x.quiz.length) {
    card.append(h("h3", {}, "Hikâye soruları (gösterilme sırasıyla)"),
      table(["#", "Tip", "Soru", "Verdiği cevap", "Doğru cevap", "Sonuç", "Süre", "Videoda"],
        x.quiz.map((q) => [q.order, h("span", { class: "nowrap" }, q.tip_label || "–"), q.q, q.given ?? "–", q.correct === 1 ? "—" : (q.correct_text ?? "–"),
          h("span", { class: q.correct === 1 ? "ok" : "bad" }, q.correct === 1 ? "✓ doğru" : "✗ yanlış"),
          q.rt_ms ? `${num(q.rt_ms / 1000)} sn` : "–",
          q.time !== null && q.time !== undefined ? `${Math.round(q.time)}. sn` : "–"]), [0, 6, 7]));
  }
  if (x.godspeed.length) {
    card.append(h("div", { class: "two" },
      h("div", {}, h("h3", {}, `Canlılık · ortalama ${num(x.animacy)}`), godspeedRows(x.godspeed.filter((g) => g.scale === "animacy"))),
      h("div", {}, h("h3", {}, `Sevimlilik · ortalama ${num(x.likeability)}`), godspeedRows(x.godspeed.filter((g) => g.scale === "likeability")))));
  }
  return card;
}

// ---------- charts ----------
// Lines over time (0–100 %). bands: [{start,end,name}] shaded; onsets: dashed hairlines;
// marks: [{t, ok, label}] question moments drawn under the axis.
function lineChart({ lines, xMax, bands = [], onsets = [], marks = [], height = 250 }) {
  const W = 960, H = height + (marks.length ? 30 : 0);
  const m = { l: 44, r: 14, t: 8, b: marks.length ? 56 : 28 };
  const pw = W - m.l - m.r, ph = H - m.t - m.b;
  const x = (t) => m.l + (Math.min(Math.max(t, 0), xMax) / xMax) * pw;
  const y = (v) => m.t + ph - (v / 100) * ph;
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Ekrana bakma oranı, zamana göre" });

  for (const b of bands) {
    svg.append(s("rect", { x: x(b.start), y: m.t, width: Math.max(1.5, x(b.end) - x(b.start)), height: ph, fill: "rgba(25,25,25,0.06)" }));
  }
  for (const v of [0, 25, 50, 75, 100]) {
    svg.append(s("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: v === 0 ? AXIS : GRID, "stroke-width": 1 }),
      s("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end", class: "num" }, `${v}`));
  }
  for (const t of onsets) {
    svg.append(s("line", { x1: x(t), x2: x(t), y1: m.t, y2: m.t + ph, stroke: AXIS, "stroke-width": 1, "stroke-dasharray": "3 4" }));
  }
  const step = xMax > 240 ? 60 : 30;
  for (let t = 0; t <= xMax; t += step) {
    svg.append(s("text", { x: x(t), y: m.t + ph + 16, "text-anchor": "middle" }, t === 0 ? "0 sn" : `${t}`));
  }
  for (const L of lines) {
    const d = L.points.map((p, i) => `${i ? "L" : "M"}${x(p.t).toFixed(1)},${y(p.v).toFixed(1)}`).join("");
    svg.append(s("path", { d, fill: "none", stroke: L.color, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
  }
  const markY = m.t + ph + 36;
  if (marks.length) svg.append(s("text", { x: m.l - 8, y: markY + 4, "text-anchor": "end" }, "Soru"));
  for (const q of marks) {
    svg.append(s("circle", { cx: x(q.t), cy: markY, r: 7, fill: q.ok ? GOOD : CRITICAL, stroke: "#fff", "stroke-width": 2 }),
      s("text", { x: x(q.t), y: markY + 3.5, "text-anchor": "middle", style: "fill:#fff;font-size:10px;font-weight:700" }, q.ok ? "✓" : "✗"));
  }

  const cross = s("line", { y1: m.t, y2: m.t + ph, stroke: INK, "stroke-width": 1, visibility: "hidden" });
  const dots = lines.map((L) => s("circle", { r: 4.5, fill: L.color, stroke: "#fff", "stroke-width": 2, visibility: "hidden" }));
  const hit = s("rect", { x: m.l, y: 0, width: pw, height: H, fill: "transparent" });
  svg.append(cross, ...dots, hit);
  const maps = lines.map((L) => new Map(L.points.map((p) => [Math.round(p.t), p])));
  hit.addEventListener("pointermove", (e) => {
    const box = svg.getBoundingClientRect();
    const t = Math.round(((((e.clientX - box.left) * W) / box.width - m.l) / pw) * xMax);
    cross.setAttribute("x1", x(t));
    cross.setAttribute("x2", x(t));
    cross.setAttribute("visibility", "visible");
    const nodes = [h("div", { class: "k" }, `${t}. saniye`)];
    lines.forEach((L, i) => {
      const p = maps[i].get(t);
      dots[i].setAttribute("visibility", p ? "visible" : "hidden");
      if (p) { dots[i].setAttribute("cx", x(p.t)); dots[i].setAttribute("cy", y(p.v)); }
      nodes.push(tipRow(L.color, p ? `%${Math.round(p.v)}` : "–", L.name + (p && p.n ? ` (n=${p.n})` : "")));
    });
    const band = bands.find((b) => t >= b.start && t <= b.end);
    if (band) nodes.push(h("div", { class: "k" }, `Jest: ${band.name}`));
    for (const q of marks.filter((q) => Math.abs(q.t - t) <= 2)) {
      nodes.push(h("div", {}, h("span", { class: q.ok ? "ok" : "bad" }, q.ok ? "✓ " : "✗ "), q.label));
    }
    showTip(e, nodes);
  });
  hit.addEventListener("pointerleave", () => {
    cross.setAttribute("visibility", "hidden");
    dots.forEach((dd) => dd.setAttribute("visibility", "hidden"));
    hideTip();
  });
  return h("div", { class: "chart" }, svg);
}

// One small chart per measure: a grey line per participant from static to gesture.
const RANGES = { quiz_correct: [0, 13], quiz_main: [0, 12], quiz_hareket: [0, 3], quiz_hareketsiz: [0, 5],
  effort: [1, 9], interest: [1, 7], animacy: [1, 5], likeability: [1, 5], movement: [1, 5],
  screen_ratio: [0, 100], window_ratio: [0, 100] };

function pairedChart(test, people) {
  const pairs = people.map((p) => {
    const g = p.values.gesture?.[test.key], st = p.values.static?.[test.key];
    return g === null || g === undefined || st === null || st === undefined ? null
      : { who: p.participant, g: g * test.scale, s: st * test.scale };
  }).filter(Boolean);
  const W = 260, H = 230, m = { l: 36, r: 14, t: 10, b: 26 };
  const ph = H - m.t - m.b;
  const xs = { static: m.l + 46, gesture: W - m.r - 46 };
  let [lo, hi] = RANGES[test.key] || [0, Math.max(5, ...pairs.flatMap((p) => [p.g, p.s]))];
  if (!RANGES[test.key]) hi = Math.ceil(hi / 5) * 5;
  const y = (v) => m.t + ph - ((v - lo) / (hi - lo)) * ph;
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": test.label });
  const ticks = [lo, lo + (hi - lo) / 2, hi];
  for (const v of ticks) {
    svg.append(s("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: v === lo ? AXIS : GRID }),
      s("text", { x: m.l - 6, y: y(v) + 4, "text-anchor": "end" }, num(v, Number.isInteger(v) ? 0 : 1)));
  }
  for (const c of ["static", "gesture"]) {
    svg.append(s("text", { x: xs[c], y: H - 6, "text-anchor": "middle" }, c === "gesture" ? "Hareketli" : "Hareketsiz"));
  }
  if (!pairs.length) {
    svg.append(s("text", { x: W / 2, y: H / 2, "text-anchor": "middle" }, "İki koşulda da verisi olan katılımcı yok"));
    return h("div", { class: "chart" }, h("h3", {}, test.label), svg);
  }
  for (const p of pairs) {
    svg.append(s("line", { x1: xs.static, x2: xs.gesture, y1: y(p.s), y2: y(p.g), stroke: AXIS, "stroke-width": 1 }));
  }
  const mean = (k) => pairs.reduce((a, p) => a + p[k], 0) / pairs.length;
  svg.append(s("line", { x1: xs.static, x2: xs.gesture, y1: y(mean("s")), y2: y(mean("g")), stroke: INK, "stroke-width": 2 }));
  for (const p of pairs) {
    for (const [c, v] of [["static", p.s], ["gesture", p.g]]) {
      const dot = s("circle", { cx: xs[c], cy: y(v), r: 5, fill: COLOR[c], stroke: "#fff", "stroke-width": 2 });
      const hitDot = s("circle", { cx: xs[c], cy: y(v), r: 11, fill: "transparent", tabindex: "0" });
      const showIt = (e) => showTip(e, [tipRow(COLOR[c], num(v, test.scale === 100 || Number.isInteger(v) ? 0 : 1), `${p.who} · ${COND[c]}`)]);
      hitDot.addEventListener("pointermove", showIt);
      hitDot.addEventListener("pointerleave", hideTip);
      svg.append(dot, hitDot);
    }
  }
  for (const [c, k] of [["static", "s"], ["gesture", "g"]]) {
    const cx = xs[c], cy = y(mean(k));
    svg.append(s("rect", { x: cx - 5, y: cy - 5, width: 10, height: 10, fill: INK, stroke: "#fff", "stroke-width": 2,
      transform: `rotate(45 ${cx} ${cy})` }));
    svg.append(s("text", { x: c === "static" ? cx - 12 : cx + 12, y: cy + 4, "text-anchor": c === "static" ? "end" : "start",
      style: `fill:${INK}` }, num(mean(k), test.scale === 100 ? 0 : 1)));
  }
  return h("div", { class: "chart" }, h("h3", {}, test.label), svg);
}

function smooth(points, k = 5) {
  return points.map((p, i) => {
    const part = points.slice(Math.max(0, i - (k >> 1)), i + (k >> 1) + 1);
    return { ...p, v: part.reduce((a, q) => a + q.v, 0) / part.length };
  });
}

// ---------- gesture vs static ----------
async function comparePage(everyone) {
  const d = await api(`/api/admin/compare${everyone ? "?all=1" : ""}`);
  const both = d.people.filter((p) => p.values.gesture && p.values.static).length;
  const toggle = h("input", { type: "checkbox", checked: everyone || null });
  toggle.addEventListener("change", () => { location.hash = toggle.checked ? "#/karsilastirma/hepsi" : "#/karsilastirma"; });

  const fmtTest = (t, v) => (v === null || v === undefined ? "–" : num(v * t.scale, t.scale === 100 ? 0 : 2));
  const testRows = d.tests.map((t) => [
    t.label, t.n ?? 0, fmtTest(t, t.static_mean), fmtTest(t, t.gesture_mean), fmtTest(t, t.mean_diff),
    t.ci_low !== undefined && t.ci_low !== null ? `${fmtTest(t, t.ci_low)} … ${fmtTest(t, t.ci_high)}` : "–",
    t.test === "not testable" ? "test için n<3" : t.test || "–",
    t.p !== undefined && t.p !== null ? num(t.p, 3) : "–"]);

  const parts = [
    h("div", { class: "headline" },
      h("div", {}, h("h1", {}, "Hareketli – hareketsiz"),
        h("p", { class: "muted" }, `${d.people.length} katılımcı · iki koşulu da tamamlayan ${both}. `
          + "Her katılımcı bir videoyu hareketli, diğerini hareketsiz izledi; karşılaştırma kişi içi (eşleştirilmiş).")),
      h("label", { class: "check" }, toggle, "Deneme kayıtlarını da göster (P ile başlamayan kodlar)")),
  ];
  if (everyone) parts.push(h("ul", { class: "warnings" }, h("li", {}, "Deneme kayıtları dahil: bu sayılar rapora girmez.")));
  if (!d.people.length) {
    parts.push(h("div", { class: "card" }, h("p", { class: "muted" }, "Henüz tamamlanmış katılımcı yok.")));
    app.replaceChildren(...parts);
    return;
  }

  parts.push(h("div", { class: "card" },
    h("h2", {}, "Katılımcı başına iki koşul"),
    h("div", { class: "legend" }, key("static", "hareketsiz"), key("gesture", "hareketli"),
      h("span", {}, "gri çizgi: bir katılımcı · ◆ ortalama")),
    h("div", { class: "multiples" }, d.tests.map((t) => pairedChart(t, d.people))),
    h("p", { class: "muted" }, "Kamera ölçümleri yalnızca yüzün sürenin en az %80'inde görüldüğü videolar için (Musab'ın analizindeki eşik).")));

  parts.push(h("div", { class: "card" },
    h("h2", {}, "Testler"),
    table(["Ölçüm", "n", "Hareketsiz ort.", "Hareketli ort.", "Fark (H − S)", "%95 GA", "Test", "p"], testRows, [1, 2, 3, 4, 7]),
    h("p", { class: "muted" }, "Musab'ın analysis.attention.compare() fonksiyonuyla: fark normalse eşleştirilmiş t, değilse Wilcoxon. "
      + "p değerleri düzeltilmemiş (raporda Holm-Bonferroni uygulanacak).")));

  const curveCard = h("div", { class: "card" }, h("h2", {}, "Ekrana bakma, video boyunca (ortalama)"),
    h("div", { class: "legend" }, h("span", { class: "key line static" }, "hareketsiz"), h("span", { class: "key line gesture" }, "hareketli"),
      h("span", {}, "kesikli çizgiler: Pıtır'ın jest başlangıçları · 5 sn kayan ortalama")));
  for (const story of ["A", "B"]) {
    const c = d.curves[story];
    if (!c) continue;
    const lines = ["static", "gesture"].filter((k) => c[k]).map((k) => ({
      name: COND[k], color: COLOR[k],
      points: smooth(c[k].filter((p) => p.t >= 0).map((p) => ({ t: p.t, v: p.facing * 100, n: p.n }))),
    }));
    const xMax = Math.max(...lines.flatMap((L) => L.points.map((p) => p.t)));
    curveCard.append(h("h3", {}, `Hikâye ${story}`), lineChart({ lines, xMax, onsets: d.onsets[story] || [], height: 220 }));
  }
  parts.push(curveCard);

  const pref = d.preference;
  parts.push(h("div", { class: "two" },
    h("div", { class: "card" }, h("h2", {}, "Hangi anlatımı daha çok beğendi"),
      table(["Tercih", "Kişi"], [[key("gesture"), pref.gesture], [key("static"), pref.static], ["eşit", pref.same]], [1])),
    h("div", { class: "card" }, h("h2", {}, "Soru soru doğru oranı"),
      table(["Soru", "Tip", "Hareketli", "Hareketsiz"], d.items.map((it) => [
        h("span", {}, h("strong", {}, it.id), " ", it.q), h("span", { class: "nowrap" }, it.tip || "–"),
        it.gesture[1] ? `%${Math.round((100 * it.gesture[0]) / it.gesture[1])} (${it.gesture[0]}/${it.gesture[1]})` : "–",
        it.static[1] ? `%${Math.round((100 * it.static[0]) / it.static[1])} (${it.static[0]}/${it.static[1]})` : "–"]), [2, 3]),
      h("p", { class: "muted" }, "Soru metni değiştiyse eski ve yeni sürüm ayrı satırda görünür."))));
  app.replaceChildren(...parts);
}

route();
