"""Study log, self-quiz, markdown export. Paths and thresholds come from config.json."""
import json
import random
import sys
import time
from pathlib import Path

import env_profile as P

LOG_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def answer_of(r):
    if r["kind"] == "choice" and r.get("pick") is not None:
        return r["options"][r["pick"]]["text"]
    return r.get("fill") or ""


def log(result, explanation, cfg, acted=False, gate=False):
    entry = {
        "t": time.strftime(LOG_TIME_FORMAT),
        "question": result["text"],
        "kind": result["kind"],
        "options": [o["text"] for o in result["options"]],
        "answer": answer_of(result),
        "explanation": explanation,
        "confidence": result["confidence"],
        "review": result["review"],
        "acted": acted,
        "gated": gate,
    }
    with open(cfg["log_path"], "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def load(cfg):
    p = Path(cfg["log_path"])
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def is_weak(e, cfg):
    return e["review"] or e["confidence"] < cfg["weak_threshold"]


def quiz(cfg):
    entries = load(cfg)
    pool = [e for e in entries if is_weak(e, cfg)] or entries
    if not pool:
        print("Nothing logged yet.")
        return
    random.shuffle(pool)
    right = 0
    for n, e in enumerate(pool, 1):
        print(f"\nQ{n}: {e['question']}")
        for i, o in enumerate(e["options"]):
            print(f"  {i + 1}. {o}")
        input("Think, then press Enter... ")
        print("Answer:", e["answer"])
        if e["explanation"]:
            print(e["explanation"])
        if input("Got it? (y/n) ").strip().lower().startswith("y"):
            right += 1
    print(f"\n{right}/{len(pool)}")


def export_md(cfg):
    lines = ["# Study notes\n"]
    for e in load(cfg):
        flag = " (review)" if is_weak(e, cfg) else ""
        lines.append(f"## {e['question']}{flag}\n")
        lines.append(f"**Answer:** {e['answer']}\n")
        if e["explanation"]:
            lines.append(f"{e['explanation']}\n")
    Path(cfg["notes_export_path"]).write_text("\n".join(lines), encoding="utf-8")
    print("wrote", cfg["notes_export_path"])


if __name__ == "__main__":
    cfg = P.load_config()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "quiz"
    (export_md if cmd == "export" else quiz)(cfg)
