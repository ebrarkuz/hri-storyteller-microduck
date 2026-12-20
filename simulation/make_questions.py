"""Build the question draft (markdown) with timings computed from the word timings.

    uv run python story/make_questions.py --story A [--words path]

For every question the anchor phrase (where the answer is spoken) is located in
the word timings; its video time is compared with Pıtır's gesture movement
windows [start - 1 s, start + 3 s] and with EVERY moving thing on screen:
  hareket     anchor overlaps a Pıtır window (or the rest of that gesture, v3)
  hareketsiz  anchor is >= 1 s away from every Pıtır window AND from every
              motion span (Pıtır's whole gesture, friend gestures, scene cuts,
              the object falling) -- so the moment is still in both videos
  SINIRDA     anything else -> rewrite the sentence or move the anchor
v4 question types (tip): hareket / hareketsiz are checked against the class above;
neden questions are timed and their class is only reported; sira and anafikir have no
anchor (anchor null) and no time. Writes story/stories/story_<X>_questions.md.
Edit the JSON source, then rerun.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from plan import LEAD_IN_S, STORIES, find_phrase, plan_story  # noqa: E402

MARGIN_S = 1.0


def _dist(s, e, w0, w1):
    return 0.0 if (s <= w1 and e >= w0) else (w0 - e if e < w0 else s - w1)


def classify(s, e, windows, spans):
    for w0, w1, g in windows:
        if s <= w1 and e >= w0:
            return "hareket", g, 0.0
    g, d = min(((g, _dist(s, e, w0, w1)) for w0, w1, g in windows + spans), key=lambda x: x[1])
    return ("hareketsiz" if d >= MARGIN_S else "SINIRDA"), g, d


def _ok(r) -> bool:
    """hareket / hareketsiz must land in their class; other tips are not checked."""
    return r["tip"] not in ("hareket", "hareketsiz") or r["kind"] == r["tip"]


def build(story: str, words_path: str | None = None) -> tuple[str, list[dict]]:
    events, world, _, words = plan_story(story, words_path)
    # v3: a window covers the gesture's whole span too (dans 12 s, donme 6.5 s: the
    # spin a question asks about comes several seconds after the gesture starts)
    windows = [(e.window[0], max(e.window[1], e.end), e.gesture) for e in events if e.robot == "pitir"]
    spans = ([(e.start, e.end, e.gesture if e.robot == "pitir" else f"{e.gesture} (arkadas)") for e in events]
             + [(w.start, w.end + (0.6 if w.kind == "obj" else 0.0), f"{w.kind}:{w.arg}") for w in world])
    with open(os.path.join(STORIES, f"story_{story}_questions.json"), encoding="utf-8") as f:
        qs = json.load(f)["questions"]
    rows = []
    for i, q in enumerate(qs, 1):
        if not q.get("anchor"):
            rows.append({**q, "n": i, "t0": None, "t1": None, "kind": "—", "near": None, "dist": None})
            continue
        k = find_phrase(words, q["anchor"])
        n = len([t for t in q["anchor"].split() if t.strip()])
        s = words[k]["start"] + LEAD_IN_S
        e = words[min(k + n - 1, len(words) - 1)]["end"] + LEAD_IN_S
        kind, g, d = classify(s, e, windows, spans)
        rows.append({**q, "n": i, "t0": s, "t1": e, "kind": kind, "near": g, "dist": d})

    L = [f"# Hikâye {story} — soru taslağı", "",
         "Otomatik üretildi (`story/make_questions.py`). Kaynak: "
         f"`story_{story}_questions.json`. Zamanlar **videonun** zaman çizgisine göredir "
         f"(baştaki {LEAD_IN_S:.0f} sn sessizlik dahil); hareket penceresi = jest başlangıcı −1 sn … +3 sn.", ""]
    tips = {}
    for r in rows:
        tips[r["tip"]] = tips.get(r["tip"], 0) + 1
    bad = [r["n"] for r in rows if not _ok(r)]
    L += ["**Soru tipleri:** " + ", ".join(f"{k} {v}" for k, v in tips.items())
          + (f" · ⚠ amaçlanan anla uyuşmayan: {bad}" if bad else " · tüm hareket/hareketsiz anlar doğrulandı"), ""]
    letters = "ABCD"
    for r in rows:
        mism = "" if _ok(r) else f" ⚠ amaçlanan: {r['tip']}"
        where = ("" if r["t0"] is None else
                 f"`{r['near']}` jesti penceresinde" if r["kind"] == "hareket"
                 else f"en yakın hareket: `{r['near']}`, {r['dist']:.1f} sn uzakta")
        L += [f"### {r['n']}. {r['q']}", ""]
        for j, o in enumerate(r["options"]):
            L.append(f"- {letters[j]}) {o}" + ("  ✔" if j == r["answer"] else ""))
        when = ("" if r["t0"] is None else
                f" · An: **{r['kind']}**{mism} · Geçtiği an: **{r['t0']:.1f}–{r['t1']:.1f} sn** "
                f"(\"{r['anchor']}\") · {where}")
        L += ["", f"Doğru cevap: **{letters[r['answer']]}** · Soru tipi: **{r['tip']}**{when}", ""]
    L += ["## Zaman çizelgesi", "",
          "Bütün jestler (Pıtır ve Bulut) ve top yalnızca *hareketli* videoda; *hareketsiz* videoda "
          "hiçbir robot kıpırdamaz, top her sette ilk konumunda durur. Sahne geçişleri iki videoda da var.", "",
          "| olay | robot | başlangıç | bitiş | pencere | tetikleyici |", "|---|---|---|---|---|---|"]
    rows_t = [(e.start, f"| {e.gesture} | {e.robot} | {e.start:.1f} | {e.end:.1f} | "
               + (f"{e.window[0]:.1f}–{e.window[1]:.1f}" if e.robot == "pitir" else "—") + f" | {e.trigger} |")
              for e in events]
    rows_t += [(w.start, f"| {'sahne geçişi → ' + w.arg if w.kind == 'cut' else w.kind + ': ' + w.arg} | dünya | "
                f"{w.start:.1f} | {w.end:.1f} | — | {w.trigger} |") for w in world]
    L += [r for _, r in sorted(rows_t)]
    return "\n".join(L) + "\n", rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", required=True)
    ap.add_argument("--words", default=None)
    a = ap.parse_args()
    md, rows = build(a.story, a.words)
    out = os.path.join(STORIES, f"story_{a.story}_questions.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write(md)
    for r in rows:
        if r["t0"] is None:
            print(f"{r['n']:2d} {r['tip']:10s}    —     {r['q']}")
            continue
        flag = "" if _ok(r) else "   <-- amaclanan: " + r["tip"]
        print(f"{r['n']:2d} {r['tip']:10s} {r['kind']:10s} {r['t0']:6.1f}s {r['dist']:4.1f}  {r['anchor']}{flag}")
    print(out)


if __name__ == "__main__":
    main()
