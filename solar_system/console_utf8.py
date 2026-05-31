"""Windows 控制台 UTF-8 输出（避免中文乱码）。"""

from __future__ import annotations

import sys


def ensure_utf8_stdio() -> None:
    """尽量让 stdout/stderr 以 UTF-8 显示中文。"""
    if sys.platform != "win32":
        return
    for stream in (sys.stdout, sys.stderr):
        if stream is None:
            continue
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        kernel32.SetConsoleOutputCP(65001)
        kernel32.SetConsoleCP(65001)
    except Exception:
        pass
