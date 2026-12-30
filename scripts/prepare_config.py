#!/usr/bin/env python3
"""Prepare ZWRT .config for SK-D840N / SK-D847N.

Mirrors the known-good local builds:
  - plugins: full image with Honk, Prism, Tailscale, ZTE suite and
    (SK-D847N only) Wi-Fi 6 / zmesh / prplmesh packages.
  - pure_itb: minimal initramfs used only for the first flash from stock.
"""
import argparse
import re
import sys


def setv(text: str, key: str, value):
    line = f"{key}={value}" if value is not None else f"# {key} is not set"
    # Match both "KEY=..." and "# KEY is not set" lines.  Base configs often
    # carry "# CONFIG_PACKAGE_xxx is not set" for packages we want to enable.
    pat = re.compile(r"^(?:# )?" + re.escape(key) + r"(?:=.*| is not set)\s*$", re.M)
    matches = list(pat.finditer(text))
    if matches:
        # Replace the first occurrence, drop any duplicate occurrences so
        # kconfig cannot see conflicting values for the same symbol.
        out = []
        last = 0
        for i, m in enumerate(matches):
            out.append(text[last:m.start()])
            if i == 0:
                out.append(line)
            last = m.end()
        out.append(text[last:])
        return "".join(out)
    return text + "\n" + line + "\n"


COMMON_PLUGINS = [
    # Honk eBPF proxy + LuCI
    "CONFIG_PACKAGE_honk",
    "CONFIG_PACKAGE_luci-app-honk",
    "CONFIG_PACKAGE_luci-lib-daeuniverse",
    "CONFIG_PACKAGE_luci-i18n-daeuniverse-zh-cn",
    "CONFIG_PACKAGE_kmod-nfnetlink-queue",
    "CONFIG_PACKAGE_kmod-nft-queue",
    "CONFIG_PACKAGE_kmod-nft-bridge",
    "CONFIG_PACKAGE_coreutils-timeout",
    # Prism policy routing
    "CONFIG_PACKAGE_luci-app-prism",
    # Tailscale remote access
    "CONFIG_PACKAGE_tailscale",
    "CONFIG_PACKAGE_luci-app-tailscale-community",
    "CONFIG_PACKAGE_luci-i18n-tailscale-community-zh-cn",
    # Existing ZWRT plugin set from the reference D847N firmware
    "CONFIG_PACKAGE_luci-app-flowproxy",
    "CONFIG_PACKAGE_luci-i18n-flowproxy-zh-cn",
    # WOL Ultra (replaces stock local WOL app luci-app-wol)
    "CONFIG_PACKAGE_luci-app-wolultra",
    "CONFIG_PACKAGE_luci-i18n-wolultra-zh-cn",
    "CONFIG_PACKAGE_etherwake",
    # Vantage dashboard + theme + add-ons (anothaDev/luci-theme-vantage)
    "CONFIG_PACKAGE_luci-theme-vantage",
    "CONFIG_PACKAGE_luci-i18n-vantage-theme-zh-cn",
    "CONFIG_PACKAGE_luci-app-vantage",
    "CONFIG_PACKAGE_luci-i18n-vantage-zh-cn",
    "CONFIG_PACKAGE_luci-app-vantage-aps",
    "CONFIG_PACKAGE_luci-i18n-vantage-aps-zh-cn",
    "CONFIG_PACKAGE_luci-app-vantage-tailscale",
    "CONFIG_PACKAGE_luci-i18n-vantage-tailscale-zh-cn",
    "CONFIG_PACKAGE_luci-app-vantage-traffic",
    "CONFIG_PACKAGE_luci-i18n-vantage-traffic-zh-cn",
    "CONFIG_PACKAGE_luci-app-vantage-updater",
    "CONFIG_PACKAGE_luci-i18n-vantage-updater-zh-cn",
    "CONFIG_PACKAGE_luci-app-zte-iptv",
    "CONFIG_PACKAGE_luci-i18n-zte-iptv-zh-cn",
    "CONFIG_PACKAGE_luci-app-zte-sqm",
    "CONFIG_PACKAGE_luci-i18n-zte-sqm-zh-cn",
    "CONFIG_PACKAGE_luci-app-zte-pon",
    "CONFIG_PACKAGE_luci-i18n-zte-pon-zh-cn",
    "CONFIG_PACKAGE_luci-theme-aerowrt",
    "CONFIG_PACKAGE_luci-theme-design",
    "CONFIG_PACKAGE_v2ray-geoip",
    "CONFIG_PACKAGE_v2ray-geosite",
    "CONFIG_PACKAGE_curl",
    "CONFIG_PACKAGE_openssl-util",
    "CONFIG_PACKAGE_ip-full",
    "CONFIG_PACKAGE_tcpdump",
]

D847N_WIFI_MESH = [
    "CONFIG_PACKAGE_kmod-mt7915e",
    "CONFIG_PACKAGE_kmod-mt7916-firmware",
    "CONFIG_PACKAGE_zte-wlan-caldata",
    "CONFIG_PACKAGE_wireless-regdb",
    "CONFIG_PACKAGE_iwinfo",
    "CONFIG_PACKAGE_wpad-openssl",
    "CONFIG_PACKAGE_prplmesh",
    "CONFIG_PACKAGE_prplmesh-helper",
    "CONFIG_PACKAGE_zmeshd",
    "CONFIG_PACKAGE_zmeshd-ir",
    "CONFIG_PACKAGE_zmesh-ctl",
    "CONFIG_PACKAGE_luci-app-zmesh",
    "CONFIG_PACKAGE_luci-i18n-zmesh-zh-cn",
    "CONFIG_PACKAGE_zmesh-agent",
    "CONFIG_PACKAGE_zmesh-backhaul",
    "CONFIG_ZMESH_BUILD_FULL",
    "CONFIG_ZMESH_AGENT_MOD_ZWRT",
]

PURE_STRIP = [
    "CONFIG_PACKAGE_v2ray-geoip",
    "CONFIG_PACKAGE_v2ray-geosite",
    "CONFIG_PACKAGE_curl",
    "CONFIG_PACKAGE_libcurl",
    "CONFIG_PACKAGE_openssl-util",
    "CONFIG_PACKAGE_ip-full",
    "CONFIG_PACKAGE_tcpdump",
    "CONFIG_PACKAGE_prplmesh",
    "CONFIG_PACKAGE_prplmesh-helper",
    "CONFIG_PACKAGE_wpad-openssl",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=["d840n", "d847n"])
    ap.add_argument("--mode", required=True, choices=["plugins", "pure_itb"])
    ap.add_argument("--config", required=True)
    args = ap.parse_args()

    model = args.model
    mode = args.mode
    with open(args.config, "r", encoding="utf-8") as f:
        s = f.read()

    # Target board
    s = setv(s, "CONFIG_TARGET_zte_zx279133_DEVICE_skyworth_sk-d840n", "y" if model == "d840n" else None)
    s = setv(s, "CONFIG_TARGET_zte_zx279133_DEVICE_skyworth_sk-d847n", "y" if model == "d847n" else None)
    s = re.sub(
        r"^CONFIG_TARGET_PROFILE=.*$",
        f'CONFIG_TARGET_PROFILE="DEVICE_skyworth_sk-{model}"',
        s,
        flags=re.M,
    )

    if mode == "plugins":
        # BTF/BPF required by Honk CO-RE
        s = setv(s, "CONFIG_TARGET_ROOTFS_INITRAMFS", None)
        s = setv(s, "CONFIG_TARGET_ROOTFS_INITRAMFS_SEPARATE", None)
        s = setv(s, "CONFIG_KERNEL_DEBUG_INFO_REDUCED", None)
        s = setv(s, "CONFIG_KERNEL_DEBUG_INFO_BTF", "y")
        s = setv(s, "CONFIG_KERNEL_DEBUG_INFO_BTF_MODULES", "y")
        s = setv(s, "CONFIG_KERNEL_BPF_EVENTS", "y")
        s = setv(s, "CONFIG_KERNEL_BPF_STREAM_PARSER", "y")
        for k in COMMON_PLUGINS:
            s = setv(s, k, "y")
        # Replace the stock local wake app with luci-app-wolultra.
        s = setv(s, "CONFIG_PACKAGE_luci-app-wol", None)
        if model == "d847n":
            for k in D847N_WIFI_MESH:
                s = setv(s, k, "y")
            s = setv(s, "CONFIG_PACKAGE_wpad-basic-mbedtls", None)
    else:
        # Minimal first-flash initramfs: no BTF/proxy geo data/plugins.
        s = setv(s, "CONFIG_KERNEL_DEBUG_INFO_BTF", None)
        s = setv(s, "CONFIG_KERNEL_DEBUG_INFO_BTF_MODULES", None)
        s = setv(s, "CONFIG_KERNEL_BPF_EVENTS", None)
        s = setv(s, "CONFIG_KERNEL_BPF_STREAM_PARSER", None)
        s = setv(s, "CONFIG_KERNEL_DEBUG_INFO_REDUCED", "y")
        s = setv(s, "CONFIG_DWARVES", None)
        for k in PURE_STRIP:
            s = setv(s, k, None)
        if model == "d847n":
            for k in [
                "CONFIG_PACKAGE_kmod-mt7915e",
                "CONFIG_PACKAGE_kmod-mt7916-firmware",
                "CONFIG_PACKAGE_zte-wlan-caldata",
                "CONFIG_PACKAGE_wireless-regdb",
                "CONFIG_PACKAGE_iwinfo",
            ]:
                s = setv(s, k, "y")
            s = setv(s, "CONFIG_PACKAGE_wpad-basic-mbedtls", None)

    with open(args.config, "w", encoding="utf-8") as f:
        f.write(s)
    print(f"prepared {args.config}: model={model} mode={mode}")


if __name__ == "__main__":
    sys.exit(main())