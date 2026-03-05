# Discord Bot 更新指南（给管理员）

## 更新说明
从 Git 仓库拉取最新代码并更新服务器上的 Discord Bot。

---

## 更新步骤

### 1. 进入项目目录

```bash
cd /path/to/discord-bot
```

### 2. 备份当前代码（可选但建议）

```bash
cp -r . ../discord-bot-backup-$(date +%Y%m%d)
```

### 3. 拉取最新代码

```bash
git pull origin main
```

如果遇到冲突，先保存本地修改，再强制更新：

```bash
# 方式1：保存本地修改后更新
git stash
git pull origin main
git stash pop

# 方式2：强制覆盖本地代码（谨慎使用）
git fetch origin
git reset --hard origin/main
```

### 4. 更新 Python 依赖（如有变化）

```bash
pip install -r requirements.txt --upgrade
```

### 5. 重启 Bot 服务

根据部署方式选择对应命令：

**方式A：使用 systemd**
```bash
sudo systemctl restart discord-bot
```

**方式B：使用 Docker**
```bash
docker-compose down
docker-compose up -d --build
```

**方式C：直接运行（screen/tmux）**
```bash
# 先停止原来的进程
pkill -f "python bot.py"

# 重新启动（在 screen 或 tmux 会话中）
python bot.py
```

---

## 重要提示

| 项目 | 说明 |
|------|------|
| 数据库文件 | `data/crossword.db` 不会被覆盖（在 `.gitignore` 中） |
| 环境变量 | `.env` 和 `trc_bot.env` 不会被覆盖（在 `.gitignore` 中） |
| 配置文件 | 如果修改了 `config.py`，可能需要手动检查是否有冲突 |

---

## 验证更新

1. 检查 Bot 是否正常启动，无报错
2. 在 Discord 测试 `/game` 等指令
3. 检查 Admin 后台是否正常访问

---

## 回滚（如更新后有问题）

```bash
# 恢复到备份
cd /path/to/discord-bot
cp -r ../discord-bot-backup-YYYYMMDD/* .
```

---

## 仓库地址

```
https://github.com/beryl007/Beryl-s-workspace.git
```

代码位于仓库内的 `discord bot/` 文件夹中。

## Admin 面板地址

```
http://discordbotadmin.lakoo.net:5000/
```
