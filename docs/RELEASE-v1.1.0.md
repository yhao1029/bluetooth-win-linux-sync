## 蓝牙配对桥 · Bluetooth Pairing Bridge 1.1.0

首次公开发布：将 Windows 已配对蓝牙设备导入 Linux，支持经典蓝牙与 BLE。原生 GTK4/libadwaita 图形界面、命令行向导与 `.sh` 共用同步引擎。

### 下载哪个？

| 系统 | 文件 |
|---|---|
| Debian / Ubuntu / ZorinOS / Mint | `bluetooth-bridge_1.1.0_all.deb` |
| Fedora / 依赖兼容的 RPM 系统 | `bluetooth-bridge-1.1.0-1.noarch.rpm` |
| Arch / Manjaro / EndeavourOS | `bluetooth-bridge-1.1.0-1-any.pkg.tar.zst` |
| 其他兼容 systemd Linux / 不安装直接运行 | `bluetooth-bridge-1.1.0-portable.tar.gz` |

通用包解压后：`sh install.sh --deps` 安装图形版、CLI 和桌面入口；`sh bluetooth-sync.sh` 直接运行交互向导。单独的 `.sh` 入口需要已安装的程序或解压后的相邻源码。`bluetooth-sync-standalone.sh` 为真正单文件命令行版，内嵌代码，无需先安装图形版或解压通用包。SHA256SUMS 用于校验下载。

### 功能

- 自动查找或手选 Windows 分区 / SYSTEM 文件。
- 列出 Windows 配对设备；不输出密钥、不写 Windows 注册表。
- 同名 / 同地址冲突：保留跳过、覆盖同地址保留其他、删除旧记录再导入。
- 自动私有备份、写入校验、失败恢复、历史备份恢复。
- 支持多种桌面终端进行 sudo 认证；安装后可从应用菜单启动。

### 验证与限制

ZorinOS 实机验证了耳机声音与 BLE 多档位鼠标。Debian、RPM、Arch 均提供原生包；安装和硬件兼容性以 README 和 CI 结果为准。需要 Python≥3.10 / GTK≥4.8 / libadwaita≥1.2、BlueZ、systemd。RPM 依赖以 Fedora 为基准，不保证旧版 RHEL 无需额外仓库。没有 Flathub/AUR 发布或“无依赖 AppImage”的承诺。

导入会短暂重启蓝牙。备份含密钥，只能 root 访问，不要公开上传。恢复作用于整个适配器。请先在 Windows 确认设备正常，完整关机后回 Linux 导入，不要再次重新配对。

---

**English:** First public release. Native GTK4/libadwaita GUI and interactive CLI for importing Windows Classic/BLE pairing credentials into Linux, with explicit conflict handling, private backups and rollback. Download the Debian, Fedora RPM, Arch package or portable source installer above. All packages contain architecture-independent Python code and require system GTK/BlueZ dependencies. See README.en.md for installation, scope and limitations.
