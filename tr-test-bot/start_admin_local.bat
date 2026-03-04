@echo off
chcp 65001 >nul
echo ========================================
echo  本地 Admin 后台启动脚本
echo ========================================
echo.

REM 设置环境变量为本地测试
set BOT_ENV=local

echo [环境] BOT_ENV=local
echo [地址] http://127.0.0.1:5001
echo [账号] admin
echo [密码] 见 .env.local 文件
echo.

REM 检查虚拟环境
if exist venv\Scripts\activate.bat (
    echo [信息] 激活虚拟环境...
    call venv\Scripts\activate.bat
) else (
    echo [警告] 未找到虚拟环境，使用系统 Python
)

echo.
echo [启动] 正在启动 Admin 后台...
python admin_panel.py

pause
