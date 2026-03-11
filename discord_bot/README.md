# Teon R Crossword Discord Bot

Teon: Revelation Discord 填字游戏活动 Bot

## 项目结构

```
teon-crossword-bot/
├── bot.py                 # Discord Bot 主程序
├── admin_panel.py         # 管理员后台面板 (Flask)
├── database.py            # 数据库操作模块
├── scheduler.py           # 定时任务（每日更新题目）
├── init_data.py           # 初始化题库数据
├── config.py              # 配置文件
├── requirements.txt       # Python 依赖
├── .env.example           # 环境变量示例
├── DESIGN.md              # 设计方案文档
├── README.md              # 本文件
├── data/                  # 数据存储目录（自动创建）
│   └── crossword.db       # SQLite 数据库
└── templates/             # 管理员后台模板
    ├── base.html
    ├── login.html
    ├── dashboard.html
    ├── questions/
    ├── rewards/
    ├── codes/
    └── daily/
```

## 功能特性

### 玩家功能
- `/crossword` - 开始每日填字挑战
- `/crossword_leaderboard` - 查看今日排行榜
- `/crossword_rules` - 查看游戏规则
- 三级难度：Easy → Medium → Hard（必须按顺序完成）
- 每级 3 次容错机会
- 可随时退出领取当前等级奖励
- 完成高难度可进入排行榜（按用时排名）

### 管理员功能
- 题库管理：增删改查题目、批量导入
- 奖励内容管理：编辑玩家可见的奖励描述
- 兑换码管理：批量导入、查看库存、导出领取记录
- 每日题目设置：手动设置或自动随机

## 奖励等级

| 通关情况 | 奖励等级 |
|---------|---------|
| 低难度失败 | 无奖励 |
| 低难度成功 + 退出/中难度失败 | 铜级 (Bronze) |
| 中难度成功 + 退出/高难度失败 | 银级 (Silver) |
| 全部通关 | 金级 (Gold) |

## 安装步骤

### 1. 安装 Python 依赖

```bash
cd teon-crossword-bot
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
copy .env.example .env
# 编辑 .env 文件，填入你的配置
```

### 3. 初始化题库数据

```bash
python init_data.py
```

### 4. 启动服务

启动 Discord Bot：
```bash
python bot.py
```

启动管理员后台（另一个终端）：
```bash
python admin_panel.py
```

启动定时任务（可选，用于自动更新每日题目）：
```bash
python scheduler.py
```

## 需要你操作的部分

### 1. 创建 Discord Bot 应用

**详细步骤：**

1. 访问 [Discord Developer Portal](https://discord.com/developers/applications)
2. 点击 "New Application"
3. 输入应用名称（例如：Teon R Crossword）
4. 进入 "Bot" 页面，点击 "Add Bot"
5. 在 Bot 页面：
   - 复制 **Token**（这是 `DISCORD_TOKEN`）
   - 开启以下权限：
     - Send Messages
     - Send Messages in Threads
     - Create Public Threads
     - Embed Links
     - Attach Files
     - Read Message History
     - Use Slash Commands
6. 进入 "OAuth2" → "URL Generator"：
   - Scopes: 勾选 `bot` 和 `applications.commands`
   - Bot Permissions: 选择以上相同权限
   - 复制生成的 URL，在浏览器中打开，邀请 Bot 进入你的服务器

### 2. 获取 Discord Guild ID

1. 在 Discord 中开启开发者模式（设置 → 高级设置 → 开发者模式）
2. 右键点击你的服务器名称，选择 "复制服务器 ID"
3. 这就是 `DISCORD_GUILD_ID`

### 3. 获取 Admin Role ID（可选）

1. 在服务器中创建一个管理员角色
2. 右键点击角色，选择 "复制角色 ID"
3. 这就是 `DISCORD_ADMIN_ROLE_ID`

### 4. 配置 .env 文件

```env
# Discord Bot Configuration
DISCORD_TOKEN=你的Discord Bot Token
DISCORD_GUILD_ID=你的服务器ID
DISCORD_ADMIN_ROLE_ID=管理员角色ID（可选）

# Admin Panel Configuration
ADMIN_PANEL_HOST=127.0.0.1
ADMIN_PANEL_PORT=5000
ADMIN_USERNAME=admin
ADMIN_PASSWORD=设置一个安全密码
SECRET_KEY=随机字符串（用于加密session）

# Challenge Configuration
CHALLENGE_RESET_HOUR=10
CHALLENGE_RESET_MINUTE=0
TIMEZONE=Asia/Shanghai
```

### 5. 导入兑换码

在管理员后台 (`http://127.0.0.1:5000`)：
1. 登录管理员账户
2. 进入 "兑换码管理" → "导入兑换码"
3. 选择奖励等级（Bronze/Silver/Gold）
4. 粘贴或上传兑换码列表

**兑换码格式建议：**
```
TRC-B-XXXXXX  (铜级)
TRC-S-XXXXXX  (银级)
TRC-G-XXXXXX  (金级)
```

### 6. 设置每日题目（可选）

如果不手动设置，系统会在每天 10:00 自动随机选择题目。

如需手动设置：
1. 进入管理员后台
2. 点击 "每日题目"
3. 为每个难度选择一道题目

## 管理员后台使用说明

### 访问地址
```
http://127.0.0.1:5000
```

### 默认登录
- 用户名：`admin`（可在 .env 中修改）
- 密码：你在 .env 中设置的 `ADMIN_PASSWORD`

### 功能模块

#### 1. 题库管理
- 查看所有题目
- 添加/编辑/删除题目
- 批量导入题目（支持 CSV/JSON）

**导入格式示例：**
```csv
difficulty,answer,clue
easy,Soldier Ant,A weak insect found in Promise Island South
medium,Orc Fighter,Elite warrior among the green-skinned
hard,Death Knight,Fallen warrior bound by dark magic
```

#### 2. 奖励内容
- 编辑各等级的奖励显示内容
- 这些内容是玩家在游戏中看到的

#### 3. 兑换码管理
- 查看各等级兑换码库存
- 批量导入兑换码
- 导出领取记录（CSV格式）
- 查看谁领取了哪个兑换码

#### 4. 每日题目
- 手动设置今天的三道题目
- 如不设置，系统会自动随机选择

## 游戏流程

```
玩家输入 /crossword
    ↓
显示开始界面（每日1次挑战机会）
    ↓
开始低难度（3次容错）
    ├─ 失败 → 无奖励，结束
    └─ 成功 → 可选择继续或领取铜级奖励
                    ↓
            选择继续
                    ↓
            开始中等难度（3次容错）
                ├─ 失败 → 获得铜级奖励
                └─ 成功 → 可选择继续或领取银级奖励
                                ↓
                        选择继续
                                ↓
                        开始高难度（3次容错）
                            ├─ 失败 → 获得银级奖励
                            └─ 成功 → 获得金级奖励 + 进入排行榜
```

## 数据库说明

使用 SQLite 存储所有数据，数据库文件位于 `data/crossword.db`

### 主要数据表
- `questions` - 题库
- `daily_questions` - 每日题目记录
- `player_progress` - 玩家进度
- `redemption_codes` - 兑换码
- `rewards` - 奖励内容配置

## 备份建议

定期备份以下文件：
```
data/crossword.db          # 数据库
.env                       # 配置文件
templates/                 # 模板文件（如有修改）
```

## 故障排查

### Bot 无法启动
- 检查 `DISCORD_TOKEN` 是否正确
- 检查是否已邀请 Bot 进入服务器

### 无法访问管理员后台
- 检查端口 5000 是否被占用
- 尝试修改 `ADMIN_PANEL_PORT` 为其他端口（如 8080）

### 兑换码库存不足
- 在管理员后台导入更多兑换码
- 当库存少于 100 个时，建议及时补充

## 技术支持

如有问题，请检查：
1. Python 版本 >= 3.8
2. 所有依赖已正确安装
3. .env 文件配置正确
4. Discord Bot 权限已正确设置
