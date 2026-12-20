"""One table of all participant sessions saved by the screen.

    python -m screen.summary

Prints one row per participant and story, and writes the same table to
data/responses/ozet.csv (opens in Excel). Also checks that every participant
has a camera log with the same code in data/ (perception.logger output).
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESPONSES = DATA / "responses"
CONDITION_TR = {"gesture": "hareketli", "static": "hareketsiz"}
COLUMNS = ["kod", "grup", "deneyci", "durum", "oturum", "hikaye", "kosul", "dogru", "anafikir_dogru",
           "hareket_dogru", "hareketsiz_dogru", "canlilik", "sevimlilik", "ne_kadar_hareket",
           "uyum", "tercih", "kamera_kaydi", "kalibrasyon"]


def camera_logs(code):
    return [p.name for p in DATA.glob("*.csv")
            if p.name.split("_")[0].upper() == code.upper() and not p.name.startswith("validation_")]


def rows_of(state):
    code = state["participant"]
    logs = camera_logs(code)
    status = "durduruldu" if state.get("aborted") else "bitti" if state.get("finished_at") else "yarim"
    camera = state.get("camera", {})
    calibration = ("atlandi (kamerasiz)" if camera.get("skipped")
                   else "basarili" if camera.get("calibrated") else "yok")
    preference = (state.get("preference") or {}).get("condition", "")
    for s in state.get("sessions", []):
        quiz = s.get("quiz", [])
        part = lambda tip: sum(q["correct"] for q in quiz if q["tip"] == tip)
        count = lambda tip: sum(1 for q in quiz if q["tip"] == tip)
        main = [q for q in quiz if q["tip"] != "anafikir"]   # v4: 12 questions + main idea apart
        control = s.get("control", {})
        yield {
            "kod": code, "grup": state["group"], "deneyci": state["experimenter"], "durum": status,
            "oturum": s["session"], "hikaye": s["story"], "kosul": CONDITION_TR[s["condition"]],
            "dogru": f"{sum(q['correct'] for q in main)}/{len(main)}" if quiz else "",
            "anafikir_dogru": f"{part('anafikir')}/{count('anafikir')}" if count("anafikir") else "",
            "hareket_dogru": f"{part('hareket')}/{count('hareket')}" if quiz else "",
            "hareketsiz_dogru": f"{part('hareketsiz')}/{count('hareketsiz')}" if quiz else "",
            "canlilik": f"{s['animacy_mean']:.2f}" if "animacy_mean" in s else "",
            "sevimlilik": f"{s['likeability_mean']:.2f}" if "likeability_mean" in s else "",
            "ne_kadar_hareket": control.get("movement", ""), "uyum": control.get("fit", ""),
            "tercih": ("bu" if preference == s["condition"] else "esit" if preference == "same"
                       else "digeri" if preference else ""),
            "kamera_kaydi": ", ".join(logs) if logs else "YOK",
            "kalibrasyon": calibration,
        }


def main():
    files = sorted(RESPONSES.glob("*.json")) if RESPONSES.exists() else []
    if not files:
        raise SystemExit(f"Kayit yok: {RESPONSES}")
    table, seen = [], {}
    for path in files:
        state = json.loads(path.read_text(encoding="utf-8"))
        seen.setdefault(state["participant"].upper(), []).append(path.name)
        table.extend(rows_of(state))

    widths = {c: max(len(c), *(len(str(r[c])) for r in table)) for c in COLUMNS}
    print("  ".join(c.ljust(widths[c]) for c in COLUMNS))
    for r in table:
        print("  ".join(str(r[c]).ljust(widths[c]) for c in COLUMNS))

    out = RESPONSES / "ozet.csv"
    with out.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(table)

    print(f"\nKatilimci: {len(seen)}  |  tablo: {out}")
    warnings = [f"{code}: birden fazla ekran kaydi ({', '.join(names)})"
                for code, names in seen.items() if len(names) > 1]
    warnings += [f"{r['kod']}: kamera kaydi yok (kamera programi baska kodla mi calisti?)"
                 for r in table if r["kamera_kaydi"] == "YOK" and r["oturum"] == 1]
    warnings += [f"{r['kod']}: kod kucuk harfli, P01 gibi buyuk harf kullanin"
                 for r in table if r["oturum"] == 1 and r["kod"] != r["kod"].upper()]
    if warnings:
        print("\nUYARILAR:")
        print("\n".join(f"- {w}" for w in warnings))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
