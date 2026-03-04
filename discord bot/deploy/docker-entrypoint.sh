#!/bin/bash
set -e

# 创建必要的目录
mkdir -p /app/data /app/logs

# 初始化数据库（如果不存在）
if [ ! -f /app/data/crossword.db ]; then
    echo "Initializing database..."
    cd /app && python init_data.py
fi

# 根据环境变量决定启动模式
case "${BOT_MODE:-bot}" in
    bot)
        echo "Starting Discord Bot..."
        exec python bot.py
        ;;
    admin)
        echo "Starting Admin Panel..."
        exec python admin_panel.py
        ;;
    scheduler)
        echo "Starting Scheduler..."
        exec python scheduler.py
        ;;
    all)
        echo "Starting all services..."
        # 启动调度器（后台）
        python scheduler.py &
        # 启动管理后台（后台）
        python admin_panel.py &
        # 启动主 bot（前台）
        exec python bot.py
        ;;
    *)
        echo "Unknown mode: $BOT_MODE"
        echo "Usage: BOT_MODE=bot|admin|scheduler|all"
        exit 1
        ;;
esac
