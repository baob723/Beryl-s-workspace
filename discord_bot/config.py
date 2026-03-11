import os
from dotenv import load_dotenv

# 根据环境选择配置文件
# 设置 BOT_ENV=local 使用本地测试配置
ENV = os.getenv('BOT_ENV', 'production')
if ENV == 'local':
    # 本地测试环境
    env_file = '.env.local'
    if os.path.exists(env_file):
        load_dotenv(env_file)
    else:
        load_dotenv()  # 回退到默认
else:
    # 生产环境
    load_dotenv()

# Discord Configuration
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
DISCORD_GUILD_ID = int(os.getenv('DISCORD_GUILD_ID', 0))
DISCORD_ADMIN_ROLE_ID = int(os.getenv('DISCORD_ADMIN_ROLE_ID', 0))

# Command Sync Mode
# 'global' - Use global commands (recommended for production, takes 1-2 hours to propagate)
# 'guild' - Use guild-specific commands (for development/testing, instant sync)
# Only set to 'guild' during development, use 'global' for production to avoid duplicates
DISCORD_COMMAND_SYNC_MODE = os.getenv('DISCORD_COMMAND_SYNC_MODE', 'global')

# Admin Panel Configuration
ADMIN_PANEL_HOST = os.getenv('ADMIN_PANEL_HOST', '127.0.0.1')
ADMIN_PANEL_PORT = int(os.getenv('ADMIN_PANEL_PORT', 5000))
ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'admin')
SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-change-this')

# Challenge Configuration
CHALLENGE_RESET_HOUR = int(os.getenv('CHALLENGE_RESET_HOUR', 10))
CHALLENGE_RESET_MINUTE = int(os.getenv('CHALLENGE_RESET_MINUTE', 0))
TIMEZONE = os.getenv('TIMEZONE', 'Asia/Shanghai')

# Question Refresh Modes
REFRESH_MODE_DAILY = 'daily'        # 每日统一刷新
REFRESH_MODE_RANDOM = 'random'      # 定时随机刷新
REFRESH_MODE_MANUAL = 'manual'      # 手动刷新
REFRESH_MODE_PER_PLAYER = 'per_player'  # 每名玩家题目不同

DEFAULT_REFRESH_MODE = os.getenv('DEFAULT_REFRESH_MODE', REFRESH_MODE_DAILY)
RANDOM_REFRESH_INTERVAL_MINUTES = int(os.getenv('RANDOM_REFRESH_INTERVAL_MINUTES', 60))

# Game Configuration
MAX_ATTEMPTS_PER_LEVEL = 3
HINTS_PER_LEVEL = 3
LEADERBOARD_SIZE = 10

# Difficulty Levels
DIFFICULTY_EASY = 'easy'
DIFFICULTY_MEDIUM = 'medium'
DIFFICULTY_HARD = 'hard'

# Reward Tiers
TIER_BRONZE = 'bronze'
TIER_SILVER = 'silver'
TIER_GOLD = 'gold'

# Challenge States
STATE_NOT_STARTED = 'not_started'
STATE_EASY_IN_PROGRESS = 'easy_in_progress'
STATE_EASY_COMPLETED = 'easy_completed'
STATE_MEDIUM_IN_PROGRESS = 'medium_in_progress'
STATE_MEDIUM_COMPLETED = 'medium_completed'
STATE_HARD_IN_PROGRESS = 'hard_in_progress'
STATE_COMPLETED = 'completed'
STATE_FAILED_EASY = 'failed_easy'
STATE_FAILED_MEDIUM = 'failed_medium'
STATE_FAILED_HARD = 'failed_hard'

# Code Status
CODE_UNUSED = 'unused'
CODE_USED = 'used'
