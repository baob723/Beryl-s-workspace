import sqlite3
import json
import os
from datetime import datetime, date, timedelta
from pathlib import Path
from config import MAX_ATTEMPTS_PER_LEVEL, REFRESH_MODE_DAILY

# 支持从环境变量配置数据库路径（本地测试用）
if os.getenv('DATABASE_PATH'):
    DB_PATH = Path(os.getenv('DATABASE_PATH'))
else:
    DB_PATH = Path(__file__).parent / 'data' / 'crossword.db'

class Database:
    def __init__(self):
        DB_PATH.parent.mkdir(exist_ok=True)
        self._connect()
        self._init_tables()
    
    def _connect(self):
        """建立数据库连接"""
        self.conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
    
    def _init_tables(self):
        """初始化数据库表"""
        # 题库表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS questions (
                id TEXT PRIMARY KEY,
                difficulty TEXT NOT NULL,
                answer TEXT NOT NULL,
                clue TEXT NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 奖励内容表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS rewards (
                id TEXT PRIMARY KEY,
                tier TEXT NOT NULL,
                name_en TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                display_order INTEGER DEFAULT 0,
                icon TEXT DEFAULT ''
            )
        ''')
        
        # 兑换码表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS redemption_codes (
                code TEXT PRIMARY KEY,
                tier TEXT NOT NULL,
                status TEXT DEFAULT 'unused',
                imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                dispensed_at TIMESTAMP,
                dispense_order INTEGER,
                claimed_discord_id TEXT,
                claimed_discord_username TEXT,
                claimed_at TIMESTAMP,
                challenge_date DATE
            )
        ''')
        
        # 玩家进度表（支持多次挑战）
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS player_progress (
                discord_id TEXT NOT NULL,
                discord_username TEXT NOT NULL,
                challenge_date DATE NOT NULL,
                attempt_number INTEGER DEFAULT 1,
                state TEXT DEFAULT 'not_started',
                easy_question_id TEXT,
                easy_wrong_attempts INTEGER DEFAULT 0,
                easy_start_time TIMESTAMP,
                easy_completed BOOLEAN DEFAULT 0,
                easy_completion_time INTEGER,
                medium_question_id TEXT,
                medium_wrong_attempts INTEGER DEFAULT 0,
                medium_start_time TIMESTAMP,
                medium_completed BOOLEAN DEFAULT 0,
                medium_completion_time INTEGER,
                hard_question_id TEXT,
                hard_wrong_attempts INTEGER DEFAULT 0,
                hard_start_time TIMESTAMP,
                hard_completed BOOLEAN DEFAULT 0,
                hard_completion_time INTEGER,
                total_time INTEGER,
                reward_code TEXT,
                reward_tier TEXT,
                easy_reward_code TEXT,
                medium_reward_code TEXT,
                hard_reward_code TEXT,
                PRIMARY KEY (discord_id, challenge_date, attempt_number)
            )
        ''')
        
        # 每日题目表（统一题目模式）
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_questions (
                date DATE PRIMARY KEY,
                easy_question_id TEXT NOT NULL,
                medium_question_id TEXT NOT NULL,
                hard_question_id TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (easy_question_id) REFERENCES questions(id),
                FOREIGN KEY (medium_question_id) REFERENCES questions(id),
                FOREIGN KEY (hard_question_id) REFERENCES questions(id)
            )
        ''')
        
        # 玩家专属题目表（支持多次挑战，每次不同题目）
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS player_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                discord_id TEXT NOT NULL,
                challenge_date DATE NOT NULL,
                attempt_number INTEGER DEFAULT 1,
                easy_question_id TEXT NOT NULL,
                medium_question_id TEXT NOT NULL,
                hard_question_id TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(discord_id, challenge_date, attempt_number),
                FOREIGN KEY (easy_question_id) REFERENCES questions(id),
                FOREIGN KEY (medium_question_id) REFERENCES questions(id),
                FOREIGN KEY (hard_question_id) REFERENCES questions(id)
            )
        ''')
        
        # 刷新模式设置表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS refresh_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                mode TEXT DEFAULT 'daily',
                last_refresh TIMESTAMP,
                refresh_interval_minutes INTEGER DEFAULT 60,
                is_active BOOLEAN DEFAULT 1
            )
        ''')
        # 插入默认设置
        self.cursor.execute('''
            INSERT OR IGNORE INTO refresh_settings (id, mode) VALUES (1, 'daily')
        ''')
        
        # 邀请系统表（每日可重新使用）
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS referrals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                inviter_discord_id TEXT NOT NULL,
                invitee_discord_id TEXT,
                invite_code TEXT NOT NULL,
                invite_date DATE NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                reward_claimed BOOLEAN DEFAULT 0,
                UNIQUE(invite_code, invite_date)
            )
        ''')
        
        # 额外挑战次数表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS extra_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                discord_id TEXT NOT NULL,
                source TEXT NOT NULL,
                source_id TEXT,
                valid_date DATE NOT NULL,
                used BOOLEAN DEFAULT 0,
                used_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建索引
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_questions_difficulty ON questions(difficulty)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_codes_tier_status ON redemption_codes(tier, status)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_progress_date ON player_progress(challenge_date)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_codes_claimed ON redemption_codes(claimed_discord_id)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_player_questions ON player_questions(discord_id, challenge_date)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_referrals_inviter ON referrals(inviter_discord_id)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_referrals_invitee ON referrals(invitee_discord_id)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_extra_attempts ON extra_attempts(discord_id, valid_date, used)')
        
        self.conn.commit()
    
    # ========== 题库管理 ==========
    
    def add_question(self, question_id, difficulty, answer, clue):
        """添加题目"""
        self.cursor.execute('''
            INSERT INTO questions (id, difficulty, answer, clue)
            VALUES (?, ?, ?, ?)
        ''', (question_id, difficulty, answer, clue))
        self.conn.commit()
        return True
    
    def update_question(self, question_id, answer=None, clue=None, is_active=None):
        """更新题目"""
        updates = []
        params = []
        if answer is not None:
            updates.append('answer = ?')
            params.append(answer)
        if clue is not None:
            updates.append('clue = ?')
            params.append(clue)
        if is_active is not None:
            updates.append('is_active = ?')
            params.append(is_active)
        
        if not updates:
            return False
        
        params.append(question_id)
        self.cursor.execute(f'''
            UPDATE questions 
            SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', params)
        self.conn.commit()
        return True
    
    def delete_question(self, question_id):
        """删除题目"""
        self.cursor.execute('DELETE FROM questions WHERE id = ?', (question_id,))
        self.conn.commit()
        return True
    
    def get_question(self, question_id):
        """获取单个题目"""
        self.cursor.execute('SELECT * FROM questions WHERE id = ?', (question_id,))
        row = self.cursor.fetchone()
        return dict(row) if row else None
    
    def get_questions_by_difficulty(self, difficulty, only_active=True):
        """获取指定难度的题目列表"""
        if only_active:
            self.cursor.execute('''
                SELECT * FROM questions 
                WHERE difficulty = ? AND is_active = 1
                ORDER BY created_at
            ''', (difficulty,))
        else:
            self.cursor.execute('''
                SELECT * FROM questions 
                WHERE difficulty = ?
                ORDER BY created_at
            ''', (difficulty,))
        return [dict(row) for row in self.cursor.fetchall()]
    
    def get_all_questions(self):
        """获取所有题目"""
        self.cursor.execute('SELECT * FROM questions ORDER BY difficulty, created_at')
        return [dict(row) for row in self.cursor.fetchall()]
    
    # ========== 每日题目 ==========
    
    def set_daily_questions(self, challenge_date, easy_id, medium_id, hard_id):
        """设置每日题目"""
        self.cursor.execute('''
            INSERT OR REPLACE INTO daily_questions 
            (date, easy_question_id, medium_question_id, hard_question_id)
            VALUES (?, ?, ?, ?)
        ''', (challenge_date, easy_id, medium_id, hard_id))
        self.conn.commit()
        return True
    
    def get_daily_questions(self, challenge_date):
        """获取指定日期的题目"""
        self.cursor.execute('''
            SELECT * FROM daily_questions WHERE date = ?
        ''', (challenge_date,))
        row = self.cursor.fetchone()
        if not row:
            return None
        
        # 获取具体题目内容
        daily = dict(row)
        easy = self.get_question(daily['easy_question_id'])
        medium = self.get_question(daily['medium_question_id'])
        hard = self.get_question(daily['hard_question_id'])
        
        return {
            'date': daily['date'],
            'easy': easy,
            'medium': medium,
            'hard': hard
        }
    
    # ========== 玩家进度 ==========
    
    def get_or_create_progress(self, discord_id, discord_username, challenge_date, attempt_number=1):
        """获取或创建玩家进度，支持多次挑战"""
        self.cursor.execute('''
            SELECT * FROM player_progress 
            WHERE discord_id = ? AND challenge_date = ? AND attempt_number = ?
        ''', (discord_id, challenge_date, attempt_number))
        row = self.cursor.fetchone()
        
        if row:
            return dict(row)
        
        # 获取今日题目（根据模式决定）
        settings = self.get_refresh_settings()
        mode = settings.get('mode', 'daily')
        
        if mode == 'per_player':
            # 每名玩家不同题目模式
            daily = self.get_or_create_player_questions(discord_id, challenge_date, attempt_number)
        else:
            # 统一题目模式
            daily = self.get_daily_questions(challenge_date)
        
        if not daily:
            return None
        
        # 创建新进度
        self.cursor.execute('''
            INSERT INTO player_progress 
            (discord_id, discord_username, challenge_date, attempt_number, state,
             easy_question_id, medium_question_id, hard_question_id)
            VALUES (?, ?, ?, ?, 'not_started', ?, ?, ?)
        ''', (discord_id, discord_username, challenge_date, attempt_number,
              daily['easy']['id'], daily['medium']['id'], daily['hard']['id']))
        self.conn.commit()
        
        return self.get_or_create_progress(discord_id, discord_username, challenge_date, attempt_number)
    
    def update_progress(self, discord_id, challenge_date, attempt_number=1, **kwargs):
        """更新玩家进度"""
        allowed_fields = [
            'state', 'easy_wrong_attempts', 'easy_start_time', 'easy_completed', 
            'easy_completion_time', 'medium_wrong_attempts', 'medium_start_time',
            'medium_completed', 'medium_completion_time', 'hard_wrong_attempts',
            'hard_start_time', 'hard_completed', 'hard_completion_time',
            'total_time', 'reward_code', 'reward_tier'
        ]
        
        updates = []
        params = []
        for key, value in kwargs.items():
            if key in allowed_fields:
                updates.append(f'{key} = ?')
                params.append(value)
        
        if not updates:
            return False
        
        params.extend([discord_id, challenge_date, attempt_number])
        self.cursor.execute(f'''
            UPDATE player_progress 
            SET {', '.join(updates)}
            WHERE discord_id = ? AND challenge_date = ? AND attempt_number = ?
        ''', params)
        self.conn.commit()
        return True
    
    # ========== 兑换码管理 ==========
    
    def import_codes(self, tier, codes):
        """批量导入兑换码"""
        imported = 0
        for code in codes:
            try:
                self.cursor.execute('''
                    INSERT INTO redemption_codes (code, tier)
                    VALUES (?, ?)
                ''', (code.strip(), tier))
                imported += 1
            except sqlite3.IntegrityError:
                # 兑换码已存在，跳过
                pass
        self.conn.commit()
        return imported
    
    def get_next_available_code(self, tier):
        """获取下一个可用兑换码（按导入顺序）"""
        self.cursor.execute('''
            SELECT code FROM redemption_codes 
            WHERE tier = ? AND status = 'unused'
            ORDER BY imported_at ASC
            LIMIT 1
        ''', (tier,))
        row = self.cursor.fetchone()
        return row['code'] if row else None
    
    def dispense_code(self, code, discord_id, discord_username, challenge_date):
        """派发兑换码给玩家"""
        # 获取当前派发顺序号
        self.cursor.execute('''
            SELECT MAX(dispense_order) as max_order 
            FROM redemption_codes
        ''')
        result = self.cursor.fetchone()
        next_order = (result['max_order'] or 0) + 1
        
        self.cursor.execute('''
            UPDATE redemption_codes 
            SET status = 'used',
                dispensed_at = CURRENT_TIMESTAMP,
                dispense_order = ?,
                claimed_discord_id = ?,
                claimed_discord_username = ?,
                claimed_at = CURRENT_TIMESTAMP,
                challenge_date = ?
            WHERE code = ?
        ''', (next_order, discord_id, discord_username, challenge_date, code))
        self.conn.commit()
        return True
    
    def set_level_reward_code(self, discord_id, challenge_date, attempt_number, difficulty, code):
        """设置玩家特定级别的奖励兑换码"""
        field_name = f'{difficulty}_reward_code'
        self.cursor.execute(f'''
            UPDATE player_progress 
            SET {field_name} = ?
            WHERE discord_id = ? AND challenge_date = ? AND attempt_number = ?
        ''', (code, discord_id, challenge_date, attempt_number))
        self.conn.commit()
        return True
    
    def get_level_reward_codes(self, discord_id, challenge_date, attempt_number=1):
        """获取玩家各级别已获得的奖励兑换码"""
        self.cursor.execute('''
            SELECT easy_reward_code, medium_reward_code, hard_reward_code
            FROM player_progress
            WHERE discord_id = ? AND challenge_date = ? AND attempt_number = ?
        ''', (discord_id, challenge_date, attempt_number))
        row = self.cursor.fetchone()
        if row:
            return {
                'easy': row['easy_reward_code'],
                'medium': row['medium_reward_code'],
                'hard': row['hard_reward_code']
            }
        return {'easy': None, 'medium': None, 'hard': None}
    
    def get_code_stats(self, tier):
        """获取兑换码统计"""
        self.cursor.execute('''
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN status = 'unused' THEN 1 ELSE 0 END) as unused,
                SUM(CASE WHEN status = 'used' THEN 1 ELSE 0 END) as used
            FROM redemption_codes
            WHERE tier = ?
        ''', (tier,))
        row = self.cursor.fetchone()
        return {
            'total': row['total'] or 0,
            'unused': row['unused'] or 0,
            'used': row['used'] or 0
        }
    
    def get_all_code_stats(self):
        """获取所有等级兑换码统计"""
        return {
            'bronze': self.get_code_stats('bronze'),
            'silver': self.get_code_stats('silver'),
            'gold': self.get_code_stats('gold')
        }
    
    def get_claimed_codes(self, tier=None, limit=100, offset=0):
        """获取已派发的兑换码记录"""
        if tier:
            self.cursor.execute('''
                SELECT * FROM redemption_codes 
                WHERE tier = ? AND status = 'used'
                ORDER BY dispensed_at DESC
                LIMIT ? OFFSET ?
            ''', (tier, limit, offset))
        else:
            self.cursor.execute('''
                SELECT * FROM redemption_codes 
                WHERE status = 'used'
                ORDER BY dispensed_at DESC
                LIMIT ? OFFSET ?
            ''', (limit, offset))
        return [dict(row) for row in self.cursor.fetchall()]
    
    def get_unused_codes(self, tier=None, limit=100, offset=0):
        """获取未派发的兑换码记录"""
        if tier:
            self.cursor.execute('''
                SELECT * FROM redemption_codes 
                WHERE tier = ? AND status = 'unused'
                ORDER BY imported_at ASC
                LIMIT ? OFFSET ?
            ''', (tier, limit, offset))
        else:
            self.cursor.execute('''
                SELECT * FROM redemption_codes 
                WHERE status = 'unused'
                ORDER BY imported_at ASC
                LIMIT ? OFFSET ?
            ''', (limit, offset))
        return [dict(row) for row in self.cursor.fetchall()]
    
    def delete_codes(self, codes):
        """批量删除兑换码
        
        Args:
            codes: 要删除的兑换码列表
            
        Returns:
            删除的兑换码数量
        """
        if not codes:
            return 0
        
        placeholders = ','.join('?' * len(codes))
        self.cursor.execute(f'''
            DELETE FROM redemption_codes 
            WHERE code IN ({placeholders})
        ''', codes)
        self.conn.commit()
        return self.cursor.rowcount
    
    def get_codes_by_tier_and_status(self, tier=None, status=None, limit=100, offset=0):
        """获取兑换码列表（支持筛选和分页）
        
        Args:
            tier: 等级筛选 (bronze/silver/gold)
            status: 状态筛选 (used/unused)
            limit: 每页数量
            offset: 偏移量
        """
        query = 'SELECT * FROM redemption_codes WHERE 1=1'
        params = []
        
        if tier:
            query += ' AND tier = ?'
            params.append(tier)
        
        if status:
            query += ' AND status = ?'
            params.append(status)
        
        query += ' ORDER BY imported_at DESC LIMIT ? OFFSET ?'
        params.extend([limit, offset])
        
        self.cursor.execute(query, params)
        return [dict(row) for row in self.cursor.fetchall()]
    
    # ========== 奖励内容管理 ==========
    
    def get_rewards_by_tier(self, tier):
        """获取指定等级的奖励内容"""
        self.cursor.execute('''
            SELECT * FROM rewards 
            WHERE tier = ?
            ORDER BY display_order
        ''', (tier,))
        return [dict(row) for row in self.cursor.fetchall()]
    
    def update_rewards(self, tier, rewards_list):
        """更新奖励内容（先删除再插入）"""
        self.cursor.execute('DELETE FROM rewards WHERE tier = ?', (tier,))
        
        for item in rewards_list:
            self.cursor.execute('''
                INSERT INTO rewards (id, tier, name_en, quantity, display_order, icon)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                item['id'],
                tier,
                item['name_en'],
                item['quantity'],
                item.get('display_order', 0),
                item.get('icon', '')
            ))
        self.conn.commit()
        return True
    
    # ========== 排行榜 ==========
    
    def get_leaderboard(self, challenge_date, limit=10, attempt_number=1):
        """获取指定日期的排行榜（只显示完成全部3级的玩家，默认显示第一次挑战）"""
        self.cursor.execute('''
            SELECT 
                discord_id,
                discord_username,
                total_time,
                (easy_wrong_attempts + medium_wrong_attempts + hard_wrong_attempts) as total_wrong
            FROM player_progress
            WHERE challenge_date = ? 
              AND attempt_number = ?
              AND state = 'completed'
              AND easy_completed = 1 
              AND medium_completed = 1 
              AND hard_completed = 1
            ORDER BY total_time ASC
            LIMIT ?
        ''', (challenge_date, attempt_number, limit))
        return [dict(row) for row in self.cursor.fetchall()]
    
    def get_player_rank(self, discord_id, challenge_date, attempt_number=1):
        """获取玩家在指定日期的排名（仅对已完成的玩家，默认第一次挑战）"""
        # 首先检查玩家是否完成了今天的挑战
        self.cursor.execute('''
            SELECT total_time FROM player_progress 
            WHERE discord_id = ? AND challenge_date = ? AND attempt_number = ? AND state = 'completed'
        ''', (discord_id, challenge_date, attempt_number))
        player_row = self.cursor.fetchone()
        
        # 如果玩家未完成挑战，返回 None
        if not player_row or player_row['total_time'] is None:
            return None
        
        # 计算排名：统计用时比玩家短的完成者数量 + 1
        self.cursor.execute('''
            SELECT COUNT(*) + 1 as rank
            FROM player_progress
            WHERE challenge_date = ? 
              AND attempt_number = ?
              AND state = 'completed'
              AND total_time < ?
        ''', (challenge_date, attempt_number, player_row['total_time']))
        row = self.cursor.fetchone()
        return row['rank'] if row else None
    
    # ========== 刷新模式设置 ==========
    
    def get_refresh_settings(self):
        """获取刷新模式设置"""
        self.cursor.execute('SELECT * FROM refresh_settings WHERE id = 1')
        row = self.cursor.fetchone()
        if row:
            return dict(row)
        return {'mode': REFRESH_MODE_DAILY, 'refresh_interval_minutes': 60, 'is_active': 1}
    
    def update_refresh_mode(self, mode, interval_minutes=None):
        """更新刷新模式"""
        if interval_minutes:
            self.cursor.execute('''
                UPDATE refresh_settings 
                SET mode = ?, refresh_interval_minutes = ?
                WHERE id = 1
            ''', (mode, interval_minutes))
        else:
            self.cursor.execute('''
                UPDATE refresh_settings 
                SET mode = ?
                WHERE id = 1
            ''', (mode,))
        self.conn.commit()
        return True
    
    def update_last_refresh(self):
        """更新最后刷新时间"""
        self.cursor.execute('''
            UPDATE refresh_settings 
            SET last_refresh = CURRENT_TIMESTAMP
            WHERE id = 1
        ''')
        self.conn.commit()
    
    # ========== 玩家专属题目（支持多次挑战，每次不同题目） ==========
    
    def get_or_create_player_questions(self, discord_id, challenge_date, attempt_number=1, exclude_question_ids=None):
        """获取或创建玩家专属题目，支持多次挑战且每次题目不同"""
        exclude_question_ids = exclude_question_ids or []
        
        # 先检查是否已存在该次挑战的题目
        self.cursor.execute('''
            SELECT * FROM player_questions 
            WHERE discord_id = ? AND challenge_date = ? AND attempt_number = ?
        ''', (discord_id, challenge_date, attempt_number))
        row = self.cursor.fetchone()
        
        if row:
            result = dict(row)
            return {
                'date': challenge_date,
                'attempt_number': attempt_number,
                'easy': self.get_question(result['easy_question_id']),
                'medium': self.get_question(result['medium_question_id']),
                'hard': self.get_question(result['hard_question_id'])
            }
        
        # 获取各难度的活跃题目，排除已使用的题目
        easy_questions = [q for q in self.get_questions_by_difficulty('easy') if q['id'] not in exclude_question_ids]
        medium_questions = [q for q in self.get_questions_by_difficulty('medium') if q['id'] not in exclude_question_ids]
        hard_questions = [q for q in self.get_questions_by_difficulty('hard') if q['id'] not in exclude_question_ids]
        
        # 如果没有足够的题目（排除后），则使用全部题目
        if len(easy_questions) < 1:
            easy_questions = self.get_questions_by_difficulty('easy')
        if len(medium_questions) < 1:
            medium_questions = self.get_questions_by_difficulty('medium')
        if len(hard_questions) < 1:
            hard_questions = self.get_questions_by_difficulty('hard')
        
        if not all([easy_questions, medium_questions, hard_questions]):
            return None
        
        # 随机选择题目
        import random
        easy_q = random.choice(easy_questions)
        medium_q = random.choice(medium_questions)
        hard_q = random.choice(hard_questions)
        
        # 保存玩家专属题目
        self.cursor.execute('''
            INSERT INTO player_questions 
            (discord_id, challenge_date, attempt_number, easy_question_id, medium_question_id, hard_question_id)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (discord_id, challenge_date, attempt_number, easy_q['id'], medium_q['id'], hard_q['id']))
        self.conn.commit()
        
        return {
            'date': challenge_date,
            'attempt_number': attempt_number,
            'easy': easy_q,
            'medium': medium_q,
            'hard': hard_q
        }
    
    def get_player_attempt_questions(self, discord_id, challenge_date, attempt_number):
        """获取玩家指定次数的挑战题目"""
        self.cursor.execute('''
            SELECT * FROM player_questions 
            WHERE discord_id = ? AND challenge_date = ? AND attempt_number = ?
        ''', (discord_id, challenge_date, attempt_number))
        row = self.cursor.fetchone()
        
        if row:
            result = dict(row)
            return {
                'date': challenge_date,
                'attempt_number': attempt_number,
                'easy': self.get_question(result['easy_question_id']),
                'medium': self.get_question(result['medium_question_id']),
                'hard': self.get_question(result['hard_question_id'])
            }
        return None
    
    def get_used_question_ids(self, discord_id, challenge_date):
        """获取玩家已使用的所有题目ID（用于确保第二次挑战题目不同）"""
        self.cursor.execute('''
            SELECT easy_question_id, medium_question_id, hard_question_id 
            FROM player_questions 
            WHERE discord_id = ? AND challenge_date = ?
        ''', (discord_id, challenge_date))
        rows = self.cursor.fetchall()
        
        used_ids = set()
        for row in rows:
            used_ids.add(row['easy_question_id'])
            used_ids.add(row['medium_question_id'])
            used_ids.add(row['hard_question_id'])
        return list(used_ids)
    
    # ========== 邀请系统（每日可使用一次） ==========
    
    def create_daily_invite_code(self, inviter_discord_id, invite_date):
        """创建今日邀请码（每日一个）"""
        import secrets
        import string
        
        # 检查今日是否已有邀请码
        self.cursor.execute('''
            SELECT invite_code FROM referrals 
            WHERE inviter_discord_id = ? AND invite_date = ?
        ''', (inviter_discord_id, invite_date))
        row = self.cursor.fetchone()
        
        if row:
            # 返回已有的今日邀请码
            return row['invite_code']
        
        # 生成8位邀请码
        code = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))
        
        try:
            self.cursor.execute('''
                INSERT INTO referrals (inviter_discord_id, invite_code, invite_date, status)
                VALUES (?, ?, ?, 'pending')
            ''', (inviter_discord_id, code, invite_date))
            self.conn.commit()
            return code
        except sqlite3.IntegrityError:
            # 如果冲突，重新生成
            return self.create_daily_invite_code(inviter_discord_id, invite_date)
    
    def get_invite_by_code(self, invite_code, invite_date=None):
        """通过邀请码获取邀请信息"""
        if invite_date:
            self.cursor.execute('''
                SELECT * FROM referrals 
                WHERE invite_code = ? AND invite_date = ?
            ''', (invite_code.upper(), invite_date))
        else:
            self.cursor.execute('''
                SELECT * FROM referrals WHERE invite_code = ?
                ORDER BY invite_date DESC LIMIT 1
            ''', (invite_code.upper(),))
        row = self.cursor.fetchone()
        return dict(row) if row else None
    
    def complete_referral(self, invite_code, invitee_discord_id, use_date):
        """完成邀请（新玩家使用邀请码）- 每日可使用一次"""
        # 检查被邀请人是否今日已被邀请过
        self.cursor.execute('''
            SELECT COUNT(*) as count FROM referrals 
            WHERE invitee_discord_id = ? AND invite_date = ? AND status = 'completed'
        ''', (invitee_discord_id, use_date))
        result = self.cursor.fetchone()
        
        if result and result['count'] > 0:
            return False, 'already_invited_today'
        
        # 检查被邀请人是否已是老玩家（玩过游戏 或 成功使用过邀请码）
        # 1. 检查是否开始过游戏
        self.cursor.execute('''
            SELECT COUNT(*) as count FROM player_progress 
            WHERE discord_id = ?
        ''', (invitee_discord_id,))
        result = self.cursor.fetchone()
        has_played = result and result['count'] > 0
        
        # 2. 检查是否成功使用过邀请码（作为被邀请人）
        self.cursor.execute('''
            SELECT COUNT(*) as count FROM referrals 
            WHERE invitee_discord_id = ? AND status = 'completed'
        ''', (invitee_discord_id,))
        result = self.cursor.fetchone()
        has_completed_referral = result and result['count'] > 0
        
        is_new_player = not (has_played or has_completed_referral)
        
        # 如果不是新玩家，返回错误
        if not is_new_player:
            return False, 'not_new_player'
        
        # 获取今日的邀请码信息
        invite = self.get_invite_by_code(invite_code, use_date)
        if not invite:
            # 检查是否是旧日期的邀请码（可能用户输入了昨天的）
            invite = self.get_invite_by_code(invite_code)
            if not invite or invite['invite_date'] != use_date:
                return False, 'invalid_code_or_expired'
        
        if invite['inviter_discord_id'] == invitee_discord_id:
            return False, 'self_invite'
        
        if invite['status'] == 'completed' and invite['invitee_discord_id']:
            # 检查是否是同一被邀请人（可以重复邀请同一人不同日期）
            if invite['invitee_discord_id'] == invitee_discord_id:
                return False, 'already_used_by_you'
            # 不同人且今日已被使用
            return False, 'code_used_today'
        
        # 完成邀请
        self.cursor.execute('''
            UPDATE referrals 
            SET invitee_discord_id = ?, status = 'completed', completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (invitee_discord_id, invite['id']))
        
        # 给邀请人奖励：额外挑战次数（只有新玩家才给奖励）
        self.add_extra_attempt(invite['inviter_discord_id'], 'referral', invite_code, use_date)
        
        self.conn.commit()
        return True, {'inviter': invite['inviter_discord_id'], 'is_new_player': is_new_player}
    
    def get_user_invites(self, discord_id):
        """获取用户的邀请统计（总计）"""
        self.cursor.execute('''
            SELECT 
                COUNT(*) as total_invites,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_invites
            FROM referrals 
            WHERE inviter_discord_id = ?
        ''', (discord_id,))
        row = self.cursor.fetchone()
        return dict(row) if row else {'total_invites': 0, 'completed_invites': 0}
    
    def get_today_completed_invites(self, discord_id, invite_date):
        """获取用户今日已成功邀请的数量"""
        self.cursor.execute('''
            SELECT COUNT(*) as count FROM referrals 
            WHERE inviter_discord_id = ? AND invite_date = ? AND status = 'completed'
        ''', (discord_id, invite_date))
        row = self.cursor.fetchone()
        return row['count'] if row else 0
    
    # ========== 额外挑战次数 ==========
    
    def add_extra_attempt(self, discord_id, source, source_id, valid_date):
        """添加额外挑战次数"""
        self.cursor.execute('''
            INSERT INTO extra_attempts (discord_id, source, source_id, valid_date)
            VALUES (?, ?, ?, ?)
        ''', (discord_id, source, source_id, valid_date))
        self.conn.commit()
        return True
    
    def get_available_extra_attempts(self, discord_id, valid_date):
        """获取可用的额外挑战次数"""
        self.cursor.execute('''
            SELECT COUNT(*) as count FROM extra_attempts 
            WHERE discord_id = ? AND valid_date = ? AND used = 0
        ''', (discord_id, valid_date))
        row = self.cursor.fetchone()
        return row['count'] if row else 0
    
    def use_extra_attempt(self, discord_id, valid_date):
        """使用一次额外挑战次数"""
        self.cursor.execute('''
            UPDATE extra_attempts 
            SET used = 1, used_at = CURRENT_TIMESTAMP
            WHERE id = (
                SELECT id FROM extra_attempts 
                WHERE discord_id = ? AND valid_date = ? AND used = 0
                ORDER BY created_at ASC LIMIT 1
            )
        ''', (discord_id, valid_date))
        self.conn.commit()
        return self.cursor.rowcount > 0
    
    def get_extra_attempts_history(self, discord_id, limit=10):
        """获取额外挑战次数使用历史"""
        self.cursor.execute('''
            SELECT * FROM extra_attempts 
            WHERE discord_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        ''', (discord_id, limit))
        return [dict(row) for row in self.cursor.fetchall()]
    
    def reset_all_progress(self):
        """重置所有玩家进度（仅用于测试）"""
        # 删除所有玩家进度
        self.cursor.execute('DELETE FROM player_progress')
        # 删除所有玩家专属题目
        self.cursor.execute('DELETE FROM player_questions')
        # 删除所有额外挑战次数
        self.cursor.execute('DELETE FROM extra_attempts')
        # 删除所有邀请记录
        self.cursor.execute('DELETE FROM referrals')
        self.conn.commit()
        return True
    
    def close(self):
        """关闭数据库连接"""
        self.conn.close()
