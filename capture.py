"""Screen capture. Native resolution, never downscaled."""
import base64
import ctypes
import hashlib
import io
import time

from PIL import Image

import env_profile as P


def set_dpi_aware():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


set_dpi_aware()


def monitors():
    import mss
    with mss.mss() as sct:
        return list(sct.monitors)


def _box(monitor, region, sct):
    if region:
        left, top, w, h = region
        return {"left": left, "top": top, "width": w, "height": h}
    return sct.monitors[monitor]


def _grab_mss(monitor, region):
    import mss
    with mss.mss() as sct:
        box = _box(monitor, region, sct)
        shot = sct.grab(box)
        img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        return img, (box["left"], box["top"])


def _grab_pillow(monitor, region):
    from PIL import ImageGrab
    if region:
        left, top, w, h = region
        img = ImageGrab.grab(bbox=(left, top, left + w, top + h), all_screens=True)
        return img.convert("RGB"), (left, top)
    img = ImageGrab.grab(all_screens=True)
    return img.convert("RGB"), (0, 0)


def grab(monitor=1, region=None):
    if P.CAPTURE_BACKEND == "pillow":
        return _grab_pillow(monitor, region)
    return _grab_mss(monitor, region)


def thumb_hash(img, grid=32):
    g = img.convert("L").resize((grid, grid), Image.BILINEAR)
    return hashlib.md5(g.tobytes()).hexdigest()


def wait_for_stable(monitor, region, cfg):
    prev, img, off = None, None, (0, 0)
    for _ in range(max(1, cfg["stable_retries"])):
        img, off = grab(monitor, region)
        h = thumb_hash(img, cfg["hash_grid"])
        if h == prev:
            return img, off
        prev = h
        time.sleep(cfg["stable_delay_s"])
    return img, off


def wait_for_change(monitor, region, cfg):
    base = thumb_hash(grab(monitor, region)[0], cfg["hash_grid"])
    t0 = time.time()
    while time.time() - t0 < cfg["change_timeout_s"]:
        time.sleep(cfg["poll_s"])
        if thumb_hash(grab(monitor, region)[0], cfg["hash_grid"]) != base:
            return True
    return False


def to_png_b64(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.standard_b64encode(buf.getvalue()).decode("ascii")


if __name__ == "__main__":
    cfg = P.load_config()
    region = tuple(cfg["region"]) if cfg["region"] else None
    im, off = grab(cfg["monitor"], region)
    im.save("capture_test.png")
    print(f"saved capture_test.png {im.size} offset={off} backend={P.CAPTURE_BACKEND}")
