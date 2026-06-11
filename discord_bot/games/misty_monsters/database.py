"""
Teon R: Misty Monsters — 数据库模块
独立于原填字游戏的数据库，使用单独的文件。
"""

import sqlite3
import json
import os
from datetime import datetime, date, timedelta
from pathlib import Path

# 数据库路径
DB_PATH = Path(__file__).parent.parent / 'data' / 'misty_monsters.db'


class MistyDatabase:
    def __init__(self):
        """独立数据库，与原 crossword.db 分开"""
        DB_PATH.parent.mkdir(exist_ok=True)
        self.conn = sqlite3.connect(str(DB_PATH), check_same_thread=False, timeout=10)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA busy_timeout=5000")
        self.cursor = self.conn.cursor()
        self._init_tables()

    def _init_tables(self):
        """初始化所有表"""
        # ─── 怪物图片池 ───
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS monster_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL UNIQUE,   -- 文件名（含扩展名）
                answer TEXT NOT NULL,             -- 答案 = 去扩展名文件名
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # ─── 每日玩家题目分配 ───
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_player_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                discord_id TEXT NOT NULL,
                date TEXT NOT NULL,                -- YYYY-MM-DD
                easy_image_id INTEGER NOT NULL,    -- 对应 monster_images.id
                medium_image_id INTEGER NOT NULL,
                hard_image_id INTEGER NOT NULL,
                UNIQUE(discord_id, date)
            )
        ''')

        # ─── 玩家进度 ───
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS player_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                discord_id TEXT NOT NULL,
                date TEXT NOT NULL,                 -- YYYY-MM-DD
                discord_username TEXT DEFAULT '',
                -- Easy 进度
                easy_completed INTEGER DEFAULT 0,
                easy_wrong_attempts INTEGER DEFAULT 0,
                easy_start_time TIMESTAMP,
                easy_completion_time REAL,         -- 用时（秒）
                -- Medium 进度
                medium_completed INTEGER DEFAULT 0,
                medium_wrong_attempts INTEGER DEFAULT 0,
                medium_start_time TIMESTAMP,
                medium_completion_time REAL,
                -- Hard 进度
                hard_completed INTEGER DEFAULT 0,
                hard_wrong_attempts INTEGER DEFAULT 0,
                hard_start_time TIMESTAMP,
                hard_completion_time REAL,
                -- Hard 特殊
                hard_mask_direction TEXT DEFAULT '',-- 当前遮罩方向
                hard_mask_moved INTEGER DEFAULT 0, -- 是否已移动过（0/1）
                hard_original_direction TEXT DEFAULT '', -- 原始随机方向
                -- 总用时
                total_time REAL DEFAULT 0,
                total_wrong_attempts INTEGER DEFAULT 0, -- 全局答错次数
                UNIQUE(discord_id, date)
            )
        ''')

        # ─── 玩家奖券 ───
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS player_tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                discord_id TEXT NOT NULL,
                date TEXT NOT NULL,                 -- YYYY-MM-DD
                tickets INTEGER DEFAULT 0,         -- 当日剩余票数
                rank_bonus_awarded INTEGER DEFAULT 0, -- 昨日排名奖励是否已发
                UNIQUE(discord_id, date)
            )
        ''')

        # ─── 奖池配置 ───
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS lottery_prizes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,                 -- 奖品名称（如"高级HP药水 x30"）
                description TEXT DEFAULT '',        -- 奖品描述
                quantity INTEGER DEFAULT 0,        -- 奖品总数量（0=无限）
                used_quantity INTEGER DEFAULT 0,   -- 已发放数量
                probability REAL NOT NULL,          -- 概率 0.0 ~ 1.0
                is_active INTEGER DEFAULT 1,       -- 1=上架 0=下架
                display_order INTEGER DEFAULT 0,   -- 显示顺序
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # ─── 兑换码池 ───
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS lottery_codes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,          -- 兑换码
                prize_id INTEGER NOT NULL,          -- 关联 lottery_prizes.id
                status TEXT DEFAULT 'unused',       -- unused / used
                claimed_by_discord_id TEXT DEFAULT '',  -- 领取人 Discord ID
                claimed_by_username TEXT DEFAULT '',    -- 领取人用户名
                claimed_at TIMESTAMP,
                imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # ─── 分享记录 ───
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS share_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sharer_discord_id TEXT NOT NULL,     -- 分享者
                joiner_discord_id TEXT,              -- 通过分享进入的玩家
                date TEXT NOT NULL,                   -- YYYY-MM-DD
                sharer_rewarded INTEGER DEFAULT 0,   -- 分享者奖励已发
                joiner_rewarded INTEGER DEFAULT 0,   -- 加入者奖励已发
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # ─── 自定义嘲讽 ───
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS custom_taunts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                submitter_discord_id TEXT NOT NULL,
                submitter_name TEXT DEFAULT '',
                status TEXT DEFAULT 'pending',        -- pending / approved / rejected
                date_submitted TEXT NOT NULL,          -- 提交日期 YYYY-MM-DD
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # ─── 管理层嘲讽（多语言版本）───
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS managed_taunts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text_cn TEXT NOT NULL DEFAULT '',
                text_tw TEXT NOT NULL DEFAULT '',
                text_en TEXT NOT NULL DEFAULT '',
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # ─── 频道白名单 ───
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS channel_whitelist (
                guild_id TEXT NOT NULL,
                channel_id TEXT NOT NULL,
                PRIMARY KEY (guild_id, channel_id)
            )
        ''')

        self.conn.commit()

        # 兼容旧表：添加 total_wrong_attempts 字段（如果不存在）
        try:
            self.cursor.execute(
                "ALTER TABLE player_progress ADD COLUMN total_wrong_attempts INTEGER DEFAULT 0"
            )
            self.conn.commit()
        except sqlite3.OperationalError:
            pass  # 字段已存在

    # ═══════════════════════════════════════════
    # 怪物图片管理
    # ═══════════════════════════════════════════

    def add_monster_image(self, filename: str, answer: str) -> int:
        """添加一张怪物图片，返回 id"""
        self.cursor.execute(
            'INSERT OR IGNORE INTO monster_images (filename, answer) VALUES (?, ?)',
            (filename, answer)
        )
        self.conn.commit()
        row = self.cursor.execute(
            'SELECT id FROM monster_images WHERE filename = ?', (filename,)
        ).fetchone()
        return row['id'] if row else -1

    def get_all_monster_images(self) -> list[dict]:
        """获取所有怪物图片"""
        self.cursor.execute(
            'SELECT id, filename, answer, uploaded_at FROM monster_images ORDER BY id'
        )
        return [dict(r) for r in self.cursor.fetchall()]

    def remove_monster_image(self, image_id: int) -> bool:
        """删除怪物图片"""
        self.cursor.execute('DELETE FROM monster_images WHERE id = ?', (image_id,))
        self.conn.commit()
        return self.cursor.rowcount > 0

    def get_monster_count(self) -> int:
        """图片总数"""
        self.cursor.execute('SELECT COUNT(*) as cnt FROM monster_images')
        return self.cursor.fetchone()['cnt']

    # ═══════════════════════════════════════════
    # 每日玩家题目
    # ═══════════════════════════════════════════

    def assign_player_questions(
        self, discord_id: str, date_str: str,
        easy_id: int, medium_id: int, hard_id: int
    ) -> bool:
        """为玩家分配今日题目（每人独立抽签）"""
        self.cursor.execute('''
            INSERT OR IGNORE INTO daily_player_questions
            (discord_id, date, easy_image_id, medium_image_id, hard_image_id)
            VALUES (?, ?, ?, ?, ?)
        ''', (discord_id, date_str, easy_id, medium_id, hard_id))
        self.conn.commit()
        return self.cursor.rowcount > 0

    def get_player_questions(self, discord_id: str, date_str: str) -> dict | None:
        """获取玩家今日题目分配"""
        self.cursor.execute('''
            SELECT * FROM daily_player_questions
            WHERE discord_id = ? AND date = ?
        ''', (discord_id, date_str))
        row = self.cursor.fetchone()
        return dict(row) if row else None

    # ═══════════════════════════════════════════
    # 玩家进度
    # ═══════════════════════════════════════════

    def get_or_create_progress(self, discord_id: str, date_str: str, username: str = '') -> dict:
        """获取或创建玩家当日进度"""
        self.cursor.execute('''
            SELECT * FROM player_progress WHERE discord_id = ? AND date = ?
        ''', (discord_id, date_str))
        row = self.cursor.fetchone()
        if row:
            return dict(row)

        # 创建新进度
        self.cursor.execute('''
            INSERT INTO player_progress (discord_id, date, discord_username)
            VALUES (?, ?, ?)
        ''', (discord_id, date_str, username))
        self.conn.commit()

        self.cursor.execute('''
            SELECT * FROM player_progress WHERE discord_id = ? AND date = ?
        ''', (discord_id, date_str))
        return dict(self.cursor.fetchone())

    def update_progress(self, discord_id: str, date_str: str, **kwargs):
        """更新进度字段"""
        if not kwargs:
            return
        sets = ', '.join(f'{k} = ?' for k in kwargs)
        values = list(kwargs.values()) + [discord_id, date_str]
        self.cursor.execute(f'''
            UPDATE player_progress SET {sets}
            WHERE discord_id = ? AND date = ?
        ''', values)
        self.conn.commit()

    def get_today_leaderboard(self, date_str: str) -> list[dict]:
        """获取今日排行榜（按总用时升序，仅已完成3关的玩家）"""
        self.cursor.execute('''
            SELECT discord_id, discord_username, total_time, easy_completion_time,
                   medium_completion_time, hard_completion_time
            FROM player_progress
            WHERE date = ? AND easy_completed = 1
              AND medium_completed = 1 AND hard_completed = 1
            ORDER BY total_time ASC
            LIMIT 50
        ''', (date_str,))
        return [dict(r) for r in self.cursor.fetchall()]

    # ═══════════════════════════════════════════
    # 玩家奖券
    # ═══════════════════════════════════════════

    def get_tickets(self, discord_id: str, date_str: str) -> int:
        """获取玩家当日奖券数"""
        self.conn.commit()  # 确保读到最新数据
        self.cursor.execute('''
            SELECT tickets FROM player_tickets WHERE discord_id = ? AND date = ?
        ''', (discord_id, date_str))
        row = self.cursor.fetchone()
        return row['tickets'] if row else 0

    def add_tickets(self, discord_id: str, date_str: str, amount: int, username: str = ''):
        """增加奖券（自动忽略负数）"""
        if amount <= 0:
            return
        self.cursor.execute('''
            INSERT INTO player_tickets (discord_id, date, tickets)
            VALUES (?, ?, ?)
            ON CONFLICT(discord_id, date) DO UPDATE SET
                tickets = tickets + excluded.tickets
        ''', (discord_id, date_str, amount))
        self.conn.commit()

    def use_tickets(self, discord_id: str, date_str: str, amount: int) -> bool:
        """消耗奖券，返回是否成功（带防负保护）"""
        self.cursor.execute('''
            UPDATE player_tickets SET tickets = tickets - ?
            WHERE discord_id = ? AND date = ? AND tickets >= ?
        ''', (amount, discord_id, date_str, amount))
        changed = self.cursor.rowcount
        self.conn.commit()
        return changed > 0

    def reset_all_tickets(self, date_str: str):
        """每日 10:00 清空所有玩家奖券"""
        self.cursor.execute(
            'DELETE FROM player_tickets WHERE date < ?', (date_str,)
        )
        self.conn.commit()

    def check_rank_bonus(self, discord_id: str, date_str: str) -> bool:
        """检查昨日排名奖励是否已领取"""
        self.cursor.execute('''
            SELECT rank_bonus_awarded FROM player_tickets
            WHERE discord_id = ? AND date = ?
        ''', (discord_id, date_str))
        row = self.cursor.fetchone()
        return bool(row and row['rank_bonus_awarded'])

    def award_rank_bonus(self, discord_id: str, date_str: str):
        """发放排名奖励（+1 票）"""
        self.cursor.execute('''
            INSERT INTO player_tickets (discord_id, date, tickets, rank_bonus_awarded)
            VALUES (?, ?, 1, 1)
            ON CONFLICT(discord_id, date) DO UPDATE SET
                tickets = tickets + 1,
                rank_bonus_awarded = 1
        ''', (discord_id, date_str))
        self.conn.commit()

    def get_yesterday_winner(self, yesterday_str: str) -> dict | None:
        """获取昨日排行榜第一名"""
        lb = self.get_today_leaderboard(yesterday_str)
        return lb[0] if lb else None

    # ═══════════════════════════════════════════
    # 奖池
    # ═══════════════════════════════════════════

    def add_lottery_prize(
        self, name: str, quantity: int, probability: float,
        description: str = '', display_order: int = 0
    ) -> int:
        """添加奖品"""
        self.cursor.execute('''
            INSERT INTO lottery_prizes (name, description, quantity, probability, display_order)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, description, quantity, probability, display_order))
        self.conn.commit()
        return self.cursor.lastrowid

    def get_all_prizes(self) -> list[dict]:
        """获取所有奖品"""
        self.cursor.execute('''
            SELECT * FROM lottery_prizes ORDER BY display_order, id
        ''')
        return [dict(r) for r in self.cursor.fetchall()]

    def get_active_prizes(self) -> list[dict]:
        """获取上架的奖品"""
        self.cursor.execute('''
            SELECT * FROM lottery_prizes
            WHERE is_active = 1
            ORDER BY display_order, id
        ''')
        return [dict(r) for r in self.cursor.fetchall()]

    def update_prize(self, prize_id: int, **kwargs):
        """更新奖品配置"""
        if not kwargs:
            return
        sets = ', '.join(f'{k} = ?' for k in kwargs)
        values = list(kwargs.values()) + [prize_id]
        self.cursor.execute(f'''
            UPDATE lottery_prizes SET {sets} WHERE id = ?
        ''', values)
        self.conn.commit()

    def toggle_prize_active(self, prize_id: int, active: int):
        """上架/下架奖品"""
        self.cursor.execute(
            'UPDATE lottery_prizes SET is_active = ? WHERE id = ?',
            (active, prize_id)
        )
        self.conn.commit()

    def delete_prize(self, prize_id: int):
        """删除奖品"""
        self.cursor.execute('DELETE FROM lottery_prizes WHERE id = ?', (prize_id,))
        self.conn.commit()

    def get_total_probability(self) -> float:
        """计算当前上架奖品总概率"""
        self.cursor.execute('''
            SELECT COALESCE(SUM(probability), 0) as total
            FROM lottery_prizes WHERE is_active = 1
        ''')
        return self.cursor.fetchone()['total']

    # ═══════════════════════════════════════════
    # 兑换码
    # ═══════════════════════════════════════════

    def import_codes(self, prize_id: int, codes: list[str]):
        """批量导入兑换码"""
        for code in codes:
            self.cursor.execute(
                'INSERT OR IGNORE INTO lottery_codes (code, prize_id) VALUES (?, ?)',
                (code, prize_id)
            )
        self.conn.commit()

    def get_codes_by_prize(self, prize_id: int, status: str = None) -> list[dict]:
        """获取某奖品关联的兑换码"""
        if status:
            self.cursor.execute('''
                SELECT * FROM lottery_codes
                WHERE prize_id = ? AND status = ?
                ORDER BY id
            ''', (prize_id, status))
        else:
            self.cursor.execute('''
                SELECT * FROM lottery_codes
                WHERE prize_id = ?
                ORDER BY id
            ''', (prize_id,))
        return [dict(r) for r in self.cursor.fetchall()]

    def get_all_codes(self) -> list[dict]:
        """获取所有兑换码"""
        self.cursor.execute('''
            SELECT c.*, p.name as prize_name
            FROM lottery_codes c
            LEFT JOIN lottery_prizes p ON c.prize_id = p.id
            ORDER BY c.id
        ''')
        return [dict(r) for r in self.cursor.fetchall()]

    def get_unused_code_for_prize(self, prize_id: int) -> str | None:
        """获取某个奖品的一个未使用兑换码"""
        self.cursor.execute('''
            SELECT code FROM lottery_codes
            WHERE prize_id = ? AND status = 'unused'
            LIMIT 1
        ''', (prize_id,))
        row = self.cursor.fetchone()
        return row['code'] if row else None

    def use_code(self, code: str, discord_id: str, username: str):
        """标记兑换码为已使用"""
        self.cursor.execute('''
            UPDATE lottery_codes SET
                status = 'used',
                claimed_by_discord_id = ?,
                claimed_by_username = ?,
                claimed_at = CURRENT_TIMESTAMP
            WHERE code = ? AND status = 'unused'
        ''', (discord_id, username, code))
        self.conn.commit()
        # 同时增加奖品的已发放计数
        if self.cursor.rowcount:
            self.cursor.execute('''
                UPDATE lottery_prizes SET used_quantity = used_quantity + 1
                WHERE id = (SELECT prize_id FROM lottery_codes WHERE code = ?)
            ''', (code,))
            self.conn.commit()
        return self.cursor.rowcount > 0

    def get_code_stats(self, prize_id: int = None) -> dict:
        """兑换码统计"""
        if prize_id:
            self.cursor.execute('''
                SELECT
                    COUNT(*) as total,
                    SUM(CASE WHEN status = 'unused' THEN 1 ELSE 0 END) as unused,
                    SUM(CASE WHEN status = 'used' THEN 1 ELSE 0 END) as used
                FROM lottery_codes WHERE prize_id = ?
            ''', (prize_id,))
        else:
            self.cursor.execute('''
                SELECT
                    COUNT(*) as total,
                    SUM(CASE WHEN status = 'unused' THEN 1 ELSE 0 END) as unused,
                    SUM(CASE WHEN status = 'used' THEN 1 ELSE 0 END) as used
                FROM lottery_codes
            ''')
        return dict(self.cursor.fetchone())

    def delete_code(self, code_id: int) -> bool:
        """删除单条兑换码"""
        self.cursor.execute('DELETE FROM lottery_codes WHERE id = ?', (code_id,))
        self.conn.commit()
        return self.cursor.rowcount > 0

    # ═══════════════════════════════════════════
    # 分享记录
    # ═══════════════════════════════════════════

    def add_share_record(self, sharer_id: str, date_str: str) -> int:
        """记录一次分享，分享者立即获得奖励标记"""
        self.cursor.execute('''
            INSERT INTO share_records (sharer_discord_id, date, sharer_rewarded)
            VALUES (?, ?, 1)
        ''', (sharer_id, date_str))
        self.conn.commit()
        return self.cursor.lastrowid

    def mark_joiner_rewarded(self, record_id: int, joiner_id: str):
        """标记被分享者奖励已发"""
        self.cursor.execute('''
            UPDATE share_records SET
                joiner_discord_id = ?,
                joiner_rewarded = 1
            WHERE id = ?
        ''', (joiner_id, record_id))
        self.conn.commit()

    def has_shared_today(self, discord_id: str, date_str: str) -> bool:
        """检查今天是否分享过"""
        self.cursor.execute('''
            SELECT COUNT(*) as cnt FROM share_records
            WHERE sharer_discord_id = ? AND date = ? AND sharer_rewarded = 1
        ''', (discord_id, date_str))
        return self.cursor.fetchone()['cnt'] > 0

    def has_joined_today(self, discord_id: str, date_str: str) -> bool:
        """检查今天是否通过分享链接进入过"""
        self.cursor.execute('''
            SELECT COUNT(*) as cnt FROM share_records
            WHERE joiner_discord_id = ? AND date = ? AND joiner_rewarded = 1
        ''', (discord_id, date_str))
        return self.cursor.fetchone()['cnt'] > 0

    # ═══════════════════════════════════════════
    # 自定义嘲讽
    # ═══════════════════════════════════════════

    def submit_taunt(self, text: str, discord_id: str, name: str, date_str: str) -> int:
        """提交一条自定义嘲讽"""
        self.cursor.execute('''
            INSERT INTO custom_taunts (text, submitter_discord_id, submitter_name, date_submitted)
            VALUES (?, ?, ?, ?)
        ''', (text, discord_id, name, date_str))
        self.conn.commit()
        return self.cursor.lastrowid

    def get_pending_taunts(self) -> list[dict]:
        """获取待审核的嘲讽"""
        self.cursor.execute('''
            SELECT * FROM custom_taunts WHERE status = 'pending' ORDER BY created_at DESC
        ''')
        return [dict(r) for r in self.cursor.fetchall()]

    def get_approved_taunts(self) -> list[dict]:
        """获取已通过的嘲讽"""
        self.cursor.execute('''
            SELECT * FROM custom_taunts WHERE status = 'approved' ORDER BY created_at DESC
        ''')
        return [dict(r) for r in self.cursor.fetchall()]

    def approve_taunt(self, taunt_id: int) -> bool:
        """审核通过"""
        self.cursor.execute(
            "UPDATE custom_taunts SET status = 'approved' WHERE id = ?", (taunt_id,)
        )
        self.conn.commit()
        return self.cursor.rowcount > 0

    def reject_taunt(self, taunt_id: int) -> bool:
        """拒绝"""
        self.cursor.execute(
            "UPDATE custom_taunts SET status = 'rejected' WHERE id = ?", (taunt_id,)
        )
        self.conn.commit()
        return self.cursor.rowcount > 0

    def get_rejected_taunts(self) -> list[dict]:
        """获取已拒绝的嘲讽"""
        self.cursor.execute('''
            SELECT * FROM custom_taunts WHERE status = 'rejected' ORDER BY created_at DESC
        ''')
        return [dict(r) for r in self.cursor.fetchall()]


    # ═══════════════════════════════════════════
    # 管理层嘲讽（多语言）
    # ═══════════════════════════════════════════

    def add_managed_taunt(self, text_cn: str, text_tw: str = "", text_en: str = "") -> int:
        """添加一条管理层嘲讽"""
        self.cursor.execute(
            "INSERT INTO managed_taunts (text_cn, text_tw, text_en) VALUES (?, ?, ?)",
            (text_cn, text_tw or text_cn, text_en or text_cn)
        )
        self.conn.commit()
        return self.cursor.lastrowid

    def get_all_managed_taunts(self) -> list[dict]:
        """获取所有管理层嘲讽"""
        self.cursor.execute("SELECT * FROM managed_taunts ORDER BY id")
        return [dict(r) for r in self.cursor.fetchall()]

    def get_active_managed_taunts(self) -> list[dict]:
        """获取活跃的管理层嘲讽"""
        self.cursor.execute("SELECT * FROM managed_taunts WHERE is_active=1 ORDER BY id")
        return [dict(r) for r in self.cursor.fetchall()]

    def update_managed_taunt(self, taunt_id: int, text_cn: str = None, text_tw: str = None, text_en: str = None, is_active: int = None):
        """更新管理层嘲讽"""
        fields = {}
        if text_cn is not None: fields["text_cn"] = text_cn
        if text_tw is not None: fields["text_tw"] = text_tw
        if text_en is not None: fields["text_en"] = text_en
        if is_active is not None: fields["is_active"] = is_active
        if not fields: return
        sets = ", ".join(f"{k}=?" for k in fields)
        self.cursor.execute(f"UPDATE managed_taunts SET {sets} WHERE id=?", (*fields.values(), taunt_id))
        self.conn.commit()

    def delete_managed_taunt(self, taunt_id: int):
        """删除管理层嘲讽"""
        self.cursor.execute("DELETE FROM managed_taunts WHERE id=?", (taunt_id,))
        self.conn.commit()

    # ═══════════════════════════════════════════
    # 工具方法
    # ═══════════════════════════════════════════

    BUILTIN_TAUNTS = {
        "zh-CN": [
            "🥴 看来这只怪物太害羞了，把自己藏得太好…要不要分享出去让小伙伴帮你看看？",
            "🤔 已经错了3次了！难道是马赛克太厚了？也可能是…你该换副眼镜了？👓",
            "😏 这位冒险者，你的怪物知识需要充值了…分享出去问问你的公会成员？",
            "👀 我猜你现在脑子里空白的程度跟 Medium 难度的剪影差不多黑。",
            "😂 连续猜错不叫坚持，叫…执着地展示知识盲区。要不叫外援？",
            "🎭 温馨提示：看剪影猜怪物的诀窍是——不要盯着黑的地方看，看轮廓！",
            "💀 换个角度想想？有时候答案比你想象中更简单…要不要分享出去找点灵感？",
            "🌚 朋友，你距离正确答案的距离 ≈ 你和奖励之间的距离。分享出去拉近一下？",
            "🫣 其实怪物也在屏幕后面看着你：「不是吧，这你都猜不到我？」",
            "🍀 你知道吗，在 Teon R 里遇到不认识的怪物，老玩家的做法是——截图问公会频道！",
        ],
        "zh-TW": [
            "🥴 看來這隻怪物太害羞了，把自己藏得太好…要不要分享出去讓小夥伴幫你看看？",
            "🤔 已經錯了3次了！難道是馬賽克太厚了？也可能是…你該換副眼鏡了？👓",
            "😏 這位冒險者，你的怪物知識需要充值了…分享出去問問你的公會成員？",
            "👀 我猜你現在腦子裡空白的程度跟 Medium 難度的剪影差不多黑。",
            "😂 連續猜錯不叫堅持，叫…執著地展示知識盲區。要不叫外援？",
            "🎭 溫馨提示：看剪影猜怪物的訣竅是——不要盯著黑的地方看，看輪廓！",
            "💀 換個角度想想？有時候答案比你想象中更簡單…要不要分享出去找點靈感？",
            "🌚 朋友，你距離正確答案的距離 ≈ 你和獎勵之間的距離。分享出去拉近一下？",
            "🫣 其實怪物也在屏幕後面看著你：「不是吧，這你都猜不到我？」",
            "🍀 你知道嗎，在 Teon R 裡遇到不認識的怪物，老玩家的做法是——截圖問公會頻道！",
        ],
        "en": [
            "🥴 Looks like this monster is too shy, hiding a bit too well... Want to share it out and let friends take a look?",
            "🤔 Three wrong guesses already! Is the mosaic too thick? Or maybe... you need a new pair of glasses? 👓",
            "😏 Adventurer, your monster knowledge needs a refill... Share it out and ask your guildmates?",
            "👀 I bet your mind right now is as blank as the Medium difficulty silhouette.",
            "😂 Keep guessing wrong isn't called persistence... it's called stubbornly showing off your blind spots. How about calling in backup?",
            "🎭 Pro tip for guessing silhouettes: don't stare at the dark part—look at the outline!",
            "💀 Try a different angle? Sometimes the answer is simpler than you think... maybe share it for some inspiration?",
            "🌚 Friend, the distance between you and the right answer ≈ the distance between you and the reward. Sharing might close that gap?",
            "🫣 The monster is watching you from behind the screen: \"Seriously? You can't even guess me?\"",
            "🍀 You know what veterans do in Teon R when they meet a monster they don't recognize? Screenshot and ask the guild channel!",
        ],
    }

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

    def health_check(self) -> dict:
        """数据库健康检查：返回 (ok, count, error)"""
        try:
            self.cursor.execute("SELECT COUNT(*) as cnt FROM managed_taunts")
            count = self.cursor.fetchone()["cnt"]
            return {"ok": True, "count": count, "error": None}
        except Exception as e:
            return {"ok": False, "count": 0, "error": str(e)}

    def migrate_builtin_taunts(self) -> int:
        """首次启动时自动迁移内置嘲讽到 managed_taunts 表"""
        self.cursor.execute("SELECT COUNT(*) as cnt FROM managed_taunts")
        if self.cursor.fetchone()["cnt"] > 0:
            return 0  # 已有数据，跳过
        inserted = 0
        for i in range(10):  # 10条内置嘲讽
            cn = self.BUILTIN_TAUNTS["zh-CN"][i]
            tw = self.BUILTIN_TAUNTS["zh-TW"][i]
            en = self.BUILTIN_TAUNTS["en"][i]
            self.cursor.execute(
                "INSERT INTO managed_taunts (text_cn, text_tw, text_en) VALUES (?, ?, ?)",
                (cn, tw, en)
            )
            inserted += 1
        self.conn.commit()
        return inserted

    # ─── 频道白名单 ───

    def add_allowed_channel(self, guild_id: str, channel_id: str):
        self.cursor.execute(
            "INSERT OR IGNORE INTO channel_whitelist (guild_id, channel_id) VALUES (?, ?)",
            (str(guild_id), str(channel_id))
        )
        self.conn.commit()

    def remove_allowed_channel(self, guild_id: str, channel_id: str):
        self.cursor.execute(
            "DELETE FROM channel_whitelist WHERE guild_id=? AND channel_id=?",
            (str(guild_id), str(channel_id))
        )
        self.conn.commit()

    def get_allowed_channels(self, guild_id: str) -> list:
        self.cursor.execute(
            "SELECT channel_id FROM channel_whitelist WHERE guild_id=? ORDER BY channel_id",
            (str(guild_id),)
        )
        return [row["channel_id"] for row in self.cursor.fetchall()]

    def is_channel_allowed(self, guild_id: str, channel_id: str) -> bool:
        self.cursor.execute(
            "SELECT COUNT(*) as cnt FROM channel_whitelist WHERE guild_id=? AND channel_id=?",
            (str(guild_id), str(channel_id))
        )
        row = self.cursor.fetchone()
        return row["cnt"] > 0

    def has_whitelist(self, guild_id: str) -> bool:
        """检查该服务器是否设置了白名单"""
        self.cursor.execute(
            "SELECT COUNT(*) as cnt FROM channel_whitelist WHERE guild_id=?",
            (str(guild_id),)
        )
        row = self.cursor.fetchone()
        return row["cnt"] > 0

    def clear_allowed_channels(self, guild_id: str):
        """清空该服务器的所有白名单"""
        self.cursor.execute(
            "DELETE FROM channel_whitelist WHERE guild_id=?",
            (str(guild_id),)
        )
        self.conn.commit()

    def close(self):
        self.conn.close()

    def commit(self):
        self.conn.commit()
