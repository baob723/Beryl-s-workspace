# TRC Bot 测试版与正式版差异报告

**生成时间**: 2026-03-04  
**测试版**: `tr-test-bot/`  
**正式版**: `discord bot/`

---

## 🔴 严重差异（影响功能）

### 1. bot.py - 多项重要修复未同步

| 功能 | 测试版状态 | 正式版状态 | 影响 |
|------|-----------|-----------|------|
| **兑换码显示** | ✅ 修复 - `RewardClaimedView` 接收 `code` 参数 | ❌ 缺失 - 无法显示兑换码 | 用户领取后看不到兑换码 |
| **重复领取保护** | ✅ 有检查 `progress.get('reward_code')` | ❌ 无检查 | 可能重复领取奖励 |
| **调度器自动启动** | ✅ `on_ready` 启动调度器 | ❌ 未启动 | 定时任务不执行 |
| **reset_all 超时** | ✅ 使用 `defer()` 防止超时 | ❌ 无保护 | 命令可能超时 |
| **额外次数检查** | ✅ 逻辑完善 | ❌ 有缺陷 | 额外挑战次数计算错误 |
| **题目一致性** | ✅ 保存 `question_id` 到进度 | ❌ 不保存 | 可能题目不匹配 |

### 2. admin_panel.py - 时区转换缺失

| 功能 | 测试版 | 正式版 | 影响 |
|------|--------|--------|------|
| `localtime` 过滤器 | ✅ 有 | ❌ 无 | Admin面板显示UTC时间 |
| 模板时区转换 | ✅ 有 | ❌ 无 | 时间显示不友好 |

### 3. database.py - 环境变量支持

| 功能 | 测试版 | 正式版 | 影响 |
|------|--------|--------|------|
| `DATABASE_PATH` 环境变量 | ✅ 支持 | ❌ 不支持 | 部署不够灵活 |

### 4. templates/daily/set.html - 时间显示

| 行 | 测试版 | 正式版 |
|---|--------|--------|
| 59 | `{{ daily.created_at \| localtime }}` | `{{ daily.created_at }}` |

**影响**: 正式版显示原始UTC时间

---

## 🟡 中等差异（功能增强）

### 翻译差异
测试版 `zh-CN` 和 `zh-TW` 缺少以下翻译键（正式版有）：
- `profile_title`
- `profile_first_attempt` / `profile_second_attempt`
- `profile_not_started` / `profile_completed` / `profile_pending` / `profile_in_progress` / `profile_failed`
- `profile_today_challenge` / `profile_extra_available`
- `profile_invite_stats` / `profile_total_invited` / `profile_success_joined`

**影响**: 测试版个人资料命令显示不完整

---

## ✅ 已同步/一致的文件

| 文件 | 状态 |
|------|------|
| `templates/questions/import.html` | ✅ 已同步（enctype修复） |
| `templates/codes/import.html` | ✅ 已同步（enctype修复） |
| `config.py` | ✅ 完全相同 |
| `scheduler.py` | ✅ 完全相同 |
| `cleanup_commands.py` | ✅ 完全相同 |
| `init_data.py` | ✅ 完全相同 |
| `templates/base.html` | ✅ 完全相同 |
| `templates/dashboard.html` | ✅ 完全相同 |
| `templates/login.html` | ✅ 完全相同 |
| `templates/codes/list.html` | ✅ 完全相同 |
| `templates/rewards/*.html` | ✅ 完全相同 |
| `templates/questions/add.html` | ✅ 完全相同 |
| `templates/questions/edit.html` | ✅ 完全相同 |
| `templates/questions/list.html` | ✅ 完全相同 |

---

## 📋 同步建议

### 必须同步（修复 Bug）
1. **bot.py** - 所有功能修复
2. **admin_panel.py** - 时区转换
3. **database.py** - 环境变量支持
4. **templates/daily/set.html** - 时间显示

### 可选同步（增强功能）
- 测试版补充个人资料翻译键

---

## 🔧 同步操作命令

### 方法 1：文件覆盖（推荐）
```bash
cd ~/Beryl-s-workspace

# 备份正式版
cp -r "discord bot" "discord bot-backup-$(date +%Y%m%d)"

# 同步文件（谨慎操作）
cp tr-test-bot/bot.py "discord bot/bot.py"
cp tr-test-bot/admin_panel.py "discord bot/admin_panel.py"
cp tr-test-bot/database.py "discord bot/database.py"
cp tr-test-bot/templates/daily/set.html "discord bot/templates/daily/set.html"

# 提交
git add "discord bot/"
git commit -m "Sync bug fixes from tr-test-bot to production"
git push origin main
```

### 方法 2：手动对比合并
使用文件对比工具（如 WinMerge、VS Code Diff）逐行对比：
1. `tr-test-bot/bot.py` vs `discord bot/bot.py`
2. `tr-test-bot/admin_panel.py` vs `discord bot/admin_panel.py`
3. `tr-test-bot/database.py` vs `discord bot/database.py`

---

## ⚠️ 重要提醒

1. **不要在生产环境直接测试** - 先在本地或测试环境验证
2. **备份数据库** - 同步前备份 `data/crossword.db`
3. **重启服务** - 同步后重启 Bot 和 Admin 面板
4. **验证功能** - 测试关键功能（领取奖励、CSV导入等）

---

*报告由 TRC Bot Agent 自动生成*
