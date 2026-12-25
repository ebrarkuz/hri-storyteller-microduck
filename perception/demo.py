"""Presentation demos (NOT used in the experiment). Nothing is written to disk.

    python -m perception.demo live                       # live screen-facing estimate
    python -m perception.demo loop                       # closed-loop attention demo
    python -m perception.demo loop --story B --start 85  # other story / start second

live: webcam image with the screen-facing decision of every frame, the numbers
      the experiment stores (head yaw/pitch, gaze, eye closure, smile) and a
      10-second timeline. Same code and thresholds as perception.logger.
loop: the gesture video plays with sound. If the viewer looks away for
      LOOKAWAY_S seconds the story pauses, the robot turns to the camera,
      waves/nods (simulation/out/attention_*.mp4) and calls the viewer in the
      story voice (attention_voice_*.mp3, English caption on screen). When the
      viewer looks back it says "There you are! Let's go on." and the story
      resumes a little before the point they missed. Same rule and thresholds
      as the experiment.
      Presentation only: the experiment never reacts to the viewer.

The first 3 s are calibration: look at the middle of the screen.
Keys: c recalibrate, f fullscreen on/off, r restart story (loop), q / Esc quit.
Needs imageio-ffmpeg for the story sound (demo only, not in requirements.txt):
    uv pip install --python .venv/Scripts/python.exe imageio-ffmpeg
"""
import argparse
import subprocess
import threading
import time
from collections import deque
from pathlib import Path

import numpy as np

from .core import (BASELINE, FaceTracker, baseline_from, is_head_facing, is_screen_facing,
                   load_config, open_camera)

ROOT = Path(__file__).resolve().parent.parent
MEDIA = ROOT / "simulation" / "out"
ATTENTION_CLIPS = ["attention_selam.mp4", "attention_sallama.mp4",
                   "attention_heyecan.mp4", "attention_merak.mp4"]
CALIB_S = 3.0        # calibration length
CALIB_DELAY_S = 2.0  # time to look up from the keyboard before calibration samples
LOOKAWAY_S = 2.5     # continuous look-away that triggers the robot
COOLDOWN_S = 4.0     # no new trigger this soon after the story resumes
BACK_S = 0.5         # looking back this long resumes the story
REWIND_S = 0.5       # extra rewind before the moment the viewer looked away
MAX_CLIPS = 3        # attention-getters in a row before just waiting
# spoken attention calls (same TTS voice as the stories) with English captions
VOICE_CALLS = [("attention_voice_1.mp3", "Psst! Look here, the story goes on!"),
               ("attention_voice_2.mp3", "Hey, where are you? The best part is coming!"),
               ("attention_voice_3.mp3", "Are you listening? Come, let's go on together!")]
VOICE_BACK = ("attention_voice_back.mp3", "There you are! Let's go on.")
W, H = 1280, 720
WIN = "Microduck demo (q: quit, c: recalibrate, f: fullscreen)"

GREEN, RED, GRAY = (60, 200, 60), (50, 50, 230), (150, 150, 150)
WHITE, BLACK, YELLOW = (255, 255, 255), (0, 0, 0), (0, 215, 255)


# ---------------------------------------------------------------- attention
class Attention:
    """Per-frame screen-facing decision, as in the experiment, plus a blink
    filter (an eye-only miss shorter than blink_max_s still counts as facing)."""

    def __init__(self, config, head_only=False):
        self.config = config
        self.head_only = head_only
        self.baseline = None
        self.calib_start = None
        self.samples = []
        self.miss_start = None
        self.eye_only = True
        self.facing = False
        self.away_s = 0.0
        self.features = {"face_detected": 0}
        self.history = deque()          # (t, facing) for the timeline
        self.n_frames = self.n_facing = 0

    def recalibrate(self, t):
        self.baseline, self.calib_start, self.samples = None, t + CALIB_DELAY_S, []
        self.history.clear()
        self.n_frames = self.n_facing = 0

    @property
    def calibrating(self):
        return self.baseline is None

    def update(self, t, features):
        self.features = features
        face = bool(features["face_detected"])
        if self.calibrating:
            if self.calib_start is None:
                self.calib_start = t + CALIB_DELAY_S
            if t < self.calib_start:
                return
            if face:
                self.samples.append([features[k] for k in BASELINE])
            if t - self.calib_start >= CALIB_S:
                self.baseline = baseline_from(self.samples)
                if self.baseline is None:      # no face seen: try again
                    self.calib_start = t
            return
        head = face and is_head_facing(features, self.baseline, self.config)
        raw = head if self.head_only else (
            face and is_screen_facing(features, self.baseline, self.config))
        if raw:
            self.miss_start, self.eye_only = None, True
        else:
            if self.miss_start is None:
                self.miss_start, self.eye_only = t, True
            self.eye_only &= head
        self.facing = raw or (self.eye_only and t - self.miss_start < self.config["blink_max_s"])
        self.away_s = 0.0 if self.facing else t - self.miss_start
        self.history.append((t, self.facing))
        while self.history and t - self.history[0][0] > 10.0:
            self.history.popleft()
        self.n_frames += 1
        self.n_facing += self.facing

    def relative(self):
        """Feature values minus the calibration baseline."""
        f, b = self.features, self.baseline or (0, 0, 0, 0)
        return {"yaw": f["head_yaw"] - b[0], "pitch": f["head_pitch"] - b[1],
                "gaze_x": f["gaze_x"] - b[2], "gaze_y": f["gaze_y"] - b[3]}


# ---------------------------------------------------------------- drawing
def put(img, text, org, scale=0.7, color=WHITE, thick=2):
    import cv2
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_DUPLEX, scale, BLACK, thick + 3, cv2.LINE_AA)
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_DUPLEX, scale, color, thick, cv2.LINE_AA)


def status_of(att):
    if att.calibrating:
        start = att.calib_start or time.monotonic() + CALIB_DELAY_S
        if time.monotonic() < start:
            return "GET READY: look at the dot in the middle", YELLOW
        left = max(0.0, CALIB_S - (time.monotonic() - start))
        return f"CALIBRATING: look at the screen ({left:.0f})", YELLOW
    if not att.features["face_detected"]:
        return "NO FACE", GRAY
    if att.facing:
        return "LOOKING AT SCREEN", GREEN
    return f"LOOKING AWAY  {att.away_s:.1f} s", RED


def timeline(img, att, x, y, w, h, now):
    import cv2
    cv2.rectangle(img, (x, y), (x + w, y + h), (40, 40, 40), -1)
    for t, facing in att.history:
        px = x + int(w * (1 - (now - t) / 10.0))
        cv2.line(img, (px, y), (px, y + h), GREEN if facing else RED, 3)
    cv2.rectangle(img, (x, y), (x + w, y + h), WHITE, 1)
    put(img, "-10 s", (x, y + h + 22), 0.5)
    put(img, "now", (x + w - 34, y + h + 22), 0.5)


class KeepResult:
    """Wraps FaceTracker's landmarker to keep the last result for drawing
    (perception.core stays unchanged; the experiment never draws anything)."""

    def __init__(self, landmarker):
        self.landmarker, self.last = landmarker, None

    def detect_for_video(self, *args):
        self.last = self.landmarker.detect_for_video(*args)
        return self.last

    def close(self):
        self.landmarker.close()


def last_landmarks(tracker):
    keep = getattr(tracker, "_landmarker", None)
    result = getattr(keep, "last", None)
    return result.face_landmarks[0] if result is not None and result.face_landmarks else None


def draw_mesh(frame, landmarks):
    """A light MediaPipe overlay: face outline, eyes, brows, lips, irises and an
    arrow along the face normal (where the head points). Drawn half-transparent."""
    import cv2
    from mediapipe.tasks.python.vision import FaceLandmarksConnections as C
    h, w = frame.shape[:2]
    pts = np.array([(p.x * w, p.y * h, p.z * w) for p in landmarks])
    xy = pts[:, :2].astype(int)
    overlay = frame.copy()

    def lines(connections, col):
        for c in connections:
            cv2.line(overlay, tuple(xy[c.start]), tuple(xy[c.end]), col, 1, cv2.LINE_AA)

    lines(C.FACE_LANDMARKS_FACE_OVAL, (235, 235, 235))
    for part in (C.FACE_LANDMARKS_LEFT_EYE, C.FACE_LANDMARKS_RIGHT_EYE,
                 C.FACE_LANDMARKS_LEFT_EYEBROW, C.FACE_LANDMARKS_RIGHT_EYEBROW,
                 C.FACE_LANDMARKS_LIPS):
        lines(part, (120, 230, 255))
    if len(pts) > 473:   # iris landmarks 468-477
        lines(C.FACE_LANDMARKS_LEFT_IRIS, (255, 200, 80))
        lines(C.FACE_LANDMARKS_RIGHT_IRIS, (255, 200, 80))
    # face normal from eye corners (33, 263) and forehead-chin (10, 152)
    normal = np.cross(pts[263] - pts[33], pts[152] - pts[10])
    if normal[2] > 0:            # point it out of the face, towards the camera
        normal = -normal
    normal /= np.linalg.norm(normal) + 1e-9
    nose = pts[1, :2]
    tip = nose + normal[:2] * 0.25 * w
    cv2.arrowedLine(overlay, tuple(nose.astype(int)), tuple(tip.astype(int)), (255, 120, 255), 2,
                    cv2.LINE_AA, tipLength=0.25)
    cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)


def target(img):
    """Dot in the middle of the screen to look at during calibration."""
    import cv2
    c = (W // 2, H // 2)
    cv2.circle(img, c, 34, BLACK, -1, cv2.LINE_AA)
    cv2.circle(img, c, 30, YELLOW, 4, cv2.LINE_AA)
    cv2.circle(img, c, 9, YELLOW, -1, cv2.LINE_AA)


def camera_view(frame, w, h, landmarks=None):
    import cv2
    if landmarks is not None:
        frame = frame.copy()
        draw_mesh(frame, landmarks)
    return cv2.resize(cv2.flip(frame, 1), (w, h))   # mirrored, like a selfie view


# ---------------------------------------------------------------- live demo
def draw_live(frame, att, now, landmarks=None):
    import cv2
    img = np.full((H, W, 3), 25, np.uint8)
    put(img, "Live screen-facing estimate  (webcam + MediaPipe Face Landmarker)", (20, 34), 0.8)
    text, color = status_of(att)
    cv2.rectangle(img, (15, 48), (1265, 98), color, -1)
    put(img, text, (30, 86), 1.1, WHITE, 2)
    # two camera panels, 4:3
    panels = [((15, 108), camera_view(frame, 620, 465), "Webcam (never saved)"),
              ((645, 108), camera_view(frame, 620, 465, landmarks),
               "MediaPipe landmarks + head direction")]
    for (x0, y0), view, label in panels:
        img[y0:y0 + 465, x0:x0 + 620] = view
        cv2.rectangle(img, (x0, y0), (x0 + 620, y0 + 465), color, 3)
        put(img, label, (x0 + 12, y0 + 452), 0.6)

    if att.features["face_detected"] and not att.calibrating:
        r, f, cfg = att.relative(), att.features, att.config
        rows = [("head yaw", f"{r['yaw']:+5.1f} deg", abs(r["yaw"]) <= cfg["yaw_threshold_deg"]),
                ("head pitch", f"{r['pitch']:+5.1f} deg",
                 -cfg["pitch_up_threshold_deg"] <= r["pitch"] <= cfg["pitch_down_threshold_deg"]),
                ("gaze x", f"{r['gaze_x']:+5.2f}", abs(r["gaze_x"]) <= cfg["gaze_x_threshold"]),
                ("gaze y", f"{r['gaze_y']:+5.2f}", abs(r["gaze_y"]) <= cfg["gaze_y_threshold"]),
                ("eye closure", f"{f['eye_closure']:5.2f}",
                 f["eye_closure"] <= cfg["eye_closure_threshold"]),
                ("smile score", f"{f['smile_score']:5.2f}", None)]
    else:
        rows = [("face", "not detected" if not att.features["face_detected"] else "calibrating",
                 None)]
    for i, (name, value, ok) in enumerate(rows):
        x, y = 20 + (i // 3) * 300, 610 + (i % 3) * 32
        put(img, name, (x, y), 0.6)
        put(img, value, (x + 150, y), 0.6, WHITE if ok is None else (GREEN if ok else RED))
    put(img, "screen_facing", (630, 610), 0.6)
    put(img, "1" if att.facing else "0", (790, 615), 0.9, GREEN if att.facing else RED)
    pct = 100.0 * att.n_facing / att.n_frames if att.n_frames else 0.0
    put(img, f"so far: {pct:4.1f} %", (630, 650), 0.6, YELLOW)
    put(img, "last 10 s", (880, 598), 0.5)
    timeline(img, att, 880, 606, 380, 34, now)
    if att.calibrating:
        target(img)
    put(img, "Frames are analysed in memory and discarded; only these numbers are stored (CSV).",
        (20, 708), 0.5, GRAY)
    return img


# ---------------------------------------------------------------- media
def load_audio(path, sr):
    import imageio_ffmpeg
    raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(path),
                          "-f", "s16le", "-ac", "2", "-ar", str(sr), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).reshape(-1, 2).astype(np.float32) / 32768.0


def trimmed(audio, sr, level=0.01, pad_s=0.08):
    """Cuts the silence TTS leaves at both ends."""
    loud = np.flatnonzero(np.abs(audio).max(axis=1) > level)
    if not len(loud):
        return audio
    pad = int(pad_s * sr)
    return audio[max(0, loud[0] - pad):loud[-1] + pad]


class Player:
    """Story sound; its sample position is the clock the video frames follow."""

    def __init__(self, audio, sr):
        import sounddevice as sd
        self.audio, self.sr, self.pos, self.playing = audio, sr, 0, False
        self.fx, self.fx_pos = None, 0     # a voice line played over everything
        self.lock = threading.Lock()
        self.stream = sd.OutputStream(samplerate=sr, channels=2, dtype="float32",
                                      callback=self._callback)
        self.stream.start()

    def _callback(self, out, frames, _time, _status):
        with self.lock:
            out[:] = 0
            if self.playing:
                chunk = self.audio[self.pos:self.pos + frames]
                out[:len(chunk)] = chunk
                self.pos += len(chunk)
            if self.fx is not None:
                chunk = self.fx[self.fx_pos:self.fx_pos + frames]
                out[:len(chunk)] += chunk
                self.fx_pos += len(chunk)
                if self.fx_pos >= len(self.fx):
                    self.fx = None

    def say(self, audio):
        with self.lock:
            self.fx, self.fx_pos = audio, 0

    @property
    def speaking(self):
        return self.fx is not None

    @property
    def clock(self):
        return self.pos / self.sr

    @property
    def ended(self):
        return self.pos >= len(self.audio)

    def seek(self, seconds):
        with self.lock:
            self.pos = int(np.clip(seconds, 0, len(self.audio) / self.sr) * self.sr)

    def close(self):
        self.stream.stop()
        self.stream.close()


class Video:
    """Frame at a given time, reading forward and seeking only when needed."""

    def __init__(self, path):
        import cv2
        self.cap = cv2.VideoCapture(str(path))
        if not self.cap.isOpened():
            raise SystemExit(f"Video acilamadi: {path}")
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.index, self.frame = -1, np.zeros((H, W, 3), np.uint8)

    def at(self, seconds):
        import cv2
        target = min(int(seconds * self.fps), self.count - 1)
        if target < self.index or target > self.index + 90:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, target)
            self.index = target - 1
        while self.index < target - 1 and self.cap.grab():   # skip frames
            self.index += 1
        if self.index == target - 1:
            ok, frame = self.cap.read()
            if ok:
                self.frame = cv2.resize(frame, (W, H))
                self.index = target
        return self.frame

    @property
    def duration(self):
        return self.count / self.fps


# ---------------------------------------------------------------- loop demo
def draw_loop(base, frame, att, state, log, story_clock, show_face, landmarks=None,
              caption=None):
    import cv2
    img = base.copy()
    text, color = status_of(att)
    # banner
    banner = {"calib": ("Calibration: look at the middle of the screen", YELLOW),
              "story": ("STORY PLAYING  (gesture condition)", GREEN),
              "clip": ("VIEWER LOOKED AWAY -> story paused, robot calls attention", RED),
              "wait": ("Waiting for the viewer to look back", RED),
              "back": ("Viewer looked back -> robot welcomes, story continues", GREEN),
              "end": ("End of story  (r: restart, q: quit)", GRAY)}[state]
    cv2.rectangle(img, (0, 0), (W, 46), BLACK, -1)
    put(img, banner[0], (16, 32), 0.85, banner[1])
    put(img, f"story {int(story_clock // 60)}:{int(story_clock % 60):02d}", (W - 150, 32), 0.7)
    # camera inset
    x0, y0, w, h = W - 340, H - 290, 320, 240
    if show_face:
        img[y0:y0 + h, x0:x0 + w] = camera_view(frame, w, h)
    else:
        img[y0:y0 + h, x0:x0 + w] = 30
        put(img, "camera image hidden", (x0 + 40, y0 + 125), 0.6, GRAY)
    cv2.rectangle(img, (x0, y0), (x0 + w, y0 + h), color, 4)
    cv2.rectangle(img, (x0, y0 - 34), (x0 + w, y0), color, -1)
    put(img, "CALIBRATING" if att.calibrating else text, (x0 + 8, y0 - 9), 0.6)
    if att.calibrating:
        target(img)
    # look-away timer bar
    if state == "story" and not att.facing and not att.calibrating:
        frac = min(1.0, att.away_s / LOOKAWAY_S)
        cv2.rectangle(img, (x0, y0 + h + 8), (x0 + w, y0 + h + 24), (60, 60, 60), -1)
        cv2.rectangle(img, (x0, y0 + h + 8), (x0 + int(w * frac), y0 + h + 24), RED, -1)
        put(img, f"robot reacts at {LOOKAWAY_S:.1f} s", (x0, y0 + h + 44), 0.5)
    # what the robot says (English caption of the Turkish voice line)
    if caption:
        (tw, th), _ = cv2.getTextSize(f'"{caption}"', cv2.FONT_HERSHEY_DUPLEX, 0.9, 2)
        cx = max(10, (W - 340 - tw) // 2)
        cv2.rectangle(img, (cx - 14, 70), (cx + tw + 14, 120), BLACK, -1)
        put(img, f'"{caption}"', (cx, 106), 0.9, YELLOW)
    # event log
    for i, line in enumerate(list(log)[-4:]):
        put(img, line, (16, H - 110 + i * 26), 0.6)
    return img


def run_loop(args, camera, tracker, att):
    import cv2
    story = MEDIA / f"{args.story}_moving.mp4"
    sr = 48000
    print("Ses yukleniyor...")
    player = Player(load_audio(story, sr), sr)
    video = Video(story)
    clips = [MEDIA / c for c in ATTENTION_CLIPS if (MEDIA / c).exists()]
    calls = [(trimmed(load_audio(MEDIA / f, sr), sr), cap) for f, cap in VOICE_CALLS
             if (MEDIA / f).exists()]
    back_voice = ((trimmed(load_audio(MEDIA / VOICE_BACK[0], sr), sr), VOICE_BACK[1])
                  if (MEDIA / VOICE_BACK[0]).exists() else None)
    player.seek(args.start)
    state, log = "calib", deque(maxlen=8)
    clip, clip_start, clip_n, clip_i, resume_at, back_since = None, 0.0, 0, 0, 0.0, None
    resumed_at, caption = -1e9, None

    def note(text):
        stamp = f"{int(player.clock // 60)}:{int(player.clock % 60):02d}"
        log.append(f"[{stamp}] {text}")
        print(log[-1])

    try:
        while True:
            ok, frame = camera.read()
            if not ok:
                raise SystemExit("Kameradan goruntu alinamiyor.")
            now = time.monotonic()
            att.update(now, tracker.measure(frame, now))

            if state == "calib" and not att.calibrating:
                state, player.playing = "story", True
                note("calibrated, story starts")
            elif state == "story":
                if player.ended:
                    state, player.playing = "end", False
                elif att.away_s >= LOOKAWAY_S and now - resumed_at >= COOLDOWN_S:
                    player.playing = False
                    resume_at = player.clock - att.away_s - REWIND_S
                    note(f"looked away {att.away_s:.1f} s -> pause, robot calls")
                    state, clip_n = "clip", 0
            if state in ("clip", "wait"):
                back_since = (back_since or now) if att.facing else None
                if state == "clip" and clip is None:
                    clip = Video(clips[clip_i % len(clips)])
                    if calls:
                        voice, caption = calls[clip_i % len(calls)]
                        player.say(voice)
                    clip_i, clip_n, clip_start = clip_i + 1, clip_n + 1, now
                # a clip ends when both its motion and its voice line are done
                if state == "clip" and now - clip_start >= clip.duration and not player.speaking:
                    clip, caption = None, None   # next clip only if still away, under MAX_CLIPS
                    if back_since or clip_n >= MAX_CLIPS:
                        state = "wait"
                if clip is None and back_since and now - back_since >= BACK_S:
                    player.seek(resume_at)
                    state = "back"
                    if back_voice:
                        player.say(back_voice[0])
                        caption = back_voice[1]
                    note("looked back -> robot: 'There you are!'")
            if state == "back" and not player.speaking:
                player.playing, state, resumed_at, caption = True, "story", now, None
                note(f"story resumes at {int(resume_at // 60)}:{int(resume_at % 60):02d}")

            if state == "clip" and clip is not None:
                base = clip.at(now - clip_start)
            else:
                base = video.at(player.clock)
            cv2.imshow(WIN, draw_loop(base, frame, att, state, log, player.clock,
                                      not args.hide_face, None, caption))
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
            if key == ord("c"):
                player.playing, state, clip, caption = False, "calib", None, None
                att.recalibrate(now)
            if key == ord("r"):
                player.playing, state, clip, caption = False, "calib", None, None
                player.seek(args.start)
                log.clear()
                att.recalibrate(now)
            if key == ord("f"):
                toggle_fullscreen()
    finally:
        player.close()


def run_live(camera, tracker, att):
    import cv2
    while True:
        ok, frame = camera.read()
        if not ok:
            raise SystemExit("Kameradan goruntu alinamiyor.")
        now = time.monotonic()
        att.update(now, tracker.measure(frame, now))
        cv2.imshow(WIN, draw_live(frame, att, now, last_landmarks(tracker)))
        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            break
        if key == ord("c"):
            att.recalibrate(now)
        if key == ord("f"):
            toggle_fullscreen()


def toggle_fullscreen():
    import cv2
    full = cv2.getWindowProperty(WIN, cv2.WND_PROP_FULLSCREEN) == cv2.WINDOW_FULLSCREEN
    cv2.setWindowProperty(WIN, cv2.WND_PROP_FULLSCREEN,
                          cv2.WINDOW_NORMAL if full else cv2.WINDOW_FULLSCREEN)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["live", "loop"])
    parser.add_argument("--camera", default="0")
    parser.add_argument("--story", choices=["A", "B"], default="A")
    parser.add_argument("--start", type=float, default=20.0, help="story start second (loop)")
    parser.add_argument("--hide-face", action="store_true",
                        help="loop: do not show the camera image, only the status")
    args = parser.parse_args()

    import cv2
    camera = open_camera(args.camera)
    tracker = FaceTracker()
    if hasattr(tracker, "_landmarker"):
        tracker._landmarker = KeepResult(tracker._landmarker)
    config = load_config()
    att = Attention(config)
    cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WIN, W, H)
    try:
        if args.mode == "live":
            run_live(camera, tracker, att)
        else:
            run_loop(args, camera, tracker, att)
    finally:
        camera.release()
        tracker.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
