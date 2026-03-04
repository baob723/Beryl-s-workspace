# Discord App Directory 上架指南

## 概述

Discord App Directory 是 Discord 的官方应用市场，允许用户发现并添加公开可用的 Bot。上架后，你的 Bot 将能被所有 Discord 用户搜索到并使用。

**注意：上架 Discord App Directory 需要满足 Discord 的严格要求，这是一个需要你自行完成的流程，以下是详细步骤。**

---

## 前置条件

### 1. Bot 要求

- ✅ Bot 必须稳定运行
- ✅ 所有命令必须正常工作
- ✅ 支持 Global Commands（全局命令，而非仅 Guild Commands）
- ✅ 有明确的隐私政策和服务条款
- ✅ 通过 Discord 的验证（Verified Bot）

### 2. 文档要求

- **隐私政策 (Privacy Policy)** - 必需
- **服务条款 (Terms of Service)** - 必需
- **支持服务器** - 推荐
- **官方网站** - 推荐

---

## 步骤一：准备必要文档

### 1.1 创建隐私政策 (Privacy Policy)

创建一个简单的隐私政策页面，可以使用 GitHub Pages 或你的官网。

**示例内容（需根据实际情况修改）：**

```markdown
# Teon R Mini Game - 隐私政策

最后更新日期：2026年2月

## 收集的数据

我们的 Bot 收集以下数据：
- Discord 用户 ID 和用户名
- 游戏进度和成绩
- 邀请码使用情况

## 数据用途

收集的数据用于：
- 跟踪游戏进度
- 生成排行榜
- 管理奖励发放

## 数据存储

数据存储在安全的服务器上，使用 SQLite 数据库。

## 数据删除

用户可以联系管理员删除其数据。

## 联系我们

如有疑问，请联系：[你的邮箱]
```

### 1.2 创建服务条款 (Terms of Service)

```markdown
# Teon R Mini Game - 服务条款

## 使用条款

使用此 Bot 即表示你同意以下条款：

1. **公平竞争**：不得使用自动化工具或作弊
2. **内容**：不得提交不当内容
3. **账户**：每个用户只能使用一个 Discord 账户
4. **奖励**：奖励可能随时更改或取消

## 免责声明

- Bot 按"原样"提供，不作任何保证
- 我们可能随时修改或终止服务
- 对数据丢失不承担责任

## 联系支持

Discord 服务器：[你的支持服务器链接]
```

### 1.3 创建支持服务器（推荐）

创建一个 Discord 服务器作为支持中心：
- 设置帮助频道
- 设置公告频道
- 设置反馈频道
- 添加 Moderation Bot（如 Carl-bot）

---

## 步骤二：Discord Developer Portal 设置

### 2.1 登录开发者门户

访问：https://discord.com/developers/applications

### 2.2 选择你的应用

点击 "Teon R Mini Game"（你的 Bot 应用）

### 2.3 配置 App Directory 信息

#### 基本设置 (General Information)

1. **App Icon**: 上传 1024x1024 的图标
2. **Description**: 简短描述（1-2句话）
   - 示例：`A daily crossword puzzle game with rewards! Complete puzzles, earn prizes, and compete on the leaderboard.`
3. **Tags**: 添加标签
   - 建议：`Game`, `Fun`, `Community`

#### Rich Presence (可选)

如果支持，可以配置 Rich Presence Art Assets

#### App Directory 设置

**⚠️ 重要：此选项只在 Bot 通过验证后才会显示！**

如果你现在看不到这个选项，请先完成 [步骤三：Bot 验证](#步骤三bot-验证-Verification)。

验证通过后，在左侧菜单找到 **"App Directory"** 或 **"Directory"** 或 **"Discovery"** 选项：

1. **Long Description**: 详细描述，支持 Markdown
   ```markdown
   ## 🎮 Teon R Mini Game

   Welcome to Teon: Revelation Crossword Challenge!

   ### Features
   - 🧩 Daily crossword puzzles
   - 🏆 Three difficulty levels
   - 🎁 Earn rewards for completing challenges
   - 📊 Compete on the leaderboard
   - 👥 Invite friends for extra attempts

   ### How to Play
   1. Use `/game` to start your daily challenge
   2. Complete Easy → Medium → Hard levels
   3. Claim your reward or risk it for a bigger prize!

   ### Support
   Join our Discord server: [你的支持服务器链接]
   Visit our website: [你的官网链接]
   ```

2. **Supported Languages**: 选择支持的语言
   - English
   - Chinese (Simplified)
   - Chinese (Traditional)

3. **Website URL**: 输入官网链接
   - 示例：`https://your-website.com`

4. **Terms of Service URL**: 服务条款链接
   - 示例：`https://your-website.com/terms`

5. **Privacy Policy URL**: 隐私政策链接
   - 示例：`https://your-website.com/privacy`

6. **Support Server**: 支持服务器邀请链接

---

## 步骤三：Bot 验证 (Verification) ⚠️ 必须先完成

**在 App Directory 上架前，Bot 必须先通过 Discord 验证！**

**为什么看不到 App Directory 选项？**
- 只有 Verified Bot 才能看到 App Directory 选项
- 未验证的 Bot 只能在自己的服务器使用
- 验证通过后，App Directory 选项才会出现在左侧菜单

**验证后有什么好处？**
- ✅ 可以提交到 App Directory（公开搜索）
- ✅ 获得 Verified 徽章（绿色勾号）
- ✅ 可以使用 Privileged Intents（如果需要）
- ✅ 提升 Bot 可信度

### 3.1 申请验证

1. 在 Developer Portal 中，点击 **"Enable Privileged Intents"** 旁边的 **"Verify"**
2. 或者访问：https://discord.com/developers/applications/{你的AppID}/verification

### 3.2 填写验证表单

需要提供的信息：

#### Bot 目的
```
Teon R Mini Game is a daily crossword puzzle game bot designed to engage 
community members with fun word puzzles. Players can complete daily challenges, 
earn rewards, and compete on leaderboards. The bot uses slash commands for 
a clean user experience.
```

#### 为什么需要特定的 Intents（如果需要）
```
We may need the Server Members Intent to track player statistics and 
generate leaderboards. This data is only used for game functionality 
and is not shared with third parties.
```

#### 如何帮助用户
```
Users interact with the bot through slash commands:
- /game - Start daily challenge
- /leaderboard - View rankings
- /rules - View game rules
- /invite - Generate referral code
- /profile - View personal stats

We provide a support server for user assistance.
```

### 3.3 等待审核

- 审核通常需要 1-5 个工作日
- Discord 可能通过邮件联系你补充信息
- 审核通过后，你会收到通知

---

## 步骤四：提交到 App Directory

### 4.1 确认验证状态

确保 Bot 状态显示为 **"Verified"**

### 4.2 填写 App Directory 申请

1. 在 Developer Portal 中找到 **"App Directory"** 选项
2. 点击 **"Submit for Review"**
3. 确认所有信息完整
4. 提交审核

### 4.3 等待审核

- App Directory 审核通常需要 3-10 个工作日
- 确保支持服务器有人值守，Discord 可能联系你

---

## 步骤五：配置官网链接展示

### 5.1 在 Bot 个人资料中添加链接

一旦上架成功，用户在 Bot 的个人资料页面会看到：
- 官方网站链接
- 支持服务器链接
- 添加到服务器的按钮

### 5.2 设置 OAuth2 URL

确保你的 Bot 邀请链接正确配置：

1. 在 Developer Portal → OAuth2 → URL Generator
2. 选择 scopes:
   - ✅ `bot`
   - ✅ `applications.commands`
3. 选择 Bot 权限:
   - ✅ Send Messages
   - ✅ Embed Links
   - ✅ Use Slash Commands
   - ✅ Read Message History (如果需要)
4. 复制生成的 URL 作为"Add to Server"链接

---

## 重要注意事项

### 技术要求

1. **Global Commands 必须可用**
   ```python
   # 确保在代码中使用全局同步
   await tree.sync()  # 不带 guild 参数
   ```

2. **99.9% 可用性**
   - Bot 需要稳定运行
   - 建议使用可靠的服务器
   - 配置自动重启

3. **响应速度**
   - 命令响应时间应在 3 秒内
   - 长时间操作应使用 deferred responses

### 内容要求

1. **不得包含**：
   - NSFW 内容
   - 垃圾信息功能
   - 恶意功能
   - 违反 Discord ToS 的功能

2. **必须包含**：
   - 明确的隐私政策
   - 服务条款
   - 用户支持渠道

---

## 优化建议

### 添加更多展示信息

1. **截图/视频**：
   - 游戏界面截图
   - 命令演示 GIF

2. **详细功能列表**：
   - 所有可用的 slash commands
   - 游戏特色
   - 奖励系统说明

3. **常见问题 FAQ**：
   - 在支持服务器中设置
   - 在官网上添加 FAQ 页面

### 推广策略

1. **在支持服务器中**：
   - 创建 #announcements 频道
   - 定期发布更新日志

2. **社交媒体**：
   - Twitter/X 账号
   - 官网博客

3. **社区合作**：
   - 与 Discord 服务器列表网站合作
   - 参与 Discord 社区活动

---

## 审核被拒常见原因

| 原因 | 解决方案 |
|------|---------|
| 缺少隐私政策 | 创建并提交隐私政策链接 |
| Bot 不稳定 | 确保 24/7 稳定运行 |
| 命令无响应 | 修复所有命令，确保快速响应 |
| 描述不清晰 | 完善 App Directory 描述 |
| 缺少支持渠道 | 创建支持服务器并公开 |

---

## 联系 Discord 支持

如果遇到问题：
- Discord Developer 支持：https://support.discord.com/hc/en-us
- Discord Developer 服务器：https://discord.gg/discord-developers

---

## 总结清单

上架前请确认：

- [ ] Bot 稳定运行超过 7 天
- [ ] 所有命令正常工作
- [ ] 已通过 Discord 验证 (Verified)
- [ ] 创建了隐私政策页面
- [ ] 创建了服务条款页面
- [ ] 创建了支持服务器
- [ ] 填写了完整的 App Directory 信息
- [ ] 上传了高质量的 App Icon
- [ ] 编写了详细的描述
- [ ] 配置了正确的 OAuth2 邀请链接

祝上架顺利！🎉
