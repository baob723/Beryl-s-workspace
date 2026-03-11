"""
初始化数据脚本
用于导入默认题库到数据库
"""
import uuid
from database import Database
from config import DIFFICULTY_EASY, DIFFICULTY_MEDIUM, DIFFICULTY_HARD

# 默认题库数据
DEFAULT_QUESTIONS = {
    DIFFICULTY_EASY: [
        ("Soldier Ant", "A weak insect found in Promise Island South"),
        ("Baby Spider", "Small arachnid lurking in the forest"),
        ("Gray Rabbit", "A fluffy creature hopping in the woods"),
        ("Goblin", "Green-skinned creature that loves gold"),
        ("Kobold", "Short cave-dwelling humanoid"),
        ("Orc", "Strong green warrior with a club"),
        ("Skeleton", "Undead bone walker from the cemetery"),
        ("Slime", "Jelly-like creature that bounces"),
        ("Wolf", "Forest predator that hunts in packs"),
        ("Crab", "Beach creature that walks sideways"),
        ("Turtle", "Slow creature with a hard shell"),
        ("Lizard Man", "Reptilian humanoid found in swamps"),
        ("Bat", "Flying creature that hangs upside down"),
        ("Boar", "Forest beast with sharp tusks"),
        ("Werewolf", "Human that transforms under moonlight"),
    ],
    DIFFICULTY_MEDIUM: [
        ("Orc Fighter", "Elite warrior among the green-skinned"),
        ("Skeleton Archer", "Undead ranged attacker"),
        ("Shadow Spider", "Venomous arachnid of the deep woods"),
        ("Ogre Brute", "Massive savage creature with a club"),
        ("Swamp Crab", "Large crustacean of the wetlands"),
        ("Ghost", "Translucent spirit of the deceased"),
        ("Zombie", "Slow but resilient undead"),
        ("Medusa", "Snake-haired gorgon that petrifies"),
        ("Minotaur", "Bull-headed guardian of mazes"),
        ("Harpy", "Winged creature with sharp claws"),
        ("Cave Troll", "Massive dweller of underground caverns"),
        ("Dark Elf", "Fallen elf warrior of the shadows"),
        ("Fire Elemental", "Being composed of pure flames"),
        ("Frost Giant", "Massive resident of icy lands"),
        ("Baphomet", "Demonic goat-headed boss"),
    ],
    DIFFICULTY_HARD: [
        ("Death Knight", "Fallen warrior bound by dark magic"),
        ("Shadow Dragon", "Ancient wyrm dwelling in World Tree Forest depths"),
        ("Reaper", "Scythe-wielding harbinger of death"),
        ("Archmage", "Master of forbidden arcane arts"),
        ("Behemoth", "Legendary land-dwelling colossus"),
        ("Vampire Lord", "Noble ruler of the undead"),
        ("Cerberus", "Three-headed guardian of the underworld"),
        ("Storm Elemental", "Spirit that commands lightning"),
        ("Plague Bringer", "Entity that spreads death wherever it goes"),
        ("Frost Wyrm", "Dragon whose breath freezes all"),
        ("Shadow Assassin Master", "Leader of the assassin guild"),
        ("Soul Devourer", "Demon that feeds on living souls"),
        ("World Tree Guardian", "Powerful elf protecting the forest source"),
        ("Death Knight's Flame Sword", "Legendary blade wielded by the fallen knight"),
        ("Karl's Sword", "Named blade of a famous warrior"),
    ]
}

def init_questions():
    """初始化题库"""
    db = Database()
    
    # 检查是否已有题目
    existing = db.get_all_questions()
    if existing:
        print(f"Database already has {len(existing)} questions. Skip initialization.")
        return
    
    print("Initializing default questions...")
    
    count = 0
    for difficulty, questions in DEFAULT_QUESTIONS.items():
        for answer, clue in questions:
            question_id = str(uuid.uuid4())
            db.add_question(question_id, difficulty, answer, clue)
            count += 1
    
    print(f"Successfully imported {count} questions!")
    
    # 设置今日题目
    from datetime import date
    today = date.today().isoformat()
    
    # 随机选择今日题目
    import random
    easy_list = db.get_questions_by_difficulty(DIFFICULTY_EASY)
    medium_list = db.get_questions_by_difficulty(DIFFICULTY_MEDIUM)
    hard_list = db.get_questions_by_difficulty(DIFFICULTY_HARD)
    
    if easy_list and medium_list and hard_list:
        easy_q = random.choice(easy_list)
        medium_q = random.choice(medium_list)
        hard_q = random.choice(hard_list)
        
        db.set_daily_questions(today, easy_q['id'], medium_q['id'], hard_q['id'])
        print(f"Daily questions set for {today}")
    
    db.close()

if __name__ == '__main__':
    init_questions()
