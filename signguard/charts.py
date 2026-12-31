"""PNG charts from the real run (Pillow; core stays stdlib-only)."""
from PIL import Image, ImageDraw, ImageFont

BG = (13, 27, 42)
INK = (240, 246, 252)
ACCENT = (255, 183, 3)
GREEN = (46, 204, 113)
AMBER = (241, 196, 15)
RED = (231, 76, 60)
GREY = (149, 165, 166)
BAND_COLOURS = {"good": GREEN, "watch": AMBER, "poor": (230, 126, 34),
                "critical": RED, "recheck": GREY}


def _font(size, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", size)
    except OSError:
        return ImageFont.load_default()


def _canvas(title, sub):
    img = Image.new("RGB", (1200, 675), BG)
    dr = ImageDraw.Draw(img)
    dr.text((40, 28), title, font=_font(38), fill=INK)
    dr.text((40, 82), sub, font=_font(22), fill=ACCENT)
    return img, dr


def corridor_chart(rows, path):
    """Every sign plotted by km marker vs visibility, coloured by band."""
    img, dr = _canvas("SignGuard corridor audit - 60 km",
                      "Each dot = one sign: km marker vs visibility score")
    x0, y0, x1, y1 = 90, 150, 1140, 560
    dr.rectangle([x0, y0, x1, y1], outline=GREY, width=2)
    for score in (0, 25, 50, 75, 100):
        y = y1 - (y1 - y0) * score / 100
        dr.line([x0, y, x1, y], fill=(40, 60, 80))
        dr.text((38, y - 12), str(score), font=_font(18), fill=INK)
    for km in range(0, 61, 10):
        x = x0 + (x1 - x0) * km / 60
        dr.text((x - 18, y1 + 12), f"{km} km", font=_font(18), fill=INK)
    for r in rows:
        x = x0 + (x1 - x0) * r["km_marker"] / 60
        y = y1 - 14 if r["visibility"] is None else \
            y1 - (y1 - y0) * r["visibility"] / 100
        c = BAND_COLOURS[r["band"]]
        dr.ellipse([x - 6, y - 6, x + 6, y + 6], fill=c, outline=BG)
    lx = 90
    for band_name, c in BAND_COLOURS.items():
        dr.ellipse([lx, 618, lx + 16, 634], fill=c)
        dr.text((lx + 22, 614), band_name, font=_font(19), fill=INK)
        lx += 190
    img.save(path)
    return path


def defect_chart(results, path):
    counts = results["defect_counts"]
    bench = results["benchmark"]["per_label"]
    img, dr = _canvas("Defects found + detection quality",
                      "Bars: signs flagged. Labels: F1 vs ground truth")
    labels = ["faded", "occluded", "tilted", "damaged", "missing_reflectivity"]
    mx = max(counts.get(l, 0) for l in labels) or 1
    for i, lab in enumerate(labels):
        y = 170 + i * 92
        dr.text((40, y + 8), lab.replace("_", " "), font=_font(23), fill=INK)
        w = int(620 * counts.get(lab, 0) / mx)
        dr.rounded_rectangle([360, y, 360 + w, y + 48], 8, fill=ACCENT)
        dr.text((372 + w, y + 8),
                f"{counts.get(lab, 0)} signs   F1 {bench[lab]['f1']}",
                font=_font(23), fill=INK)
    img.save(path)
    return path


def triage_chart(results, path):
    img, dr = _canvas("Repair triage - top 10 risks",
                      "Risk = severity x criticality x traffic x road class")
    top = results["top_risks"]
    mx = max((r["risk"] for r in top), default=1) or 1
    for i, r in enumerate(top):
        y = 150 + i * 50
        label = f"{r['sign_id']} {r['sign_type']} km {r['km_marker']}"
        dr.text((40, y + 4), label, font=_font(20), fill=INK)
        w = int(430 * r["risk"] / mx)
        dr.rounded_rectangle([560, y, 560 + w, y + 34], 7,
                             fill=RED if i < 3 else AMBER)
        dr.text((572 + w, y + 4), f"risk {r['risk']}", font=_font(20), fill=INK)
    img.save(path)
    return path
