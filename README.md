# dnd5-sheet

Generate printable D&D 5e character sheet PDFs from markdown files. Write your character in a `.md` file with YAML frontmatter for stats and free-form markdown for backstory and tactics. The script produces a 3-page PDF that mimics the official Wizards of the Coast layout.

**Page 1** - Abilities, saves, skills, combat stats, attacks, equipment, personality, features.
**Page 2** - Appearance, backstory, allies, combat tactics, non-combat tactics.
**Page 3** - Spellcasting (only generated for casters).

## Install

Requires Python 3.9+.

```bash
pip install .
```

Or without installing:

```bash
pip install reportlab pyyaml
python dnd5_sheet.py <character>.md
```

## Usage

```bash
# Generate PDF (outputs <character>.pdf next to the .md file)
dnd5-sheet Dorian_Valcor_level5.md

# Custom output path
dnd5-sheet Dorian_Valcor_level5.md -o dorian.pdf

# Validate only (no PDF generated)
dnd5-sheet Dorian_Valcor_level5.md --validate-only

# Auto-fix computed values (initiative, spell save DC, attack bonus)
dnd5-sheet Dorian_Valcor_level5.md --fix
```

The script validates computed values (ability modifiers, proficiency bonus, spell save DC, spell attack bonus, initiative) and warns if your numbers don't match. `--fix` rewrites the YAML with corrected values.

## Character file format

Each character is a `.md` file. YAML frontmatter between `---` markers holds structured data. Everything after the closing `---` is free-form markdown organized by `##` headings.

### YAML frontmatter

```yaml
---
name: "Character Name"
player: "Player Name"
race: "Human (Variant)"
class: "Warlock"
subclass: "The Great Old One"
background: "Sage"
alignment: "Neutral Good"
level: 5
xp: 0

# Optional, class-specific
pact_boon: "Pact of the Tome"

abilities:
  str: 8
  dex: 13
  con: 15
  int: 10
  wis: 12
  cha: 18

hp:
  max: 50
  hit_dice: 5d8

ac: 15
armor: "Mage Armor (Staff of Defense)"
shield: false
speed: 30
initiative: "+1"               # should equal DEX modifier

proficiencies:
  saves: [wis, cha]
  skills:
    - arcana
    - deception
    - history
    - investigation
  languages: [Common, Draconic, Infernal]
  tools: [Calligrapher's Supplies]

attacks:
  - name: "Eldritch Blast (2 beams)"
    bonus: "+7"
    damage: "1d10+4 force"
  - name: "Light Crossbow"
    bonus: "+4"
    damage: "1d8+1 piercing"
---
```

### Spellcasting

Omit the entire `spellcasting` block for non-casters. For non-casters you can also write `spellcasting: none`.

Cantrips and spells are grouped by **source** so you can track where each one comes from (class, subclass, feat, item, etc.). The PDF merges everything by level for display.

```yaml
spellcasting:
  ability: cha
  save_dc: 15
  attack_bonus: "+7"

  # -- Slots --
  # Use pact_slots for Warlocks:
  pact_slots:
    level: 3
    total: 2
    recovery: Short Rest
  # Use slots for full casters:
  # slots:
  #   level: 3
  #   total: 4

  # -- Cantrips --
  # Any key ending in _cantrips is collected.
  warlock_cantrips:
    - Eldritch Blast
    - Mage Hand
    - Mind Sliver

  pact_of_the_tome_cantrips:
    - Guidance
    - Minor Illusion
    - Prestidigitation

  magic_initiate_wizard_cantrips:
    - Message
    - Ray of Frost

  # -- Spells --
  # Any key that is a dict with numeric level keys is collected.
  # All sources are merged by level on the PDF.
  warlock_prepared_spells:
    1:
      - Hex
    2:
      - Misty Step
      - Suggestion
      - Invisibility
    3:
      - Hypnotic Pattern
      - Fly

  great_old_one_always_prepared:
    1:
      - Dissonant Whispers
      - Tasha's Hideous Laughter
    2:
      - Detect Thoughts
      - Phantasmal Force
    3:
      - Clairvoyance
      - Hunger of Hadar

  book_of_shadows_rituals:
    1:
      - Find Familiar
      - Comprehend Languages

  magic_initiate_wizard_spell:
    1:
      - Shield
    note: "Always prepared. 1 free casting per Long Rest."

  # -- Item spells (excluded from spell sheet) --
  # Flat lists that don't end in _cantrips are not rendered on page 3.
  staff_of_defense_spells:
    - "Mage Armor: 1 charge"
    - "Shield: 2 charges"
```

**Naming convention**: name your keys however you like. The script uses two rules to decide what to collect:

- Keys ending in `_cantrips` -> merged into the cantrips list
- Keys that are dicts with numeric level keys (1, 2, 3...) -> merged into spells by level
- Everything else under `spellcasting` (flat lists, metadata keys) is ignored on the spell sheet

### Other fields

```yaml
features:
  - "Feat: War Caster"
  - "Invocation: Agonizing Blast"
  - "Awakened Mind"

equipment:
  - Staff of Defense (+1 AC, 5 charges)
  - Book of Shadows
  - Traveler's gear
  - 335 gp

appearance:
  age: "28"
  height: "180cm"
  weight: "81kg"
  eyes: "brown"
  skin: "white"
  hair: "black"

personality:
  traits: "Curiosity drives me to investigate mysteries others would leave untouched."
  ideals: "Knowledge. Understanding the truth is worth pursuing."
  bonds: "I cannot abandon those who place their trust in me."
  flaws: "I often pursue answers beyond the point where caution would advise me to stop."
```

### Markdown body

After the closing `---`, use `##` headings to organize free-form content. The following headings are recognized and placed into specific boxes on page 2:

```markdown
## Backstory

Free-form text about the character's history.

## Allies and Organizations

Party members, factions, contacts.

## Combat Tactics

How the character fights: spell priorities, positioning, combos.

## Non-Combat Tactics

Social strategies, exploration tools, utility spells.

## Notes

Session notes, level-up plans, DM rulings, anything else.
```

## Rules for the YAML

1. Ability scores are raw integers, not modifiers.
2. Skill names use underscores: `sleight_of_hand`, `animal_handling`.
3. Save proficiencies use lowercase abbreviations: `str`, `dex`, `con`, `int`, `wis`, `cha`.
4. Wrap strings containing colons or quotes in double quotes.
5. `initiative` should match the DEX modifier. Use `--fix` to auto-correct.
6. `save_dc` should equal 8 + proficiency bonus + spellcasting ability modifier.

## Examples

See `Dorian_Valcor_level5.md` (Warlock 5, full caster) and `Askeladd_level5.md` (Fighter 5, no spellcasting) for complete working examples.
