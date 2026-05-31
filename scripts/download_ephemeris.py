#!/usr/bin/env python3
"""下载 JPL DE421 星历到 data/（多镜像、重试、断点提示）。"""

from __future__ import annotations

import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
OUT = DATA_DIR / "de421.bsp"

# 主站 + 备用（Skyfield 文档常用路径）
URLS = [
    "https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de421.bsp",
    "https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de421.bsp",
]

CHUNK = 1 << 20
TIMEOUT = 120
MAX_RETRIES = 3


def _download_url(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "tianwen/1.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        total = int(resp.headers.get("Content-Length", 0))
        done = 0
        tmp = dest.with_suffix(".bsp.part")
        with open(tmp, "wb") as f:
            while True:
                chunk = resp.read(CHUNK)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if total > 0:
                    pct = 100 * done / total
                    print(f"\r  {done // (1<<20)} / {total // (1<<20)} MB ({pct:.0f}%)", end="", flush=True)
        print()
        tmp.replace(dest)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if OUT.exists() and OUT.stat().st_size > 1_000_000:
        print(f"已存在: {OUT} ({OUT.stat().st_size // (1<<20)} MB)")
        return

    errors: list[str] = []
    for url in URLS:
        print(f"尝试: {url}")
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                print(f"  第 {attempt}/{MAX_RETRIES} 次下载…")
                _download_url(url, OUT)
                print("完成:", OUT)
                return
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                msg = f"{type(e).__name__}: {e}"
                errors.append(msg)
                print(f"  失败: {msg}")
                if attempt < MAX_RETRIES:
                    time.sleep(2 * attempt)
        print()

    print("全部下载源失败。请手动下载 de421.bsp 放入:", OUT, file=sys.stderr)
    print("  https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de421.bsp", file=sys.stderr)
    for e in errors:
        print(" ", e, file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
