# Teon R Crossword Discord Bot - 完整技术文档

## 项目概述

**项目名称**: Teon: Revelation Crossword Challenge  
**项目代号**: TRC-DAILY  
**项目类型**: Discord 填字游戏活动 Bot  
**开发语言**: Python 3.10+  
**主要框架**: discord.py, Flask  
**数据库**: SQLite3

---

## 目录结构

```
Beryl-s-workspace/
├── discord_bot/                    # 正式生产环境 Bot
│   ├── bot.py                      # 主程序 - Discord Bot 逻辑
│   ├── database.py                 # 数据库操作层
│   ├── admin_panel.py              # Flask 管理后台
│   ├── config.py                   # 配置文件
│   ├── scheduler.py                # 定时任务调度器
│   ├── init_data.py                # 数据库初始化
│   ├── cleanup_commands.py         # 命令清理工具
│   ├── requirements.txt            # Python 依赖
│   ├── .gitignore                  # Git 忽略规则
│   ├── data/                       # 数据库目录
│   ├── templates/                  # Admin 面板模板
│   └── deploy/                     # 部署文档和配置
├── tr-test-bot/                    # 本地测试环境 Bot
│   └── (与 discord_bot 相同结构，独立配置)
└── PROJECT_TECHNICAL_DOCUMENTATION.md  # 本文档
```

---

## 核心功能模块

### 1. Discord Bot 模块 (bot.py)

#### 主要功能
- **多语言支持**: 简体中文(zh-CN)、繁体中文(zh-TW)、英文(en)
- **填字游戏核心逻辑**: 3级难度（简单→中等→困难）
- **容错机制**: 每关3次答错机会
- **奖励系统**: 铜/银/金三级奖励，兑换码派发
- **邀请系统**: 邀请好友获得额外挑战次数
- **排行榜**: 每日通关排行榜
- **个人资料**: 玩家进度追踪

#### Slash Commands
| 指令 | 功能 | 可见性 |
|------|------|--------|
| `/game` | 开始/继续挑战 | 仅自己 |
| `/rules` | 游戏规则说明 | 公开 |
| `/leaderboard` | 查看排行榜 | 公开 |
| `/invite` | 生成邀请码 | 公开 |
| `/join <code>` | 使用邀请码 | 公开 |
| `/profile` | 个人资料 | 仅自己 |
| `/reset_all` | [Admin] 重置所有进度 | 仅自己 |

#### 状态机设计
```
not_started → easy_in_progress → easy_completed → medium_in_progress 
→ medium_completed → hard_in_progress → completed
              ↓                    ↓                    ↓
         failed_easy          failed_medium          failed_hard
```

### 2. 数据库模块 (database.py)

#### 数据表结构

**questions (题库表)**
- id, difficulty, answer, clue, is_active, created_at, updated_at

**player_progress (玩家进度表)**
- discord_id, discord_username, challenge_date, attempt_number
- state, easy/medium/hard_question_id
- easy/medium/hard_wrong_attempts
- easy/medium/hard_start_time/completed/completion_time
- total_time, reward_code, reward_tier

**redemption_codes (兑换码表)**
- code, tier, status, imported_at
- dispensed_at, dispense_order
- claimed_discord_id, claimed_discord_username, claimed_at

**daily_questions (每日题目表)**
- date, easy/medium/hard_question_id

**player_questions (玩家专属题目表)**
- 支持 per_player 模式，每名玩家题目不同

**referrals (邀请系统表)**
- inviter_discord_id, invitee_discord_id
- invite_code, invite_date, status

**extra_attempts (额外挑战次数表)**
- discord_id, source, source_id, valid_date, used

### 3. Admin 面板模块 (admin_panel.py)

#### 功能模块
- **题库管理**: 增删改查、批量导入(CSV/JSON)
- **奖励管理**: 编辑各等级奖励内容
- **兑换码管理**: 批量导入、查看库存、导出领取记录
- **每日题目设置**: 手动/自动设置每日题目

#### 技术特性
- Flask + Flask-Login 认证
- pytz 时区转换（UTC+8）
- 模板过滤器 localtime 转换时间显示

### 4. 配置模块 (config.py)

#### 环境配置
```python
BOT_ENV=local          # 本地测试环境
BOT_ENV=production     # 生产环境
```

#### 核心常量
- **难度**: easy, medium, hard
- **奖励等级**: bronze, silver, gold
- **刷新模式**: daily, random, manual, per_player
- **状态常量**: STATE_NOT_STARTED, STATE_EASY_IN_PROGRESS, ...

### 5. 定时任务模块 (scheduler.py)

#### 功能
- 每日 10:00 AM (UTC+8) 自动刷新题目
- 支持多种刷新模式
- 后台线程运行，不阻塞 Bot

---

## 技术要点

### 1. 多次挑战机制
- 玩家每日基础 1 次挑战机会
- 通过邀请好友可获得额外挑战次数
- 第二次挑战使用不同题目（统一模式下也使用不同题目）

### 2. 题目刷新模式
| 模式 | 说明 |
|------|------|
| daily | 每日统一题目（所有玩家相同） |
| random | 定时随机刷新 |
| manual | 手动刷新 |
| per_player | 每名玩家题目不同 |

### 3. 答案验证逻辑
```python
# 去除空格后比较（不区分大小写）
correct_answer = question['answer'].upper().replace(' ', '')
user_answer = answer.upper().replace(' ', '')
```

### 4. 防重复领取机制
```python
existing_code = progress.get('reward_code')
if existing_code:
    # 已领取过，显示之前的兑换码
    return
```

### 5. 时区处理
- 数据库使用 UTC 时间存储
- 显示时通过 localtime 过滤器转换为 UTC+8
- 重置时间：每日 10:00 AM (UTC+8)

---

## 部署架构

### 生产环境 (discord_bot)
- **Bot Token**: 使用正式 Bot Application
- **Command Sync**: global 模式（1-2 小时生效）
- **数据库**: 独立数据库文件
- **Admin 面板**: 可配置端口（默认 5000）

### 测试环境 (tr-test-bot)
- **Bot Token**: 使用测试 Bot Application
- **Command Sync**: guild 模式（即时生效）
- **数据库**: 独立数据库文件（crossword_local.db）
- **Admin 面板**: 端口 5001（避免冲突）

### 环境变量配置
```env
# Discord
DISCORD_TOKEN=your_bot_token
DISCORD_GUILD_ID=your_guild_id
DISCORD_ADMIN_ROLE_ID=admin_role_id
DISCORD_COMMAND_SYNC_MODE=global|guild

# Admin Panel
ADMIN_PANEL_HOST=127.0.0.1
ADMIN_PANEL_PORT=5000|5001
ADMIN_USERNAME=admin
ADMIN_PASSWORD=secure_password
SECRET_KEY=your_secret_key

# Database (测试环境)
DATABASE_PATH=./data/crossword_local.db

# Challenge
CHALLENGE_RESET_HOUR=10
CHALLENGE_RESET_MINUTE=0
TIMEZONE=Asia/Shanghai
```

---

## 开发规范

### 代码风格
- Python PEP 8 规范
- 使用类型提示（可选）
- 函数文档字符串

### 数据库操作
- 使用参数化查询防止 SQL 注入
- 事务操作后必须 commit
- 关闭连接使用 close() 方法

### Discord 交互
- 超时处理（timeout）
- defer() 防止 3 秒超时
- ephemeral 仅自己可见，公开消息所有人可见

### 错误处理
- try-except 包裹关键逻辑
- 打印详细错误日志
- 用户友好的错误提示

---

## 扩展开发指南

### 添加新 Command
```python
@client.tree.command(name="newcmd", description="Description")
async def new_command(interaction: discord.Interaction):
    await interaction.response.send_message("Hello!")
```

### 添加新状态
1. 在 config.py 添加状态常量
2. 在 bot.py 状态机添加转换逻辑
3. 更新数据库保存逻辑

### 添加新游戏模式
1. 在 config.py 添加模式常量
2. 在 database.py 添加题目获取逻辑
3. 在 scheduler.py 添加调度逻辑

---

## 故障排查

### 常见问题

**Bot 无响应**
- 检查 Token 是否正确
- 检查 intents 设置
- 查看日志输出

**命令不显示**
- 检查 sync 模式（guild/global）
- global 模式需要等待 1-2 小时
- 使用 cleanup_commands.py 清理重复命令

**数据库锁定**
- SQLite 不支持多线程写入
- 确保单线程访问或加锁机制

**Admin 面板无法访问**
- 检查端口是否被占用
- 检查防火墙设置
- 确认 Flask 正确启动

---

## 版本历史

- **v1.0** - 基础填字游戏功能
- **v1.1** - 添加邀请系统
- **v1.2** - 添加多次挑战机制
- **v1.3** - 修复重复领取等 Bug
- **v1.4** - 优化 Admin 面板时区显示

---

## 联系方式

- **GitHub**: https://github.com/beryl007/Beryl-s-workspace
- **项目路径**: `discord_bot/` (正式) / `tr-test-bot/` (测试)

---

*本文档最后更新: 2026-03-04*
