#!/usr/bin/env python3
"""Generate combat-effect contract tests from the generated game data.

For every civ-unique technology with at least one modelled combat effect, and
for every civilization bonus, this script picks a representative unit, decodes
the declared effects with an independent Python implementation of the engine
rules (see TechLogic.shouldApplyEffect / CombatSim.applyBonuses), and emits
literal expected stats into:

  tests/UniqueTechCombatEffects.test.ts
  tests/CivBonusEffects.test.ts

The emitted tests assert CombatSim.applyBonuses produces exactly those stats,
so a regression in effect matching, encoding decode or application fails a
named test instead of slipping through.

Regenerate after `make data` or a dat change:
    .venv311/bin/python utils/generate_effect_tests.py
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from import_game_data import NAME_CONVERSIONS, NON_RANKED_CIVS  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, ".."))

# Attributes the combat sim models. Cost attributes (100-106) are included so
# economy-only civ bonuses still get a contract test.
COMBAT_ATTRS = {0, 5, 8, 9, 10, 11, 12, 15, 20, 24, 25, 63}
# Cost attrs per effect_constants.ts: 100=total (all resources), 103=food,
# 104=wood, 105=gold. (106=stone is not modelled by the engine.)
ALL_MODELLED = COMBAT_ATTRS | {100, 103, 104, 105}

EFF = re.compile(
    r"\{\s*type: (\d+),\s*attribute: (\d+),\s*value: ([\d.-]+),\s*unitId: (-?\d+),\s*class: (-?\d+)(?:,\s*age: (\d+))?,?\s*\}"
)
CLASS_ALIASES = {12: [47], 0: [36, 1, 44]}


def decode_encoded(val):
    # Mirrors TechLogic.decodeEncoded: low byte is a SIGNED amount.
    iv = int(val)
    amt = iv & 0xFF
    if amt >= 128:
        amt -= 256
    return iv >> 8, amt


def parse_effects(body):
    out = []
    for m in EFF.finditer(body):
        typ, attr, val, uid, cls, age = m.groups()
        out.append(
            {
                "type": int(typ),
                "attribute": int(attr),
                "value": float(val),
                "unitId": int(uid),
                "class": int(cls),
                "age": int(age) if age else 1,
            }
        )
    return out


def parse_units():
    src = open(os.path.join(ROOT, "src", "data", "units.ts")).read()
    units = []
    for m in re.finditer(r"^  (\w+): \{(.*?)^  \},", src, re.M | re.S):
        body = m.group(2)
        idm = re.search(r"id: '(\d+)',", body)
        if not idm:
            continue
        u = {"key": m.group(1), "id": idm.group(1)}
        for field in ("class", "hp", "matk", "patk", "marm", "parm", "reload", "range", "speed", "food", "wood", "gold"):
            fm = re.search(rf"{field}: ([\d.-]+),", body)
            u[field] = float(fm.group(1)) if fm else None
        am = re.search(r"accuracy_percent: ([\d.-]+),", body)
        u["accuracy_percent"] = float(am.group(1)) if am else None
        for field in ("armors", "bonuses"):
            rec = {}
            bm = re.search(rf"{field}: \{{(.*?)\}}", body, re.S)
            if bm:
                for kv in re.finditer(r"'?(\d+)'?: ([\d.-]+)", bm.group(1)):
                    rec[int(kv.group(1))] = float(kv.group(2))
            u[field] = rec
        units.append(u)
    return units


def age_of(e):
    return e["age"]


def matches(e, u, all_effects, exceptions=()):
    """Mirror TechLogic.shouldApplyEffect for a single unit (no exceptions)."""
    if age_of(e) > 4:
        return False
    for other in all_effects:
        if (
            other is not e
            and other["attribute"] == e["attribute"]
            and other["type"] == e["type"]
            and other["unitId"] == e["unitId"]
            and other["class"] == e["class"]
            and age_of(other) > age_of(e)
            and age_of(other) <= 4
        ):
            return False
    if e["unitId"] != -1 and str(e["unitId"]) != u["id"]:
        return False
    cls = e["class"]
    if cls != -1:
        if cls != int(u["class"]):
            aliases = CLASS_ALIASES.get(cls, [])
            if int(u["class"]) not in aliases:
                return False
    # Mirrors TechLogic multiplier sanity guard.
    if e["type"] == 5 and (e["value"] > 4 or e["value"] < 0.05):
        return False
    attr = e["attribute"]
    if attr in (3, 130) or e["type"] in (12, 130):
        if (u["range"] or 0) <= 1:
            return False
    # Mirrors TechLogic cost check: per-attribute zero guard; total (100)
    # only rejected when the unit has no cost in any resource.
    if attr == 103 and (u["food"] or 0) == 0:
        return False
    if attr == 104 and (u["wood"] or 0) == 0:
        return False
    if attr == 105 and (u["gold"] or 0) == 0:
        return False
    if attr == 100 and (u["food"] or 0) == 0 and (u["wood"] or 0) == 0 and (u["gold"] or 0) == 0:
        return False
    # Unit-specific effects name their target explicitly, so the encoded-class
    # membership check does not apply to them (mirrors TechLogic.shouldApplyEffect).
    raw_multiplier = e["type"] == 5 and not float(e["value"]).is_integer()
    if e["unitId"] == -1 and attr in (8, 9) and not raw_multiplier:
        enc_cls, _ = decode_encoded(e["value"])
        has_armor = str(enc_cls) in {str(k) for k in u["armors"]}
        matches_base = enc_cls == int(u["class"])
        has_bonus = str(enc_cls) in {str(k) for k in u["bonuses"]}
        if not (has_armor or matches_base or has_bonus):
            return False
        if attr == 9:
            if enc_cls == 3 and (u["patk"] or 0) == 0:
                return False
            if enc_cls == 4 and (u["matk"] or 0) == 0:
                return False
    if e["type"] in (0, 1, 2, 4) and attr == 9 and cls == -1:
        if any(
            other is not e
            and other["attribute"] == 9
            and other["class"] != -1
            for other in all_effects
        ):
            return False
    return True


def apply_effects(u, effects, age=4):
    """Mirror CombatSim.applyBonuses for one unit against one effect list."""
    n = dict(u)
    armors = dict(u["armors"])
    bonuses = dict(u["bonuses"])
    applied = set()
    reload_mult = 1.0
    for e in effects:
        if not matches(e, u, effects):
            continue
        key = f"{e['attribute']}_{e['type']}_{e['value']}"
        if key in applied:
            continue
        applied.add(key)
        val = e["value"]
        attr = e["attribute"]
        if e["type"] == 0:
            if attr == 0:
                n["hp"] = val
            if attr == 11:
                n["accuracy_percent"] = val
            if attr == 100:
                n["food"] = n["wood"] = n["gold"] = val
            if attr == 103:
                n["food"] = val
            if attr == 104:
                n["wood"] = val
            if attr == 105:
                n["gold"] = val
            if attr == 24:
                n["damageResistance"] = val
            if attr == 63:
                n["ignoreArmor"] = val
        elif e["type"] == 4:
            if attr == 0:
                n["hp"] += val
            elif attr == 5:
                if n["speed"] is not None:
                    n["speed"] += val
            elif attr == 100:
                if n["food"] is not None:
                    n["food"] += val
                    n["wood"] += val
                    n["gold"] += val
            elif attr == 103:
                if n["food"] is not None:
                    n["food"] += val
            elif attr == 104:
                if n["wood"] is not None:
                    n["wood"] += val
            elif attr == 105:
                if n["gold"] is not None:
                    n["gold"] += val
            elif attr == 8:
                cls, amt = decode_encoded(val)
                if cls == 3:
                    n["parm"] += amt
                elif cls == 4:
                    n["marm"] += amt
                else:
                    armors[cls] = armors.get(cls, 0) + amt
            elif attr == 9:
                cls, amt = decode_encoded(val)
                if cls == 3:
                    if (n["patk"] or 0) > 0:
                        n["patk"] += amt
                elif cls == 4:
                    if (n["matk"] or 0) > 0:
                        n["matk"] += amt
                else:
                    bonuses[cls] = bonuses.get(cls, 0) + amt
            elif attr == 11:
                if n["accuracy_percent"] is not None:
                    n["accuracy_percent"] += val
            elif attr == 12:
                if n["range"] is not None:
                    n["range"] += val
            elif attr == 25:
                n["poisonDamage"] = int(val) & 0xFF
                n["poisonDuration"] = (int(val) >> 8) & 0xFF
            elif attr == 24:
                n["damageResistance"] = n.get("damageResistance", 0) + val
            elif attr == 63:
                n["ignoreArmor"] = n.get("ignoreArmor", 0) + val
        elif e["type"] == 5:
            if attr == 0:
                n["hp"] *= val
            elif attr == 5:
                if n["speed"] is not None:
                    n["speed"] *= val
            elif attr == 100:
                if n["food"] is not None:
                    n["food"] *= val
                    n["wood"] *= val
                    n["gold"] *= val
            elif attr == 103:
                if n["food"] is not None:
                    n["food"] *= val
            elif attr == 104:
                if n["wood"] is not None:
                    n["wood"] *= val
            elif attr == 105:
                if n["gold"] is not None:
                    n["gold"] *= val
            elif attr == 9:
                if not float(val).is_integer() and 0 < float(val) <= 4:
                    # Raw non-integer type-5 ratio: outgoing damage multiplier
                    n["damageMultiplier"] = n.get("damageMultiplier", 1) * float(val)
                else:
                    cls, amt = decode_encoded(val)
                    if cls == 3:
                        if (n["patk"] or 0) > 0:
                            n["patk"] *= amt
                    elif cls == 4:
                        if (n["matk"] or 0) > 0:
                            n["matk"] *= amt
                    else:
                        bonuses[cls] = bonuses.get(cls, 0) + amt
            elif attr == 10:
                reload_mult *= val
    n["reload"] *= reload_mult
    n["reloadBase"] = (u["reload"] or 0) * reload_mult
    if age >= 2:
        if n["id"] in ("448", "scout_cavalry") and n["matk"] == 3:
            n["matk"] += 2
        if n["id"] in ("751", "eagle_scout") and n["matk"] == 4:
            n["matk"] += 3
    n["armors"] = armors
    n["bonuses"] = bonuses
    return n


def expected_block(u):
    """Literal expectation object for a computed unit state."""
    fields = [
        "hp",
        "matk",
        "patk",
        "marm",
        "parm",
        "reload",
        "range",
        "speed",
        "food",
        "wood",
        "gold",
        "damageMultiplier",
    ]
    parts = []
    for f in fields:
        v = u.get(f)
        if v is not None:
            parts.append(f"{f}: {round(v, 4)}")
    for f in ("accuracy_percent", "poisonDamage", "poisonDuration", "damageResistance", "ignoreArmor"):
        v = u.get(f)
        if v is not None:
            parts.append(f"{f}: {round(v, 4)}")
    armors = {k: v for k, v in u["armors"].items()}
    bonuses = {k: v for k, v in u["bonuses"].items()}
    if armors:
        parts.append("armors: " + json.dumps({str(k): round(v, 4) for k, v in sorted(armors.items())}))
    if bonuses:
        parts.append("bonuses: " + json.dumps({str(k): round(v, 4) for k, v in sorted(bonuses.items())}))
    return "{ " + ", ".join(parts) + " }"


def pick_unit(units, effects):
    for u in units:
        if any(matches(e, u, effects) for e in effects):
            return u
    return None


def unique_tech_cases(units):
    trees = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "dat", "CivTechTrees", "*.json"))):
        stem = os.path.basename(path)[: -len(".json")]
        with open(path) as fh:
            data = json.load(fh)
        nodes = data.get("civ_techs_buildings", []) + data.get("civ_techs_units", [])
        trees[stem] = {n["Node ID"] for n in nodes if n.get("Node Type") in ("Research", "UnitUpgrade", "UniqueTech")}
    stems_of = {}
    for stem, ids in trees.items():
        for tid in ids:
            stems_of.setdefault(tid, set()).add(stem)
    uniq = {tid for tid, stems in stems_of.items() if len(stems) == 1}

    src = open(os.path.join(ROOT, "src", "data", "techs.ts")).read()
    cases, skipped = [], []
    for m in re.finditer(r"^  (\w+): \{(.*?)^  \},", src, re.M | re.S):
        idm = re.search(r"id: (\d+),", m.group(2))
        if not idm:
            continue
        tid = int(idm.group(1))
        if tid not in uniq:
            continue
        stem = next(iter(stems_of[tid]))
        if stem in NON_RANKED_CIVS:
            continue
        civ = NAME_CONVERSIONS.get(stem, stem)
        effects = parse_effects(m.group(2))
        combat = [e for e in effects if e["attribute"] in COMBAT_ATTRS]
        if not combat:
            continue
        unit = pick_unit(units, effects)
        if unit is None:
            skipped.append(f"{tid} {m.group(1)} ({civ}): no unit matches")
            continue
        out = apply_effects(unit, effects)
        cases.append((str(tid), civ, m.group(1), unit["key"], expected_block(out)))
    return cases, skipped


def civ_bonus_cases(units):
    src = open(os.path.join(ROOT, "src", "data", "bonuses.ts")).read()
    cases, skipped = [], []
    for m in re.finditer(r"^  (\w+): \{(.*?)^  \},", src, re.M | re.S):
        civ = m.group(1)
        effects = parse_effects(m.group(2))
        modelled = [e for e in effects if e["attribute"] in ALL_MODELLED]
        if not modelled:
            skipped.append(f"{civ}: no modelled effects ({len(effects)} raw)")
            continue
        unit = pick_unit(units, effects)
        if unit is None:
            skipped.append(f"{civ}: no unit matches modelled effects")
            continue
        out = apply_effects(unit, effects)
        cases.append((civ, civ, f"civ bonus", unit["key"], expected_block(out)))
    return cases, skipped


def emit(path, header, rows, skipped):
    lines = [header]
    if skipped:
        lines.append("//")
        lines.append("// Documented gaps (no unit-contract test possible):")
        for s in skipped:
            lines.append(f"//   - {s}")
    lines.append("const CASES: Array<{ id: string; civ: string; key: string; unit: string; expect: any }> = [")
    for tid, civ, key, unit, expect in rows:
        lines.append(f"  {{ id: {json.dumps(tid)}, civ: {json.dumps(civ)}, key: {json.dumps(key)}, unit: {json.dumps(unit)}, expect: {expect} }},")
    lines.append("];")
    lines.append(
        """
describe('declared combat effects are applied exactly', () => {
  for (const c of CASES) {
    it(`${c.key} (${c.civ}) applies to ${c.unit}`, () => {
      const base = units[c.unit];
      const sim = new CombatSim(
        base,
        base,
        { preset: c.unit, age: '4', civ: c.civ, count: 1, bonuses: [{ id: c.id, effects: [true] }] },
        { preset: c.unit, age: '4', civ: 'GENERIC', count: 1 },
        techsById,
        units,
      );
      const out = sim.applyBonuses(
        base,
        { preset: c.unit, age: '4', civ: c.civ, count: 1, bonuses: [{ id: c.id, effects: [true] }] },
        4,
        techsById,
        units,
      );
      for (const [field, value] of Object.entries(c.expect)) {
        if (field === 'armors' || field === 'bonuses') {
          expect(out[field]).toEqual(value);
        } else if (typeof value === 'number') {
          // float32-encoded values arrive with tiny noise (e.g. 72.00000286)
          expect(out[field]).toBeCloseTo(value, 4);
        } else {
          expect(out[field]).toBe(value);
        }
      }

    });
  }
});
"""
    )
    with open(os.path.join(ROOT, path), "w") as fh:
        fh.write("\n".join(lines) + "\n")


HEADER_TECH = """import { describe, it, expect } from 'vitest';
import { CombatSim } from '../src/sim/CombatSim';
import { units } from '../src/data/units';
import { techs } from '../src/data/techs';

// Contract tests generated by utils/generate_effect_tests.py: every civ-unique
// technology with a modelled combat effect, checked against literal expected
// stats decoded independently of the engine. Regenerate after data changes.
const techsById: Record<number | string, any> = {};
Object.values(techs).forEach((t) => (techsById[t.id] = t));
"""

HEADER_BONUS = """import { describe, it, expect } from 'vitest';
import { CombatSim } from '../src/sim/CombatSim';
import { units } from '../src/data/units';
import { techs } from '../src/data/techs';
import { bonuses } from '../src/data/bonuses';

// Contract tests generated by utils/generate_effect_tests.py: every
// civilization bonus, checked against literal expected stats decoded
// independently of the engine. Regenerate after data changes.
const techsById: Record<number | string, any> = {};
Object.values(techs).forEach((t) => (techsById[t.id] = t));
Object.entries(bonuses).forEach(([civ, bonus]) => (techsById[civ] = bonus as any));
"""


def main():
    units = parse_units()
    tech_cases, tech_skipped = unique_tech_cases(units)
    bonus_cases, bonus_skipped = civ_bonus_cases(units)
    emit("tests/UniqueTechCombatEffects.test.ts", HEADER_TECH, tech_cases, tech_skipped)
    emit("tests/CivBonusEffects.test.ts", HEADER_BONUS, bonus_cases, bonus_skipped)
    print(f"tech cases: {len(tech_cases)}  skipped: {tech_skipped}")
    print(f"civ bonus cases: {len(bonus_cases)}  skipped: {bonus_skipped}")


if __name__ == "__main__":
    main()