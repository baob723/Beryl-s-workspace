#!/bin/bash

# Teon R Mini Game Bot - Linux 部署脚本
# 适用于 Ubuntu/Debian/CentOS/RHEL 系统

set -e

BOT_DIR="/opt/teonr-bot"
SERVICE_NAME="teonr-bot"
USER_NAME="teonr"

echo "=========================================="
echo "  Teon R Mini Game Bot 部署脚本"
echo "=========================================="

# 检查是否以root运行
if [ "$EUID" -ne 0 ]; then
    echo "请使用 sudo 运行此脚本"
    exit 1
fi

# 检测系统类型
if [ -f /etc/os-release ]; then
    . /etc/os-release
    OS=$NAME
else
    echo "无法检测操作系统类型"
    exit 1
fi

echo "检测到操作系统: $OS"

# 安装依赖
echo "[1/7] 安装系统依赖..."
if [[ "$OS" == *"Ubuntu"* ]] || [[ "$OS" == *"Debian"* ]]; then
    apt-get update
    apt-get install -y python3 python3-pip python3-venv git screen sqlite3
elif [[ "$OS" == *"CentOS"* ]] || [[ "$OS" == *"Red Hat"* ]] || [[ "$OS" == *"Fedora"* ]]; then
    yum update -y
    yum install -y python3 python3-pip git screen sqlite3
else
    echo "不支持的操作系统，请手动安装 Python 3.8+ 和 pip"
    exit 1
fi

# 创建用户
echo "[2/7] 创建运行用户..."
if ! id "$USER_NAME" &>/dev/null; then
    useradd -r -s /bin/false -d "$BOT_DIR" "$USER_NAME"
fi

# 创建目录
echo "[3/7] 创建安装目录..."
mkdir -p "$BOT_DIR"
mkdir -p "$BOT_DIR/data"
mkdir -p "$BOT_DIR/logs"

# 如果当前目录有代码，复制过去
if [ -f "bot.py" ]; then
    echo "复制当前目录代码到 $BOT_DIR..."
    cp -r . "$BOT_DIR/"
else
    echo "[4/7] 从 Git 克隆代码..."
    cd /tmp
    git clone https://github.com/beryl007/Beryl-s-workspace.git teonr-temp
    cp -r teonr-temp/teon-crossword-bot/* "$BOT_DIR/"
    rm -rf teonr-temp
fi

# 设置权限
echo "[5/7] 设置权限..."
chown -R "$USER_NAME:$USER_NAME" "$BOT_DIR"
chmod +x "$BOT_DIR/bot.py"
chmod +x "$BOT_DIR/admin_panel.py"
chmod +x "$BOT_DIR/scheduler.py"

# 创建 Python 虚拟环境
echo "[6/7] 创建 Python 虚拟环境..."
cd "$BOT_DIR"
sudo -u "$USER_NAME" python3 -m venv venv
sudo -u "$USER_NAME" "$BOT_DIR/venv/bin/pip" install --upgrade pip
sudo -u "$USER_NAME" "$BOT_DIR/venv/bin/pip" install -r requirements.txt

# 创建 systemd 服务文件
echo "[7/7] 创建系统服务..."
cat > /etc/systemd/system/${SERVICE_NAME}.service << 'EOF'
[Unit]
Description=Teon R Mini Game Discord Bot
After=network.target

[Service]
Type=simple
User=teonr
Group=teonr
WorkingDirectory=/opt/teonr-bot
Environment=PATH=/opt/teonr-bot/venv/bin
Environment=PYTHONPATH=/opt/teonr-bot
EnvironmentFile=/opt/teonr-bot/trc_bot.env
ExecStart=/opt/teonr-bot/venv/bin/python /opt/teonr-bot/bot.py
Restart=always
RestartSec=10
StandardOutput=append:/opt/teonr-bot/logs/bot.log
StandardError=append:/opt/teonr-bot/logs/bot-error.log

[Install]
WantedBy=multi-user.target
EOF

# 创建管理后台服务（可选）
cat > /etc/systemd/system/${SERVICE_NAME}-admin.service << 'EOF'
[Unit]
Description=Teon R Mini Game Admin Panel
After=network.target teonr-bot.service

[Service]
Type=simple
User=teonr
Group=teonr
WorkingDirectory=/opt/teonr-bot
Environment=PATH=/opt/teonr-bot/venv/bin
Environment=PYTHONPATH=/opt/teonr-bot
EnvironmentFile=/opt/teonr-bot/trc_bot.env
ExecStart=/opt/teonr-bot/venv/bin/python /opt/teonr-bot/admin_panel.py
Restart=always
RestartSec=10
StandardOutput=append:/opt/teonr-bot/logs/admin.log
StandardError=append:/opt/teonr-bot/logs/admin-error.log

[Install]
WantedBy=multi-user.target
EOF

# 重载 systemd
systemctl daemon-reload

echo ""
echo "=========================================="
echo "  部署完成！"
echo "=========================================="
echo ""
echo "安装路径: $BOT_DIR"
echo ""
echo "接下来请执行以下操作："
echo ""
echo "1. 编辑配置文件:"
echo "   sudo nano $BOT_DIR/trc_bot.env"
echo ""
echo "2. 启动 Bot 服务:"
echo "   sudo systemctl start $SERVICE_NAME"
echo "   sudo systemctl enable $SERVICE_NAME"
echo ""
echo "3. （可选）启动管理后台:"
echo "   sudo systemctl start ${SERVICE_NAME}-admin"
echo "   sudo systemctl enable ${SERVICE_NAME}-admin"
echo ""
echo "4. 查看日志:"
echo "   sudo journalctl -u $SERVICE_NAME -f"
echo "   或 tail -f $BOT_DIR/logs/bot.log"
echo ""
echo "常用命令:"
echo "   sudo systemctl start|stop|restart|status $SERVICE_NAME"
echo "   sudo systemctl start|stop|restart|status ${SERVICE_NAME}-admin"
echo ""
