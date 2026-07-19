# 本启动器完全开源
import tkinter as tk
from tkinter import filedialog
import os
import sys
import subprocess
import zipfile
import threading
import webbrowser


class StardewLauncherTk:
    def __init__(self, root):
        self.root = root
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

        # ================== 加载窗口记忆位置 ==================
        if os.path.exists("pos.txt"):
            try:
                with open("pos.txt", 'r', encoding='utf-8') as f:
                    x, y = map(int, f.read().strip().split(','))
                    self.root.geometry(f"900x550+{x}+{y}")
            except:
                pass

        # 定义游戏模式变量 (1=Mod版, 0=原版)
        self.game_mode = tk.IntVar(value=1)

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

        def on_menu_enter(e, label):
            label.config(bg=self.COLOR_HIGHLIGHT)

        def on_menu_leave(e, label):
            label.config(bg=self.COLOR_SIDEBAR)

        menus = ["🏠 主页", "⚙️ 模组管理", "📦 压缩包安装", "🔍 模组查询"]
        for i, text in enumerate(menus):
            is_selected = (i == 0)
            bg_color = self.COLOR_HIGHLIGHT if is_selected else self.COLOR_SIDEBAR
            menu_btn = tk.Label(self.sidebar, text=text, bg=bg_color, fg=self.COLOR_TEXT_LIGHT,
                                font=("Microsoft YaHei", 12), cursor="hand2", pady=15)
            menu_btn.pack(fill=tk.X)
            menu_btn.bind("<Enter>", lambda e, lb=menu_btn: on_menu_enter(e, lb))
            menu_btn.bind("<Leave>", lambda e, lb=menu_btn: on_menu_leave(e, lb))

            if text == "🏠 主页":
                menu_btn.bind("<Button-1>", lambda e: self.switch_page("home"))
            elif text == "⚙️ 模组管理":
                menu_btn.bind("<Button-1>", lambda e: self.switch_page("mods"))
            elif text == "📦 压缩包安装":
                menu_btn.bind("<Button-1>", lambda e: self.switch_page("install"))
            elif text == "🔍 模组查询":
                menu_btn.bind("<Button-1>", lambda e: self.switch_page("query"))

        self.main_area = tk.Frame(self.content_frame, bg=self.COLOR_BG)
        self.main_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.switch_page("home")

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

    # ================== 获取 Mods 路径 ==================
    def get_mods_path(self):
        if os.path.exists("lj"):
            with open("lj", 'r', encoding='utf-8') as f:
                game_path = f.read().strip()
                if os.path.exists(game_path):
                    return os.path.join(os.path.dirname(game_path), "Mods")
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

        smapi_path = None
        game_dir = None

        if os.path.exists("lj"):
            with open("lj", 'r', encoding='utf-8') as f:
                saved_game_path = f.read().strip()
                if os.path.exists(saved_game_path):
                    game_dir = os.path.dirname(saved_game_path)
                    smapi_path = os.path.join(game_dir, "StardewModdingAPI.exe")

        if not smapi_path or not os.path.exists(smapi_path):
            temp_path = self.find_stardew_path(is_modded=True)
            if temp_path and os.path.exists(temp_path):
                smapi_path = temp_path
                game_dir = os.path.dirname(temp_path)

        switch_frame = tk.Frame(self.main_area, bg="#FFFFFF", padx=10, pady=10)
        switch_frame.pack(pady=(10, 20))

        if smapi_path and os.path.exists(smapi_path):
            tk.Label(switch_frame, text="启动模式:", bg="#FFFFFF", fg="#333333", font=("Microsoft YaHei", 11)).pack(
                side=tk.LEFT, padx=(0, 10))

            rb_vanilla = tk.Radiobutton(switch_frame, text="原版游戏", variable=self.game_mode, value=0,
                                        bg="#FFFFFF", fg="#666666", font=("Microsoft YaHei", 11), selectcolor="#FFFFFF",
                                        activebackground="#FFFFFF", activeforeground="#333333")
            rb_vanilla.pack(side=tk.LEFT, padx=5)

            rb_modded = tk.Radiobutton(switch_frame, text="Mod版(SMAPI)", variable=self.game_mode, value=1,
                                       bg="#FFFFFF", fg="#666666", font=("Microsoft YaHei", 11), selectcolor="#FFFFFF",
                                       activebackground="#FFFFFF", activeforeground="#333333")
            rb_modded.pack(side=tk.LEFT, padx=5)

            if os.path.exists("game_mode.txt"):
                try:
                    with open("game_mode.txt", 'r', encoding='utf-8') as f:
                        saved_mode = int(f.read().strip())
                        self.game_mode.set(saved_mode)
                except:
                    pass
        else:
            self.game_mode.set(0)
            tk.Label(switch_frame, text="当前为纯净原版模式 (未检测到 SMAPI)", bg="#FFFFFF", fg="#999999",
                     font=("Microsoft YaHei", 11, "italic")).pack()

        bottom_frame = tk.Frame(self.main_area, bg=self.COLOR_BG)
        bottom_frame.pack(side=tk.BOTTOM, pady=40)

        self.btn_launch = tk.Label(bottom_frame, text="🚀 启动游戏", bg=self.COLOR_ACCENT, fg="#FFFFFF",
                                   font=("Microsoft YaHei", 18, "bold"), width=20, pady=10, cursor="hand2")
        self.btn_launch.pack()
        self.btn_launch.bind("<Button-1>", self.launch_game)
        self.btn_launch.bind("<Enter>", lambda e: self.btn_launch.config(bg="#C49044"))
        self.btn_launch.bind("<Leave>", lambda e: self.btn_launch.config(bg=self.COLOR_ACCENT))

    # ================== 2. 模组管理 ==================
    def load_mods_page(self):
        center_frame = tk.Frame(self.main_area, bg=self.COLOR_BG)
        center_frame.pack(expand=True, fill=tk.BOTH, padx=50, pady=20)
        top_box = tk.Frame(center_frame, bg=self.COLOR_BG)
        top_box.pack(fill=tk.X, pady=(0, 15))
        tk.Label(top_box, text="⚙️ 模组管理", bg=self.COLOR_BG, fg=self.COLOR_TEXT_DARK,
                 font=("Microsoft YaHei", 20, "bold")).pack()

        mods_path = self.get_mods_path()
        if mods_path and os.path.exists(mods_path):
            tk.Label(center_frame, text="模组文件夹路径", bg=self.COLOR_BG, fg="#666666").pack()
            tk.Label(center_frame, text=mods_path, bg=self.COLOR_BG, fg="#333333",
                     font=("Microsoft YaHei", 10, "bold")).pack(pady=(0, 5))
            btn_open_mods = tk.Label(center_frame, text="📂 打开 Mods 文件夹", bg=self.COLOR_ACCENT, fg="#FFFFFF",
                                     font=("Microsoft YaHei", 14, "bold"), width=18, pady=6, cursor="hand2")
            btn_open_mods.pack(pady=(5, 20))
            btn_open_mods.bind("<Button-1>", lambda e: self.open_mods_folder(mods_path))
            btn_open_mods.bind("<Enter>", lambda e: btn_open_mods.config(bg="#C49044"))
            btn_open_mods.bind("<Leave>", lambda e: btn_open_mods.config(bg=self.COLOR_ACCENT))

            tk.Label(center_frame, text="📋 当前已安装模组列表", bg=self.COLOR_BG, fg="#333333",
                     font=("Microsoft YaHei", 12, "bold")).pack(pady=(5, 10))
            list_box = tk.Listbox(center_frame, bg="#FFFFFF", fg="#333333", font=("Microsoft YaHei", 11), height=8,
                                  relief="flat")
            list_box.pack(fill=tk.BOTH, expand=True)
            try:
                items = os.listdir(mods_path)
                found = False
                for item in items:
                    full_path = os.path.join(mods_path, item)
                    if os.path.isdir(full_path) and not item.startswith("."):
                        list_box.insert(tk.END, f"📁 {item}")
                        found = True
                if not found:
                    list_box.insert(tk.END, "（当前 Mods 文件夹中未发现模组）")
            except Exception:
                list_box.insert(tk.END, "（读取 Mods 文件夹时发生错误）")

            refresh_btn = tk.Label(center_frame, text="🔄 刷新列表", bg=self.COLOR_ACCENT, fg="#FFFFFF",
                                   font=("Microsoft YaHei", 12), width=12, pady=5, cursor="hand2")
            refresh_btn.pack(pady=(10, 0))
            refresh_btn.bind("<Button-1>", lambda e: self.switch_page("mods"))
        else:
            tk.Label(center_frame, text="⚠️ 未找到游戏路径，请先在主页启动一次游戏！", bg=self.COLOR_BG, fg="#D32F2F",
                     font=("Microsoft YaHei", 12)).pack()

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
            self.select_file_btn = tk.Label(center_frame,
                                            text="📂 点击选择压缩包\n(支持 .7z, .zip, .rar)",
                                            bg="#FFFFFF",
                                            fg="#333333",
                                            font=("Microsoft YaHei", 14, "bold"),
                                            width=30, height=5, cursor="hand2")
            self.select_file_btn.pack(expand=True, pady=10)
            self.select_file_btn.bind("<Button-1>", self.select_and_install_archive)
            self.select_file_btn.bind("<Enter>", lambda e: self.select_file_btn.config(bg="#F4F1EA"))
            self.select_file_btn.bind("<Leave>", lambda e: self.select_file_btn.config(bg="#FFFFFF"))
        else:
            tk.Label(center_frame, text="⚠️ 无法定位 Mods 文件夹，请先在主页启动一次游戏！", bg=self.COLOR_BG,
                     fg="#D32F2F", font=("Microsoft YaHei", 12)).pack()

    def select_and_install_archive(self, event):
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
        threading.Thread(target=self.perform_extraction, args=(file_path, mods_path)).start()

    def perform_extraction(self, file_path, target_dir):
        try:
            ext = os.path.splitext(file_path)[1].lower()
            if ext == '.zip':
                with zipfile.ZipFile(file_path, 'r') as zip_ref:
                    zip_ref.extractall(target_dir)
                self.root.after(0, lambda: self.install_status.config(text=f"✅ 解压成功：已安装至 Mods 文件夹",
                                                                      fg="#2E7D32"))
            elif ext in ['.7z', '.rar']:
                common_7z_paths = [r"C:\Program Files\7-Zip\7z.exe", r"C:\Program Files (x86)\7-Zip\7z.exe"]
                found_7z = False
                for path in common_7z_paths:
                    if os.path.exists(path):
                        subprocess.run([path, 'x', file_path, f'-o{target_dir}', '-y'], check=True, capture_output=True)
                        found_7z = True
                        break
                if found_7z:
                    self.root.after(0, lambda: self.install_status.config(text=f"✅ 解压成功：已安装至 Mods 文件夹",
                                                                          fg="#2E7D32"))
                else:
                    self.root.after(0, lambda: self.install_status.config(text="❌ 未安装 7-Zip 软件！.7z 无法解压",
                                                                          fg="#D32F2F"))
            else:
                self.root.after(0, lambda: self.install_status.config(text=f"❌ 不支持的文件格式：{ext}", fg="#D32F2F"))
        except Exception as e:
            self.root.after(0, lambda: self.install_status.config(text=f"❌ 解压失败：{str(e)}", fg="#D32F2F"))
        finally:
            self.root.after(0, lambda: self.select_file_btn.config(state="normal"))

    # ================== 4. 模组查询 (增加智能跳转) ==================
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

        search_btn = tk.Label(search_frame, text="浏览器搜索", bg=self.COLOR_ACCENT, fg="#FFFFFF",
                              font=("Microsoft YaHei", 12, "bold"), width=10, pady=5, cursor="hand2")
        search_btn.pack(side=tk.LEFT)
        search_btn.bind("<Button-1>", self.jump_to_search)
        search_btn.bind("<Enter>", lambda e: search_btn.config(bg="#C49044"))
        search_btn.bind("<Leave>", lambda e: search_btn.config(bg=self.COLOR_ACCENT))

        info_frame = tk.Frame(center_frame, bg="#FFFFFF", padx=10, pady=10)
        info_frame.pack(expand=True, fill=tk.BOTH)

        # ================== 更新：修改说明文字 ==================
        tk.Label(info_frame, text="💡 使用技巧", bg="#FFFFFF", fg="#333333",
                 font=("Microsoft YaHei", 14, "bold")).pack(pady=(0, 1))
        tk.Label(info_frame,
                 text="由于 NexusMods 网站有严格的安全防护，Python 脚本无法直接绕过该防护抓取数据。\n为此，我们改为直接调起您的默认浏览器进行搜索。\n这 100% 不会被封禁 IP，且能确保您获得绝对完整、官方的搜索结果。\n注意，打开N网需要的网络条件较高，需要使用加速器加速，推荐使用Watt Toolkit。\nWatt Toolkit官网：https://steampp.net\n也可在“工具箱”文件夹内找到安装程序（可能版本老旧，推荐在安装完成后更新一下）。\n打开Watt Toolkit后点击侧边栏“网络加速”，\n下拉找到“Nexus Mods”并勾选，再点击“一键加速”\n进入模组页面后，再进入FLIES中的Main files，点击Manual download\n（可能这时会弹出登录界面，按正常情况用邮箱注册登录就好。）\n再点击Slow download，等待一会就开始下载压缩包，再用启动器的功能解压缩即可畅玩。\n注意：不要把.xnb美化包使用启动器解压缩！\n输入数字尾号将自动跳转到模组下载页，输入文字名称将自动跳转到全局搜索结果。",
                 bg="#FFFFFF", fg="#666666", font=("Microsoft YaHei", 11), justify="left").pack()

    def jump_to_search(self, event=None):
        keyword = self.search_entry.get().strip()
        if not keyword:
            return

        # ================== 新增：智能判断逻辑 ==================
        if keyword.isdigit():
            # 如果输入的是纯数字，当作模组 ID 处理，跳转到详情页
            search_url = f"https://www.nexusmods.com/stardewvalley/mods/{keyword}"
        else:
            # 如果输入的是文字，当作关键词进行全局搜索
            search_url = f"https://www.nexusmods.com/games/stardewvalley/search?keyword={keyword}"

        webbrowser.open(search_url)

    # ================== 基础工具函数 ==================
    def open_mods_folder(self, path):
        try:
            os.startfile(path)
        except Exception:
            pass

    def minimize_window(self):
        self.root.overrideredirect(False)
        self.root.iconify()

        def check_state():
            if self.root.state() == "normal":
                self.root.overrideredirect(True)
            else:
                self.root.after(100, check_state)

        self.root.after(100, check_state)

    def save_and_close(self):
        try:
            x = self.root.winfo_x()
            y = self.root.winfo_y()
            with open("pos.txt", 'w', encoding='utf-8') as f:
                f.write(f"{x},{y}")
        except:
            pass
        self.root.destroy()

    def start_move(self, event):
        self.start_x = event.x_root
        self.start_y = event.y_root

    def do_move(self, event):
        x = self.root.winfo_pointerx() - self.start_x
        y = self.root.winfo_pointery() - self.start_y
        self.root.geometry(f"+{x}+{y}")

    def find_stardew_path(self, is_modded=False):
        import winreg
        import re
        target_exe = "StardewModdingAPI.exe" if is_modded else "Stardew Valley.exe"
        possible_paths = []
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")
            steam_path = winreg.QueryValueEx(key, "InstallPath")[0]
            winreg.CloseKey(key)
            common_path = os.path.join(steam_path, "steamapps", "common", "Stardew Valley", target_exe)
            possible_paths.append(common_path)
        except Exception:
            pass
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")
            steam_path = winreg.QueryValueEx(key, "InstallPath")[0]
            winreg.CloseKey(key)
            vdf_path = os.path.join(steam_path, "steamapps", "libraryfolders.vdf")
            if os.path.exists(vdf_path):
                with open(vdf_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    matches = re.findall(r'"path"\s*"([^"]+)"', content)
                    for match in matches:
                        path = match.replace("\\\\", "\\")
                        lib_path = os.path.join(path, "steamapps", "common", "Stardew Valley", target_exe)
                        possible_paths.append(lib_path)
        except Exception:
            pass
        common_drives = ["C:", "D:", "E:", "F:"]
        for drive in common_drives:
            common_guess = os.path.join(drive, "Program Files (x86)", "Steam", "steamapps", "common", "Stardew Valley",
                                        target_exe)
            possible_paths.append(common_guess)
            common_guess2 = os.path.join(drive, "Steam", "steamapps", "common", "Stardew Valley", target_exe)
            possible_paths.append(common_guess2)
        for path in possible_paths:
            if os.path.exists(path):
                return path
        return None

    def launch_game(self, event):
        import subprocess

        is_modded = (self.game_mode.get() == 1)

        try:
            with open("game_mode.txt", 'w', encoding='utf-8') as f:
                f.write(str(1 if is_modded else 0))
        except:
            pass

        game_path = self.find_stardew_path(is_modded)
        if game_path:
            try:
                with open("lj", 'w', encoding='utf-8') as f:
                    f.write(game_path)
                game_dir = os.path.dirname(game_path)
                subprocess.Popen([game_path], cwd=game_dir, shell=False)
            except Exception:
                pass


if __name__ == '__main__':
    root = tk.Tk()
    app = StardewLauncherTk(root)
    root.mainloop()