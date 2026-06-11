import discord
from discord import app_commands
from discord.ui import View, Button, Modal, TextInput
import asyncio
import random
import string
from datetime import datetime, date
from typing import Literal
from database import Database
from games.misty_monsters.game_logic import (
    MistyMonstersUI, handle_button_interaction, ShareJoinView,
    today_str, yesterday_str, localize, get_db,
    DIFFICULTIES, get_diff_label_short,
)
from config import (
    DISCORD_TOKEN, DISCORD_GUILD_ID, DISCORD_ADMIN_ROLE_ID, DISCORD_COMMAND_SYNC_MODE,
    MAX_ATTEMPTS_PER_LEVEL, HINTS_PER_LEVEL,
    DIFFICULTY_EASY, DIFFICULTY_MEDIUM, DIFFICULTY_HARD,
    TIER_BRONZE, TIER_SILVER, TIER_GOLD,
    STATE_NOT_STARTED, STATE_EASY_IN_PROGRESS, STATE_EASY_COMPLETED,
    STATE_MEDIUM_IN_PROGRESS, STATE_MEDIUM_COMPLETED, STATE_HARD_IN_PROGRESS,
    STATE_COMPLETED, STATE_FAILED_EASY, STATE_FAILED_MEDIUM, STATE_FAILED_HARD,
    REFRESH_MODE_DAILY, REFRESH_MODE_PER_PLAYER
)

# 初始化数据库
db = Database()

# ========== 多语言支持 ==========

# 定义所有文本的多语言版本
I18N = {
    'zh-CN': {
        'challenge_title': '🏆 Teon: Revelation 填字挑战',
        'daily_challenge': '每日挑战',
        'remaining': '剩余次数',
        'today_challenge': '今日挑战',
        'today': '今日',
        'level_progression': '第1关: 简单 → 第2关: 中等 → 第3关: 困难',
        'rules': '规则',
        'rule_1': '按顺序完成3个难度关卡',
        'rule_2': '每关允许答错3次',
        'rule_3': '随时可以领取奖励，或者继续挑战更高奖励',
        'next_update': '祝你好运，玩得开心！',
        'challenge_reset_note': '每日挑战次数于上午10:00 (UTC+8) 重置',
        'start_challenge': '🎮 开始挑战',
        'view_rewards': '🎁 查看奖励',
        'leaderboard': '📊 排行榜',
        'how_to_play': '📜 游戏规则',
        'daily_challenge_desc': '你每天有1次挑战机会',
        'three_levels': '三个关卡：按顺序完成简单 → 中等 → 困难',
        'attempts': '容错次数：每关允许答错3次',
        'rewards': '奖励',
        'reward_bronze': '完成简单 → 🥉 铜级',
        'reward_silver': '完成中等 → 🥈 银级',
        'reward_gold': '完成困难 → 🥇 金级',
        'strategy': '策略：随时可以领取当前奖励，或继续挑战更高奖励！',
        'level': '关卡',
        'easy': '简单',
        'medium': '中等',
        'hard': '困难',
        'attempts_left': '剩余次数',
        'clue': '线索',
        'letters': '字母数',
        'your_answer': '你的答案',
        'submit_answer': '✅ 提交答案',
        'hint': '💡 提示',
        'rewards_btn': '🎁 奖励',
        'give_up': '🏳️ 放弃',
        'answer_modal_title': '输入你的答案',
        'answer_placeholder': '在此输入答案...',
        'wrong_answer': '❌ 答案错误',
        'try_again': '再试一次或使用提示！',
        'continue': '继续',
        'level_completed': '关卡完成',
        'answer_label': '答案',
        'time_used': '用时',
        'wrong_attempts': '错误次数',
        'reward_available': '可领取奖励',
        'claim_now': '你可以现在领取奖励，或继续挑战更高奖励！',
        'continue_btn': '🎮 继续',
        'claim_exit': '💰 领取并退出',
        'challenge_failed': '💔 挑战失败',
        'no_reward': '没有奖励。下次再接再厉！',
        'consolation_reward': '安慰奖',
        'progress': '进度',
        'reward_claimed': '🎉 奖励已领取',
        'your_code': '你的兑换码',
        'copy_code': '📋 复制兑换码',
        'view_lb': '📊 查看排行榜',
        'challenge_completed': '🏆 挑战完成',
        'total_time': '总用时',
        'already_attempted': '你已经尝试过今日挑战。明天再来吧！',
        'hint_text': '💡 提示：答案以 **{0}** 开头，共 **{1}** 个字符。',
        'hint_text_multi': '💡 提示：答案以 **{0}** 开头，共 **{1}** 个单词，合共 **{2}** 个字母（不含空格）。',
        'give_up_confirm': '确定要放弃吗？你将失去所有进度！',
        'yes_give_up': '✅ 确认放弃',
        'no_continue': '❌ 继续挑战',
        'all_complete': '🏆 全部完成！',
        'reward_preview': '🎁 奖励预览',
        'complete_easy': '完成简单',
        'complete_medium': '完成中等',
        'complete_hard': '完成困难',
        'today_leaderboard': '📊 今日排行榜',
        'no_entries': '暂无记录',
        'be_first': '成为第一个完成全部3关的玩家！',
        'your_rank': '你的排名',
        'code_copied': '兑换码已复制到剪贴板！',
        'error_init': '初始化挑战失败，请稍后重试。',
        'error_not_ready': '今日题目尚未准备好，请稍后重试。',
        'error_not_found': '题目未找到。',
        'out_of_stock': '该等级兑换码暂时缺货，请联系管理员。\n需要帮助？加入支持服务器：https://discord.gg/jxm8tjkttF',
        'first_attempt': '第一次挑战',
        'second_attempt': '第二次挑战（额外）',
        'available_extra': '可用额外次数',
        'first': '第一次',
        'second_extra': '第二次（额外）',
        'attempt_completed_title': '{0}挑战完成！',
        'attempt_completed_desc': '你已完成今日的{0}挑战！',
        'invite_how_to_use': '你的朋友使用 `/join` 指令并输入你的邀请码加入',
        'invite_reward_desc': '每天成功邀请一位新朋友加入可额外获得一次挑战机会',
        'invite_title': '📨 邀请好友',
        'invite_share': '分享你的邀请码给朋友',
        'invite_how_to_use_title': '使用方法',
        'invite_step1': '分享你的邀请码给朋友',
        'invite_step2': '你的朋友使用 `/join` 指令并输入你的邀请码加入',
        'invite_rewards_title': '奖励',
        'invite_stats_title': '你的统计',
        'invite_total_completed': '已完成邀请总数',
        'invite_today_used': '今日已使用',
        'invite_extra_earned': '已获得额外次数',
        'invite_note': '注意：每个邀请码每天只能使用一次。明天可以生成新的邀请码。',
        'invite_code_today': '今日邀请码',
        'leaderboard_reset_note': '排行榜重置时间为每日上午10点（UTC+8）',
        'profile_title': '{0} 的个人资料',
        'profile_first_attempt': '第一次挑战',
        'profile_second_attempt': '第二次挑战',
        'profile_not_started': '未开始',
        'profile_completed': '✅ 已完成',
        'profile_pending': '⏳ 待领取奖励',
        'profile_in_progress': '🎮 进行中',
        'profile_failed': '❌ 失败',
        'profile_today_challenge': '今日挑战',
        'profile_extra_available': '可用额外次数',
        'profile_invite_stats': '邀请统计',
        'reward_earned': '获得奖励',
        'game_paused': '⏸️ 游戏已暂停',
        'game_paused_desc': '奖励已保存！你可以随时使用 `/game` 返回继续挑战。',
        'profile_total_invited': '总邀请数',
        'profile_success_joined': '成功加入',
    },
    'zh-TW': {
        'challenge_title': '🏆 Teon: Revelation 填字挑戰',
        'daily_challenge': '每日挑戰',
        'remaining': '剩餘次數',
        'today_challenge': '今日挑戰',
        'today': '今日',
        'level_progression': '第1關: 簡單 → 第2關: 中等 → 第3關: 困難',
        'rules': '規則',
        'rule_1': '按順序完成3個難度關卡',
        'rule_2': '每關允許答錯3次',
        'rule_3': '隨時可以領取獎勵，或者繼續挑戰更高獎勵',
        'next_update': '祝你好運，玩得開心！',
        'challenge_reset_note': '每日挑戰次數於上午10:00 (UTC+8) 重置',
        'start_challenge': '🎮 開始挑戰',
        'view_rewards': '🎁 查看獎勵',
        'leaderboard': '📊 排行榜',
        'how_to_play': '📜 遊戲規則',
        'daily_challenge_desc': '你每天有1次挑戰機會',
        'three_levels': '三個關卡：按順序完成簡單 → 中等 → 困難',
        'attempts': '容錯次數：每關允許答錯3次',
        'rewards': '獎勵',
        'reward_bronze': '完成簡單 → 🥉 銅級',
        'reward_silver': '完成中等 → 🥈 銀級',
        'reward_gold': '完成困難 → 🥇 金級',
        'strategy': '策略：隨時可以領取當前獎勵，或繼續挑戰更高獎勵！',
        'level': '關卡',
        'easy': '簡單',
        'medium': '中等',
        'hard': '困難',
        'attempts_left': '剩餘次數',
        'clue': '線索',
        'letters': '字母數',
        'your_answer': '你的答案',
        'submit_answer': '✅ 提交答案',
        'hint': '💡 提示',
        'rewards_btn': '🎁 獎勵',
        'give_up': '🏳️ 放棄',
        'answer_modal_title': '輸入你的答案',
        'answer_placeholder': '在此輸入答案...',
        'wrong_answer': '❌ 答案錯誤',
        'try_again': '再試一次或使用提示！',
        'continue': '繼續',
        'level_completed': '關卡完成',
        'answer_label': '答案',
        'time_used': '用時',
        'wrong_attempts': '錯誤次數',
        'reward_available': '可領取獎勵',
        'claim_now': '你可以現在領取獎勵，或繼續挑戰更高獎勵！',
        'continue_btn': '🎮 繼續',
        'claim_exit': '💰 領取並退出',
        'challenge_failed': '💔 挑戰失敗',
        'no_reward': '沒有獎勵。下次再接再厲！',
        'consolation_reward': '安慰獎',
        'progress': '進度',
        'reward_claimed': '🎉 獎勵已領取',
        'your_code': '你的兌換碼',
        'copy_code': '📋 複製兌換碼',
        'view_lb': '📊 查看排行榜',
        'challenge_completed': '🏆 挑戰完成',
        'total_time': '總用時',
        'already_attempted': '你已經嘗試過今日挑戰。明天再來吧！',
        'hint_text': '💡 提示：答案以 **{0}** 開頭，共 **{1}** 個字符。',
        'hint_text_multi': '💡 提示：答案以 **{0}** 開頭，共 **{1}** 個單詞，合共 **{2}** 個字母（不含空格）。',
        'give_up_confirm': '確定要放棄嗎？你將失去所有進度！',
        'yes_give_up': '✅ 確認放棄',
        'no_continue': '❌ 繼續挑戰',
        'all_complete': '🏆 全部完成！',
        'reward_preview': '🎁 獎勵預覽',
        'complete_easy': '完成簡單',
        'complete_medium': '完成中等',
        'complete_hard': '完成困難',
        'today_leaderboard': '📊 今日排行榜',
        'no_entries': '暫無記錄',
        'be_first': '成為第一個完成全部3關的玩家！',
        'your_rank': '你的排名',
        'code_copied': '兌換碼已複製到剪貼簿！',
        'error_init': '初始化挑戰失敗，請稍後重試。',
        'error_not_ready': '今日題目尚未準備好，請稍後重試。',
        'error_not_found': '題目未找到。',
        'out_of_stock': '該等級兌換碼暫時缺貨，請聯繫管理員。\n需要幫助？加入支援伺服器：https://discord.gg/jxm8tjkttF',
        'first_attempt': '第一次挑戰',
        'second_attempt': '第二次挑戰（額外）',
        'available_extra': '可用額外次數',
        'first': '第一次',
        'second_extra': '第二次（額外）',
        'attempt_completed_title': '{0}挑戰完成！',
        'attempt_completed_desc': '你已完成今日的{0}挑戰！',
        'invite_how_to_use': '你的朋友使用 `/join` 指令並輸入你的邀請碼加入',
        'invite_reward_desc': '每天成功邀請一位新朋友加入可額外獲得一次挑戰機會',
        'invite_title': '📨 邀請好友',
        'invite_share': '分享你的邀請碼給朋友',
        'invite_how_to_use_title': '使用方法',
        'invite_step1': '分享你的邀請碼給朋友',
        'invite_step2': '你的朋友使用 `/join` 指令並輸入你的邀請碼加入',
        'invite_rewards_title': '獎勵',
        'invite_stats_title': '你的統計',
        'invite_total_completed': '已完成邀請總數',
        'invite_today_used': '今日已使用',
        'invite_extra_earned': '已獲得額外次數',
        'invite_note': '注意：每個邀請碼每天只能使用一次。明天可以生成新的邀請碼。',
        'leaderboard_reset_note': '排行榜重置時間為每日上午10點（UTC+8）',
    },
    'en': {
        'challenge_title': '🏆 Teon: Revelation Crossword Challenge',
        'daily_challenge': 'Daily Challenge',
        'remaining': 'Remaining',
        'today_challenge': "Today's Challenge",
        'today': 'Today',
        'level_progression': 'Level 1: Easy → Level 2: Medium → Level 3: Hard',
        'rules': 'Rules',
        'rule_1': 'Complete all 3 levels in order',
        'rule_2': '3 wrong answers allowed per level',
        'rule_3': 'Claim reward anytime or continue for better prize',
        'next_update': 'Have fun and good luck!',
        'challenge_reset_note': 'Daily challenge attempts reset at 10:00 AM (UTC+8)',
        'start_challenge': '🎮 Start Challenge',
        'view_rewards': '🎁 View Rewards',
        'leaderboard': '📊 Leaderboard',
        'how_to_play': '📜 How to Play',
        'daily_challenge_desc': 'You have 1 challenge attempt per day',
        'three_levels': 'Three Levels: Complete Easy → Medium → Hard in order',
        'attempts': 'Attempts: 3 wrong answers allowed per level',
        'rewards': 'Rewards',
        'reward_bronze': 'Complete Easy → 🥉 Bronze',
        'reward_silver': 'Complete Medium → 🥈 Silver',
        'reward_gold': 'Complete Hard → 🥇 Gold',
        'strategy': 'Strategy: Claim reward anytime or risk it all for better prize!',
        'level': 'Level',
        'easy': 'Easy',
        'medium': 'Medium',
        'hard': 'Hard',
        'attempts_left': 'Attempts Left',
        'clue': 'Clue',
        'letters': 'Letters',
        'your_answer': 'Your Answer',
        'submit_answer': '✅ Submit Answer',
        'hint': '💡 Hint',
        'rewards_btn': '🎁 Rewards',
        'give_up': '🏳️ Give Up',
        'answer_modal_title': 'Enter Your Answer',
        'answer_placeholder': 'Type your answer here...',
        'wrong_answer': '❌ Wrong Answer',
        'try_again': 'Try again or use a hint!',
        'continue': 'Continue',
        'level_completed': 'Level Completed',
        'answer_label': 'Answer',
        'time_used': 'Time Used',
        'wrong_attempts': 'Wrong Attempts',
        'reward_available': 'Reward Available',
        'claim_now': 'You can claim this reward now, or continue for a better prize!',
        'continue_btn': '🎮 Continue',
        'claim_exit': '💰 Claim & Exit',
        'challenge_failed': '💔 Challenge Failed',
        'no_reward': 'No reward this time. Come back tomorrow!',
        'consolation_reward': 'Consolation Reward',
        'progress': 'Progress',
        'reward_claimed': '🎉 Reward Claimed',
        'your_code': 'Your Redemption Code',
        'copy_code': '📋 Copy Code',
        'view_lb': '📊 View Leaderboard',
        'challenge_completed': '🏆 Challenge Completed',
        'total_time': 'Total Time',
        'already_attempted': 'You have already attempted today\'s challenge. Come back tomorrow!',
        'hint_text': '💡 **Hint:** The answer starts with **{0}** and has **{1}** characters.',
        'hint_text_multi': '💡 **Hint:** The answer starts with **{0}**, has **{1}** words, and **{2}** letters total (excluding spaces).',
        'give_up_confirm': 'Are you sure you want to give up? You will lose your progress!',
        'yes_give_up': '✅ Yes, Give Up',
        'no_continue': '❌ No, Continue',
        'all_complete': '🏆 All Levels Complete!',
        'reward_preview': '🎁 Reward Preview',
        'complete_easy': 'Complete Easy',
        'complete_medium': 'Complete Medium',
        'complete_hard': 'Complete Hard',
        'today_leaderboard': "📊 Today's Leaderboard",
        'no_entries': 'No entries yet',
        'be_first': 'Be the first to complete all 3 levels!',
        'your_rank': 'Your Rank',
        'code_copied': 'The code has been copied to your clipboard!',
        'error_init': 'Error: Could not initialize challenge. Please try again later.',
        'error_not_ready': 'Error: Today\'s questions are not ready. Please try again later.',
        'error_not_found': 'Error: Question not found.',
        'out_of_stock': 'Sorry, reward codes for this tier are temporarily out of stock. Please contact an administrator.\nNeed help? Join our support server: https://discord.gg/jxm8tjkttF',
        'first_attempt': 'First Attempt',
        'second_attempt': 'Second Attempt (Extra)',
        'available_extra': 'Available Extra Attempts',
        'first': 'First',
        'second_extra': 'Second (Extra)',
        'attempt_completed_title': '{0} Challenge Completed!',
        'attempt_completed_desc': 'You have completed your {0} challenge for today!',
        'invite_how_to_use': 'Your friend uses `/join` command and enters your invite code',
        'invite_reward_desc': 'Successfully invite one new friend per day to earn an extra challenge attempt',
        'invite_title': '📨 Invite Friends',
        'invite_share': 'Share your invite code with friends',
        'invite_how_to_use_title': 'How to use',
        'invite_step1': 'Share your invite code with friends',
        'invite_step2': 'Your friend uses `/join` command and enters your invite code',
        'invite_rewards_title': 'Rewards',
        'invite_stats_title': 'Your Stats',
        'invite_total_completed': 'Total Invites Completed',
        'invite_today_used': "Today's Used",
        'invite_extra_earned': 'Extra attempts earned',
        'invite_note': 'Note: Each invite code can be used once per day. You can generate a new code tomorrow.',
        'invite_code_today': 'Your Invite Code (Today)',
        'leaderboard_reset_note': 'Leaderboard resets daily at 10:00 AM (UTC+8)',
        'profile_title': "{0}'s Profile",
        'profile_first_attempt': 'First Attempt',
        'profile_second_attempt': 'Second Attempt',
        'profile_not_started': 'Not started',
        'profile_completed': '✅ Completed',
        'profile_pending': '⏳ Pending reward',
        'profile_in_progress': '🎮 In progress',
        'profile_failed': '❌ Failed',
        'profile_today_challenge': "Today's Challenge",
        'profile_extra_available': 'Extra attempts available',
        'profile_invite_stats': 'Invite Stats',
        'profile_total_invited': 'Total invited',
        'profile_success_joined': 'Successfully joined',
    }
}

def get_locale(interaction: discord.Interaction) -> str:
    """获取用户的首选语言"""
    locale = str(interaction.locale)
    # 简体中文
    if locale.startswith('zh'):
        if 'CN' in locale or 'Hans' in locale or locale == 'zh':
            return 'zh-CN'
        # 繁体中文（台湾、香港、澳门等）
        return 'zh-TW'
    # 其他语言默认为英文
    return 'en'

def t(interaction: discord.Interaction, key: str, *args) -> str:
    """根据用户语言获取翻译文本"""
    locale = get_locale(interaction)
    text = I18N.get(locale, I18N['en']).get(key, I18N['en'].get(key, key))
    if args:
        return text.format(*args)
    return text

class CrosswordBot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)
        
    async def setup_hook(self):
        # 根据配置选择同步模式，避免命令重复
        if DISCORD_COMMAND_SYNC_MODE == 'guild' and DISCORD_GUILD_ID:
            # 开发模式：仅同步到指定服务器（立即生效，适合测试）
            guild = discord.Object(id=DISCORD_GUILD_ID)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            print(f"Commands synced to guild {DISCORD_GUILD_ID} (guild mode)")
        else:
            # 生产模式：使用全局同步（推荐，需要 1-2 小时生效）
            await self.tree.sync()
            print("Commands registered globally (global mode)")

client = CrosswordBot()

# ========== 游戏逻辑 ==========

def get_today_date():
    """获取今日日期"""
    return date.today().isoformat()

def get_difficulty_emoji(difficulty):
    """获取难度emoji"""
    return {
        DIFFICULTY_EASY: '🟢',
        DIFFICULTY_MEDIUM: '🟡',
        DIFFICULTY_HARD: '🔴'
    }.get(difficulty, '⚪')

def get_tier_emoji(tier):
    """获取奖励等级emoji"""
    return {
        TIER_BRONZE: '🥉',
        TIER_SILVER: '🥈',
        TIER_GOLD: '🥇'
    }.get(tier, '📦')

def format_time(seconds):
    """格式化时间显示"""
    minutes = seconds // 60
    secs = seconds % 60
    return f"{minutes:02d}:{secs:02d}"

def create_heart_display(attempts_left):
    """创建剩余尝试次数的心形显示"""
    hearts = '❤️' * attempts_left + '🖤' * (MAX_ATTEMPTS_PER_LEVEL - attempts_left)
    return f"Attempts Left: {hearts}"

def get_next_state(current_state, action):
    """获取下一个状态"""
    state_transitions = {
        STATE_NOT_STARTED: {'start': STATE_EASY_IN_PROGRESS},
        STATE_EASY_IN_PROGRESS: {
            'complete': STATE_EASY_COMPLETED,
            'fail': STATE_FAILED_EASY
        },
        STATE_EASY_COMPLETED: {
            'continue': STATE_MEDIUM_IN_PROGRESS,
            'claim': STATE_EASY_COMPLETED
        },
        STATE_MEDIUM_IN_PROGRESS: {
            'complete': STATE_MEDIUM_COMPLETED,
            'fail': STATE_FAILED_MEDIUM
        },
        STATE_MEDIUM_COMPLETED: {
            'continue': STATE_HARD_IN_PROGRESS,
            'claim': STATE_MEDIUM_COMPLETED
        },
        STATE_HARD_IN_PROGRESS: {
            'complete': STATE_COMPLETED,
            'fail': STATE_FAILED_HARD
        }
    }
    return state_transitions.get(current_state, {}).get(action, current_state)

def get_reward_tier_from_state(state):
    """根据状态获取应获得的奖励等级"""
    if state == STATE_COMPLETED:
        return TIER_GOLD
    elif state in [STATE_MEDIUM_COMPLETED, STATE_FAILED_HARD]:
        return TIER_SILVER
    elif state in [STATE_EASY_COMPLETED, STATE_FAILED_MEDIUM]:
        return TIER_BRONZE
    return None

# ========== 界面组件 ==========

class RewardView(View):
    """奖励预览界面"""
    def __init__(self):
        super().__init__(timeout=60)
    
    @discord.ui.button(label="◀️ Back", style=discord.ButtonStyle.secondary)
    async def back_button(self, interaction: discord.Interaction, button: Button):
        await show_main_menu(interaction)

class LeaderboardView(View):
    """排行榜界面"""
    def __init__(self):
        super().__init__(timeout=60)
    
    @discord.ui.button(label="◀️ Back", style=discord.ButtonStyle.secondary)
    async def back_button(self, interaction: discord.Interaction, button: Button):
        await show_main_menu(interaction)

class GameView(View):
    """游戏界面"""
    def __init__(self, progress, question, difficulty, original_interaction=None):
        super().__init__(timeout=300)
        self.progress = progress
        self.question = question
        self.difficulty = difficulty
        self.current_answer = ""
        self.original_interaction = original_interaction
        
    async def update_display(self, interaction: discord.Interaction):
        """更新显示"""
        attempts_left = MAX_ATTEMPTS_PER_LEVEL - self.progress.get(f'{self.difficulty}_wrong_attempts', 0)
        
        difficulty_names = {
            DIFFICULTY_EASY: t(interaction, 'easy'),
            DIFFICULTY_MEDIUM: t(interaction, 'medium'),
            DIFFICULTY_HARD: t(interaction, 'hard')
        }
        
        embed = discord.Embed(
            title=f"{get_difficulty_emoji(self.difficulty)} {t(interaction, 'level')} {list(difficulty_names.keys()).index(self.difficulty) + 1}: {difficulty_names[self.difficulty]}",
            description=f"{create_heart_display(attempts_left)}\n\n"
                       f"**{t(interaction, 'clue')}:** {self.question['clue']}\n"
                       f"**{t(interaction, 'letters')}:** {len(self.question['answer'])} ({' '.join(['_'] * len(self.question['answer']))})",
            color=discord.Color.blue()
        )
        
        if self.current_answer:
            embed.add_field(name=t(interaction, 'your_answer'), value=self.current_answer, inline=False)
        
        await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(label="✅ Submit", style=discord.ButtonStyle.success, row=0)
    async def btn_submit(self, interaction: discord.Interaction, button: Button):
        """提交答案 - 弹出输入框"""
        await interaction.response.send_modal(
            AnswerModal(self.progress, self.question, self.difficulty, interaction)
        )
    
    @discord.ui.button(label="💡 Hint", style=discord.ButtonStyle.primary, row=0)
    async def btn_hint(self, interaction: discord.Interaction, button: Button):
        """使用提示"""
        answer = self.question['answer']
        words = answer.split()
        
        if len(words) > 1:
            # 多单词答案：显示首字母、单词数、总字母数（不含空格）
            first_letters = ''.join([word[0] for word in words])
            total_letters = sum(len(word) for word in words)
            await interaction.response.send_message(
                t(interaction, 'hint_text_multi', first_letters, len(words), total_letters),
                ephemeral=True
            )
        else:
            # 单单词答案：显示首字母和总字符数
            await interaction.response.send_message(
                t(interaction, 'hint_text', answer[0], len(answer)),
                ephemeral=True
            )
    
    @discord.ui.button(label="🎁 Rewards", style=discord.ButtonStyle.secondary, row=0)
    async def btn_rewards(self, interaction: discord.Interaction, button: Button):
        """查看奖励"""
        await show_reward_preview(interaction)
    
    @discord.ui.button(label="🏳️ Give Up", style=discord.ButtonStyle.danger, row=0)
    async def btn_giveup(self, interaction: discord.Interaction, button: Button):
        """放弃"""
        await interaction.response.send_message(
            t(interaction, 'give_up_confirm'),
            view=GiveUpConfirmView(self.progress, interaction),
            ephemeral=True
        )

class AnswerModal(Modal):
    """答案输入弹窗"""
    def __init__(self, progress, question, difficulty, original_interaction):
        super().__init__(title=t(original_interaction, 'answer_modal_title'))
        self.progress = progress
        self.question = question
        self.difficulty = difficulty
        self.original_interaction = original_interaction
        
        self.answer = TextInput(
            label=t(original_interaction, 'your_answer'),
            placeholder=t(original_interaction, 'answer_placeholder'),
            required=True,
            max_length=100
        )
        self.add_item(self.answer)
    
    async def on_submit(self, interaction: discord.Interaction):
        await check_answer(interaction, self.progress, self.question, self.difficulty, self.answer.value)

class GiveUpConfirmView(View):
    """放弃确认界面"""
    def __init__(self, progress, original_interaction=None):
        super().__init__(timeout=30)
        self.progress = progress
        self.original_interaction = original_interaction
    
    @discord.ui.button(label="✅ Yes", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: Button):
        """确认放弃"""
        # 根据当前状态给予奖励
        state = self.progress['state']
        tier = get_reward_tier_from_state(state)
        
        if tier:
            await dispense_reward(interaction, self.progress, tier, is_consolation=True)
        else:
            await interaction.response.edit_message(
                content=t(interaction, 'no_reward'),
                view=None
            )
    
    @discord.ui.button(label="❌ No", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: Button):
        """取消放弃"""
        await interaction.response.edit_message(content="Keep going! 💪", view=None)

class LevelCompleteView(View):
    """关卡完成界面 - 自动发放奖励后提供继续或退出选项"""
    def __init__(self, progress, completed_difficulty, original_interaction=None):
        super().__init__(timeout=60)
        self.progress = progress
        self.completed_difficulty = completed_difficulty
        self.original_interaction = original_interaction
        
        # 如果已完成高难度，只显示结束游戏按钮
        if completed_difficulty == DIFFICULTY_HARD:
            self.continue_button.disabled = True
    
    @discord.ui.button(label="🎮 继续挑战", style=discord.ButtonStyle.success)
    async def continue_button(self, interaction: discord.Interaction, button: Button):
        """继续下一关"""
        next_difficulty = {
            DIFFICULTY_EASY: DIFFICULTY_MEDIUM,
            DIFFICULTY_MEDIUM: DIFFICULTY_HARD
        }.get(self.completed_difficulty)
        
        attempt_number = self.progress.get('attempt_number', 1)
        if next_difficulty:
            await start_level(interaction, self.progress, next_difficulty, attempt_number)
    
    @discord.ui.button(label="🏠 结束游戏", style=discord.ButtonStyle.primary)
    async def end_game_button(self, interaction: discord.Interaction, button: Button):
        """结束游戏（可随时使用 /game 返回继续）"""
        embed = discord.Embed(
            title=t(interaction, 'game_paused'),
            description=t(interaction, 'game_paused_desc'),
            color=discord.Color.blue()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

class RewardClaimedView(View):
    """奖励已领取界面"""
    def __init__(self, code, original_interaction=None):
        super().__init__(timeout=60)
        self.code = code
        self.original_interaction = original_interaction
    
    @discord.ui.button(label="📋 Copy", style=discord.ButtonStyle.success)
    async def copy_code(self, interaction: discord.Interaction, button: Button):
        """复制兑换码 - 显示代码供用户手动复制"""
        await interaction.response.send_message(
            f"**{t(interaction, 'your_code')}:**\n```\n{self.code}\n```\n"
            f"💡 {t(interaction, 'code_copied')}",
            ephemeral=True
        )
    
    @discord.ui.button(label="📊 Leaderboard", style=discord.ButtonStyle.secondary)
    async def view_leaderboard(self, interaction: discord.Interaction, button: Button):
        """查看排行榜"""
        await show_leaderboard(interaction)

# ========== 游戏流程 ==========

def get_current_attempt_number(user_id, today):
    """获取玩家当前应该进行的挑战次数（1=第一次，2=第二次等）"""
    # 检查是否有已完成的第一次挑战（已领取奖励）
    db.cursor.execute('''
        SELECT state, reward_code FROM player_progress 
        WHERE discord_id = ? AND challenge_date = ? AND attempt_number = 1
    ''', (user_id, today))
    first_attempt = db.cursor.fetchone()
    
    # 检查是否有已完成的第二次挑战
    db.cursor.execute('''
        SELECT state FROM player_progress 
        WHERE discord_id = ? AND challenge_date = ? AND attempt_number = 2
    ''', (user_id, today))
    second_attempt = db.cursor.fetchone()
    
    if not first_attempt:
        return 1  # 第一次挑战
    
    # 第一次挑战已完成且领取了奖励
    if first_attempt['state'] == STATE_COMPLETED and first_attempt['reward_code']:
        # 检查是否有可用的额外挑战次数
        extra_attempts = db.get_available_extra_attempts(user_id, today)
        
        if extra_attempts > 0:
            if not second_attempt:
                return 2  # 有额外次数，可以开始第二次挑战
            elif second_attempt['state'] == STATE_NOT_STARTED:
                return 2  # 第二次挑战已创建但未开始
        
        # 没有额外次数或第二次也已完成，返回1（表示第一次已完成，但不能再挑战）
        return 1
    
    # 第一次挑战未完成或未领取奖励
    return 1

async def show_main_menu(interaction: discord.Interaction, use_extra_attempt=False, force_attempt=None):
    """显示主菜单"""
    try:
        today = get_today_date()
        user_id = str(interaction.user.id)
        
        # 确定当前挑战次数
        if force_attempt:
            attempt_number = force_attempt
        else:
            attempt_number = get_current_attempt_number(user_id, today)
        
        progress = db.get_or_create_progress(
            user_id,
            interaction.user.name,
            today,
            attempt_number
        )
        
        if not progress:
            await interaction.response.send_message(
                t(interaction, 'error_init'),
                ephemeral=True
            )
            return
        
        # 检查是否已完成当前挑战（已领取奖励或已失败）
        if progress['state'] in [STATE_COMPLETED, STATE_FAILED_EASY, 
                                  STATE_FAILED_MEDIUM, STATE_FAILED_HARD]:
            # 如果已领取奖励（有reward_code）或是失败状态，显示结果
            if progress.get('reward_code') or progress['state'] != STATE_COMPLETED:
                await show_challenge_result(interaction, progress)
                return
            
            # 如果是第一次挑战且已完成但未领取奖励，检查是否有额外次数可以开始第二次
            if attempt_number == 1 and progress['state'] == STATE_COMPLETED:
                extra_attempts = db.get_available_extra_attempts(user_id, today)
                
                if extra_attempts > 0 and use_extra_attempt:
                    # 开始第二次挑战（扣除次数的逻辑在show_main_menu中处理）
                    await show_main_menu(interaction, force_attempt=2)
                    return
                elif extra_attempts > 0 and not use_extra_attempt:
                    # 显示使用额外次数的选项
                    embed = discord.Embed(
                        title=t(interaction, 'challenge_title'),
                        description=f"🎉 **你有 {extra_attempts} 次额外挑战机会！**\n\n"
                                   f"你已完成第一次挑战并领取奖励。是否使用额外机会进行第二次挑战？\n\n"
                                   f"*注意：第二次挑战将使用不同的题目*",
                        color=discord.Color.gold()
                    )
                    
                    view = View(timeout=60)
                    
                    extra_btn = Button(label="🎮 开始第二次挑战", style=discord.ButtonStyle.success)
                    async def extra_callback(btn_interaction):
                        await show_main_menu(btn_interaction, use_extra_attempt=True)
                    extra_btn.callback = extra_callback
                    view.add_item(extra_btn)
                    
                    view.add_item(Button(label="📊 排行榜", style=discord.ButtonStyle.secondary))
                    
                    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
                    return
            
            # 已结束且无额外次数或第二次也已完成，显示结果
            await show_challenge_result(interaction, progress)
            return
        
        # 检查是否正在进行中
        if progress['state'] != STATE_NOT_STARTED:
            # 恢复进度
            await resume_challenge(interaction, progress)
            return
        
        # 获取额外挑战次数
        extra_attempts = db.get_available_extra_attempts(user_id, today)
        
        # 如果是第二次挑战，扣除一次额外次数
        if attempt_number == 2 and extra_attempts > 0:
            db.use_extra_attempt(user_id, today)
            extra_attempts -= 1
        
        # 构建描述文本
        attempt_text = t(interaction, 'first_attempt') if attempt_number == 1 else t(interaction, 'second_attempt')
        extra_text = f"\n🎁 {t(interaction, 'available_extra')}: {extra_attempts}" if extra_attempts > 0 else ""
        
        embed = discord.Embed(
            title=t(interaction, 'challenge_title'),
            description=f"📋 **{t(interaction, 'today')} {attempt_text}**{extra_text}\n\n"
                       f"{t(interaction, 'level_progression')}\n\n"
                       f"**{t(interaction, 'rules')}:**\n"
                       f"• {t(interaction, 'rule_1')}\n"
                       f"• {t(interaction, 'rule_2')}\n"
                       f"• {t(interaction, 'rule_3')}",
            color=discord.Color.gold()
        )
        
        view = View(timeout=60)
        
        # 开始按钮
        start_btn = Button(label=t(interaction, 'start_challenge'), style=discord.ButtonStyle.success)
        async def start_callback(btn_interaction):
            await start_level(btn_interaction, progress, DIFFICULTY_EASY, attempt_number)
        start_btn.callback = start_callback
        view.add_item(start_btn)
        
        # 查看奖励按钮
        reward_btn = Button(label=t(interaction, 'view_rewards'), style=discord.ButtonStyle.primary)
        async def reward_callback(btn_interaction):
            await show_reward_preview(btn_interaction)
        reward_btn.callback = reward_callback
        view.add_item(reward_btn)
        
        # 排行榜按钮
        leaderboard_btn = Button(label=t(interaction, 'leaderboard'), style=discord.ButtonStyle.secondary)
        async def leaderboard_callback(btn_interaction):
            await show_leaderboard(btn_interaction)
        leaderboard_btn.callback = leaderboard_callback
        view.add_item(leaderboard_btn)
        
        embed.set_footer(text=f"📅 {t(interaction, 'challenge_reset_note')}")
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    except Exception as e:
        print(f"[Error] show_main_menu: {e}")
        import traceback
        traceback.print_exc()
        try:
            await interaction.followup.send(
                f"Error in main menu: {str(e)[:100]}",
                ephemeral=True
            )
        except Exception as e2:
            print(f"[Error] Failed to send error message: {e2}")

async def show_reward_preview(interaction: discord.Interaction):
    """显示奖励预览"""
    rewards_config = {
        TIER_BRONZE: db.get_rewards_by_tier(TIER_BRONZE),
        TIER_SILVER: db.get_rewards_by_tier(TIER_SILVER),
        TIER_GOLD: db.get_rewards_by_tier(TIER_GOLD)
    }
    
    embed = discord.Embed(
        title=t(interaction, 'reward_preview'),
        color=discord.Color.gold()
    )
    
    # 铜级奖励
    bronze_text = ""
    for item in rewards_config.get(TIER_BRONZE, []):
        bronze_text += f"• {item['name_en']} x{item['quantity']}\n"
    if not bronze_text:
        bronze_text = "• Platinum Coin x100\n• Health Potion x10\n• Teleport Scroll x5"
    embed.add_field(
        name=f"🥉 BRONZE ({t(interaction, 'complete_easy')})",
        value=f"```\n{bronze_text}\n```",
        inline=False
    )
    
    # 银级奖励
    silver_text = ""
    for item in rewards_config.get(TIER_SILVER, []):
        silver_text += f"• {item['name_en']} x{item['quantity']}\n"
    if not silver_text:
        silver_text = "• Platinum Coin x500\n• Advanced HP Potion x20\n• Enchant Scroll x5\n• Random Costume Shard x3"
    embed.add_field(
        name=f"🥈 SILVER ({t(interaction, 'complete_medium')})",
        value=f"```\n{silver_text}\n```",
        inline=False
    )
    
    # 金级奖励
    gold_text = ""
    for item in rewards_config.get(TIER_GOLD, []):
        gold_text += f"• {item['name_en']} x{item['quantity']}\n"
    if not gold_text:
        gold_text = "• Platinum Coin x2000\n• Superior HP Potion x30\n• Blessing Scroll x10\n• Limited Title (7 Days)\n• Random Mount Shard x5"
    embed.add_field(
        name=f"🥇 GOLD ({t(interaction, 'complete_hard')})",
        value=f"```\n{gold_text}\n```",
        inline=False
    )
    
    await interaction.response.send_message(embed=embed, view=RewardView(), ephemeral=True)

async def show_leaderboard(interaction: discord.Interaction):
    """显示排行榜"""
    today = get_today_date()
    leaderboard = db.get_leaderboard(today, 10)
    
    embed = discord.Embed(
        title=t(interaction, 'today_leaderboard'),
        color=discord.Color.blue()
    )
    
    if not leaderboard:
        embed.add_field(name=t(interaction, 'no_entries'), value=t(interaction, 'be_first'), inline=False)
    else:
        for i, entry in enumerate(leaderboard, 1):
            rank_emoji = {1: '🥇', 2: '🥈', 3: '🥉'}.get(i, f'{i}.')
            embed.add_field(
                name=f"{rank_emoji} {entry['discord_username']}",
                value=f"{t(interaction, 'total_time')}: {format_time(entry['total_time'])} | {t(interaction, 'wrong_attempts')}: {entry['total_wrong']}",
                inline=False
            )
    
    # 查询玩家自己的排名
    player_rank = db.get_player_rank(str(interaction.user.id), today)
    if player_rank:
        embed.set_footer(text=f"{t(interaction, 'your_rank')}: #{player_rank} | {t(interaction, 'leaderboard_reset_note')}")
    else:
        embed.set_footer(text=t(interaction, 'leaderboard_reset_note'))
    
    await interaction.response.send_message(embed=embed, view=LeaderboardView())  # 全部可见

async def get_questions_for_player(discord_id, challenge_date, attempt_number=1):
    """根据刷新模式和挑战次数获取玩家题目"""
    settings = db.get_refresh_settings()
    mode = settings.get('mode', REFRESH_MODE_DAILY)
    
    if mode == REFRESH_MODE_PER_PLAYER:
        # 每名玩家题目不同模式
        if attempt_number == 2:
            # 第二次挑战，确保题目不同
            used_ids = db.get_used_question_ids(discord_id, challenge_date)
            return db.get_or_create_player_questions(discord_id, challenge_date, attempt_number, used_ids)
        else:
            return db.get_or_create_player_questions(discord_id, challenge_date, attempt_number)
    else:
        # 每日统一题目模式（包括daily、random、manual）
        # 对于统一模式，第二次挑战也使用统一题目（所有玩家都一样的第二次题目）
        daily = db.get_daily_questions(challenge_date)
        if daily and attempt_number == 2:
            # 为第二次挑战生成不同的统一题目
            import random
            easy_questions = db.get_questions_by_difficulty('easy')
            medium_questions = db.get_questions_by_difficulty('medium')
            hard_questions = db.get_questions_by_difficulty('hard')
            
            # 排除第一次使用的题目
            if daily['easy']:
                easy_questions = [q for q in easy_questions if q['id'] != daily['easy']['id']]
            if daily['medium']:
                medium_questions = [q for q in medium_questions if q['id'] != daily['medium']['id']]
            if daily['hard']:
                hard_questions = [q for q in hard_questions if q['id'] != daily['hard']['id']]
            
            if easy_questions and medium_questions and hard_questions:
                return {
                    'date': challenge_date,
                    'easy': random.choice(easy_questions),
                    'medium': random.choice(medium_questions),
                    'hard': random.choice(hard_questions)
                }
        return daily

async def start_level(interaction: discord.Interaction, progress, difficulty, attempt_number=1):
    """开始关卡"""
    today = get_today_date()
    user_id = str(interaction.user.id)
    
    daily_questions = await get_questions_for_player(user_id, today, attempt_number)
    
    if not daily_questions:
        await interaction.response.send_message(
            t(interaction, 'error_not_ready'),
            ephemeral=True
        )
        return
    
    question = daily_questions.get(difficulty)
    if not question:
        await interaction.response.send_message(
            t(interaction, 'error_not_found'),
            ephemeral=True
        )
        return
    
    # 更新状态
    new_state = {
        DIFFICULTY_EASY: STATE_EASY_IN_PROGRESS,
        DIFFICULTY_MEDIUM: STATE_MEDIUM_IN_PROGRESS,
        DIFFICULTY_HARD: STATE_HARD_IN_PROGRESS
    }.get(difficulty)
    
    # 更新进度状态和开始时间，同时保存题目ID以确保一致性
    updates = {
        'state': new_state,
        f'{difficulty}_start_time': datetime.now().isoformat(),
        f'{difficulty}_question_id': question['id']
    }
    db.update_progress(user_id, today, attempt_number, **updates)
    
    # 刷新进度（但保持使用当前的question对象）
    progress = db.get_or_create_progress(
        user_id,
        interaction.user.name,
        today,
        attempt_number
    )
    
    # 创建游戏界面（使用传入的question确保一致性）
    view = GameView(progress, question, difficulty, interaction)
    
    attempts_left = MAX_ATTEMPTS_PER_LEVEL - progress.get(f'{difficulty}_wrong_attempts', 0)
    
    difficulty_names = {
        DIFFICULTY_EASY: t(interaction, 'easy'),
        DIFFICULTY_MEDIUM: t(interaction, 'medium'),
        DIFFICULTY_HARD: t(interaction, 'hard')
    }
    
    embed = discord.Embed(
        title=f"{get_difficulty_emoji(difficulty)} {t(interaction, 'level')} {list(difficulty_names.keys()).index(difficulty) + 1}: {difficulty_names[difficulty]}",
        description=f"{create_heart_display(attempts_left)}\n\n"
                   f"**{t(interaction, 'clue')}:** {question['clue']}\n"
                   f"**{t(interaction, 'letters')}:** {len(question['answer'])} ({' '.join(['_'] * len(question['answer']))})",
        color=discord.Color.blue()
    )
    
    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

async def resume_challenge(interaction: discord.Interaction, progress):
    """恢复挑战进度"""
    state = progress['state']
    attempt_number = progress.get('attempt_number', 1)
    
    if state == STATE_EASY_IN_PROGRESS:
        await start_level(interaction, progress, DIFFICULTY_EASY, attempt_number)
    elif state == STATE_EASY_COMPLETED:
        await show_level_complete(interaction, progress, DIFFICULTY_EASY)
    elif state == STATE_MEDIUM_IN_PROGRESS:
        await start_level(interaction, progress, DIFFICULTY_MEDIUM, attempt_number)
    elif state == STATE_MEDIUM_COMPLETED:
        await show_level_complete(interaction, progress, DIFFICULTY_MEDIUM)
    elif state == STATE_HARD_IN_PROGRESS:
        await start_level(interaction, progress, DIFFICULTY_HARD, attempt_number)
    else:
        await show_challenge_result(interaction, progress)

async def check_answer(interaction: discord.Interaction, progress, question, difficulty, answer):
    """检查答案"""
    today = get_today_date()
    correct_answer = question['answer'].upper().replace(' ', '')
    user_answer = answer.upper().replace(' ', '')
    
    if user_answer == correct_answer:
        # 答案正确
        start_time = datetime.fromisoformat(progress[f'{difficulty}_start_time'])
        completion_time = int((datetime.now() - start_time).total_seconds())
        
        # 更新进度
        new_state = {
            DIFFICULTY_EASY: STATE_EASY_COMPLETED,
            DIFFICULTY_MEDIUM: STATE_MEDIUM_COMPLETED,
            DIFFICULTY_HARD: STATE_COMPLETED
        }.get(difficulty)
        
        updates = {
            'state': new_state,
            f'{difficulty}_completed': True,
            f'{difficulty}_completion_time': completion_time
        }
        
        # 如果完成高难度，计算总时间
        if difficulty == DIFFICULTY_HARD:
            total_time = (
                progress.get('easy_completion_time', 0) +
                progress.get('medium_completion_time', 0) +
                completion_time
            )
            updates['total_time'] = total_time
        
        # 从progress获取attempt_number
        attempt_number = progress.get('attempt_number', 1)
        db.update_progress(str(interaction.user.id), today, attempt_number, **updates)
        
        # 刷新进度
        progress = db.get_or_create_progress(
            str(interaction.user.id),
            interaction.user.name,
            today,
            attempt_number
        )
        
        await show_level_complete(interaction, progress, difficulty)
    else:
        # 答案错误
        wrong_attempts = progress.get(f'{difficulty}_wrong_attempts', 0) + 1
        # 从progress获取attempt_number
        attempt_number = progress.get('attempt_number', 1)
        
        db.update_progress(
            str(interaction.user.id),
            today,
            attempt_number,
            **{f'{difficulty}_wrong_attempts': wrong_attempts}
        )
        
        attempts_left = MAX_ATTEMPTS_PER_LEVEL - wrong_attempts
        
        if attempts_left <= 0:
            # 失败
            new_state = {
                DIFFICULTY_EASY: STATE_FAILED_EASY,
                DIFFICULTY_MEDIUM: STATE_FAILED_MEDIUM,
                DIFFICULTY_HARD: STATE_FAILED_HARD
            }.get(difficulty)
            
            db.update_progress(str(interaction.user.id), today, attempt_number, state=new_state)
            
            # 刷新进度
            progress = db.get_or_create_progress(
                str(interaction.user.id),
                interaction.user.name,
                today,
                attempt_number
            )
            
            await show_challenge_failed(interaction, progress, difficulty)
        else:
            # 显示错误提示
            embed = discord.Embed(
                title=t(interaction, 'wrong_answer'),
                description=f"{t(interaction, 'attempts_left')}: {create_heart_display(attempts_left)}\n\n{t(interaction, 'try_again')}",
                color=discord.Color.red()
            )
            
            view = View(timeout=30)
            continue_btn = Button(label=t(interaction, 'continue'), style=discord.ButtonStyle.primary)
            async def continue_callback(btn_interaction):
                await start_level(btn_interaction, progress, difficulty, attempt_number)
            continue_btn.callback = continue_callback
            view.add_item(continue_btn)
            
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

async def show_level_complete(interaction: discord.Interaction, progress, difficulty):
    """显示关卡完成界面 - 完成时立即发放该级别奖励"""
    today = get_today_date()
    user_id = str(interaction.user.id)
    username = interaction.user.name
    attempt_number = progress.get('attempt_number', 1)
    question_id = progress[f'{difficulty}_question_id']
    question = db.get_question(question_id)
    
    completion_time = progress.get(f'{difficulty}_completion_time', 0)
    wrong_attempts = progress.get(f'{difficulty}_wrong_attempts', 0)
    
    difficulty_index = ['easy', 'medium', 'hard'].index(difficulty)
    
    # 确定当前级别的奖励等级
    tier_map = {
        DIFFICULTY_EASY: TIER_BRONZE,
        DIFFICULTY_MEDIUM: TIER_SILVER,
        DIFFICULTY_HARD: TIER_GOLD
    }
    current_tier = tier_map.get(difficulty)
    
    # 检查是否已发放过该级别奖励
    level_codes = db.get_level_reward_codes(user_id, today, attempt_number)
    current_code = level_codes.get(difficulty)
    
    # 如果还没有发放该级别奖励，立即发放
    if not current_code and current_tier:
        code = db.get_next_available_code(current_tier)
        if code:
            # 派发兑换码
            db.dispense_code(code, user_id, username, today)
            # 记录到对应级别字段
            db.set_level_reward_code(user_id, today, attempt_number, difficulty, code)
            current_code = code
    
    embed = discord.Embed(
        title=f"✅ {t(interaction, 'level')} {difficulty_index + 1} {t(interaction, 'level_completed')}!",
        description=f"**{t(interaction, 'answer_label')}:** {question['answer']}\n"
                   f"**{t(interaction, 'time_used')}:** {format_time(completion_time)}\n"
                   f"**{t(interaction, 'wrong_attempts')}:** {wrong_attempts}/{MAX_ATTEMPTS_PER_LEVEL}",
        color=discord.Color.green()
    )
    
    # 显示刚获得的奖励
    if current_code and current_tier:
        tier_names = {
            TIER_BRONZE: t(interaction, 'reward_bronze'),
            TIER_SILVER: t(interaction, 'reward_silver'),
            TIER_GOLD: t(interaction, 'reward_gold')
        }
        embed.add_field(
            name=f"🎁 {t(interaction, 'reward_earned')}: {tier_names.get(current_tier, current_tier.upper())}",
            value=f"```{current_code}```",
            inline=False
        )
    
    view = LevelCompleteView(progress, difficulty, interaction)
    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

async def show_challenge_failed(interaction: discord.Interaction, progress, failed_difficulty):
    """显示挑战失败界面"""
    today = get_today_date()
    
    # 根据失败前的状态确定奖励
    tier = get_reward_tier_from_state(progress['state'])
    
    if not tier:
        # 低难度失败，无奖励
        embed = discord.Embed(
            title=t(interaction, 'challenge_failed'),
            description=t(interaction, 'no_reward'),
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    # 有奖励
    embed = discord.Embed(
        title=t(interaction, 'challenge_failed'),
        description=f"{t(interaction, 'no_reward')}\n\n",
        color=discord.Color.red()
    )
    
    # 显示已完成的关卡
    completed_levels = []
    if progress.get('easy_completed'):
        completed_levels.append(f"✅ {t(interaction, 'easy')}")
    if progress.get('medium_completed'):
        completed_levels.append(f"✅ {t(interaction, 'medium')}")
    if progress.get('hard_completed'):
        completed_levels.append(f"✅ {t(interaction, 'hard')}")
    
    failed_level_name = t(interaction, failed_difficulty)
    embed.add_field(
        name=t(interaction, 'progress'),
        value='\n'.join(completed_levels) + f"\n❌ {failed_level_name}",
        inline=False
    )
    
    embed.add_field(
        name=f"🎁 {t(interaction, 'consolation_reward')}: {tier.upper()}",
        value=f"({t(interaction, 'reward_from_highest')})",
        inline=False
    )
    
    # 派发奖励
    await dispense_reward(interaction, progress, tier, is_consolation=True)

async def dispense_reward(interaction: discord.Interaction, progress, tier, is_consolation=False):
    """派发奖励"""
    today = get_today_date()
    
    # 检查用户是否已经领取过奖励
    existing_code = progress.get('reward_code')
    if existing_code:
        # 已经领取过，显示之前的兑换码
        embed = discord.Embed(
            title=t(interaction, 'reward_claimed'),
            description=f"{t(interaction, 'your_code')}:\n```\n{existing_code}\n```",
            color=discord.Color.gold()
        )
        await interaction.response.send_message(
            embed=embed, 
            view=RewardClaimedView(existing_code, interaction), 
            ephemeral=True
        )
        return
    
    # 获取兑换码
    code = db.get_next_available_code(tier)
    
    if not code:
        # 兑换码库存不足
        await interaction.response.send_message(
            t(interaction, 'out_of_stock'),
            ephemeral=True
        )
        return
    
    # 派发兑换码
    db.dispense_code(
        code,
        str(interaction.user.id),
        interaction.user.name,
        today
    )
    
    # 从progress获取attempt_number并更新玩家进度，标记挑战为已完成
    attempt_number = progress.get('attempt_number', 1)
    db.update_progress(
        str(interaction.user.id),
        today,
        attempt_number,
        state=STATE_COMPLETED,
        reward_code=code,
        reward_tier=tier
    )
    
    # 显示奖励
    embed = discord.Embed(
        title=t(interaction, 'reward_claimed') if not is_consolation else t(interaction, 'consolation_reward'),
        description=f"**{t(interaction, 'your_code')}:** {get_tier_emoji(tier)} {tier.upper()}",
        color=discord.Color.gold()
    )
    
    embed.add_field(
        name=t(interaction, 'your_code'),
        value=f"```\n{code}\n```",
        inline=False
    )
    
    # 显示奖励内容
    rewards = db.get_rewards_by_tier(tier)
    reward_text = ""
    if rewards:
        for item in rewards:
            reward_text += f"✓ {item['name_en']} x{item['quantity']}\n"
    else:
        # 默认奖励内容
        default_rewards = {
            TIER_BRONZE: "✓ Platinum Coin x100\n✓ Health Potion x10\n✓ Teleport Scroll x5",
            TIER_SILVER: "✓ Platinum Coin x500\n✓ Advanced HP Potion x20\n✓ Enchant Scroll x5\n✓ Random Costume Shard x3",
            TIER_GOLD: "✓ Platinum Coin x2000\n✓ Superior HP Potion x30\n✓ Blessing Scroll x10\n✓ Limited Title (7 Days)\n✓ Random Mount Shard x5"
        }
        reward_text = default_rewards.get(tier, "")
    
    embed.add_field(
        name=f"{t(interaction, 'reward_preview')}:",
        value=f"```\n{reward_text}\n```",
        inline=False
    )
    
    embed.set_footer(text="Use this code in-game before expiration")
    
    await interaction.response.send_message(embed=embed, view=RewardClaimedView(code, interaction), ephemeral=True)

async def show_challenge_result(interaction: discord.Interaction, progress):
    """显示已完成挑战的结果"""
    try:
        print(f"[DEBUG] show_challenge_result called, progress: {progress}")
        state = progress.get('state', '')
        attempt_number = progress.get('attempt_number', 1)
        attempt_text = "First" if attempt_number == 1 else "Second"
        
        if state == STATE_COMPLETED:
            easy_time = progress.get('easy_completion_time', 0) or 0
            medium_time = progress.get('medium_completion_time', 0) or 0
            hard_time = progress.get('hard_completion_time', 0) or 0
            total_time = progress.get('total_time', 0) or 0
            
            embed = discord.Embed(
                title=f"🏆 {attempt_text} Challenge Completed!",
                description=f"You have completed your {attempt_text} challenge for today!\n\n"
                           f"✅ Easy: {format_time(easy_time)}\n"
                           f"✅ Medium: {format_time(medium_time)}\n"
                           f"✅ Hard: {format_time(hard_time)}\n\n"
                           f"⏱️ **Total Time:** {format_time(total_time)}",
                color=discord.Color.gold()
            )
            
            reward_code = progress.get('reward_code')
            if reward_code:
                embed.add_field(
                    name="Your Redemption Code",
                    value=f"```\n{reward_code}\n```",
                    inline=False
                )
        else:
            embed = discord.Embed(
                title="Today's Challenge",
                description=f"{attempt_text} challenge has ended. Come back tomorrow!",
                color=discord.Color.blue()
            )
        
        embed.set_footer(text="📅 Leaderboard resets daily at 10:00 AM (UTC+8)\n📞 Need help? https://discord.gg/jxm8tjkttF")
        await interaction.response.send_message(embed=embed, ephemeral=True)
        print("[DEBUG] show_challenge_result completed successfully")
    except Exception as e:
        print(f"[Error] show_challenge_result: {e}")
        import traceback
        traceback.print_exc()
        try:
            await interaction.followup.send(
                f"Error: {str(e)[:100]}",
                ephemeral=True
            )
        except:
            pass

# ========== Discord 命令 ==========

@client.event
async def on_ready():
    """Bot 启动事件"""
    print(f'{client.user} has connected to Discord!')
    print(f'Bot is in {len(client.guilds)} guilds')
    
    # 设置 bot 活动状态
    activity = discord.Activity(type=discord.ActivityType.playing, name="Misty Monsters")
    await client.change_presence(activity=activity)
    
    # 启动定时任务调度器（后台线程）
    import threading
    from scheduler import run_scheduler
    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()
    print("[Scheduler] 定时任务调度器已启动（后台线程）")

# ── Teon R: Misty Monsters 按钮交互处理器 ──
@client.event
async def on_interaction(interaction: discord.Interaction):
    """拦截 mm_ 开头的按钮交互"""
    if interaction.type == discord.InteractionType.component:
        custom_id = interaction.data.get("custom_id", "")
        if custom_id and custom_id.startswith("mm_"):
            await handle_button_interaction(interaction, client)
            return


@client.tree.command(name="ping", description="Test if bot responds")
async def ping_command(interaction: discord.Interaction):
    """测试命令"""
    if not await check_channel(interaction):
        return
    await interaction.response.send_message("🏓 Pong!", ephemeral=True)


@client.tree.command(name="game", description="Start playing Teon R: Misty Monsters")
async def game_command(interaction: discord.Interaction):
    """Teon R: Misty Monsters 游戏主命令"""
    if not await check_channel(interaction):
        return
    try:
        ui = MistyMonstersUI(client)
        if interaction.response.is_done():
            await interaction.followup.send("⏳ 正在加载...", ephemeral=True)
        await ui.show_challenge(interaction)
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print(f"[ERROR] /game command failed: {e}\n{tb}")
        try:
            if interaction.response.is_done():
                await interaction.followup.send(f"❌ 出错了: {e}", ephemeral=True)
            else:
                await interaction.response.send_message(f"❌ 出错了: {e}", ephemeral=True)
        except:
            pass

@client.tree.command(name="leaderboard", description="View today's leaderboard")
async def leaderboard_command(interaction: discord.Interaction):
    """排行榜 - Misty Monsters"""
    if not await check_channel(interaction):
        return
    locale = str(interaction.locale)
    today = today_str()
    db = get_db()
    leaderboard = db.get_today_leaderboard(today)

    # 公共消息固定显示英文
    embed = discord.Embed(
        title="🏆 Today's Leaderboard",
        description="Players who completed all 3 levels today (sorted by total time)\nReset: Daily 10:00 (UTC+8)",
        color=0xf0d060,
    )

    if not leaderboard:
        embed.add_field(
            name="No data yet",
            value="No one has completed all 3 levels yet. Use `/game` to start!",
            inline=False,
        )
    else:
        for i, entry in enumerate(leaderboard[:10]):
            total_min = int(entry["total_time"] // 60)
            total_sec = int(entry["total_time"] % 60)
            medal = ["🥇", "🥈", "🥉"][i] if i < 3 else f"{i+1}."
            name = entry.get("discord_username", "Unknown")[:20]
            embed.add_field(
                name=f"{medal} {name}",
                value=f"Total: {total_min}m {total_sec}s",
                inline=False,
            )

    await interaction.response.send_message(embed=embed)

@client.tree.command(name="rules", description="View game rules")
async def rules_command(interaction: discord.Interaction):
    """规则说明 - Misty Monsters"""
    if not await check_channel(interaction):
        return
    locale = str(interaction.locale)
    embed = discord.Embed(
        title=localize(locale, "📜 Teon R: Misty Monsters 规则", "📜 Teon R: Misty Monsters 規則", "📜 Teon R: Misty Monsters Rules"),
        description=localize(locale, 
            "**猜图游戏：看处理后的图片猜怪物名字！**\n\n"
            "━━━━━━━━━━━━━━━━\n"
            "**🎮 基本玩法**\n"
            "• 每天 1 次挑战，三档难度依次通关\n"
            "• 容易 → 中等 → 困难，不可跳过\n"
            "• 进度当日保留，随时可用 `/game` 继续\n\n"
            "**📊 三档难度**\n"
            "🔮 **容易** — 图片 + 马赛克 → 奖励 1 张抽奖券\n"
            "🌑 **中等** — 剪影 + 马赛克 → 奖励 2 张抽奖券\n"
            "💀 **困难** — 剪影 + 马赛克 + 半幅遮罩 → 奖励 3 张抽奖券\n\n"
            "**🎭 困难特殊机制**\n"
            "• 可消耗 1 张抽奖券移动遮罩位置（左→右 或 上→下）\n"
            "• 复位不收费，但只能使用 1 次\n\n"
            "**💡 提示**\n"
            "• 答错 3 次后自动显示首字母提示 + 随机幽默嘲讽\n"
            "• 答错次数不限，尽情尝试吧！\n\n"
            "**🎟️ 抽奖系统**\n"
            "• 通关获取抽奖券，随时可抽奖\n"
            "• 抽到奖励即时到账（物品名称+兑换码）\n"
            "• 支持批量/单次抽奖\n\n"
            "**📤 分享**\n"
            "• 通关后可分享到当前服务器\n"
            "• 分享者和被分享者各得 1 张抽奖券\n"
            "• *仅当前服务器有效*\n\n"
            "**🏆 排行榜**\n"
            "• 按当日总用时排名\n"
            "• 每日第1名额外获得 1 张抽奖券\n"
            "• 还可提交自定义嘲讽 → 审核通过后出现在随机嘲讽中！\n\n"
            "**⏰ 重置时间**\n"
            "• 每日 **10:00 (UTC+8)** 重置：\n"
            "  - 抽奖券归零\n"
            "  - 挑战进度重置\n"
            "  - 排行榜结算\n"
            "• 昨日第1名可在次日首次登录时领取奖励 + 提交嘲讽\n\n"
            "━━━━━━━━━━━━━━━━\n"
            "🎮 使用 `/game` 开始挑战！\n\n"
            "📞 需要帮助？加入支持服务器：https://discord.gg/jxm8tjkttF",
            "**猜圖遊戲：看處理後的圖片猜怪物名字！**\n\n"
            "━━━━━━━━━━━━━━━━\n"
            "**🎮 基本玩法**\n"
            "• 每天 1 次挑戰，三檔難度依次通關\n"
            "• 容易 → 中等 → 困難，不可跳過\n"
            "• 進度當日保留，隨時可用 `/game` 繼續\n\n"
            "**📊 三檔難度**\n"
            "🔮 **容易** — 圖片 + 馬賽克 → 獎勵 1 張抽獎券\n"
            "🌑 **中等** — 剪影 + 馬賽克 → 獎勵 2 張抽獎券\n"
            "💀 **困難** — 剪影 + 馬賽克 + 半幅遮罩 → 獎勵 3 張抽獎券\n\n"
            "**🎭 困難特殊機制**\n"
            "• 可消耗 1 張抽獎券移動遮罩位置（左→右 或 上→下）\n"
            "• 復位不收費，但只能使用 1 次\n\n"
            "**💡 提示**\n"
            "• 答錯 3 次後自動顯示首字母提示 + 隨機幽默嘲諷\n"
            "• 答錯次數不限，盡情嘗試吧！\n\n"
            "**🎟️ 抽獎系統**\n"
            "• 通關獲取抽獎券，隨時可抽獎\n"
            "• 抽到獎勵即時到賬（物品名稱+兌換碼）\n"
            "• 支持批量/單次抽獎\n\n"
            "**📤 分享**\n"
            "• 通關後可分享到當前服務器\n"
            "• 分享者和被分享者各得 1 張抽獎券\n"
            "• *僅當前服務器有效*\n\n"
            "**🏆 排行榜**\n"
            "• 按當日總用時排名\n"
            "• 每日第1名額外獲得 1 張抽獎券\n"
            "• 還可提交自定義嘲諷 → 審核通過後出現在隨機嘲諷中！\n\n"
            "**⏰ 重置時間**\n"
            "• 每日 **10:00 (UTC+8)** 重置：\n"
            "  - 抽獎券歸零\n"
            "  - 挑戰進度重置\n"
            "  - 排行榜結算\n"
            "• 昨日第1名可在次日首次登錄時領取獎勵 + 提交嘲諷\n\n"
            "━━━━━━━━━━━━━━━━\n"
            "🎮 使用 `/game` 開始挑戰！\n\n"
            "📞 需要幫助？加入支援伺服器：https://discord.gg/jxm8tjkttF",
            "**Guess the monster from processed images!**\n\n"
            "━━━━━━━━━━━━━━━━\n"
            "**🎮 Gameplay**\n"
            "• 1 challenge per day, 3 difficulty levels in order\n"
            "• Easy → Medium → Hard, cannot skip\n"
            "• Progress saved, continue anytime with `/game`\n\n"
            "**📊 Difficulty Levels**\n"
            "🔮 **Easy** — Image + Mosaic → 1 Ticket\n"
            "🌑 **Medium** — Silhouette + Mosaic → 2 Tickets\n"
            "💀 **Hard** — Silhouette + Mosaic + Half Mask → 3 Tickets\n\n"
            "**🎭 Hard Special**\n"
            "• Spend 1 ticket to move mask (left↔right or top↔bottom)\n"
            "• Reset is free, but only usable once\n\n"
            "**💡 Hints**\n"
            "• Auto-show first letter + random humorous taunt after 3 wrong guesses\n"
            "• Unlimited attempts, keep trying!\n\n"
            "**🎟️ Lottery**\n"
            "• Earn tickets from levels, draw anytime\n"
            "• Instant rewards (item name + redemption code)\n"
            "• Batch/single draw supported\n\n"
            "**📤 Share**\n"
            "• Share to current server after clearing a level\n"
            "• Both sharer and joiner get 1 ticket\n"
            "• *Only valid in current server*\n\n"
            "**🏆 Leaderboard**\n"
            "• Ranked by total completion time\n"
            "• Daily #1 gets 1 bonus ticket\n"
            "• And can submit a custom taunt → appears in random taunts after review!\n\n"
            "**⏰ Reset Time**\n"
            "• Daily **10:00 (UTC+8)**:\n"
            "  - Tickets reset to 0\n"
            "  - Challenge resets\n"
            "  - Leaderboard settles\n"
            "• Yesterday's #1 gets reward on first login\n\n"
            "━━━━━━━━━━━━━━━━\n"
            "🎮 Use `/game` to start!\n\n"
            "📞 Need help? Join our support server: https://discord.gg/jxm8tjkttF"),
        color=0xc8a87c,
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)

@client.tree.command(name="profile", description="View your profile and stats")
async def profile_command(interaction: discord.Interaction):
    """个人资料 - Misty Monsters"""
    if not await check_channel(interaction):
        return
    locale = str(interaction.locale)
    user_id = str(interaction.user.id)
    today = today_str()

    db = get_db()
    progress = db.get_or_create_progress(user_id, today, str(interaction.user))
    tickets = db.get_tickets(user_id, today)

    embed = discord.Embed(
        title=localize(locale,
            f"👤 {interaction.user.name} 的个人资料",
            f"👤 {interaction.user.name} 的個人資料",
            f"👤 {interaction.user.name}'s Profile"),
        color=0xc8a87c,
    )

    # 进度状态
    diff_status = []
    for d in DIFFICULTIES:
        label = get_diff_label_short(d, locale)
        if progress.get(f"{d}_completed"):
            diff_status.append(f"✅ {label}")
        elif progress.get(f"{d}_wrong_attempts", 0) > 0:
            diff_status.append(f"⏳ {label} ({progress[f'{d}_wrong_attempts']}x)")
        else:
            diff_status.append(f"⬜ {label}")

    embed.add_field(
        name=localize(locale, "🎮 今日进度", "🎮 今日進度", "🎮 Today's Progress"),
        value="\n".join(diff_status),
        inline=False,
    )

    # 奖券
    embed.add_field(
        name=localize(locale, "🎟️ 抽奖券", "🎟️ 抽獎券", "🎟️ Tickets"),
        value=f"**{tickets}** {localize(locale, "张", "張", "available")}\n"
              f"{localize(locale, '每日 10:00 (UTC+8) 重置', '每日 10:00 (UTC+8) 重置', 'Resets daily at 10:00 (UTC+8)')}",
        inline=False,
    )

    # 排行榜排名
    lb = db.get_today_leaderboard(today)
    rank = next((i+1 for i, e in enumerate(lb) if e["discord_id"] == user_id), None)
    if rank:
        entry = next(e for e in lb if e["discord_id"] == user_id)
        total_min = int(entry["total_time"] // 60)
        total_sec = int(entry["total_time"] % 60)
        embed.add_field(
            name=localize(locale, "🏆 今日排名", "🏆 今日排名", "🏆 Today's Rank"),
            value=f"#{rank} | {localize(locale, f'总用时 {total_min}分{total_sec}秒', f'總用時 {total_min}分{total_sec}秒', f'Total: {total_min}m {total_sec}s')}",
            inline=False,
        )

    # 检查昨日冠军奖励
    yesterday = yesterday_str()
    winner = db.get_yesterday_winner(yesterday)
    if winner and winner["discord_id"] == user_id:
        rank_msg = localize(locale,
            "🏆 你是昨日最快完成挑战第一名！\n🎟️ 已获得 1 张额外抽奖券奖励",
            "🏆 你是昨日最快完成挑戰第一名！\n🎟️ 已獲得 1 張額外抽獎券獎勵",
            "🏆 You were yesterday's fastest! 🎟️ +1 ticket bonus")
        
        # 如果今天还没领过奖励，发奖
        if not db.check_rank_bonus(user_id, today):
            db.award_rank_bonus(user_id, today)
            rank_msg = localize(locale,
                "🎉 恭喜你获得昨日最快完成挑战第一名！\n已发放 1 张抽奖券到你的账户 🎟️",
                "🎉 恭喜你獲得昨日最快完成挑戰第一名！\n已發放 1 張抽獎券到你的賬戶 🎟️",
                "🎉 Congratulations! You were yesterday's fastest!\n1 ticket has been added to your account 🎟️")
        
        embed.add_field(
            name=localize(locale, "🎉 昨日冠军", "🎉 昨日冠軍", "🎉 Yesterday's #1"),
            value=rank_msg,
            inline=False,
        )
        
        # 同时检查自定义嘲讽提交权限
        existing = db.cursor.execute(
            "SELECT COUNT(*) as cnt FROM custom_taunts WHERE submitter_discord_id = ?",
            (user_id,)
        ).fetchone()
        if existing and existing["cnt"] == 0:
            embed.add_field(
                name=localize(locale, "💬 自定义嘲讽", "💬 自定義嘲諷", "💬 Custom Taunt"),
                value=localize(locale,
                    "作为昨日冠军，你可以提交一条自定义嘲讽语句！\n点下方按钮提交，审核通过后会在游戏中随机出现。",
                    "作為昨日冠軍，你可以提交一條自定義嘲諷語句！\n點下方按鈕提交，審核通過後會在遊戲中隨機出現。",
                    "As yesterday's #1, submit a custom taunt!\nClick the button below - it may appear in game after admin approval."),
                inline=False,
            )

    # 添加嘲讽提交按钮（如果是昨日冠军且未提交过）
    profile_view = discord.ui.View()
    if winner and winner["discord_id"] == user_id:
        existing_count = db.cursor.execute(
            "SELECT COUNT(*) as cnt FROM custom_taunts WHERE submitter_discord_id = ?",
            (user_id,)
        ).fetchone()["cnt"]
        if existing_count == 0:
            taunt_btn = discord.ui.Button(
                label=localize(locale, "💬 提交嘲讽", "💬 提交嘲諷", "💬 Submit Taunt"),
                style=discord.ButtonStyle.secondary,
                custom_id="mm_submit_taunt",
            )
            profile_view.add_item(taunt_btn)
    
    await interaction.response.send_message(embed=embed, view=profile_view, ephemeral=True)

async def is_admin(interaction: discord.Interaction) -> bool:
    """检查用户是否为管理员"""
    # 调试信息
    print(f"[Admin Check] User: {interaction.user.id}, Guild: {interaction.guild}")
    print(f"[Admin Check] DISCORD_ADMIN_ROLE_ID: {DISCORD_ADMIN_ROLE_ID}")
    
    # 检查是否为服务器所有者（最优先）
    if interaction.guild:
        owner_id = interaction.guild.owner_id
        print(f"[Admin Check] Guild Owner ID: {owner_id}")
        if interaction.user.id == owner_id:
            print("[Admin Check] User is owner - Granted")
            return True
    
    # 检查是否有管理员角色
    if DISCORD_ADMIN_ROLE_ID and interaction.guild:
        try:
            # 使用 fetch_member 获取最新成员信息
            member = await interaction.guild.fetch_member(interaction.user.id)
            user_roles = [role.id for role in member.roles]
            print(f"[Admin Check] User roles: {user_roles}")
            print(f"[Admin Check] Required role: {DISCORD_ADMIN_ROLE_ID}")
            if member and any(role.id == DISCORD_ADMIN_ROLE_ID for role in member.roles):
                print("[Admin Check] User has admin role - Granted")
                return True
            else:
                print("[Admin Check] User does not have admin role")
        except Exception as e:
            print(f"[Admin Check] Error: {e}")
    
    print("[Admin Check] Denied")
    return False

async def admin_check(interaction: discord.Interaction) -> bool:
    """管理员权限检查包装器"""
    if not await is_admin(interaction):
        raise app_commands.CheckFailure("Permission Denied")
    return True

# ═══════════════════════════════════════════════
# 频道白名单
# ═══════════════════════════════════════════════

async def check_channel(interaction: discord.Interaction) -> bool:
    """检查频道是否在白名单中，不在则提示。返回 True=允许使用"""
    if not interaction.guild:
        return True  # DM 不限制
    mm_db = get_db()
    if not mm_db.has_whitelist(str(interaction.guild_id)):
        return True  # 未设置白名单 = 全频道可用
    if mm_db.is_channel_allowed(str(interaction.guild_id), str(interaction.channel_id)):
        return True
    # 不在白名单，列出允许的频道
    allowed = mm_db.get_allowed_channels(str(interaction.guild_id))
    # 筛选用户有权限看到的频道（排除私密/无访问权限的）
    visible = []
    for ch_id in allowed:
        try:
            ch = interaction.guild.get_channel(int(ch_id))
            if ch and ch.permissions_for(interaction.user).read_messages:
                visible.append(ch_id)
        except:
            pass
    if not visible:
        visible = allowed  # 兜底：全列出来
    channels = "\n".join(f"• <#{ch}>" for ch in visible)
    locale = get_locale(interaction)
    msg = {
        "zh-CN": f"🔒 请在以下频道使用 Bot 指令：\n{channels}",
        "zh-TW": f"🔒 請在以下頻道使用 Bot 指令：\n{channels}",
        "en": f"🔒 Please use the bot in these channels:\n{channels}",
    }.get(locale, f"🔒 Please use the bot in these channels:\n{channels}")
    try:
        await interaction.response.send_message(msg, ephemeral=True)
    except:
        pass
    return False

@client.tree.command(name="reset_all", description="[Admin Only] Reset all player progress for testing")
@app_commands.check(admin_check)
async def reset_all_command(interaction: discord.Interaction):
    """管理员命令：重置所有玩家进度"""
    # 先延迟响应，避免超时
    await interaction.response.defer(ephemeral=True)
    
    try:
        db.reset_all_progress()
        # 同时重置 Misty Monsters 数据库
        from games.misty_monsters.database import MistyDatabase
        mm_db = MistyDatabase()
        for table in ['daily_player_questions', 'player_progress', 'player_tickets', 'share_records']:
            mm_db.cursor.execute(f'DELETE FROM {table}')
        mm_db.commit()
        mm_db.close()

        embed = discord.Embed(
            title="✅ Reset Complete",
            description="All player progress has been reset!\\n\\n"
                       "Cleared data:\\n"
                       "• All crossword progress\\n"
                       "• All Misty Monsters progress, tickets, share records\\n"
                       "• All extra attempts\\n"
                       "• All referral records\\n\\n"
                       "Players can now start fresh challenges.",
            color=discord.Color.green()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
    except Exception as e:
        embed = discord.Embed(
            title="❌ Error",
            description=f"Failed to reset: {str(e)}",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

@reset_all_command.error
async def reset_all_error(interaction: discord.Interaction, error):
    """处理重置命令权限错误"""
    if isinstance(error, app_commands.CheckFailure):
        embed = discord.Embed(
            title="❌ Permission Denied",
            description="This command is only available to server owner or users with the configured admin role.",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

# ═══════════════════════════════════════════════
# /set_channel 命令
# ═══════════════════════════════════════════════

@client.tree.command(name="set_channel", description="Manage which channels the bot can be used in")
@app_commands.default_permissions(administrator=True)
@app_commands.describe(
    action='Action: "add"=allow channel, "remove"=block channel, "list"=view allowed, "all"=allow all channels',
    channel="Target channel (required for add/remove)"
)
async def set_channel_command(
    interaction: discord.Interaction,
    action: Literal["add", "remove", "list", "all"],
    channel: discord.TextChannel = None
):
    """Channel whitelist management"""
    if not interaction.guild:
        await interaction.response.send_message("This command can only be used in a server.", ephemeral=True)
        return
    
    mm_db = get_db()
    guild_id = str(interaction.guild_id)
    
    if action in ("add", "remove") and not channel:
        await interaction.response.send_message("❌ Please specify a channel.", ephemeral=True)
        return
    
    if action == "add":
        mm_db.add_allowed_channel(guild_id, str(channel.id))
        await interaction.response.send_message(f"✅ Allowed channel added: {channel.mention}", ephemeral=True)
    elif action == "remove":
        mm_db.remove_allowed_channel(guild_id, str(channel.id))
        await interaction.response.send_message(f"✅ Channel removed: {channel.mention}", ephemeral=True)
    elif action == "list":
        allowed = mm_db.get_allowed_channels(guild_id)
        if not allowed:
            await interaction.response.send_message("📋 No channel restrictions set. The bot can be used in all channels.", ephemeral=True)
        else:
            channels = "\n".join(f"• <#{ch}>" for ch in allowed)
            await interaction.response.send_message(f"📋 **Allowed channels:**\n{channels}", ephemeral=True)
    elif action == "all":
        mm_db.clear_allowed_channels(guild_id)
        await interaction.response.send_message("✅ Channel restrictions removed. The bot can now be used in all channels.", ephemeral=True)

# ========== 启动 ==========

if __name__ == '__main__':
    if not DISCORD_TOKEN:
        print("Error: DISCORD_TOKEN not found in environment variables!")
        print("Please copy .env.example to .env and fill in your Discord bot token.")
        exit(1)
    
    client.run(DISCORD_TOKEN)
