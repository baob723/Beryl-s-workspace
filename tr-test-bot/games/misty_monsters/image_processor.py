"""
Teon R: Misty Monsters — 图片处理核心模块
基于 Shadow Pixel HTML demo 的 Pillow 实现

三档难度：
- Easy:   原图 + 马赛克（像素化）
- Medium: 剪影（主体填黑）+ 马赛克
- Hard:   剪影 + 马赛克 + 1/2画幅遮罩（上下左右随机）
"""

import os
import random
from pathlib import Path
from PIL import Image, ImageFilter, ImageDraw

# ─── 路径 ───
MONSTER_DIR = Path(os.environ.get(
    "MISTY_MONSTERS_DIR",
    "/home/lk123/Beryl-s-workspace/teonr-misty-monsters/monsters"
))
MONSTER_DIR.mkdir(parents=True, exist_ok=True)

# 内置背景生成在渲染时动态创建
# 支持的文件格式
VALID_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


# ═══════════════════════════════════════════════
# 图片处理函数
# ═══════════════════════════════════════════════

def apply_mosaic(img: Image.Image, pixel_size: int = 12) -> Image.Image:
    """
    马赛克（像素化）效果。
    将图像分割为 pixel_size × pixel_size 的块，每块取中心像素颜色填充。
    """
    if pixel_size < 2:
        return img.copy()

    img = img.convert("RGBA")
    w, h = img.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    for y in range(0, h, pixel_size):
        for x in range(0, w, pixel_size):
            bx = min(x + pixel_size // 2, w - 1)
            by = min(y + pixel_size // 2, h - 1)
            color = img.getpixel((bx, by))
            block_w = min(pixel_size, w - x)
            block_h = min(pixel_size, h - y)
            for dy in range(block_h):
                for dx in range(block_w):
                    out.putpixel((x + dx, y + dy), color)

    return out


def create_silhouette(img: Image.Image) -> Image.Image:
    """
    剪影效果：将非透明像素全部替换为纯黑色（保留原始透明度）。
    """
    img = img.convert("RGBA")
    w, h = img.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    for y in range(h):
        for x in range(w):
            r, g, b, a = img.getpixel((x, y))
            if a > 10:  # 有像素的区域
                out.putpixel((x, y), (0, 0, 0, a))

    return out


def apply_half_mask(
    img: Image.Image,
    direction: str = "left",
    opacity: float = 0.85
) -> Image.Image:
    """
    1/2画幅遮罩覆盖。
    direction: left / right / top / bottom
    opacity: 0.0 ~ 1.0
    """
    img = img.copy().convert("RGBA")
    w, h = img.size

    # 计算遮罩区域
    if direction == "left":
        rx, ry, rw, rh = 0, 0, w // 2, h
    elif direction == "right":
        rx, ry, rw, rh = w // 2, 0, w - w // 2, h
    elif direction == "top":
        rx, ry, rw, rh = 0, 0, w, h // 2
    elif direction == "bottom":
        rx, ry, rw, rh = 0, h // 2, w, h - h // 2
    else:
        return img

    alpha = int(255 * max(0.0, min(1.0, opacity)))
    overlay = Image.new("RGBA", (rw, rh), (0, 0, 0, alpha))
    img.paste(overlay, (rx, ry), overlay)

    return img


# ═══════════════════════════════════════════════
# 背景生成
# ═══════════════════════════════════════════════

def _generate_forest_bg(w: int, h: int) -> Image.Image:
    """Forest — 明亮色调，无黑色区域"""
    bg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(bg)

    # 天空渐变：浅蓝到淡青
    for y in range(int(h * 0.45)):
        r = int(160 + 30 * y / (h * 0.45))
        g = int(190 + 20 * y / (h * 0.45))
        b = int(210 - 10 * y / (h * 0.45))
        draw.rectangle([0, y, w, y], fill=(int(r), int(g), int(b)))

    # 远树：柔和的亮绿色（最低亮度 110）
    for i in range(10):
        x = int((i / 10) * w + (random.random() - 0.5) * 80)
        tree_h = int(25 + random.random() * 40)
        tree_w = int(40 + random.random() * 60)
        base_g = 130 + random.randint(0, 40)
        draw.polygon([
            (x, int(h * 0.35)),
            (x - tree_w // 2, int(h * 0.35) - tree_h),
            (x + tree_w // 2, int(h * 0.35) - tree_h),
        ], fill=(int(base_g * 0.7), base_g, int(base_g * 0.5)))

    # 远山：淡紫色
    for i in range(5):
        x = int((i / 5) * w - 5)
        hill_h = int(15 + random.random() * 25)
        hill_w = int(100 + random.random() * 100)
        rv = 150 + random.randint(0, 30)
        draw.pieslice([x - hill_w // 2, int(h * 0.42) - hill_h, x + hill_w // 2, int(h * 0.42)],
                      180, 0, fill=(rv, rv - 15, rv + 15))

    # 草地：明亮的黄绿色（最低亮度 90）
    ground_top = int(h * 0.47)
    for y in range(ground_top, h):
        ratio = (y - ground_top) / (h - ground_top)
        r = int(135 - 25 * ratio)
        g = int(170 - 30 * ratio)
        b = int(95 - 15 * ratio)
        draw.rectangle([0, y, w, y], fill=(int(r), int(g), int(b)))

    # 草叶纹理（亮绿色）
    for _ in range(50):
        gx = int(random.random() * w)
        gy = ground_top + int(random.random() * (h - ground_top))
        gh = int(3 + random.random() * 8)
        gc = random.choice(["#6aaa5a", "#7aba6a", "#8aca7a", "#9ada8a"])
        gc_rgb = tuple(int(gc[i:i+2], 16) for i in (1, 3, 5))
        draw.arc([gx - 2, gy - gh, gx + 2, gy], 180, 0, fill=gc_rgb, width=2)

    return bg.convert("RGBA")


def _generate_desert_bg(w: int, h: int) -> Image.Image:
    """Desert — 明亮的沙黄色，无黑色"""
    bg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(bg)

    # 天空：淡橙到淡黄
    for y in range(int(h * 0.4)):
        ratio = y / (h * 0.4)
        r = int(245 - 15 * ratio)
        g = int(195 + 35 * ratio)
        b = int(130 + 50 * ratio)
        draw.rectangle([0, y, w, y], fill=(int(r), int(g), int(b)))

    # 太阳
    sun_x, sun_y = int(w * 0.7), int(h * 0.10)
    for radius in range(50, 5, -1):
        alpha = max(0, 180 - int(180 * (50 - radius) / 45))
        draw.ellipse([sun_x - radius, sun_y - radius, sun_x + radius, sun_y + radius],
                     fill=(255, 245, 210, alpha))
    draw.ellipse([sun_x - 15, sun_y - 15, sun_x + 15, sun_y + 15],
                 fill=(255, 240, 200))

    # 远沙丘：淡橙黄色（最低 140）
    for i in range(6):
        x = int((i / 6) * w - 15)
        dune_h = int(25 + random.random() * 30)
        dune_w = int(80 + random.random() * 80)
        br = 170 + random.randint(0, 40)
        draw.pieslice([x - dune_w // 2, int(h * 0.4) - dune_h, x + dune_w // 2, int(h * 0.4)],
                      180, 0, fill=(br, br - 10, br - 30))

    # 沙地：明亮的沙色
    floor_top = int(h * 0.38)
    for y in range(floor_top, h):
        ratio = (y - floor_top) / (h - floor_top)
        r = int(220 - 30 * ratio)
        g = int(190 - 35 * ratio)
        b = int(150 - 30 * ratio)
        draw.rectangle([0, y, w, y], fill=(int(r), int(g), int(b)))

    # 沙地纹理点
    for _ in range(80):
        x = int(random.random() * w)
        y = floor_top + int(random.random() * (h - floor_top))
        br = 160 + random.randint(0, 40)
        size = 1 + random.random() * 1.5
        draw.ellipse([x - size, y - size, x + size, y + size], fill=(br, br - 10, br - 20))

    return bg.convert("RGBA")


def _generate_canyon_bg(w: int, h: int) -> Image.Image:
    """Canyon — 明亮的红棕色调，无黑色"""
    bg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(bg)

    # 天空：淡蓝到浅黄
    for y in range(int(h * 0.45)):
        ratio = y / (h * 0.45)
        r = int(150 + 60 * ratio)
        g = int(180 + 30 * ratio)
        b = int(210 - 20 * ratio)
        draw.rectangle([0, y, w, y], fill=(int(r), int(g), int(b)))

    # 远山台地：红棕色（最低亮度 120）
    for i in range(5):
        x = int((i / 5) * w + (random.random() - 0.5) * 50)
        mesa_w = int(60 + random.random() * 80)
        mesa_h = int(40 + random.random() * 50)
        top = int(h * 0.35 - random.random() * 30)
        br = 140 + random.randint(0, 35)
        draw.rectangle([int(x - mesa_w / 2), int(top + mesa_h * 0.25),
                        int(x + mesa_w / 2), int(top + mesa_h)],
                       fill=(br + 10, br - 15, br - 35))
        draw.polygon([
            (int(x - mesa_w / 2 - 6), int(top + mesa_h * 0.25)),
            (int(x - mesa_w / 2), top),
            (int(x + mesa_w / 2), top),
            (int(x + mesa_w / 2 + 6), int(top + mesa_h * 0.25)),
        ], fill=(br + 35, br - 5, br - 25))

    # 地面：暖棕色
    floor_y = int(h * 0.5)
    for y in range(floor_y, h):
        ratio = (y - floor_y) / (h - floor_y)
        r = int(200 - 30 * ratio)
        g = int(165 - 25 * ratio)
        b = int(130 - 25 * ratio)
        draw.rectangle([0, y, w, y], fill=(int(r), int(g), int(b)))

    # 仙人掌/沙漠植物：亮绿色点缀
    for _ in range(6):
        x = int(random.random() * w)
        y = floor_y + 10 + int(random.random() * (h - floor_y - 20))
        plant_h = 15 + random.random() * 25
        gc = (60 + random.randint(0, 20), 100 + random.randint(0, 20), 40 + random.randint(0, 15))
        draw.line([x, y, x, y - plant_h], fill=gc, width=3 + int(random.random() * 3))
        if random.random() > 0.4:
            arm_dir = 1 if random.random() > 0.5 else -1
            arm_y = y - plant_h * 0.4
            arm_len = 6 + random.random() * 8
            draw.line([x, arm_y, x + arm_dir * arm_len, arm_y], fill=gc, width=2)

    return bg.convert("RGBA")

_BUILTIN_BG_GENERATORS = [
    ("forest", _generate_forest_bg),
    ("desert", _generate_desert_bg),
    ("canyon", _generate_canyon_bg),
]


def get_available_backgrounds() -> list[dict]:
    """返回可选背景列表"""
    result = [
        {"id": name, "label": label}
        for name, label in [
            ("forest", "🌲 森林林间"),
            ("desert", "🏜️ 荒漠沙丘"),
            ("canyon", "⛰️ 峡谷台地"),
        ]
    ]
    # 检测是否有自定义背景
    custom_path = MONSTER_DIR.parent / "backgrounds" / "custom_bg.png"
    if custom_path.exists():
        result.append({"id": "custom", "label": "📷 自定义背景"})
    return result


def generate_background(bg_id: str, width: int, height: int) -> Image.Image:
    """根据 ID 生成指定尺寸的背景，支持自定义"""
    for name, generator in _BUILTIN_BG_GENERATORS:
        if name == bg_id:
            return generator(width, height)
    # 自定义背景
    custom_path = MONSTER_DIR.parent / "backgrounds" / "custom_bg.png"
    if custom_path.exists():
        try:
            bg = Image.open(custom_path).convert("RGBA")
            bg = bg.resize((width, height), Image.LANCZOS)
            return bg
        except Exception:
            pass
    return _generate_forest_bg(width, height)


# ═══════════════════════════════════════════════
# 三档难度渲染
# ═══════════════════════════════════════════════

def render_easy(
    foreground: Image.Image,
    background_bg: Image.Image,
    mosaic_size: int = 12,
) -> Image.Image:
    """Easy: 背景上叠原图 + 马赛克"""
    fg = foreground.convert("RGBA")
    bg = background_bg.convert("RGBA")
    # 将前景缩放到背景大小
    fg = fg.resize(bg.size, Image.LANCZOS)

    # 合成
    composite = Image.alpha_composite(bg, fg)
    # 马赛克
    result = apply_mosaic(composite, mosaic_size)
    return result


def render_medium(
    foreground: Image.Image,
    background_bg: Image.Image,
    mosaic_size: int = 12,
) -> Image.Image:
    """Medium: 背景上叠剪影 + 马赛克"""
    fg = foreground.convert("RGBA")
    bg = background_bg.convert("RGBA")
    fg = fg.resize(bg.size, Image.LANCZOS)

    silhouette = create_silhouette(fg)
    composite = Image.alpha_composite(bg, silhouette)
    result = apply_mosaic(composite, mosaic_size)
    return result


def render_hard(
    foreground: Image.Image,
    background_bg: Image.Image,
    mosaic_size: int = 12,
    mask_direction: str = "left",
    mask_opacity: float = 0.85,
) -> Image.Image:
    """Hard: 背景上叠剪影 + 马赛克 + 半幅遮罩"""
    fg = foreground.convert("RGBA")
    bg = background_bg.convert("RGBA")
    fg = fg.resize(bg.size, Image.LANCZOS)

    silhouette = create_silhouette(fg)
    composite = Image.alpha_composite(bg, silhouette)
    mosaic_img = apply_mosaic(composite, mosaic_size)
    result = apply_half_mask(mosaic_img, mask_direction, mask_opacity)
    return result


# ═══════════════════════════════════════════════
# 怪物图片管理
# ═══════════════════════════════════════════════

def get_all_monsters() -> list[dict]:
    """扫描目录，返回所有可用怪物信息"""
    monsters = []
    if not MONSTER_DIR.exists():
        return monsters

    for f in sorted(MONSTER_DIR.iterdir()):
        if f.suffix.lower() in VALID_EXTENSIONS:
            monsters.append({
                "filename": f.name,
                "name": f.stem,  # 文件名不含扩展名 = 答案
                "path": str(f),
            })
    return monsters


def get_monster_count() -> int:
    """返回怪物图库数量"""
    return len(get_all_monsters())


def load_monster_image(filename: str) -> Image.Image | None:
    """加载指定怪物图片"""
    path = MONSTER_DIR / filename
    if not path.exists():
        return None
    try:
        return Image.open(path).convert("RGBA")
    except Exception:
        return None


def pick_daily_images(count: int = 3) -> list[str]:
    """
    从图库中随机抽选 count 张不重复的图片文件名。
    返回文件名列表。
    若图库不足 count 张，允许重复。
    """
    monsters = get_all_monsters()
    if not monsters:
        return []

    filenames = [m["filename"] for m in monsters]

    if len(filenames) <= count:
        return random.sample(filenames, len(filenames))

    return random.sample(filenames, count)


def validate_images_available() -> bool:
    """检查是否有可用的怪物图片"""
    return get_monster_count() >= 3


# ═══════════════════════════════════════════════
# 遮罩方向工具
# ═══════════════════════════════════════════════

MASK_DIRECTIONS = ["left", "right", "top", "bottom"]

# 可互换的同轴方向对
MASK_SWAP_PAIRS = {
    "left": "right",
    "right": "left",
    "top": "bottom",
    "bottom": "top",
}


def get_opposite_direction(direction: str) -> str | None:
    """返回同轴的另一方向"""
    return MASK_SWAP_PAIRS.get(direction)


def random_direction() -> str:
    """随机选择遮罩方向"""
    return random.choice(MASK_DIRECTIONS)
