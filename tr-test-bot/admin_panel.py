from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash, generate_password_hash
import csv
import io
import json
import uuid
from datetime import datetime, date
from functools import wraps
from database import Database
from config import (
    ADMIN_PANEL_HOST, ADMIN_PANEL_PORT, ADMIN_USERNAME, ADMIN_PASSWORD, 
    SECRET_KEY, DIFFICULTY_EASY, DIFFICULTY_MEDIUM, DIFFICULTY_HARD,
    TIER_BRONZE, TIER_SILVER, TIER_GOLD
)

app = Flask(__name__)
app.secret_key = SECRET_KEY

# 设置时区为 UTC+8 (Asia/Shanghai)
import pytz
from datetime import datetime
LOCAL_TZ = pytz.timezone('Asia/Shanghai')

# 添加模板过滤器：转换 UTC 时间为本地时间
@app.template_filter('localtime')
def localtime_filter(value):
    """将 UTC 时间转换为本地时间（UTC+8）"""
    if value is None:
        return '-'
    try:
        # 如果 value 是字符串，解析为 datetime
        if isinstance(value, str):
            # 尝试解析 ISO 格式时间
            value = datetime.fromisoformat(value.replace('Z', '+00:00'))
        # 转换为本地时间
        if value.tzinfo is None:
            # 如果没有时区信息，假设是 UTC
            value = pytz.utc.localize(value)
        local_time = value.astimezone(LOCAL_TZ)
        return local_time.strftime('%Y-%m-%d %H:%M:%S')
    except Exception:
        return str(value)

# 初始化数据库
db = Database()

# Flask-Login 设置
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class AdminUser(UserMixin):
    def __init__(self, id):
        self.id = id
    
    def get_id(self):
        return self.id

@login_manager.user_loader
def load_user(user_id):
    if user_id == ADMIN_USERNAME:
        return AdminUser(user_id)
    return None

# ========== 路由 ==========

@app.route('/login', methods=['GET', 'POST'])
def login():
    """登录页面"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            user = AdminUser(username)
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    """退出登录"""
    logout_user()
    return redirect(url_for('login'))

@app.route('/')
@login_required
def dashboard():
    """管理面板首页"""
    # 获取统计数据
    questions = db.get_all_questions()
    question_stats = {
        DIFFICULTY_EASY: len([q for q in questions if q['difficulty'] == DIFFICULTY_EASY]),
        DIFFICULTY_MEDIUM: len([q for q in questions if q['difficulty'] == DIFFICULTY_MEDIUM]),
        DIFFICULTY_HARD: len([q for q in questions if q['difficulty'] == DIFFICULTY_HARD])
    }
    
    code_stats = db.get_all_code_stats()
    
    # 获取今日玩家数量
    today = date.today().isoformat()
    # 这里需要添加查询今日玩家数量的方法
    
    return render_template('dashboard.html', 
                          question_stats=question_stats,
                          code_stats=code_stats,
                          today=today)

# ========== 题库管理 ==========

def get_simplified_question_id(question, question_index_map):
    """将UUID简化为E/M/H + 序号的形式"""
    difficulty_prefix = {
        DIFFICULTY_EASY: 'E',
        DIFFICULTY_MEDIUM: 'M',
        DIFFICULTY_HARD: 'H'
    }
    prefix = difficulty_prefix.get(question['difficulty'], 'X')
    index = question_index_map.get(question['id'], 0)
    return f"{prefix}{index:03d}"

@app.route('/questions')
@login_required
def questions_list():
    """题目列表"""
    difficulty = request.args.get('difficulty', '')
    page = int(request.args.get('page', 1))
    per_page = 20
    
    all_questions = db.get_all_questions()
    
    if difficulty:
        all_questions = [q for q in all_questions if q['difficulty'] == difficulty]
    
    # 为每个题目生成简化ID
    # 按难度分别计数
    difficulty_counters = {DIFFICULTY_EASY: 0, DIFFICULTY_MEDIUM: 0, DIFFICULTY_HARD: 0}
    question_index_map = {}
    
    for q in all_questions:
        difficulty_counters[q['difficulty']] += 1
        question_index_map[q['id']] = difficulty_counters[q['difficulty']]
    
    # 为每个题目添加简化ID
    for q in all_questions:
        q['simplified_id'] = get_simplified_question_id(q, question_index_map)
    
    total = len(all_questions)
    total_pages = (total + per_page - 1) // per_page
    
    start = (page - 1) * per_page
    end = start + per_page
    questions = all_questions[start:end]
    
    return render_template('questions/list.html',
                          questions=questions,
                          page=page,
                          total_pages=total_pages,
                          difficulty=difficulty)

@app.route('/questions/add', methods=['GET', 'POST'])
@login_required
def question_add():
    """添加题目"""
    if request.method == 'POST':
        difficulty = request.form.get('difficulty')
        answer = request.form.get('answer')
        clue = request.form.get('clue')
        
        if not all([difficulty, answer, clue]):
            flash('Please fill in all fields', 'error')
        else:
            question_id = str(uuid.uuid4())
            db.add_question(question_id, difficulty, answer, clue)
            flash('Question added successfully!', 'success')
            return redirect(url_for('questions_list'))
    
    return render_template('questions/add.html')

@app.route('/questions/edit/<question_id>', methods=['GET', 'POST'])
@login_required
def question_edit(question_id):
    """编辑题目"""
    question = db.get_question(question_id)
    
    if not question:
        flash('Question not found', 'error')
        return redirect(url_for('questions_list'))
    
    if request.method == 'POST':
        answer = request.form.get('answer')
        clue = request.form.get('clue')
        is_active = request.form.get('is_active') == 'on'
        
        db.update_question(question_id, answer=answer, clue=clue, is_active=is_active)
        flash('Question updated successfully!', 'success')
        return redirect(url_for('questions_list'))
    
    return render_template('questions/edit.html', question=question)

@app.route('/questions/delete/<question_id>', methods=['POST'])
@login_required
def question_delete(question_id):
    """删除题目"""
    db.delete_question(question_id)
    flash('Question deleted successfully!', 'success')
    return redirect(url_for('questions_list'))

@app.route('/questions/import', methods=['GET', 'POST'])
@login_required
def questions_import():
    """批量导入题目"""
    if request.method == 'POST':
        import_type = request.form.get('import_type')
        
        if import_type == 'csv':
            file = request.files.get('csv_file')
            if not file:
                flash('Please upload a CSV file', 'error')
                return redirect(url_for('questions_import'))
            
            try:
                stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
                csv_reader = csv.DictReader(stream)
                
                imported = 0
                skipped = 0
                
                for row in csv_reader:
                    difficulty = row.get('difficulty')
                    answer = row.get('answer')
                    clue = row.get('clue')
                    
                    if not all([difficulty, answer, clue]):
                        skipped += 1
                        continue
                    
                    question_id = str(uuid.uuid4())
                    try:
                        db.add_question(question_id, difficulty, answer, clue)
                        imported += 1
                    except Exception as e:
                        skipped += 1
                
                flash(f'Imported {imported} questions, skipped {skipped}', 'success')
                return redirect(url_for('questions_list'))
                
            except Exception as e:
                flash(f'Error importing: {str(e)}', 'error')
        
        elif import_type == 'json':
            json_text = request.form.get('json_text')
            if not json_text:
                flash('Please enter JSON data', 'error')
                return redirect(url_for('questions_import'))
            
            try:
                data = json.loads(json_text)
                imported = 0
                skipped = 0
                
                for item in data:
                    difficulty = item.get('difficulty')
                    answer = item.get('answer')
                    clue = item.get('clue')
                    
                    if not all([difficulty, answer, clue]):
                        skipped += 1
                        continue
                    
                    question_id = str(uuid.uuid4())
                    try:
                        db.add_question(question_id, difficulty, answer, clue)
                        imported += 1
                    except Exception as e:
                        skipped += 1
                
                flash(f'Imported {imported} questions, skipped {skipped}', 'success')
                return redirect(url_for('questions_list'))
                
            except json.JSONDecodeError:
                flash('Invalid JSON format', 'error')
    
    return render_template('questions/import.html')

# ========== 奖励内容管理 ==========

@app.route('/rewards')
@login_required
def rewards_list():
    """奖励内容列表"""
    bronze_rewards = db.get_rewards_by_tier(TIER_BRONZE)
    silver_rewards = db.get_rewards_by_tier(TIER_SILVER)
    gold_rewards = db.get_rewards_by_tier(TIER_GOLD)
    
    return render_template('rewards/list.html',
                          bronze_rewards=bronze_rewards,
                          silver_rewards=silver_rewards,
                          gold_rewards=gold_rewards)

@app.route('/rewards/edit/<tier>', methods=['GET', 'POST'])
@login_required
def rewards_edit(tier):
    """编辑奖励内容"""
    if tier not in [TIER_BRONZE, TIER_SILVER, TIER_GOLD]:
        flash('Invalid tier', 'error')
        return redirect(url_for('rewards_list'))
    
    if request.method == 'POST':
        # 解析表单数据
        rewards_list = []
        order = 0
        
        # 获取所有物品名称和数量
        names = request.form.getlist('name_en[]')
        quantities = request.form.getlist('quantity[]')
        icons = request.form.getlist('icon[]')
        
        for i in range(len(names)):
            if names[i].strip():
                rewards_list.append({
                    'id': str(uuid.uuid4()),
                    'name_en': names[i].strip(),
                    'quantity': int(quantities[i]) if i < len(quantities) and quantities[i] else 1,
                    'display_order': order,
                    'icon': icons[i].strip() if i < len(icons) else ''
                })
                order += 1
        
        db.update_rewards(tier, rewards_list)
        flash(f'{tier.upper()} rewards updated successfully!', 'success')
        return redirect(url_for('rewards_list'))
    
    rewards = db.get_rewards_by_tier(tier)
    
    # 如果没有设置，使用默认数据
    if not rewards:
        defaults = {
            TIER_BRONZE: [
                {'id': '1', 'name_en': 'Platinum Coin', 'quantity': 100, 'display_order': 0, 'icon': ''},
                {'id': '2', 'name_en': 'Health Potion', 'quantity': 10, 'display_order': 1, 'icon': ''},
                {'id': '3', 'name_en': 'Teleport Scroll', 'quantity': 5, 'display_order': 2, 'icon': ''}
            ],
            TIER_SILVER: [
                {'id': '1', 'name_en': 'Platinum Coin', 'quantity': 500, 'display_order': 0, 'icon': ''},
                {'id': '2', 'name_en': 'Advanced HP Potion', 'quantity': 20, 'display_order': 1, 'icon': ''},
                {'id': '3', 'name_en': 'Enchant Scroll', 'quantity': 5, 'display_order': 2, 'icon': ''},
                {'id': '4', 'name_en': 'Random Costume Shard', 'quantity': 3, 'display_order': 3, 'icon': ''}
            ],
            TIER_GOLD: [
                {'id': '1', 'name_en': 'Platinum Coin', 'quantity': 2000, 'display_order': 0, 'icon': ''},
                {'id': '2', 'name_en': 'Superior HP Potion', 'quantity': 30, 'display_order': 1, 'icon': ''},
                {'id': '3', 'name_en': 'Blessing Scroll', 'quantity': 10, 'display_order': 2, 'icon': ''},
                {'id': '4', 'name_en': 'Limited Title (7 Days)', 'quantity': 1, 'display_order': 3, 'icon': ''},
                {'id': '5', 'name_en': 'Random Mount Shard', 'quantity': 5, 'display_order': 4, 'icon': ''}
            ]
        }
        rewards = defaults.get(tier, [])
    
    return render_template('rewards/edit.html', tier=tier, rewards=rewards)

# ========== 兑换码管理 ==========

@app.route('/codes')
@login_required
def codes_list():
    """兑换码列表"""
    tier = request.args.get('tier', '')
    status = request.args.get('status', '')
    page = int(request.args.get('page', 1))
    per_page = 50
    
    # 获取统计
    stats = db.get_all_code_stats()
    
    # 获取兑换码记录（支持已使用和未使用）
    codes = db.get_codes_by_tier_and_status(
        tier if tier else None, 
        status if status else None, 
        per_page, 
        (page - 1) * per_page
    )
    
    return render_template('codes/list.html',
                          codes=codes,
                          stats=stats,
                          tier=tier,
                          status=status,
                          page=page)

@app.route('/codes/import', methods=['GET', 'POST'])
@login_required
def codes_import():
    """批量导入兑换码"""
    if request.method == 'POST':
        tier = request.form.get('tier')
        import_type = request.form.get('import_type')
        
        if not tier:
            flash('Please select a tier', 'error')
            return redirect(url_for('codes_import'))
        
        codes = []
        
        if import_type == 'text':
            text = request.form.get('codes_text', '')
            codes = [line.strip() for line in text.split('\n') if line.strip()]
        
        elif import_type == 'csv':
            file = request.files.get('csv_file')
            if file:
                try:
                    stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
                    csv_reader = csv.DictReader(stream)
                    for row in csv_reader:
                        code = row.get('code')
                        if code:
                            codes.append(code.strip())
                except Exception as e:
                    flash(f'Error reading CSV: {str(e)}', 'error')
                    return redirect(url_for('codes_import'))
        
        if not codes:
            flash('No codes to import', 'error')
            return redirect(url_for('codes_import'))
        
        imported = db.import_codes(tier, codes)
        flash(f'Successfully imported {imported} codes for {tier.upper()} tier!', 'success')
        return redirect(url_for('codes_list'))
    
    return render_template('codes/import.html')

@app.route('/codes/export')
@login_required
def codes_export():
    """导出领取记录"""
    tier = request.args.get('tier', '')
    
    # 获取已派发的兑换码
    codes = db.get_claimed_codes(tier if tier else None, 10000, 0)
    
    # 生成 CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Code', 'Tier', 'Claimed By', 'Discord ID', 'Claimed At', 'Challenge Date'])
    
    for code in codes:
        writer.writerow([
            code['code'],
            code['tier'],
            code['claimed_discord_username'],
            code['claimed_discord_id'],
            code['claimed_at'],
            code['challenge_date']
        ])
    
    output.seek(0)
    
    from flask import Response
    return Response(
        output,
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename=claimed_codes_{date.today()}.csv'
        }
    )

@app.route('/codes/delete', methods=['POST'])
@login_required
def codes_delete():
    """批量删除兑换码"""
    codes = request.form.getlist('codes[]')
    
    if not codes:
        flash('No codes selected', 'error')
        return redirect(url_for('codes_list'))
    
    deleted_count = db.delete_codes(codes)
    flash(f'Successfully deleted {deleted_count} code(s)', 'success')
    
    # 保留筛选参数
    tier = request.args.get('tier', '')
    status = request.args.get('status', '')
    return redirect(url_for('codes_list', tier=tier, status=status))

# ========== 每日题目设置 ==========

def add_simplified_ids_to_questions(questions):
    """为题目列表添加简化ID"""
    # 按难度分别计数
    difficulty_counters = {DIFFICULTY_EASY: 0, DIFFICULTY_MEDIUM: 0, DIFFICULTY_HARD: 0}
    
    for q in questions:
        difficulty_counters[q['difficulty']] += 1
        index = difficulty_counters[q['difficulty']]
        
        difficulty_prefix = {'easy': 'E', 'medium': 'M', 'hard': 'H'}
        prefix = difficulty_prefix.get(q['difficulty'], 'X')
        q['simplified_id'] = f"{prefix}{index:03d}"
    
    return questions

@app.route('/daily', methods=['GET', 'POST'])
@login_required
def daily_questions():
    """设置每日题目"""
    today = date.today().isoformat()
    
    # 获取刷新模式设置
    settings = db.get_refresh_settings()
    
    if request.method == 'POST':
        action = request.form.get('action', 'set_questions')
        
        if action == 'set_questions':
            easy_id = request.form.get('easy_question')
            medium_id = request.form.get('medium_question')
            hard_id = request.form.get('hard_question')
            
            if all([easy_id, medium_id, hard_id]):
                db.set_daily_questions(today, easy_id, medium_id, hard_id)
                flash('Daily questions updated successfully!', 'success')
            else:
                flash('Please select all three questions', 'error')
        
        elif action == 'update_mode':
            mode = request.form.get('refresh_mode', 'daily')
            interval = request.form.get('refresh_interval', 60)
            db.update_refresh_mode(mode, int(interval))
            flash(f'Refresh mode updated to: {mode}', 'success')
        
        elif action == 'manual_refresh':
            # 手动刷新题目
            import random
            easy_questions = db.get_questions_by_difficulty(DIFFICULTY_EASY)
            medium_questions = db.get_questions_by_difficulty(DIFFICULTY_MEDIUM)
            hard_questions = db.get_questions_by_difficulty(DIFFICULTY_HARD)
            
            if all([easy_questions, medium_questions, hard_questions]):
                easy_q = random.choice(easy_questions)
                medium_q = random.choice(medium_questions)
                hard_q = random.choice(hard_questions)
                
                db.set_daily_questions(today, easy_q['id'], medium_q['id'], hard_q['id'])
                db.update_last_refresh()
                flash('Questions manually refreshed!', 'success')
            else:
                flash('Not enough questions to refresh', 'error')
    
    # 获取今日题目
    daily = db.get_daily_questions(today)
    
    # 获取各难度的题目列表
    easy_questions = db.get_questions_by_difficulty(DIFFICULTY_EASY)
    medium_questions = db.get_questions_by_difficulty(DIFFICULTY_MEDIUM)
    hard_questions = db.get_questions_by_difficulty(DIFFICULTY_HARD)
    
    # 为题目添加简化ID
    easy_questions = add_simplified_ids_to_questions(easy_questions)
    medium_questions = add_simplified_ids_to_questions(medium_questions)
    hard_questions = add_simplified_ids_to_questions(hard_questions)
    
    return render_template('daily/set.html',
                          daily=daily,
                          easy_questions=easy_questions,
                          medium_questions=medium_questions,
                          hard_questions=hard_questions,
                          today=today,
                          settings=settings)

# ========== API 接口 ==========

@app.route('/api/questions')
@login_required
def api_questions():
    """获取题目列表 API"""
    difficulty = request.args.get('difficulty')
    
    if difficulty:
        questions = db.get_questions_by_difficulty(difficulty)
    else:
        questions = db.get_all_questions()
    
    return jsonify(questions)

@app.route('/api/stats')
@login_required
def api_stats():
    """获取统计数据 API"""
    return jsonify({
        'code_stats': db.get_all_code_stats(),
        'question_count': len(db.get_all_questions())
    })

# ========== 启动 ==========

def run_admin_panel():
    """启动管理面板"""
    print(f"Starting admin panel on http://{ADMIN_PANEL_HOST}:{ADMIN_PANEL_PORT}")
    print(f"Login with username: {ADMIN_USERNAME}")
    app.run(host=ADMIN_PANEL_HOST, port=ADMIN_PANEL_PORT, debug=True)

if __name__ == '__main__':
    run_admin_panel()
