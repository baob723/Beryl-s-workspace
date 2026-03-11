# 本地开发测试环境配置指南

## 📁 环境分工

| 文件夹 | 用途 | 部署位置 |
|--------|------|----------|
| `Beryl-s-workspace/teon-crossword-bot/` | **本地开发测试** | 仅本地使用 |
| `Beryl-s-workspace/discord bot/` | **正式产品** | 部署到服务器 |

---

## ⚠️ 重要原则

**在收到进一步指令前，不要修改 `discord bot/` 文件夹内的任何内容！**

---

## 🔧 你需要完成的步骤

### 步骤 1：创建测试 Discord 机器人（约5分钟）

1. 访问 [Discord Developer Portal](https://discord.com/developers/applications)
2. 点击 **"New Application"**
3. 填写名称（如 `TeonR-Test-Bot`）
4. 进入 **Bot** 页面 → 点击 **"Add Bot"**
5. 复制 **Token**（类似 `MTQ2ODg4NjIzMzQ5MDIxNDk5Ng.GJClzu.xxxxx`）
6. 在 **Privileged Gateway Intents** 中启用：
   - ✅ Message Content Intent

### 步骤 2：创建测试服务器

1. 在 Discord 中创建一个测试服务器
2. 将测试机器人邀请进服务器：
   - Developer Portal → OAuth2 → URL Generator
   - Scopes: `bot`, `applications.commands`
   - Bot Permissions: `Administrator`（测试用）
   - 复制生成的链接，在浏览器中打开并邀请

### 步骤 3：获取服务器ID和角色ID

**开启开发者模式：**
- Discord 设置 → 高级 → 开启开发者模式

**获取服务器ID：**
- 右键点击测试服务器名称 → 复制服务器ID

**获取你的角色ID：**
- 在测试服务器中，右键点击你的角色 → 复制角色ID

### 步骤 4：填写本地配置文件

编辑 `teon-crossword-bot/.env.local` 文件：

```env
# 填入测试机器人的 Token
DISCORD_TOKEN=你的测试机器人Token

# 填入测试服务器ID
DISCORD_GUILD_ID=你的测试服务器ID

# 填入你的角色ID
DISCORD_ADMIN_ROLE_ID=你的角色ID
```

---

## 🚀 启动本地测试环境

### 启动 Bot

双击运行：
```
start_local.bat
```

或使用命令行：
```bash
set BOT_ENV=local
python bot.py
```

### 启动 Admin 后台

双击运行：
```
start_admin_local.bat
```

或使用命令行：
```bash
set BOT_ENV=local
python admin_panel.py
```

然后访问：http://127.0.0.1:5001

---

## ✅ 验证配置正确

启动 Bot 时，控制台应显示：
```
[环境] BOT_ENV=local
[配置] 使用 .env.local 配置文件
Commands synced to guild xxxxxx (guild mode)
Bot is ready!
```

**如果看到 `global mode`，说明配置未生效！**

---

## 📝 本地测试 → 服务器部署流程

```
本地修改代码
      ↓
本地测试验证（用 start_local.bat）
      ↓
确认无误后告知我
      ↓
我协助更新到 discord_bot/ 文件夹
      ↓
部署到服务器
```

---

## 🔒 安全提醒

1. **永远不要**将 `.env.local` 提交到 Git
2. **永远不要**将测试 Token 用于生产环境
3. 本地测试数据库 `crossword_local.db` 与服务器完全隔离
4. 本地 Bot 和服务器 Bot 可以同时运行，互不干扰

---

## ❓ 常见问题

**Q: 启动时提示 Token 无效？**
A: 检查 `.env.local` 中的 Token 是否完整（不要有空格或换行）

**Q: 命令不显示？**
A: 本地测试使用 `guild` 模式，命令只在测试服务器生效。检查 `DISCORD_GUILD_ID` 是否正确。

**Q: 如何停止本地测试？**
A: 直接关闭命令行窗口，或按 `Ctrl+C`

**Q: 本地测试数据会丢失吗？**
A: 数据保存在 `data/crossword_local.db`，除非你手动删除，否则会保留。

---

## 📞 需要帮助？

完成步骤 1-4 后，如果遇到问题，请告诉我：
1. 你进行到哪一步
2. 遇到了什么错误信息
