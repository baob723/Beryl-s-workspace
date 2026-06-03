"""
定时任务调度器
用于自动更新题目
支持多种刷新模式：daily、random、manual、per_player
"""
import schedule
import time
import random
from datetime import datetime, date
from database import Database
from config import (
    DIFFICULTY_EASY, DIFFICULTY_MEDIUM, DIFFICULTY_HARD,
    CHALLENGE_RESET_HOUR, CHALLENGE_RESET_MINUTE, TIMEZONE,
    REFRESH_MODE_DAILY, REFRESH_MODE_RANDOM, REFRESH_MODE_MANUAL, REFRESH_MODE_PER_PLAYER
)
import pytz

# Misty Monsters reset
from datetime import timezone, timedelta
CST = timezone(timedelta(hours=8))

def misty_monsters_daily_reset():
    """Teon R: Misty Monsters 每日重置（10:00 UTC+8）"""
    from games.misty_monsters.database import MistyDatabase
    from datetime import date, datetime
    
    db = MistyDatabase()
    today = date.today().isoformat()
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    
    # 1. 结算昨日排行榜第1名（只记录，不发奖，等玩家在/profile中领）
    winner = db.get_yesterday_winner(yesterday)
    if winner:
        print(f"[Misty Monsters] Yesterday's #1: {winner['discord_username']} ({winner['discord_id']})")
    
    # 2. 清除旧的玩家进度（保留记录）
    db.cursor.execute(
        "DELETE FROM player_progress WHERE date < ?", (yesterday,)
    )
    db.cursor.execute(
        "DELETE FROM daily_player_questions WHERE date < ?", (yesterday,)
    )
    db.cursor.execute(
        "DELETE FROM share_records WHERE date < ?", (yesterday,)
    )
    
    db.commit()
    print(f"[Misty Monsters] Daily reset complete at {datetime.now(CST).strftime('%H:%M')} UTC+8")
    db.close()

def select_daily_questions():
    """选择每日题目（统一题目模式）"""
    db = Database()
    
    # 检查当前刷新模式
    settings = db.get_refresh_settings()
    mode = settings.get('mode', REFRESH_MODE_DAILY)
    
    # 只有daily和random模式才需要统一刷新题目
    if mode == REFRESH_MODE_PER_PLAYER:
        print(f"[{datetime.now()}] Per-player mode active. No unified questions needed.")
        db.close()
        return
    
    today = date.today().isoformat()
    
    # 获取各难度的题目
    easy_questions = db.get_questions_by_difficulty(DIFFICULTY_EASY)
    medium_questions = db.get_questions_by_difficulty(DIFFICULTY_MEDIUM)
    hard_questions = db.get_questions_by_difficulty(DIFFICULTY_HARD)
    
    if not all([easy_questions, medium_questions, hard_questions]):
        print(f"[{datetime.now()}] Error: Not enough questions in database")
        db.close()
        return
    
    # 随机选择
    easy_q = random.choice(easy_questions)
    medium_q = random.choice(medium_questions)
    hard_q = random.choice(hard_questions)
    
    # 设置今日题目
    db.set_daily_questions(today, easy_q['id'], medium_q['id'], hard_q['id'])
    db.update_last_refresh()
    
    print(f"[{datetime.now()}] Daily questions updated for {today}")
    print(f"  Easy: {easy_q['answer']}")
    print(f"  Medium: {medium_q['answer']}")
    print(f"  Hard: {hard_q['answer']}")
    
    db.close()

def check_and_refresh():
    """根据设置检查是否需要刷新"""
    db = Database()
    settings = db.get_refresh_settings()
    mode = settings.get('mode', REFRESH_MODE_DAILY)
    
    if mode == REFRESH_MODE_RANDOM:
        # 随机模式：检查间隔时间
        last_refresh = settings.get('last_refresh')
        interval = settings.get('refresh_interval_minutes', 60)
        
        if last_refresh:
            last_time = datetime.fromisoformat(last_refresh)
            minutes_since = (datetime.now() - last_time).total_seconds() / 60
            
            if minutes_since >= interval:
                print(f"[{datetime.now()}] Random mode: Interval {interval}min reached. Refreshing...")
                db.close()
                select_daily_questions()
            else:
                print(f"[{datetime.now()}] Random mode: Next refresh in {interval - minutes_since:.0f} minutes")
                db.close()
        else:
            # 首次刷新
            db.close()
            select_daily_questions()
    
    elif mode == REFRESH_MODE_DAILY:
        # 每日模式：由schedule处理
        pass
    
    elif mode == REFRESH_MODE_MANUAL:
        # 手动模式：不自动刷新
        pass
    
    elif mode == REFRESH_MODE_PER_PLAYER:
        # 每名玩家不同模式：不统一刷新
        pass
    
    else:
        db.close()

def run_scheduler():
    """运行定时任务"""
    db = Database()
    settings = db.get_refresh_settings()
    mode = settings.get('mode', REFRESH_MODE_DAILY)
    db.close()
    
    if mode == REFRESH_MODE_DAILY:
        # 每日模式：每天10:00刷新
        schedule.every().day.at(f"{CHALLENGE_RESET_HOUR:02d}:{CHALLENGE_RESET_MINUTE:02d}").do(select_daily_questions)
        print(f"Scheduler started (DAILY mode). Questions update at {CHALLENGE_RESET_HOUR:02d}:{CHALLENGE_RESET_MINUTE:02d} {TIMEZONE}")
        # Misty Monsters 每日重置
        schedule.every().day.at(f"{CHALLENGE_RESET_HOUR:02d}:{CHALLENGE_RESET_MINUTE:02d}").do(misty_monsters_daily_reset)
        print(f"[Misty Monsters] Daily reset scheduled at {CHALLENGE_RESET_HOUR:02d}:{CHALLENGE_RESET_MINUTE:02d} UTC+8")
    
    elif mode == REFRESH_MODE_RANDOM:
        # 随机模式：每分钟检查是否需要刷新
        interval = settings.get('refresh_interval_minutes', 60)
        schedule.every(1).minutes.do(check_and_refresh)
        print(f"Scheduler started (RANDOM mode). Checking every minute for {interval}min interval")
    
    elif mode == REFRESH_MODE_MANUAL:
        # 手动模式：只检查一次是否有题目
        print(f"Scheduler started (MANUAL mode). Admin must manually refresh questions.")
    
    elif mode == REFRESH_MODE_PER_PLAYER:
        # 每名玩家不同模式：不需要统一刷新
        print(f"Scheduler started (PER_PLAYER mode). Each player gets unique questions.")
    
    # 立即执行一次检查（如果今天还没有设置且是daily/random模式）
    if mode in [REFRESH_MODE_DAILY, REFRESH_MODE_RANDOM, REFRESH_MODE_MANUAL]:
        db = Database()
        today = date.today().isoformat()
        daily = db.get_daily_questions(today)
        db.close()
        
        if not daily:
            print("No daily questions set for today. Setting now...")
            select_daily_questions()
    
    # 循环执行
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == '__main__':
    run_scheduler()
