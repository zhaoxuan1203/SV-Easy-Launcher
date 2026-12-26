[Uploading README.md…]()
# SV Easy Launcher

一个为《星露谷物语》（Stardew Valley）设计的开源启动器：启动原版或 SMAPI、管理模组、安装压缩包、备份存档、查询模组，也可以从 Steam 下载旧版游戏实例。

> 当前源码版本：**1.8**  
> 当前 Windows 发布包为 1.8；Linux / macOS 的实例下载已在源码中实现初版，仍需真机验证和补充 Manifest，尚未打包发布。

## 功能

- **启动游戏**：选择原版或 Mod（SMAPI）模式启动，支持多份游戏副本切换。
- **模组管理**：启用 / 禁用、卸载、查看真实名称与版本，检查模组更新和 SMAPI 更新，做前置依赖 / 兼容性体检。
- **模组分组**：支持 `Mods (multiplayer)` 这类多套 `Mods` 文件夹，启动时自动带上对应的 SMAPI 参数。
- **压缩包安装**：把 `.zip` / `.7z` / `.rar` 拖进窗口，或手动选择压缩包安装模组；支持从 http/https 直链下载后自动安装。
- **模组查询**：输入模组 ID 直接打开 N 网模组页，或输入关键词在浏览器中搜索。
- **存档备份**：打包 / 还原存档，可同时备份到多个位置；还原前自动做安全备份，支持只还原选中的存档。
- **SMAPI 自动更新**：获取官方安装包，备份当前 SMAPI 后运行官方安装器更新；失败时可回滚。
- **游戏实例下载**：从 Steam 下载旧版星露谷，作为独立实例保存。
- **实例卸载**：删除整个实例目录，并清理启动器里的记录。
- **界面与多语言**：绿色现代界面、圆角控件；支持简体中文 / English / 日本語。

## 游戏实例

目前提供 6 个常见版本：

| 版本 | Windows Manifest | macOS Manifest | Linux Manifest |
| --- | --- | --- | --- |
| 1.6.15 | 已填入 | 已填入 | 已填入 |
| 1.5.4 | 已填入 | 待补充 | 待补充 |
| 1.4.5 | 已填入 | 待补充 | 待补充 |
| 1.3.36 | 已填入 | 已填入 | 已填入 |
| 1.2.33 | 已填入 | 待补充 | 已填入 |
| 1.0 | 已填入 | 待补充 | 待补充 |

使用方式：

1. 打开左侧「游戏实例」页，选择版本
2. 填写 **Steam 用户名**，点击「下载并创建实例」
3. 在随后出现的 DepotDownloader 控制台里输入密码和 Steam Guard

说明：

- 后端使用 [DepotDownloader](https://github.com/SteamRE/DepotDownloader) 3.4.0，首次使用会从 GitHub 下载约 32 MB 的工具。
- **密码不会经过启动器，也不会保存**；启动器只传递 Steam 用户名。
- Manifest ID 可在界面里手动修改；留空的版本需要自己填写后才能下载。
- 下载的实例位于 `数据目录/游戏实例/Stardew Valley <版本>`，使用独立的 `Mods` 和独立 `Saves`。
- 启动旧实例时，启动器会临时把系统存档目录切换到该实例的 `Saves`，退出后恢复 Steam 原版存档目录；启动器异常退出时会在下次启动自动恢复。
- Steam 原版实例的游戏目录和存档路径保持不变。
- 下载的旧版本实例不会自动更新 SMAPI；需要 Mod 功能时请手动安装兼容版本。
- 实例运行时不能卸载；卸载会连同该实例的 Mods 和独立存档一起删除，操作前会再次确认。
- Windows 已支持完整下载 / 启动 / 隔离 / 卸载流程；Linux / macOS 为源码初版支持，尚未在真机上完整验证。

## 快速开始

### 发布包

- Windows 完整包：[`发布/SV Easy Launcher.7z`](发布/SV%20Easy%20Launcher.7z)
- Windows 单文件版：[`dist/SV_Easy_Launcher.pyw`](dist/SV_Easy_Launcher.pyw)

Windows 完整包解压后双击 `SV Easy Launcher.pyw`。如果电脑没有安装 Python，可先运行同目录的 `安装Python3.bat`（通过 winget 安装 Python 3.14）。

Linux / macOS 可参考仓库中的 `使用说明-Linux.txt`、`使用说明-macOS.txt`，从源码运行或使用历史上对应平台的分发包。

### 从源码运行

需要 **Python 3**（建议 3.9 或更新，需带 tkinter）：

```powershell
python w.py
```


## 数据目录

| 系统 | 数据目录 |
| --- | --- |
| Windows | `%LOCALAPPDATA%\SV Easy Launcher\` |
| Linux | `${XDG_DATA_HOME:-~/.local/share}/SV Easy Launcher/` |
| macOS | `~/Library/Application Support/SV Easy Launcher/` |

常见内容：

```text
config.json                  启动器设置
launcher.log                 日志
存档备份/                     存档备份文件
DepotDownloader/             DepotDownloader 可执行文件和压缩包
游戏实例/Stardew Valley <版本>/  下载的独立游戏实例（含独立 Saves）
instance_settings.json       各实例的启动模式、模组分组等设置
模组中文名.json               自定义模组译名
```

出问题时，可在命令行运行：

```powershell
python w.py --diagnose
```

把输出和 `launcher.log` 一起保存，便于排查。

## 项目结构

```text
w.py                     当前入口
svlauncher/
  core/                  配置、模组、存档、下载、实例、路径等核心逻辑（不依赖 tkinter）
  host/                  平台相关：路径、可执行文件、7-Zip、字体等
  ui/
    app.py               旧界面外壳与基类
    modern.py            绿色新界面
    pages/               主页、模组、安装、查询、备份、实例、设置
    rounded.py           圆角控件
  winapi.py              Windows API 封装
tools/
  build_single_file.py   生成单文件版本
  package_release.py     生成发布目录
  package_history.py     打包历史版本
tests/                   单元测试和界面冒烟测试
历史文件/                 各历史版本文件夹与可发送压缩包
发布/                     Windows 发布目录
dist/                     单文件发布产物
CHANGELOG.md              更新日志
```

## 开发与测试

```powershell
# 单元测试
python -m unittest discover -s tests

# 新版界面的排版自检
python w.py --ui-check

# 核心自检
python w.py --self-test

# 环境诊断
python w.py --diagnose

# 生成单文件版并自检
python tools\build_single_file.py --verify

# 只生成 Windows 发布目录并做结构核对
python tools\package_release.py --only windows --verify
```

更多版本变化见 [CHANGELOG.md](CHANGELOG.md)。

## 历史版本

`历史文件/` 收录了更新日志中的全部历史版本，整理说明见 [历史文件/README.md](历史文件/README.md)。

可直接发送的压缩包在 `历史文件/打包/`，已按系统 / 架构标注并排除「工具箱」，完整列表见 [历史文件/打包/打包清单.md](历史文件/打包/打包清单.md)。

## 致谢

- [Stardew Valley](https://www.stardewvalley.net/) — ConcernedApe
- [SMAPI](https://smapi.io/) — Pathoschild
- [DepotDownloader](https://github.com/SteamRE/DepotDownloader) — SteamRE
- [7-Zip](https://www.7-zip.org/) — Igor Pavlov（精简版许可证见 `bin/LICENSE-7-Zip.txt`）
- [Nexus Mods](https://www.nexusmods.com/stardewvalley) — 模组社区
