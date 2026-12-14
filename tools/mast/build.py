"""Build the footer's street corner: the model, its lines and the still.

    python tools/mast/build.py              # Blender in the background, then the WebP
    python tools/mast/build.py --draft      # small and quick, for a look
    python tools/mast/build.py --skip-render # only convert renders/still.png

The scene is tools/mast/scene.py. Writes concept/street/mast.gltf + .bin, mast.lines.json and
still.webp (the dusk still lite devices see). Blender is looked for in BLENDER, then on PATH,
then in the default install. Needs Pillow.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent


def blender() -> str:
    for cand in (os.environ.get("BLENDER"), shutil.which("blender"),
                 r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"):
        if cand and Path(cand).exists():
            return cand
    raise SystemExit("Blender not found: set BLENDER to blender.exe")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--skip-render", action="store_true")
    args = ap.parse_args()
    if not args.skip_render:
        cmd = [blender(), "-b", "--factory-startup", "-P", str(HERE / "scene.py"), "--"]
        if args.draft:
            cmd.append("--draft")
        subprocess.run(cmd, check=True)
    im = Image.open(HERE / "renders" / "still.png").convert("RGB")
    out = REPO / "concept" / "street" / "still.webp"
    im.save(out, quality=80, method=6)
    print(f"{out.relative_to(REPO)}: {im.size[0]}x{im.size[1]}, {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
