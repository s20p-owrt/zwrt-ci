#!/usr/bin/env python3
"""Inject local Prism core/UI assets into the upstream luci-app-prism Makefile.

The CI overlay only carries the preset mihomo/sing-box binaries and the Prism
web UI under package/fxfall/luci-app-prism/root/etc/prism/{core,ui}.  The rest
of luci-app-prism (Makefile, scripts, LuCI JS, dependencies) stays in sync with
upstream ZWRT; this script appends the install commands for those local assets.
"""
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <path/to/luci-app-prism/Makefile>", file=sys.stderr)
        return 2
    makefile = Path(sys.argv[1])
    pkg_dir = makefile.parent
    required = [
        pkg_dir / "root/etc/prism/core/mihomo",
        pkg_dir / "root/etc/prism/core/sing-box",
        pkg_dir / "root/etc/prism/ui/index.html",
    ]
    missing = [str(p) for p in required if not p.is_file()]
    if missing:
        print("Missing Prism overlay assets:\n  " + "\n  ".join(missing), file=sys.stderr)
        return 1

    text = makefile.read_text(encoding="utf-8")
    if "./root/etc/prism/ui/." in text and "./root/etc/prism/core/mihomo" in text:
        print(f"{makefile}: Prism core/UI install lines already present")
        return 0

    out = []
    injected = False
    for line in text.splitlines(keepends=True):
        out.append(line)
        if (
            not injected
            and line.lstrip().startswith("$(INSTALL_DIR) $(1)/etc/prism/core")
            and "$(1)/etc/prism/ui" in line
        ):
            out.append("\t$(CP) ./root/etc/prism/ui/. $(1)/etc/prism/ui/\n")
            out.append("\t$(INSTALL_BIN) ./root/etc/prism/core/mihomo $(1)/etc/prism/core/mihomo\n")
            out.append("\t$(INSTALL_BIN) ./root/etc/prism/core/sing-box $(1)/etc/prism/core/sing-box\n")
            injected = True

    if not injected:
        print(f"Could not find upstream Prism install-dir line in {makefile}", file=sys.stderr)
        return 1

    makefile.write_text("".join(out), encoding="utf-8")
    print(f"{makefile}: injected Prism core/UI install lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
