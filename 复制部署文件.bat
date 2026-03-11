@echo off
chcp 65001 >nul
echo ==========================================
echo  复制 Bot 部署文件到 discord bot 文件夹
echo ==========================================
echo.

set SOURCE=teon-crossword-bot
set DEST=discord bot

if not exist "%DEST%" (
    echo 创建目标文件夹...
    mkdir "%DEST%"
)

echo [1/6] 复制 Python 核心文件...
copy /Y "%SOURCE%\bot.py" "%DEST%\" >nul
copy /Y "%SOURCE%\admin_panel.py" "%DEST%\" >nul
copy /Y "%SOURCE%\database.py" "%DEST%\" >nul
copy /Y "%SOURCE%\config.py" "%DEST%\" >nul
copy /Y "%SOURCE%\scheduler.py" "%DEST%\" >nul
copy /Y "%SOURCE%\init_data.py" "%DEST%\" >nul
copy /Y "%SOURCE%\cleanup_commands.py" "%DEST%\" >nul
copy /Y "%SOURCE%\requirements.txt" "%DEST%\" >nul

echo [2/6] 复制文档文件...
copy /Y "%SOURCE%\README.md" "%DEST%\" >nul
copy /Y "%SOURCE%\DESIGN.md" "%DEST%\" >nul

echo [3/6] 复制模板文件夹...
if not exist "%DEST%\templates" mkdir "%DEST%\templates"
xcopy /E /I /Y "%SOURCE%\templates\*" "%DEST%\templates\" >nul

echo [4/6] 复制部署文件夹...
if not exist "%DEST%\deploy" mkdir "%DEST%\deploy"
xcopy /E /I /Y "%SOURCE%\deploy\*" "%DEST%\deploy\" >nul

echo [5/6] 创建数据文件夹...
if not exist "%DEST%\data" mkdir "%DEST%\data"

echo [6/6] 创建环境变量模板...
echo # Discord Bot Configuration > "%DEST%\trc_bot.env"
echo DISCORD_TOKEN=你的Discord Bot Token >> "%DEST%\trc_bot.env"
echo DISCORD_GUILD_ID=0 >> "%DEST%\trc_bot.env"
echo DISCORD_ADMIN_ROLE_ID=管理员角色ID >> "%DEST%\trc_bot.env"
echo. >> "%DEST%\trc_bot.env"
echo # Command Sync Mode >> "%DEST%\trc_bot.env"
echo DISCORD_COMMAND_SYNC_MODE=global >> "%DEST%\trc_bot.env"
echo. >> "%DEST%\trc_bot.env"
echo # Admin Panel Configuration >> "%DEST%\trc_bot.env"
echo ADMIN_PANEL_HOST=0.0.0.0 >> "%DEST%\trc_bot.env"
echo ADMIN_PANEL_PORT=5000 >> "%DEST%\trc_bot.env"
echo ADMIN_USERNAME=admin >> "%DEST%\trc_bot.env"
echo ADMIN_PASSWORD=设置一个强密码 >> "%DEST%\trc_bot.env"
echo SECRET_KEY=设置一个随机密钥 >> "%DEST%\trc_bot.env"
echo. >> "%DEST%\trc_bot.env"
echo # Challenge Configuration >> "%DEST%\trc_bot.env"
echo CHALLENGE_RESET_HOUR=10 >> "%DEST%\trc_bot.env"
echo CHALLENGE_RESET_MINUTE=0 >> "%DEST%\trc_bot.env"
echo TIMEZONE=Asia/Shanghai >> "%DEST%\trc_bot.env"
echo. >> "%DEST%\trc_bot.env"
echo # Game Configuration >> "%DEST%\trc_bot.env"
echo DEFAULT_REFRESH_MODE=daily >> "%DEST%\trc_bot.env"

echo.
echo ==========================================
echo  复制完成！
echo ==========================================
echo.
echo 已复制文件列表：
dir /b "%DEST%"
echo.
echo 重要提示：
echo 1. 请将 trc_bot.env 中的配置值替换为实际值
echo 2. 不要将真实的 trc_bot.env 上传到 GitHub
echo 3. 将 discord_bot 文件夹压缩后发给管理员
echo.
pause
