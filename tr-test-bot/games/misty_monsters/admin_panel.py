"""Teon R: Misty Monsters — 管理后台 (Flask)
运行: BOT_ENV=local python3 -m games.misty_monsters.admin_panel
"""

import os, io, base64
from pathlib import Path
from flask import Flask, request, redirect, url_for, flash, get_flashed_messages
from .database import MistyDatabase
from .image_processor import (
    MONSTER_DIR, get_all_monsters, load_monster_image,
    generate_background, render_easy, render_medium, render_hard,
    get_monster_count, get_available_backgrounds,
)

app = Flask(__name__)
app.secret_key = os.urandom(16).hex()
db = MistyDatabase()
PORT = 5011 if os.getenv("BOT_ENV") == "local" else 5010


def render_page(title, content, page=""):
    nav = [
        ("⚙️ 配置与预览", "/", "config"),
        ("🖼️ 图片管理", "/monsters", "monsters"),
        ("🎁 奖池管理", "/prizes", "prizes"),
        ("🔑 兑换码", "/codes", "codes"),
        ("🏆 排行榜", "/leaderboard", "leaderboard"),
        ("💬 嘲讽管理", "/taunts", "taunts"),
        ("🧪 测试工具", "/test_tools", "test_tools"),
    ]
    nav_html = "".join(
        f'<a href="{url}"{" class=active" if page==key else ""}>{label}</a>'
        for label, url, key in nav
    )
    msgs = ""
    for cat, msg in get_flashed_messages(with_categories=True):
        msgs += f'<div class="msg msg-{"g" if cat=="success" else "r"}">{msg}</div>'

    return f"""<!DOCTYPE html><html lang=zh-CN>
<head><meta charset=UTF-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Teon R: Misty Monsters - Admin</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:'Segoe UI',system-ui,sans-serif;background:#0d0d12;color:#d4d4dc}}
.header{{background:#16161e;border-bottom:1px solid #2a2a36;padding:16px 24px}}
.header h1{{font-size:20px;color:#e8d5b7;display:flex;align-items:center;gap:8px}}
.header h1 small{{font-size:12px;color:#6b6b7a}}
.nav{{display:flex;background:#1a1a26;border-bottom:1px solid #2a2a36}}
.nav a{{padding:10px 20px;text-decoration:none;color:#8a8a9a;font-size:13px;border-bottom:2px solid transparent;transition:all .15s}}
.nav a:hover,.nav a.active{{color:#e8d5b7}}
.nav a.active{{border-bottom-color:#c8a87c}}
.content{{padding:24px;max-width:1400px;margin:0 auto}}
.card{{background:#16161e;border:1px solid #2a2a36;border-radius:10px;padding:20px;margin-bottom:16px}}
.card h2{{font-size:16px;color:#e8d5b7;margin-bottom:12px}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
th,td{{padding:8px 12px;text-align:left;border-bottom:1px solid #2a2a36}}
th{{color:#8a8a9a;font-weight:600;text-transform:uppercase;font-size:11px;letter-spacing:1px}}
td{{color:#d4d4dc}}
.btn{{display:inline-block;padding:6px 14px;border-radius:6px;border:none;font-size:12px;cursor:pointer;text-decoration:none;transition:opacity .15s}}
.btn:hover{{opacity:.85}}
.btn-p{{background:#2a4a2e;color:#6abe8a}}
.btn-d{{background:#4a1a1a;color:#e06060}}
.btn-w{{background:#4a2e1a;color:#d4a85c}}
.btn-s{{background:#2a2a36;color:#a0a0b0}}
.btn-sm{{padding:4px 10px;font-size:11px}}
.flex{{display:flex;gap:8px;align-items:center;flex-wrap:wrap}}
.grid3{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}
.pbox{{background:#111118;border:1px solid #2a2a36;border-radius:8px;overflow:hidden}}
.pbox .pl{{padding:6px 10px;font-size:11px;font-weight:600;background:#1a1a26;border-bottom:1px solid #2a2a36;text-transform:uppercase}}
.pbox img{{width:100%;display:block}}
.msg{{padding:10px 16px;border-radius:6px;margin-bottom:12px;font-size:13px}}
.msg-g{{background:#1a3a2a;color:#6abe8a;border:1px solid #2a4a3a}}
.msg-r{{background:#3a1a1a;color:#e06060;border:1px solid #4a2a2a}}
input,select,textarea{{background:#1a1a26;border:1px solid #2a2a36;border-radius:6px;padding:8px 12px;color:#d4d4dc;font-size:13px;width:100%;box-sizing:border-box}}
input:focus,select:focus{{outline:none;border-color:#c8a87c}}
label{{display:block;font-size:12px;color:#8a8a9a;margin-bottom:4px}}
.fr2{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:12px}}
.bdg{{display:inline-block;padding:2px 8px;border-radius:4px;font-size:10px;font-weight:600}}
.bdg-u{{background:#3a1a1a;color:#e06060}}
.bdg-n{{background:#1a3a2a;color:#6abe8a}}
.mt2{{margin-top:12px}}.mb2{{margin-bottom:12px}}
@media(max-width:800px){{.grid3{{grid-template-columns:1fr}}.fr2{{grid-template-columns:1fr}}}}
</style></head><body>
<div class=header><h1>🌫️ Teon R: Misty Monsters</h1><small>管理后台</small></div>
<div class=nav>{nav_html}</div>
<div class=content>{msgs}{content}</div></body></html>"""


def img_b64(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


# ═════════════════════════════════════════════════
# ⚙️ 配置与预览（合并：选图片→调参数→看三档效果→保存）
# ═════════════════════════════════════════════════

@app.route("/")
def config_page():
    from .game_logic import GAME_CONFIG
    cfg = GAME_CONFIG
    bgs = get_available_backgrounds()
    bg_opts = "".join(f'<option value="{b["id"]}"{" selected" if cfg["background_id"]==b["id"] else ""}>{b["label"]}</option>' for b in bgs)

    # 图片选择下拉
    monsters = get_all_monsters()
    monster_opts = '<option value="">选择一张图片预览</option>'
    for m in monsters:
        sel = ' selected' if m["filename"] == request.args.get("img", "") else ""
        monster_opts += f'<option value="{m["filename"]}"{sel}>{m["name"]}</option>'

    # 预览区域
    preview_html = ""
    sel_file = request.args.get("img", "")
    mask_dir = request.args.get("mask_dir", "left")
    if sel_file:
        fg = load_monster_image(sel_file)
        if fg:
            bg = generate_background(cfg["background_id"], fg.width, fg.height)
            ms, mo = cfg["mosaic_size"], cfg["mask_opacity"]
            e = img_b64(render_easy(fg, bg, ms))
            m = img_b64(render_medium(fg, bg, ms))
            h = img_b64(render_hard(fg, bg, ms, mask_dir, mo))
            answer = Path(sel_file).stem
            preview_html = f"""
            <div class=grid3 style=margin-top:12px>
              <div class=pbox><div class=pl style=color:#6abe8a>🔮 Easy (马赛克)</div><img src=data:image/png;base64,{e}></div>
              <div class=pbox><div class=pl style=color:#d4a85c>🌑 Medium (剪影+马赛克)</div><img src=data:image/png;base64,{m}></div>
              <div class=pbox><div class=pl style=color:#e06060>💀 Hard ({mask_dir}遮罩)</div><img src=data:image/png;base64,{h}></div>
            </div>
            <p style=text-align:center;color:#8a8a9a;font-size:13px;margin-top:8px>答案: <code>{answer}</code> | 当前配置: 马赛克 {ms}px · 遮罩透明度 {mo*100:.0f}% · 背景: {cfg['background_id']} · 方向: {mask_dir}</p>"""

    content = f"""
    <div class=card>
      <h2>⚙️ 配置参数 & 图片预览</h2>
      <p style=font-size:13px;color:#8a8a9a;margin-bottom:12px>选择图片 → 调整参数 → 预览三档效果 → 保存配置</p>
      <form method=GET action=/ class=fr2>
        <div><label>选择预览图片</label><select name=img onchange="this.form.submit()">{monster_opts}</select></div>
      </form>
      <form method=POST action=/save_config>
        <input type=hidden name=preview_img value="{sel_file}">
        <div class=fr2>
          <div><label>马赛克大小 (px) — 越大越模糊</label><input type=range name=mosaic_size min=4 max=48 value={cfg["mosaic_size"]} oninput="this.nextElementSibling.textContent=this.value+'px'"><span style=color:#e8d5b7;font-size:13px;margin-left:8px>{cfg["mosaic_size"]}px</span></div>
          <div><label>遮罩透明度 (%)</label><input type=range name=mask_opacity min=30 max=100 value={cfg["mask_opacity"]*100:.0f} oninput="this.nextElementSibling.textContent=this.value+'%'"><span style=color:#e8d5b7;font-size:13px;margin-left:8px>{cfg["mask_opacity"]*100:.0f}%</span></div>
        </div>
        <div class=fr2>
          <div><label>默认背景</label><select name=background_id onchange="this.form.submit()">{bg_opts}</select></div>
          <div><label>答错触发嘲讽次数</label><input type=number name=wrong_attempts_before_taunt value={cfg["wrong_attempts_before_taunt"]} min=1 max=10></div>
        </div>
        <div class=fr2>
          <div><label>自定义背景图片</label>
            <div style=font-size:12px;color:#6b6b7a>上传后会替代当前默认背景</div>
            <input type=file name=custom_bg accept="image/*" onchange="this.form.action='/upload_bg';this.form.submit()">
          </div><div></div>
        </div>
        <div><label>Hard 遮罩方向</label>
          <div class=flex style=margin-top:4px>
            <a href="/?img={sel_file}&mask_dir=left" style="display:flex;align-items:center;gap:4px;text-decoration:none;padding:6px 12px;border:1px solid #2a2a36;border-radius:6px;color:#d4d4dc;font-size:13px;{"background:#2a2a36;border-color:#c8a87c;font-weight:bold" if mask_dir=="left" else ""}">← 左</a>
            <a href="/?img={sel_file}&mask_dir=right" style="display:flex;align-items:center;gap:4px;text-decoration:none;padding:6px 12px;border:1px solid #2a2a36;border-radius:6px;color:#d4d4dc;font-size:13px;{"background:#2a2a36;border-color:#c8a87c;font-weight:bold" if mask_dir=="right" else ""}">→ 右</a>
            <a href="/?img={sel_file}&mask_dir=top" style="display:flex;align-items:center;gap:4px;text-decoration:none;padding:6px 12px;border:1px solid #2a2a36;border-radius:6px;color:#d4d4dc;font-size:13px;{"background:#2a2a36;border-color:#c8a87c;font-weight:bold" if mask_dir=="top" else ""}">↑ 上</a>
            <a href="/?img={sel_file}&mask_dir=bottom" style="display:flex;align-items:center;gap:4px;text-decoration:none;padding:6px 12px;border:1px solid #2a2a36;border-radius:6px;color:#d4d4dc;font-size:13px;{"background:#2a2a36;border-color:#c8a87c;font-weight:bold" if mask_dir=="bottom" else ""}">↓ 下</a>
          </div>
        </div>
        <div class=flex style=margin-top:12px><button class="btn btn-p">💾 保存配置</button></div>
      </form>
      {preview_html}
        </div>"""
    return render_page("配置", content, "config")


@app.route("/upload_bg", methods=["POST"])
def upload_bg():
    """上传自定义背景图片"""
    file = request.files.get("custom_bg")
    if file and file.filename:
        from .image_processor import MONSTER_DIR
        bg_dir = MONSTER_DIR.parent / "backgrounds"
        bg_dir.mkdir(exist_ok=True)
        file.save(str(bg_dir / "custom_bg.png"))
        flash("自定义背景已上传！在配置中选择 'custom' 即可使用", "success")
    return redirect(url_for("config_page"))

@app.route("/save_config", methods=["POST"])
def save_config():
    from .game_logic import GAME_CONFIG, save_config_to_file
    try:
        GAME_CONFIG["mosaic_size"] = int(request.form.get("mosaic_size", 12))
        GAME_CONFIG["mask_opacity"] = float(request.form.get("mask_opacity", 85)) / 100
        GAME_CONFIG["background_id"] = request.form.get("background_id", "forest")
        GAME_CONFIG["wrong_attempts_before_taunt"] = int(request.form.get("wrong_attempts_before_taunt", 3))
        save_config_to_file()
        flash("配置已保存 ✓", "success")
    except Exception as e:
        flash(f"保存失败: {e}", "error")
    prev = request.form.get("preview_img", "")
    return redirect(url_for("config_page", img=prev))


# ═════════════════════════════════════════════════
# 🖼️ 图片管理（上传即用，自动注册，无需额外操作）
# ═════════════════════════════════════════════════

@app.route("/monsters")
def monsters_list():
    fs = get_all_monsters()
    fs_rows = ""
    for m in fs:
        answer = m["name"]
        # 自动注册到数据库（无需手动点注册）
        db.add_monster_image(m["filename"], answer)
        fs_rows += f"""
        <tr>
          <td><img src="/monster_thumb?f={m["filename"]}" style=width:60px;height:60px;object-fit:cover;border-radius:4px></td>
          <td>{m["filename"]}</td>
          <td><code>{answer}</code></td>
          <td>
            <a href="/?img={m["filename"]}" class="btn btn-s btn-sm">🔍 预览效果</a>
            <form method=POST action=/monsters/delete_file style=display:inline onsubmit="return confirm('确定删除 {m["filename"]}？图片文件和数据库记录都将被移除。')">
              <input type=hidden name=filename value="{m["filename"]}">
              <button class="btn btn-d btn-sm">🗑️ 删除</button>
            </form>
          </td>
        </tr>"""
    if not fs_rows:
        fs_rows = '<tr><td colspan=4 style=color:#8a8a9a;padding:20px;text-align:center>暂无图片，请上传</td></tr>'

    content = f"""
    <div class=card>
      <h2>📤 上传图片</h2>
      <p style=font-size:13px;color:#8a8a9a;margin-bottom:12px>文件名即为答案（Dragon.png → 答案 Dragon）。上传后自动可用，无需额外注册步骤。</p>
      <form method=POST action=/monsters/upload enctype=multipart/form-data class=flex>
        <input type=file name=images multiple accept="image/png,image/jpeg,image.webp" required style=flex:1>
        <button class="btn btn-p">📤 上传</button>
      </form>
    </div>
    <div class=card>
      <h2>📁 已上传的图片 ({len(fs)} 张)</h2>
      <div style=margin-bottom:8px;display:flex;gap:8px;align-items:center>
        <button class="btn btn-p btn-sm" onclick="batchAction('export_excel')">📥 导出选中为Excel</button>
        <button class="btn btn-d btn-sm" onclick="batchAction('delete')">🗑️ 删除选中</button>
        <span style=font-size:12px;color:#8a8a9a>（筛选结果导出全部请勾选「全选」）</span>
      </div>
      <table><tr><th>缩略图</th><th>文件名</th><th>答案</th><th>操作</th></tr>{fs_rows}</table>
    </div>"""
    return render_page("图片", content, "monsters")


@app.route("/monsters/delete_file", methods=["POST"])
def delete_monster_file():
    fn = request.form.get("filename", "")
    if not fn:
        flash("参数错误", "error")
        return redirect(url_for("monsters_list"))
    # 删除文件
    file_path = MONSTER_DIR / fn
    if file_path.exists():
        file_path.unlink()
    # 删除数据库记录
    for m in db.get_all_monster_images():
        if m["filename"] == fn:
            db.remove_monster_image(m["id"])
            break
    flash(f"已删除 {fn}", "success")
    return redirect(url_for("monsters_list"))


@app.route("/monster_thumb")
def monster_thumb():
    fn = request.args.get("f", "")
    img = load_monster_image(fn)
    if img:
        buf = io.BytesIO()
        img.thumbnail((120, 120))
        img.save(buf, format="PNG")
        buf.seek(0)
        from flask import Response
        return Response(buf.getvalue(), mimetype="image/png")
    return "", 404


@app.route("/monsters/upload", methods=["POST"])
def upload():
    files = request.files.getlist("images")
    saved = 0
    for f in files:
        if f.filename and Path(f.filename).suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
            f.save(str(MONSTER_DIR / f.filename))
            # 自动注册
            db.add_monster_image(f.filename, Path(f.filename).stem)
            saved += 1
    flash(f"成功上传 {saved} 张图片，已自动注册到游戏 ✓", "success")
    return redirect(url_for("monsters_list"))


# ═════════════════════════════════════════════════
# 🎁 奖池管理
# ═════════════════════════════════════════════════

@app.route("/prizes")
def prizes_list():
    prizes = db.get_all_prizes()
    tp = db.get_total_probability()
    warning = "" if abs(tp - 1.0) < 0.01 else f'<span style=color:#e06060>⚠️ 总概率 {tp*100:.1f}%，需 100% 才能保存上架的奖品</span>'

    rows = ""
    for p in prizes:
        state = f'<span class="bdg bdg-n">✅ 上架</span>' if p["is_active"] else f'<span class="bdg bdg-u">⛔ 下架</span>'
        # 查剩余未用码
        rem = db.cursor.execute(
            "SELECT COUNT(*) as cnt FROM lottery_codes WHERE prize_id=? AND status='unused'",
            (p["id"],)
        ).fetchone()["cnt"]
        qty = str(rem)
        rows += f"""
        <tr>
          <td>{p["display_order"]}</td>
          <td><strong>{p["name"]}</strong></td>
          <td>{qty}</td>
          <td>{p["used_quantity"]}</td>
          <td>{p["probability"]*100:.0f}%</td>
          <td>{state}</td>
          <td class=flex>
            <form method=POST action=/prizes/toggle style=display:inline>
              <input type=hidden name=id value={p["id"]}>
              <button class="btn btn-sm {'btn-w' if p['is_active'] else 'btn-p'}">{'下架' if p['is_active'] else '上架'}</button>
            </form>
            <form method=POST action=/prizes/edit_form style=display:inline>
              <input type=hidden name=id value={p["id"]}>
              <button class="btn btn-s btn-sm">✏️</button>
            </form>
            <form method=POST action=/prizes/delete style=display:inline onsubmit="return confirm('确定删除？')">
              <input type=hidden name=id value={p["id"]}>
              <button class="btn btn-d btn-sm">🗑️</button>
            </form>
          </td>
        </tr>"""

    content = f"""
    <div class=card>
      <h2>➕ 添加奖品</h2>
      <p style=font-size:13px;color:#8a8a9a;margin-bottom:12px>当前活跃奖品总概率: <strong>{tp*100:.1f}%</strong> {warning}</p>
      <form method=POST action=/prizes/add class=flex style=flex-wrap:wrap>
        <input type=text name=name placeholder=奖品名称 required style=flex:2;min-width:150px>
        <input type=number name=quantity placeholder="数量 (0=无限)" min=0 style=flex:1;min-width:80px>
        <input type=number name=probability placeholder="概率 (0.0~1.0)" step=0.01 min=0 max=1 required style=flex:1;min-width:80px>
        <input type=number name=display_order placeholder=排序 value=0 style=width:60px>
        <button class="btn btn-p">➕ 添加</button>
      </form>
    </div>
    <div class=card><h2>🎁 奖品列表</h2><div style=margin-bottom:8px;display:flex;gap:8px;align-items:center>
        <button class="btn btn-p btn-sm" onclick="batchAction('export_excel')">📥 导出选中为Excel</button>
        <button class="btn btn-d btn-sm" onclick="batchAction('delete')">🗑️ 删除选中</button>
        <span style=font-size:12px;color:#8a8a9a>（筛选结果导出全部请勾选「全选」）</span>
      </div>
      <table><tr><th>排序</th><th>名称</th><th>剩余码数</th><th>已使用</th><th>概率</th><th>状态</th><th>操作</th></tr>{rows}</table></div>"""
    return render_page("奖池", content, "prizes")


@app.route("/prizes/add", methods=["POST"])
def prize_add():
    name = request.form.get("name", "")
    qty_str = request.form.get("quantity", "0").strip()
    qty = int(qty_str) if qty_str else 0
    prob = float(request.form.get("probability", 0))
    order = int(request.form.get("display_order", 0))
    if not name:
        flash("请输入奖品名称", "error")
    elif prob <= 0 or prob > 1:
        flash("概率必须在 0.01 ~ 1.0 之间", "error")
    else:
        db.add_lottery_prize(name, qty, prob, display_order=order)
        flash(f"已添加: {name}", "success")
    return redirect(url_for("prizes_list"))


@app.route("/prizes/toggle", methods=["POST"])
def prize_toggle():
    pid = int(request.form.get("id", 0))
    p = next((x for x in db.get_all_prizes() if x["id"] == pid), None)
    if not p:
        return redirect(url_for("prizes_list"))
    new_active = 0 if p["is_active"] else 1
    if new_active == 1:
        total = db.get_total_probability() + p["probability"]
        if total > 1.01:
            flash(f"❌ 上架后总概率为 {total*100:.1f}%，超出 100%", "error")
            return redirect(url_for("prizes_list"))
    db.toggle_prize_active(pid, new_active)
    flash("已更新", "success")
    return redirect(url_for("prizes_list"))


@app.route("/prizes/delete", methods=["POST"])
def prize_delete():
    db.delete_prize(int(request.form.get("id", 0)))
    flash("已删除", "success")
    return redirect(url_for("prizes_list"))


# ═════════════════════════════════════════════════
# 🔑 兑换码（支持按奖品、按状态筛选）
# ═════════════════════════════════════════════════

@app.route("/codes")
def codes_list():
    prizes = db.get_all_prizes()
    stats = db.get_code_stats()

    # 筛选参数
    filter_prize = request.args.get("prize_id", "")
    filter_status = request.args.get("status", "")

    codes = db.get_all_codes()
    if filter_prize:
        codes = [c for c in codes if str(c.get("prize_id", "")) == filter_prize]
    if filter_status:
        codes = [c for c in codes if c.get("status") == filter_status]

    # 统计（筛选后）
    total = len(codes)
    unused = sum(1 for c in codes if c["status"] == "unused")
    used = sum(1 for c in codes if c["status"] == "used")

    # 每个奖品的兑换码统计
    prize_stats = {}
    for p in prizes:
        pc = [c for c in db.get_all_codes() if c.get("prize_id") == p["id"]]
        prize_stats[p["id"]] = {"total": len(pc), "unused": sum(1 for c in pc if c["status"]=="unused"), "used": sum(1 for c in pc if c["status"]=="used")}

    prize_stats_html = "<table><tr><th>奖品</th><th>总码</th><th>未使用</th><th>已使用</th><th>操作</th></tr>"
    for p in prizes:
        ps = prize_stats[p["id"]]
        del_btn = ""
        if ps['unused'] > 0:
            del_btn = f'<form method=POST action=/codes/delete_by_prize style=display:inline onsubmit="return confirm(\'删除 {p["name"]} 所有未使用的兑换码？\')"><input type=hidden name=prize_id value={p["id"]}><button class="btn btn-d btn-sm">&#128465; 清空未用</button></form>'
        row = f"<tr><td><strong>{p['name']}</strong></td><td>{ps['total']}</td><td style=color:#6abe8a>{ps['unused']}</td><td style=color:#e06060>{ps['used']}</td><td>{del_btn}</td></tr>"
        prize_stats_html += row
    prize_stats_html += "</table>"

    # 筛选下拉
    prize_opts = '<option value="">全部奖品</option>'
    for p in prizes:
        sel = ' selected' if str(p["id"]) == filter_prize else ""
        prize_opts += f'<option value="{p["id"]}"{sel}>{p["name"]} ({prize_stats[p["id"]]["total"]}码)</option>'

    status_opts = ""
    for val, label in [("", "全部状态"), ("unused", "✅ 未使用"), ("used", "❌ 已使用")]:
        sel = ' selected' if filter_status == val else ""
        status_opts += f'<option value="{val}"{sel}>{label}</option>'

    # 表格
    rows = ""
    for c in codes:
        state = f'<span class="bdg bdg-n">未使用</span>' if c["status"]=="unused" else f'<span class="bdg bdg-u">已使用</span>'
        del_btn = ""
        if c["status"] == "unused":
            del_btn = f'<form method=POST action=/codes/delete style=display:inline onsubmit="return confirm(\'确定删除？\')"><input type=hidden name=id value={c["id"]}><button class="btn btn-d btn-sm">🗑️</button></form>'
        rows += f"<tr><td><input type=checkbox name=code_ids value={c['id']}></td><td><code>{c['code']}</code></td><td>{c.get('prize_name','—')}</td><td>{state}</td><td>{c.get('claimed_by_username','—')}</td><td>{c.get('claimed_at','—')}</td><td>{del_btn}</td></tr>"
    if not rows:
        rows = '<tr><td colspan=7 style=color:#8a8a9a;text-align:center;padding:20px>无匹配记录</td></tr>'

    BATCH_JS = "<script>\nfunction toggleAll(src) {\nvar cbs = document.querySelectorAll('input[name=code_ids]');\nfor(var i=0;i<cbs.length;i++){cbs[i].checked=src.checked;}\n}\nfunction batchAction(action) {\nvar ids=[];\nvar cbs=document.querySelectorAll('input[name=code_ids]:checked');\nfor(var i=0;i<cbs.length;i++){ids.push(cbs[i].value);}\nif(ids.length===0){alert('请先选择兑换码');return;}\nif(action==='delete'&&!confirm('确定删除选中的 '+ids.length+' 条兑换码？'))return;\nvar f=document.createElement('form');\nf.method='POST';f.action='/codes/'+action;\nfor(var i=0;i<ids.length;i++){var inp=document.createElement('input');inp.type='hidden';inp.name='code_ids';inp.value=ids[i];f.appendChild(inp);}\ndocument.body.appendChild(f);f.submit();\n}\n</script>"

    content = f"""
    <div class=card>
      <h2>📥 批量导入兑换码</h2>
      <p style=font-size:13px;color:#8a8a9a;margin-bottom:12px>选择奖品 → 粘贴兑换码（每行一个）→ 导入</p>
      <form method=POST action=/codes/import class=flex style=flex-wrap:wrap>
        <select name=prize_id required style=flex:1;min-width:120px><option value="">选择奖品</option>{prize_opts}</select>
        <textarea name=codes placeholder="每行一个兑换码" required style=flex:2;min-width:200px;height:60px></textarea>
        <button class="btn btn-p">📥 导入</button>
      </form>
    </div>

    <div class=card>
      <h2>📊 各奖品兑换码概况</h2>
      <p style=font-size:13px;color:#8a8a9a;margin-bottom:8px>总码: <strong>{stats["total"]}</strong> | 未使用: <span style=color:#6abe8a>{stats["unused"]}</span> | 已使用: <span style=color:#e06060>{stats["used"]}</span></p>
      {prize_stats_html}
    </div>

    <div class=card>
      <h2>🔍 筛选兑换码</h2>
      <form method=GET action=/codes class=flex>
        <select name=prize_id style=flex:1;min-width:150px>{prize_opts}</select>
        <select name=status style=flex:0;min-width:120px>{status_opts}</select>
        <button class="btn btn-s">🔍 筛选</button>
        <a href=/codes class="btn btn-sm btn-s">清除筛选</a>
      </form>
    </div>

    <div class=card>
      <h2>📋 兑换码列表（筛选项: {'全部' if not filter_prize else f'奖品#{filter_prize}'} / {'全部' if not filter_status else filter_status} | 共 {total} 条）</h2>
      <div style=margin-bottom:8px;display:flex;gap:8px;align-items:center>
        <button class="btn btn-p btn-sm" onclick="batchAction('export_excel')">📥 导出选中为Excel</button>
        <button class="btn btn-d btn-sm" onclick="batchAction('delete')">🗑️ 删除选中</button>
        <span style=font-size:12px;color:#8a8a9a>（筛选结果导出全部请勾选「全选」）</span>
      </div>
      <table><tr><th><input type=checkbox onchange="toggleAll(this)"></th><th>兑换码</th><th>所属奖品</th><th>状态</th><th>领取人</th><th>领取时间</th><th>操作</th></tr>{rows}</table>
    </div>"""
    return render_page("兑换码", BATCH_JS + content, "codes")


@app.route("/codes/import", methods=["POST"])
def codes_import():
    pid = int(request.form.get("prize_id", 0))
    text = request.form.get("codes", "")
    codes = [c.strip() for c in text.split("\n") if c.strip()]
    if not pid or not codes:
        flash("参数错误", "error")
    else:
        db.import_codes(pid, codes)
        flash(f"成功导入 {len(codes)} 个兑换码", "success")
    return redirect(url_for("codes_list"))


@app.route("/codes/delete", methods=["POST"])
def codes_delete():
    ids = request.form.getlist("code_ids")
    if ids:
        for cid in ids:
            db.delete_code(int(cid))
        flash(f"已删除 {len(ids)} 条兑换码", "success")
    else:
        db.delete_code(int(request.form.get("id", 0)))
        flash("已删除", "success")
    return redirect(url_for("codes_list"))


@app.route("/prizes/edit_form", methods=["POST"])
def prize_edit_form():
    pid = int(request.form.get("id", 0))
    p = next((x for x in db.get_all_prizes() if x["id"] == pid), None)
    if not p:
        return redirect(url_for("prizes_list"))
    qty = "无限" if p["quantity"] <= 0 else str(p["quantity"])
    content = f"""<div class=card>
      <h2>&#9998;&#65039; 编辑奖品</h2>
      <form method=POST action=/prizes/edit>
        <input type=hidden name=id value={p["id"]}>
        <div class=fr2>
          <div><label>奖品名称</label><input type=text name=name value="{p['name']}" required></div>
          <div><label>总数量（0=无限）</label><input type=number name=quantity value={p['quantity']} min=0></div>
        </div>
        <div class=fr2>
          <div><label>概率 (0.0~1.0)</label><input type=number name=probability value={p['probability']} step=0.01 min=0 max=1 required></div>
        </div>
        <p style=font-size:12px;color:#8a8a9a>状态: {'&#9989; 上架' if p['is_active'] else '&#10060; 下架'} | 已发: {p['used_quantity']}/{('无限' if p['quantity'] <= 0 else str(p['quantity']))}</p>
        <div class=flex><button class="btn btn-p">&#128190; 保存</button><a href=/prizes class="btn btn-s">取消</a></div>
      </form>
    </div>"""
    return render_page("编辑奖品", content, "prizes")


@app.route("/prizes/edit", methods=["POST"])
def prize_edit_save():
    pid = int(request.form.get("id", 0))
    name = request.form.get("name", "")
    qty_str = request.form.get("quantity", "0").strip()
    qty = int(qty_str) if qty_str else 0
    prob = float(request.form.get("probability", 0))
    if prob <= 0 or prob > 1:
        flash("概率必须在 0.01 ~ 1.0 之间", "error")
    else:
        db.update_prize(pid, name=name, quantity=qty, probability=prob)
        flash("已保存", "success")
    return redirect(url_for("prizes_list"))


@app.route("/codes/delete_by_prize", methods=["POST"])
def codes_delete_by_prize():
    pid = int(request.form.get("prize_id", 0))
    if pid:
        db.cursor.execute("DELETE FROM lottery_codes WHERE prize_id=? AND status='unused'", (pid,))
        db.conn.commit()
        flash("已删除该奖品所有未使用的兑换码", "success")
    return redirect(url_for("codes_list"))


# ═════════════════════════════════════════════════
# 💬 嘲讽管理（含多语言）
# ═════════════════════════════════════════════════

# 简易翻译辅助（中→繁/英 和 英→中）
_TRANSLATE_MAP = {
    "中→繁": str.maketrans({
        "说": "說", "这": "這", "了": "了", "还": "還", "吗": "嗎", "不": "不",
        "的": "的", "换": "換", "副": "副", "眼": "眼", "镜": "鏡", "？": "？",
        "看": "看", "来": "來", "怪": "怪", "物": "物", "太": "太", "害": "害",
        "羞": "羞", "把": "把", "自": "自", "己": "己", "藏": "藏", "得": "得",
        "太": "太", "好": "好", "要": "要", "分": "分", "享": "享", "出": "出",
        "去": "去", "让": "讓", "小": "小", "伙": "夥", "伴": "伴", "帮": "幫",
        "你": "你", "错": "錯", "坚": "堅", "持": "持", "叫": "叫", "执": "執",
        "着": "著", "地": "地", "展": "展", "示": "示", "盲": "盲", "区": "區",
        "知": "知", "识": "識", "需": "需", "充": "充", "值": "值", "公": "公",
        "会": "會", "成": "成", "员": "員", "脑": "腦", "子": "子", "空": "空",
        "白": "白", "程": "程", "度": "度", "跟": "跟", "黑": "黑", "差": "差",
        "多": "多", "温": "溫", "馨": "馨", "提": "提", "示": "示", "诀": "訣",
        "窍": "竅", "不": "不", "要": "要", "盯": "盯", "着": "著", "地": "地",
        "方": "方", "轮": "輪", "廓": "廓", "换": "換", "角": "角", "度": "度",
        "想": "想", "有": "有", "时": "時", "候": "候", "比": "比", "简": "簡",
        "单": "單", "朋": "朋", "友": "友", "距": "距", "离": "離", "正": "正",
        "确": "確", "答": "答", "案": "案", "和": "和", "奖": "獎", "励": "勵",
        "之": "之", "间": "間", "拉": "拉", "近": "近", "一": "一", "下": "下",
        "确": "確", "屏": "屏", "幕": "幕", "后": "後", "面": "面", "都": "都",
        "遇": "遇", "到": "到", "老": "老", "玩": "玩", "家": "家", "做": "做",
        "法": "法", "截": "截", "图": "圖", "问": "問", "频": "頻", "道": "道",
    })
}

def simple_translate(text: str, direction: str) -> str:
    """简易翻译：中→繁 或 繁→中"""
    if direction == "中→繁":
        return text.translate(_TRANSLATE_MAP["中→繁"])
    return text  # 繁→中暂用简单规则


@app.route("/taunts")
def taunts_list():
    pending = db.get_pending_taunts()
    approved = db.get_approved_taunts()
    rejected = db.get_rejected_taunts()
    managed = db.get_all_managed_taunts()

    # 数据库健康状态条
    hc = db.health_check()
    if hc["ok"]:
        status_bar = f'<div style="background:#1a3a2a;border:1px solid #2a4a3a;border-radius:6px;padding:8px 16px;margin-bottom:12px;font-size:13px;color:#6abe8a">✅ 数据库正常 | 共 {hc["count"]} 条管理员嘲讽</div>'
    else:
        status_bar = f'<div style="background:#3a1a1a;border:1px solid #4a2a2a;border-radius:6px;padding:8px 16px;margin-bottom:12px;font-size:13px;color:#e06060">⚠️ 数据库连接异常: {hc["error"]}</div>'

    def player_taunt_rows(taunts, show_actions=True):
        rows = ""
        for t in taunts:
            actions = ""
            if show_actions:
                # 通过/拒绝
                actions = f"""
                <form method=POST action=/taunts/approve style=display:inline>
                  <input type=hidden name=id value={t["id"]}>
                  <button class="btn btn-p btn-sm">✅ 通过</button>
                </form>
                <form method=POST action=/taunts/reject style=display:inline>
                  <input type=hidden name=id value={t["id"]}>
                  <button class="btn btn-d btn-sm">❌ 拒绝</button>
                </form>"""
            # 已通过的嘲讽加"提升"按钮
            promote_btn = ""
            if t["status"] == "approved":
                promote_btn = f"""
                <form method=POST action=/taunts/promote_form style=display:inline>
                  <input type=hidden name=id value={t["id"]}>
                  <button class="btn btn-w btn-sm">⬆ 提升</button>
                </form>"""
            rows += f"<tr><td>#{t['id']}</td><td>{t['text'][:60]}</td><td>{t['submitter_name'][:15]}</td><td>{t.get('date_submitted','—')}</td><td class=flex>{actions}{promote_btn}</td></tr>"
        if not rows:
            rows = '<tr><td colspan=5 style=color:#8a8a9a;text-align:center;padding:20px>暂无</td></tr>'
        return rows

    managed_rows = ""
    for t in managed:
        status = "✅" if t["is_active"] else "⛔"
        cn = t["text_cn"][:30]
        tw = t["text_tw"][:30]
        en = t["text_en"][:30]
        managed_rows += f"""
        <tr>
          <td>#{t["id"]}</td>
          <td><span title="{t['text_cn']}">{cn}</span></td>
          <td><span title="{t['text_tw']}">{tw}</span></td>
          <td><span title="{t['text_en']}">{en}</span></td>
          <td>{status}</td>
          <td class=flex>
            <form method=POST action=/taunts/manage_edit style=display:inline>
              <input type=hidden name=id value={t["id"]}>
              <button class="btn btn-s btn-sm">✏️</button>
            </form>
            <form method=POST action=/taunts/manage_toggle style=display:inline>
              <input type=hidden name=id value={t["id"]}>
              <button class="btn btn-sm {'btn-w' if t['is_active'] else 'btn-p'}">{'下架' if t['is_active'] else '上架'}</button>
            </form>
            <form method=POST action=/taunts/manage_delete style=display:inline onsubmit="return confirm('确定删除？')">
              <input type=hidden name=id value={t["id"]}>
              <button class="btn btn-d btn-sm">🗑️</button>
            </form>
          </td>
        </tr>"""
    if not managed_rows:
        managed_rows = '<tr><td colspan=7 style=color:#8a8a9a;text-align:center;padding:20px>暂无</td></tr>'

    content = f"""
    {status_bar}
    <div class=card>
      <h2>➕ 添加管理层嘲讽（多语言）</h2>
      <form method=POST action=/taunts/manage_add class=flex style=flex-wrap:wrap>
        <div style=flex:3;min-width:200px>
          <input type=text name=text_cn placeholder="简体中文" style=margin-bottom:4px>
          <input type=text name=text_tw placeholder="繁體中文（留空自动转换）" style=margin-bottom:4px>
          <input type=text name=text_en placeholder="English (leave empty for auto)">
        </div>
        <div style=display:flex;flex-direction:column;gap:4px>
          <button class="btn btn-p">➕ 添加</button>
          <label style=font-size:11px;color:#8a8a9a><input type=checkbox name=auto_translate checked> 自动翻译</label>
        </div>
      </form>
    </div>

    <div class=card>
      <h2>📋 管理层嘲讽 ({len(managed)})</h2>
      <div style=margin-bottom:8px;display:flex;gap:8px;align-items:center>
        <button class="btn btn-p btn-sm" onclick="batchAction('export_excel')">📥 导出选中为Excel</button>
        <button class="btn btn-d btn-sm" onclick="batchAction('delete')">🗑️ 删除选中</button>
        <span style=font-size:12px;color:#8a8a9a>（筛选结果导出全部请勾选「全选」）</span>
      </div>
      <table><tr><th>ID</th><th>简体中文</th><th>繁體中文</th><th>English</th><th>状态</th><th>操作</th></tr>{managed_rows}</table>
    </div>

    <div class=card>
      <h2>⏳ 玩家待审核 ({len(pending)})</h2>
      <div style=margin-bottom:8px;display:flex;gap:8px;align-items:center>
        <button class="btn btn-p btn-sm" onclick="batchAction('export_excel')">📥 导出选中为Excel</button>
        <button class="btn btn-d btn-sm" onclick="batchAction('delete')">🗑️ 删除选中</button>
        <span style=font-size:12px;color:#8a8a9a>（筛选结果导出全部请勾选「全选」）</span>
      </div>
      <table><tr><th>ID</th><th>内容</th><th>提交者</th><th>提交日期</th><th>操作</th></tr>{player_taunt_rows(pending)}</table>
    </div>
    <div class=card>
      <h2>✅ 玩家已通过 ({len(approved)})</h2>
      <div style=margin-bottom:8px;display:flex;gap:8px;align-items:center>
        <button class="btn btn-p btn-sm" onclick="batchAction('export_excel')">📥 导出选中为Excel</button>
        <button class="btn btn-d btn-sm" onclick="batchAction('delete')">🗑️ 删除选中</button>
        <span style=font-size:12px;color:#8a8a9a>（筛选结果导出全部请勾选「全选」）</span>
      </div>
      <table><tr><th>ID</th><th>内容</th><th>提交者</th><th>提交日期</th><th>操作</th></tr>{player_taunt_rows(approved, False)}</table>
    </div>
    <div class=card>
      <h2>❌ 玩家已拒绝 ({len(rejected)})</h2>
      <div style=margin-bottom:8px;display:flex;gap:8px;align-items:center>
        <button class="btn btn-p btn-sm" onclick="batchAction('export_excel')">📥 导出选中为Excel</button>
        <button class="btn btn-d btn-sm" onclick="batchAction('delete')">🗑️ 删除选中</button>
        <span style=font-size:12px;color:#8a8a9a>（筛选结果导出全部请勾选「全选」）</span>
      </div>
      <table><tr><th>ID</th><th>内容</th><th>提交者</th><th>提交日期</th><th>操作</th></tr>{player_taunt_rows(rejected, False)}</table>
    </div>"""
    return render_page("嘲讽管理", content, "taunts")


@app.route("/taunts/manage_add", methods=["POST"])
def taunt_manage_add():
    cn = request.form.get("text_cn", "").strip()
    tw = request.form.get("text_tw", "").strip()
    en = request.form.get("text_en", "").strip()
    auto = request.form.get("auto_translate") == "on"

    if not cn:
        flash("请至少填写简体中文", "error")
        return redirect(url_for("taunts_list"))

    if auto:
        if not tw:
            tw = simple_translate(cn, "中→繁")
        if not en:
            # 简单英译：保留emoji和标点，只翻译中文部分
            en = cn  # 先用中文占位，管理员可手动编辑

    db.add_managed_taunt(cn, tw, en)
    flash("已添加", "success")
    return redirect(url_for("taunts_list"))


@app.route("/taunts/manage_edit", methods=["POST"])
def taunt_manage_edit_form():
    tid = int(request.form.get("id", 0))
    t = next((x for x in db.get_all_managed_taunts() if x["id"] == tid), None)
    if not t:
        return redirect(url_for("taunts_list"))

    content = f"""<div class=card>
      <h2>✏️ 编辑嘲讽 #{tid}</h2>
      <form method=POST action=/taunts/manage_save>
        <input type=hidden name=id value={tid}>
        <div><label>简体中文</label><input type=text name=text_cn value="{t['text_cn']}" required></div>
        <div><label>繁體中文</label><input type=text name=text_tw value="{t['text_tw']}"></div>
        <div><label>English</label><input type=text name=text_en value="{t['text_en']}"></div>
        <div style=margin-top:8px class=flex>
          <button class="btn btn-p">💾 保存</button>
          <button class="btn btn-s" formaction=/taunts/manage_translate formmethod=POST>🌐 一键翻译</button>
          <a href=/taunts class="btn btn-s">取消</a>
        </div>
      </form>
    </div>"""
    return render_page("编辑嘲讽", content, "taunts")


@app.route("/taunts/manage_translate", methods=["POST"])
def taunt_manage_translate():
    tid = int(request.form.get("id", 0))
    t = next((x for x in db.get_all_managed_taunts() if x["id"] == tid), None)
    if not t:
        return redirect(url_for("taunts_list"))
    
    # 从简体中文生成繁体和英文（简化版）
    cn = request.form.get("text_cn", t["text_cn"])
    tw = simple_translate(cn, "中→繁")
    en = cn  # 英文暂用中文占位，管理员可手动修改
    
    db.update_managed_taunt(tid, text_cn=cn, text_tw=tw, text_en=en)
    flash("已翻译（英文为占位，请手动确认或修改）", "success")
    return redirect(url_for("taunts_list", _anchor=f"manage-{tid}"))


@app.route("/taunts/manage_save", methods=["POST"])
def taunt_manage_save():
    tid = int(request.form.get("id", 0))
    cn = request.form.get("text_cn", "").strip()
    tw = request.form.get("text_tw", "").strip()
    en = request.form.get("text_en", "").strip()
    if not cn:
        flash("简体中文不能为空", "error")
    else:
        db.update_managed_taunt(tid, text_cn=cn, text_tw=tw or cn, text_en=en or cn)
        flash("已保存", "success")
    return redirect(url_for("taunts_list"))


@app.route("/taunts/manage_toggle", methods=["POST"])
def taunt_manage_toggle():
    tid = int(request.form.get("id", 0))
    t = next((x for x in db.get_all_managed_taunts() if x["id"] == tid), None)
    if t:
        db.update_managed_taunt(tid, is_active=0 if t["is_active"] else 1)
        flash("已更新", "success")
    return redirect(url_for("taunts_list"))


@app.route("/taunts/manage_delete", methods=["POST"])
def taunt_manage_delete():
    db.delete_managed_taunt(int(request.form.get("id", 0)))
    flash("已删除", "success")
    return redirect(url_for("taunts_list"))


@app.route("/taunts/promote_form", methods=["POST"])
def taunt_promote_form():
    """玩家已通过的嘲讽 → 提升为管理层嘲讽（配多语言版本）"""
    tid = int(request.form.get("id", 0))
    t = next((x for x in db.get_approved_taunts() if x["id"] == tid), None)
    if not t:
        flash("未找到该嘲讽", "error")
        return redirect(url_for("taunts_list"))

    original_text = t["text"]
    # 自动生成繁体占位
    tw_placeholder = simple_translate(original_text, "中→繁")

    content = f"""<div class=card>
      <h2>⬆ 提升为管理层嘲讽</h2>
      <p style=font-size:13px;color:#8a8a9a;margin-bottom:12px>
        来源：玩家提交的嘲讽 <strong>#{tid}</strong>（{t['submitter_name'][:15]}）
        <br>填入多语言版本后保存，该嘲讽将出现在玩家的随机嘲讽中。
      </p>
      <form method=POST action=/taunts/promote_save>
        <input type=hidden name=source_id value={tid}>
        <div><label>简体中文（原内容）</label>
          <input type=text name=text_cn value="{original_text}" required></div>
        <div><label>繁體中文</label>
          <input type=text name=text_tw value="{tw_placeholder}"></div>
        <div><label>English</label>
          <input type=text name=text_en placeholder="填写英文版本（留空则使用中文占位）"></div>
        <div style=margin-top:8px class=flex>
          <button class="btn btn-p">💾 保存并加入嘲讽库</button>
          <a href=/taunts class="btn btn-s">取消</a>
        </div>
      </form>
    </div>"""
    return render_page("提升嘲讽", content, "taunts")


@app.route("/taunts/promote_save", methods=["POST"])
def taunt_promote_save():
    """保存提升的嘲讽到 managed_taunts 表"""
    source_id = int(request.form.get("source_id", 0))
    cn = request.form.get("text_cn", "").strip()
    tw = request.form.get("text_tw", "").strip()
    en = request.form.get("text_en", "").strip()

    if not cn:
        flash("简体中文不能为空", "error")
        return redirect(url_for("taunts_list"))

    db.add_managed_taunt(cn, tw or cn, en or cn)
    flash(f"已提升为管理层嘲讽 ✓", "success")
    return redirect(url_for("taunts_list"))


@app.route("/taunts/approve", methods=["POST"])
def taunt_approve():
    tid = int(request.form.get("id", 0))
    if tid and db.approve_taunt(tid):
        flash("已通过 ✓", "success")
    return redirect(url_for("taunts_list"))


@app.route("/taunts/reject", methods=["POST"])
def taunt_reject():
    tid = int(request.form.get("id", 0))
    if tid and db.reject_taunt(tid):
        flash("已拒绝", "success")
    return redirect(url_for("taunts_list"))


# ═════════════════════════════════════════════════
# 🏆 排行榜
# ═════════════════════════════════════════════════

@app.route("/leaderboard")
def leaderboard_view():
    from datetime import date
    today = date.today().isoformat()
    lb = db.get_today_leaderboard(today)
    rows = ""
    for i, e in enumerate(lb):
        medal = ["🥇","🥈","🥉"][i] if i < 3 else f"#{i+1}"
        rows += f"<tr><td>{medal}</td><td>{e['discord_username']}</td><td>{int(e['total_time']//60)}m {int(e['total_time']%60)}s</td><td>{int(e.get('easy_completion_time',0))}s</td><td>{int(e.get('medium_completion_time',0))}s</td><td>{int(e.get('hard_completion_time',0))}s</td></tr>"
    if not lb:
        rows = '<tr><td colspan=7 style=color:#8a8a9a;text-align:center;padding:20px>暂无完成全部3关的玩家</td></tr>'

    content = f"""
    <div class=card>
      <h2>🏆 今日排行榜 ({today})</h2>
      <p style=font-size:13px;color:#8a8a9a;margin-bottom:8px>已完成全部3关并通关的玩家，按总用时排序</p>
      <div style=margin-bottom:8px;display:flex;gap:8px;align-items:center>
        <button class="btn btn-p btn-sm" onclick="batchAction('export_excel')">📥 导出选中为Excel</button>
        <button class="btn btn-d btn-sm" onclick="batchAction('delete')">🗑️ 删除选中</button>
        <span style=font-size:12px;color:#8a8a9a>（筛选结果导出全部请勾选「全选」）</span>
      </div>
      <table><tr><th>排名</th><th>玩家</th><th>总用时</th><th>Easy</th><th>Medium</th><th>Hard</th></tr>{rows}</table>
    </div>"""
    return render_page("排行榜", content, "leaderboard")


# ═════════════════════════════════════════════════
# 🧪 测试工具（仅开发环境）
# ═════════════════════════════════════════════════

@app.route("/test_tools")
def test_tools():
    """测试工具页：强制重置 / 模拟冠军"""
    from datetime import date, timedelta
    today = date.today().isoformat()
    yesterday = (date.today() - timedelta(days=1)).isoformat()

    content = f"""
    <div class=card>
      <h2>🧪 测试工具</h2>
      <p style=font-size:13px;color:#8a8a9a;margin-bottom:12px>
        用于在一天内多次测试每日重置相关的功能。<strong>请勿在生产环境滥用。</strong>
      </p>

      <div style="border:1px solid #2a2a36;border-radius:8px;padding:16px;margin-bottom:12px">
        <h3 style=color:#e8d5b7>🔄 强制每日重置</h3>
        <p style=font-size:13px;color:#8a8a9a;margin-bottom:8px>
          清除今日所有玩家的进度、题目分配和奖券。之后用 Discord 重开 /game 即可获得新题目。
          <br>当前日期: <code>{today}</code>
        </p>
        <form method=POST action=/test/reset_today onsubmit="return confirm('确定清除今日({today})所有玩家的进度和题目？')">
          <button class="btn btn-w">🔄 重置今天 ({today})</button>
        </form>
      </div>

      <div style="border:1px solid #2a2a36;border-radius:8px;padding:16px;margin-bottom:12px">
        <h3 style=color:#e8d5b7>🏆 模拟昨日冠军</h3>
        <p style=font-size:13px;color:#8a8a9a;margin-bottom:8px>
          将某位玩家的今日通关记录拷贝到昨日作为冠军数据。之后再开 /game 会触发冠军领奖提示。
        </p>
        <form method=POST action=/test/simulate_champion style=display:flex;gap:8px;flex-wrap:wrap>
          <input type=text name=discord_id placeholder="玩家的 Discord ID" required style=flex:2;min-width:200px>
          <button class="btn btn-w">🏆 设为昨日冠军</button>
        </form>
      </div>

      <div style="border:1px solid #2a2a36;border-radius:8px;padding:16px">
        <h3 style=color:#e8d5b7>🏆 查看昨日冠军</h3>
        <p style=font-size:13px;color:#8a8a9a;margin-bottom:8px>
          看看昨天谁是冠军（来自排行榜记录：3关全通 + 总用时最少）
          <br>昨日日期: <code>{yesterday}</code>
        </p>
        <form method=POST action=/test/check_champion>
          <button class="btn btn-s">🔍 查询昨日冠军</button>
        </form>
      </div>

      <div style="border:1px solid #2a2a36;border-radius:8px;padding:16px;margin-top:12px">
        <h3 style=color:#e8d5b7>🗑️ 清除嘲讽提交记录</h3>
        <p style=font-size:13px;color:#8a8a9a;margin-bottom:8px>
          删除某玩家提交的自定义嘲讽记录，使其可以重新提交嘲讽。输入 Discord ID 即可清除。
        </p>
        <form method=POST action=/test/clear_taunt style=display:flex;gap:8px;flex-wrap:wrap>
          <input type=text name=discord_id placeholder="玩家的 Discord ID" required style=flex:2;min-width:200px>
          <button class="btn btn-w" onclick="return confirm('确定清除该玩家的嘲讽记录？')">🗑️ 清除记录</button>
        </form>
      </div>
    </div>"""
    return render_page("测试工具", content, "test_tools")


@app.route("/test/reset_today", methods=["POST"])
def test_reset_today():
    """强制清除今日所有玩家的进度和题目"""
    from datetime import date
    today = date.today().isoformat()
    try:
        db.cursor.execute("DELETE FROM player_progress WHERE date=?", (today,))
        db.cursor.execute("DELETE FROM player_tickets WHERE date=?", (today,))
        db.cursor.execute("DELETE FROM daily_player_questions WHERE date=?", (today,))
        db.cursor.execute("DELETE FROM share_records WHERE date=?", (today,))
        db.conn.commit()
        flash(f"✅ 已清除今日({today})的玩家进度、奖券、题目和分享记录", "success")
    except Exception as e:
        flash(f"❌ 重置失败: {e}", "error")
    return redirect(url_for("test_tools"))


@app.route("/test/simulate_champion", methods=["POST"])
def test_simulate_champion():
    """将某玩家今日通关记录拷贝到昨日，模拟冠军"""
    from datetime import date, timedelta
    import time
    discord_id = request.form.get("discord_id", "").strip()
    if not discord_id:
        flash("请输入 Discord ID", "error")
        return redirect(url_for("test_tools"))

    today = date.today().isoformat()
    yesterday = (date.today() - timedelta(days=1)).isoformat()

    try:
        # 查找今日进度
        db.cursor.execute(
            "SELECT * FROM player_progress WHERE discord_id=? AND date=?",
            (discord_id, today)
        )
        row = db.cursor.fetchone()
        if not row:
            # 检查是否有任何记录
            db.cursor.execute(
                "SELECT * FROM player_progress WHERE discord_id=? ORDER BY date DESC LIMIT 1",
                (discord_id,)
            )
            row = db.cursor.fetchone()

        # 删除昨天已有的冠军记录
        db.cursor.execute(
            "DELETE FROM player_progress WHERE discord_id=? AND date=?",
            (discord_id, yesterday)
        )

        if row:
            username = row["discord_username"]
            flash(f"⚠️ 使用记录({row['date']})为 {username} 生成冠军数据", "success")
        else:
            username = f"Player({discord_id[:8]})"
            flash(f"⚠️ 无历史记录，为 {username} 生成默认冠军数据", "success")

        # 创建一条冠军记录（3关全通，总用时23秒）
        fake_now = time.time()
        db.cursor.execute(
            """INSERT INTO player_progress
            (discord_id, date, discord_username,
             easy_completed, easy_wrong_attempts, easy_start_time, easy_completion_time,
             medium_completed, medium_wrong_attempts, medium_start_time, medium_completion_time,
             hard_completed, hard_wrong_attempts, hard_start_time, hard_completion_time,
             total_time, total_wrong_attempts)
            VALUES (?,?,?, 1,0,?,5, 1,0,?,8, 1,0,?,10, 23, 0)""",
            (discord_id, yesterday, username,
             fake_now - 30, fake_now - 22, fake_now - 10)
        )
        # 也清掉奖券记录
        db.cursor.execute("DELETE FROM player_tickets WHERE discord_id=? AND date=?", (discord_id, yesterday))

        db.conn.commit()
        flash(f"✅ {row['discord_username']} 已被设为昨日冠军！去 Discord 开 /game 看看效果", "success")
    except Exception as e:
        flash(f"❌ 模拟失败: {e}", "error")

    return redirect(url_for("test_tools"))


@app.route("/test/check_champion", methods=["POST"])
def test_check_champion():
    """查询昨日冠军"""
    from datetime import date, timedelta
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    try:
        winner = db.get_yesterday_winner(yesterday)
        if winner:
            flash(f"🏆 昨日冠军: {winner['discord_username']} (ID: {winner['discord_id']}) | 总用时 {int(winner['total_time'])}秒", "success")
        else:
            flash(f"📭 昨日({yesterday})无人完成全部3关，没有冠军", "error")
    except Exception as e:
        flash(f"❌ 查询失败: {e}", "error")
    return redirect(url_for("test_tools"))


@app.route("/test/clear_taunt", methods=["POST"])
def test_clear_taunt():
    """清除某玩家的自定义嘲讽提交记录"""
    discord_id = request.form.get("discord_id", "").strip()
    if not discord_id:
        flash("请输入 Discord ID", "error")
        return redirect(url_for("test_tools"))
    try:
        db.cursor.execute("DELETE FROM custom_taunts WHERE submitter_discord_id=?", (discord_id,))
        db.conn.commit()
        flash(f"✅ 已清除 {discord_id} 的自定义嘲讽记录，该玩家可以重新提交嘲讽了", "success")
    except Exception as e:
        flash(f"❌ 清除失败: {e}", "error")
    return redirect(url_for("test_tools"))


@app.route("/codes/export_excel", methods=["POST"])
def codes_export_excel():
    """导出选中兑换码为Excel"""
    import openpyxl
    from openpyxl.styles import Font, PatternFill
    from io import BytesIO

    ids = request.form.getlist("code_ids")
    if ids:
        codes = [c for c in db.get_all_codes() if str(c["id"]) in ids]
    else:
        codes = db.get_all_codes()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "兑换码"
    ws.append(["ID", "兑换码", "所属奖品", "状态", "领取人", "领取时间"])
    for c in ws[1]:
        c.font = Font(bold=True)

    for c in codes:
        status = "未使用" if c["status"] == "unused" else "已使用"
        ws.append([c["id"], c["code"], c.get("prize_name",""), status, c.get("claimed_by_username",""), c.get("claimed_at","")])

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    from flask import Response
    return Response(buf.getvalue(), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f"attachment;filename=codes.xlsx"})


def run_admin():
    print(f"[Misty Monsters Admin] http://127.0.0.1:{PORT}")
    app.run(host="0.0.0.0", port=PORT, debug=True)


if __name__ == "__main__":
    run_admin()
