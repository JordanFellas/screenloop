# screenloop

A Windows 11 study tool. It reads a quiz or practice question off your screen,
shows the answer with a short explanation, and logs it so you can quiz yourself
on what you missed. Python 3.12.

It is for practice material: practice quizzes, textbook exercises, your own
flashcards. It is not built for graded or proctored assessments, and nothing in
it is designed to get around a proctoring app.

## Setup

```
pip install -r requirements.txt
copy config.json.example config.json
```

Put your Gemini API key in `config.json` as `api_key`.

## Use

```
python calibrate.py     # pick the screen region once (F8 on two corners)
python capture.py       # sanity check: saves capture_test.png
python run.py           # F9 reads the screen, F10 quits
python run.py --act     # also clicks / types the answer on practice sites
python notes.py quiz    # quiz yourself on flagged and low-confidence items
python notes.py export  # write study_notes.md
```

## Files

- `profile.py`: named switches (`INPUT_BACKEND`, `CLIPBOARD_AVAILABLE`, `CAPTURE_BACKEND`, `FOCUS_GUARD_ENABLED`) and all defaults.
- `config.json`: your overrides for regions, timings, thresholds, paths. Any key you leave out falls back to `profile.py`.
- `vision_prompt.txt`: the prompt that forces the JSON schema. Edit it without touching code.
- `capture.py`: native-resolution screenshots, per-monitor DPI awareness, never downscaled.
- `brain.py`: screenshot to Gemini (OpenAI-compatible endpoint), strict JSON back:
  `{"text","kind","options":[{"text","bbox"}],"pick","fill","confidence","review"}`.
- `act.py`: clicks and key-by-key typing. No clipboard, no paste.
- `run.py`: hotkey loop. Low confidence or `review: true` always pauses for you.
- `calibrate.py`: region picker and click alignment check.
- `notes.py`: study log, self-quiz, markdown export.

Lines tagged `# PROFILE:` in the code are the ones to revisit for a different app.

## Assumptions and what to change

| Assumption | Where | Change it by |
|---|---|---|
| Windows 11, Python 3.12 | everywhere | `ctypes.windll` calls in `capture.py`/`act.py` are Windows only |
| Input goes through pydirectinput | `profile.INPUT_BACKEND` | set to `"pyautogui"` if an app ignores one backend |
| No clipboard, ever | `profile.CLIPBOARD_AVAILABLE` | reserved; `True` is refused. Typing is the only output path |
| Capture uses mss | `profile.CAPTURE_BACKEND` | set to `"pillow"` if you get black frames |
| Input only goes out when the right window is focused | `profile.FOCUS_GUARD_ENABLED` + `target_window_title` | set the title substring in config, or turn the guard off |
| Target is on monitor 1, whole screen | `monitor`, `region` | run `calibrate.py` or edit config |
| Answer box location for short/long questions | `field_bbox` | set `[x1,y1,x2,y2]` in screen pixels; if null, text is typed wherever focus is |
| Screen scaling is handled by DPI awareness (mode 2) | `capture.set_dpi_aware` | screenshots are native pixels, bboxes map 1:1 to the screen |
| Model is `gemini-2.5-flash` | `model` | any vision-capable Gemini model id |
| Pause below 0.75 confidence or on `review` | `min_confidence` | raise or lower in config |
| "Weak" means under 0.8 or flagged | `weak_threshold` | config |
| Click/typing speeds | `timings.*` | config; slow `key_delay_s` down if an app drops keys |
| Hotkeys F8 / F9 / F10 | `calibrate_key`, `hotkey`, `quit_key` | config |
| Read-only by default | `run.py` | pass `--act` to click/type |
| Explanations are a second plain-text call | `explain_prompt` | config |
| Hand-off when it can't click | `brain._clean` | a choice question with no valid `pick` is forced to `review=true` |
| Not tested on Windows from the build environment | n/a | only syntax-checked |

## Failsafe

`FAILSAFE` is on: slam the mouse into a screen corner to abort any input.
