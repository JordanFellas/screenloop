"""Hands-off loop. python loop.py --act --auto"""
import argparse
import sys

import pydirectinput

import act
import brain
import capture
import env_profile as P
import notes


def advance(cfg):
    a = cfg["advance"]
    if a.get("mode") == "click" and a.get("bbox"):
        act.click_bbox(a["bbox"], cfg)
    else:
        pydirectinput.press(a.get("key") or "enter")


def one(cfg, do_act, auto):
    region = tuple(cfg["region"]) if cfg["region"] else None
    img, offset = capture.wait_for_stable(cfg["monitor"], region, cfg)
    result = brain.ask(img, cfg)
    explanation = brain.explain(result, cfg)
    print("\n" + "=" * 60)
    print("Q:", result["text"])
    for i, o in enumerate(result["options"]):
        print(f" {'>>' if i == result['pick'] else '  '} {i}. {o['text']}")
    if result["fill"]:
        print("Answer:", result["fill"])
    print(f"confidence={result['confidence']:.2f} review={result['review']}")
    gate = (
        result["review"]
        or result["confidence"] < cfg["min_confidence"]
        or not result["text"].strip()
    )
    acted = False
    if do_act and not gate:
        print(act.apply(result, cfg, offset))
        acted = True
    elif do_act and auto and cfg["act_on_low_confidence"]:
        print(act.apply(result, cfg, offset))
        acted = True
    elif do_act:
        print("skipped (low confidence)")
    notes.log(result, explanation, cfg, acted=acted, gate=gate)
    return acted


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--act", action="store_true")
    ap.add_argument("--auto", action="store_true")
    args = ap.parse_args()
    cfg = P.load_config()
    if args.act and P.FOCUS_GUARD_ENABLED and not cfg["target_window_title"]:
        sys.exit("target_window_title is empty in config.json")
    region = tuple(cfg["region"]) if cfg["region"] else None
    for n in range(1, cfg["max_questions"] + 1):
        print(f"\n--- {n} ---")
        acted = one(cfg, args.act, args.auto)
        if args.act and acted:
            advance(cfg)
        if not capture.wait_for_change(cfg["monitor"], region, cfg):
            print("no change, stopping")
            return


if __name__ == "__main__":
    main()
