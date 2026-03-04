# Teon: Revelation Discord 填字游戏活动设计方案

## 一、游戏命名

### 主标题（玩家可见，英文）
**「Teon R Crossword」** / **「Teon: Revelation Crossword Challenge」**

### 副标题（玩家可见，英文）
- "Daily Word Challenge"
- "One Challenge Per Day"

### 活动代号（内部使用）
**TRC-DAILY**

---

## 二、核心规则

### 基础规则
- **每日挑战次数**：1 次（包含 3 个难度级别）
- **挑战模式**：必须按顺序完成 低→中→高 三个难度
- **容错机制**：每个难度均有 **3 次** 容错机会
- **退出机制**：每通关一个难度后，可选择继续挑战或退出领取当前等级奖励
- **题目更新**：每日上午 10:00 更新

### 奖励规则

| 通关情况 | 获得奖励 |
|---------|---------|
| 低难度失败（3次答错） | 无奖励 |
| 低难度成功 + 选择退出 | 铜级奖励 |
| 低难度成功 + 中难度失败 | 铜级奖励 |
| 低难度成功 + 中难度成功 + 选择退出 | 银级奖励 |
| 低难度成功 + 中难度成功 + 高难度失败 | 银级奖励 |
| 全部三个难度成功 | 金级奖励 |

---

## 三、玩家界面文案

### 开始界面
```
🏆 Teon: Revelation Crossword Challenge
Daily Challenge - 1/1 Remaining

📋 Today's Challenge:
Level 1: Easy → Level 2: Medium → Level 3: Hard

Rules:
• Complete all 3 levels in order
• 3 wrong answers allowed per level
• Claim reward anytime or risk it all for better prize

[🎮 Start Challenge]
[🎁 View Rewards]  [📊 Leaderboard]

📅 Next Update: Tomorrow 10:00 AM
🏆 Yesterday's Winners
```

### 奖励预览界面
```
🎁 Reward Preview

🥉 BRONZE (Complete Easy)
─────────────────────────────────────────
• Platinum Coin x100
• Health Potion x10
• Teleport Scroll x5

🥈 SILVER (Complete Medium)
─────────────────────────────────────────
• Platinum Coin x500
• Advanced HP Potion x20
• Enchant Scroll x5
• Random Costume Shard x3

🥇 GOLD (Complete Hard)
─────────────────────────────────────────
• Platinum Coin x2000
• Superior HP Potion x30
• Blessing Scroll x10
• Limited Title (7 Days)
• Random Mount Shard x5
```

### 游戏界面
```
🟢 LEVEL 1: EASY    Attempts Left: ❤️❤️❤️

Clue: A weak ant found in Promise Island South
Letters: 13 ( _ _ _ _ _ _ _ _ _ _ _ _ _ )

[A][B][C][D][E][F][G][H][I][J][K][L][M]
[N][O][P][Q][R][S][T][U][V][W][X][Y][Z]
[🔙 BACKSPACE][✅ SUBMIT]

Time: 01:23

[💡 Use Hint]  [🎁 View Rewards]  [🏳️ Give Up]
```

---

## 四、题库内容

### 🟢 低难度题库

| 答案（英文） | 提示（英文） |
|-------------|-------------|
| Soldier Ant | A weak insect found in Promise Island South |
| Baby Spider | Small arachnid lurking in the forest |
| Gray Rabbit | A fluffy creature hopping in the woods |
| Goblin | Green-skinned creature that loves gold |
| Kobold | Short cave-dwelling humanoid |
| Orc | Strong green warrior with a club |
| Skeleton | Undead bone walker from the cemetery |
| Slime | Jelly-like creature that bounces |
| Wolf | Forest predator that hunts in packs |
| Crab | Beach creature that walks sideways |
| Turtle | Slow creature with a hard shell |
| Lizard Man | Reptilian humanoid found in swamps |
| Bat | Flying creature that hangs upside down |
| Boar | Forest beast with sharp tusks |
| Werewolf | Human that transforms under moonlight |

### 🟡 中等难度题库

| 答案（英文） | 提示（英文） |
|-------------|-------------|
| Orc Fighter | Elite warrior among the green-skinned |
| Skeleton Archer | Undead ranged attacker |
| Shadow Spider | Venomous arachnid of the deep woods |
| Ogre Brute | Massive savage creature with a club |
| Swamp Crab | Large crustacean of the wetlands |
| Ghost | Translucent spirit of the deceased |
| Zombie | Slow but resilient undead |
| Medusa | Snake-haired gorgon that petrifies |
| Minotaur | Bull-headed guardian of mazes |
| Harpy | Winged creature with sharp claws |
| Cave Troll | Massive dweller of underground caverns |
| Dark Elf | Fallen elf warrior of the shadows |
| Fire Elemental | Being composed of pure flames |
| Frost Giant | Massive resident of icy lands |
| Baphomet | Demonic goat-headed boss |

### 🔴 高难度题库

| 答案（英文） | 提示（英文） |
|-------------|-------------|
| Death Knight | Fallen warrior bound by dark magic |
| Shadow Dragon | Ancient wyrm dwelling in World Tree Forest depths |
| Reaper | Scythe-wielding harbinger of death |
| Archmage | Master of forbidden arcane arts |
| Behemoth | Legendary land-dwelling colossus |
| Vampire Lord | Noble ruler of the undead |
| Cerberus | Three-headed guardian of the underworld |
| Storm Elemental | Spirit that commands lightning |
| Plague Bringer | Entity that spreads death wherever it goes |
| Frost Wyrm | Dragon whose breath freezes all |
| Shadow Assassin Master | Leader of the assassin guild |
| Soul Devourer | Demon that feeds on living souls |
| World Tree Guardian | Powerful elf protecting the forest source |
| Death Knight's Flame Sword | Legendary blade wielded by the fallen knight |
| Karl's Sword | Named blade of a famous warrior |

---

## 五、数据模型

### 题库表 (questions)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | string | 唯一标识 |
| difficulty | enum | easy/medium/hard |
| answer | string | 答案（英文） |
| clue | string | 提示（英文） |
| is_active | boolean | 是否启用 |
| created_at | timestamp | 创建时间 |
| updated_at | timestamp | 更新时间 |

### 奖励内容表 (rewards)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | string | 唯一标识 |
| tier | enum | bronze/silver/gold |
| name_en | string | 物品名称（英文，玩家可见） |
| quantity | int | 数量 |
| display_order | int | 显示顺序 |
| icon | string | 图标标识 |

### 兑换码表 (redemption_codes)

| 字段 | 类型 | 说明 |
|------|------|------|
| code | string | 兑换码 |
| tier | enum | bronze/silver/gold |
| status | enum | unused/used |
| imported_at | timestamp | 导入时间 |
| dispensed_at | timestamp | 派发时间 |
| dispense_order | int | 派发顺序号 |
| claimed_discord_id | string | 领取人 Discord ID |
| claimed_discord_username | string | 领取人 Discord 昵称 |
| claimed_at | timestamp | 领取时间 |
| challenge_date | date | 挑战日期 |

### 玩家进度表 (player_progress)

| 字段 | 类型 | 说明 |
|------|------|------|
| discord_id | string | Discord 用户 ID |
| discord_username | string | Discord 用户名 |
| challenge_date | date | 挑战日期 |
| state | enum | 挑战状态 |
| easy_question_id | string | 低难度题目ID |
| easy_wrong_attempts | int | 低难度答错次数 |
| easy_start_time | timestamp | 低难度开始时间 |
| easy_completed | boolean | 低难度是否完成 |
| easy_completion_time | int | 低难度用时(秒) |
| medium_question_id | string | 中等难度题目ID |
| medium_wrong_attempts | int | 中等难度答错次数 |
| medium_start_time | timestamp | 中等难度开始时间 |
| medium_completed | boolean | 中等难度是否完成 |
| medium_completion_time | int | 中等难度用时(秒) |
| hard_question_id | string | 高难度题目ID |
| hard_wrong_attempts | int | 高难度答错次数 |
| hard_start_time | timestamp | 高难度开始时间 |
| hard_completed | boolean | 高难度是否完成 |
| hard_completion_time | int | 高难度用时(秒) |
| total_time | int | 总用时(秒) |
| reward_code | string | 获得的兑换码 |
| reward_tier | enum | 获得的奖励等级 |

### 每日题目表 (daily_questions)

| 字段 | 类型 | 说明 |
|------|------|------|
| date | date | 日期 |
| easy_question_id | string | 低难度题目ID |
| medium_question_id | string | 中等难度题目ID |
| hard_question_id | string | 高难度题目ID |
| created_at | timestamp | 创建时间 |

---

## 六、管理员功能

### 题库管理
- 单条题目的增删改查
- 批量导入题目（支持 CSV/JSON 格式）
- 按难度筛选和搜索

### 奖励内容管理
- 编辑各等级奖励的显示内容（玩家可见文字）
- 增删改奖励项
- 调整显示顺序

### 兑换码管理
- 批量导入兑换码（按等级）
- 查看库存统计（已导入/已派发/未派发）
- 查看领取记录（Discord ID、昵称、领取时间）
- 导出领取记录

### 导入格式

**题目批量导入（CSV）：**
```csv
difficulty,answer,clue
easy,Soldier Ant,A weak ant found in Promise Island South
medium,Orc Fighter,Elite warrior among the green-skinned
hard,Death Knight,Fallen warrior bound by dark magic
```

**兑换码批量导入（CSV）：**
```csv
tier,code
gold,TRC-G-A7B3C9D2
gold,TRC-G-B8C4D0E3
silver,TRC-S-C9D5E1F4
bronze,TRC-B-E1F7G3H6
```
