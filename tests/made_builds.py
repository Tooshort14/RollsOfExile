"""Made-up characters for the tests: a caster whose curse sets off two explosions, one with buffs that take Spirit, one with a jewel. All of them are
tests/builds/spark_027.xml with other skills and items."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
SPARK = open(os.path.join(HERE, "builds", "spark_027.xml"), encoding="utf-8").read()


def gem(name, id_, skill, level=18, variant="", on=True):
    return (f'<Gem corruptLevel="0" corrupted="false" count="1" enableGlobal1="true" enableGlobal2="true" enabled="{str(on).lower()}" gemId="Metadata/Items/Gems/{id_}" level="{level}" '
            f'nameSpec="{name}" quality="0" skillId="{skill}" variantId="{variant or name.replace(" ", "")}"/>')


def group(*gems, main=1, sets=(1, 2, 3), on=True):
    """One skill with its support gems. sets: the weapon sets it may be used in."""
    where = " ".join(f'set{n}="{str(n in sets).lower()}"' for n in (1, 2, 3))
    return f'<Skill enabled="{str(on).lower()}" includeInFullDPS="nil" label="" mainActiveSkill="{main}" mainActiveSkillCalcs="{main}" {where} slot="">{"".join(gems)}</Skill>'


def build(*groups, xml=SPARK, main=1, level=90, custom=()):
    """custom: lines that count as if they were on the character."""
    a, b = xml.index(">", xml.index("<SkillSet id=")) + 1, xml.index("</SkillSet>")
    xml = xml[:a] + "".join(groups) + xml[b:]
    xml = xml.replace('mainSocketGroup="1"', f'mainSocketGroup="{main}"', 1).replace(' level="80" ', f' level="{level}" ', 1)
    return xml.replace('<CustomModifierBlock enabled="true" title="Default">', '<CustomModifierBlock enabled="true" title="Default">\n' + "\n".join(custom), 1)


def item(base, *lines, name="Made Thing", own=(), runes=()):
    """A rare the way Path of Building writes it. own: the base's own lines. runes: what is in its sockets, "None" for an empty one."""
    return "\n".join(["Rarity: RARE", name, base, "Item Level: 82", *(["Sockets: " + " ".join("S" * len(runes))] if runes else []), *(f"Rune: {r}" for r in runes), f"Implicits: {len(own)}", *own, *lines])


WEAKNESS = gem("Elemental Weakness", "SkillGemElementalWeakness", "ElementalWeaknessPlayer")
DESPAIR = gem("Despair", "SkillGemDespair", "DespairPlayer")
SPARK_GEM = gem("Spark", "SkillGemSpark", "SparkPlayer")
DOOM = gem("Imminent Doom", "SkillGemImpendingDoomTwoSupport", "SupportImpendingDoomTwoPlayer", 1, "ImpendingDoomTwoSupport")          # explodes when the curse ends
FROGS = gem("Doedre's Undoing", "SkillGemDoedresUndoingSupport", "SupportDoedresUndoingPlayer", 1, "DoedresUndoingSupport")              # explodes on cursed ground
CURSE = build(group(WEAKNESS, DOOM, FROGS, main=2), group(DESPAIR, DOOM, FROGS, main=2), group(SPARK_GEM), custom=("70% reduced Skill Effect Duration",))
