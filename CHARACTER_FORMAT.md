# D&D 5e Character Markdown Format

Generate a character file using this exact YAML frontmatter structure. The file must start and end the frontmatter with `---`. Everything below the closing `---` is free-form markdown for backstory, notes, etc.

## Required YAML fields

```yaml
---
name: "Character Name"
player: "Player Name"
race: "Race (Subrace)"         # e.g. "Human (Variant)", "Half-Elf", "Tiefling"
class: "Class Level"           # e.g. "Warlock 4", "Fighter 5/Wizard 2"
subclass: "Subclass Name"      # e.g. "The Great Old One", "Battle Master"
background: "Background"       # e.g. "Sage", "Criminal", "Noble"
alignment: "Alignment"         # e.g. "Chaotic Good", "Lawful Neutral"
level: 4                       # total character level (integer)
xp: 0                         # experience points (integer)

# Optional, class-specific
pact_boon: ""                  # Warlock only: "Pact of the Tome", "Pact of the Blade", etc.

abilities:
  str: 10                      # raw scores, integers only
  dex: 10
  con: 10
  int: 10
  wis: 10
  cha: 10

hp:
  max: 10                      # max hit points (integer)
  hit_dice: "4d8"              # e.g. "4d8", "5d10", "3d6+2d8"

ac: 10                         # armor class (integer)
armor: "Leather"               # armor name, or "" if none
shield: false                  # true/false
speed: 30                      # base speed in feet (integer)
initiative: "+1"               # should equal DEX modifier

proficiencies:
  saves: [wis, cha]            # list from: str, dex, con, int, wis, cha
  skills:                      # list of skill names, use these exact keys:
    # acrobatics, animal_handling, arcana, athletics, deception, history,
    # insight, intimidation, investigation, medicine, nature, perception,
    # performance, persuasion, religion, sleight_of_hand, stealth, survival
    - deception
    - persuasion
  languages: [Common, Elvish]  # list of language names
  tools: [Thieves' tools]      # list of tool proficiencies

attacks:                        # up to 5 entries
  - name: "Longsword"
    bonus: "+5"                 # attack bonus (string with +/-)
    damage: "1d8+3 slashing"   # damage string
  - name: "Handaxe"
    bonus: "+5"
    damage: "1d6+3 slashing"

spellcasting:                   # omit entirely for non-casters
  ability: cha                  # one of: str, dex, con, int, wis, cha
  save_dc: 14                  # 8 + proficiency + ability modifier
  attack_bonus: "+6"           # proficiency + ability modifier

  # Slot info. Use pact_slots for Warlocks, slots for other casters.
  pact_slots:                  # Warlock pact magic
    level: 3                   # slot level
    total: 2                   # number of slots
    recovery: Short Rest       # optional note
  # slots:                     # Full casters use this instead
  #   level: 3                 # highest slot level
  #   total: 4                 # total slots (simplified)

  # ── Cantrips ──
  # Group cantrips by source. Any key ending in _cantrips is collected.
  class_cantrips:              # e.g. warlock_cantrips, wizard_cantrips
    - Fire Bolt
    - Mage Hand
  # Optional additional cantrip sources:
  # pact_of_the_tome_cantrips:
  #   - Guidance
  # magic_initiate_wizard_cantrips:
  #   - Message

  # ── Spells ──
  # Group spells by source. Each source is a dict keyed by spell level.
  # All sources are merged by level on the PDF spell sheet.
  class_prepared_spells:       # e.g. warlock_prepared_spells, wizard_prepared_spells
    1:
      - Hex
      - Shield
    2:
      - Misty Step
      - Hold Person
    3:
      - Fireball

  # Optional additional spell sources:
  # subclass_always_prepared:  # e.g. great_old_one_always_prepared
  #   1:
  #     - Dissonant Whispers
  # book_of_shadows_rituals:
  #   1:
  #     - Find Familiar
  # magic_initiate_wizard_spell:
  #   1:
  #     - Shield
  #   note: "1 free casting per Long Rest"

  # Item-based spells (flat list, excluded from spell sheet):
  # staff_of_defense_spells:
  #   - "Mage Armor: 1 charge"
  #   - "Shield: 2 charges"

features:                       # class features, racial traits, feats
  - "Darkvision (60 ft)"
  - "Feat: War Caster"
  - "Invocation: Agonizing Blast"

equipment:                      # list of items
  - Leather armor
  - Longsword
  - Explorer's pack
  - "Component pouch"

appearance:
  age: "28"
  height: "5'10\""
  weight: "170 lbs"
  eyes: "Green"
  skin: "Pale"
  hair: "Black"

personality:
  traits: "I always have a plan for what to do when things go wrong."
  ideals: "Freedom. Everyone should be free to pursue their own livelihood."
  bonds: "I owe everything to my mentor."
  flaws: "I can't resist a pretty face."
---

## Backstory

Write character backstory here in free-form markdown.

## Allies and Organizations

Party members and organizational affiliations.

## Combat Tactics

Combat tactics and strategies (spells, attacks, positioning).

## Non-Combat Tactics

Social, exploration, and utility tactics.

## Notes

Session notes, future plans, etc.
```

## Rules

1. All ability scores are raw integers (not modifiers).
2. Skill names in proficiencies use underscores: `sleight_of_hand`, `animal_handling`.
3. Save proficiencies use lowercase abbreviations: `str`, `dex`, `con`, `int`, `wis`, `cha`.
4. Cantrips: any key ending in `_cantrips` under `spellcasting` is collected. Group by source (e.g. `warlock_cantrips`, `pact_of_the_tome_cantrips`).
5. Spells: any key under `spellcasting` that is a dict with numeric level keys is collected and merged by level. Group by source (e.g. `warlock_prepared_spells`, `great_old_one_always_prepared`). Non-numeric keys like `note` inside a spell source are ignored.
6. Item-based spell lists (flat lists that don't end in `_cantrips`, e.g. `staff_of_defense_spells`) are excluded from the PDF spell sheet.
7. The `spellcasting` block should be omitted entirely for non-caster classes.
8. All string values with special characters (colons, quotes) should be wrapped in double quotes.
9. The `initiative` field should match the DEX modifier.
10. The `save_dc` should equal 8 + proficiency bonus + spellcasting ability modifier.
