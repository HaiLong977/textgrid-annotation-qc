@echo off
chcp 65001 >nul
setlocal

REM ============================================================
REM  TextGrid 标注质检工具 — 一键打包脚本
REM  产物: output\installer\TextGrid标注质检工具_Setup.exe
REM ============================================================

set "ROOT=%~dp0"
set "APP_NAME=TextGrid标注质检工具"
set "APP_ID=TextGrid.QA.Tool"
set "DIST=%ROOT%dist"
set "BUILD=%ROOT%build_app"
set "OUTPUT=%ROOT%output\installer"
set "HTML_SRC=%ROOT%TextGrid标注质检工具-1120修改版.html"
set "HTML_DST=%ROOT%app\index.html"

echo.
echo ====== Step 1: 准备资源 ======
if exist "%ROOT%app" rd /s /q "%ROOT%app"
mkdir "%ROOT%app"
copy "%HTML_SRC%" "%HTML_DST%" >nul 2>&1 || (echo [X] HTML 文件未找到! & pause & exit /b 1)
echo   HTML 已复制到 app\index.html

echo.
echo ====== Step 2: 清理旧的 PyInstaller 产物 ======
if exist "%DIST%" rd /s /q "%DIST%"
if exist "%BUILD%" rd /s /q "%BUILD%"
if exist "%ROOT%launcher.spec" del "%ROOT%launcher.spec"

echo.
echo ====== Step 3: PyInstaller 打包 ======
python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --onefile ^
  --windowed ^
  --name "%APP_NAME%" ^
  --add-data "app;app" ^
  "%ROOT%launcher.py"
if errorlevel 1 (echo [X] PyInstaller 打包失败 & pause & exit /b 1)

echo.
echo ====== Step 4: 验证 exe ======
if not exist "%DIST%\%APP_NAME%.exe" (echo [X] exe 未生成 & pause & exit /b 1)
echo   exe 大小:
for %%F in ("%DIST%\%APP_NAME%.exe") do echo   %%~zF bytes (%%~zF KB)

echo.
echo ====== Step 5: 准备 Inno Setup 安装包 ======
if not exist "%OUTPUT%" mkdir "%OUTPUT%"

REM 写入 setup.iss（运行时生成，路径用 % 变量）
set "ISS=%ROOT%setup.iss"

echo #define MyAppName "%APP_NAME%" > "%ISS%"
echo #define MyAppVersion "3.1.0" >> "%ISS%"
echo #define MyAppPublisher "QA Tools" >> "%ISS%"
echo #define MyAppExeName "%APP_NAME%.exe" >> "%ISS%"
echo #define MyAppID "%APP_ID%" >> "%ISS%"
echo #define MyAppSource "%DIST%\%APP_NAME%.exe" >> "%ISS%"
echo #define MyAppOutputDir "%OUTPUT%" >> "%ISS%"
echo. >> "%ISS%"
echo [Setup] >> "%ISS%"
echo AppId={%%%%MyAppID%%%} >> "%ISS%"
echo AppName={%%%%MyAppName%%%} >> "%ISS%"
echo AppVersion={%%%%MyAppVersion%%%} >> "%ISS%"
echo AppPublisher={%%%%MyAppPublisher%%%} >> "%ISS%"
echo DefaultDirName={autopf}\{%%%%MyAppName%%%} >> "%ISS%"
echo DefaultGroupName={%%%%MyAppName%%%} >> "%ISS%"
echo OutputDir={%%%%MyAppOutputDir%%%} >> "%ISS%"
echo OutputBaseFilename={%%%%MyAppName%%%}_Setup >> "%ISS%"
echo Compression=lzma2/ultra64 >> "%ISS%"
echo SolidCompression=yes >> "%ISS%"
echo WizardStyle=modern >> "%ISS%"
echo UninstallDisplayIcon={app}\{%%%%MyAppExeName%%%} >> "%ISS%"
echo. >> "%ISS%"
echo [Tasks] >> "%ISS%"
echo Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加图标:"; Flags: unchecked >> "%ISS%"
echo Name: "startmenuicon"; Description: "创建开始菜单快捷方式"; GroupDescription: "附加图标:"; Flags: checkedonce >> "%ISS%"
echo Name: "autostart"; Description: "开机自动启动"; GroupDescription: "启动选项:"; Flags: unchecked >> "%ISS%"
echo. >> "%ISS%"
echo [Files] >> "%ISS%"
echo Source: "{%%%%MyAppSource%%%}"; DestDir: "{app}"; Flags: ignoreversion >> "%ISS%"
echo. >> "%ISS%"
echo [Icons] >> "%ISS%"
echo Name: "{group}\{%%%%MyAppName%%%}"; Filename: "{app}\{%%%%MyAppExeName%%%}" >> "%ISS%"
echo Name: "{group}\卸载 {%%%%MyAppName%%%}"; Filename: "{uninstallexe}" >> "%ISS%"
echo Name: "{autodesktop}\{%%%%MyAppName%%%}"; Filename: "{app}\{%%%%MyAppExeName%%%}"; Tasks: desktopicon >> "%ISS%"
echo. >> "%ISS%"
echo [Registry] >> "%ISS%"
echo Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "{%%%%MyAppName%%%}"; ValueData: """{app}\{%%%%MyAppExeName%%%}"""; Tasks: autostart; Flags: uninsdeletevalue >> "%ISS%"
echo. >> "%ISS%"
echo [Run] >> "%ISS%"
echo Filename: "{app}\{%%%%MyAppExeName%%%}"; Description: "立即运行 {%%%%MyAppName%%%}"; Flags: nowait postinstall skipifsilent >> "%ISS%"

echo.
echo ====== Step 6: Inno Setup 编译 ======
set "ISCC=C:\Program Files (x86)\Inno Setup 7\ISCC.exe"
if not exist "%ISCC%" set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=C:\Program Files\Inno Setup 7\ISCC.exe"
if not exist "%ISCC%" set "ISCC=C:\Program Files\Inno Setup 6\ISCC.exe"

if not exist "%ISCC%" (
  echo [X] Inno Setup ISCC.exe 未找到
  echo     请安装 Inno Setup 后重试，或手动编译 setup.iss
  pause
  exit /b 1
)

echo   使用: "%ISCC%"
"%ISCC%" "%ISS%"
if errorlevel 1 (echo [X] Inno Setup 编译失败 & pause & exit /b 1)

echo.
echo ====== 完成 ======
echo.
echo 安装包位置: %OUTPUT%\
dir /b "%OUTPUT%"
echo.
pause
