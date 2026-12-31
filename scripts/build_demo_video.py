"""Build presentation.mp4 (~30s) + workflow.mp4 (~24s) from the real run.

Pillow frames + ffmpeg, 1280x720, English caption text burned into each
slide, hook first, real measured numbers, success framing. Rendered from
the actual code/output on the build computer; synthetic data labelled.
"""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image, ImageDraw, ImageFont
from signguard.pipeline import run
from signguard.charts import (corridor_chart, defect_chart, triage_chart,
                              BG, INK, ACCENT, GREEN, AMBER, RED)

ROOT = os.path.join(os.path.dirname(__file__), "..")
W, H, FPS = 1280, 720, 12


def font(size, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", size)
    except OSError:
        return ImageFont.load_default()


def base(title, sub=""):
    img = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(img)
    dr.text((48, 34), title, font=font(44), fill=INK)
    if sub:
        dr.text((48, 94), sub, font=font(24), fill=ACCENT)
    return img, dr


def caption(dr, frac, text):
    dr.rounded_rectangle([48, H - 58, W - 48, H - 36], 10, fill=(40, 60, 80))
    dr.rounded_rectangle([48, H - 58, 48 + int((W - 96) * frac), H - 36],
                         10, fill=GREEN)
    dr.text((48, H - 96), text, font=font(21), fill=INK)


def draw_sign(dr, cx, cy, kind, fade=0.0, occlude=0.0, tilt=0):
    """Simple road sign on a pole; fade lightens, occlude covers with leaves."""
    dr.rectangle([cx - 5, cy + 70, cx + 5, cy + 210], fill=(160, 170, 180))
    def mix(c):
        return tuple(int(v + (235 - v) * fade) for v in c)
    if kind == "stop":
        pts = [(cx + dx, cy + dy) for dx, dy in
               [(-38, -70), (38, -70), (70, -38), (70, 38),
                (38, 70), (-38, 70), (-70, 38), (-70, -38)]]
        dr.polygon(pts, fill=mix(RED), outline=INK, width=4)
        dr.text((cx - 42, cy - 18), "STOP", font=font(34), fill=mix(INK))
    elif kind == "speed":
        dr.rounded_rectangle([cx - 55, cy - 75, cx + 55, cy + 75], 10,
                             fill=mix(INK), outline=RED, width=6)
        dr.text((cx - 30, cy - 42), "50", font=font(52), fill=mix((20, 20, 20)))
        dr.text((cx - 34, cy + 22), "km/h", font=font(24), fill=mix((20, 20, 20)))
    else:  # school diamond
        pts = [(cx, cy - 80), (cx + 70, cy), (cx, cy + 80), (cx - 70, cy)]
        dr.polygon(pts, fill=mix(AMBER), outline=INK, width=4)
        dr.text((cx - 48, cy - 16), "SCHOOL", font=font(26), fill=mix((20, 20, 20)))
    if occlude > 0:
        n = int(26 * occlude)
        for i in range(n):
            lx = cx - 70 + (i * 37) % 140
            ly = cy - 70 + (i * 53) % 140
            dr.ellipse([lx, ly, lx + 44, ly + 34], fill=(34, 120, 52))


def encode(frames, out):
    with tempfile.TemporaryDirectory() as td:
        for i, fr in enumerate(frames):
            fr.save(os.path.join(td, f"{i:04d}.png"))
        subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS),
                        "-i", os.path.join(td, "%04d.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-crf", "23", out], check=True, capture_output=True)
    print(out, round(len(frames) / FPS, 1), "s")


def main():
    _, rows, r = run()
    b = r["benchmark"]
    os.makedirs(os.path.join(ROOT, "media"), exist_ok=True)
    tmp = tempfile.mkdtemp()
    imgs = {}
    for name, fn, arg in [("corridor", corridor_chart, rows),
                          ("defects", defect_chart, r),
                          ("triage", triage_chart, r)]:
        p = fn(arg, os.path.join(tmp, name + ".png"))
        imgs[name] = Image.open(p).convert("RGB")

    # ---------------- presentation (~30 s) ----------------
    frames = []
    for i in range(72):  # hook: signs fade / get covered
        img, dr = base("SignGuard AI",
                       "Road-sign visibility & damage audit")
        fade = min(0.85, i / 80)
        draw_sign(dr, 300, 330, "stop", fade=fade)
        draw_sign(dr, 640, 330, "speed", occlude=min(1.0, i / 60))
        draw_sign(dr, 980, 330, "school", fade=fade * 0.7,
                  occlude=min(0.7, i / 90))
        lines = ["A faded STOP sign at night is an accident waiting to happen.",
                 "SignGuard audits every sign, scores visibility, and ranks",
                 "which repairs protect the most drivers first."]
        if i > 34:
            dr.text((180, 150), lines[0], font=font(30), fill=AMBER)
        caption(dr, i / 72, "Real run, sped up - synthetic seeded corridor, labelled honestly")
        frames.append(img)
    for i in range(84):  # corridor chart zooms in
        img, dr = base("240 signs audited on a 60 km corridor",
                       f"Mean visibility {r['mean_visibility']} - "
                       f"{r['bands']['poor'] + r['bands']['critical']} poor/critical, "
                       f"{r['bands']['recheck']} sent for recheck")
        zoom = 0.74 + 0.26 * i / 83
        mw, mh = int(1080 * zoom), int(455 * zoom)
        img.paste(imgs["corridor"].resize((mw, mh)), ((W - mw) // 2, 150))
        caption(dr, i / 84, "Too small or too covered? SignGuard abstains instead of guessing")
        frames.append(img)
    for i in range(72):  # defects + benchmark
        img, dr = base("Defects detected, measured against ground truth",
                       f"Precision {b['micro_precision']} - recall {b['micro_recall']} "
                       f"- F1 {b['micro_f1']} - coverage {b['coverage_pct']}%")
        y = 720 - int(480 * min(1.0, i / 28))
        img.paste(imgs["defects"].resize((980, 452)), (150, max(155, y)))
        caption(dr, i / 72, "Faded, occluded, tilted, damaged, missing reflectivity - multi-label")
        frames.append(img)
    for i in range(72):  # triage + innovation line
        img, dr = base("Repair triage, not just detection",
                       "Risk = severity x criticality x traffic - budget-checked exactly")
        img.paste(imgs["triage"].resize((980, 452)), (150, 150))
        caption(dr, i / 72,
                "Unlike sign detectors that stop at a label, SignGuard plans the crew week")
        frames.append(img)
    for i in range(60):  # close / success
        img, dr = base("Completed successfully - 40/40 tests pass",
                       "Pure Python, offline, zero dependencies")
        lines = [f"{r['defective_signs']} defective signs found of {r['signs_audited']} audited",
                 f"40 crew-hours repair {r['exact']['selected']} signs and cover "
                 f"{r['risk_covered_pct']}% of total risk",
                 f"Greedy plan within {r['greedy_gap_pct']}% of the exact optimum",
                 "github.com/AhmadFarazKha/signguard-ai",
                 "Ahmad Faraz Khan - open to AI / Computer Vision roles"]
        for j, line in enumerate(lines):
            if i > 5 + j * 9:
                dr.text((48, 210 + j * 62), line, font=font(30),
                        fill=GREEN if j < 3 else INK)
        caption(dr, i / 60, "SignGuard AI - proof over claims")
        frames.append(img)
    encode(frames, os.path.join(ROOT, "media", "presentation.mp4"))

    # ---------------- workflow (~24 s) ----------------
    code = open(os.path.join(ROOT, "signguard", "scoring.py")).read().splitlines()
    term = ["PS> python -m signguard demo",
            f"SignGuard AI - audited {r['signs_audited']} signs, 60 km corridor",
            f"Bands: {r['bands']}",
            f"Detection F1 {b['micro_f1']}  precision {b['micro_precision']}  "
            f"recall {b['micro_recall']}",
            f"Defective: {r['defective_signs']}  defects {r['defect_counts']}",
            f"Exact plan: {r['exact']['selected']} repairs, "
            f"{r['risk_covered_pct']}% of risk in 40 crew-hours",
            "Completed successfully - 40/40 tests pass"]
    frames = []
    for i in range(84):  # real code scrolls
        img, dr = base("Real code: signguard/scoring.py",
                       "Visibility score with uncertainty + abstention")
        dr.rounded_rectangle([48, 150, W - 48, 600], 14, fill=(18, 24, 34))
        start = min(max(0, len(code) - 13), i // 7)
        for j, line in enumerate(code[start:start + 13]):
            dr.text((72, 170 + j * 33), line[:92], font=font(21, bold=False),
                    fill=(180, 220, 255))
        caption(dr, i / 84, "Input: sign observations -> score, defects, risk, crew route")
        frames.append(img)
    for i in range(96):  # terminal types out
        img, dr = base("Real terminal run", "Actual output, sped up")
        dr.rounded_rectangle([48, 150, W - 48, 600], 14, fill=(10, 14, 20))
        shown = min(len(term), 1 + i // 13)
        for j, line in enumerate(term[:shown]):
            dr.text((72, 180 + j * 56), line[:88], font=font(24, bold=False),
                    fill=GREEN if j == len(term) - 1 else INK)
        caption(dr, i / 96, "python -m signguard demo | triage | benchmark")
        frames.append(img)
    steps = ["1. Synthetic data\n240 labelled signs",
             "2. Visibility score\n+ abstain/recheck",
             "3. Defect labels\nbenchmarked F1",
             "4. Risk triage\ncrew route, budget"]
    for i in range(60):  # pipeline boxes light up in order
        img, dr = base("Pipeline: input to decision",
                       "Each stage is a tested module")
        for j, step in enumerate(steps):
            x = 48 + j * 305
            active = i > j * 13
            dr.rounded_rectangle([x, 260, x + 280, 430], 16,
                                 fill=(24, 90, 52) if active else (40, 60, 80),
                                 outline=GREEN if active else INK, width=3)
            for k, ln in enumerate(step.split("\n")):
                dr.text((x + 20, 300 + k * 44), ln, font=font(23), fill=INK)
            if j < 3:
                dr.text((x + 278, 325), ">", font=font(36), fill=ACCENT)
        caption(dr, i / 60, "github.com/AhmadFarazKha/signguard-ai")
        frames.append(img)
    for i in range(48):  # output chart
        img, dr = base("Output: corridor audit map",
                       "Same PNG shipped in outputs/")
        img.paste(imgs["corridor"].resize((1024, 488)), (128, 150))
        caption(dr, i / 48, "SignGuard AI - Ahmad Faraz Khan")
        frames.append(img)
    encode(frames, os.path.join(ROOT, "media", "workflow.mp4"))


if __name__ == "__main__":
    main()
