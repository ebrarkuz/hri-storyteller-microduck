"use strict";
// Participant session (/session): runs one session in the order of the study plan
// and reports playback/calibration events to perception.logger (Musab), which the
// server started with the same code. The experimenter area is admin.js.

const LOGGER = "http://127.0.0.1:8765";
// Plan, "Kim hangi sırayla izliyor": [story, condition] for the 1st and 2nd video.
const GROUPS = {
  G1: [["A", "static"], ["B", "gesture"]],
  G2: [["A", "gesture"], ["B", "static"]],
  G3: [["B", "static"], ["A", "gesture"]],
  G4: [["B", "gesture"], ["A", "static"]],
};
const EXPERIMENTERS = ["Ebrar", "Musab", "Zümral"];
const CONDITION_TR = { gesture: "hareketli", static: "hareketsiz" };
// Ebrar's videos are named moving/static; the logger and analysis expect gesture/static.
const videoFile = (story, condition) => `${story}_${condition === "gesture" ? "moving" : "static"}.mp4`;

const app = document.getElementById("app");
let C; // content.json
const state = {
  version: 2,
  participant: "", group: "", experimenter: "", file_id: "",
  started_at: null, finished_at: null, aborted: false, last_stage: "",
  user_agent: navigator.userAgent,
  camera: { reachable_at_start: null, calibrated: false, calibration_attempts: 0, skipped: false },
  demographics: {}, sessions: [], preference: null, comment: "", closing: {},
  events: [],
};
const rows = [];

// ---------- small helpers ----------
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const now = () => new Date().toISOString();

function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2).toLowerCase(), v);
    else if (k === "class") el.className = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}
const show = (...nodes) => { app.replaceChildren(...nodes); window.scrollTo(0, 0); };
const paras = (list) => list.map((t) => h("p", {}, t));

function stamp() {
  const d = new Date(), p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
}

// Same order every time for the same participant and story, different across people.
function seeded(text) {
  let x = 2166136261;
  for (const ch of text) x = Math.imul(x ^ ch.charCodeAt(0), 16777619);
  return () => {
    x += 0x6d2b79f5;
    let t = x;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function shuffle(list, random) {
  const a = list.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function addRow(session, block, item, text, response, extra = {}) {
  rows.push({
    participant: state.participant, group: state.group, experimenter: state.experimenter,
    session: session ? session.session : "", story: session ? session.story : "",
    condition: session ? session.condition : "",
    block, item, text, response, time: now(), ...extra,
  });
}

// ---------- logger (Musab) ----------
async function sendEvent(event, info = {}) {
  const body = { event, ...info };
  const entry = { ...body, client_time: now(), ok: false };
  state.events.push(entry);
  try {
    const r = await fetch(`${LOGGER}/event`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    entry.ok = r.ok;
  } catch (e) {
    entry.error = String(e);
  }
  return entry.ok;
}

async function loggerStatus() {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 1500);
  try {
    const r = await fetch(`${LOGGER}/status`, { signal: ctl.signal });
    return await r.json();
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

// ---------- saving ----------
// Every save sends the whole state, so the latest one is all that matters.
// It is also kept in the browser (localStorage) until the server confirms it:
// if the server is down, it is retried every 5 s, and a copy left over from a
// crashed or closed tab is sent on the next setup page (sendLeftovers).
const BACKUP = "microduck_kayit_";
let retryTimer = null;

async function postSave(body) {
  const r = await fetch("/api/save", {
    method: "POST", headers: { "Content-Type": "application/json" }, body,
  });
  if (!r.ok) throw new Error(await r.text());
}

async function save(stage) {
  state.last_stage = stage;
  state.saved_at = now();
  const warn = document.getElementById("savewarn");
  const body = JSON.stringify({ file_id: state.file_id, state, rows });
  const key = BACKUP + state.file_id;
  try { localStorage.setItem(key, body); } catch { /* storage full: the server copy still counts */ }
  try {
    await postSave(body);
    if (localStorage.getItem(key) === body) localStorage.removeItem(key);  // a newer copy stays
    warn.hidden = true;
    clearTimeout(retryTimer);
    retryTimer = null;
  } catch (e) {
    warn.textContent = `KAYIT YAPILAMADI (${stage}): ekran sunucusu açık mı? Cevaplar tarayıcıda saklanıyor, `
      + `5 sn'de bir yeniden deneniyor. ${e}`;
    warn.hidden = false;
    if (!retryTimer) retryTimer = setTimeout(() => { retryTimer = null; save(state.last_stage); }, 5000);
  }
}

// Copies of earlier sessions that never reached the server (tab closed while
// the server was down). Returns how many were sent now.
async function sendLeftovers() {
  let sent = 0;
  for (const key of Object.keys(localStorage).filter((k) => k.startsWith(BACKUP))) {
    try {
      await postSave(localStorage.getItem(key));
      localStorage.removeItem(key);
      sent++;
    } catch { /* still unreachable: keep it for next time */ }
  }
  return sent;
}

// ---------- building blocks ----------
function page({ title, body = [], next = "Devam", experimenter = false, check, progress }) {
  return new Promise((resolve) => {
    const err = h("p", { class: "error" });
    const btn = h("button", { class: "primary" }, next);
    btn.addEventListener("click", () => {
      const problem = check ? check() : null;
      if (problem) { err.textContent = problem; return; }
      btn.disabled = true;
      resolve();
    });
    show(h("div", { class: "panel" + (experimenter ? " experimenter" : "") },
      experimenter ? h("div", { class: "badge" }, "DENEYCİ") : null,
      progress ? h("div", { class: "progress" }, progress) : null,
      title ? h("h1", {}, title) : null,
      ...body, err, h("div", { class: "actions" }, btn)));
  });
}

function choose({ title, body = [], options, experimenter = false }) {
  return new Promise((resolve) => {
    const buttons = options.map(([value, label], i) =>
      h("button", { class: i === 0 ? "primary" : "", onclick: () => resolve(value) }, label));
    show(h("div", { class: "panel" + (experimenter ? " experimenter" : "") },
      experimenter ? h("div", { class: "badge" }, "DENEYCİ") : null,
      h("h1", {}, title), ...body, h("div", { class: "actions" }, ...buttons)));
  });
}

function radios(name, options) {
  const el = h("div", { class: "choices" },
    options.map((text, i) => h("label", { class: "choice" },
      h("input", { type: "radio", name, value: String(i) }), h("span", {}, text))));
  return { el, get: () => { const c = el.querySelector("input:checked"); return c ? Number(c.value) : null; } };
}

function scale(name, left, right, n = 5) {
  const points = h("div", { class: "points" },
    Array.from({ length: n }, (_, i) => i + 1).map((v) => h("label", { class: "point" },
      h("input", { type: "radio", name, value: String(v) }), String(v))));
  const el = h("div", { class: "scale" }, h("div", { class: "left" }, left), points, h("div", { class: "right" }, right));
  return { el, get: () => { const c = el.querySelector("input:checked"); return c ? Number(c.value) : null; } };
}

// skipAfter: seconds after which a "Atla" button appears (null = cannot skip).
// Resolves with {skipped, watched_s}.
function playVideo(src, { onStart, onEnd, skipAfter = null } = {}) {
  return new Promise((resolve, reject) => {
    const video = h("video", { src, preload: "auto", playsinline: true });
    const stage = h("div", { class: "stage" }, video);
    let started = false, done = false;
    const finish = async (skipped) => {
      if (done) return;
      done = true;
      if (skipped) video.pause();
      if (onEnd) await onEnd();
      resolve({ skipped, watched_s: Math.round(video.currentTime * 10) / 10 });
    };
    video.addEventListener("playing", () => {
      if (started) return;
      started = true;
      if (onStart) onStart();
      if (skipAfter !== null) {
        setTimeout(() => {
          if (done) return;
          document.body.classList.remove("watching");
          stage.append(h("button", { class: "skip", onclick: () => finish(true) }, "Atla"));
        }, skipAfter * 1000);
      }
    });
    // No pausing: if anything pauses the video, keep playing.
    video.addEventListener("pause", () => { if (!video.ended && !done && !state.aborted) video.play().catch(() => {}); });
    video.addEventListener("ended", () => finish(false), { once: true });
    video.addEventListener("error", () => reject(new Error(`Video açılamadı: ${src}`)), { once: true });
    show(stage);
    document.body.classList.add("watching");
    video.play().catch(() => {
      // Autoplay refused: let the participant start it.
      document.body.classList.remove("watching");
      const b = h("button", { class: "primary overlay" }, "Videoyu başlat");
      b.addEventListener("click", () => { b.remove(); document.body.classList.add("watching"); video.play(); });
      stage.append(b);
    });
  }).finally(() => document.body.classList.remove("watching"));
}

// ---------- steps ----------
function setup() {
  return new Promise((resolve) => {
    const code = h("input", { placeholder: "P01", autocomplete: "off", spellcheck: "false" });
    const group = h("select", {}, h("option", { value: "" }, "Grup seçin"),
      Object.entries(GROUPS).map(([g, order]) => h("option", { value: g },
        `${g}: ${order.map(([s, c]) => `Hikâye ${s} ${CONDITION_TR[c]}`).join("  →  ")}`)));
    const who = h("select", {}, h("option", { value: "" }, "Deneyci seçin"),
      EXPERIMENTERS.map((e) => h("option", { value: e }, e)));
    const cam = h("div", { class: "status" }, "Kamera henüz başlatılmadı.");
    const camOut = h("pre", { class: "camout", hidden: true });
    const err = h("p", { class: "error" });
    const camBtn = h("button", {}, "Kamerayı başlat");
    const start = h("button", { class: "primary" }, "Oturumu başlat");
    const checkCode = () => {
      const p = code.value.trim();
      return /^[A-Za-z0-9_-]+$/.test(p) ? p : null;
    };

    // The server runs the camera program (perception.logger) with this code.
    camBtn.addEventListener("click", async () => {
      err.textContent = "";
      const p = checkCode();
      if (!p) { err.textContent = "Önce katılımcı kodunu yazın (yalnızca harf ve rakam, isim değil)."; return; }
      camBtn.disabled = true;
      cam.className = "status";
      cam.textContent = "Kamera programı açılıyor (birkaç saniye sürer)…";
      try {
        const r = await (await fetch("/api/admin/camera/start", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ participant: p }),
        })).json();
        if (!r.ok) err.textContent = r.error || "Kamera başlatılamadı.";
      } finally {
        camBtn.disabled = false;
        camBtn.textContent = "Kamerayı yeniden başlat";
      }
    });

    // Answers of an earlier session that never reached the server go out now.
    const leftovers = h("p", { class: "hint" });
    sendLeftovers().then((n) => {
      if (n) leftovers.textContent = `Önceki oturumlardan sunucuya ulaşmamış ${n} kayıt şimdi kaydedildi.`;
    });

    let polling = true, cameraState = null;
    (async () => {
      while (polling) {
        try { cameraState = await (await fetch("/api/admin/camera")).json(); } catch { cameraState = null; }
        const s = cameraState;
        if (s && s.ours && s.reachable) {
          cam.className = "status " + (s.face_detected ? "ok" : "warn");
          cam.textContent = s.face_detected
            ? `Kamera açık (${s.participant}), yüz görünüyor.`
            : `Kamera açık (${s.participant}) ama yüz görünmüyor. Katılımcı kameranın karşısına otursun.`;
        } else if (s && s.ours) {
          cam.className = "status";
          cam.textContent = "Kamera programı açılıyor (birkaç saniye sürer)…";
        } else if (s && s.reachable) {
          cam.className = "status warn";
          cam.textContent = "Terminalden başlatılmış bir kamera programı açık. Kodun aynı olduğundan emin olun ya da onu kapatıp buradan başlatın.";
        } else if (s && s.exit_code !== null && s.exit_code !== undefined) {
          cam.className = "status bad";
          cam.textContent = "Kamera programı kapandı. Aşağıdaki çıktıya bakın, kamerayı başka bir program kullanıyor olabilir.";
        } else if (s) {
          cam.className = "status";
          cam.textContent = "Kamera henüz başlatılmadı.";
        }
        camOut.hidden = !(s && s.output && !(s.ours && s.reachable));
        camOut.textContent = s ? s.output : "";
        await sleep(1000);
      }
    })();

    start.addEventListener("click", async () => {
      err.textContent = "";
      const p = checkCode();
      if (!p) { err.textContent = "Kod yalnızca harf ve rakam olmalı (isim yazmayın)."; return; }
      if (!group.value) { err.textContent = "Grup seçin."; return; }
      if (!who.value) { err.textContent = "Deneyci seçin."; return; }
      if (!/^P\d+$/.test(p) && !confirm(`"${p}" P01 biçiminde değil, analize girmez. Deneme oturumu olarak devam edilsin mi?`)) return;
      const existing = await (await fetch(`/api/exists?participant=${encodeURIComponent(p)}`)).json();
      if (existing.files.length && !confirm(`${p} için zaten kayıt var:\n${existing.files.join("\n")}\n\nYine de devam edilsin mi?`)) return;
      // Ask now: the 1 s poll above can be a moment behind a camera that just opened.
      let s = cameraState;
      try { s = await (await fetch("/api/admin/camera")).json(); } catch { /* keep the last poll */ }
      const reachable = !!(s && s.reachable);
      if (!reachable && !confirm("Kamera programı açık değil. Kamerasız devam edilsin mi? (Yalnızca deneme için)")) return;
      if (s && s.ours && s.participant !== p) { err.textContent = `Kamera ${s.participant} koduyla açık. Kamerayı yeniden başlatın.`; return; }
      polling = false;
      Object.assign(state, {
        participant: p, group: group.value, experimenter: who.value,
        file_id: `${p}_${stamp()}`, started_at: now(),
      });
      state.camera.reachable_at_start = reachable;
      state.camera.started_by_screen = !!(s && s.ours);
      try { state.videos = await (await fetch("/api/videos")).json(); } catch { /* only a record */ }
      state.sessions = GROUPS[group.value].map(([story, condition], i) => ({
        session: i + 1, story, condition, video: videoFile(story, condition),
      }));
      document.getElementById("top")?.remove();  // the participant sees no menu
      try { await document.documentElement.requestFullscreen(); } catch { /* F11 also works */ }
      resolve();
    });

    show(h("div", { class: "panel experimenter setup" },
      h("div", { class: "badge" }, "DENEYCİ"),
      h("h1", {}, "Oturum ayarları"),
      h("label", {}, "Katılımcı kodu"), code,
      h("label", {}, "Grup"), group,
      h("label", {}, "Deneyci"), who,
      h("label", {}, "Kamera"), cam, camOut,
      h("div", { class: "actions left" }, camBtn),
      h("p", { class: "hint" }, "Katılımcı çekilmek isterse: Ctrl+Shift+Q."), leftovers,
      err, h("div", { class: "actions" }, start)));
  });
}

async function consent() {
  const box = h("input", { type: "checkbox" });
  await page({
    title: C.texts.consent_title,
    body: [...paras(C.texts.consent_body), h("label", { class: "choice" }, box, h("span", {}, C.texts.consent_checkbox))],
    check: () => (box.checked ? null : "Devam etmek için onay kutusunu işaretleyin."),
  });
  state.consent_at = now();
  addRow(null, "consent", "consent", C.texts.consent_checkbox, "evet");
}

async function demographics() {
  const fields = C.demographics.map((q) => ({ q, r: radios(`demo_${q.id}`, q.options) }));
  await page({
    title: C.texts.demographics_title,
    body: fields.map(({ q, r }) => h("div", { class: "field" }, h("div", { class: "label" }, q.q), r.el)),
    check: () => (fields.some(({ r }) => r.get() === null) ? "Lütfen her soruyu yanıtlayın." : null),
  });
  for (const { q, r } of fields) {
    const i = r.get();
    state.demographics[q.id] = q.options[i];
    addRow(null, "demographics", q.id, q.q, q.options[i], { response_index: i });
  }
}

async function calibration() {
  for (let attempt = 1; ; attempt++) {
    await page({ title: C.texts.calibration_title, body: paras(C.texts.calibration_body), next: "Videoyu başlat" });
    state.camera.calibration_attempts = attempt;
    // Skipping early is fine: the logger calibrates on whatever it saw until the end event.
    const result = await playVideo("/media/calibration.mp4", {
      onStart: () => sendEvent("calibration_start"),
      onEnd: () => sendEvent("calibration_end"),
      skipAfter: 15,
    });
    state.camera.calibration_skipped = result.skipped;
    state.camera.calibration_watched_s = result.watched_s;
    // The logger applies the event at its next camera frame.
    let status = null;
    for (let i = 0; i < 8; i++) {
      await sleep(400);
      status = await loggerStatus();
      if (status && status.calibrated) break;
    }
    state.camera.calibrated = !!(status && status.calibrated);
    await save("calibration");
    if (state.camera.calibrated) return;
    const choice = await choose({
      experimenter: true,
      title: "Kalibrasyon başarısız",
      body: [h("p", {}, status
        ? "Kamera programı kalibrasyon sırasında yüzü göremedi. Katılımcının kameranın karşısında olduğundan emin olun."
        : "Kamera programına ulaşılamıyor, kapanmış olabilir. Kamerasız devam edin ya da oturumu durdurun (Ctrl+Shift+Q).")],
      options: [["retry", "Kalibrasyonu tekrarla"], ["skip", "Kamerasız devam et"]],
    });
    if (choice === "skip") { state.camera.skipped = true; await save("calibration_skipped"); return; }
  }
}

async function story(s, index) {
  await page({ title: C.texts.story_titles[index], body: paras(C.texts.story_body), next: "Videoyu başlat" });
  const info = { session: s.session, story: s.story, condition: s.condition };
  await playVideo(`/media/${s.video}`, {
    onStart: () => { s.video_started_at = now(); sendEvent("playback_start", info); },
    onEnd: async () => { s.video_ended_at = now(); await sendEvent("playback_end", info); },
  });
  await save(`video_${s.session}`);
}

// Short sound so the participant hears that the time is up.
function beep(audio) {
  const osc = audio.createOscillator(), gain = audio.createGain();
  osc.frequency.value = 880;
  gain.gain.value = 0.2;
  osc.connect(gain).connect(audio.destination);
  osc.onended = () => audio.close();
  osc.start();
  osc.stop(audio.currentTime + 0.6);
}

// Distraction task between video and questions (instead of the plan's math task):
// count backwards aloud until the signal, so the story cannot be rehearsed.
async function distraction(s, index) {
  const T = C.texts, seconds = T.distraction_seconds;
  const body = T.distraction_body[index];
  await page({ title: T.distraction_title, body: paras(body), next: T.distraction_button });
  const audio = new AudioContext();  // right after the click, so the browser lets it play
  const started_at = now();
  await new Promise((resolve) => {
    let left = seconds;
    const counter = h("div", { class: "countdown" }, left);
    const timer = setInterval(() => {
      if (state.aborted) { clearInterval(timer); return; }  // keep the "stopped" page
      left -= 1;
      counter.textContent = left;
      if (left <= 0) { clearInterval(timer); resolve(); }
    }, 1000);
    show(h("div", { class: "panel" }, h("h1", {}, T.distraction_title), ...paras(body), counter));
  });
  beep(audio);
  s.distraction = { seconds, started_at, ended_at: now() };
  addRow(s, "distraction", "countback", body[0], `${seconds} sn`);
  await save(`distraction_${s.session}`);
  await page({ title: T.distraction_done });
}

async function quiz(s) {
  const data = await (await fetch(`/api/questions/${s.story}`)).json();
  const questions = data.questions.map((q, k) => ({ ...q, id: `${s.story}_q${k + 1}` }));
  // ANKET.md: questions in random order, but the order questions (sira) always come
  // after the others (they would remind the other answers), and the main idea
  // question (anafikir) comes last. Options are shuffled too; the events inside an
  // order option keep their order (each option is one string).
  const random = seeded(`${state.participant}|${s.story}`);
  const late = { sira: 1, anafikir: 2 };
  const order = [0, 1, 2].flatMap((g) => shuffle(questions.filter((q) => (late[q.tip] || 0) === g), random));
  s.quiz_order = order.map((q) => q.id);
  s.quiz = [];
  const n = order.length;
  await page({ title: C.texts.quiz_title, body: paras(C.texts.quiz_body.map((t) => t.replace("{n}", n))), next: "Başla" });
  for (const [k, q] of order.entries()) {
    const perm = shuffle(q.options.map((_, i) => i), random);   // shown position -> original index
    const r = radios(`quiz_${q.id}`, perm.map((i) => q.options[i]));
    const t0 = performance.now();
    await page({
      progress: `Soru ${k + 1} / ${order.length}`,
      body: [h("p", { class: "question" }, q.q), r.el],
      next: k + 1 < order.length ? "İleri" : "Bitir",
      check: () => (r.get() === null ? "Lütfen bir seçenek işaretleyin." : null),
    });
    const shown = r.get();
    const answer = perm[shown];              // index in the JSON's options
    const rt = Math.round(performance.now() - t0);
    const correct = answer === q.answer ? 1 : 0;
    s.quiz.push({ id: q.id, order: k + 1, answer, shown_position: shown, option_order: perm,
      correct_answer: q.answer, correct, tip: q.tip, kategori: q.kategori || "", jest: q.jest || "", rt_ms: rt,
      q: q.q, options: q.options });
    addRow(s, "quiz", q.id, q.q, q.options[answer], {
      response_index: answer, shown_position: shown, correct, category: q.tip,
      kategori: q.kategori || "", jest: q.jest || "", order: k + 1, rt_ms: rt,
    });
    await save(`quiz_${s.session}_${k + 1}`);  // after every answer: a crash loses at most one
  }
  s.quiz_correct = s.quiz.reduce((sum, x) => sum + x.correct, 0);
  // H1 total: every question except the main idea one (12 in v4; main idea reported apart)
  s.quiz_correct_main = s.quiz.filter((x) => x.tip !== "anafikir").reduce((sum, x) => sum + x.correct, 0);
  await save(`quiz_${s.session}`);
}

// Mental effort (1-9) and interest (1-7), after each quiz (ANKET.md Bölüm 2).
async function effort(s) {
  const items = C.effort.items.map((it) => ({ it, r: scale(`ef_${s.session}_${it.id}`, it.left, it.right, it.points) }));
  await page({
    title: C.texts.effort_title,
    body: items.map(({ it, r }) => h("div", { class: "field" }, h("h2", {}, it.q), r.el,
      it.mid ? h("p", { class: "hint" }, it.mid) : null)),
    check: () => (items.some(({ r }) => r.get() === null) ? "Lütfen her soruyu yanıtlayın." : null),
  });
  s.effort = {};
  for (const { it, r } of items) {
    s.effort[it.id] = r.get();
    addRow(s, "effort", it.id, it.q, r.get(), { category: `1-${it.points}` });
  }
  await save(`effort_${s.session}`);
}

async function survey(s) {
  const items = C.godspeed.items.map((it) => ({ it, r: scale(`gs_${s.session}_${it.id}`, it.left, it.right) }));
  const move = scale(`ctl_${s.session}_movement`, C.control.movement.left, C.control.movement.right);
  const fit = s.condition === "gesture" ? scale(`ctl_${s.session}_fit`, C.control.fit.left, C.control.fit.right) : null;
  await page({
    title: C.texts.survey_title,
    body: [
      h("p", {}, C.texts.survey_body),
      h("div", {}, items.map(({ r }) => r.el)),
      h("h2", {}, C.control.movement.q), move.el,
      fit ? h("h2", {}, C.control.fit.q) : null, fit ? fit.el : null,
    ],
    check: () => ([...items.map((x) => x.r), move, fit].filter(Boolean).some((r) => r.get() === null)
      ? "Lütfen her satırda bir seçim yapın." : null),
  });
  s.godspeed = {};
  for (const { it, r } of items) {
    s.godspeed[it.id] = r.get();
    addRow(s, "godspeed", it.id, `${it.left} – ${it.right}`, r.get(), { category: it.scale });
  }
  const mean = (name) => {
    const v = items.filter(({ it }) => it.scale === name).map(({ r }) => r.get());
    return v.reduce((a, b) => a + b, 0) / v.length;
  };
  s.animacy_mean = mean("animacy");
  s.likeability_mean = mean("likeability");
  s.control = { movement: move.get() };
  addRow(s, "control", "movement", C.control.movement.q, move.get());
  if (fit) {
    s.control.fit = fit.get();
    addRow(s, "control", "fit", C.control.fit.q, fit.get());
  }
  await save(`survey_${s.session}`);
}

// 60 s break; "Atla" becomes available after 5 s.
function rest() {
  return new Promise((resolve) => {
    const total = 60, skipAfter = 5;
    let left = total;
    const counter = h("div", { class: "countdown" }, "1:00");
    const btn = h("button", { class: "primary", disabled: true }, "Atla");
    btn.addEventListener("click", () => {
      clearInterval(timer);
      state.break_s = total - left;
      resolve();
    });
    const timer = setInterval(() => {
      left -= 1;
      counter.textContent = `0:${String(Math.max(left, 0)).padStart(2, "0")}`;
      if (total - left >= skipAfter) btn.disabled = false;
      if (left <= 0) { clearInterval(timer); btn.textContent = "Devam"; }
    }, 1000);
    show(h("div", { class: "panel" }, h("h1", {}, C.texts.break_title), ...paras(C.texts.break_body),
      counter, h("div", { class: "actions" }, btn)));
  });
}

async function preference() {
  const T = C.texts;
  const r = radios("preference", T.preference_options);
  const comment = h("textarea", {});
  const heard = radios("heard", T.heard_options);
  const av = radios("av", T.av_options);
  const avDetail = h("textarea", {});
  const purpose = h("textarea", {});
  const field = (label, ...el) => h("div", { class: "field" }, h("div", { class: "label" }, label), ...el);
  await page({
    title: T.preference_title,
    body: [field(T.preference_q, r.el), field(T.comment_q, comment), field(T.heard_q, heard.el),
      field(T.av_q, av.el), field(T.av_detail_q, avDetail), field(T.purpose_q, purpose)],
    next: "Bitir",
    check: () => ([r, heard, av].some((x) => x.get() === null) ? "Lütfen işaretli soruların hepsini yanıtlayın."
      : av.get() === 0 && !avDetail.value.trim() ? "Yaşadığınız sorunu kısaca açıklayın." : null),
  });
  state.closing = {
    heard_before: T.heard_options[heard.get()],
    av_problem: T.av_options[av.get()], av_detail: avDetail.value.trim(),
    purpose_guess: purpose.value.trim(),
  };
  addRow(null, "closing", "heard_before", T.heard_q, state.closing.heard_before, { response_index: heard.get() });
  addRow(null, "closing", "av_problem", T.av_q, state.closing.av_problem, { response_index: av.get() });
  addRow(null, "closing", "av_detail", T.av_detail_q, state.closing.av_detail);
  addRow(null, "closing", "purpose_guess", T.purpose_q, state.closing.purpose_guess);
  const i = r.get();
  const condition = i < 2 ? state.sessions[i].condition : "same";
  state.preference = { answer: C.texts.preference_options[i], condition };
  state.comment = comment.value.trim();
  addRow(null, "closing", "preference", C.texts.preference_q, C.texts.preference_options[i],
    { response_index: i, category: condition });
  addRow(null, "closing", "comment", C.texts.comment_q, state.comment);
  await save("preference");
}

async function finish() {
  state.finished_at = now();
  await save("done");
  await stopCamera();
  ending();
}

// The camera program was started by the server; ending the session ends it.
async function stopCamera() {
  try { await fetch("/api/camera/stop", { method: "POST" }); } catch { /* server gone */ }
}

// Last page: thanks + what the study was about (plan step 8).
function ending(aborted = false) {
  try { if (document.fullscreenElement) document.exitFullscreen(); } catch { /* ignore */ }
  show(h("div", { class: "panel" },
    h("h1", {}, aborted ? "Oturum durduruldu" : C.texts.end_title),
    ...paras(aborted ? ["Katılımınız için teşekkür ederiz."] : [...C.texts.debrief_body, ...C.texts.end_body]),
    h("p", { class: "hint" }, `Kayıt: data/responses/${state.file_id}.json · Kamera kapatıldı.`),
    h("div", { class: "actions" },
      h("button", { onclick: () => { location.href = "/#/katilimcilar"; } }, "Sonuçlara git"),
      h("button", { class: "primary", onclick: () => { location.href = "/session"; } }, "Yeni deney başlat"))));
}

// Participant withdraws: experimenter presses Ctrl+Shift+Q.
document.addEventListener("keydown", async (e) => {
  if (!(e.ctrlKey && e.shiftKey && e.key.toLowerCase() === "q")) return;
  if (!state.started_at || state.finished_at) return;
  if (!confirm("Oturum durdurulsun mu? Şu ana kadarki cevaplar 'aborted' olarak kaydedilir.")) return;
  state.aborted = true;
  state.finished_at = now();
  document.querySelectorAll("video").forEach((v) => v.pause());
  await save("aborted");
  await stopCamera();
  ending(true);
});

// Leaving the setup page (menu links) must not leave the camera running.
window.addEventListener("pagehide", () => {
  if (!state.started_at) navigator.sendBeacon("/api/camera/stop");
});

window.addEventListener("beforeunload", (e) => {
  // Also while a save is still waiting for the server (retryTimer).
  if ((state.started_at && !state.finished_at) || retryTimer) { e.preventDefault(); e.returnValue = ""; }
});

async function main() {
  C = await (await fetch("/content.json")).json();
  await setup();
  await save("setup");
  await consent();
  await demographics();
  await save("demographics");
  await calibration();
  for (const [i, s] of state.sessions.entries()) {
    if (state.aborted) return;
    await story(s, i);
    await distraction(s, i);
    await quiz(s);
    await effort(s);
    await survey(s);
    if (i === 0) await rest();
  }
  await preference();
  await finish();
}

main().catch((e) => {
  show(h("div", { class: "panel experimenter" }, h("div", { class: "badge" }, "HATA"),
    h("h1", {}, "Bir sorun oluştu"), h("p", {}, String(e)),
    h("p", { class: "hint" }, "Ekran sunucusunun açık olduğunu kontrol edip sayfayı yenileyin.")));
  if (state.file_id) save("error");
});
