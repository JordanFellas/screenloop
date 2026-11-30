"""Sends a screenshot to Gemini via the OpenAI-compatible endpoint. Strict JSON back."""
import json
import re
from pathlib import Path

from openai import OpenAI

import capture
import env_profile as P

ROOT = Path(__file__).parent
BASE = "https://generativelanguage.googleapis.com/v1beta/openai/"  # PROFILE: provider endpoint


def _system():
    return (ROOT / P.VISION_PROMPT_PATH).read_text(encoding="utf-8")


def _client(cfg):
    return OpenAI(base_url=BASE, api_key=cfg["api_key"])


def _text(resp):
    return resp.choices[0].message.content or ""


def _parse(raw):
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON in reply")
    return json.loads(raw[start:end + 1])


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
        out["review"] = True
    return out


def ask(img, cfg):
    client = _client(cfg)
    b64 = capture.to_png_b64(img)
    content = [
        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
        {"type": "text", "text": f"Screenshot is {img.width}x{img.height} px. JSON only."},
    ]
    raw = ""
    for _ in range(1 + cfg["api_retries"]):
        resp = client.chat.completions.create(
            model=cfg["model"],
            max_tokens=cfg["max_tokens"],
            messages=[
                {"role": "system", "content": _system()},
                {"role": "user", "content": content},
            ],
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
    resp = _client(cfg).chat.completions.create(
        model=cfg["model"],
        max_tokens=cfg["explain_max_tokens"],
        messages=[
            {"role": "system", "content": cfg["explain_prompt"]},
            {"role": "user", "content": f"Question: {result['text']}\nAnswer: {answer}"},
        ],
    )
    return _text(resp).strip()
