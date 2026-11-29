"""Prepare a private HAOS local App fixture from an already built image.

The fixture inherits the exact image by digest. It does not copy application
source into the HAOS build or publish anything to a registry.
"""

import argparse
from pathlib import Path
import re
import shutil


FILES = ("README.md", "DOCS.md", "CHANGELOG.md", "apparmor.txt", "icon.png", "logo.png")
IMAGE = re.compile(r"[A-Za-z0-9._:/-]+@sha256:[a-f0-9]{64}\Z")


def prepare(source: Path, destination: Path, image: str) -> None:
    if not IMAGE.fullmatch(image):
        raise ValueError("Use an immutable image reference ending in a SHA-256 digest")
    config = (source / "config.yaml").read_text(encoding="utf-8")
    lines = config.splitlines(keepends=True)
    image_lines = [line for line in lines if line.startswith("image: ")]
    if len(image_lines) != 1:
        raise ValueError("Expected exactly one App image setting")
    destination.mkdir(parents=True, exist_ok=False)
    for name in FILES:
        shutil.copyfile(source / name, destination / name)
    (destination / "config.yaml").write_text(
        "".join(line for line in lines if line not in image_lines), encoding="utf-8",
    )
    (destination / "Dockerfile").write_text(f"FROM {image}\n", encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1] / "homeassistant-app")
    parser.add_argument("--image", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    prepare(args.source, args.output, args.image)
