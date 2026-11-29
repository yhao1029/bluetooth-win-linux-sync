# 故障排查 / Troubleshooting

- **找不到 Windows**：先在文件管理器挂载系统分区，再点重新查找。Windows 目录支持大小写差异；也可直接选择 SYSTEM 文件。恢复分区通常没有可用 SYSTEM，不是软件故障。
- **BitLocker / 休眠 / dirty hive**：先在 Windows 解锁并完整关机；不要强制修复 NTFS 或直接修改注册表。程序不会重放事务日志。
- **管理员认证**：GUI 会开一个终端，用 sudo 读取密码。密码由终端处理，不进入 Python 请求。没有终端时安装 GNOME Terminal / Konsole / XFCE Terminal / xterm，或直接用 `bluetooth-bridge wizard`。
- **同名条目**：多档位鼠标、重配对、两个同型号设备都可能同名。检查地址与协议；覆盖会保留其他地址；replace 会删除对话框列出的同名记录。
- **连接超时**：打开外设，确保正确档位、可连接范围，必要时断开另一台占用它的电脑。不必立即重新配对。
- **鼠标没动 / 耳机无声**：先看系统蓝牙是否已连接，再核对输入设备或音频输出；“配对记录导入完成”不等于实际外设功能已验证。
- **GUI 无法启动**：先确认 Python≥3.10 / GTK≥4.8 / libadwaita≥1.2。不要为了运行该程序替换系统 Python。可在终端运行 `bluetooth-bridge gui` 读取提示。
- **更新后仍有旧版本**：不要同时保留 `/usr` 原生包和 `/usr/local` 脚本安装版。`command -v bluetooth-bridge` 与 `bluetooth-bridge --version` 可确认当前入口。
- **恢复**：左上角选择备份，注意会还原整个适配器的全部配对。恢复前程序保存当前状态。不要手动公开备份。

反馈时可以提供版本、设备型号、操作系统、错误提示。不要提供配对密钥、Windows SYSTEM 或 `/var/lib/bluetooth` 的完整内容。
