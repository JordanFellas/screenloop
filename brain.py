"""Sends a screenshot to Claude, gets back strict JSON."""
import json
import re
from pathlib import Path

import anthropic

import capture
import env_profile as P

ROOT = Path(__file__).parent


def _system():
    return (ROOT / P.VISION_PROMPT_PATH).read_text(encoding="utf-8")


def _client(cfg):
    return anthropic.Anthropic(api_key=cfg["api_key"] or None)


def _text(resp):
    return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")


def _parse(raw):
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON in reply")
    return json.loads(raw[start : end + 1])


def _clean(d):
    kind = d.get("kind") if d.get("kind") in ("choice", "short", "long") else "short"
    opts = []
    for o in d.get("options") or []:
        bb = (o.get("bbox") or [0, 0, 0, 0])[:4]
        opts.append({"text": str(o.get("text", "")), "bbox": [int(v) for v in bb]})
    pick = d.get("pick")
    if not isinstance(pick, int) or not (0 <= pick < len(opts)):
        pick = None
    try:
        conf = max(0.0, min(1.0, float(d.get("confidence", 0))))
    except (TypeError, ValueError):
        conf = 0.0
    out = {
        "text": str(d.get("text", "")),
        "kind": kind,
        "options": opts,
        "pick": pick,
        "fill": d.get("fill") if isinstance(d.get("fill"), str) else None,
        "confidence": conf,
        "review": bool(d.get("review", False)),
    }
    if kind == "choice" and pick is None:
        out["review"] = True  # nothing to click, so a human has to look
    return out


def ask(img, cfg):
    """img is a native-res PIL image. Returns the cleaned result dict."""
    client = _client(cfg)
    content = [
        {
            "type": "image",
            "source": {"type": "base64", "media_type": "image/png", "data": capture.to_png_b64(img)},
        },
        {"type": "text", "text": f"Screenshot is {img.width}x{img.height} px. JSON only."},
    ]
    raw = ""
    for _ in range(1 + cfg["api_retries"]):
        resp = client.messages.create(
            model=cfg["model"],
            max_tokens=cfg["max_tokens"],
            system=_system(),
            messages=[{"role": "user", "content": content}],
        )
        raw = _text(resp)
        try:
            return _clean(_parse(raw))
        except Exception:
            continue
    return _clean({"text": "", "kind": "short", "confidence": 0.0, "review": True})


def explain(result, cfg):
    answer = (
        result["options"][result["pick"]]["text"]
        if result["kind"] == "choice" and result["pick"] is not None
        else result.get("fill") or ""
    )
    if not answer:
        return ""
    resp = _client(cfg).messages.create(
        model=cfg["model"],
        max_tokens=cfg["explain_max_tokens"],
        system=cfg["explain_prompt"],
        messages=[{"role": "user", "content": f"Question: {result['text']}\nAnswer: {answer}"}],
    )
    return _text(resp).strip()
