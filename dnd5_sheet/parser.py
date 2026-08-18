"""Parse a D&D 5e character markdown file with YAML frontmatter."""

import re
import yaml
from pathlib import Path


# D&D 5e skill -> ability mapping
SKILL_ABILITIES = {
    "acrobatics": "dex",
    "animal_handling": "wis",
    "arcana": "int",
    "athletics": "str",
    "deception": "cha",
    "history": "int",
    "insight": "wis",
    "intimidation": "cha",
    "investigation": "int",
    "medicine": "wis",
    "nature": "int",
    "perception": "wis",
    "performance": "cha",
    "persuasion": "cha",
    "religion": "int",
    "sleight_of_hand": "dex",
    "stealth": "dex",
    "survival": "wis",
}

# Display names for skills
SKILL_DISPLAY = {
    "acrobatics": "Acrobatics",
    "animal_handling": "Animal Handling",
    "arcana": "Arcana",
    "athletics": "Athletics",
    "deception": "Deception",
    "history": "History",
    "insight": "Insight",
    "intimidation": "Intimidation",
    "investigation": "Investigation",
    "medicine": "Medicine",
    "nature": "Nature",
    "perception": "Perception",
    "performance": "Performance",
    "persuasion": "Persuasion",
    "religion": "Religion",
    "sleight_of_hand": "Sleight of Hand",
    "stealth": "Stealth",
    "survival": "Survival",
}

# Ordered list of all skills for the character sheet
SKILL_ORDER = [
    "acrobatics", "animal_handling", "arcana", "athletics",
    "deception", "history", "insight", "intimidation",
    "investigation", "medicine", "nature", "perception",
    "performance", "persuasion", "religion", "sleight_of_hand",
    "stealth", "survival",
]

ABILITY_ORDER = ["str", "dex", "con", "int", "wis", "cha"]

ABILITY_DISPLAY = {
    "str": "Strength",
    "dex": "Dexterity",
    "con": "Constitution",
    "int": "Intelligence",
    "wis": "Wisdom",
    "cha": "Charisma",
}


def modifier(score):
    """Calculate ability modifier from score."""
    return (score - 10) // 2


def proficiency_bonus(level):
    """Calculate proficiency bonus from level."""
    return (level - 1) // 4 + 2


def parse_character(filepath):
    """Parse a character markdown file and return structured data + warnings."""
    path = Path(filepath)
    content = path.read_text(encoding="utf-8")

    # Split YAML frontmatter from markdown body
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)", content, re.DOTALL)
    if not match:
        raise ValueError(f"No YAML frontmatter found in {filepath}")

    yaml_text = match.group(1)
    body_text = match.group(2)

    data = yaml.safe_load(yaml_text)
    warnings = []

    # Compute derived values
    level = data.get("level", 1)
    prof = proficiency_bonus(level)
    abilities = data.get("abilities", {})

    # Build computed character dict
    char = {
        "raw": data,
        "body": body_text,
        "name": data.get("name", "Unknown"),
        "player": data.get("player", ""),
        "race": data.get("race", ""),
        "class": data.get("class", ""),
        "subclass": data.get("subclass", ""),
        "subclass_detail": data.get("draconic_theme", ""),  # e.g. "Fire" for Draconic Sorcery
        "pact_boon": data.get("pact_boon", ""),
        "background": data.get("background", ""),
        "alignment": data.get("alignment", ""),
        "xp": data.get("xp", 0),
        "level": level,
        "proficiency_bonus": prof,
    }

    # Abilities + modifiers
    char["abilities"] = {}
    for ab in ABILITY_ORDER:
        score = abilities.get(ab, 10)
        mod = modifier(score)
        char["abilities"][ab] = {"score": score, "modifier": mod}

    # HP
    hp_data = data.get("hp", {})
    char["hp_max"] = hp_data.get("max", 0)
    char["hit_dice"] = hp_data.get("hit_dice", "")

    # Combat
    char["ac"] = data.get("ac", 10)
    char["armor"] = data.get("armor", "")
    char["shield"] = data.get("shield", False)
    char["speed"] = data.get("speed", 30)
    char["initiative"] = char["abilities"]["dex"]["modifier"]

    # Check explicit initiative (feats like Alert can add bonuses, so only warn if lower than DEX mod)
    init_str = str(data.get("initiative", ""))
    if init_str:
        explicit_init = int(init_str.replace("+", ""))
        char["initiative"] = explicit_init  # trust the player's value
        if explicit_init < char["abilities"]["dex"]["modifier"]:
            warnings.append(
                f"Initiative: you wrote {explicit_init}, but DEX modifier alone is {char['abilities']['dex']['modifier']}"
            )

    # Saving throws
    save_profs = data.get("proficiencies", {}).get("saves", [])
    char["saves"] = {}
    for ab in ABILITY_ORDER:
        mod = char["abilities"][ab]["modifier"]
        is_prof = ab in save_profs
        total = mod + (prof if is_prof else 0)
        char["saves"][ab] = {"total": total, "proficient": is_prof}

    # Skills
    skill_profs = [s.lower().replace(" ", "_") for s in data.get("proficiencies", {}).get("skills", [])]
    char["skills"] = {}
    for skill in SKILL_ORDER:
        ab = SKILL_ABILITIES[skill]
        mod = char["abilities"][ab]["modifier"]
        is_prof = skill in skill_profs
        total = mod + (prof if is_prof else 0)
        char["skills"][skill] = {
            "total": total,
            "proficient": is_prof,
            "ability": ab,
        }

    # Passive perception
    char["passive_perception"] = 10 + char["skills"]["perception"]["total"]

    # Proficiencies (languages, tools)
    char["languages"] = data.get("proficiencies", {}).get("languages", [])
    char["tools"] = data.get("proficiencies", {}).get("tools", [])

    # Attacks
    char["attacks"] = data.get("attacks", [])

    # Spellcasting
    sc = data.get("spellcasting", {})
    if sc and isinstance(sc, dict):
        spell_ab = sc.get("ability", "")
        spell_mod = char["abilities"].get(spell_ab, {}).get("modifier", 0) if spell_ab else 0
        computed_dc = 8 + prof + spell_mod
        computed_attack = prof + spell_mod

        explicit_dc = sc.get("save_dc")
        if explicit_dc and explicit_dc != computed_dc:
            warnings.append(
                f"Spell Save DC: you wrote {explicit_dc}, computed {computed_dc} (8 + prof {prof} + {spell_ab.upper()} mod {spell_mod})"
            )

        explicit_attack = sc.get("attack_bonus")
        if explicit_attack:
            explicit_val = int(str(explicit_attack).replace("+", ""))
            if explicit_val != computed_attack:
                warnings.append(
                    f"Spell Attack Bonus: you wrote +{explicit_val}, computed +{computed_attack} (prof {prof} + {spell_ab.upper()} mod {spell_mod})"
                )

        # Collect cantrips and spells from all sources
        # Metadata keys that are not spell/cantrip sources
        _meta_keys = {"ability", "save_dc", "attack_bonus", "pact_slots", "slots",
                      "spell_slots", "sorcery_points", "metamagic", "note"}

        all_cantrips = []
        spells_by_level = {}

        # Legacy format support: flat "cantrips" and "spells" keys
        if "cantrips" in sc:
            all_cantrips.extend(sc["cantrips"])
        legacy_spells = sc.get("spells", None)
        if legacy_spells is not None:
            if isinstance(legacy_spells, list):
                spells_by_level.setdefault(1, []).extend(legacy_spells)
            elif isinstance(legacy_spells, dict):
                for k, v in legacy_spells.items():
                    try:
                        spells_by_level.setdefault(int(k), []).extend(v)
                    except (ValueError, TypeError):
                        pass

        # New source-based format: scan all keys
        for key, val in sc.items():
            if key in _meta_keys or key in ("cantrips", "spells"):
                continue
            if key.endswith("_cantrips"):
                # Cantrip source (list of strings)
                if isinstance(val, list):
                    all_cantrips.extend(val)
            elif isinstance(val, dict):
                # Spell source dict: numeric keys = spell levels, skip "note" etc.
                for lvl_key, spell_list in val.items():
                    try:
                        lvl = int(lvl_key)
                    except (ValueError, TypeError):
                        continue  # skip non-numeric keys like "note"
                    if isinstance(spell_list, list):
                        spells_by_level.setdefault(lvl, []).extend(spell_list)
            # Flat lists that don't end in _cantrips (e.g. staff_of_defense_spells)
            # are excluded from the spell sheet per user preference

        # Slots: support pact_slots (warlock), spell_slots (full caster), or slots (legacy)
        slots_data = sc.get("pact_slots", sc.get("slots", {}))

        # Per-level slot counts for full casters: {1: {total: 4}, 2: {total: 3}, ...}
        spell_slots_raw = sc.get("spell_slots", {})
        slots_per_level = {}
        if isinstance(spell_slots_raw, dict):
            for lvl_key, lvl_val in spell_slots_raw.items():
                try:
                    lvl = int(lvl_key)
                    if isinstance(lvl_val, dict):
                        slots_per_level[lvl] = lvl_val.get("total", 0)
                    elif isinstance(lvl_val, (int, float)):
                        slots_per_level[lvl] = int(lvl_val)
                except (ValueError, TypeError):
                    continue

        char["spellcasting"] = {
            "ability": spell_ab,
            "ability_display": ABILITY_DISPLAY.get(spell_ab, spell_ab),
            "save_dc": explicit_dc or computed_dc,
            "attack_bonus": computed_attack,
            "slots": slots_data,
            "slots_per_level": slots_per_level,
            "cantrips": all_cantrips,
            "spells": spells_by_level,
        }
    else:
        char["spellcasting"] = None

    # Features
    char["features"] = data.get("features", [])

    # Equipment
    char["equipment"] = data.get("equipment", [])

    # Appearance
    char["appearance"] = data.get("appearance", {})

    # Personality
    char["personality"] = data.get("personality", {})

    # Body sections
    char["sections"] = parse_body_sections(body_text)

    return char, warnings


def parse_body_sections(body):
    """Parse markdown body into named sections."""
    sections = {}
    current_heading = None
    current_lines = []

    for line in body.split("\n"):
        heading_match = re.match(r"^##\s+(.+)", line)
        if heading_match:
            if current_heading:
                sections[current_heading] = "\n".join(current_lines).strip()
            current_heading = heading_match.group(1).strip()
            current_lines = []
        else:
            current_lines.append(line)

    if current_heading:
        sections[current_heading] = "\n".join(current_lines).strip()

    return sections


def fix_character(filepath):
    """Re-compute derived values and update the YAML frontmatter in place."""
    path = Path(filepath)
    content = path.read_text(encoding="utf-8")

    match = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)", content, re.DOTALL)
    if not match:
        raise ValueError(f"No YAML frontmatter found in {filepath}")

    data = yaml.safe_load(match.group(1))
    body = match.group(2)

    level = data.get("level", 1)
    prof = proficiency_bonus(level)
    abilities = data.get("abilities", {})

    # Fix initiative only if it's lower than DEX mod (feats can add bonuses)
    dex_mod = modifier(abilities.get("dex", 10))
    init_str = str(data.get("initiative", ""))
    explicit_init = int(init_str.replace("+", "")) if init_str else dex_mod
    if explicit_init < dex_mod:
        data["initiative"] = f"+{dex_mod}" if dex_mod >= 0 else str(dex_mod)

    # Fix spellcasting
    sc = data.get("spellcasting", {})
    if sc and isinstance(sc, dict):
        spell_ab = sc.get("ability", "")
        spell_mod = modifier(abilities.get(spell_ab, 10)) if spell_ab else 0
        sc["save_dc"] = 8 + prof + spell_mod
        sc["attack_bonus"] = f"+{prof + spell_mod}"

    # Write back
    yaml_out = yaml.dump(data, default_flow_style=False, allow_unicode=True, sort_keys=False)
    new_content = f"---\n{yaml_out}---\n{body}"
    path.write_text(new_content, encoding="utf-8")

    return data
