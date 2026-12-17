"""Turn build_pc.py's RGBA PNG frames into the WebP sequence the site scrubs.

Each frame is flattened onto the page background (#050505) so no alpha is
shipped, then written at two widths: lg (desktop) and sm (phones).

    python encode_frames.py renders/full ../public/build
"""

import json
import shutil
import sys
from pathlib import Path

from PIL import Image

BG = (5, 5, 5, 255)
SIZES = {"lg": (1600, 82), "sm": (960, 78)}  # width, WebP quality

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
frames = sorted(src.glob("f*.png"))
if not frames:
    sys.exit(f"no frames in {src}")

total = {k: 0 for k in SIZES}
for name, (width, quality) in SIZES.items():
    (dst / name).mkdir(parents=True, exist_ok=True)
for f in frames:
    im = Image.open(f).convert("RGBA")
    flat = Image.new("RGBA", im.size, BG)
    flat.alpha_composite(im)
    flat = flat.convert("RGB")
    for name, (width, quality) in SIZES.items():
        out = flat if flat.width == width else flat.resize(
            (width, round(flat.height * width / flat.width)), Image.LANCZOS)
        path = dst / name / f"{f.stem}.webp"
        out.save(path, "WEBP", quality=quality, method=6)
        total[name] += path.stat().st_size

shutil.copy(src / "labels.json", dst / "labels.json")
meta = json.loads((dst / "labels.json").read_text())
print(f"{len(frames)} frames, {meta['width']}x{meta['height']}")
for name, size in total.items():
    print(f"  {name}: {size / 1e6:.1f} MB")
