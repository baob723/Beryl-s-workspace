# Git 推送操作指南

## 前置操作（必须先做）

### 1. 停止 Bot
在 Windows PowerShell 中执行：
```powershell
taskkill /F /IM python.exe
```

### 2. 重命名本地测试文件夹
将 `teon-crossword-bot` 重命名为 `tr-test-bot`：
```powershell
cd "C:\Users\baob7\Github\Beryl-s-workspace"
Rename-Item -Path "teon-crossword-bot" -NewName "tr-test-bot"
```

---

## Git 推送步骤

### 步骤 1：初始化 Git 仓库（如果尚未初始化）

```powershell
cd "C:\Users\baob7\Github\Beryl-s-workspace"

# 如果还没有 .git 文件夹，初始化仓库
git init

# 配置用户信息（如果尚未配置）
git config user.name "beryl007"
git config user.email "你的邮箱@example.com"
```

### 步骤 2：添加远程仓库

```powershell
git remote add origin https://github.com/beryl007/Beryl-s-workspace.git
```

### 步骤 3：创建 .gitignore（排除 env 文件）

确保两个文件夹都有 .gitignore 文件：
- `tr-test-bot/.gitignore` （已创建）
- `discord bot/.gitignore` （已创建）

### 步骤 4：添加文件到 Git

```powershell
# 添加 tr-test-bot 文件夹
git add tr-test-bot/

# 添加 discord bot 文件夹
git add "discord bot/"

# 检查状态（确保没有 env 文件被添加）
git status
```

**确认：** 在 `git status` 输出中，**不应该**看到：
- ❌ `.env`
- ❌ `.env.local`
- ❌ `tr_bot.env`

### 步骤 5：提交更改

```powershell
git commit -m "更新 Teon R Mini Game Bot

- 修复批量导入题目功能
- 修复批量导入兑换码功能
- 修复 /reset_all 超时问题
- 修复重复领取兑换码问题
- 修复领取奖励后可继续答题的问题
- 修复答案与题目不匹配问题
- 添加后台时区转换（UTC+8）
- /rules /invite /join /leaderboard 改为全部可见
- 集成 scheduler 到 bot.py，无需单独启动
"
```

### 步骤 6：推送到 GitHub

```powershell
# 推送到 main 分支
git push -u origin main
```

如果提示分支不存在，先创建 main 分支：
```powershell
git branch -M main
git push -u origin main
```

---

## 验证推送成功

访问 https://github.com/beryl007/Beryl-s-workspace 确认：
- [ ] `tr-test-bot/` 文件夹存在
- [ ] `discord bot/` 文件夹存在
- [ ] 没有 env 文件被提交

---

## 如果推送遇到问题

### 问题 1：权限拒绝
```powershell
# 使用 HTTPS 认证，输入用户名和 Token
git remote set-url origin https://github.com/beryl007/Beryl-s-workspace.git
git push
# 提示输入密码时，使用 GitHub Personal Access Token
```

### 问题 2：文件冲突
```powershell
# 先拉取远程更改
git pull origin main --rebase

# 然后再推送
git push
```

### 问题 3：不想提交的 env 文件已经在 git 中
```powershell
# 从 git 中移除（但保留本地文件）
git rm --cached tr-test-bot/.env
git rm --cached "discord bot/.env"
git rm --cached tr-test-bot/trc_bot.env

# 提交更改
git commit -m "Remove env files from git"
git push
```

---

## 文件说明

### tr-test-bot/ （本地测试环境）
- 包含 `.env.local` 和启动脚本
- 使用端口 5001
- 使用 guild 模式（快速同步）

### discord bot/ （正式生产环境）
- 不包含 env 文件（需要手动上传）
- 使用端口 5000
- 使用 global 模式

### 两个文件夹共有的核心文件
- `bot.py` - Discord Bot 主程序
- `admin_panel.py` - 管理后台
- `database.py` - 数据库操作
- `config.py` - 配置文件
- `scheduler.py` - 定时任务
- `requirements.txt` - Python 依赖
- `templates/` - 网页模板

---

## 服务器部署时

管理员需要从 Git 拉取 `discord bot/` 文件夹，然后：
1. 创建 `trc_bot.env` 文件（从安全渠道获取）
2. 安装依赖：`pip install -r requirements.txt`
3. 启动服务：`python bot.py` 和 `python admin_panel.py`
