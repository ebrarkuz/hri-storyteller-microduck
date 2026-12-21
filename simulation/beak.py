"""Beak (lower jaw) animation for the moving video (v4).

The plan's "beak" block lists, per robot:
  speech: [{"robot", "from", "to"}]  a spoken line, from its first words to its last
          words (phrases as in gesture triggers). The jaw opens once per syllable of
          every word, timed by the TTS word boundaries.
  laugh:  [{"robot", "trigger", "dur"}]  quick open/close for dur seconds.
Eating needs no entry: every "yemek" gesture opens the beak before each peck
(gestures.PECKS) and chews after it.

Only the moving condition animates the beak; the static video keeps it closed.
All times are video seconds (word time + LEAD_IN_S), like the gesture events.
"""

from __future__ import annotations

import math

import gestures as G
from plan import LEAD_IN_S, find_phrase, norm

SPEECH_OPEN = 0.40     # rad, per syllable
LAUGH_OPEN = 0.45
LAUGH_HZ = 5.0         # open/close cycles per second
EAT_OPEN = 0.45
CHEW_OPEN = 0.20
VOWELS = set("aeıioöuü")


def _syllables(n: str) -> int:
    return max(1, sum(ch in VOWELS for ch in n))


def _find_after(words, phrase, i0):
    k = 1
    while True:
        i = find_phrase(words, phrase, k)       # raises when not found
        if i >= i0:
            return i
        k += 1


class Beak:
    def __init__(self, plan: dict, words: list[dict], planned):
        self.seg = {}                            # robot -> [(t0, t1, kind, data)]
        self.spans = []                          # (robot, kind, t0, t1, text) for the csv
        cfg = plan.get("beak", {})
        for it in cfg.get("speech", []):
            i0 = find_phrase(words, it["from"], int(it.get("occurrence", 1)))
            last = [t for t in it["to"].split() if norm(t)]
            i1 = _find_after(words, it["to"], i0) + len(last) - 1
            syl = []
            for w in words[i0:i1 + 1]:
                a, b = w["start"] + LEAD_IN_S, w["end"] + LEAD_IN_S
                n = _syllables(w["n"])
                for j in range(n):
                    syl.append((a + (b - a) * j / n, a + (b - a) * (j + 1) / n))
            t0, t1 = syl[0][0], syl[-1][1]
            self._add(it["robot"], t0, t1, "speech", syl)
            self.spans.append((it["robot"], "konusma", t0, t1, f'{it["from"]} … {it["to"]}'))
        for it in cfg.get("laugh", []):
            t0 = words[find_phrase(words, it["trigger"], int(it.get("occurrence", 1)))]["start"] + LEAD_IN_S
            t1 = t0 + float(it.get("dur", 1.2))
            self._add(it["robot"], t0, t1, "laugh", None)
            self.spans.append((it["robot"], "gulme", t0, t1, it["trigger"]))
        for p in planned:
            if p.gesture == "yemek":
                t0, t1 = p.start + G.PECKS[0] - 0.5, p.start + G.PECKS[-1] + 1.0
                self._add(p.robot, t0, t1, "eat", p.start)
                self.spans.append((p.robot, "yemek", t0, t1, p.trigger))
        self.spans.sort(key=lambda s: s[2])

    def _add(self, robot, t0, t1, kind, data):
        self.seg.setdefault(robot, []).append((t0, t1, kind, data))

    def angle(self, robot: str, t: float) -> float:
        best = 0.0
        for t0, t1, kind, data in self.seg.get(robot, ()):
            if not (t0 <= t <= t1):
                continue
            if kind == "speech":
                for k, (a, b) in enumerate(data):
                    if a <= t <= b:
                        amp = SPEECH_OPEN * (0.75, 1.0, 0.85)[k % 3]
                        best = max(best, amp * math.sin(math.pi * (t - a) / (b - a)))
                        break
            elif kind == "laugh":
                u = t - t0
                env = min(1.0, u / 0.15, (t1 - t) / 0.15)
                best = max(best, LAUGH_OPEN * env * abs(math.sin(math.pi * LAUGH_HZ * u)))
            else:                                        # eat: data = gesture start
                u = t - data
                a = 0.0
                for i, pk in enumerate(G.PECKS):
                    a = max(a, EAT_OPEN * math.exp(-((u - (pk - 0.18)) / 0.1) ** 2))
                    chews = (0.25, 0.45) if i < len(G.PECKS) - 1 else (0.25, 0.45, 0.65, 0.85)
                    for c in chews:
                        a = max(a, CHEW_OPEN * math.exp(-((u - (pk + c)) / 0.06) ** 2))
                best = max(best, a)
        return best
