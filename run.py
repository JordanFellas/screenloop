"""Main loop. Hotkey reads the screen and shows the answer with an explanation.
--act also clicks/types on practice sites. Low confidence or review=true always pauses."""
import argparse
import sys

import keyboard

import brain
import capture
import notes
import env_profile as P


def show(result, explanation):
    print("\n" + "=" * 60)
    print("Q:", result["text"])
    for i, o in enumerate(result["options"]):
        mark = ">>" if i == result["pick"] else "  "
        print(f" {mark} {i}. {o['text']}")
    if result["fill"]:
        print("Answer:", result["fill"])
    print(f"confidence={result['confidence']:.2f} review={result['review']}")
    if explanation:
        print("Why:", explanation)


def handle(cfg, do_act):
    region = tuple(cfg["region"]) if cfg["region"] else None
    img, offset = capture.grab(cfg["monitor"], region)
    result = brain.ask(img, cfg)
    explanation = brain.explain(result, cfg)
    show(result, explanation)
    gate = result["review"] or result["confidence"] < cfg["min_confidence"]
    acted = False
    if do_act:
        if gate:
            print("PAUSED: low confidence or flagged. Enter = act anyway, anything else = skip.")
            if not input("> ").strip():
                acted = True
        else:
            acted = True
        if acted:
            import act  # late import so read-only mode doesn't need an input backend

            print(act.apply(result, cfg, offset))
    notes.log(result, explanation, cfg, acted=acted, gate=gate)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--act", action="store_true", help="click/type the answer (practice sites)")
    ap.add_argument("--config", default=P.CONFIG_PATH)
    args = ap.parse_args()
    cfg = P.load_config(args.config)
    if args.act and P.FOCUS_GUARD_ENABLED and not cfg["target_window_title"]:
        sys.exit("FOCUS_GUARD_ENABLED is on but target_window_title is empty in config.json.")
    print(f"{cfg['hotkey'].upper()} = read screen, {cfg['quit_key'].upper()} = quit. act={args.act}")
    keyboard.add_hotkey(cfg["hotkey"], lambda: handle(cfg, args.act))
    keyboard.wait(cfg["quit_key"])


if __name__ == "__main__":
    main()
