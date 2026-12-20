"""Everything the results pages show, as plain JSON-ready dicts.

Joins three sources per participant:
  data/responses/<code>_<time>.json/.csv  answers (this screen)
  data/<code>_<time>.csv                  camera log (perception.logger, Musab)
  simulation/out, simulation/stories      gesture onsets and question moments (Ebrar)

Attention numbers come from Musab's analysis.attention.measure() and
perception.core.remove_blinks(), the paired tests from analysis.attention.compare(),
so they match what the report's analysis prints.
"""
import csv
import json
import math
import re
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "simulation" / "out"
STORIES = ROOT / "simulation" / "stories"
CONTENT = Path(__file__).resolve().parent / "content.json"
LOG_NAME = re.compile(r"(.+)_(\d{8}_\d{6})\.csv")
STUDY_CODE = re.compile(r"P\d+")  # analysis.attention only reads P*.csv
MATCH_BY_TIME = timedelta(minutes=20)

_cache, _cache_lock = {}, threading.Lock()


def _attention():
    """Musab's modules, imported on first use (pandas/scipy load slowly)."""
    from analysis import attention
    from perception.core import load_config, remove_blinks
    return attention, load_config, remove_blinks


def clean(value):
    """JSON cannot carry NaN; numpy numbers become plain floats."""
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def local(iso):
    """Browser UTC time ('...Z') -> naive local time, like the logger's file names."""
    if not iso:
        return None
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone().replace(tzinfo=None)


# ---------- stimuli (Ebrar) ----------
def stimuli(story):
    """Pitir's gesture spans and each question's moment, in video seconds."""
    from stimuli.make_timelines import PAD_S, phrase_starts
    gestures = []
    path = OUT / f"{story}_gestures.csv"
    if path.exists():
        with path.open(encoding="utf-8") as file:
            for r in csv.DictReader(file):
                if r["robot"] == "pitir":
                    gestures.append({"name": r["jest_adi"], "start": float(r["baslangic_sn"]),
                                     "end": float(r["bitis_sn"]), "words": r["tetikleyici_kelime"]})
    questions = []
    words_path, q_path = STORIES / f"story_{story}_words.json", STORIES / f"story_{story}_questions.json"
    if words_path.exists() and q_path.exists():
        words = json.loads(words_path.read_text(encoding="utf-8"))["words"]
        for k, q in enumerate(json.loads(q_path.read_text(encoding="utf-8"))["questions"], 1):
            # Order and main-idea questions have no single moment in the video.
            times = [s + PAD_S for s in phrase_starts(words, q["anchor"])] if q.get("anchor") else []
            # When the phrase is said twice, take the time Pitir acts it out.
            during = [t for t in times if any(g["start"] - 1 <= t <= g["end"] for g in gestures)]
            questions.append({"id": f"{story}_q{k}", "q": q["q"], "options": q["options"],
                              "answer": q["answer"], "anchor": q.get("anchor"),
                              "time": (during or times or [None])[0]})
    return {"gestures": gestures, "questions": questions}


def video_changed_after(name, when):
    """True if the video file on disk is newer than the session that showed it."""
    path = OUT / name
    return bool(when and path.exists() and datetime.fromtimestamp(path.stat().st_mtime) > when)


# ---------- camera logs (Musab) ----------
def camera_logs(data_dir):
    logs = []
    for path in Path(data_dir).glob("*.csv"):
        m = LOG_NAME.fullmatch(path.name)
        if m and not path.name.startswith("validation_"):
            logs.append({"path": path, "code": m.group(1),
                         "start": datetime.strptime(m.group(2), "%Y%m%d_%H%M%S")})
    return logs


def match_log(state, logs):
    """Camera log for these answers: same code first, else the one started just before."""
    start = local(state.get("started_at"))
    if start is None:
        return None, ""
    code = state["participant"].upper()
    before = [l for l in logs if l["start"] <= start + timedelta(minutes=2)]
    same = [l for l in before if l["code"].upper() == code]
    if same:
        return max(same, key=lambda l: l["start"]), "kod"
    near = [l for l in before if start - l["start"] <= MATCH_BY_TIME]
    if near:
        return max(near, key=lambda l: l["start"]), "saat"
    return None, ""


def playbacks(path):
    """Every playback in a camera log (not only the last per session number,
    so a replayed test run does not hide the real one). Cached by file size."""
    key = (str(path), path.stat().st_size, path.stat().st_mtime)
    with _cache_lock:
        if key in _cache:
            return _cache[key]
    import pandas as pd
    _, load_config, remove_blinks = _attention()
    log = pd.read_csv(path, dtype={"event": str, "story": str, "condition": str})
    calibrated = bool(((log.event == "calibration_end") & log.head_yaw.notna()).any())
    found, start = [], None
    for i, event in log.event.dropna().items():
        if event == "playback_start":
            start = i
        elif event == "playback_end" and start is not None:
            row = log.loc[start]
            frames = log.loc[start:i]
            frames = frames[frames.event.isna()].copy()
            frames["t"] = frames.timestamp - row.timestamp
            if "screen_facing_head" in frames and frames.screen_facing_head.notna().all():
                frames["screen_facing"] = remove_blinks(
                    frames.t.to_numpy(), frames.screen_facing, frames.screen_facing_head,
                    load_config()["blink_max_s"])
            found.append({"session": int(row.session), "story": row.story,
                          "condition": row.condition, "frames": frames,
                          "duration": float(log.timestamp[i] - row.timestamp)})
            start = None
    result = {"calibrated": calibrated, "playbacks": found}
    with _cache_lock:
        if len(_cache) > 40:
            _cache.clear()
        _cache[key] = result
    return result


def attention_of(session, log, with_series=False):
    """Musab's measures for one watched video, or None without a usable recording."""
    if log is None:
        return None
    attention, _, _ = _attention()
    same = [p for p in playbacks(log["path"])["playbacks"]
            if p["story"] == session["story"] and p["condition"] == session["condition"]]
    if not same:
        return None
    full = [p for p in same if p["duration"] >= 60]
    p = (full or same)[-1]
    if p["frames"].empty:
        return None
    onsets = [g["start"] for g in stimuli(session["story"])["gestures"]]
    result = {**attention.measure(p["frames"], onsets), "duration": p["duration"],
              "min_face_share": attention.CONFIG["min_face_share"]}
    if with_series:
        frames = p["frames"]
        bins = (frames.t // 1).astype(int)
        grouped = frames.groupby(bins)
        result["series"] = [{"t": int(t), "facing": f, "face": d} for t, f, d in zip(
            grouped.screen_facing.mean().index, grouped.screen_facing.mean(), grouped.face_detected.mean())]
    return result


# ---------- answers (this screen) ----------
def responses(data_dir):
    folder = Path(data_dir) / "responses"
    states = []
    for path in sorted(folder.glob("*.json")) if folder.exists() else []:
        try:
            states.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return states


def answer_rows(data_dir, file_id):
    """The CSV the screen saved: it has the question text as it was shown."""
    path = Path(data_dir) / "responses" / f"{file_id}.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def status_of(state):
    return "durduruldu" if state.get("aborted") else "bitti" if state.get("finished_at") else "yarım"


TIPS = {  # question type in Ebrar's questions.json -> label (v4: 3/5/2/2/1)
    "hareket": "hareket anı", "hareketsiz": "hareketsiz an", "neden": "neden",
    "sira": "sıra", "anafikir": "ana fikir",
}


def quiz_scores(quiz):
    """Correct counts: all but the main-idea question (H1 total, as the screen
    saves it), and per question type."""
    main = [q for q in quiz if q.get("tip") != "anafikir"]
    scores = {"quiz_main": sum(q["correct"] for q in main) if main else None,
              "quiz_main_total": len(main) or None, "by_tip": {}}
    for tip in TIPS:
        part = [q for q in quiz if q.get("tip") == tip]
        scores[f"quiz_{tip}"] = sum(q["correct"] for q in part) if part else None
        if part:
            scores["by_tip"][tip] = [scores[f"quiz_{tip}"], len(part)]
    return scores


def missing_of(state, sessions, log):
    """What a finished session should contain but does not. Blocks that the
    screen version of that session did not have yet (effort, closing: v2) are
    not asked for. Unfinished sessions are reported by their status instead."""
    if status_of(state) != "bitti":
        return []
    content = json.loads(CONTENT.read_text(encoding="utf-8"))
    v2 = state.get("version", 1) >= 2
    camera = state.get("camera", {})
    out = []
    if not state.get("consent_at"):
        out.append("Onam saati kayıtlı değil.")
    answered = state.get("demographics") or {}
    if v2 and any(q["id"] not in answered for q in content["demographics"]):  # v1 asked other items
        out.append("Demografik sorular eksik.")
    if not camera.get("skipped"):
        if not camera.get("calibrated"):
            out.append("Kalibrasyon başarısız.")
        if log is None:
            out.append("Kamera kaydı bulunamadı.")
        failed = [e for e in state.get("events", []) if not e.get("ok")]
        if failed:
            out.append(f"{len(failed)} video/kalibrasyon olayı kamera programına ulaşmadı.")
    effort_ids = [it["id"] for it in content.get("effort", {}).get("items", [])]
    for s, summary in zip(state.get("sessions", []), sessions):
        tag = f"{s['session']}. video"
        if not s.get("video_ended_at"):
            out.append(f"{tag}: video sonuna kadar izlenmedi.")
        shown, given = len(s.get("quiz_order", [])), len(s.get("quiz", []))
        if not shown or given < shown:
            out.append(f"{tag}: hikâye soruları {given}/{shown or '?'} cevaplı.")
        if v2 and any(i not in (s.get("effort") or {}) for i in effort_ids):
            out.append(f"{tag}: zihinsel çaba / ilgi eksik.")
        if sum(v is not None for v in (s.get("godspeed") or {}).values()) < len(content["godspeed"]["items"]):
            out.append(f"{tag}: robot anketi eksik.")
        control = s.get("control") or {}
        if control.get("movement") is None or (s["condition"] == "gesture" and control.get("fit") is None):
            out.append(f"{tag}: kontrol soruları eksik.")
        if log is not None and not camera.get("skipped"):
            a = summary["attention"]
            if a is None:
                out.append(f"{tag}: kamera kaydında bu video yok.")
            elif a["face_share"] < a["min_face_share"]:
                out.append(f"{tag}: yüz sürenin yalnızca %{round(100 * a['face_share'])} kadarında göründü "
                           "(kamera analizine girmez).")
    if not state.get("preference"):
        out.append("Tercih sorusu eksik.")
    if v2:
        closing = state.get("closing") or {}
        if not closing.get("heard_before") or not closing.get("av_problem"):
            out.append("Kapanış soruları eksik.")
    return out


def overview(state, logs, with_series=False):
    log, matched_by = match_log(state, logs)
    log_info = playbacks(log["path"]) if log else None
    warnings = []
    closing = state.get("closing") or {}
    if closing.get("heard_before") == "Evet":
        warnings.append("Hikâyelerden birini daha önce duymuş (o hikâyenin verisi ayrıca incelenmeli).")
    if closing.get("av_problem") == "Evet":
        warnings.append(f"Ses/görüntü sorunu bildirdi: {closing.get('av_detail') or '(açıklama yok)'}")
    if matched_by == "saat":
        warnings.append(f"Kamera kaydının kodu farklı ({log['code']}); başlama saatine göre eşleştirildi.")
    if state["participant"] != state["participant"].upper():
        warnings.append("Kod küçük harfli; Musab'ın analizi yalnızca P01 gibi büyük harfli kodları okur.")
    sessions = []
    for s in state.get("sessions", []):
        started = local(s.get("video_started_at"))
        changed = video_changed_after(s.get("video", ""), started)
        if changed:
            warnings.append(f"{s['video']} bu oturumdan sonra yeniden üretilmiş; "
                            "jest ve soru işaretleri yeni videoya göre.")
        sessions.append({
            "session": s["session"], "story": s["story"], "condition": s["condition"],
            "video": s.get("video"), "watched": bool(s.get("video_ended_at")),
            # Counted from the answers: a quiz cut short has no saved total.
            "quiz_correct": sum(q["correct"] for q in s.get("quiz", [])) if s.get("quiz") else None,
            "quiz_total": len(s.get("quiz", [])) or None,
            "animacy": s.get("animacy_mean"), "likeability": s.get("likeability_mean"),
            "movement": (s.get("control") or {}).get("movement"),
            "fit": (s.get("control") or {}).get("fit"),
            "effort": (s.get("effort") or {}).get("effort"),
            "interest": (s.get("effort") or {}).get("interest"),
            **quiz_scores(s.get("quiz", [])),
            "attention": attention_of(s, log, with_series),
            "video_changed": changed,
        })
    return {
        "file_id": state["file_id"], "participant": state["participant"],
        "group": state.get("group"), "experimenter": state.get("experimenter"),
        "started_at": state.get("started_at"), "finished_at": state.get("finished_at"),
        "status": status_of(state), "study_code": bool(STUDY_CODE.fullmatch(state["participant"])),
        "preference": (state.get("preference") or {}).get("condition"),
        "camera": {"log": log["path"].name if log else None, "matched_by": matched_by,
                   "calibrated": bool(log_info and log_info["calibrated"]),
                   "skipped": bool(state.get("camera", {}).get("skipped"))},
        "sessions": sessions, "warnings": warnings, "missing": missing_of(state, sessions, log),
    }


def participants(data_dir):
    logs = camera_logs(data_dir)
    rows = [overview(s, logs) for s in responses(data_dir)]
    counts = {}
    for r in rows:
        counts[r["participant"].upper()] = counts.get(r["participant"].upper(), 0) + 1
    for r in rows:
        if counts[r["participant"].upper()] > 1:
            r["warnings"].append("Bu kodla birden fazla kayıt var.")
    rows.sort(key=lambda r: r["started_at"] or "", reverse=True)
    linked = {r["camera"]["log"] for r in rows}
    unlinked = sorted(l["path"].name for l in logs if l["path"].name not in linked)
    return clean({"participants": rows, "unlinked_logs": unlinked})


def detail(data_dir, file_id):
    state = next((s for s in responses(data_dir) if s.get("file_id") == file_id), None)
    if state is None:
        return None
    result = overview(state, camera_logs(data_dir), with_series=True)
    content = json.loads(CONTENT.read_text(encoding="utf-8"))
    labels = {it["id"]: it for it in content["godspeed"]["items"]}
    shown = {(r["session"], r["item"]): r for r in answer_rows(data_dir, file_id) if r["block"] == "quiz"}
    for s_out, s in zip(result["sessions"], state.get("sessions", [])):
        current = stimuli(s["story"])
        by_id = {q["id"]: q for q in current["questions"]}
        quiz = []
        for item in sorted(s.get("quiz", []), key=lambda x: x["order"]):
            row = shown.get((str(s["session"]), item["id"]), {})
            q_now = by_id.get(item["id"], {})
            text = item.get("q") or row.get("text") or q_now.get("q", "")
            options = item.get("options") or (q_now.get("options") if q_now.get("q") == text else None)
            quiz.append({
                "id": item["id"], "order": item["order"], "q": text, "tip": item.get("tip"),
                "tip_label": TIPS.get(item.get("tip"), item.get("tip") or ""), "jest": item.get("jest", ""),
                "given": row.get("response") or (options[item["answer"]] if options else None),
                "correct_text": options[item["correct_answer"]] if options else None,
                "correct": item["correct"], "rt_ms": item.get("rt_ms"),
                "time": q_now.get("time") if q_now.get("q") == text else None,
            })
        s_out["quiz"] = quiz
        s_out["godspeed"] = [{"id": k, "scale": labels.get(k, {}).get("scale"),
                              "left": labels.get(k, {}).get("left", k),
                              "right": labels.get(k, {}).get("right", ""), "value": v}
                             for k, v in (s.get("godspeed") or {}).items()]
        s_out["gestures"] = current["gestures"]
    result.update({
        "demographics": [{"q": q["q"], "a": state.get("demographics", {}).get(q["id"])}
                         for q in content["demographics"]],
        "preference_answer": (state.get("preference") or {}).get("answer"),
        "comment": state.get("comment", ""),
        "consent_at": state.get("consent_at"),
        "break_s": state.get("break_s"),
        # Closing questions (v2 screen): text key in content.json -> key in state["closing"]
        "closing": [{"q": content["texts"][text_key], "a": state["closing"].get(key)}
                    for text_key, key in (("heard_q", "heard_before"), ("av_q", "av_problem"),
                                          ("av_detail_q", "av_detail"), ("purpose_q", "purpose_guess"))
                    if text_key in content["texts"]] if state.get("closing") else [],
        "calibration": state.get("camera", {}),
    })
    return clean(result)


# ---------- gesture vs static ----------
MEASURES = [  # key, label, scale, source
    ("quiz_main", "Doğru cevap, ana fikir hariç (12)", 1, "answers"),
    ("quiz_hareket", "Doğru: hareket anı soruları (3)", 1, "answers"),
    ("quiz_hareketsiz", "Doğru: hareketsiz an soruları (5)", 1, "answers"),
    ("effort", "Zihinsel çaba (1–9)", 1, "answers"),
    ("interest", "İlgi (1–7)", 1, "answers"),
    ("animacy", "Canlılık (1–5)", 1, "answers"),
    ("likeability", "Sevimlilik (1–5)", 1, "answers"),
    ("movement", "Ne kadar hareket etti (1–5)", 1, "answers"),
    ("screen_ratio", "Ekrana bakma, tüm video (%)", 100, "camera"),
    ("window_ratio", "Ekrana bakma, jest anlarında (%)", 100, "camera"),
    ("lookaways", "Bakışı kaçırma (sayı)", 1, "camera"),
]


def compare(data_dir, everyone=False):
    attention, _, _ = _attention()
    logs = camera_logs(data_dir)
    states = [s for s in responses(data_dir) if s.get("finished_at") and not s.get("aborted")
              and (everyone or STUDY_CODE.fullmatch(s["participant"]))]
    people, series, items = [], {}, {}
    for state in states:
        row = overview(state, logs, with_series=True)
        person = {"file_id": row["file_id"], "participant": row["participant"],
                  "preference": row["preference"], "values": {}}
        for s in row["sessions"]:
            values = {key: s.get(key) for key, _, _, source in MEASURES if source == "answers"}
            a = s["attention"]
            if a and a["face_share"] >= a["min_face_share"]:
                values.update({k: a[k] for k in ("screen_ratio", "window_ratio", "lookaways")})
                for point in a.get("series", []):
                    key = (s["story"], s["condition"], point["t"])
                    series.setdefault(key, []).append(point["facing"])
            person["values"][s["condition"]] = {"story": s["story"], **values}
        people.append(person)
        for r in answer_rows(data_dir, state["file_id"]):
            if r["block"] == "quiz" and r["correct"] != "":
                key = (r["item"], r["text"])
                entry = items.setdefault(key, {"id": r["item"], "q": r["text"],
                                               "tip": TIPS.get(r.get("category"), r.get("category", "")),
                                               "gesture": [0, 0], "static": [0, 0]})
                entry[r["condition"]][0] += int(r["correct"])
                entry[r["condition"]][1] += 1

    tests = []
    for key, label, scale, source in MEASURES:
        pairs = [(p["values"]["gesture"].get(key), p["values"]["static"].get(key))
                 for p in people if "gesture" in p["values"] and "static" in p["values"]]
        pairs = [(g, s) for g, s in pairs if g is not None and s is not None]
        result = attention.compare([g for g, _ in pairs], [s for _, s in pairs]) if pairs else {"n": 0}
        tests.append({"key": key, "label": label, "scale": scale, "source": source, **result})

    curves = {}
    for (story, condition, t), values in sorted(series.items()):
        curves.setdefault(story, {}).setdefault(condition, []).append(
            {"t": t, "facing": sum(values) / len(values), "n": len(values)})
    prefs = {"gesture": 0, "static": 0, "same": 0}
    for p in people:
        if p["preference"] in prefs:
            prefs[p["preference"]] += 1
    return clean({"people": people, "tests": tests, "curves": curves, "preference": prefs,
                  "items": sorted(items.values(), key=lambda e: (e["id"][0], int(e["id"].split("q")[-1]))),
                  "onsets": {st: [g["start"] for g in stimuli(st)["gestures"]] for st in "AB"},
                  "everyone": everyone})
