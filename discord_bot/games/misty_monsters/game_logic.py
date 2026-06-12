"""
Teon R: Misty Monsters — 游戏逻辑模块
处理游戏视图、按钮交互、答题、提示、分享、抽奖等所有 Discord 交互。
"""

import io
import random
import discord
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
from PIL import Image as PILImage

from .database import MistyDatabase
from .image_processor import (
    get_all_monsters,
    load_monster_image,
    pick_daily_images,
    generate_background,
    render_easy,
    render_medium,
    render_hard,
    random_direction,
    get_opposite_direction,
    MASK_DIRECTIONS,
    get_monster_count,
    validate_images_available,
)

# 单例数据库
_db: MistyDatabase | None = None


def get_db() -> MistyDatabase:
    global _db
    if _db is None:
        _db = MistyDatabase()
    return _db


# ─── 全局配置（可从管理后台调整）───
GAME_CONFIG = {
    "mosaic_size": 12,
    "mask_opacity": 0.85,
    "background_id": "forest",
    "wrong_attempts_before_taunt": 3,
}

# 配置持久化
_CONFIG_FILE = Path(__file__).parent / "game_config.json"

def load_config():
    global GAME_CONFIG
    try:
        if _CONFIG_FILE.exists():
            import json
            with open(_CONFIG_FILE) as f:
                data = json.load(f)
                GAME_CONFIG.update(data)
    except Exception:
        pass

def save_config_to_file():
    import json
    try:
        with open(_CONFIG_FILE, 'w') as f:
            json.dump(GAME_CONFIG, f, indent=2)
    except Exception:
        pass

# 启动时加载
load_config()

# ─── 启动健康检查 + 自动迁移内置嘲讽 ───
try:
    from .database import MistyDatabase
    _db_init = MistyDatabase()
    _hc = _db_init.health_check()
    if not _hc["ok"]:
        print("\033[91m[Misty Monsters] ⚠️ 数据库连接异常: {}\033[0m".format(_hc["error"]))
        print("\033[91m[Misty Monsters] 嘲讽将使用紧急 fallback 保底\033[0m")
    else:
        migrated = _db_init.migrate_builtin_taunts()
        if migrated > 0:
            print(f"\033[92m[Misty Monsters] 已迁移 {migrated} 条内置嘲讽到数据库\033[0m")
        _hc2 = _db_init.health_check()
        print(f"\033[92m[Misty Monsters] 数据库正常 | 共 {_hc2['count']} 条管理员嘲讽\033[0m")
    _db_init.close()
except Exception as _e:
    print(f"\033[91m[Misty Monsters] ⚠️ 数据库启动检查失败: {_e}\033[0m")
    print("\033[91m[Misty Monsters] 嘲讽将使用紧急 fallback 保底\033[0m")

# 每日重置时间（UTC+8 10:00）
RESET_HOUR = 10
CST = timezone(timedelta(hours=8))


def today_str() -> str:
    """返回今日日期字符串 YYYY-MM-DD"""
    return date.today().isoformat()


def yesterday_str() -> str:
    """返回昨日日期字符串"""
    return (date.today() - timedelta(days=1)).isoformat()


def is_after_reset() -> bool:
    """判断当前时间是否过了每日重置时间（10:00 UTC+8）"""
    now = datetime.now(CST)
    return now.hour >= RESET_HOUR

def _build_hint(answer: str, locale: str) -> str:
    """生成提示文本，支持多单词：显示各单词首字母、单词数、总字母数"""
    words = answer.strip().split()
    total_letters = len(answer.replace(" ", ""))
    word_count = len(words)

    if word_count <= 1:
        first = answer[0].upper()
        return f"\n\n💡 **{localize(locale, '提示', '提示', 'Hint')}:** {localize(locale,
            f'以「{first}」开头，共 {total_letters} 个字母',
            f'以「{first}」開頭，共 {total_letters} 個字母',
            f'Starts with {first}, {total_letters} letters')}"
    else:
        initials = "".join(w[0].upper() for w in words)
        return f"\n\n💡 **{localize(locale, '提示', '提示', 'Hint')}:** {localize(locale,
            f'{word_count} 个单词，首字母: {initials}，共 {total_letters} 个字母',
            f'{word_count} 個單詞，首字母: {initials}，共 {total_letters} 個字母',
            f'{word_count} words, starts with: {initials}, {total_letters} letters')}"


# ═══════════════════════════════════════════════
# 嘲讽文案 — 紧急保底（仅DB不可用时fallback）
# ═══════════════════════════════════════════════

FALLBACK_TAUNTS = {
    "zh-CN": [
        "🤔 看来怪物把你也难住了？别放弃！",
        "😏 冒险者，再想想？答案可能比想象中简单哦。",
        "💀 又错了一次…但坚持就是胜利！",
        "👀 试试不同的思路？有时候答案就在眼前。",
        "😂 别灰心，每个冒险者都是从猜错开始的。",
    ],
    "zh-TW": [
        "🤔 看來怪物把你也難住了？別放棄！",
        "😏 冒險者，再想想？答案可能比想像中簡單哦。",
        "💀 又錯了一次…但堅持就是勝利！",
        "👀 試試不同的思路？有時候答案就在眼前。",
        "😂 別灰心，每個冒險者都是從猜錯開始的。",
    ],
    "en": [
        "🤔 Stuck on this monster too? Don't give up!",
        "😏 Adventurer, think again? The answer might be simpler than you think.",
        "💀 Wrong again... but persistence pays off!",
        "👀 Try a different angle? Sometimes the answer is right in front of you.",
        "😂 Don't lose heart, every adventurer starts with wrong guesses.",
    ],
}


def get_taunt(locale: str) -> str:
    """根据 locale 返回随机嘲讽

    优先级：
    1. managed_taunts 表中 is_active=1 的嘲讽（按 locale 选对应语言）
    2. custom_taunts 中审核通过且已提升为管理嘲讽的也包含在 managed_taunts 中
    3. FALLBACK_TAUNTS（仅DB不可用时生效）
    """
    # 先确定 locale 对应的语言键
    if locale.startswith("zh"):
        lang_key = "zh-TW" if "TW" in locale or "Hant" in locale else "zh-CN"
    else:
        lang_key = "en"

    field_map = {"zh-CN": "text_cn", "zh-TW": "text_tw", "en": "text_en"}

    # 优先从 DB 获取
    try:
        from .database import MistyDatabase
        db = MistyDatabase()
        managed = db.get_active_managed_taunts()
        if managed:
            pool = []
            field = field_map.get(lang_key, "text_cn")
            for t in managed:
                text = t.get(field, "").strip()
                if text:
                    pool.append(text)
            if pool:
                return random.choice(pool)
    except Exception:
        pass  # 任何DB错误 → fallback

    # 保底：使用硬编码紧急嘲讽
    fallback = FALLBACK_TAUNTS.get(lang_key, FALLBACK_TAUNTS["en"])
    return random.choice(fallback)


# ═══════════════════════════════════════════════
# 游戏状态与辅助
# ═══════════════════════════════════════════════

DIFFICULTIES = ["easy", "medium", "hard"]
DIFFICULTY_LABELS = {
    "easy":   {"zh-CN": "🔮 容易", "zh-TW": "🔮 容易", "en": "🔮 Easy"},
    "medium": {"zh-CN": "🌑 中等", "zh-TW": "🌑 中等", "en": "🌑 Medium"},
    "hard":   {"zh-CN": "💀 困难", "zh-TW": "💀 困難", "en": "💀 Hard"},
}
DIFFICULTY_TICKETS = {"easy": 1, "medium": 1, "hard": 1}


def get_diff_label(difficulty: str, locale: str) -> str:
    labels = DIFFICULTY_LABELS.get(difficulty, {})
    if locale.startswith("zh"):
        return labels.get("zh-TW" if "TW" in locale or "Hant" in locale else "zh-CN", difficulty)
    return labels.get("en", difficulty)


def get_diff_label_short(difficulty: str, locale: str) -> str:
    """返回简短的难度标签（如 '🔮 容易'）"""
    return get_diff_label(difficulty, locale)


def localize(locale: str, zh_cn: str, zh_tw: str, en: str) -> str:
    if locale.startswith("zh"):
        return zh_tw if "TW" in locale or "Hant" in locale else zh_cn
    return en


def get_next_difficulty(current_difficulty: str) -> str | None:
    """返回下一档难度"""
    idx = DIFFICULTIES.index(current_difficulty) + 1
    return DIFFICULTIES[idx] if idx < len(DIFFICULTIES) else None


# ═══════════════════════════════════════════════
# 图片生成
# ═══════════════════════════════════════════════

def generate_difficulty_image(
    monster_filename: str,
    difficulty: str,
    mosaic_size: int = None,
    mask_direction: str = None,
    mask_opacity: float = None,
    background_id: str = None,
) -> discord.File | None:
    if mosaic_size is None:
        mosaic_size = GAME_CONFIG["mosaic_size"]
    if mask_opacity is None:
        mask_opacity = GAME_CONFIG["mask_opacity"]
    if background_id is None:
        background_id = GAME_CONFIG["background_id"]

    fg = load_monster_image(monster_filename)
    if fg is None:
        return None

    fg_w, fg_h = fg.size
    bg = generate_background(background_id, fg_w, fg_h)

    if difficulty == "easy":
        result = render_easy(fg, bg, mosaic_size)
    elif difficulty == "medium":
        result = render_medium(fg, bg, mosaic_size)
    elif difficulty == "hard":
        if mask_direction is None:
            mask_direction = random_direction()
        result = render_hard(fg, bg, mosaic_size, mask_direction, mask_opacity)
    else:
        return None

    buf = io.BytesIO()
    result.save(buf, format="PNG")
    buf.seek(0)
    return discord.File(buf, filename=f"{difficulty}_{monster_filename.rsplit('.', 1)[0]}.png")


def get_image_answer(monster_filename: str) -> str:
    """从文件名获取答案"""
    return monster_filename.rsplit(".", 1)[0]


def normalize_answer(text: str) -> str:
    """归一化答案：去空格、转小写"""
    return text.strip().lower().replace(" ", "")


def check_answer(input_text: str, correct_answer: str) -> bool:
    """检查答案是否匹配"""
    return normalize_answer(input_text) == normalize_answer(correct_answer)


# ═══════════════════════════════════════════════
# Discord UI 组件
# ═══════════════════════════════════════════════

class AnswerModal(discord.ui.Modal, title="Guess the Monster"):
    """答题输入框"""

    def __init__(self, difficulty: str, locale: str, *args, **kwargs):
        title = localize(locale, "猜猜这是什么怪物？", "猜猜這是什麼怪物？", "Guess the Monster!")
        super().__init__(title=title, *args, **kwargs)
        self.difficulty = difficulty
        self.locale = locale
        self._on_submit_callback = None
        self.answer_input = discord.ui.TextInput(
            label=localize(locale, "输入答案", "輸入答案", "Your Answer"),
            placeholder=localize(locale, "输入怪物的名字...", "輸入怪物的名字...", "Type the monster name..."),
            max_length=50,
            required=True,
        )
        self.add_item(self.answer_input)

    async def on_submit(self, interaction: discord.Interaction):
        if self._on_submit_callback:
            await self._on_submit_callback(interaction, self.answer_input.value)


class TauntModal(discord.ui.Modal, title="Submit a Taunt"):
    """第一名提交自定义嘲讽"""

    def __init__(self, locale: str, *args, **kwargs):
        title = localize(locale, "💬 提交自定义嘲讽", "💬 提交自定義嘲諷", "💬 Submit a Custom Taunt")
        super().__init__(title=title, *args, **kwargs)
        self.locale = locale
        self._on_submit_callback = None
        self.taunt_input = discord.ui.TextInput(
            label=localize(locale, "嘲讽内容", "嘲諷內容", "Taunt Content"),
            placeholder=localize(locale, "写一句有趣的嘲讽", "寫一句有趣的嘲諷", "Write a funny taunt..."),
            max_length=100,
            required=True,
            style=discord.TextStyle.paragraph,
        )
        self.add_item(self.taunt_input)

    async def on_submit(self, interaction: discord.Interaction):
        if self._on_submit_callback:
            await self._on_submit_callback(interaction, self.taunt_input.value)


class MistyMonstersUI:
    """游戏 UI 管理器，所有按钮交互逻辑"""

    def __init__(self, bot: discord.Client):
        self.bot = bot
        self.db = get_db()

    # ── 主游戏视图 ──

    async def show_challenge(self, interaction: discord.Interaction):
        """显示今日挑战主页"""
        # 立即延时回复，避免3秒超时
        await interaction.response.defer(ephemeral=True, thinking=True)

        locale = str(interaction.locale)
        user_id = str(interaction.user.id)
        username = str(interaction.user)
        today = today_str()

        # 检查是否有足够图片
        if not validate_images_available():
            embed = discord.Embed(
                title=localize(locale, "⛔ 暂无怪物图片", "⛔ 暫無怪物圖片", "⛔ No Monster Images"),
                description=localize(locale,
                    "管理员尚未上传怪物图片，请稍后再试。",
                    "管理員尚未上傳怪物圖片，請稍後再試。",
                    "No monster images available yet. Please try again later."),
                color=0xe06060,
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return

        # 检查是否过了每日重置时间
        if is_after_reset():
            today = today_str()
        else:
            # 使用昨天日期（还没到重置时间）
            pass

        db = self.db

        # 获取或分配今日题目
        questions = db.get_player_questions(user_id, today)
        if not questions:
            # 每日独立抽题
            picked = pick_daily_images(3)
            if len(picked) < 3:
                embed = discord.Embed(
                    title=localize(locale, "⛔ 图片不足", "⛔ 圖片不足", "⛔ Not Enough Images"),
                    description=localize(locale,
                        "怪物图片不足以分配题目，请管理员添加更多图片。",
                        "怪物圖片不足以分配題目，請管理員添加更多圖片。",
                        "Not enough monster images. Admin needs to add more."),
                    color=0xe06060,
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            easy_monster = picked[0]
            medium_monster = picked[1]
            hard_monster = picked[2]

            # 保存到数据库
            monster_list = db.get_all_monster_images()
            easy_id = next((m["id"] for m in monster_list if m["filename"] == easy_monster), 0)
            medium_id = next((m["id"] for m in monster_list if m["filename"] == medium_monster), 0)
            hard_id = next((m["id"] for m in monster_list if m["filename"] == hard_monster), 0)
            db.assign_player_questions(user_id, today, easy_id, medium_id, hard_id)
            questions = db.get_player_questions(user_id, today)

        if not questions:
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to assign daily questions.",
                color=0xe06060,
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return

        # 获取玩家进度
        progress = db.get_or_create_progress(user_id, today, username)
        tickets = db.get_tickets(user_id, today)

        # 构建怪物名字典
        monsters = {m["id"]: m["filename"] for m in db.get_all_monster_images()}
        easy_filename = monsters.get(questions["easy_image_id"], "")
        medium_filename = monsters.get(questions["medium_image_id"], "")
        hard_filename = monsters.get(questions["hard_image_id"], "")

        # 判断当前应该打哪一关
        current_difficulty = "easy"
        if progress["easy_completed"] and progress["medium_completed"] and progress["hard_completed"]:
            # 三关全通 → 显示完成界面
            await self.show_completed(interaction, progress, tickets, locale, use_followup=True)
            return
        elif progress["easy_completed"] and progress["medium_completed"]:
            current_difficulty = "hard"
        elif progress["easy_completed"]:
            current_difficulty = "medium"

        # 检查是否是昨日冠军，在游戏界面上方显示消息
        yesterday_winner = self.db.get_yesterday_winner(yesterday_str())
        is_champion = yesterday_winner and yesterday_winner["discord_id"] == user_id

        # 冠军奖励+嘲讽入口
        if is_champion:
            # 检查是否已提交过嘲讽（每人限一次）
            existing_taunt = self.db.cursor.execute(
                "SELECT COUNT(*) as cnt FROM custom_taunts WHERE submitter_discord_id = ?",
                (user_id,)
            ).fetchone()
            can_submit_taunt = existing_taunt and existing_taunt["cnt"] == 0

            # 检查是否已领过奖
            if not self.db.check_rank_bonus(user_id, today):
                self.db.award_rank_bonus(user_id, today)

            # 构建冠军通知+嘲讽按钮
            champ_view = discord.ui.View()
            if can_submit_taunt:
                taunt_btn = discord.ui.Button(
                    label=localize(locale, "💬 提交自定义嘲讽", "💬 提交自定義嘲諷", "💬 Submit a Custom Taunt"),
                    style=discord.ButtonStyle.secondary,
                    custom_id="mm_submit_taunt",
                )
                champ_view.add_item(taunt_btn)

            await interaction.followup.send(
                embed=discord.Embed(
                    title=localize(locale, "🎉 昨日冠军", "🎉 昨日冠軍", "🎉 Yesterday's #1"),
                    description=localize(locale,
                        "恭喜你获得昨日最快完成挑战第一名！\n已发放 1 张抽奖券到你的账户 🎟️",
                        "恭喜你獲得昨日最快完成挑戰第一名！\n已發放 1 張抽獎券到你的賬戶 🎟️",
                        "Congratulations! You were yesterday's fastest!\n1 ticket added to your account 🎟️"),
                    color=0xf0d060,
                ),
                view=champ_view,
                ephemeral=True
            )

        # 显示当前关卡
        await self.show_difficulty(
            interaction,
            current_difficulty,
            locals(),
            locale,
            use_followup=True,
        )

    async def show_difficulty(
        self, interaction: discord.Interaction,
        difficulty: str,
        context: dict,
        locale: str,
        use_followup: bool = False,
    ):
        """显示某档难度的题目"""
        user_id = str(interaction.user.id)
        today = today_str()
        progress = context.get("progress") or self.db.get_or_create_progress(user_id, today)
        tickets = context.get("tickets") or self.db.get_tickets(user_id, today)
        easy_fn = context.get("easy_filename", "")
        medium_fn = context.get("medium_filename", "")
        hard_fn = context.get("hard_filename", "")
        questions = context.get("questions")

        # 获取当前难度对应的文件名
        monster_map = {"easy": easy_fn, "medium": medium_fn, "hard": hard_fn}
        monster_filename = monster_map.get(difficulty, "")
        if not monster_filename:
            if use_followup:
                await interaction.followup.send(
                    localize(locale, "❌ 题目数据异常", "❌ 題目數據異常", "❌ Question data error"),
                    ephemeral=True
                )
            else:
                await interaction.response.send_message(
                    localize(locale, "❌ 题目数据异常", "❌ 題目數據異常", "❌ Question data error"),
                    ephemeral=True
                )
            return

        # 生成图片
        mask_dir = None
        if difficulty == "hard":
            if progress["hard_mask_direction"]:
                mask_dir = progress["hard_mask_direction"]
            else:
                mask_dir = random_direction()
                # 保存初始方向
                self.db.update_progress(
                    user_id, today,
                    hard_mask_direction=mask_dir,
                    hard_original_direction=mask_dir,
                )

        img_file = generate_difficulty_image(monster_filename, difficulty, mask_direction=mask_dir)
        if img_file is None:
            if use_followup:
                await interaction.followup.send(
                    localize(locale, "❌ 图片生成失败", "❌ 圖片生成失敗", "❌ Image generation failed"),
                    ephemeral=True
                )
            else:
                await interaction.response.send_message(
                    localize(locale, "❌ 图片生成失败", "❌ 圖片生成失敗", "❌ Image generation failed"),
                    ephemeral=True
                )
            return

        # 设置该难度的开始时间（每次进入时刷新，不计闲置时间）
        self.db.update_progress(user_id, today,
            **{f"{difficulty}_start_time": datetime.utcnow().isoformat()})
        progress = self.db.get_or_create_progress(user_id, today)

        # 生成图片
        


        # 构建 Embed
        diff_label = get_diff_label(difficulty, locale)
        answer = get_image_answer(monster_filename)

        embed = discord.Embed(
            title=f"🎮 Teon R: Misty Monsters — {diff_label}",
            color=0xc8a87c,
        )
        embed.set_image(url="attachment://" + img_file.filename)

        # 基础信息：票数和答错次数
        embed.description = (
            f"🎟️ **{localize(locale, '奖券余额', '獎券餘額', 'Tickets')}:** {tickets}\n"
            f"❌ **{localize(locale, '已答错', '已答錯', 'Wrong guesses')}:** {progress.get('total_wrong_attempts', 0)}"
        )

        # 提示信息：答错3次后显示首字母+字母数
        wrong_count = progress.get('total_wrong_attempts', 0)
        if wrong_count >= GAME_CONFIG["wrong_attempts_before_taunt"] and len(answer) > 0:
            first_letter = answer[0].upper()
            total_letters = len(answer)
            hint_text = f"\n\n💡 **{localize(locale, '提示', '提示', 'Hint')}:** {localize(locale,
                f'答案以「{first_letter}」开头，共 {total_letters} 个字母',
                f'答案以「{first_letter}」開頭，共 {total_letters} 個字母',
                f'Starts with {first_letter}, {total_letters} letters in total')}"
            embed.description += hint_text

        # 重置时间提醒
        embed.set_footer(text=localize(locale,
            "🎟️ 奖券每日 10:00 (UTC+8) 重置，请及时使用",
            "🎟️ 獎券每日 10:00 (UTC+8) 重置，請及時使用",
            "🎟️ Tickets reset daily at 10:00 (UTC+8). Use them in time!"))

        # 构建 View
        view = MistyMonsterView(self, difficulty, user_id, today, progress, locale)
        if use_followup:
            await interaction.followup.send(
                embed=embed, file=img_file, view=view, ephemeral=True
            )
        else:
            await interaction.response.send_message(
                embed=embed, file=img_file, view=view, ephemeral=True
            )

    async def show_completed(
        self, interaction: discord.Interaction,
        progress: dict, tickets: int, locale: str,
        use_followup: bool = False,
    ):
        """今日三关全通后的界面"""
        user_id = str(interaction.user.id)
        today = today_str()

        embed = discord.Embed(
            title=localize(locale, "🎉 今日挑战已完成！", "🎉 今日挑戰已完成！", "🎉 Today's Challenge Complete!"),
            description=localize(locale,
                f"🏆 三档难度全部通关！\n🎟️ 当前奖券: **{tickets}** 张\n\n点击下方按钮去抽奖吧！",
                f"🏆 三檔難度全部通關！\n🎟️ 當前獎券: **{tickets}** 張\n\n點擊下方按鈕去抽獎吧！",
                f"🏆 All three difficulties cleared!\n🎟️ Current Tickets: **{tickets}**\n\nClick the button below to draw!"),
            color=0x6abe8a,
        )

        view = discord.ui.View()
        lottery_btn = discord.ui.Button(
            label=localize(locale, "🎰 去抽奖", "🎰 去抽獎", "🎰 Lottery"),
            style=discord.ButtonStyle.success,
            custom_id=f"mm_lottery_{today}",
        )
        view.add_item(lottery_btn)

        if tickets <= 0:
            lottery_btn.disabled = True

        # 检查是否为昨日第一名，是则显示"提交嘲讽"按钮
        yesterday = yesterday_str()
        yesterday_winner = self.db.get_yesterday_winner(yesterday)
        if yesterday_winner and yesterday_winner["discord_id"] == user_id:
            # 检查是否已经提交过嘲讽（每人限一次）
            existing = self.db.cursor.execute(
                "SELECT COUNT(*) as cnt FROM custom_taunts WHERE submitter_discord_id = ?",
                (user_id,)
            ).fetchone()
            if existing and existing["cnt"] == 0:
                taunt_btn = discord.ui.Button(
                    label=localize(locale, "💬 提交自定义嘲讽", "💬 提交自定義嘲諷", "💬 Submit a Custom Taunt"),
                    style=discord.ButtonStyle.secondary,
                    custom_id="mm_submit_taunt",
                )
                view.add_item(taunt_btn)

        if use_followup:
            await interaction.edit_original_response(embed=embed, view=view)
        else:
            await interaction.response.edit_message(embed=embed, view=view)

    # ── 分享按钮逻辑 ──

    async def handle_share(self, interaction: discord.Interaction, difficulty: str):
        """处理分享按钮"""
        locale = str(interaction.locale)
        user_id = str(interaction.user.id)
        today = today_str()

        # 检查今日是否已分享过
        if self.db.has_shared_today(user_id, today):
            await interaction.response.send_message(
                localize(locale,
                    "你今天已经分享过了，明天再来吧！",
                    "你今天已經分享過了，明天再來吧！",
                    "You've already shared today! Come back tomorrow!"),
                ephemeral=True
            )
            return

        questions = self.db.get_player_questions(user_id, today)
        if not questions:
            await interaction.response.send_message("Error: No questions found.", ephemeral=True)
            return

        monsters = {m["id"]: m["filename"] for m in self.db.get_all_monster_images()}
        diff_map = {"easy": "easy_image_id", "medium": "medium_image_id", "hard": "hard_image_id"}
        monster_id = questions.get(diff_map.get(difficulty, "easy_image_id"), 0)
        monster_filename = monsters.get(monster_id, "")

        # 生成该难度的图片用于分享（使用玩家当前的遮罩方向）
        share_mask_dir = None
        if difficulty == "hard":
            progress_share = self.db.get_or_create_progress(user_id, today)
            share_mask_dir = progress_share.get("hard_mask_direction", "left") or "left"
        img_file = generate_difficulty_image(monster_filename, difficulty, mask_direction=share_mask_dir)
        if img_file is None:
            await interaction.response.send_message(
                localize(locale, "❌ 图片生成失败", "❌ 圖片生成失敗", "❌ Image generation failed"),
                ephemeral=True
            )
            return

        diff_label = get_diff_label(difficulty, locale)

        # 公共分享消息固定显示英文
        share_embed = discord.Embed(
            title="🎮 I'm playing Teon R: Misty Monsters! Can you guess what monster this is?",
            description=f"Difficulty: {get_diff_label(difficulty, 'en')} | Click the button below to play together — both get 1 ticket!\n\n"
                       "💡 *Valid only in the current server*",
            color=0xc8a87c,
        )
        share_embed.set_image(url="attachment://" + img_file.filename)

        share_view = discord.ui.View()
        join_btn = discord.ui.Button(
            label="🚀 Play Now!",
            style=discord.ButtonStyle.primary,
            custom_id=f"mm_join_share_{user_id}_{today}",
        )
        share_view.add_item(join_btn)

        await interaction.response.send_message(
            embed=share_embed, file=img_file, view=share_view
        )

        # 给分享者加票 + 记录分享（每天仅首次有效）
        if not self.db.has_shared_today(user_id, today):
            self.db.add_share_record(user_id, today)
            self.db.add_tickets(user_id, today, 1, str(interaction.user))

    # ── 抽奖逻辑 ──

    async def show_lottery(self, interaction: discord.Interaction, new_message: bool = False):
        """显示抽奖界面"""
        locale = str(interaction.locale)
        user_id = str(interaction.user.id)
        today = today_str()

        db = self.db
        tickets = db.get_tickets(user_id, today)

        prizes = db.get_active_prizes()
        if not prizes:
            embed = discord.Embed(
                title=localize(locale, "🎰 抽奖", "🎰 抽獎", "🎰 Lottery"),
                description=localize(locale,
                    "奖池暂无奖品，请联系管理员设置。",
                    "獎池暫無獎品，請聯繫管理員設置。",
                    "No prizes in the pool yet. Contact admin."),
                color=0x8a8a9a,
            )
            if new_message:
                await interaction.response.send_message(embed=embed, ephemeral=True)
            else:
                await interaction.response.edit_message(embed=embed, view=None)
            return

        prize_desc = "\n".join([
            f"{'✅' if p['is_active'] else '❌'} **{p['name']}** — {p['probability']*100:.0f}%"
            for p in prizes
        ])

        if tickets <= 0:
            embed = discord.Embed(
                title=localize(locale, "🎰 抽奖", "🎰 抽獎", "🎰 Lottery"),
                description=localize(locale,
                    f"🎟️ 当前奖券: **0** 张\n\n"
                    f"**奖品列表：**\n{prize_desc}\n\n"
                    f"🎟️ 没有奖券了，先去玩游戏赢取奖券吧！\n"
                    f"抽奖券每日 10:00 (UTC+8) 重置",
                    f"🎟️ 當前獎券: **0** 張\n\n"
                    f"**獎品列表：**\n{prize_desc}\n\n"
                    f"🎟️ 沒有獎券了，先去玩遊戲贏取獎券吧！\n"
                    f"抽獎券每日 10:00 (UTC+8) 重置",
                    f"🎟️ Current Tickets: **0**\n\n"
                    f"**Prizes:**\n{prize_desc}\n\n"
                    f"🎟️ No tickets left! Play the game to earn more!\n"
                    f"Tickets reset daily at 10:00 (UTC+8)"),
                color=0xc8a87c,
            )
            view = discord.ui.View()
            back_btn = discord.ui.Button(
                label=localize(locale, "⬅️ 返回游戏", "⬅️ 返回遊戲", "⬅️ Back"),
                style=discord.ButtonStyle.secondary,
                custom_id=f"mm_back_{today}",
            )
            view.add_item(back_btn)
            if new_message:
                await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            else:
                await interaction.response.edit_message(embed=embed, view=view)
            return

        # 有票情况下的抽奖界面
        embed = discord.Embed(
            title=localize(locale, "🎰 抽奖", "🎰 抽獎", "🎰 Lottery"),
            description=localize(locale,
                f"🎟️ 当前奖券: **{tickets}** 张\n\n"
                f"选择抽奖次数后点击「抽奖」按钮。\n\n"
                f"**奖品列表：**\n{prize_desc}",
                f"🎟️ 當前獎券: **{tickets}** 張\n\n"
                f"選擇抽獎次數後點擊「抽獎」按鈕。\n\n"
                f"**獎品列表：**\n{prize_desc}",
                f"🎟️ Current Tickets: **{tickets}**\n\n"
                f"Select draw count and click the 'Draw' button.\n\n"
                f"**Prizes:**\n{prize_desc}"),
            color=0xc8a87c,
        )
        view = LotteryView(self, tickets, locale, user_id, today)
        if new_message:
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
        else:
            await interaction.response.edit_message(embed=embed, view=view)


class MistyMonsterView(discord.ui.View):
    """游戏主界面按钮"""

    def __init__(self, ui: MistyMonstersUI, difficulty: str, user_id: str, today: str, progress: dict, locale: str):
        super().__init__(timeout=300)
        self.ui = ui
        self.difficulty = difficulty
        self.user_id = user_id
        self.today = today
        self.progress = progress
        self.locale = locale

        # 答题按钮
        self.add_item(discord.ui.Button(
            label=localize(locale, "✍️ 输入答案", "✍️ 輸入答案", "✍️ Answer"),
            style=discord.ButtonStyle.primary,
            custom_id=f"mm_answer_{difficulty}",
        ))

        # 提示按钮（答错3次后可用）
        if progress.get(f"{difficulty}_wrong_attempts", 0) >= GAME_CONFIG["wrong_attempts_before_taunt"]:
            self.add_item(discord.ui.Button(
                label=localize(locale, "💡 提示", "💡 提示", "💡 Hint"),
                style=discord.ButtonStyle.secondary,
                custom_id=f"mm_hint_{difficulty}",
            ))

        # 分享按钮
        self.add_item(discord.ui.Button(
            label=localize(locale, "📤 分享到本服", "📤 分享到本服", "📤 Share"),
            style=discord.ButtonStyle.success,
            custom_id=f"mm_share_{difficulty}",
        ))

        # Hard 专属：移动遮罩 / 复位
        if difficulty == "hard":
            if progress.get("hard_mask_moved", 0):
                self.add_item(discord.ui.Button(
                    label=localize(locale, "↩️ 复位遮罩", "↩️ 復位遮罩", "↩️ Reset Mask"),
                    style=discord.ButtonStyle.secondary,
                    custom_id="mm_reset_mask",
                ))
            else:
                self.add_item(discord.ui.Button(
                    label=localize(locale, "🎭 移动遮罩 (-1票)", "🎭 移動遮罩 (-1票)", "🎭 Move Mask (-1 ticket)"),
                    style=discord.ButtonStyle.danger,
                    custom_id="mm_move_mask",
                ))

        # 抽奖按钮
        self.add_item(discord.ui.Button(
            label=localize(locale, "🎰 抽奖", "🎰 抽獎", "🎰 Lottery"),
            style=discord.ButtonStyle.secondary,
            custom_id=f"mm_lottery_{today}",
        ))


class LotteryView(discord.ui.View):
    """抽奖界面按钮"""

    def __init__(self, ui: MistyMonstersUI, max_tickets: int, locale: str, user_id: str, today: str):
        super().__init__(timeout=300)
        self.ui = ui
        self.locale = locale
        self.user_id = user_id
        self.today = today

        # 次数选择按钮（点击即抽奖）
        self._add_count_btn(1, max_tickets)
        if max_tickets >= 2:
            self._add_count_btn(2, max_tickets)
        if max_tickets >= 5:
            self._add_count_btn(5, max_tickets)
        if max_tickets >= 10:
            self._add_count_btn(10, max_tickets)

    def _add_count_btn(self, count: int, max_tickets: int, disabled=False):
        draw_max = min(count, max_tickets)
        self.add_item(discord.ui.Button(
            label=f"{count}x",
            style=discord.ButtonStyle.secondary,
            custom_id=f"mm_draw_{count}",
            disabled=disabled,
        ))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return str(interaction.user.id) == self.user_id


class ShareJoinView(discord.ui.View):
    """被分享者点击加入的 View"""

    def __init__(self, sharer_id: str, date_str: str, bot: discord.Client):
        super().__init__(timeout=600)
        self.sharer_id = sharer_id
        self.date_str = date_str
        self.bot = bot

    @discord.ui.button(label="🚀 一起来玩！ / Play Now!", style=discord.ButtonStyle.primary)
    async def join_play(self, interaction: discord.Interaction, button: discord.ui.Button):
        locale = str(interaction.locale)
        user_id = str(interaction.user.id)

        if user_id == self.sharer_id:
            await interaction.response.send_message(
                localize(locale,
                    "你不能通过自己的分享链接进入游戏哦～直接使用 `/game` 开始吧！",
                    "你不能通過自己的分享鏈接進入遊戲哦～直接使用 `/game` 開始吧！",
                    "You can't join via your own share link! Use `/game` to start!"),
                ephemeral=True
            )
            return

        db = get_db()
        today = self.date_str

        # 检查被分享者是否已获得过分享奖励
        if not db.has_joined_today(user_id, today):
            # 给被分享者加1张奖券
            db.add_tickets(user_id, today, 1, str(interaction.user))
            # 标记分享记录
            share_records = db.cursor.execute(
                'SELECT id FROM share_records WHERE sharer_discord_id = ? AND date = ? AND joiner_rewarded = 0',
                (self.sharer_id, today)
            ).fetchone()
            if share_records:
                db.mark_joiner_rewarded(share_records["id"], user_id)

            await interaction.response.send_message(
                localize(locale,
                    f"🎉 欢迎加入！你获得了 **1 张抽奖券**！使用 `/game` 开始游戏吧！",
                    f"🎉 歡迎加入！你獲得了 **1 張抽獎券**！使用 `/game` 開始遊戲吧！",
                    f"🎉 Welcome! You received **1 lottery ticket**! Use `/game` to start!"),
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                localize(locale,
                    "你今天已经通过分享进入过了！使用 `/game` 开始游戏吧！",
                    "你今天已經通過分享進入過了！使用 `/game` 開始遊戲吧！",
                    "You've already joined via share today! Use `/game` to start!"),
                ephemeral=True
            )


# ═══════════════════════════════════════════════
# 全局按钮处理
# ═══════════════════════════════════════════════


# ═══════════════════════════════════════════════
# 抽奖辅助函数
# ═══════════════════════════════════════════════

async def _do_lottery_draw(interaction: discord.Interaction, db, user_id: str, today: str, locale: str, count: int = 1):
    """执行抽奖，可指定抽奖次数"""
    tickets = db.get_tickets(user_id, today)
    if tickets <= 0:
        await interaction.response.send_message(
            localize(locale,
                "🎟️ 没有奖券了，先去玩游戏赢取奖券吧！",
                "🎟️ 沒有獎券了，先去玩遊戲贏取獎券吧！",
                "🎟️ No tickets left! Play the game to earn more!"),
            ephemeral=True
        )
        return

    prizes = db.get_active_prizes()
    if not prizes:
        await interaction.response.send_message(
            localize(locale, "奖池暂无奖品。", "獎池暫無獎品。", "No prizes available."),
            ephemeral=True
        )
        return

    # 检查是否所有奖品都有可用兑换码
    prize_code_counts = {}
    for p in prizes:
        cnt = db.cursor.execute(
            "SELECT COUNT(*) as cnt FROM lottery_codes WHERE prize_id=? AND status='unused'",
            (p["id"],)
        ).fetchone()["cnt"]
        prize_code_counts[p["id"]] = cnt

    low_prizes = [p["name"] for p in prizes if prize_code_counts.get(p["id"], 0) == 0]
    if low_prizes:
        msg = ", ".join(low_prizes)
        await interaction.response.send_message(
            localize(locale,
                f"以下奖品兑换码不足，请联系管理员补充后再抽奖：{msg}\n\n需要帮助？加入支持服务器：https://discord.gg/jxm8tjkttF",
                f"以下獎品兌換碼不足，請聯繫管理員補充後再抽獎：{msg}\n\n需要幫助？加入支援伺服器：https://discord.gg/jxm8tjkttF",
                f"Not enough codes for: {msg}. Please ask admin to add codes.\n\nNeed help? Join our support server: https://discord.gg/jxm8tjkttF"),
            ephemeral=True
        )
        return

    actual_draws = min(count, tickets)
    results = []
    total_spent = 0
    
    # 抽奖过程中实时更新可用码数，防止某奖品码用完后的无声失败
    available_prizes = [p for p in prizes if prize_code_counts.get(p["id"], 0) > 0]
    if not available_prizes:
        await interaction.response.send_message(
            localize(locale,
                "所有奖品兑换码已用完，请联系管理员补充。\n\n需要帮助？加入支持服务器：https://discord.gg/jxm8tjkttF",
                "所有獎品兌換碼已用完，請聯繫管理員補充。\n\n需要幫助？加入支援伺服器：https://discord.gg/jxm8tjkttF",
                "All prize codes are exhausted. Please ask admin to add codes.\n\nNeed help? Join our support server: https://discord.gg/jxm8tjkttF"),
            ephemeral=True
        )
        return
    
    for _ in range(actual_draws):
        # 实时过滤还有码的奖品
        still_available = [p for p in available_prizes if prize_code_counts.get(p["id"], 0) > 0]
        if not still_available:
            break
        
        # 按概率选奖品（只从有码的里面选）
        total_prob = sum(p["probability"] for p in still_available)
        rand_val = random.random() * total_prob
        cumulative = 0
        chosen = still_available[-1]
        for p in still_available:
            cumulative += p["probability"]
            if rand_val <= cumulative:
                chosen = p
                break

        # 获取兑换码并扣票
        code = db.get_unused_code_for_prize(chosen["id"])
        if code and db.use_tickets(user_id, today, 1):
            db.use_code(code, user_id, str(interaction.user))
            results.append({"prize": chosen["name"], "code": code})
            total_spent += 1
            prize_code_counts[chosen["id"]] -= 1  # 更新剩余码数

    remaining = db.get_tickets(user_id, today)
    
    # 构建结果消息
    result_lines = []
    for i, r in enumerate(results):
        result_lines.append(f"{i+1}. **{r['prize']}** — `{r['code']}`")
    
    result_embed = discord.Embed(
        title=localize(locale, "🎉 抽奖结果", "🎉 抽獎結果", "🎉 Lottery Result"),
        description=localize(locale,
            f"共抽 {total_spent} 次，消耗 {total_spent} 张奖券\n\n" + "\n".join(result_lines) + f"\n\n🎟️ 剩余奖券：**{remaining}** 张",
            f"共抽 {total_spent} 次，消耗 {total_spent} 張獎券\n\n" + "\n".join(result_lines) + f"\n\n🎟️ 剩餘獎券：**{remaining}** 張",
            f"Drew {total_spent} time(s), used {total_spent} ticket(s)\n\n" + "\n".join(result_lines) + f"\n\n🎟️ Remaining: **{remaining}**"),
        color=0xf0d060,
    )
    result_embed.set_footer(text=localize(locale,
        "📞 需要帮助？加入支持服务器", "📞 需要幫助？加入支援伺服器",
        "📞 Need help? Join our support server") + " https://discord.gg/jxm8tjkttF")
    
    # 抽奖结果加返回按钮和继续抽奖
    result_view = discord.ui.View()
    if remaining > 0:
        continue_btn = discord.ui.Button(
            label=localize(locale, "🎰 继续抽奖", "🎰 繼續抽獎", "🎰 Continue Draw"),
            style=discord.ButtonStyle.success,
            custom_id="mm_continue_draw",
        )
        result_view.add_item(continue_btn)
    back_btn = discord.ui.Button(
        label=localize(locale, "⬅️ 返回游戏", "⬅️ 返回遊戲", "⬅️ Back to Game"),
        style=discord.ButtonStyle.secondary,
        custom_id=f"mm_back_{today}",
    )
    result_view.add_item(back_btn)
    
    await interaction.response.send_message(embed=result_embed, view=result_view, ephemeral=True)

    # 也发 DM 给玩家（兑换码不会丢失）
    if results:
        try:
            dm_lines = [f"{i+1}. {r['prize']} — `{r['code']}`" for i, r in enumerate(results)]
            dm_embed = discord.Embed(
                title=localize(locale, "🎁 你的兑换码", "🎁 你的兌換碼", "🎁 Your Codes"),
                description="\n".join(dm_lines),
                color=0xf0d060,
            )
            dm_embed.set_footer(text=localize(locale,
                "📞 需要帮助？加入支持服务器", "📞 需要幫助？加入支援伺服器",
                "📞 Need help? Join our support server") + " https://discord.gg/jxm8tjkttF")
            await interaction.user.send(embed=dm_embed)
        except discord.Forbidden:
            pass  # 玩家关闭了 DM，忽略
        except Exception:
            pass


async def _handle_share_join(interaction, sharer_id, date_str, locale, user_id, today, bot):
    db = get_db()
    if user_id == sharer_id:
        game_ui = MistyMonstersUI(bot)
        await game_ui.show_challenge(interaction)
        return

    if not db.has_joined_today(user_id, date_str):
        db.add_tickets(user_id, date_str, 1, str(interaction.user))
        rec = db.cursor.execute(
            'SELECT id FROM share_records WHERE sharer_discord_id=? AND date=? AND joiner_rewarded=0',
            (sharer_id, date_str)
        ).fetchone()
        if rec:
            db.mark_joiner_rewarded(rec["id"], user_id)
    game_ui = MistyMonstersUI(bot)
    await game_ui.show_challenge(interaction)
async def handle_button_interaction(interaction: discord.Interaction, bot: discord.Client):
    """
    处理所有 mm_ 开头的按钮点击
    """
    custom_id = interaction.data.get("custom_id", "")
    if not custom_id.startswith("mm_"):
        return

    locale = str(interaction.locale)
    user_id = str(interaction.user.id)
    today = today_str()
    ui = MistyMonstersUI(bot)
    db = get_db()

    # ── 分享加入按钮 ──
    if custom_id.startswith("mm_join_share_"):
        parts = custom_id.split("_")
        sharer_id = parts[3]
        date_str = parts[4]
        await _handle_share_join(interaction, sharer_id, date_str, locale, user_id, today, bot)

    # ── 提交自定义嘲讽 ──
    if custom_id == "mm_submit_taunt":
        modal = TauntModal(locale)

        async def taunt_on_submit(modal_interaction: discord.Interaction, text: str):
            uid = str(modal_interaction.user.id)
            name = str(modal_interaction.user)
            tday = today_str()

            db.submit_taunt(text, uid, name, tday)
            await modal_interaction.response.send_message(
                localize(locale,
                    "✅ 嘲讽已提交！管理员审核通过后将在游戏中随机出现。",
                    "✅ 嘲諷已提交！管理員審核通過後將在遊戲中隨機出現。",
                    "✅ Taunt submitted! It may appear in game after admin approval."),
                ephemeral=True
            )

        modal._on_submit_callback = taunt_on_submit
        await interaction.response.send_modal(modal)
        return

    # ── 答题按钮 ──
    if custom_id.startswith("mm_answer_"):
        difficulty = custom_id.replace("mm_answer_", "")
        # 检查该难度是否已完成，防止重复答题刷票
        progress_check = db.get_or_create_progress(user_id, today, str(interaction.user))
        if progress_check.get(f"{difficulty}_completed", 0):
            await interaction.response.send_message(
                localize(locale,
                    f"⚠️ 你已经完成了 {get_diff_label_short(difficulty, locale)}，直接点击按钮进入下一关吧！",
                    f"⚠️ 你已經完成了 {get_diff_label_short(difficulty, locale)}，直接點擊按鈕進入下一關吧！",
                    f"⚠️ You've already completed {get_diff_label_short(difficulty, locale)}! Click the button to proceed."),
                ephemeral=True
            )
            return
        modal = AnswerModal(difficulty, locale)

        async def modal_on_submit(modal_interaction: discord.Interaction, answer: str):
            user_id_inner = str(modal_interaction.user.id)
            username = str(modal_interaction.user)

            progress = db.get_or_create_progress(user_id_inner, today, username)
            questions = db.get_player_questions(user_id_inner, today)
            if not questions:
                await modal_interaction.response.send_message("Error: No questions.", ephemeral=True)
                return

            monsters = {m["id"]: m["filename"] for m in db.get_all_monster_images()}
            diff_map = {"easy": "easy_image_id", "medium": "medium_image_id", "hard": "hard_image_id"}
            monster_id = questions.get(diff_map.get(difficulty, "easy_image_id"), 0)
            monster_filename = monsters.get(monster_id, "")
            correct_answer = get_image_answer(monster_filename) if monster_filename else ""

            if check_answer(answer, correct_answer):
                # 答对了！
                wrong_key = f"{difficulty}_wrong_attempts"
                completed_key = f"{difficulty}_completed"
                time_key = f"{difficulty}_completion_time"

                # start_time 已在 show_difficulty 中设置，直接计算用时
                progress2 = db.get_or_create_progress(user_id_inner, today)
                now = datetime.utcnow()
                start = progress2.get(f"{difficulty}_start_time")
                elapsed = 0
                if start:
                    try:
                        start_dt = datetime.fromisoformat(start) if isinstance(start, str) else start
                        elapsed = (now - start_dt).total_seconds()
                    except:
                        pass
                if elapsed < 1:
                    elapsed = 10

                updates = {
                    completed_key: 1,
                    time_key: elapsed,
                }
                db.update_progress(user_id_inner, today, **updates)

                # 计算总用时
                new_progress = db.get_or_create_progress(user_id_inner, today)
                total = 0
                for d in DIFFICULTIES:
                    t = new_progress.get(f"{d}_completion_time", 0)
                    if t and new_progress.get(f"{d}_completed"):
                        total += t
                if all(new_progress.get(f"{d}_completed") for d in DIFFICULTIES):
                    db.update_progress(user_id_inner, today, total_time=total)

                # 发奖
                ticket_amount = DIFFICULTY_TICKETS.get(difficulty, 1)
                db.add_tickets(user_id_inner, today, ticket_amount, username)
                new_tickets = db.get_tickets(user_id_inner, today)

                diff_label = get_diff_label(difficulty, locale)
                next_diff = get_next_difficulty(difficulty)
                all_done = all(new_progress.get(f"{d}_completed") for d in DIFFICULTIES)

                # 成功消息 + 继续按钮 + 抽奖按钮
                success_view = discord.ui.View()
                
                # 继续下一关按钮（未通关时）
                if not all_done:
                    continue_btn = discord.ui.Button(
                        label=localize(locale, "➡️ 继续下一关", "➡️ 繼續下一關", "➡️ Next Level"),
                        style=discord.ButtonStyle.primary,
                        custom_id=f"mm_continue_{next_diff}",
                    )
                    success_view.add_item(continue_btn)

                # 抽奖按钮（每关通关后都可用）
                lottery_btn = discord.ui.Button(
                    label=localize(locale, "🎰 去抽奖", "🎰 去抽獎", "🎰 Lottery"),
                    style=discord.ButtonStyle.success,
                    custom_id=f"mm_lottery_{today}",
                )
                success_view.add_item(lottery_btn)

                # 分享按钮
                share_btn = discord.ui.Button(
                    label=localize(locale, "📤 分享", "📤 分享", "📤 Share"),
                    style=discord.ButtonStyle.secondary,
                    custom_id=f"mm_share_{difficulty}",
                )
                success_view.add_item(share_btn)

                await modal_interaction.response.send_message(
                    embed=discord.Embed(
                        title=localize(locale, "✅ 答对了！", "✅ 答對了！", "✅ Correct!"),
                        description=localize(locale,
                            f"🎉 你答对了！{diff_label} 通关获得 **{ticket_amount}** 张抽奖券！\n🎟️ 当前奖券: **{new_tickets}** 张",
                            f"🎉 你答對了！{diff_label} 通關獲得 **{ticket_amount}** 張抽獎券！\n🎟️ 當前獎券: **{new_tickets}** 張",
                            f"🎉 Correct! {diff_label} cleared! You earned **{ticket_amount}** ticket(s)!\n🎟️ Current Tickets: **{new_tickets}**"),
                        color=0x6abe8a,
                    ),
                    view=success_view,
                    ephemeral=True
                )
            else:
                # 答错了
                current_wrong = progress.get('total_wrong_attempts', 0) + 1
                db.update_progress(user_id_inner, today, **{'total_wrong_attempts': current_wrong})

                response_text = localize(locale,
                    f"❌ 不对哦，再试试看！(已答错 {current_wrong} 次)",
                    f"❌ 不對哦，再試試看！(已答錯 {current_wrong} 次)",
                    f"❌ Not quite, try again! ({current_wrong} wrong guesses)")

                if current_wrong >= GAME_CONFIG["wrong_attempts_before_taunt"]:
                    taunt = get_taunt(locale)
                    # 每次答错嘲讽，超过3次后也给提示
                    hint = _build_hint(correct_answer, locale)
                    response_text += f"\n\n{taunt}{hint}"

                await modal_interaction.response.send_message(response_text, ephemeral=True)

        modal._on_submit_callback = modal_on_submit
        await interaction.response.send_modal(modal)

    # ── 提示按钮 ──
    elif custom_id.startswith("mm_hint_"):
        difficulty = custom_id.replace("mm_hint_", "")
        questions = db.get_player_questions(user_id, today)
        if questions:
            monsters = {m["id"]: m["filename"] for m in db.get_all_monster_images()}
            diff_map = {"easy": "easy_image_id", "medium": "medium_image_id", "hard": "hard_image_id"}
            monster_id = questions.get(diff_map.get(difficulty, "easy_image_id"), 0)
            monster_filename = monsters.get(monster_id, "")
            if monster_filename:
                answer = get_image_answer(monster_filename)
                hint = f"{answer[0].upper()}{' _' * (len(answer) - 1)}"
                await interaction.response.send_message(
                    embed=discord.Embed(
                        title=localize(locale, "💡 提示", "💡 提示", "💡 Hint"),
                        description=f"**{hint}**",
                        color=0xc8a87c,
                    ),
                    ephemeral=True
                )
                return
        await interaction.response.send_message("❌ 无法获取提示", ephemeral=True)

    # ── 继续抽奖按钮（必须在 mm_continue_ 前缀之前检查）──
    elif custom_id == "mm_continue_draw":
        await ui.show_lottery(interaction, new_message=True)

    # ── 返回游戏按钮 ──
    elif custom_id.startswith("mm_back_"):
        await ui.show_challenge(interaction)

    # ── 继续下一关按钮 ──
    elif custom_id.startswith("mm_continue_"):
        next_diff = custom_id.replace("mm_continue_", "")
        # 获取当前进度并显示下一关
        progress = db.get_or_create_progress(user_id, today, str(interaction.user))
        tickets = db.get_tickets(user_id, today)
        questions = db.get_player_questions(user_id, today)
        if questions:
            monsters = {m["id"]: m["filename"] for m in db.get_all_monster_images()}
            ctx = {
                "progress": progress,
                "tickets": tickets,
                "easy_filename": monsters.get(questions["easy_image_id"], ""),
                "medium_filename": monsters.get(questions["medium_image_id"], ""),
                "hard_filename": monsters.get(questions["hard_image_id"], ""),
                "questions": questions,
            }
            # Override the difficulty
            ctx["progress"] = db.get_or_create_progress(user_id, today, str(interaction.user))
            ctx["tickets"] = db.get_tickets(user_id, today)
            await ui.show_difficulty(interaction, next_diff, ctx, locale)

    # ── 分享按钮 ──
    elif custom_id.startswith("mm_share_"):
        difficulty = custom_id.replace("mm_share_", "")
        await ui.handle_share(interaction, difficulty)

    # ── Hard 移动遮罩 ──
    elif custom_id == "mm_move_mask":
        progress = db.get_or_create_progress(user_id, today)
        tickets = db.get_tickets(user_id, today)

        if tickets < 1:
            await interaction.response.send_message(
                localize(locale,
                    "❌ 奖券不足！需要 1 张抽奖券来移动遮罩。",
                    "❌ 獎券不足！需要 1 張抽獎券來移動遮罩。",
                    "❌ Not enough tickets! Need 1 ticket to move the mask."),
                ephemeral=True
            )
            return

        if progress.get("hard_mask_moved", 0):
            await interaction.response.send_message(
                localize(locale,
                    "❌ 你已经使用过移动遮罩功能了。",
                    "❌ 你已經使用過移動遮罩功能了。",
                    "❌ You've already used the mask move feature."),
                ephemeral=True
            )
            return

        original_dir = progress.get("hard_original_direction", "left")
        new_dir = get_opposite_direction(original_dir)
        if not new_dir:
            await interaction.response.send_message("❌ Direction error.", ephemeral=True)
            return

        # 扣票 + 更新方向 + 标记已移动
        if db.use_tickets(user_id, today, 1):
            db.update_progress(
                user_id, today,
                hard_mask_direction=new_dir,
                hard_mask_moved=1,
            )
            # 重新生成图片并更新消息
            progress_new = db.get_or_create_progress(user_id, today)
            questions_new = db.get_player_questions(user_id, today)
            if questions_new:
                monster_list_new = db.get_all_monster_images()
                monsters_new = {m["id"]: m["filename"] for m in monster_list_new}
                hard_fn_new = monsters_new.get(questions_new["hard_image_id"], "")
                tickets_new = db.get_tickets(user_id, today)
                ctx_new = {
                    "progress": progress_new,
                    "tickets": tickets_new,
                    "easy_filename": monsters_new.get(questions_new["easy_image_id"], ""),
                    "medium_filename": monsters_new.get(questions_new["medium_image_id"], ""),
                    "hard_filename": hard_fn_new,
                    "questions": questions_new,
                }
                # 直接发新的游戏视图，使用followup建立新消息
                await ui.show_difficulty(interaction, "hard", ctx_new, locale)
            else:
                await interaction.response.send_message("Mask moved!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ 奖券不足！", ephemeral=True)

    # ── 复位遮罩 ──
    elif custom_id == "mm_reset_mask":
        progress = db.get_or_create_progress(user_id, today)
        original_dir = progress.get("hard_original_direction", "left")
        db.update_progress(user_id, today, hard_mask_direction=original_dir)
        # 复位后刷新图片
        questions_new = db.get_player_questions(user_id, today)
        if questions_new:
            monster_list_new = db.get_all_monster_images()
            monsters_new = {m["id"]: m["filename"] for m in monster_list_new}
            hard_fn = monsters_new.get(questions_new["hard_image_id"], "")
            tickets_new = db.get_tickets(user_id, today)
            progress_new = db.get_or_create_progress(user_id, today)
            ctx = {
                "progress": progress_new,
                "tickets": tickets_new,
                "easy_filename": monsters_new.get(questions_new["easy_image_id"], ""),
                "medium_filename": monsters_new.get(questions_new["medium_image_id"], ""),
                "hard_filename": hard_fn,
                "questions": questions_new,
            }
            await ui.show_difficulty(interaction, "hard", ctx, locale)

    # ── 抽奖按钮 ──
    elif custom_id == "mm_lottery_" + today:
        await ui.show_lottery(interaction)

    # ── 抽奖次数选择 → 立即抽奖 ──
    elif custom_id.startswith("mm_draw_"):
        count = int(custom_id.replace("mm_draw_", ""))
        tickets = db.get_tickets(user_id, today)
        max_draw = min(count, tickets)
        await _do_lottery_draw(interaction, db, user_id, today, locale, max_draw)
