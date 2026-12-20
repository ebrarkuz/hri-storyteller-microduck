"""Study screen: an experimenter area (PIN) and the participant session.

    python -m screen.server --open     # http://127.0.0.1:8780 in Chrome

/            experimenter area: start a session, see results (asks for the PIN)
/session     the participant session; starting it locks the experimenter area again

The server starts perception.logger (Musab's camera program) itself, with the
participant code typed on the session page, and stops it when the session ends.
Answers go to data/responses/<code>_<time>.json and .csv (data/ is not in git).
The PIN is in data/admin_pin.txt (made on the first start).
"""
import argparse
import csv
import hmac
import json
import re
import secrets
import threading
import time
import webbrowser
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from . import results
from .camera import Camera

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
STATIC = HERE / "static"
CONTENT = HERE / "content.json"
MEDIA = ROOT / "simulation" / "out"
STORIES = ROOT / "simulation" / "stories"
DATA = ROOT / "data"  # main() may point it elsewhere (--data)
VIDEOS = ["calibration.mp4", "A_moving.mp4", "A_static.mp4", "B_moving.mp4", "B_static.mp4"]

FILE_ID = re.compile(r"[A-Za-z0-9_-]+")
COOKIE = "deneyci"
ADMIN = {"pin": "", "token": None}
CAMERA = None  # set in main()
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".mp4": "video/mp4",
}
CSV_COLUMNS = ["participant", "group", "experimenter", "session", "story", "condition",
               "block", "item", "text", "response", "response_index", "correct",
               "category", "kategori", "jest", "shown_position", "order", "rt_ms", "time"]


def responses_dir():
    return DATA / "responses"


def inside(base, relative):
    """The file `relative` inside `base`, or None (blocks ../ tricks)."""
    path = (base / unquote(relative)).resolve()
    return path if path.is_relative_to(base.resolve()) and path.is_file() else None


def save(file_id, state, rows):
    folder = responses_dir()
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{file_id}.json"
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(target)
    # utf-8-sig so that Excel shows Turkish letters correctly.
    with (folder / f"{file_id}.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return target


class Handler(BaseHTTPRequestHandler):
    # ---------- experimenter login ----------
    def authed(self):
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        token = cookie[COOKIE].value if COOKIE in cookie else ""
        return bool(ADMIN["token"]) and hmac.compare_digest(token, ADMIN["token"])

    def read_body(self):
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length) or b"{}")

    def redirect(self, where):
        self.send_response(303)
        self.send_header("Location", where)
        self.send_header("Content-Length", "0")
        self.end_headers()

    # ---------- GET ----------
    def do_GET(self):
        url = urlparse(self.path)
        path = url.path
        if path == "/":
            return self.send_file(STATIC / "admin.html")
        if path == "/session":
            return self.send_file(STATIC / "index.html") if self.authed() else self.redirect("/")
        if path == "/api/admin/me":
            return self.send_json(200, {"authed": self.authed()})
        if path.startswith("/api/admin/") or path == "/api/exists":
            if not self.authed():
                return self.send_json(401, {"error": "PIN gerekli"})
            return self.admin_get(path, parse_qs(url.query))
        if path == "/content.json":
            return self.send_file(CONTENT)
        if path.startswith("/static/"):
            return self.send_file(inside(STATIC, path[len("/static/"):]))
        if path.startswith("/media/"):
            return self.send_file(inside(MEDIA, path[len("/media/"):]))
        match = re.fullmatch(r"/api/questions/([AB])", path)
        if match:
            return self.send_file(STORIES / f"story_{match.group(1)}_questions.json")
        if path == "/api/videos":
            return self.send_json(200, {
                name: {"size": (MEDIA / name).stat().st_size, "mtime": round((MEDIA / name).stat().st_mtime)}
                for name in VIDEOS if (MEDIA / name).is_file()})
        self.send_json(404, {"error": "not found"})

    def admin_get(self, path, query):
        if path == "/api/exists":
            code = query.get("participant", [""])[0]
            folder = responses_dir()
            files = (sorted(p.name for p in folder.glob(f"{code}_*.json"))
                     if FILE_ID.fullmatch(code) and folder.exists() else [])
            return self.send_json(200, {"files": files})
        if path == "/api/admin/camera":
            return self.send_json(200, CAMERA.status())
        if path == "/api/admin/participants":
            return self.send_json(200, results.participants(DATA))
        match = re.fullmatch(r"/api/admin/participant/([A-Za-z0-9_-]+)", path)
        if match:
            found = results.detail(DATA, match.group(1))
            return self.send_json(200, found) if found else self.send_json(404, {"error": "kayıt yok"})
        if path == "/api/admin/compare":
            return self.send_json(200, results.compare(DATA, everyone=query.get("all") == ["1"]))
        self.send_json(404, {"error": "not found"})

    # ---------- POST ----------
    def do_POST(self):
        path = urlparse(self.path).path
        try:
            body = self.read_body()
        except ValueError:
            return self.send_json(400, {"error": "gecersiz istek"})
        if path == "/api/admin/login":
            if ADMIN["pin"] and hmac.compare_digest(str(body.get("pin", "")), ADMIN["pin"]):
                ADMIN["token"] = secrets.token_hex(16)
                cookie = f"{COOKIE}={ADMIN['token']}; Path=/; HttpOnly; SameSite=Strict"
                return self.send_json(200, {"ok": True}, cookie=cookie)
            time.sleep(1)  # slows down guessing
            return self.send_json(403, {"error": "PIN yanlış"})
        if path == "/api/admin/lock":
            # Sent when a session starts (and by "Çıkış"): the participant cannot
            # get into the experimenter area again without the PIN.
            ADMIN["token"] = None
            return self.send_json(200, {"ok": True})
        if path == "/api/camera/stop":
            # Allowed without the PIN: the session page calls it when it ends.
            return self.send_json(200, {"stopped": CAMERA.stop()})
        if path == "/api/admin/camera/start":
            if not self.authed():
                return self.send_json(401, {"error": "PIN gerekli"})
            code = str(body.get("participant", ""))
            if not FILE_ID.fullmatch(code):
                return self.send_json(400, {"error": "Kod yalnızca harf ve rakam olmalı."})
            return self.send_json(200, CAMERA.start(code))
        if path != "/api/save":
            return self.send_json(404, {"error": "not found"})
        try:
            file_id, state, rows = body["file_id"], body["state"], body["rows"]
            if not FILE_ID.fullmatch(file_id):
                raise ValueError("file_id")
        except (ValueError, KeyError, TypeError) as error:
            return self.send_json(400, {"error": f"gecersiz kayit: {error}"})
        target = save(file_id, state, rows)
        print(f"kaydedildi ({state.get('last_stage')}): {target}")
        self.send_json(200, {"ok": True})

    def send_json(self, code, body, cookie=None):
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def send_file(self, path):
        """Static file with HTTP Range support (browsers need it for video)."""
        if path is None or not path.is_file():
            return self.send_json(404, {"error": "dosya yok"})
        size = path.stat().st_size
        start, end, status = 0, size - 1, 200
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "").strip())
        if match and (match.group(1) or match.group(2)):
            if match.group(1):
                start = int(match.group(1))
                end = min(int(match.group(2)) if match.group(2) else size - 1, size - 1)
            else:
                start = max(0, size - int(match.group(2)))
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            status = 206
        self.send_response(status)
        self.send_header("Content-Type", TYPES.get(path.suffix.lower(), "application/octet-stream"))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "no-store")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with path.open("rb") as file:
                file.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = file.read(min(1 << 16, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # the browser stopped reading (normal for video)

    def log_message(self, *args):
        pass


def read_pin():
    path = DATA / "admin_pin.txt"
    if not path.exists():
        DATA.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{secrets.randbelow(10000):04d}\n", encoding="utf-8")
    return path.read_text(encoding="utf-8").strip(), path


def warm_up():
    """Loads pandas and reads the camera logs once, so the results page opens fast."""
    try:
        results.participants(DATA)
    except Exception as error:  # only a speed-up; the page reports real errors itself
        print(f"UYARI: sonuclar onceden yuklenemedi: {error}")


def main():
    global DATA, CAMERA
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8780)
    parser.add_argument("--open", action="store_true", help="sayfayi tarayicida ac")
    parser.add_argument("--data", default=str(DATA), help="veri klasoru (deneme icin baska klasor)")
    args = parser.parse_args()
    DATA = Path(args.data).resolve()
    CAMERA = Camera(DATA)
    ADMIN["pin"], pin_path = read_pin()

    missing = [name for name in VIDEOS if not (MEDIA / name).is_file()]
    if missing:
        print(f"UYARI: video eksik ({MEDIA}): {', '.join(missing)}")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}"
    print(f"Deney ekrani: {url}\nDeneyci PIN: {ADMIN['pin']}  ({pin_path})\n"
          f"Veri: {DATA}\nKapatmak icin Ctrl+C")
    threading.Thread(target=warm_up, daemon=True).start()
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        CAMERA.stop()
        server.server_close()


if __name__ == "__main__":
    main()
