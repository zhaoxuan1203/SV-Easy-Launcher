# 本启动器完全开源
# 基于 n.py 的修复版：不修改原文件，优先修复配置路径、启动反馈、解压安全等问题
import ctypes
import json
import logging
import os
import re
import shutil
import string
import subprocess
import threading
import webbrowser
import zipfile
from pathlib import Path
from tkinter import filedialog, messagebox
from urllib.parse import quote

import tkinter as tk


SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = SCRIPT_DIR / "config.json"
LOG_PATH = SCRIPT_DIR / "launcher.log"


class StardewLauncherTk:
    def __init__(self, root):
        self.root = root
        self._setup_logging()
        self.config = self._load_config()
        self.root.title("星露谷物语启动器")
        self.root.geometry("900x550")

        # 颜色定义
        self.COLOR_BG = "#F4F1EA"
        self.COLOR_SIDEBAR = "#2F4F3A"
        self.COLOR_HIGHLIGHT = "#5D8A6D"
        self.COLOR_ACCENT = "#D9A05B"
        self.COLOR_TEXT_DARK = "#1A1A1A"
        self.COLOR_TEXT_LIGHT = "#FFFFFF"

        # 隐藏系统标题栏
        self.root.overrideredirect(True)
        self.start_x = 0
        self.start_y = 0

        # 加载窗口记忆位置
        window_pos = self.config.get("window_position")
        if isinstance(window_pos, (list, tuple)) and len(window_pos) == 2:
            try:
                self.root.geometry(f"900x550+{int(window_pos[0])}+{int(window_pos[1])}")
            except (TypeError, ValueError):
                pass

        # 定义游戏模式变量 (1=Mod版, 0=原版)
        default_mode = int(self.config.get("game_mode", 1))
        self.game_mode = tk.IntVar(value=default_mode if default_mode in (0, 1) else 1)

        self.root.configure(bg=self.COLOR_BG)

        # --- 顶部自定义标题栏 ---
        self.title_bar = tk.Frame(self.root, bg=self.COLOR_SIDEBAR, height=45)
        self.title_bar.pack(fill=tk.X, side=tk.TOP)
        self.title_bar.pack_propagate(False)

        self.title_bar.bind("<Button-1>", self.start_move)
        self.title_bar.bind("<B1-Motion>", self.do_move)

        title_label = tk.Label(self.title_bar, text="SV Easy Launcher",
                               bg=self.COLOR_SIDEBAR, fg=self.COLOR_TEXT_LIGHT,
                               font=("Microsoft YaHei", 13, "bold"))
        title_label.pack(side=tk.LEFT, padx=25, pady=10)
        title_label.bind("<Button-1>", self.start_move)
        title_label.bind("<B1-Motion>", self.do_move)

        btn_style = {"bg": self.COLOR_SIDEBAR, "fg": self.COLOR_TEXT_LIGHT,
                     "font": ("Arial", 16), "bd": 0, "activebackground": self.COLOR_HIGHLIGHT}

        self.btn_close = tk.Label(self.title_bar, text="✕", cursor="hand2", **btn_style)
        self.btn_close.pack(side=tk.RIGHT, padx=15, pady=5)
        self.btn_close.bind("<Button-1>", lambda e: self.save_and_close())
        self.btn_close.bind("<Enter>", lambda e: self.btn_close.config(bg="#B23B3B"))
        self.btn_close.bind("<Leave>", lambda e: self.btn_close.config(bg=self.COLOR_SIDEBAR))

        self.btn_min = tk.Label(self.title_bar, text="—", cursor="hand2", **btn_style)
        self.btn_min.pack(side=tk.RIGHT, padx=5, pady=5)
        self.btn_min.bind("<Button-1>", lambda e: self.minimize_window())
        self.btn_min.bind("<Enter>", lambda e: self.btn_min.config(bg=self.COLOR_HIGHLIGHT))
        self.btn_min.bind("<Leave>", lambda e: self.btn_min.config(bg=self.COLOR_SIDEBAR))

        # --- 主体内容区 ---
        self.content_frame = tk.Frame(self.root, bg=self.COLOR_BG)
        self.content_frame.pack(fill=tk.BOTH, expand=True)

        self.sidebar = tk.Frame(self.content_frame, bg=self.COLOR_SIDEBAR, width=160)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        self._sidebar_btns = {}
        self._current_page = "home"
        pages = [
            ("home", "🏠 主页"),
            ("mods", "⚙️ 模组管理"),
            ("install", "📦 压缩包安装"),
            ("query", "🔍 模组查询"),
        ]
        for page_name, text in pages:
            is_current = (page_name == self._current_page)
            btn = tk.Button(self.sidebar, text=text,
                            bg=self.COLOR_HIGHLIGHT if is_current else self.COLOR_SIDEBAR,
                            fg=self.COLOR_TEXT_LIGHT,
                            font=("Microsoft YaHei", 12), relief="flat", borderwidth=0,
                            activebackground=self.COLOR_HIGHLIGHT, activeforeground=self.COLOR_TEXT_LIGHT,
                            pady=15,
                            command=lambda p=page_name: self.switch_page_and_highlight(p))
            btn.pack(fill=tk.X)
            self._sidebar_btns[page_name] = btn

        self.main_area = tk.Frame(self.content_frame, bg=self.COLOR_BG)
        self.main_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.switch_page_and_highlight("home")

        # 延迟确保窗口句柄就绪后，补上任务栏图标（.pyw 兼容）
        self.root.after_idle(self._fix_taskbar)

    def _fix_taskbar(self):
        """确保 overrideredirect 窗口始终显示在任务栏"""
        try:
            self.root.update_idletasks()
            user32 = ctypes.windll.user32
            hwnd = self.root.winfo_id()
            if not hwnd:
                # 重试一次
                self.root.after(200, self._fix_taskbar)
                return

            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080

            ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            ex_style = ex_style | WS_EX_APPWINDOW
            ex_style = ex_style & ~WS_EX_TOOLWINDOW
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style)

            SWP_FRAMECHANGED = 0x0020
            SWP_NOMOVE = 0x0002
            SWP_NOSIZE = 0x0001
            SWP_NOZORDER = 0x0004
            SWP_NOOWNERZORDER = 0x0200
            user32.SetWindowPos(
                hwnd, 0, 0, 0, 0, 0,
                SWP_FRAMECHANGED | SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOOWNERZORDER
            )
        except Exception:
            pass

    # ================== 日志与配置 ==================
    @staticmethod
    def _setup_logging():
        try:
            logging.basicConfig(filename=str(LOG_PATH), level=logging.INFO,
                                format="%(asctime)s %(levelname)s %(message)s",
                                encoding="utf-8")
        except Exception:
            pass

    @staticmethod
    def _default_config():
        return {"game_path": "", "game_mode": 1, "window_position": None}

    def _load_config(self):
        config = self._default_config()
        try:
            if CONFIG_PATH.exists():
                data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    for key in config:
                        if key in data:
                            config[key] = data[key]
        except Exception as exc:
            logging.exception("读取配置失败: %s", exc)
        return config

    def _save_config(self):
        try:
            CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
            CONFIG_PATH.write_text(
                json.dumps(self.config, ensure_ascii=False, indent=2),
                encoding="utf-8")
        except Exception as exc:
            logging.exception("保存配置失败: %s", exc)

    # ================== 弹窗工具 ==================
    def _custom_dialog(self, title, message, msg_type="info", auto_close=None):
        popup = tk.Toplevel(self.root)
        popup.title(title)
        popup.resizable(False, False)
        popup.transient(self.root)
        popup.grab_set()

        type_colors = {
            "loading": "#D9A05B",
            "success": "#2E7D32",
            "error": "#D32F2F",
            "warning": "#F57C00",
            "info": "#333333",
        }
        fg = type_colors.get(msg_type, "#333333")

        frame = tk.Frame(popup, bg="#FFFFFF", padx=24, pady=18)
        frame.pack(fill=tk.BOTH, expand=True)

        icon_map = {
            "loading": "\u23f3",
            "success": "\u2705",
            "error": "\u274c",
            "warning": "\u26a0\ufe0f",
            "info": "\u2139\ufe0f",
        }
        prefix = icon_map.get(msg_type, "")

        tk.Label(frame, text=f"{prefix}  {message}", bg="#FFFFFF", fg=fg,
                 font=("Microsoft YaHei", 12), wraplength=320,
                 justify="center").pack(pady=(0, 12))

        tk.Button(frame, text="关闭", command=popup.destroy,
                  bg=self.COLOR_ACCENT, fg="#FFFFFF",
                  font=("Microsoft YaHei", 11), relief="flat",
                  width=8, pady=2).pack()

        popup.update_idletasks()
        w = popup.winfo_reqwidth()
        h = popup.winfo_reqheight()
        px = self.root.winfo_rootx() + (self.root.winfo_width() - w) // 2
        py = self.root.winfo_rooty() + (self.root.winfo_height() - h) // 2
        popup.geometry(f"{w}x{h}+{px}+{py}")

        if auto_close:
            popup.after(auto_close, popup.destroy)

        return popup

    def _choice_dialog(self, title, message, buttons):
        popup = tk.Toplevel(self.root)
        popup.title(title)
        popup.resizable(False, False)
        popup.transient(self.root)
        popup.grab_set()

        result = [None]

        frame = tk.Frame(popup, bg="#FFFFFF", padx=24, pady=18)
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(frame, text=f"\u26a0\ufe0f  {message}", bg="#FFFFFF", fg="#F57C00",
                 font=("Microsoft YaHei", 12), wraplength=320,
                 justify="center").pack(pady=(0, 12))

        btn_frame = tk.Frame(frame, bg="#FFFFFF")
        btn_frame.pack()
        for i, text in enumerate(buttons):
            is_primary = (i == 0)

            def make_cmd(idx=i):
                def cmd():
                    result[0] = idx
                    popup.destroy()
                return cmd

            tk.Button(btn_frame, text=text, command=make_cmd(),
                      bg=self.COLOR_ACCENT if is_primary else "#999999",
                      fg="#FFFFFF", font=("Microsoft YaHei", 11),
                      relief="flat", width=12, pady=3).pack(side=tk.LEFT, padx=4)

        popup.update_idletasks()
        w = popup.winfo_reqwidth()
        h = popup.winfo_reqheight()
        px = self.root.winfo_rootx() + (self.root.winfo_width() - w) // 2
        py = self.root.winfo_rooty() + (self.root.winfo_height() - h) // 2
        popup.geometry(f"{w}x{h}+{px}+{py}")

        popup.wait_window()
        return result[0]

    # ================== 页面切换核心逻辑 ==================
    def switch_page(self, page_name):
        for widget in self.main_area.winfo_children():
            widget.destroy()
        if page_name == "home":
            self.load_home_page()
        elif page_name == "mods":
            self.load_mods_page()
        elif page_name == "install":
            self.load_install_page()
        elif page_name == "query":
            self.load_query_page()

    def switch_page_and_highlight(self, page_name):
        for pn, btn in self._sidebar_btns.items():
            if pn == page_name:
                btn.config(bg=self.COLOR_HIGHLIGHT)
            else:
                btn.config(bg=self.COLOR_SIDEBAR)
        self._current_page = page_name
        self.switch_page(page_name)

    # ================== 获取 Mods 路径 ==================
    def _find_game_dir(self):
        saved = self.config.get("game_path", "")
        if saved:
            saved_path = Path(saved)
            if saved_path.is_file():
                return saved_path.parent
            if saved_path.is_dir():
                return saved_path
        for exe in (self.find_stardew_path(is_modded=True), self.find_stardew_path(is_modded=False)):
            if exe and Path(exe).is_file():
                return Path(exe).parent
        return None

    def get_mods_path(self):
        game_dir = self._find_game_dir()
        if game_dir:
            return str(game_dir / "Mods")
        return None

    # ================== 1. 主页 ==================
    def load_home_page(self):
        tk.Frame(self.main_area, bg=self.COLOR_BG, height=60).pack(side=tk.TOP, fill=tk.X)

        title_box = tk.Frame(self.main_area, bg=self.COLOR_BG)
        title_box.pack(pady=(0, 20))

        tk.Label(title_box, text="欢迎回到星露谷", bg=self.COLOR_BG, fg=self.COLOR_TEXT_DARK,
                 font=("Microsoft YaHei", 24, "bold")).pack()
        tk.Label(title_box, text="准备好开始新的一天了吗？", bg=self.COLOR_BG, fg="#666666",
                 font=("Microsoft YaHei", 10)).pack(pady=5)

        game_dir = self._find_game_dir()
        smapi_path = None
        if game_dir:
            smapi_candidate = game_dir / "StardewModdingAPI.exe"
            if smapi_candidate.is_file():
                smapi_path = str(smapi_candidate)

        switch_frame = tk.Frame(self.main_area, bg="#FFFFFF", padx=10, pady=10)
        switch_frame.pack(pady=(10, 10))

        if smapi_path and os.path.exists(smapi_path):
            tk.Label(switch_frame, text="启动模式:", bg="#FFFFFF", fg="#333333", font=("Microsoft YaHei", 11)).pack(
                side=tk.LEFT, padx=(0, 10))

            tk.Radiobutton(switch_frame, text="原版游戏", variable=self.game_mode, value=0,
                           bg="#FFFFFF", fg="#666666", font=("Microsoft YaHei", 11), selectcolor="#FFFFFF",
                           activebackground="#FFFFFF", activeforeground="#333333").pack(side=tk.LEFT, padx=5)

            tk.Radiobutton(switch_frame, text="Mod版(SMAPI)", variable=self.game_mode, value=1,
                           bg="#FFFFFF", fg="#666666", font=("Microsoft YaHei", 11), selectcolor="#FFFFFF",
                           activebackground="#FFFFFF", activeforeground="#333333").pack(side=tk.LEFT, padx=5)
        else:
            self.game_mode.set(0)
            tk.Label(switch_frame, text="当前为纯净原版模式 (未检测到 SMAPI)", bg="#FFFFFF", fg="#999999",
                     font=("Microsoft YaHei", 11, "italic")).pack()

        path_frame = tk.Frame(self.main_area, bg=self.COLOR_BG)
        path_frame.pack(pady=(0, 10))
        if game_dir:
            tk.Label(path_frame, text=f"游戏目录：{game_dir}", bg=self.COLOR_BG, fg="#666666",
                     font=("Microsoft YaHei", 10)).pack()
        else:
            tk.Label(path_frame, text="未找到游戏目录，启动前可手动选择", bg=self.COLOR_BG, fg="#D32F2F",
                     font=("Microsoft YaHei", 10)).pack()
        tk.Button(path_frame, text="选择游戏目录", command=self.choose_game_path,
                  bg=self.COLOR_HIGHLIGHT, fg=self.COLOR_TEXT_LIGHT,
                  font=("Microsoft YaHei", 11), relief="flat", cursor="hand2").pack(pady=(5, 0))

        bottom_frame = tk.Frame(self.main_area, bg=self.COLOR_BG)
        bottom_frame.pack(side=tk.BOTTOM, pady=40)

        self.btn_launch = tk.Button(bottom_frame, text="🚀 启动游戏", command=self.launch_game,
                                    bg=self.COLOR_ACCENT, fg="#FFFFFF",
                                    font=("Microsoft YaHei", 18, "bold"), width=20, pady=10,
                                    cursor="hand2", relief="flat", activebackground="#C49044")
        self.btn_launch.pack()

    def choose_game_path(self):
        selected_dir = filedialog.askdirectory(title="选择 Stardew Valley 安装目录")
        if not selected_dir:
            return
        game_dir = Path(selected_dir)
        smapi = game_dir / "StardewModdingAPI.exe"
        vanilla = game_dir / "Stardew Valley.exe"
        if smapi.is_file():
            chosen = smapi
        elif vanilla.is_file():
            chosen = vanilla
        else:
            self._custom_dialog(
                "路径无效",
                "所选目录中没有找到 Stardew Valley.exe\n或 StardewModdingAPI.exe。",
                msg_type="error"
            )
            return
        self.config["game_path"] = str(chosen)
        self._save_config()
        self._custom_dialog("设置成功", f"已保存游戏目录：{game_dir}", msg_type="success", auto_close=2000)
        self.switch_page_and_highlight("home")

    # ================== 2. 模组管理 ==================
    def load_mods_page(self):
        center_frame = tk.Frame(self.main_area, bg=self.COLOR_BG)
        center_frame.pack(expand=True, fill=tk.BOTH, padx=40, pady=15)

        top_box = tk.Frame(center_frame, bg=self.COLOR_BG)
        top_box.pack(fill=tk.X, pady=(0, 10))
        tk.Label(top_box, text="⚙️ 模组管理", bg=self.COLOR_BG, fg=self.COLOR_TEXT_DARK,
                 font=("Microsoft YaHei", 20, "bold")).pack()

        mods_path = self.get_mods_path()
        if not mods_path or not os.path.exists(mods_path):
            tk.Label(center_frame, text="❌ 未找到游戏路径，请先在主页启动或选择游戏目录！", bg=self.COLOR_BG,
                     fg="#D32F2F", font=("Microsoft YaHei", 12)).pack()
            return

        path_row = tk.Frame(center_frame, bg=self.COLOR_BG)
        path_row.pack(fill=tk.X, pady=(0, 5))
        tk.Label(path_row, text="路径：", bg=self.COLOR_BG, fg="#666666",
                 font=("Microsoft YaHei", 10)).pack(side=tk.LEFT)
        tk.Label(path_row, text=mods_path, bg=self.COLOR_BG, fg="#333333",
                 font=("Microsoft YaHei", 10, "bold")).pack(side=tk.LEFT, padx=5)

        list_frame = tk.Frame(center_frame, bg=self.COLOR_BG)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 5))

        self.mod_listbox = tk.Listbox(list_frame, bg="#FFFFFF", fg="#333333",
                                       font=("Microsoft YaHei", 10), height=14,
                                       relief="flat", activestyle="none")
        self.mod_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(list_frame, command=self.mod_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.mod_listbox.config(yscrollcommand=scrollbar.set)

        self._refresh_mod_list(mods_path)

        btn_row = tk.Frame(center_frame, bg=self.COLOR_BG)
        btn_row.pack(fill=tk.X, pady=(5, 0))

        btn_cfg = {"bg": self.COLOR_ACCENT, "fg": "#FFFFFF", "font": ("Microsoft YaHei", 11),
                   "cursor": "hand2", "relief": "flat", "width": 12, "pady": 5}

        tk.Button(btn_row, text="打开目录", command=lambda: self._open_selected_mod_dir(mods_path),
                  **btn_cfg).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_row, text="禁用/启用", command=lambda: self._toggle_mod_enabled(mods_path),
                  **btn_cfg).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_row, text="卸载", command=lambda: self._uninstall_mod(mods_path),
                  **btn_cfg).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_row, text="刷新", command=lambda: self.switch_page("mods"),
                  **btn_cfg).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_row, text="打开 Mods 文件夹",
                  command=lambda: self.open_mods_folder(mods_path),
                  bg=self.COLOR_ACCENT, fg="#FFFFFF", font=("Microsoft YaHei", 11),
                  cursor="hand2", relief="flat", width=16, pady=5).pack(side=tk.RIGHT)

    # --- 模组管理辅助方法 ---
    @staticmethod
    def _parse_manifest(mod_path):
        manifest_path = os.path.join(mod_path, "manifest.json")
        if not os.path.isfile(manifest_path):
            return None
        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return None

    def _refresh_mod_list(self, mods_path):
        self._mod_dirs = {}
        self.mod_listbox.delete(0, tk.END)
        try:
            items = sorted(os.listdir(mods_path))
        except Exception:
            self.mod_listbox.insert(tk.END, "（读取 Mods 文件夹时发生错误）")
            return
        idx = 0
        found = 0
        disabled_count = 0
        for item in items:
            full_path = os.path.join(mods_path, item)
            if not os.path.isdir(full_path) or item.startswith("."):
                continue
            is_disabled = item.endswith(".disabled")
            if is_disabled:
                disabled_count += 1
            manifest = self._parse_manifest(full_path)
            if manifest:
                name = manifest.get("Name", item)
                version = manifest.get("Version", "?")
                author = manifest.get("Author", "?")
                deps = manifest.get("Dependencies", [])
                dep_parts = []
                for dep in deps:
                    if isinstance(dep, dict):
                        uid = dep.get("UniqueID", dep.get("ID", ""))
                        req = dep.get("IsRequired", True)
                        dep_parts.append(f"{uid}({'必' if req else '可'})")
                    else:
                        dep_parts.append(str(dep))
                dep_str = " | ".join(dep_parts) if dep_parts else "无"
                prefix = "[禁] " if is_disabled else ""
                display = f"{prefix}{name}  v{version}  by {author}"
            else:
                prefix = "[禁] " if is_disabled else ""
                raw_name = item[:-len(".disabled")] if is_disabled else item
                display = f"{prefix}{raw_name}  (无 manifest)"
            self._mod_dirs[idx] = item
            self.mod_listbox.insert(tk.END, display)
            idx += 1
            found += 1
        if found == 0:
            self.mod_listbox.insert(tk.END, "（当前 Mods 文件夹中未发现模组）")

    def _get_selected_mod_name(self):
        sel = self.mod_listbox.curselection()
        if not sel:
            return None
        return self._mod_dirs.get(sel[0])

    def _open_selected_mod_dir(self, mods_path):
        folder = self._get_selected_mod_name()
        if not folder:
            self._custom_dialog("提示", "请先在列表中选择一个模组。", msg_type="info")
            return
        full = os.path.join(mods_path, folder)
        try:
            os.startfile(full)
        except Exception as exc:
            self._custom_dialog("打开失败", str(exc), msg_type="error")

    def _toggle_mod_enabled(self, mods_path):
        folder = self._get_selected_mod_name()
        if not folder:
            self._custom_dialog("提示", "请先在列表中选择一个模组。", msg_type="info")
            return
        old_path = os.path.join(mods_path, folder)
        if folder.endswith(".disabled"):
            new_name = folder[:-len(".disabled")]
        else:
            new_name = folder + ".disabled"
        new_path = os.path.join(mods_path, new_name)
        if os.path.exists(new_path):
            self._custom_dialog("冲突", f"目标名称 {new_name} 已存在，无法操作。", msg_type="warning")
            return
        try:
            os.rename(old_path, new_path)
        except Exception as exc:
            self._custom_dialog("操作失败", str(exc), msg_type="error")
            return
        self.switch_page("mods")

    def _uninstall_mod(self, mods_path):
        folder = self._get_selected_mod_name()
        if not folder:
            self._custom_dialog("提示", "请先在列表中选择一个模组。", msg_type="info")
            return
        raw_name = folder
        if folder.endswith(".disabled"):
            raw_name = folder[:-len(".disabled")]
        choice = self._choice_dialog(
            "确认卸载",
            f"确定要删除模组 \u300c{raw_name}\u300d 吗？\n此操作不可恢复。",
            buttons=["确认卸载", "取消"]
        )
        if choice != 0:
            return
        target = os.path.join(mods_path, folder)
        try:
            shutil.rmtree(target)
        except Exception as exc:
            self._custom_dialog("卸载失败", str(exc), msg_type="error")
            return
        self.switch_page("mods")

    # ================== 3. 压缩包安装 ==================
    def load_install_page(self):
        center_frame = tk.Frame(self.main_area, bg=self.COLOR_BG)
        center_frame.pack(expand=True, fill=tk.BOTH)

        tk.Label(center_frame, text="📦 安装模组 (自动解压)", bg=self.COLOR_BG, fg=self.COLOR_TEXT_DARK,
                 font=("Microsoft YaHei", 20, "bold")).pack(pady=(20, 10))

        self.install_status = tk.Label(center_frame, text="点击下方按钮选择压缩包文件，将自动解压至 Mods 文件夹",
                                       bg=self.COLOR_BG, fg="#666666", font=("Microsoft YaHei", 11))
        self.install_status.pack(pady=10)

        mods_path = self.get_mods_path()

        if mods_path and os.path.exists(mods_path):
            self.select_file_btn = tk.Button(
                center_frame,
                text="点击选择压缩包\n(支持 .7z, .zip, .rar)",
                bg="#FFFFFF",
                fg="#333333",
                font=("Microsoft YaHei", 14, "bold"),
                width=30, height=5,
                cursor="hand2",
                relief="flat",
                command=self.select_and_install_archive)
            self.select_file_btn.pack(expand=True, pady=10)
        else:
            tk.Label(center_frame, text="❌ 无法定位 Mods 文件夹，请先在主页启动或选择游戏目录！", bg=self.COLOR_BG,
                     fg="#D32F2F", font=("Microsoft YaHei", 12)).pack()

    def select_and_install_archive(self, event=None):
        file_path = filedialog.askopenfilename(
            title="请选择模组压缩包",
            filetypes=[("压缩包文件", "*.7z *.zip *.rar"), ("所有文件", "*.*")]
        )
        if not file_path:
            return

        mods_path = self.get_mods_path()
        if not mods_path or not os.path.exists(mods_path):
            self.install_status.config(text="❌ 错误：未找到 Mods 文件夹", fg="#D32F2F")
            return

        file_name = os.path.basename(file_path)
        self.install_status.config(text=f"⏳ 正在解压：{file_name} ...", fg="#D9A05B")
        self.select_file_btn.config(state="disabled")
        threading.Thread(target=self.perform_extraction, args=(file_path, mods_path), daemon=True).start()

    def perform_extraction(self, file_path, target_dir):
        try:
            ext = os.path.splitext(file_path)[1].lower()
            if ext == '.zip':
                self._extract_zip_safely(file_path, target_dir)
                self._set_install_status("✅ 解压成功：已安装至 Mods 文件夹", "#2E7D32")
            elif ext in ('.7z', '.rar'):
                self._extract_with_7z(file_path, target_dir)
                self._set_install_status("✅ 解压成功：已安装至 Mods 文件夹", "#2E7D32")
            else:
                self._set_install_status(f"❌ 不支持的文件格式：{ext}", "#D32F2F")
        except Exception as exc:
            logging.exception("解压失败")
            self._set_install_status(f"❌ 解压失败：{exc}", "#D32F2F")
        finally:
            self.root.after(0, self._enable_install_button)

    def _set_install_status(self, text, color):
        try:
            self.root.after(0, lambda: self.install_status.config(text=text, fg=color))
        except Exception:
            pass

    def _enable_install_button(self):
        try:
            self.select_file_btn.config(state="normal")
        except Exception:
            pass

    def _extract_zip_safely(self, archive_path, target_dir):
        target = Path(target_dir).resolve()
        target.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(archive_path, 'r') as zip_ref:
            for info in zip_ref.infolist():
                name = info.filename.replace("\\", "/")
                if not name:
                    continue
                if info.is_symlink():
                    raise ValueError(f"压缩包内包含符号链接，已拒绝解压：{info.filename}")
                dest = (target / name).resolve()
                if not dest.is_relative_to(target):
                    raise ValueError(f"压缩包内存在非法路径，已拒绝解压：{info.filename}")
                if info.is_dir():
                    dest.mkdir(parents=True, exist_ok=True)
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                with zip_ref.open(info) as src, open(dest, "wb") as out:
                    shutil.copyfileobj(src, out)

    def _find_7z_path(self):
        for exe in ("7z", "7za", "7zz"):
            found = shutil.which(exe)
            if found:
                return found
        candidates = [
            Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "7-Zip" / "7z.exe",
            Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "7-Zip" / "7z.exe",
            Path("C:/Program Files/7-Zip/7z.exe"),
            Path("C:/Program Files (x86)/7-Zip/7z.exe"),
        ]
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)
        return None

    def _extract_with_7z(self, archive_path, target_dir):
        seven_zip = self._find_7z_path()
        if not seven_zip:
            raise FileNotFoundError("未找到 7-Zip，无法解压 .7z/.rar，请先安装 7-Zip")
        Path(target_dir).mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [seven_zip, 'x', archive_path, f'-o{target_dir}', '-y'],
            check=True, capture_output=True, text=True)

    # ================== 4. 模组查询 ==================
    def load_query_page(self):
        center_frame = tk.Frame(self.main_area, bg=self.COLOR_BG)
        center_frame.pack(expand=True, fill=tk.BOTH, padx=30, pady=20)

        tk.Label(center_frame, text="🔍 搜索 N 网模组", bg=self.COLOR_BG, fg=self.COLOR_TEXT_DARK,
                 font=("Microsoft YaHei", 20, "bold")).pack(pady=(0, 15))

        search_frame = tk.Frame(center_frame, bg=self.COLOR_BG)
        search_frame.pack(fill=tk.X, pady=(0, 10))

        self.search_entry = tk.Entry(search_frame, bg="#FFFFFF", fg="#333333", font=("Microsoft YaHei", 12), width=30,
                                     relief="flat", highlightthickness=2, highlightbackground="#DDDDDD")
        self.search_entry.pack(side=tk.LEFT, padx=(0, 10), ipady=5)
        self.search_entry.bind("<Return>", self.jump_to_search)

        tk.Button(search_frame, text="浏览器搜索", command=self.jump_to_search,
                  bg=self.COLOR_ACCENT, fg="#FFFFFF", font=("Microsoft YaHei", 12, "bold"),
                  width=10, pady=5, cursor="hand2", relief="flat").pack(side=tk.LEFT)

        info_frame = tk.Frame(center_frame, bg="#FFFFFF", padx=10, pady=10)
        info_frame.pack(expand=True, fill=tk.BOTH)

        tk.Label(info_frame, text="💡 使用技巧", bg="#FFFFFF", fg="#333333",
                 font=("Microsoft YaHei", 14, "bold")).pack(pady=(0, 1))

        info_text = (
            "由于 NexusMods 网站有严格的安全防护，Python 脚本无法直接绕过该防护抓取数据。\n"
            "为此，我们改为直接调起您的默认浏览器进行搜索。\n"
            "这 100% 不会被封禁 IP，且能确保您获得绝对完整、官方的搜索结果。\n"
            "注意，打开N网需要的网络条件较高，需要使用加速器加速，推荐使用Watt Toolkit。\n"
            "Watt Toolkit官网：https://steampp.net\n"
            "也可在「工具箱」文件夹内找到安装程序（可能版本老旧，推荐在安装完成后更新一下）。\n"
            "打开Watt Toolkit后点击侧边栏「网络加速」，\n"
            "下拉找到「Nexus Mods」并勾选，再点击「一键加速」\n"
            "进入模组页面后，再进入FLIES中的Main files，点击Manual download\n"
            "（可能这时会弹出登录界面，按正常情况用邮箱注册登录就好。）\n"
            "再点击Slow download，等待一会就开始下载压缩包，再用启动器的功能解压缩即可畅玩。\n"
            "注意：不要把.xnb美化包使用启动器解压缩！\n"
            "输入数字尾号将自动跳转到模组下载页，输入文字名称将自动跳转到全局搜索结果。"
        )
        tk.Label(info_frame,
                 text=info_text,
                 bg="#FFFFFF", fg="#666666", font=("Microsoft YaHei", 11), justify="left").pack()

    def jump_to_search(self, event=None):
        keyword = self.search_entry.get().strip()
        if not keyword:
            self._custom_dialog("提示", "请先输入模组 ID 或关键词。", msg_type="info")
            return

        encoded_keyword = quote(keyword, safe="")
        if keyword.isdigit():
            search_url = f"https://www.nexusmods.com/stardewvalley/mods/{encoded_keyword}"
        else:
            search_url = f"https://www.nexusmods.com/games/stardewvalley/search?keyword={encoded_keyword}"

        webbrowser.open(search_url)

    # ================== 基础工具函数 ==================
    def open_mods_folder(self, path):
        try:
            os.startfile(path)
        except Exception as exc:
            logging.exception("打开 Mods 文件夹失败")
            self._custom_dialog("打开失败", f"无法打开模组文件夹：{exc}", msg_type="error")

    def minimize_window(self):
        self.root.overrideredirect(False)
        self.root.iconify()

        def check_state():
            if self.root.state() == "normal":
                self.root.overrideredirect(True)
                self.root.after_idle(self._fix_taskbar)
            else:
                self.root.after(100, check_state)

        self.root.after(100, check_state)

    def save_and_close(self):
        try:
            self.config["window_position"] = [self.root.winfo_x(), self.root.winfo_y()]
            self.config["game_mode"] = int(self.game_mode.get())
            self._save_config()
        except Exception:
            logging.exception("保存窗口位置失败")
        self.root.destroy()

    def start_move(self, event):
        self.start_x = event.x_root
        self.start_y = event.y_root

    def do_move(self, event):
        x = self.root.winfo_pointerx() - self.start_x
        y = self.root.winfo_pointery() - self.start_y
        self.root.geometry(f"+{x}+{y}")

    def _resolve_game_path(self, is_modded):
        target_name = "StardewModdingAPI.exe" if is_modded else "Stardew Valley.exe"
        saved = self.config.get("game_path", "")
        if saved:
            saved_path = Path(saved)
            if saved_path.is_dir():
                candidate = saved_path / target_name
                if candidate.is_file():
                    return str(candidate)
            elif saved_path.is_file():
                candidate = saved_path.parent / target_name
                if candidate.is_file():
                    return str(candidate)
        return self.find_stardew_path(is_modded)

    def find_stardew_path(self, is_modded=False):
        import winreg

        target_exe = "StardewModdingAPI.exe" if is_modded else "Stardew Valley.exe"
        possible_paths = []
        steam_paths = []

        reg_roots = [
            (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam"),
        ]
        for root, subkey in reg_roots:
            try:
                with winreg.OpenKey(root, subkey) as key:
                    install_path = winreg.QueryValueEx(key, "InstallPath")[0]
                    if install_path:
                        steam_paths.append(install_path)
            except OSError:
                pass

        for steam_path in steam_paths:
            possible_paths.append(Path(steam_path) / "steamapps" / "common" / "Stardew Valley" / target_exe)

        for steam_path in steam_paths:
            vdf_path = Path(steam_path) / "steamapps" / "libraryfolders.vdf"
            if vdf_path.is_file():
                try:
                    content = vdf_path.read_text(encoding="utf-8", errors="ignore")
                    for match in re.findall(r'"path"\s*"([^"]+)"', content):
                        library_path = Path(match.replace("\\\\", "\\"))
                        possible_paths.append(
                            library_path / "steamapps" / "common" / "Stardew Valley" / target_exe)
                except OSError:
                    logging.exception("读取 Steam 库路径失败")

        for letter in string.ascii_uppercase:
            drive = f"{letter}:\\"
            if os.path.exists(drive):
                possible_paths.extend([
                    Path(drive) / "Program Files (x86)" / "Steam" / "steamapps" / "common" / "Stardew Valley" / target_exe,
                    Path(drive) / "Steam" / "steamapps" / "common" / "Stardew Valley" / target_exe,
                ])

        seen = set()
        for path in possible_paths:
            key = str(path).lower()
            if key in seen:
                continue
            seen.add(key)
            if path.is_file():
                return str(path)
        return None

    def launch_game(self, event=None):
        is_modded = (self.game_mode.get() == 1)
        self.config["game_mode"] = int(is_modded)
        self._save_config()

        game_path = self._resolve_game_path(is_modded)

        if not game_path:
            if is_modded:
                vanilla_path = self._resolve_game_path(False)
                if vanilla_path:
                    choice = self._choice_dialog(
                        "未找到 SMAPI",
                        "未检测到 StardewModdingAPI.exe，\n是否以原版模式启动？",
                        buttons=["以原版启动", "取消"]
                    )
                    if choice != 0:
                        return
                    self.game_mode.set(0)
                    self.config["game_mode"] = 0
                    self._save_config()
                    game_path = vanilla_path
                else:
                    self._custom_dialog(
                        "未找到游戏",
                        "未找到 Stardew Valley 或 SMAPI，\n请先点击「选择游戏目录」手动指定。",
                        msg_type="error"
                    )
                    return
            else:
                self._custom_dialog(
                    "未找到游戏",
                    "未找到 Stardew Valley.exe，\n请先点击「选择游戏目录」手动指定。",
                    msg_type="error"
                )
                return

        loading_popup = self._custom_dialog("启动中", "正在启动游戏...", msg_type="loading")

        def do_launch():
            try:
                game_dir = Path(game_path).parent
                subprocess.Popen([game_path], cwd=str(game_dir), shell=False)
                self.config["game_path"] = game_path
                self._save_config()

                self.root.after(0, loading_popup.destroy)
                self.root.after(100, lambda: self._custom_dialog(
                    "启动成功", "游戏已启动，启动器将最小化到任务栏。",
                    msg_type="success", auto_close=2000
                ))
                self.root.after(800, self.minimize_window)

            except Exception as exc:
                logging.exception("启动游戏失败")
                self.root.after(0, loading_popup.destroy)
                self.root.after(100, lambda: self._custom_dialog(
                    "启动失败", str(exc), msg_type="error"
                ))

        threading.Thread(target=do_launch, daemon=True).start()


if __name__ == '__main__':
    root = tk.Tk()
    app = StardewLauncherTk(root)
    root.mainloop()