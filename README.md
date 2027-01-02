# ZWRT Cloud Build (SK-D840N / SK-D847N)

给创维 **SK-D840N** 和 **SK-D847N** 用的 ZWRT 云端编译工程，和 `s20p-owrt-ci` 分开维护。
每次在 GitHub Actions 里手动选择机型/版本，自动拉取 `fxfall/ZWRT` 上游、套用本地插件包、编译并把固件上传到 Artifacts。

## 支持的机型

| 短名 | ZWRT profile | 说明 |
| --- | --- | --- |
| `d840n` | `skyworth_sk-d840n` | SK-D840N |
| `d847n` | `skyworth_sk-d847n` | SK-D847N（MT7916 Wi-Fi 6 + zmesh/prplmesh） |

## 构建类型

- **`plugins`**（默认）：完整插件版，产出 `*-squashfs-sysupgrade.bin`，用于已刷 ZWRT 设备的日常 sysupgrade 升级。
  插件集按参考固件 `upstream_b3bbdd69_d847n_honk_plugins`：
  - Honk（`honk` + `luci-app-honk` + `luci-lib-daeuniverse` + BTF）
  - Prism（`luci-app-prism`，含预置 mihomo / sing-box 核心与 UI）
  - Tailscale（`tailscale` + `luci-app-tailscale-community` + 中文包）
  - zmesh 全套、`prplmesh`、`wpad-openssl`、MT7916 Wi-Fi（仅 D847N）
  - `luci-app-flowproxy`、`luci-app-zte-iptv`、`luci-app-zte-sqm`、`luci-app-zte-pon`
  - WOL Ultra（`luci-app-wolultra` + `etherwake`，替代原 `luci-app-wol` 本地唤醒）
  - Vantage 套件（`luci-theme-vantage`、`luci-app-vantage` 及 aps / tailscale / traffic / updater 扩展和中文包）
  - `luci-theme-aerowrt`、`luci-theme-design`、`v2ray-geoip/geosite` 等
- **`pure_itb`**：纯净首刷内存版，只在原厂首次刷入时用一次；按约定不要每次同步都重编。产出两个文件：
  - `*-initramfs.itb`：裸 FIT 镜像
  - `*-initramfs-zte480.bin`：用上游 `zte-onu-mkfw.py` 加上 480 字节 ZTE 厂商头（magic `99999999…`，偏移 480 为 FIT `d00dfeed`），原厂 zxboot / 已开 telnet 环境可直接引导

## 使用方式

在 Actions → **Build ZWRT Firmware** → **Run workflow**：

- `model`：`both` / `skyworth_sk-d840n` / `skyworth_sk-d847n`
- `mode`：`plugins` / `pure_itb`
- `ref`：默认 `master`，也可填上游提交 SHA

两个机型会并行跑各自独立的 runner，产物在对应 run 的 Artifacts 里，并自动发布到 GitHub Releases。

## 自动同步上游

- 每天北京时间 **03:00**（UTC 19:00）定时检查 `fxfall/ZWRT` 的默认分支（当前为 `master`，自动跟随上游默认分支）
- 同时检查外部插件上游 `VIKINGYFY/packages` 的 `main`（WOL Ultra）和 `anothaDev/luci-theme-vantage` 的 `main`（Vantage 套件）
- 与最近一次 `zwrt-plugins-*` Release 中记录的三个上游 commit 对比
- 任一上游有更新：自动编译两个机型的 `plugins` 插件版并发布 Release；全部无更新：直接跳过
- 每次编译都会重新拉取三个上游的最新提交，不使用固定旧版本
- 只保留最新一个 Release，旧的 `zwrt-*` Release 和 tag 会自动删除
- 发布新版插件版时会自动把旧的 4 个首刷 ITB 附件带过来，不会丢
- 定时任务只编插件版 sysupgrade，不会重编首刷 ITB

## 本地叠加内容

- `Config/plugins-base.config`：插件版基础 `.config`
- `Config/pure-base.config`：纯净 ITB 基础 `.config`
- `scripts/prepare_config.py`：切换机型、开关 BTF/插件/Wi-Fi 配置
- `VIKINGYFY/packages`：构建时拉取 `luci-app-wolultra`（WOL Ultra 本地唤醒插件）
- `anothaDev/luci-theme-vantage`：构建时拉取 Vantage 主题和配套 LuCI 插件
- `overlay/zwrt-local-overlay.tar.gz`：从本地验证树打包的插件包（`luci-app-prism` 不再覆盖上游 Makefile/脚本/页面，只在构建时追加本地 core/ui 资源和安装行）
  - `package/fxfall/honk`
  - `package/fxfall/luci-app-honk`
  - `package/fxfall/luci-lib-daeuniverse`
  - `package/fxfall/luci-app-prism/root/etc/prism/core/{mihomo,sing-box}`
  - `package/fxfall/luci-app-prism/root/etc/prism/ui/`
- `scripts/inject_prism_assets.py`：在构建时把上述 Prism core/ui 安装行注入上游最新的 `luci-app-prism/Makefile`，保证 Prism 的依赖、脚本和页面跟随 `fxfall/ZWRT` 上游更新

## 注意

- 不写入任何个人配置（LOID / MAC / WiFi / 订阅节点），只编纯上游 + 插件包。
- 上游 `fxfall/ZWRT` 默认分支（当前为 `master`）更新后， workflow 自动跟随上游默认分支；要固定版本时触发时填 `ref`。