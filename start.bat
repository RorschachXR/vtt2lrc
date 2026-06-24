@echo off
chcp 65001 > nul
title Audio Toolkit 一键服务端
echo ==============================================
echo      Audio Toolkit VTT2LRC 及 封面处理工具
echo ==============================================
echo.

cd /d "%~dp0"

IF NOT EXIST "venv" (
    echo [首运行检测] 未发现独立环境，开始自动创建，请稍候...
    python -m venv venv
    IF %ERRORLEVEL% NEQ 0 (
        echo [致命错误] 创建虚拟环境失败。请确保您已经安装了 Python3，并已将其添加至环境变量中。
        pause
        exit /b 1
    )
    echo [状态] 虚拟环境建立成功！
)

echo [状态] 正在激活内部运行环境...
call venv\Scripts\activate.bat

echo [状态] 验证并同步缺失的依赖软件包...
pip install -r requirements.txt --disable-pip-version-check

echo.
echo ==============================================
echo [全部就绪] 本地引擎运转中，请勿关闭本黑色窗口！
echo [提示操作] 浏览器马上会自动弹出...
echo            如果未弹出，请手动在浏览器访问：
echo            http://127.0.0.1:28765
echo ==============================================

:: 后台静默等待 2 秒以确保服务器进程挂载完毕，再弹出浏览器
start /b cmd /c "ping 127.0.0.1 -n 3 >nul && start http://127.0.0.1:28765"

:: 启动 Uvicorn 主进程
uvicorn app:app --host 127.0.0.1 --port 28765
pause
