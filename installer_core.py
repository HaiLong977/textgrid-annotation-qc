#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TextGrid 标注质检工具 — 安装向导
生成的 Setup.exe 会在临时目录解压自身资源，显示安装向导，
让用户选择安装路径和快捷方式，然后复制文件并写注册表。
"""
import sys
import os
import shutil
import subprocess
import threading
import winreg
import ctypes
from pathlib import Path

APP_NAME = 'TextGrid标注质检工具'
APP_TITLE = 'TextGrid 标注质检工具'
APP_VERSION = '3.1.0'
APP_PUBLISHER = 'QA Tools'
APP_EXE = f'{APP_NAME}.exe'
REG_KEY = r'Software\Microsoft\Windows\CurrentVersion\Uninstall\{}'.format(APP_TITLE)
REG_KEY_64 = r'Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\{}'.format(APP_TITLE)

def resource_path(p):
    if getattr(sys, 'frozen', False):
        base = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, p)

def is_admin():
    try: return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except: return False

def create_shortcut(target, lnk_path, working_dir=None, description=''):
    """用 PowerShell 创建 .lnk 快捷方式（最稳的跨 Python 版本方案）。"""
    target = target.replace('/', '\\')
    lnk_path = lnk_path.replace('/', '\\')
    work = (working_dir or os.path.dirname(target)).replace('/', '\\')
    script = f'''
$ws = New-Object -ComObject WScript.Shell
$sc = $ws.CreateShortcut('{lnk_path}')
$sc.TargetPath = '{target}'
$sc.WorkingDirectory = '{work}'
$sc.Description = '{description}'
$sc.Save()
'''
    subprocess.run(['powershell', '-NoProfile', '-Command', script],
                   capture_output=True, timeout=10, creationflags=0x08000000)

def remove_shortcut(lnk_path):
    if os.path.exists(lnk_path):
        try: os.remove(lnk_path)
        except: pass

def write_uninstall_registry(app_dir):
    """写 HKCU 卸载项。"""
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_KEY) as k:
            winreg.SetValueEx(k, 'DisplayName', 0, winreg.REG_SZ, APP_TITLE)
            winreg.SetValueEx(k, 'DisplayVersion', 0, winreg.REG_SZ, APP_VERSION)
            winreg.SetValueEx(k, 'Publisher', 0, winreg.REG_SZ, APP_PUBLISHER)
            winreg.SetValueEx(k, 'InstallLocation', 0, winreg.REG_SZ, app_dir)
            winreg.SetValueEx(k, 'DisplayIcon', 0, winreg.REG_SZ, os.path.join(app_dir, APP_EXE))
            # 卸载命令：调用自身 --uninstall 或运行卸载器
            unins = os.path.join(app_dir, 'unins.exe')
            if os.path.exists(unins):
                winreg.SetValueEx(k, 'UninstallString', 0, winreg.REG_SZ, f'"{unins}"')
            winreg.SetValueEx(k, 'NoModify', 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(k, 'NoRepair', 0, winreg.REG_DWORD, 1)
    except Exception as e:
        print(f'Registry write failed: {e}')

def get_default_dir():
    """默认安装路径：HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ProgramFilesDir (x86)\\APP"""
    try:
        pf = os.environ.get('ProgramFiles(x86)') or os.environ.get('ProgramFiles')
        return os.path.join(pf, APP_TITLE)
    except:
        return os.path.join(os.path.expanduser('~'), APP_TITLE)

def install_to(target_dir, src_exe, opts, log_cb=None):
    """执行安装：复制文件、创建快捷方式、写注册表。opts: dict{desktop,startmenu,autostart}"""
    def log(msg):
        if log_cb: log_cb(msg)
        else: print(msg)

    os.makedirs(target_dir, exist_ok=True)

    # 复制主 exe
    dest = os.path.join(target_dir, APP_EXE)
    log(f'复制 {APP_EXE} -> {target_dir}')
    shutil.copy2(src_exe, dest)

    # 创建开始菜单快捷方式
    if opts.get('startmenu', True):
        sm_dir = os.path.join(os.environ.get('APPDATA',''),
                              r'Microsoft\Windows\Start Menu\Programs', APP_TITLE)
        os.makedirs(sm_dir, exist_ok=True)
        create_shortcut(dest, os.path.join(sm_dir, f'{APP_TITLE}.lnk'),
                        target_dir, APP_TITLE)
        # 卸载项也放开始菜单
        unins_path = os.path.join(sm_dir, f'卸载 {APP_TITLE}.lnk')
        write_unins_bat(target_dir)
        create_shortcut(os.path.join(target_dir, 'unins.bat'), unins_path, target_dir, f'卸载 {APP_TITLE}')
        log('开始菜单快捷方式已创建')

    # 桌面快捷方式
    if opts.get('desktop'):
        desk = os.path.join(os.path.expanduser('~'), 'Desktop')
        if os.path.isdir(desk):
            create_shortcut(dest, os.path.join(desk, f'{APP_TITLE}.lnk'),
                            target_dir, APP_TITLE)
            log('桌面快捷方式已创建')

    # 开机自启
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
    log('✓ 安装完成')
    return dest

def write_unins_bat(target_dir):
    """写一个卸载批处理。"""
    bat = os.path.join(target_dir, 'unins.bat')
    content = rf'''@echo off
chcp 65001 >nul
title 卸载 {APP_TITLE}
echo.
echo 正在卸载 {APP_TITLE}...
echo.

set "TARGET={target_dir}"

REM 1. 删除开机自启
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "{APP_TITLE}" /f >nul 2>&1

REM 2. 删除开始菜单快捷方式
for /d %%G in ("%APPDATA%\Microsoft\Windows\Start Menu\Programs") do (
  if exist "%%G\{APP_TITLE}" rmdir /s /q "%%G\{APP_TITLE}"
)

REM 3. 删除桌面快捷方式
if exist "%USERPROFILE%\Desktop\{APP_TITLE}.lnk" del /q "%USERPROFILE%\Desktop\{APP_TITLE}.lnk"

REM 4. 删除注册表卸载项
reg delete "HKCU\{REG_KEY}" /f >nul 2>&1

REM 5. 删除程序文件（自身退出后）
echo WScript.Sleep 800 > "%TEMP%\uninst_wait.vbs"
echo objFSO.DeleteFolder "%TARGET%" >> "%TEMP%\uninst_wait.vbs"
start /min wscript "%TEMP%\uninst_wait.vbs"
del "%TEMP%\uninst_wait.vbs"

echo.
echo 卸载完成
timeout /t 2 >nul
start "" "rundll32 user32.dll,UpdatePerUserSystemParameters" >nul 2>&1
'''
    with open(bat, 'w', encoding='gbk') as f:
        f.write(content)

if __name__ == '__main__':
    if '--uninstall' in sys.argv:
        # 运行卸载逻辑
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk(); root.withdraw()
        if messagebox.askyesno(f'卸载 {APP_TITLE}', f'确定要卸载 {APP_TITLE} 吗？'):
            sys.exit(0)
        sys.exit(1)
    else:
        print('请运行 installer.py 或打包后的 Setup.exe')
