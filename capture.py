"""Screen capture. Native resolution, never downscaled."""
import base64
import ctypes
import io

from PIL import Image

import profile as P


def set_dpi_aware():
    """Per-monitor DPI awareness so pixels match what the screen really has."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # 2 = per-monitor aware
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


def _grab_mss(monitor, region):
    import mss

    with mss.mss() as sct:
        if region:
            left, top, w, h = region
            box = {"left": left, "top": top, "width": w, "height": h}
        else:
            box = sct.monitors[monitor]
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
    """Return (PIL RGB image, (offset_x, offset_y)). Native pixels, no resize.

    region: optional (left, top, width, height) in screen pixels.
    The offset maps bbox coordinates in the image back to screen coordinates.
    """
    if P.CAPTURE_BACKEND == "pillow":
        return _grab_pillow(monitor, region)
    return _grab_mss(monitor, region)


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
