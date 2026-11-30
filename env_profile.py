"""Central switches and defaults. Edit here or override values in config.json.

Lines tagged "# PROFILE:" are the ones to revisit when you point the tool at a
different app.
"""
import json
from pathlib import Path

# ---- Named constants -------------------------------------------------------
INPUT_BACKEND = "pydirectinput"  # PROFILE: "pydirectinput" or "pyautogui" (some apps ignore one of them)
CLIPBOARD_AVAILABLE = False  # PROFILE: reserved. This build only types; True is refused in act.py
CAPTURE_BACKEND = "mss"  # PROFILE: "mss" or "pillow" (ImageGrab). Try the other if the app shows black frames
FOCUS_GUARD_ENABLED = True  # PROFILE: when True, act.py only sends input if the foreground window title matches

CONFIG_PATH = "config.json"
VISION_PROMPT_PATH = "vision_prompt.txt"

# ---- Defaults. config.json overrides any key. ------------------------------
DEFAULTS = {
    "api_key": "",
    "model": "claude-sonnet-5-5",
    "max_tokens": 2000,
    "explain_max_tokens": 400,
    "explain_prompt": "Explain in 2-4 plain sentences why this answer is right, so a student learns the idea. No preamble.",
    "api_retries": 1,
    "monitor": 1,  # PROFILE: which monitor the app is on
    "region": None,  # PROFILE: [left, top, width, height]; null = whole monitor
    "field_bbox": None,  # PROFILE: [x1, y1, x2, y2] of the answer box for short/long questions
    "target_window_title": "",  # PROFILE: substring of the app's window title, used by the focus guard
    "hotkey": "f9",
    "quit_key": "f10",
    "calibrate_key": "f8",
    "min_confidence": 0.75,  # below this, or review=true, the tool pauses
    "weak_threshold": 0.8,  # notes.py quiz/export treat anything under this as "weak"
    "stable_retries": 5,  # PROFILE: frames to compare before treating the screen as settled
    "stable_delay_s": 0.25,
    "hash_grid": 32,
    "change_timeout_s": 10.0,
    "poll_s": 0.3,
    "timings": {
        "move_settle_s": 0.08,  # PROFILE: wait after moving the mouse, before clicking
        "post_click_s": 0.1,  # PROFILE: wait after a click before typing
        "key_delay_s": 0.02,  # PROFILE: base delay between typed keys
        "key_jitter_s": 0.02,
        "action_pause_s": 0.02,  # pydirectinput.PAUSE
        "calibrate_debounce_s": 0.2,
        "calibrate_check_s": 1.0,
    },
    "log_path": "study_log.jsonl",
    "notes_export_path": "study_notes.md",
}


def _merge(base, over):
    out = dict(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(path=CONFIG_PATH):
    p = Path(path)
    user = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return _merge(DEFAULTS, user)


def save_config_key(key, value, path=CONFIG_PATH):
    p = Path(path)
    user = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    user[key] = value
    p.write_text(json.dumps(user, indent=2), encoding="utf-8")
