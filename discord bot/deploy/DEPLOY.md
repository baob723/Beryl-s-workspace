# Teon R Mini Game Bot - 部署指南

## 概述

本文档提供将 Bot 部署到 Linux 服务器的详细步骤。

## 系统要求

- **操作系统**: Ubuntu 20.04+, Debian 11+, CentOS 8+, 或其他 Linux 发行版
- **Python**: 3.8 或更高版本
- **内存**: 至少 512MB RAM（推荐 1GB）
- **磁盘**: 至少 1GB 可用空间
- **网络**: 需要访问 Discord API（端口 443）

## 部署方式

### 方式一：使用自动部署脚本（推荐）

#### 1. 准备服务器

登录到你的 Linux 服务器：

```bash
ssh user@your-server-ip
```

#### 2. 上传代码

将代码上传到服务器（在本地执行）：

```bash
# 使用 scp
scp -r teon-crossword-bot user@your-server-ip:/tmp/

# 或使用 git 克隆
ssh user@your-server-ip "git clone https://github.com/beryl007/Beryl-s-workspace.git /tmp/teonr"
```

#### 3. 运行部署脚本

```bash
cd /tmp/teon-crossword-bot  # 或 /tmp/teonr/teon-crossword-bot
sudo bash deploy/install.sh
```

脚本会自动完成以下操作：
- 安装 Python 3 和依赖
- 创建运行用户和目录
- 创建 systemd 服务
- 设置文件权限

#### 4. 配置环境变量

```bash
sudo nano /opt/teonr-bot/trc_bot.env
```

确保以下配置正确：

```env
DISCORD_TOKEN=你的Discord Bot Token
DISCORD_GUILD_ID=你的Discord服务器ID（可选，用于测试）
DISCORD_ADMIN_ROLE_ID=管理员角色ID
```

#### 5. 启动服务

```bash
# 启动 Bot
sudo systemctl start teonr-bot
sudo systemctl enable teonr-bot

# 启动管理后台（可选）
sudo systemctl start teonr-bot-admin
sudo systemctl enable teonr-bot-admin

# 查看状态
sudo systemctl status teonr-bot
```

---

### 方式二：手动部署

#### 1. 安装依赖

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y python3 python3-pip python3-venv git sqlite3

# CentOS/RHEL
sudo yum update
sudo yum install -y python3 python3-pip git sqlite3
```

#### 2. 创建目录和用户

```bash
sudo mkdir -p /opt/teonr-bot
sudo useradd -r -s /bin/false -d /opt/teonr-bot teonr
```

#### 3. 上传代码

```bash
cd /opt/teonr-bot
sudo git clone https://github.com/beryl007/Beryl-s-workspace.git .
# 或手动复制文件
```

#### 4. 创建虚拟环境

```bash
sudo python3 -m venv /opt/teonr-bot/venv
sudo /opt/teonr-bot/venv/bin/pip install -r requirements.txt
```

#### 5. 配置服务

创建 `/etc/systemd/system/teonr-bot.service`：

```ini
[Unit]
Description=Teon R Mini Game Discord Bot
After=network.target

[Service]
Type=simple
User=teonr
Group=teonr
WorkingDirectory=/opt/teonr-bot
Environment=PATH=/opt/teonr-bot/venv/bin
EnvironmentFile=/opt/teonr-bot/trc_bot.env
ExecStart=/opt/teonr-bot/venv/bin/python /opt/teonr-bot/bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

#### 6. 启动服务

```bash
sudo systemctl daemon-reload
sudo systemctl start teonr-bot
sudo systemctl enable teonr-bot
```

---

### 方式三：Docker 部署（推荐有经验用户）

#### 1. 安装 Docker

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
# 重新登录或执行: newgrp docker
```

#### 2. 部署

```bash
cd /path/to/teon-crossword-bot/deploy

# 使用 docker-compose
docker-compose up -d

# 查看日志
docker-compose logs -f teonr-bot
```

---

## 验证部署

### 检查 Bot 是否在线

1. 在 Discord 中查看 Bot 是否显示为在线
2. 尝试使用 `/game` 命令

### 查看日志

```bash
# 使用 journalctl
sudo journalctl -u teonr-bot -f

# 或查看日志文件
sudo tail -f /opt/teonr-bot/logs/bot.log
```

### 管理后台访问

如果部署了管理后台，访问地址：

```
http://discordbotadmin.lakoo.net:5000/
```

**注意**：Admin 面板仅支持 HTTP，如需 HTTPS 请使用 Nginx 反向代理。

---

## 维护命令

```bash
# 重启 Bot
sudo systemctl restart teonr-bot

# 停止 Bot
sudo systemctl stop teonr-bot

# 查看状态
sudo systemctl status teonr-bot

# 查看最近日志
sudo journalctl -u teonr-bot --since "1 hour ago"

# 备份数据库
sudo cp /opt/teonr-bot/data/crossword.db /backup/crossword-$(date +%Y%m%d).db
```

---

## 故障排查

### Bot 无法启动

1. 检查 Token 是否正确：`sudo cat /opt/teonr-bot/trc_bot.env | grep DISCORD_TOKEN`
2. 检查日志：`sudo journalctl -u teonr-bot -n 50`
3. 检查权限：`sudo ls -la /opt/teonr-bot/`

### 命令不显示

1. 在 Discord Developer Portal 中检查 Bot 的 OAuth2 URL 是否包含 `applications.commands` 权限
2. 重新邀请 Bot 到服务器

### 数据库错误

1. 检查目录权限：`sudo chown -R teonr:teonr /opt/teonr-bot/data`
2. 初始化数据库：`sudo -u teonr /opt/teonr-bot/venv/bin/python /opt/teonr-bot/init_data.py`

---

## 安全建议

1. **使用防火墙**：仅开放必要的端口（如 5000 用于管理后台）
2. **配置 HTTPS**：使用 Nginx + Let's Encrypt 为管理后台配置 HTTPS
3. **定期备份**：设置定时任务自动备份数据库
4. **更新系统**：定期运行 `sudo apt update && sudo apt upgrade`

---

## 联系支持

如有问题，请联系开发团队或查看 GitHub Issues。
