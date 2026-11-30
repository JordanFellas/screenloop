"""Pick the screen region to read and check that clicks land where expected.
Writes `region` into config.json."""
import time

import keyboard
import pyautogui  # only used to read the cursor position, never to send input

import act
import capture
import env_profile as P


def wait_for_key(cfg, prompt):
    key = cfg["calibrate_key"]
    print(f"{prompt}, then press {key.upper()}...")
    keyboard.wait(key)
    time.sleep(cfg["timings"]["calibrate_debounce_s"])
    return pyautogui.position()


def main():
    cfg = P.load_config()
    print("Monitors:")
    for i, m in enumerate(capture.monitors()):
        print(" ", i, m)
    p1 = wait_for_key(cfg, "Put the mouse on the TOP-LEFT of the question area")
    p2 = wait_for_key(cfg, "Put the mouse on the BOTTOM-RIGHT of the question area")
    left, top = min(p1.x, p2.x), min(p1.y, p2.y)
    w, h = abs(p2.x - p1.x), abs(p2.y - p1.y)
    region = [left, top, w, h]
    print("Region:", region)

    img, off = capture.grab(cfg["monitor"], tuple(region))
    img.save("calibrate_region.png")
    print("Saved calibrate_region.png, size", img.size, "(should equal", (w, h), ")")

    target = act.center([0, 0, w, h], off)
    print("Moving the mouse to the region center to check alignment...")
    act.move(*target)
    time.sleep(cfg["timings"]["calibrate_check_s"])
    now = pyautogui.position()
    print("Cursor at", (now.x, now.y), "expected", target)

    P.save_config_key("region", region)
    print("Saved region to config.json")


if __name__ == "__main__":
    main()
