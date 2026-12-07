#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TextGrid 标注质检工具集 — 桌面启动器
pywebview 把单文件 HTML 包装成桌面应用。
打包: PyInstaller --onefile --windowed --add-data "app;app" launcher.py
"""
import sys
import os

def resource_path(rel_path):
    if getattr(sys, 'frozen', False):
        base = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, rel_path)

def file_url(path):
    return 'file:///' + path.replace('\\', '/').replace(' ', '%20')

def scan_all_html():
    roots = []
    if getattr(sys, 'frozen', False):
        roots.append(getattr(sys, '_MEIPASS', None))
    roots.append(os.path.dirname(sys.executable))
    results = {}
    for root in roots:
        if not root or not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            for fn in filenames:
                if fn.lower().endswith('.html'):
                    results[fn.lower()] = os.path.join(dirpath, fn)
    return results

def find_html(kind):
    index = scan_all_html()
    aliases = {
        'home.html':   ['home.html'],
        'qa_tool.html': ['qa_tool.html', 'textgrid标注质检工具-1120修改版.html',
                         'textgrid标注质检工具.html', 'index.html'],
    }.get(kind + '.html', [kind + '.html'])
    for alias in aliases:
        if alias in index: return index[alias]
        for k, v in index.items():
            if k.lower() == alias.lower(): return v
    candidates = [
        resource_path(kind + '.html'),
        resource_path('app/' + kind + '.html'),
        os.path.join(os.path.dirname(sys.executable), kind + '.html'),
        os.path.join(os.path.dirname(sys.executable), 'app', kind + '.html'),
    ]
    for c in candidates:
        if os.path.isfile(c): return c
    return None

# ============================================================
#  pywebview API 对象 — 暴露给 JS 调用
# ============================================================
class LauncherApi:
    def __init__(self, window):
        self._window = window

    def openTool(self, rel_url):
        """JS: window.pywebview.api.openTool('qa_tool')"""
        name = rel_url.replace('app/', '').replace('.html', '')
        path = find_html(name)
        if not path:
            return f'error: 找不到 {name}'
        self._window.load_url(file_url(path))
        return 'ok'

    # ---------- 导出文件 ----------
    def saveFile(self, filename, b64):
        """JS: window.pywebview.api.saveFile('a.TextGrid', base64字符串) -> 保存路径"""
        import base64
        import webview as _wv

        raw = base64.b64decode(b64)
        path = None
        dlg = getattr(_wv, 'FileDialog', None)
        dlg_type = dlg.SAVE if dlg is not None else _wv.SAVE_DIALOG
        try:
            res = self._window.create_file_dialog(dlg_type, save_filename=filename)
        except Exception:
            res = 'ERR'

        if res == 'ERR':
            # 对话框不可用时，直接存到桌面（OneDrive 重定向也能正确取到）
            folder = ''
            try:
                import ctypes
                buf = ctypes.create_unicode_buffer(260)
                if ctypes.windll.shell32.SHGetFolderPathW(None, 0x0010, None, 0, buf) == 0:
                    folder = buf.value
            except Exception:
                folder = ''
            if not folder:
                folder = os.path.join(os.path.expanduser('~'), 'Desktop')
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, filename)
            base, ext = os.path.splitext(path)
            i = 1
            while os.path.exists(path):
                path = '%s(%d)%s' % (base, i, ext)
                i += 1
        elif not res:
            return ''  # 用户取消
        else:
            path = res if isinstance(res, str) else res[0]

        with open(path, 'wb') as f:
            f.write(raw)
        return path

    # ---------- 大文件：分块写入 + Python 端压缩 ----------
    _chunk_files = {}
    _export_busy = False

    def pickFolder(self):
        """JS: api.pickFolder() -> 目录路径 或 ''（取消）"""
        import webview as _wv
        try:
            dlg = getattr(_wv, 'FileDialog', None)
            folder_type = dlg.FOLDER if dlg is not None else _wv.FOLDER_DIALOG
            res = self._window.create_file_dialog(folder_type)
            if res:
                return res if isinstance(res, str) else res[0]
            return ''
        except Exception:
            return ''

    def beginWrite(self, filename):
        """JS: api.beginWrite('a.wav') -> token；返回的临时文件由 appendWrite 分块写入"""
        import tempfile
        import uuid
        d = tempfile.mkdtemp(prefix='tgqa_export_')
        name = os.path.basename(filename) or 'unnamed'
        path = os.path.join(d, name)
        f = open(path, 'wb')
        tok = uuid.uuid4().hex
        LauncherApi._chunk_files[tok] = {'f': f, 'path': path, 'dir': d, 'name': name}
        return tok

    def appendWrite(self, tok, b64):
        import base64
        st = LauncherApi._chunk_files.get(tok)
        if not st:
            return False
        st['f'].write(base64.b64decode(b64))
        return True

    def finishExport(self, folder, files, zips):
        """JS: api.finishExport(folder, [{name,token}], [{name,tokens:[...]}])
        files：直接落盘到目录；zips：用 Python 流式打成 zip（大文件也不会爆内存）。
        返回目录路径或 'error: ...'。
        """
        import shutil
        import zipfile
        try:
            if not folder or not os.path.isdir(folder):
                return 'error: 目录无效'
            # 先把所有分块写入的文件句柄关掉，否则 Windows 下无法移动 / 打包
            for st in LauncherApi._chunk_files.values():
                try:
                    st['f'].close()
                except Exception:
                    pass

            def unique(path):
                base, ext = os.path.splitext(path)
                i = 1
                while os.path.exists(path):
                    path = '%s(%d)%s' % (base, i, ext)
                    i += 1
                return path

            placed = {}
            for item in files or []:
                st = LauncherApi._chunk_files.get(item.get('token'))
                if not st:
                    continue
                name = os.path.basename(item.get('name') or st['name'])
                target = unique(os.path.join(folder, name))
                shutil.move(st['path'], target)
                placed[item.get('token')] = target

            for z in zips or []:
                zname = os.path.basename(z.get('name') or 'export.zip')
                ztarget = unique(os.path.join(folder, zname))
                with zipfile.ZipFile(ztarget, 'w', zipfile.ZIP_STORED, allowZip64=True) as zf:
                    used = set()
                    for tok in z.get('tokens') or []:
                        st = LauncherApi._chunk_files.get(tok)
                        if not st:
                            continue
                        src = placed.get(tok) or st['path']
                        if not os.path.exists(src):
                            continue
                        arc = st['name']
                        if arc in used:
                            b, e = os.path.splitext(arc)
                            n = 1
                            while arc in used:
                                arc = '%s(%d)%s' % (b, n, e)
                                n += 1
                        used.add(arc)
                        zf.write(src, arcname=arc)
            return folder
        except Exception as e:
            return 'error: %s' % e
        finally:
            for tok in list(LauncherApi._chunk_files.keys()):
                st = LauncherApi._chunk_files.pop(tok)
                try:
                    st['f'].close()
                except Exception:
                    pass
                try:
                    if os.path.exists(st['path']):
                        os.remove(st['path'])
                except Exception:
                    pass
                try:
                    os.rmdir(st['dir'])
                except Exception:
                    pass

    def exportBundle(self, files):
        """防重复入口：同一时间只允许一个目录导出对话框。"""
        if LauncherApi._export_busy:            return ''
        LauncherApi._export_busy = True
        try:
            return self._export_bundle_impl(files)
        finally:
            LauncherApi._export_busy = False

    def _export_bundle_impl(self, files):
        """JS: window.pywebview.api.exportBundle([{name, b64}, ...])
        弹一次目录选择，把所有文件写到该目录。返回目录路径或 ''。
        """
        import base64
        import webview as _wv

        if not files:
            return ''

        # 1) 优先尝试目录选择对话框
        folder = None
        try:
            dlg = getattr(_wv, 'FileDialog', None)
            folder_type = dlg.FOLDER if dlg is not None else _wv.FOLDER_DIALOG
            res = self._window.create_file_dialog(folder_type)
            if res:
                folder = res if isinstance(res, str) else res[0]
            else:
                return ''  # 用户取消
        except Exception:
            folder = None

        # 2) 对话框失败 → 退到桌面新建子文件夹
        if not folder:
            try:
                import ctypes
                buf = ctypes.create_unicode_buffer(260)
                if ctypes.windll.shell32.SHGetFolderPathW(None, 0x0010, None, 0, buf) == 0:
                    folder = buf.value
            except Exception:
                folder = ''
            if not folder:
                folder = os.path.join(os.path.expanduser('~'), 'Desktop')
            from datetime import datetime
            folder = os.path.join(folder, 'TextGrid导出_' + datetime.now().strftime('%Y%m%d_%H%M%S'))

        os.makedirs(folder, exist_ok=True)
        for f in files:
            name = f.get('name') or 'unnamed'
            # 防目录穿越
            name = os.path.basename(name)
            target = os.path.join(folder, name)
            base, ext = os.path.splitext(target)
            i = 1
            while os.path.exists(target):
                target = '%s(%d)%s' % (base, i, ext)
                i += 1
            with open(target, 'wb') as fp:
                fp.write(base64.b64decode(f.get('b64') or ''))
        return folder

    # ---------- 全屏 ----------
    def _hwnd(self):
        if getattr(self, '_hwnd_cache', 0):
            return self._hwnd_cache
        hwnd = 0
        gui = getattr(self._window, 'gui', None)
        if gui is not None:
            for attr in ('Handle', 'handle', 'Hwnd', 'hwnd'):
                h = getattr(gui, attr, None)
                if h is None:
                    continue
                try:
                    hwnd = h.ToInt64() if hasattr(h, 'ToInt64') else int(h)
                except Exception:
                    hwnd = 0
                if hwnd:
                    break
            if not hwnd:
                try:
                    hwnd = int(gui.winfo_id())
                except Exception:
                    pass
        if not hwnd:
            hwnd = self._hwnd_by_process()
        self._hwnd_cache = hwnd
        return hwnd

    @staticmethod
    def _hwnd_by_process():
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        pid = ctypes.windll.kernel32.GetCurrentProcessId()
        found = []
        ENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

        def cb(h, _):
            p = wintypes.DWORD()
            u.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value == pid and u.IsWindowVisible(h) and u.GetWindowTextLengthW(h) > 0:
                found.append(int(h))
            return True

        u.EnumWindows(ENUMPROC(cb), 0)
        return found[0] if found else 0

    def toggleFullscreen(self):
        try:
            self._toggle_fs_win32()
            return 'ok'
        except Exception as e:
            return 'error: %s' % e

    def isFullscreen(self):
        return bool(getattr(self, '_fs_on', False))

    def _toggle_fs_win32(self):
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        GWL_STYLE = -16
        WS_CAPTION = 0x00C00000
        WS_THICKFRAME = 0x00040000
        SWP_FRAMECHANGED = 0x0020
        SWP_SHOWWINDOW = 0x0040
        SWP_NOSIZE = 0x0001
        SWP_NOMOVE = 0x0002

        hwnd = self._hwnd()
        if not hwnd:
            raise RuntimeError('无法定位窗口句柄')

        if not getattr(self, '_fs_on', False):
            self._orig_style = u.GetWindowLongW(hwnd, GWL_STYLE)

            class MONITORINFO(ctypes.Structure):
                _fields_ = [('cbSize', wintypes.DWORD),
                            ('rcMonitor', wintypes.RECT),
                            ('rcWork', wintypes.RECT),
                            ('dwFlags', wintypes.DWORD)]

            hmon = u.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
            mi = MONITORINFO()
            mi.cbSize = ctypes.sizeof(MONITORINFO)
            u.GetMonitorInfoW(hmon, ctypes.byref(mi))
            r = mi.rcMonitor

            u.SetWindowLongW(hwnd, GWL_STYLE,
                             self._orig_style & ~(WS_CAPTION | WS_THICKFRAME))
            u.SetWindowPos(hwnd, 0, r.left, r.top, r.right - r.left,
                           r.bottom - r.top, SWP_FRAMECHANGED | SWP_SHOWWINDOW)
            self._fs_on = True
        else:
            u.SetWindowLongW(hwnd, GWL_STYLE, getattr(self, '_orig_style', -1409286144))
            u.SetWindowPos(hwnd, 0, 0, 0, 0, 0,
                           SWP_FRAMECHANGED | SWP_NOSIZE | SWP_NOMOVE)
            u.ShowWindow(hwnd, 9)  # SW_RESTORE
            self._fs_on = False

# ============================================================
#  入口
# ============================================================
def main():
    args = [a.lower() for a in sys.argv[1:]]
    # 默认直接进标注质检工具主界面（三栏布局）
    html_file = find_html('qa') or find_html('home')
    window_title, size = 'TextGrid 标注质检工具', (1400, 860)

    if not html_file:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk(); root.withdraw()
        idx = scan_all_html()
        msg = '找不到 HTML 文件。已扫描:\n' + \
              '\n'.join(f'  {k} → {v}' for k,v in idx.items()) + \
              f'\n\n_MEIPASS={getattr(sys,"_MEIPASS","(无)")}\nexeDir={os.path.dirname(sys.executable)}'
        messagebox.showerror('启动失败', msg); return

    print(f'[launcher] 加载: {html_file}')
    print(f'[launcher] _MEIPASS: {getattr(sys, "_MEIPASS", "(开发态)")}')

    os.environ.setdefault('WEBVIEW_EDGE', '1')

    import webview
    api = LauncherApi(None)
    w = webview.create_window(
        title=window_title, url=file_url(html_file),
        width=size[0], height=size[1], min_size=(720, 520), text_select=True,
        js_api=api,
    )
    api._window = w

    # 固定 WebView2 user data folder，确保 localStorage（主题/布局/API 配置）跨会话持久
    storage = os.path.join(
        os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'),
        'TextGridQA', 'webview_data')
    try:
        os.makedirs(storage, exist_ok=True)
    except Exception:
        storage = None

    try:
        if storage:
            try:
                webview.start(private_mode=False, storage_path=storage)
            except TypeError:
                # 旧版本 pywebview 不支持 storage_path 参数
                webview.start(private_mode=False)
        else:
            webview.start()
    except Exception as e:
        print(f'[launcher] start 失败: {e}')
        raise

if __name__ == '__main__':
    main()
