"""PDF renderer for D&D 5e character sheets - WotC-style layout."""

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch, mm
from reportlab.lib.colors import black, white, HexColor
from reportlab.pdfgen import canvas
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from .parser import (
    ABILITY_ORDER, ABILITY_DISPLAY, SKILL_ORDER, SKILL_DISPLAY,
    SKILL_ABILITIES, modifier,
)

W, H = letter  # 612 x 792 points

# Colors
DARK = HexColor("#1a1a1a")
MEDIUM = HexColor("#444444")
LIGHT_GRAY = HexColor("#e0e0e0")
FILL_BG = HexColor("#f5f5f5")
LABEL_COLOR = HexColor("#666666")


def _fmt_mod(val):
    return f"+{val}" if val >= 0 else str(val)


def _draw_rounded_rect(c, x, y, w, h, r=4):
    c.roundRect(x, y, w, h, r, stroke=1, fill=0)


def _draw_filled_rounded_rect(c, x, y, w, h, r=4, fill_color=FILL_BG):
    c.saveState()
    c.setFillColor(fill_color)
    c.roundRect(x, y, w, h, r, stroke=1, fill=1)
    c.restoreState()


def _draw_label(c, text, x, y, size=6, color=LABEL_COLOR):
    c.saveState()
    c.setFont("Helvetica", size)
    c.setFillColor(color)
    c.drawCentredString(x, y, text.upper())
    c.restoreState()


def _draw_text_centered(c, text, x, y, font="Helvetica-Bold", size=10):
    c.saveState()
    c.setFont(font, size)
    c.setFillColor(DARK)
    c.drawCentredString(x, y, str(text))
    c.restoreState()


def _draw_text_left(c, text, x, y, font="Helvetica", size=8, color=DARK):
    c.saveState()
    c.setFont(font, size)
    c.setFillColor(color)
    c.drawString(x, y, str(text))
    c.restoreState()


def _draw_ability_block(c, x, y, label, score, mod):
    """Draw a single ability score block."""
    bw, bh = 54, 58
    c.saveState()
    c.setStrokeColor(DARK)
    c.setLineWidth(1.5)
    _draw_rounded_rect(c, x, y, bw, bh, r=6)

    # Ability name at top
    _draw_label(c, label, x + bw/2, y + bh - 12, size=5.5, color=DARK)

    # Modifier (large, centered)
    _draw_text_centered(c, _fmt_mod(mod), x + bw/2, y + bh - 30, size=16)

    # Score in small circle at bottom
    cx_circle = x + bw/2
    cy_circle = y + 12
    c.setLineWidth(1)
    c.circle(cx_circle, cy_circle, 10, stroke=1, fill=0)
    _draw_text_centered(c, str(score), cx_circle, cy_circle - 4, size=10)

    c.restoreState()


def _draw_save_row(c, x, y, label, value, proficient):
    if proficient:
        c.saveState()
        c.setFillColor(DARK)
        c.circle(x + 5, y + 3, 3.5, stroke=1, fill=1)
        c.restoreState()
    else:
        c.circle(x + 5, y + 3, 3.5, stroke=1, fill=0)
    _draw_text_left(c, _fmt_mod(value), x + 14, y, size=8, color=DARK)
    _draw_text_left(c, label, x + 32, y, size=7, color=DARK)


def _draw_skill_row(c, x, y, skill_key, skill_data):
    display = SKILL_DISPLAY[skill_key]
    ab_short = SKILL_ABILITIES[skill_key][:3].capitalize()

    if skill_data["proficient"]:
        c.saveState()
        c.setFillColor(DARK)
        c.circle(x + 5, y + 3, 3, stroke=1, fill=1)
        c.restoreState()
    else:
        c.circle(x + 5, y + 3, 3, stroke=1, fill=0)
    _draw_text_left(c, _fmt_mod(skill_data["total"]), x + 13, y, size=7.5, color=DARK)
    _draw_text_left(c, f"{display} ({ab_short})", x + 30, y, size=6.5, color=DARK)


def _draw_attack_row(c, x, y, w, attack):
    from reportlab.pdfbase.pdfmetrics import stringWidth
    col1_w = w * 0.45
    col2_w = w * 0.15
    col3_x = x + col1_w + col2_w + 4
    col3_w = w - col1_w - col2_w - 8
    name = attack.get("name", "")
    bonus = attack.get("bonus", "")
    damage = attack.get("damage", "")
    c.setLineWidth(0.5)
    c.line(x, y - 2, x + w, y - 2)
    # Auto-size name if it overflows column 1
    name_size = 8
    if stringWidth(name, "Helvetica", 8) > col1_w - 8:
        name_size = 7
    _draw_text_left(c, name, x + 4, y + 2, size=name_size)
    _draw_text_centered(c, str(bonus), x + col1_w + col2_w/2, y + 2, font="Helvetica", size=8)
    # Auto-size damage to fit column 3
    dmg_str = str(damage)
    dmg_size = 8
    while dmg_size > 5 and stringWidth(dmg_str, "Helvetica", dmg_size) > col3_w:
        dmg_size -= 0.5
    _draw_text_left(c, dmg_str, col3_x, y + 2, size=dmg_size)


def _wrap_text(text, max_width_pt, font="Helvetica", font_size=8):
    """Word-wrap using actual measured text width in points."""
    from reportlab.pdfbase.pdfmetrics import stringWidth
    words = text.split()
    lines = []
    current = ""
    for word in words:
        test = f"{current} {word}".strip()
        if stringWidth(test, font, font_size) <= max_width_pt:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _wrap_section(text, max_width_pt, font="Helvetica", font_size=8):
    """Wrap a markdown section preserving paragraph breaks and list items.
    Uses actual measured text width."""
    result = []
    raw_lines = text.split("\n")
    for raw_line in raw_lines:
        stripped = raw_line.strip()
        if not stripped:
            result.append("")
            continue
        display = stripped.replace("**", "")
        wrapped = _wrap_text(display, max_width_pt, font, font_size)
        result.extend(wrapped)
    return result


# ─── PAGE 1: Main character sheet ────────────────────────────────────

def render_page1(c, char):
    margin = 28
    top = H - 28

    c.setLineWidth(0.8)
    c.setStrokeColor(DARK)

    # ══════════════════════════════════════════════
    # HEADER BAR
    # ══════════════════════════════════════════════
    header_top = top
    header_h = 50
    header_y = header_top - header_h

    # Character name (left box)
    name_w = 180
    _draw_filled_rounded_rect(c, margin, header_y, name_w, header_h, r=6, fill_color=FILL_BG)
    _draw_text_left(c, char["name"], margin + 8, header_y + 20, font="Helvetica-Bold", size=16)
    _draw_label(c, "Character Name", margin + name_w/2, header_y + 4, size=5.5)

    # Info fields (right of name)
    info_x = margin + name_w + 10
    info_w = W - margin - info_x
    field_w = info_w / 3

    # Row 1: Class, Background, Player
    r1_y = header_y + header_h - 8
    for i, (val, label) in enumerate([
        (char["class"], "Class & Level"),
        (char["background"], "Background"),
        (char["player"], "Player Name"),
    ]):
        fx = info_x + i * field_w
        c.line(fx, r1_y - 12, fx + field_w - 8, r1_y - 12)
        _draw_text_left(c, str(val), fx + 2, r1_y - 9, size=9)
        _draw_label(c, label, fx + field_w/2 - 4, r1_y - 20, size=5)

    # Row 2: Race, Alignment, XP
    r2_y = header_y + 18
    for i, (val, label) in enumerate([
        (char["race"], "Race"),
        (char["alignment"], "Alignment"),
        (str(char["xp"]), "Experience Points"),
    ]):
        fx = info_x + i * field_w
        c.line(fx, r2_y - 12, fx + field_w - 8, r2_y - 12)
        _draw_text_left(c, str(val), fx + 2, r2_y - 9, size=9)
        _draw_label(c, label, fx + field_w/2 - 4, r2_y - 20, size=5)

    # ══════════════════════════════════════════════
    # LEFT COLUMN: Abilities (far left) + Saves/Skills (next to them)
    # ══════════════════════════════════════════════
    # WotC layout: narrow ability column, then wider saves/skills column
    ab_col_x = margin
    ab_col_w = 58
    ss_col_x = margin + ab_col_w + 6   # saves/skills column
    ss_col_w = 125
    left_total_w = ab_col_w + 6 + ss_col_w  # ~189

    body_top = header_y - 10  # top of body area

    # -- Ability blocks --
    ab_block_h = 58
    ab_gap = 6
    for i, ab in enumerate(ABILITY_ORDER):
        data = char["abilities"][ab]
        ay = body_top - i * (ab_block_h + ab_gap)
        _draw_ability_block(c, ab_col_x, ay - ab_block_h, ABILITY_DISPLAY[ab], data["score"], data["modifier"])

    # -- Inspiration --
    insp_y = body_top - 2
    c.circle(ss_col_x + 12, insp_y, 8, stroke=1, fill=0)
    _draw_label(c, "Inspiration", ss_col_x + 55, insp_y - 3, size=6)

    # -- Proficiency Bonus --
    prof_y = insp_y - 24
    c.circle(ss_col_x + 12, prof_y, 11, stroke=1, fill=0)
    _draw_text_centered(c, _fmt_mod(char["proficiency_bonus"]), ss_col_x + 12, prof_y - 4, size=12)
    _draw_label(c, "Proficiency Bonus", ss_col_x + 60, prof_y - 3, size=6)

    # -- Saving Throws box --
    save_top = prof_y - 18
    save_h = 90
    save_y = save_top - save_h
    _draw_rounded_rect(c, ss_col_x, save_y, ss_col_w, save_h, r=4)
    _draw_label(c, "Saving Throws", ss_col_x + ss_col_w/2, save_y + 3, size=5.5)

    for i, ab in enumerate(ABILITY_ORDER):
        ry = save_y + save_h - 16 - i * 12
        _draw_save_row(c, ss_col_x + 4, ry, ABILITY_DISPLAY[ab][:3],
                        char["saves"][ab]["total"], char["saves"][ab]["proficient"])

    # -- Skills box --
    skill_top = save_y - 8
    skill_h = 248
    skill_y = skill_top - skill_h
    _draw_rounded_rect(c, ss_col_x, skill_y, ss_col_w, skill_h, r=4)
    _draw_label(c, "Skills", ss_col_x + ss_col_w/2, skill_y + 3, size=5.5)

    for i, sk in enumerate(SKILL_ORDER):
        ry = skill_y + skill_h - 15 - i * 12.8
        _draw_skill_row(c, ss_col_x + 4, ry, sk, char["skills"][sk])

    # -- Passive Perception --
    pp_y = skill_y - 20
    c.saveState()
    c.setLineWidth(1.2)
    c.circle(ab_col_x + 15, pp_y + 4, 12, stroke=1, fill=0)
    c.restoreState()
    _draw_text_centered(c, str(char["passive_perception"]), ab_col_x + 15, pp_y, size=10)
    _draw_label(c, "Passive Wisdom (Perception)", ab_col_x + 85, pp_y, size=5.5)

    # -- Proficiencies & Languages box --
    prof_box_top = pp_y - 18
    prof_box_h = prof_box_top - margin
    _draw_rounded_rect(c, ab_col_x, margin, left_total_w, prof_box_h, r=4)
    _draw_label(c, "Other Proficiencies & Languages", ab_col_x + left_total_w/2, margin + 3, size=5.5)

    pl_y = prof_box_top - 14
    prof_wrap_w = left_total_w - 12
    lang_str = "Languages: " + ", ".join(char["languages"])
    for line in _wrap_text(lang_str, prof_wrap_w, "Helvetica", 7.5):
        _draw_text_left(c, line, ab_col_x + 6, pl_y, size=7.5)
        pl_y -= 13
    if char["tools"]:
        tools_str = "Tools: " + ", ".join(char["tools"])
        for line in _wrap_text(tools_str, prof_wrap_w, "Helvetica", 7.5):
            _draw_text_left(c, line, ab_col_x + 6, pl_y, size=7.5)
            pl_y -= 13

    # ══════════════════════════════════════════════
    # CENTER COLUMN: Combat + Attacks + Equipment
    # ══════════════════════════════════════════════
    center_x = ab_col_x + left_total_w + 12
    center_w = 175

    # -- AC / Initiative / Speed --
    combat_y = body_top - 10
    box_w = 50
    box_h = 42
    gap = 8
    for i, (val, label) in enumerate([
        (str(char["ac"]), "Armor Class"),
        (_fmt_mod(char["initiative"]), "Initiative"),
        (f"{char['speed']} ft", "Speed"),
    ]):
        bx = center_x + i * (box_w + gap)
        _draw_filled_rounded_rect(c, bx, combat_y - box_h, box_w, box_h, r=6, fill_color=FILL_BG)
        _draw_text_centered(c, val, bx + box_w/2, combat_y - box_h/2 - 2, size=14)
        _draw_label(c, label, bx + box_w/2, combat_y - box_h + 5, size=4.5)

    # -- HP Max --
    hp_top = combat_y - box_h - 10
    hp_h = 42
    _draw_rounded_rect(c, center_x, hp_top - hp_h, center_w, hp_h, r=4)
    _draw_label(c, "Hit Point Maximum", center_x + 48, hp_top - 8, size=5)
    _draw_text_left(c, str(char["hp_max"]), center_x + 88, hp_top - 11, font="Helvetica-Bold", size=11)
    _draw_label(c, "Current Hit Points", center_x + center_w/2, hp_top - hp_h + 4, size=5.5)

    # -- Temp HP --
    thp_top = hp_top - hp_h - 6
    thp_h = 32
    _draw_rounded_rect(c, center_x, thp_top - thp_h, center_w, thp_h, r=4)
    _draw_label(c, "Temporary Hit Points", center_x + center_w/2, thp_top - thp_h + 4, size=5.5)

    # -- Hit Dice + Death Saves --
    hd_top = thp_top - thp_h - 6
    hd_h = 38
    half_w = center_w / 2 - 4

    _draw_rounded_rect(c, center_x, hd_top - hd_h, half_w, hd_h, r=4)
    _draw_label(c, "Total", center_x + 10, hd_top - 8, size=5)
    _draw_text_left(c, char["hit_dice"], center_x + 28, hd_top - 12, size=9)
    _draw_label(c, "Hit Dice", center_x + half_w/2, hd_top - hd_h + 4, size=5.5)

    ds_x = center_x + half_w + 8
    _draw_rounded_rect(c, ds_x, hd_top - hd_h, half_w, hd_h, r=4)
    _draw_label(c, "Death Saves", ds_x + half_w/2, hd_top - hd_h + 4, size=5.5)
    _draw_text_left(c, "S", ds_x + 6, hd_top - 14, size=6)
    _draw_text_left(c, "F", ds_x + 6, hd_top - 26, size=6)
    for i in range(3):
        c.circle(ds_x + 22 + i * 14, hd_top - 11, 4, stroke=1, fill=0)
        c.circle(ds_x + 22 + i * 14, hd_top - 23, 4, stroke=1, fill=0)

    # -- Attacks & Spellcasting --
    atk_top = hd_top - hd_h - 8
    atk_h = 110
    _draw_rounded_rect(c, center_x, atk_top - atk_h, center_w, atk_h, r=4)
    _draw_label(c, "Attacks & Spellcasting", center_x + center_w/2, atk_top - atk_h + 4, size=5.5)

    # Column headers
    th_y = atk_top - 14
    _draw_text_left(c, "Name", center_x + 4, th_y, size=6, color=LABEL_COLOR)
    _draw_text_left(c, "Bonus", center_x + center_w * 0.45 + 2, th_y, size=6, color=LABEL_COLOR)
    _draw_text_left(c, "Damage/Type", center_x + center_w * 0.65 + 2, th_y, size=6, color=LABEL_COLOR)

    for i, atk in enumerate(char["attacks"][:5]):
        _draw_attack_row(c, center_x, th_y - 14 - i * 15, center_w, atk)

    # -- Equipment --
    equip_top = atk_top - atk_h - 8
    equip_h = equip_top - margin
    _draw_rounded_rect(c, center_x, margin, center_w, equip_h, r=4)
    _draw_label(c, "Equipment", center_x + center_w/2, margin + 4, size=5.5)

    eq_y = margin + equip_h - 14
    equip_wrap_w = center_w - 12
    if char["armor"]:
        armor_str = f"Armor: {char['armor']}  AC: {char['ac']}"
        lines = _wrap_text(armor_str, equip_wrap_w, "Helvetica-Bold", 7.5)
        for line in lines:
            _draw_text_left(c, line, center_x + 6, eq_y, font="Helvetica-Bold", size=7.5)
            eq_y -= 12

    for item in char["equipment"]:
        if eq_y < margin + 16:
            break
        text = f"- {item}"
        lines = _wrap_text(text, equip_wrap_w, "Helvetica", 7)
        for line in lines:
            if eq_y < margin + 16:
                break
            _draw_text_left(c, line, center_x + 6, eq_y, size=7)
            eq_y -= 11

    # ══════════════════════════════════════════════
    # RIGHT COLUMN: Personality + Features
    # ══════════════════════════════════════════════
    right_x = center_x + center_w + 10
    right_w = W - margin - right_x

    personality = char.get("personality", {})
    pers_fields = [
        ("Personality Traits", personality.get("traits", "")),
        ("Ideals", personality.get("ideals", "")),
        ("Bonds", personality.get("bonds", "")),
        ("Flaws", personality.get("flaws", "")),
    ]

    pers_top = body_top - 10
    box_h_pers = 64
    pers_gap = 5
    pers_wrap_w = right_w - 12
    for i, (label, val) in enumerate(pers_fields):
        by = pers_top - i * (box_h_pers + pers_gap)
        _draw_rounded_rect(c, right_x, by - box_h_pers, right_w, box_h_pers, r=4)
        _draw_label(c, label, right_x + right_w/2, by - box_h_pers + 4, size=5.5)
        if val:
            lines = _wrap_text(str(val), pers_wrap_w, "Helvetica", 7)
            max_lines = int((box_h_pers - 24) / 9)
            for j, line in enumerate(lines[:max_lines]):
                _draw_text_left(c, line, right_x + 6, by - 14 - j * 9, size=7)

    # -- Features & Traits --
    feat_top = pers_top - 4 * (box_h_pers + pers_gap) - 6
    feat_h = feat_top - margin
    _draw_rounded_rect(c, right_x, margin, right_w, feat_h, r=4)
    _draw_label(c, "Features & Traits", right_x + right_w/2, margin + 4, size=5.5)

    fy = margin + feat_h - 14
    feat_wrap_w = right_w - 12
    if char.get("subclass"):
        detail = char.get("subclass_detail", "")
        text = f"{char['subclass']} ({detail})" if detail else char["subclass"]
        for line in _wrap_text(text, feat_wrap_w, "Helvetica-Bold", 7.5):
            _draw_text_left(c, line, right_x + 6, fy, font="Helvetica-Bold", size=7.5)
            fy -= 12
    if char.get("pact_boon"):
        for line in _wrap_text(char["pact_boon"], feat_wrap_w, "Helvetica-Bold", 7.5):
            _draw_text_left(c, line, right_x + 6, fy, font="Helvetica-Bold", size=7.5)
            fy -= 12

    for feat in char.get("features", []):
        if fy < margin + 16:
            break
        text = f"- {feat}"
        lines = _wrap_text(text, feat_wrap_w, "Helvetica", 6.5)
        for line in lines:
            if fy < margin + 16:
                break
            _draw_text_left(c, line, right_x + 6, fy, size=6.5)
            fy -= 11


# ─── PAGE 2: Character details / backstory ───────────────────────────

def render_page2(c, char):
    margin = 28
    top = H - 28

    c.setLineWidth(0.8)
    c.setStrokeColor(DARK)

    # Header
    _draw_text_left(c, char["name"], margin + 10, top - 15, font="Helvetica-Bold", size=16)

    # Appearance fields
    app = char.get("appearance", {})
    app_y = top - 45
    app_fields = [
        ("Age", app.get("age", "")),
        ("Height", app.get("height", "")),
        ("Weight", app.get("weight", "")),
        ("Eyes", app.get("eyes", "")),
        ("Skin", app.get("skin", "")),
        ("Hair", app.get("hair", "")),
    ]
    field_w = (W - 2 * margin) / 3
    for i, (label, val) in enumerate(app_fields):
        row = i // 3
        col = i % 3
        fx = margin + col * field_w
        fy = app_y - row * 22
        c.line(fx, fy, fx + field_w - 10, fy)
        _draw_text_left(c, str(val), fx + 2, fy + 3, size=9)
        _draw_label(c, label, fx + 30, fy - 8, size=6)

    sections = char.get("sections", {})

    # Two-column layout
    col_w = (W - 2 * margin - 15) / 2
    box_top = app_y - 55

    # Backstory (top left - small box)
    box_h_top = 190
    _draw_rounded_rect(c, margin, box_top - box_h_top, col_w, box_h_top, r=4)
    _draw_label(c, "Character Backstory", margin + col_w/2, box_top - box_h_top + 4, size=6)
    backstory = sections.get("Backstory", "")
    if backstory:
        lines = _wrap_section(backstory, col_w - 12)
        ly = box_top - 16
        for line in lines:
            if ly < box_top - box_h_top + 14:
                break
            if line == "":
                ly -= 6
                continue
            _draw_text_left(c, line, margin + 6, ly, size=8)
            ly -= 13

    # Allies (top right - small box, unchanged)
    allies_x = margin + col_w + 15
    _draw_rounded_rect(c, allies_x, box_top - box_h_top, col_w, box_h_top, r=4)
    _draw_label(c, "Allies & Organizations", allies_x + col_w/2, box_top - box_h_top + 4, size=6)
    allies_text = sections.get("Allies and Organizations", sections.get("Allies", ""))
    if allies_text:
        lines = _wrap_section(allies_text, col_w - 12)
        ly = box_top - 16
        for line in lines:
            if ly < box_top - box_h_top + 14:
                break
            if line == "":
                ly -= 6  # paragraph spacing
                continue
            _draw_text_left(c, line, allies_x + 6, ly, size=8)
            ly -= 13

    # Combat Tactics (bottom left - big box)
    big_top = box_top - box_h_top - 12
    big_h = big_top - margin
    _draw_rounded_rect(c, margin, margin, col_w, big_h, r=4)
    _draw_label(c, "Combat Tactics", margin + col_w/2, margin + 4, size=6)
    combat_tactics = sections.get("Combat Tactics", "")
    if combat_tactics:
        lines = _wrap_section(combat_tactics, col_w - 12)
        ly = margin + big_h - 16
        for line in lines:
            if ly < margin + 14:
                break
            if line == "":
                ly -= 6
                continue
            _draw_text_left(c, line, margin + 6, ly, size=8)
            ly -= 13

    # Non-Combat Tactics (bottom right - big box)
    _draw_rounded_rect(c, allies_x, margin, col_w, big_h, r=4)
    _draw_label(c, "Non-Combat Tactics", allies_x + col_w/2, margin + 4, size=6)
    noncombat_tactics = sections.get("Non-Combat Tactics", "")
    if noncombat_tactics:
        lines = _wrap_section(noncombat_tactics, col_w - 12)
        ly = margin + big_h - 16
        for line in lines:
            if ly < margin + 14:
                break
            if line == "":
                ly -= 6
                continue
            _draw_text_left(c, line, allies_x + 6, ly, size=8)
            ly -= 13


# ─── PAGE 3: Spellcasting ────────────────────────────────────────────

def render_page3(c, char):
    sc = char.get("spellcasting")
    if not sc:
        return

    margin = 28
    top = H - 28

    c.setLineWidth(0.8)
    c.setStrokeColor(DARK)

    # Header
    header_y = top - 35
    _draw_text_left(c, char["class"], margin + 10, header_y + 8, font="Helvetica-Bold", size=14)
    _draw_label(c, "Spellcasting Class", margin + 55, header_y - 4, size=5.5)

    # Spell info boxes
    info_x = margin + 160
    for i, (val, label) in enumerate([
        (sc["ability"].upper(), "Spellcasting Ability"),
        (str(sc["save_dc"]), "Spell Save DC"),
        (_fmt_mod(sc["attack_bonus"]), "Spell Attack Bonus"),
    ]):
        bx = info_x + i * 115
        _draw_filled_rounded_rect(c, bx, header_y - 5, 100, 32, r=6, fill_color=FILL_BG)
        _draw_text_centered(c, val, bx + 50, header_y + 5, size=14)
        _draw_label(c, label, bx + 50, header_y - 2, size=4.5)

    # Spell sections layout
    body_top = header_y - 22
    col_w = (W - 2 * margin - 20) / 3
    cols_x = [margin, margin + col_w + 10, margin + 2 * (col_w + 10)]

    cantrips = sc.get("cantrips", [])
    spells = sc.get("spells", {})  # dict keyed by level (int)
    slots = sc.get("slots", {})
    slots_per_level = sc.get("slots_per_level", {})
    slot_level = slots.get("level", 1) if isinstance(slots, dict) else 1
    slot_total = slots.get("total", 0) if isinstance(slots, dict) else 0

    def _slots_for_level(lvl):
        """Return slot count for a given spell level."""
        # Per-level slots (full casters) take priority
        if slots_per_level:
            return slots_per_level.get(lvl, 0)
        # Pact magic: all slots at one level
        return slot_total if lvl == slot_level else 0

    # -- Column 1: Cantrips, Level 1, Level 2 --
    cy = body_top
    cy = _draw_spell_section(c, cols_x[0], cy, col_w, "0", "Cantrips",
                              cantrips, None, None, prepared=False, max_lines=8)

    cy -= 8
    cy = _draw_spell_section(c, cols_x[0], cy, col_w, "1", None,
                              spells.get(1, []), _slots_for_level(1), slot_level, prepared=True, max_lines=10)

    cy -= 8
    cy = _draw_spell_section(c, cols_x[0], cy, col_w, "2", None,
                              spells.get(2, []), _slots_for_level(2), slot_level, prepared=True, max_lines=10)

    # -- Column 2: Level 3, 4, 5 --
    cy2 = body_top
    for lvl in [3, 4, 5]:
        cy2 = _draw_spell_section(c, cols_x[1], cy2, col_w, str(lvl), None,
                                    spells.get(lvl, []), _slots_for_level(lvl), slot_level, prepared=True, max_lines=10)
        cy2 -= 8

    # -- Column 3: Level 6, 7, 8, 9 --
    cy3 = body_top
    for lvl in [6, 7, 8, 9]:
        cy3 = _draw_spell_section(c, cols_x[2], cy3, col_w, str(lvl), None,
                                    spells.get(lvl, []), _slots_for_level(lvl), slot_level, prepared=True, max_lines=8)
        cy3 -= 8


def _draw_spell_section(c, x, top_y, w, level_num, alt_label, spells, slots_total, slots_level,
                          prepared=True, max_lines=10):
    """Draw a spell level section. Returns the y position after the section."""
    c.saveState()
    c.setStrokeColor(DARK)
    c.setLineWidth(0.8)

    # Level number badge
    badge_w, badge_h = 22, 16
    c.setFillColor(DARK)
    c.roundRect(x, top_y - badge_h, badge_w, badge_h, 3, stroke=1, fill=1)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 10)
    c.drawCentredString(x + badge_w/2, top_y - badge_h + 4, str(level_num))
    c.restoreState()

    # Label / slots
    label_x = x + badge_w + 6
    if alt_label:
        _draw_label(c, alt_label, label_x + 20, top_y - badge_h + 4, size=6)
    elif slots_total and slots_total > 0:
        _draw_text_left(c, f"Slots: {slots_total}", label_x, top_y - badge_h + 4, size=7, color=LABEL_COLOR)
        for i in range(slots_total):
            c.circle(label_x + 40 + i * 14, top_y - badge_h + 7, 5, stroke=1, fill=0)

    # Spell lines
    line_y = top_y - badge_h - 10
    for spell in spells:
        if prepared:
            c.saveState()
            c.setFillColor(DARK)
            c.circle(x + 8, line_y + 4, 3, stroke=1, fill=1)
            c.restoreState()
            _draw_text_left(c, spell, x + 16, line_y, size=8)
        else:
            _draw_text_left(c, spell, x + 8, line_y, size=8)

        # Draw underline beneath the text
        c.saveState()
        c.setStrokeColor(LIGHT_GRAY)
        c.setLineWidth(0.3)
        c.line(x + 4, line_y - 3, x + w - 4, line_y - 3)
        c.restoreState()
        line_y -= 18

    # Blank lines
    remaining = max_lines - len(spells)
    for _ in range(remaining):
        c.saveState()
        c.setStrokeColor(LIGHT_GRAY)
        c.setLineWidth(0.3)
        c.line(x + 4, line_y - 3, x + w - 4, line_y - 3)
        c.restoreState()
        line_y -= 18

    return line_y


# ─── Main render function ────────────────────────────────────────────

def render_pdf(char, output_path):
    """Render a full character sheet PDF."""
    c = canvas.Canvas(str(output_path), pagesize=letter)

    render_page1(c, char)
    c.showPage()

    render_page2(c, char)
    c.showPage()

    if char.get("spellcasting"):
        render_page3(c, char)
        c.showPage()

    c.save()
    return output_path
