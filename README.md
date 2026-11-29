# 蓝牙配对桥 · Bluetooth Pairing Bridge

[![Tests](https://github.com/yhao1029/bluetooth-win-linux-sync/actions/workflows/test.yml/badge.svg)](https://github.com/yhao1029/bluetooth-win-linux-sync/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/yhao1029/bluetooth-win-linux-sync)](https://github.com/yhao1029/bluetooth-win-linux-sync/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**把 Windows 已配对的蓝牙设备导入 Linux，减少双系统切换时反复配对。**

原生 **GTK4 / libadwaita 图形界面**、**交互式命令行向导**和基础 **`.sh` 入口**，共用同一套同步引擎。支持经典蓝牙耳机和 BLE 鼠标、键盘；Windows 注册表始终只读。界面跟随桌面明暗与强调色。

[下载 Releases](https://github.com/yhao1029/bluetooth-win-linux-sync/releases/latest) · [English](README.en.md) · [更新记录](CHANGELOG.md) · [故障排查](docs/troubleshooting.md)

![原生 GNOME 风格界面，使用虚构演示设备](docs/screenshot.png)

## 它解决什么问题？

同一台双系统电脑共用蓝牙适配器，但 Windows 与 Linux 分别保存配对密钥。重新配对后，外设可能只接受最后一次配对凭据。本工具读取 Windows 的当前凭据，备份并更新 Linux 的 BlueZ 记录。

**普通连接失败并不必然改写密钥。** 只有确认 Windows 能正常使用设备、Linux 配对失效时才需要同步。它不修复信号、驱动或硬件问题，也不保证外设始终自动回连。

## 下载与安装

下载对应文件后安装。所有安装方式都提供应用菜单入口 **蓝牙配对桥 / Bluetooth Pairing Bridge** 和终端命令 `bluetooth-bridge`。

| 系统 | 推荐下载 | 安装 |
|---|---|---|
| ZorinOS / Ubuntu / Debian / Linux Mint | `bluetooth-bridge_1.1.0_all.deb` | `sudo apt install ./bluetooth-bridge_1.1.0_all.deb` |
| Fedora / 兼容 RPM 的桌面发行版 | `bluetooth-bridge-1.1.0-1.noarch.rpm` | `sudo dnf install ./bluetooth-bridge-1.1.0-1.noarch.rpm` |
| Arch / EndeavourOS / Manjaro | `bluetooth-bridge-1.1.0-1-any.pkg.tar.zst` | `sudo pacman -U ./bluetooth-bridge-1.1.0-1-any.pkg.tar.zst` |
| 其他满足依赖的 systemd Linux / openSUSE | `bluetooth-bridge-1.1.0-portable.tar.gz` | 解压后运行下文安装脚本 |

这些是 `all` / `noarch` / `any` 的 Python 程序包，不含仅限 x86 的程序。**原生 GTK4 应用需要系统依赖，不是无依赖 AppImage，也未发布到 Flathub 或 AUR。** RPM 依赖以 Fedora 为目标；RHEL/Rocky/Alma 等需先确认桌面依赖仓库可用。不要因此替换系统 Python。

### 通用安装或直接运行 `.sh`

```sh
tar -xzf bluetooth-bridge-1.1.0-portable.tar.gz
cd bluetooth-bridge-1.1.0
# 可选：安装 apt / dnf / pacman / zypper 对应的系统依赖
sh install.sh --deps
```

安装到 `/usr/local`，会注册桌面菜单图标和 CLI。若系统包管理器已安装 `/usr` 版本，请先卸载该原生包，避免双份副本。

也可**不安装应用**，在解压目录运行命令行向导（仍需系统 Python、BlueZ、sudo 等依赖）：

```sh
sh bluetooth-sync.sh
```

**真正单文件使用**：Release 还提供 `bluetooth-sync-standalone.sh`，内嵌同版本 CLI 与注册表解析器，不联网下载代码。运行 `sh bluetooth-sync-standalone.sh` 即可进入向导（仍需 Python≥3.10、BlueZ、sudo、systemd 等系统基础依赖，不需要 GTK 图形库）。

单独下载的 `bluetooth-sync.sh` 会优先调用已安装的命令；未安装时需放在解压后的源码旁使用，它不会自动下载或执行远程代码。

## 日常图形界面操作

1. 先在 Windows 确认目标设备能正常连接并使用。完整关机后回 Linux，**不要重新配对目标设备**。
2. 打开“蓝牙配对桥”，选择自动识别的 Windows 分区，或手动选择目录 / `Windows/System32/config/SYSTEM`。
3. 点击“加载配对设备”，在认证终端中输入 **Linux 管理员密码**。程序不会读取或记录密码。
4. 选择 Windows 设备，点击“导入所选设备”。存在同名或同地址记录时：
   - **保留**：不改现有记录，跳过导入。
   - **覆盖**：覆盖相同地址的配对；地址不同则新增，保留其他同名设备。
   - **删除旧记录后导入**：删除对话框列出的同名或同地址记录，再导入。
5. 程序自动备份、停止蓝牙服务、写入并校验配对记录，然后恢复服务。所有蓝牙设备可能短暂断开。
6. 打开外设，点击“尝试连接”，实际测试声音或鼠标移动。不要再次按下重新配对键。

同名设备并不一定是同一实体。多档位鼠标应导入希望共用的 Windows 档位，再把实体鼠标切到该档位测试。程序不会擅自给不同蓝牙适配器改 MAC。

## 命令行

```sh
bluetooth-bridge wizard                    # 按编号选择分区和设备
bluetooth-bridge partitions                # 查找分区
bluetooth-bridge list /mnt/windows         # 列出设备（不输出密钥）
bluetooth-bridge import /mnt/windows '适配器地址/设备地址/classic' --mode overwrite
bluetooth-bridge backups
bluetooth-bridge restore '备份编号'
```

设备 ID 从 `list` 输出中复制，BLE 设备后缀为 `/ble`。`--mode keep|overwrite|replace` 对应界面三种选项，默认 `keep`。`--yes` 只省略操作确认，仍需要管理员认证。

## 备份与恢复

左上角恢复按钮可选择历史备份。备份位于 `/var/lib/bluetooth-bridge/backups`，仅 root 可访问，**包含配对凭据，请勿上传**。

恢复会还原所选适配器当时的**全部配对记录**，不只是某一设备。恢复前也会备份当前状态。导入失败会尝试自动恢复原状态；Windows 分区永不写入。

## 支持范围与验证状态

- Python ≥ 3.10、GTK ≥ 4.8、libadwaita ≥ 1.2、BlueZ、systemd、sudo、udisks2、util-linux。
- GUI 认证终端支持 GNOME Terminal、Konsole、XFCE Terminal、xterm；原生包默认安装 GNOME Terminal。
- ZorinOS 实机验证：经典蓝牙耳机与多档位 BLE 鼠标，导入后实际连接、播放和移动正常。
- Debian/RPM/Arch 包可由同一源码构建；其他发行版的依赖安装与包安装结果见 CI，**不代表已验证全部硬件**。
- 仅接受 Windows 与 Linux **适配器地址一致**的配对。BitLocker 需自行解锁；Windows 休眠、未正常关闭的注册表会拒绝导入。
- 手机等双协议设备可能列出两条，需分别选择。BLE 隐私身份和部分新设备可能需要额外适配，不修改整块适配器的隐私身份。
- FydeOS / ChromeOS 宿主蓝牙不在支持范围，Android ADB 或 Crostini 容器不等于宿主权限。
- 目前应用界面与交互向导以中文为主；英文文档提供安装和命令说明。

## 卸载

按原安装方式运行 `sudo apt remove bluetooth-bridge`、`sudo dnf remove bluetooth-bridge` 或 `sudo pacman -R bluetooth-bridge`。通用脚本安装的版本在解压目录运行 `sh install.sh --uninstall`。

卸载保留备份与已导入配对。如需撤销配对导入，请先在应用中恢复。

## 开发与打包

```sh
python3 -m unittest discover -s tests -v
python3 build.py --format deb
python3 build.py --format rpm       # 需要 rpmbuild
python3 build.py --format arch      # 需要 tar 和 zstd
python3 build.py --format portable
python3 build.py --format all
```

GUI 与 CLI 共用 `btbridge/core.py` 和版本号，修改后一起重新打包。GitHub Actions 提供测试与标签发布。Arch 用户也可使用 [PKGBUILD](packaging/PKGBUILD) 本地构建，未提交 AUR。

## 许可证与致谢

本项目 MIT；随包依赖保留各自许可证，见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。感谢 [BlueZ 存储文档](https://github.com/bluez/bluez/blob/master/doc/settings-storage.txt)、[python-registry](https://github.com/williballenthin/python-registry) 及蓝牙双系统同步社区的技术资料。

遇到问题请提交操作系统版本、设备型号、错误提示与复现步骤，**不要附上密钥、原始 SYSTEM 注册表或 BlueZ 备份**。
