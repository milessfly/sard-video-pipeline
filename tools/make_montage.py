#!/usr/bin/env python3
"""Build a timestamped contact sheet from a video (same layout as the reference sheet)."""
import subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont

def build(video, out_png, label, fps=1):
    tmp = "/tmp/mont_frames"
    os.makedirs(tmp, exist_ok=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video,
                    "-vf", f"fps={fps}", os.path.join(tmp, "f_%04d.png")], check=True)
    files = sorted(os.listdir(tmp))
    n = len(files)
    cols = 6
    rows = (n + cols - 1) // cols
    CW, CH = 210, 400          # cell size
    LABEL_H = 22
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
        fontb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)
    except Exception:
        font = fontb = ImageFont.load_default()
    W = cols * CW
    H = rows * CH
    sheet = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(sheet)
    d.text((6, 3), label, fill=(255, 255, 255), font=fontb)
    for i, fn in enumerate(files):
        img = Image.open(os.path.join(tmp, fn)).convert("RGB")
        img.thumbnail((CW - 8, CH - 8))
        r, c = divmod(i, cols)
        x0, y0 = c * CW, r * CH
        d.text((x0 + 6, y0 + 20), f"t={i/fps:.1f}s", fill=(255, 255, 255), font=font)
        sheet.paste(img, (x0 + (CW - img.width) // 2, y0 + LABEL_H + (CH - LABEL_H - img.height) // 2))
    sheet.save(out_png, quality=92)
    print(f"{n} frames -> {out_png} ({W}x{H})")

if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 1)
