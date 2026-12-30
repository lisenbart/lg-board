#!/usr/bin/env python3
"""Fail if canary desk CSS other than lg-style.css contains raw hex or rgb()."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "public-v2" / "assets"
RAW = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\(")


def main() -> int:
    bad = []
    for path in sorted(ASSETS.glob("*.css")):
        if path.name == "lg-style.css":
            continue
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if RAW.search(line):
                bad.append(f"{path.relative_to(ROOT)}:{n}: {line.strip()[:180]}")
    if bad:
        print("raw colour outside lg-style.css:")
        print("\n".join(bad))
        return 1
    print("lg colour check ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
