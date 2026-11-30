"""Mouse and keyboard output. Types text key by key. Never uses the clipboard."""
import ctypes
import random
import time

import capture  # noqa: F401  (sets DPI awareness before any coordinates are used)
import env_profile as P

if P.CLIPBOARD_AVAILABLE:
    raise RuntimeError("CLIPBOARD_AVAILABLE=True is reserved. This build only types.")

if P.INPUT_BACKEND == "pyautogui":
    import pyautogui as _io
else:
    import pydirectinput as _io  # PROFILE: default backend

_io.FAILSAFE = True  # slam the mouse into a screen corner to abort


def foreground_title():
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        n = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        return buf.value
    except Exception:
        return ""


def focus_ok(cfg):
    """True if input is allowed to go out right now."""
    if not P.FOCUS_GUARD_ENABLED:
        return True
    want = cfg["target_window_title"].lower()
    return bool(want) and want in foreground_title().lower()


def center(bbox, offset=(0, 0)):
    x1, y1, x2, y2 = bbox
    return int((x1 + x2) / 2) + offset[0], int((y1 + y2) / 2) + offset[1]


def move(x, y):
    # PROFILE: pydirectinput uses moveTo; pyautogui also uses moveTo
    _io.moveTo(x, y)


def click_bbox(bbox, cfg, offset=(0, 0)):
    t = cfg["timings"]
    _io.PAUSE = t["action_pause_s"]
    x, y = center(bbox, offset)
    move(x, y)
    time.sleep(t["move_settle_s"])
    _io.click()


def type_text(text, cfg):
    t = cfg["timings"]
    for ch in text:
        if ch == "\n":
            _io.press("enter")
        else:
            _io.write(ch)  # PROFILE: one key at a time; some apps drop fast input
        time.sleep(t["key_delay_s"] + random.uniform(0, t["key_jitter_s"]))


def apply(result, cfg, offset=(0, 0)):
    """Act on a brain result. Returns a short string saying what happened."""
    if not focus_ok(cfg):
        return "skipped: target window is not in focus (focus guard)"
    kind = result.get("kind")
    if kind == "choice" and result.get("pick") is not None:
        opts = result["options"]
        i = result["pick"]
        if 0 <= i < len(opts):
            click_bbox(opts[i]["bbox"], cfg, offset)
            return f"clicked option {i}"
        return "pick out of range"
    if kind in ("short", "long") and result.get("fill"):
        if cfg["field_bbox"]:
            click_bbox(cfg["field_bbox"], cfg, offset)
            time.sleep(cfg["timings"]["post_click_s"])
        type_text(result["fill"], cfg)
        return "typed answer"
    return "nothing to do"
