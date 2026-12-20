"""Starts and stops Musab's camera program (perception.logger) for one participant.

The screen server runs it as a child process with the participant code that the
experimenter typed, so the camera log and the answers always carry the same code.
Its console output goes to data/logs/<code>_<time>.txt.
"""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
STATUS_URL = "http://127.0.0.1:8765/status"


def logger_status():
    """The running logger's /status, or None if nothing answers on its port."""
    try:
        with urlopen(STATUS_URL, timeout=0.8) as reply:
            return json.loads(reply.read())
    except (OSError, ValueError):
        return None


class Camera:
    def __init__(self, data_dir):
        self.logs = Path(data_dir) / "logs"
        self.process = None
        self.participant = ""
        self.output = None
        self.started = None
        self.lock = threading.Lock()

    def running(self):
        return self.process is not None and self.process.poll() is None

    def start(self, participant):
        with self.lock:
            self._stop()
            if logger_status() is not None:
                return {"ok": False, "error": "Başka bir kamera programı zaten açık (terminalde mi "
                        "başlatıldı?). Onu Ctrl+C ile kapatıp tekrar deneyin."}
            self.logs.mkdir(parents=True, exist_ok=True)
            self.output = self.logs / f"{participant}_{time.strftime('%Y%m%d_%H%M%S')}.txt"
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            with self.output.open("w", encoding="utf-8") as out:
                self.process = subprocess.Popen(
                    [sys.executable, "-u", "-m", "perception.logger", "--participant", participant],
                    cwd=ROOT, stdout=out, stderr=subprocess.STDOUT, creationflags=flags,
                    env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            self.participant, self.started = participant, time.time()
            return {"ok": True}

    def stop(self):
        with self.lock:
            return self._stop()

    def _stop(self):
        if not self.running():
            return False
        # The logger flushes the CSV after every frame, so ending it loses nothing.
        self.process.terminate()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
        # Forget it: a stopped camera is not a crashed one on the next setup page.
        self.process, self.output, self.participant, self.started = None, None, "", None
        return True

    def status(self):
        live = logger_status()
        state = {
            "participant": self.participant,
            "ours": self.running(),
            "reachable": live is not None,
            "face_detected": bool(live and live.get("face_detected")),
            "calibrated": bool(live and live.get("calibrated")),
            "exit_code": None if self.process is None else self.process.poll(),
            "seconds": round(time.time() - self.started) if self.started else None,
            "output": "",
        }
        if self.output and self.output.exists():
            lines = self.output.read_text(encoding="utf-8", errors="replace").splitlines()
            state["output"] = "\n".join(lines[-6:])
        return state
