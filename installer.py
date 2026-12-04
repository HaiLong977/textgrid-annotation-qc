#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TextGrid 标注质检工具 — 安装向导（单文件版）
多页向导：欢迎页 → 许可协议 → 安装路径 → 快捷方式选项 → 安装进度 → 完成
打包命令: PyInstaller --onefile --windowed --name "TextGrid标注质检工具_Setup" --add-data "dist;installer_resources" installer.py
"""
import sys, os, shutil, subprocess, threading, winreg, ctypes
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# ============================================================
#  核心常量 & 工具函数
# ============================================================
APP_NAME = 'TextGrid标注质检工具'
APP_TITLE = 'TextGrid 标注质检工具'
APP_VERSION = '3.0.5'
APP_PUBLISHER = 'QA Tools'
APP_EXE = f'{APP_NAME}.exe'
PDF_NAME = '方言SFT数据标检标签说明.pdf'
REG_KEY = rf'Software\Microsoft\Windows\CurrentVersion\Uninstall\{APP_TITLE}'

def resource_path(p):
    if getattr(sys, 'frozen', False):
        base = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, p)

def find_main_exe():
    for p in ['installer_resources/' + APP_EXE, APP_EXE, 'dist/' + APP_EXE]:
        fp = resource_path(p)
        if os.path.exists(fp): return fp
    return resource_path('installer_resources/' + APP_EXE)

def find_pdf():
    """定位随安装包附带的标签说明 PDF（可选资源，找不到返回 None）。"""
    for p in ['installer_resources/' + PDF_NAME, PDF_NAME, 'dist/' + PDF_NAME]:
        fp = resource_path(p)
        if os.path.exists(fp): return fp
    return None

def get_default_dir():
    pf = os.environ.get('ProgramFiles(x86)') or os.environ.get('ProgramFiles') or os.path.expanduser('~')
    return os.path.join(pf, APP_TITLE)

def create_shortcut(target, lnk_path, working_dir=None, description=''):
    target = target.replace('/', '\\'); lnk_path = lnk_path.replace('/', '\\')
    work = (working_dir or os.path.dirname(target)).replace('/', '\\')
    script = '''
$ws = New-Object -ComObject WScript.Shell
$sc = $ws.CreateShortcut('{lk}')
$sc.TargetPath = '{tg}'
$sc.WorkingDirectory = '{wk}'
$sc.Description = '{ds}'
$sc.Save()
'''.format(lk=lnk_path, tg=target, wk=work, ds=description)
    subprocess.run(['powershell', '-NoProfile', '-Command', script],
                   capture_output=True, timeout=10, creationflags=0x08000000)

def write_unins_bat(target_dir):
    bat = os.path.join(target_dir, 'unins.bat')
    lines = [
        '@echo off',
        'chcp 65001 >nul',
        'title 卸载 ' + APP_TITLE,
        'echo.',
        'echo 正在卸载 ' + APP_TITLE + '...',
        'echo.',
        '',
        'set "TARGET=' + target_dir + '"',
        '',
        'reg delete "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run" /v "' + APP_TITLE + '" /f >nul 2>&1',
        '',
        'for /d %%G in ("%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs") do (',
        '  if exist "%%G\\' + APP_TITLE + '" rmdir /s /q "%%G\\' + APP_TITLE + '"',
        ')',
        '',
        'if exist "%USERPROFILE%\\Desktop\\' + APP_TITLE + '.lnk" del /q "%USERPROFILE%\\Desktop\\' + APP_TITLE + '.lnk"',
        '',
        'reg delete "HKCU\\' + REG_KEY + '" /f >nul 2>&1',
        '',
        'echo WScript.Sleep 800 > "%TEMP%\\uninst_wait.vbs"',
        'echo objFSO.DeleteFolder "%TARGET%" >> "%TEMP%\\uninst_wait.vbs"',
        'start /min wscript "%TEMP%\\uninst_wait.vbs"',
        'del "%TEMP%\\uninst_wait.vbs"',
        '',
        'echo.',
        'echo 卸载完成',
        'timeout /t 2 >nul',
    ]
    content = '\r\n'.join(lines)
    with open(bat, 'w', encoding='gbk') as f:
        f.write(content)

def write_uninstall_registry(app_dir):
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_KEY) as k:
            winreg.SetValueEx(k, 'DisplayName', 0, winreg.REG_SZ, APP_TITLE)
            winreg.SetValueEx(k, 'DisplayVersion', 0, winreg.REG_SZ, APP_VERSION)
            winreg.SetValueEx(k, 'Publisher', 0, winreg.REG_SZ, APP_PUBLISHER)
            winreg.SetValueEx(k, 'InstallLocation', 0, winreg.REG_SZ, app_dir)
            winreg.SetValueEx(k, 'DisplayIcon', 0, winreg.REG_SZ, os.path.join(app_dir, APP_EXE))
            winreg.SetValueEx(k, 'NoModify', 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(k, 'NoRepair', 0, winreg.REG_DWORD, 1)
    except Exception as e:
        print(f'Registry write failed: {e}')

def install_to(target_dir, src_exe, opts, log_cb=None):
    def log(msg):
        if log_cb: log_cb(msg)
        else: print(msg)
    os.makedirs(target_dir, exist_ok=True)
    dest = os.path.join(target_dir, APP_EXE)
    log(f'复制 {APP_EXE} -> {target_dir}')
    shutil.copy2(src_exe, dest)
    # 复制标签说明 PDF（可选资源，找不到则跳过，不影响主程序安装）
    pdf_src = find_pdf()
    if pdf_src and os.path.exists(pdf_src):
        pdf_dest = os.path.join(target_dir, PDF_NAME)
        log(f'复制 {PDF_NAME} -> {target_dir}')
        try:
            shutil.copy2(pdf_src, pdf_dest)
        except Exception as e:
            log(f'PDF 复制失败（不影响主程序）: {e}')
    if opts.get('startmenu', True):
        sm_dir = os.path.join(os.environ.get('APPDATA',''),
                              r'Microsoft\Windows\Start Menu\Programs', APP_TITLE)
        os.makedirs(sm_dir, exist_ok=True)
        create_shortcut(dest, os.path.join(sm_dir, f'{APP_TITLE}.lnk'), target_dir, APP_TITLE)
        write_unins_bat(target_dir)
        create_shortcut(os.path.join(target_dir, 'unins.bat'),
                        os.path.join(sm_dir, f'卸载 {APP_TITLE}.lnk'), target_dir, f'卸载 {APP_TITLE}')
        log('开始菜单快捷方式已创建')
    if opts.get('desktop'):
        desk = os.path.join(os.path.expanduser('~'), 'Desktop')
        if os.path.isdir(desk):
            create_shortcut(dest, os.path.join(desk, f'{APP_TITLE}.lnk'), target_dir, APP_TITLE)
            log('桌面快捷方式已创建')
    run_key = r'Software\Microsoft\Windows\CurrentVersion\Run'
    if opts.get('autostart'):
        try:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, run_key) as k:
                winreg.SetValueEx(k, APP_TITLE, 0, winreg.REG_SZ, f'"{dest}"')
            log('已添加开机自启')
        except Exception as e:
            log(f'自启写入失败: {e}')
    else:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_key, 0, winreg.KEY_SET_VALUE) as k:
                try: winreg.DeleteValue(k, APP_TITLE)
                except: pass
        except: pass
    write_uninstall_registry(target_dir)
    try: log('[OK] 安装完成')
    except: pass
    return dest

# ============================================================
#  UI 文本
# ============================================================
LICENSE_TEXT = """
TextGrid 标注质检工具 — 终端用户许可协议 (EULA)

一、许可授予
本软件以"按现状"的形式免费提供。安装或使用即表示您接受本协议所有条款。

二、使用权限
您可以：在任意数量的个人或机构设备上安装并运行本程序；为个人或机构内部使用目的复制安装包。

三、限制
您不得：对本程序进行逆向工程、反编译或反汇编；移除或修改版权声明；用于任何违反当地法律法规的用途。

四、免责声明
本程序不保证一定能满足您的特定需求，也不保证不间断或无错误运行。在任何情况下，作者或贡献者均不对任何直接、间接、附带、特殊、后果性或惩罚性损害承担责任。

五、终止
如您违反本协议任何条款，您在本协议下的权利将自动终止。终止后，您必须销毁本程序的所有副本。

六、适用法律
本协议受中华人民共和国法律管辖。

七、联系方式
如有疑问，请联系 QA Tools 团队。

最后更新: 2026-12-03
"""

WELCOME_TEXT = f"""欢迎安装 {APP_TITLE}

本安装向导将引导您完成安装过程。
在安装之前，建议关闭所有其他应用程序，以确保安装过程顺利完成。

{APP_TITLE} v{APP_VERSION} 是一款离线桌面版 TextGrid 标注
质检工具，支持自动校验 + AI 辅助转写。

完整安装只需点击几下。
"""

# ============================================================
#  安装向导 UI
# ============================================================
class InstallerApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(f'安装 {APP_TITLE}')
        self.root.geometry('600x450')
        self.root.resizable(False, False)
        self.root.configure(bg='#ffffff')
        self.cur_page = 0
        self.pages = []
        self.install_dir = tk.StringVar(value=get_default_dir())
        self.accept_license = tk.BooleanVar(value=False)
        self.opt_desktop = tk.BooleanVar(value=True)
        self.opt_startmenu = tk.BooleanVar(value=True)
        self.opt_autostart = tk.BooleanVar(value=False)
        self.install_done = False
        self.install_error = None
        self._installing = False
        self._build_ui()

    def _build_ui(self):
        banner = tk.Frame(self.root, bg='#16a34a', height=56); banner.pack(fill='x')
        tk.Label(banner, text=APP_TITLE, fg='#fff', bg='#16a34a',
                 font=('Microsoft YaHei', 16, 'bold')).pack(side='left', padx=18)
        tk.Label(banner, text=f'v{APP_VERSION}', fg='#d1fae5', bg='#16a34a',
                 font=('Microsoft YaHei', 10)).pack(side='left', pady=16)

        self.content = tk.Frame(self.root, bg='#fff')
        self.content.pack(fill='both', expand=True, padx=20, pady=14)

        bottom = tk.Frame(self.root, bg='#f3f4f6', height=48); bottom.pack(fill='x', side='bottom'); bottom.pack_propagate(False)
        self.btn_back = tk.Button(bottom, text='< 上一步', width=10, font=('Microsoft YaHei', 9), command=self.prev_page)
        self.btn_next = tk.Button(bottom, text='下一步 >', width=10, font=('Microsoft YaHei', 9), bg='#16a34a', fg='#fff',
                                   activebackground='#15803d', command=self.next_page)
        self.btn_cancel = tk.Button(bottom, text='取消', width=8, font=('Microsoft YaHei', 9), command=self._cancel)
        self.btn_cancel.pack(side='right', padx=14, pady=10)
        self.btn_next.pack(side='right', padx=6, pady=10)
        self.btn_back.pack(side='right', padx=6, pady=10)

        self._build_pages()
        self.show_page(0)

    def _clear_content(self):
        for w in self.content.winfo_children(): w.destroy()

    def _build_pages(self):
        # Page 0: Welcome
        def p0():
            self._clear_content()
            tk.Label(self.content, text='欢迎', font=('Microsoft YaHei', 20, 'bold'), bg='#fff').pack(fill='x')
            tk.Label(self.content, text=WELCOME_TEXT.strip(), font=('Microsoft YaHei', 10),
                     bg='#fff', justify='left', wraplength=540).pack(fill='x', pady=(14,0))
            tk.Label(self.content, text='点击「下一步」继续。', font=('Microsoft YaHei', 10, 'italic'),
                     fg='#6b7280', bg='#fff').pack(side='bottom', pady=10)
        self.pages.append(p0)

        # Page 1: License
        def p1():
            self._clear_content()
            tk.Label(self.content, text='许可协议', font=('Microsoft YaHei', 16, 'bold'), bg='#fff').pack(fill='x')
            frame = tk.Frame(self.content, bg='#fff'); frame.pack(fill='both', expand=True, pady=10)
            sb = tk.Scrollbar(frame); sb.pack(side='right', fill='y')
            txt = tk.Text(frame, yscrollcommand=sb.set, bg='#f0fdf4', fg='#374151', font=('Consolas', 9),
                          wrap='word', height=12, borderwidth=1, relief='solid')
            txt.pack(fill='both', expand=True); sb.config(command=txt.yview)
            txt.insert('1.0', LICENSE_TEXT); txt.config(state='disabled')
            tk.Checkbutton(self.content, text='我接受上述许可协议的条款', variable=self.accept_license,
                           bg='#fff', font=('Microsoft YaHei', 10), command=self._update_buttons).pack(anchor='w', pady=(8,0))
        self.pages.append(p1)

        # Page 2: Install Path
        def p2():
            self._clear_content()
            tk.Label(self.content, text='选择安装位置', font=('Microsoft YaHei', 16, 'bold'), bg='#fff').pack(fill='x')
            tk.Label(self.content, text=f'安装程序将把 {APP_NAME} 安装到以下文件夹：',
                     font=('Microsoft YaHei', 10), bg='#fff').pack(fill='x', pady=(10,6))
            row = tk.Frame(self.content, bg='#fff'); row.pack(fill='x', pady=4)
            tk.Entry(row, textvariable=self.install_dir, font=('Microsoft YaHei', 10)).pack(side='left', fill='x', expand=True, padx=(0,8))
            tk.Button(row, text='浏览...', width=8, command=self._browse_dir).pack(side='right')
            tk.Label(self.content, text='安装到用户目录（无需管理员权限）即可正常运行。',
                     fg='#6b7280', font=('Microsoft YaHei', 9), bg='#fff').pack(side='bottom', anchor='w')
        self.pages.append(p2)

        # Page 3: Options
        def p3():
            self._clear_content()
            tk.Label(self.content, text='选择附加任务', font=('Microsoft YaHei', 16, 'bold'), bg='#fff').pack(fill='x')
            tk.Label(self.content, text='选择在安装过程中要执行的附加任务：',
                     font=('Microsoft YaHei', 10), bg='#fff').pack(fill='x', pady=(10,10))
            tk.Checkbutton(self.content, text='创建桌面快捷方式', variable=self.opt_desktop, bg='#fff', font=('Microsoft YaHei', 10)).pack(anchor='w', pady=3)
            tk.Checkbutton(self.content, text='创建开始菜单快捷方式', variable=self.opt_startmenu, bg='#fff', font=('Microsoft YaHei', 10)).pack(anchor='w', pady=3)
            tk.Checkbutton(self.content, text='开机自动启动', variable=self.opt_autostart, bg='#fff', font=('Microsoft YaHei', 10)).pack(anchor='w', pady=3)
        self.pages.append(p3)

        # Page 4: Progress
        def p4():
            self._clear_content()
            tk.Label(self.content, text='正在安装', font=('Microsoft YaHei', 16, 'bold'), bg='#fff').pack(fill='x')
            self.progress = ttk.Progressbar(self.content, length=540, mode='determinate')
            self.progress.pack(fill='x', pady=16)
            self.status_label = tk.Label(self.content, text='准备中...', font=('Microsoft YaHei', 10), bg='#fff', anchor='w')
            self.status_label.pack(fill='x')
            self.detail_text = tk.Text(self.content, height=8, bg='#f0fdf4', fg='#374151', font=('Consolas', 9),
                                        state='disabled', borderwidth=1, relief='solid')
            self.detail_text.pack(fill='both', expand=True, pady=10)
        self.pages.append(p4)

        # Page 5: Complete
        def p5():
            self._clear_content()
            tk.Label(self.content, text='安装完成！', font=('Microsoft YaHei', 20, 'bold'), bg='#fff').pack(fill='x')
            if self.install_error:
                tk.Label(self.content, text='⚠ 安装遇到错误：', font=('Microsoft YaHei', 11),
                         fg='#dc2626', bg='#fff').pack(anchor='w', pady=(10,0))
                tk.Label(self.content, text=str(self.install_error), font=('Microsoft YaHei', 10),
                         fg='#7f1d1d', bg='#fff', wraplength=540, justify='left').pack(anchor='w', pady=6)
            else:
                tk.Label(self.content, text=f'{APP_TITLE} 已成功安装到您的计算机！',
                         font=('Microsoft YaHei', 11), bg='#fff').pack(anchor='w', pady=(14,0))
            row = tk.Frame(self.content, bg='#fff'); row.pack(fill='x', pady=12)
            self.opt_run = tk.BooleanVar(value=not bool(self.install_error))
            tk.Checkbutton(row, text='立即运行 ' + APP_TITLE, variable=self.opt_run,
                           bg='#fff', font=('Microsoft YaHei', 10)).pack(side='left')
        self.pages.append(p5)

    def show_page(self, i):
        self.cur_page = i; self.pages[i](); self._update_buttons()

    def _update_buttons(self):
        is_last = self.cur_page == len(self.pages) - 1
        is_first = self.cur_page == 0
        self.btn_back.config(state=('normal' if not is_first else 'disabled'))
        if is_last:
            self.btn_next.config(text='完成', bg='#16a34a', activebackground='#15803d')
        else:
            self.btn_next.config(text='下一步 >', bg='#16a34a', activebackground='#15803d')
        if self.cur_page == 1 and not self.accept_license.get():
            self.btn_next.config(state='disabled')
        elif self.cur_page == 4 and self._installing:
            self.btn_next.config(state='disabled'); self.btn_back.config(state='disabled'); self.btn_cancel.config(state='disabled')
        elif self.cur_page == 4 and not self._installing:
            self.btn_next.config(state='disabled')
        else:
            self.btn_next.config(state='normal'); self.btn_cancel.config(state='normal')

    def _browse_dir(self):
        d = filedialog.askdirectory(initialdir=self.install_dir.get(), title='选择安装文件夹')
        if d: self.install_dir.set(d)

    def _cancel(self):
        if self.cur_page >= 4 and self._installing: return
        if messagebox.askyesno('取消安装', '确定要退出安装向导吗？'): self.root.destroy()

    def prev_page(self):
        if self.cur_page > 0: self.show_page(self.cur_page - 1)

    def next_page(self):
        if self.cur_page == len(self.pages) - 1:
            if hasattr(self, 'opt_run') and self.opt_run.get():
                dest = os.path.join(self.install_dir.get(), APP_EXE)
                if os.path.exists(dest):
                    subprocess.Popen([dest], creationflags=0x08000000)
            self.root.destroy(); return
        nxt = self.cur_page + 1
        if nxt == 4: self._run_install()
        else: self.show_page(nxt)

    def _run_install(self):
        self.show_page(4); self._installing = True; self.install_error = None
        src = find_main_exe()
        if not os.path.exists(src):
            self.install_error = f'找不到程序文件 {APP_EXE}'
            self._installing = False
            self.root.after(300, lambda: self.show_page(5))
            return
        target = self.install_dir.get().strip()
        if not target:
            messagebox.showerror('错误', '请指定安装路径'); self._installing = False; self.show_page(2); return
        opts = {'desktop': self.opt_desktop.get(), 'startmenu': self.opt_startmenu.get(), 'autostart': self.opt_autostart.get()}

        def on_log(msg):
            self.status_label.config(text=msg)
            self.detail_text.config(state='normal')
            self.detail_text.insert('end', msg + '\n'); self.detail_text.see('end')
            self.detail_text.config(state='disabled')

        def worker():
            try:
                on_log(f'源文件: {src}'); on_log(f'目标路径: {target}')
                self.progress.config(value=15); self.root.update_idletasks()
                install_to(target, src, opts, log_cb=on_log)
                self.progress.config(value=100); self.root.update_idletasks()
                on_log('✓ 安装成功完成'); self.install_done = True
            except Exception as e:
                self.install_error = str(e); on_log(f'✗ 安装失败: {e}'); self.install_done = False
            finally:
                self._installing = False
                self.root.after(400, lambda: self.show_page(5))

        threading.Thread(target=worker, daemon=True).start()

    def run(self):
        try: self.root.mainloop()
        except Exception as e: messagebox.showerror('安装器崩溃', str(e))

# ============================================================
#  入口
# ============================================================
if __name__ == '__main__':
    if '/S' in sys.argv or '/VERYSILENT' in sys.argv:
        target = None
        for a in sys.argv:
            if a.startswith('/D='): target = a[3:]
        if not target: target = get_default_dir()
        opts = {'desktop': True, 'startmenu': True, 'autostart': False}
        src = find_main_exe()
        if os.path.exists(src):
            install_to(target, src, opts)
            write_unins_bat(target)
        sys.exit(0)
    else:
        InstallerApp().run()
