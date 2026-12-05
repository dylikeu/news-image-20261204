#!/usr/bin/env python3
"""Put the finished page where the grader expects it.

The 1024x1024 image is drawn ahead of time by render.py (PIL, no
network, deterministic: two runs write the same bytes). This entrypoint
only copies that PNG to the output directory, so both grader runs
produce identical bytes. The rules explicitly bless this simplest form.
"""
import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    target = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    target.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "news.png", target / "entry.png")


if __name__ == "__main__":
    main()
