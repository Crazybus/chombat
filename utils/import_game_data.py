#!/usr/bin/env python3
import json
import os
from genieutils.datfile import DatFile

# Mapping for well-known techs (for the shortcuts UI)
TECH_MAP = {
    "Forging": 67,
    "Iron Casting": 68,
    "Blast Furnace": 75,
    "Scale Mail Armor": 74,
    "Chain Mail Armor": 76,
    "Plate Mail Armor": 77,
    "Scale Barding Armor": 81,
    "Chain Barding Armor": 82,
    "Plate Barding Armor": 80,
    "Fletching": 199,
    "Bodkin Arrow": 200,
    "Bracer": 201,
    "Padded Archer Armor": 211,
    "Leather Archer Armor": 212,
    "Ring Archer Armor": 219,
    "Bloodlines": 435,
    "Thumb Ring": 437,
    "Ballistics": 93,
    "Chemistry": 47,
    "Husbandry": 39,
    "Feudal Age": 101,
    "Castle Age": 102,
    "Imperial Age": 103,
}

STANDARD_BUILDINGS = {12, 10, 87, 101, 45, 82, 30, 49, 1251, 1665, 209}

NON_RANKED_CIVS = {
    "ACHAEMENIDS",
    "ATHENIANS",
    "SPARTANS",
    "MACEDONIANS",
    "THRACIANS",
    "PURU",
}

NAME_CONVERSIONS = {
    'BRITISH': 'BRITONS',
    'MAYAN': 'MAYANS',
    'BYZANTINE': 'BYZANTINES',
    'MAGYAR': 'MAGYARS',
    'FRENCH': 'FRANKS',
    # Civ renamed in a later patch; accept the old name (e.g. legacy tech-tree
    # JSON filenames) and canonicalise to the current dat name.
    'INDIANS': 'HINDUSTANIS',
    'INCA': 'INCAS',
    'INCAS': 'INCAS',
    'PORTUGUESE': 'PORTUGUESE',
    'KOREAN': 'KOREANS',
    'KOREANS': 'KOREANS'
}

INVALID_TECHS = {
    90 # Tracking
}

RES_FOOD = 0
RES_WOOD = 1
RES_STONE = 2
RES_GOLD = 3
ARM_PIERCE = 3
ARM_MELEE = 4

# VALID_ATTRS = {0, 3, 4, 5, 6, 8, 9, 12}


VALID_ATTRS = {
    0,  # HP
    5,  # Movement Speed
    8,  # Armor
    9,  # Attack
    10, # Attack reload time
    11, # Accuracy percentage
    12, # Max range
    15, # Base armor
    24, # Hidden damage resistance
    25, # Poison damage (encoded: (duration_seconds << 8) | damage_per_tick)
    63, # Attack ignores defender armor (Wootz Steel); flag-style +/- values
    100, # Total Cost
    103, # Food Cost
    104, # Wood Cost
    105, # Gold Cost
    106, # Stone Cost
}

def get_cost(resource_costs):
    cost = {"f": 0, "w": 0, "g": 0, "s": 0}
    for c in resource_costs:
        if c.type == RES_FOOD:
            cost["f"] = int(c.amount)
        elif c.type == RES_WOOD:
            cost["w"] = int(c.amount)
        elif c.type == RES_GOLD:
            cost["g"] = int(c.amount)
        elif c.type == RES_STONE:
            cost["s"] = int(c.amount)
    return cost


def clean_key(name):
    return (
        name.lower()
        .replace(" ", "_")
        .replace("(", "")
        .replace(")", "")
        .replace("-", "_")
        .replace(".", "")
        .replace("'", "")
        .replace("/", "_")
    )


def load_extra_data():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    dir_path = os.path.join(project_root, "dat/CivTechTrees")
    if not os.path.exists(dir_path):
        dir_path = os.path.join(project_root, "chombat/dat/CivTechTrees")

    unit_names = {}
    tech_names = {}
    building_names = {}
    valid_unit_ids = set()
    valid_tech_ids = set()
    valid_building_ids = set()
    prereqs = {}
    civ_techs = {}
    tech_ages = {}
    building_ages = {}

    if os.path.exists(dir_path):
        for filename in sorted(os.listdir(dir_path)):
            if filename.endswith(".json"):
                civ_name = filename.replace(".json", "")
                if civ_name in NON_RANKED_CIVS:
                    continue
                civ_name = NAME_CONVERSIONS.get(civ_name, civ_name)
                civ_techs[civ_name] = {}  # TechID -> AgeID
                with open(os.path.join(dir_path, filename), "r") as f:
                    try:
                        data = json.load(f)
                        for key in ["civ_techs_buildings", "civ_techs_units"]:
                            for node in data.get(key, []):
                                node_id = str(node.get("Node ID"))
                                name = node.get("Name")
                                ntype = node.get("Node Type")
                                age_id = node.get("Age ID", 1)
                                status = node.get("Node Status")

                                if node_id and name:
                                    if ntype == "Research":
                                        if status != "NotAvailable":
                                            tid = int(node_id)
                                            civ_techs[civ_name][tid] = age_id
                                            if (
                                                tid not in tech_ages
                                                or age_id > tech_ages[tid]
                                            ):
                                                tech_ages[tid] = age_id

                                    if ntype in [
                                        "Unit",
                                        "UnitUpgrade",
                                        "UniqueUnit",
                                        "RegionalUnit",
                                    ]:
                                        valid_unit_ids.add(node_id)
                                        if node_id not in unit_names or len(name) > len(
                                            unit_names[node_id]
                                        ):
                                            unit_names[node_id] = name
                                    elif ntype in ["Research", "TechUpgrade"]:
                                        valid_tech_ids.add(node_id)
                                        if node_id not in tech_names or len(name) > len(
                                            tech_names[node_id]
                                        ):
                                            tech_names[node_id] = name
                                    elif ntype in [
                                        "BuildingTech",
                                        "BuildingNonTech",
                                        "RegionalBuilding",
                                    ]:
                                        valid_building_ids.add(node_id)
                                        building_ages[node_id] = age_id
                                        if node_id not in building_names or len(
                                            name
                                        ) > len(building_names[node_id]):
                                            building_names[node_id] = name

                                # Prereqs
                                p_ids = node.get("Prerequisite IDs", [])
                                p_types = node.get("Prerequisite Types", [])
                                if node_id not in prereqs:
                                    prereqs[node_id] = {"techs": [], "buildings": []}
                                for pid, ptype in zip(p_ids, p_types):
                                    if pid <= 0:
                                        continue
                                    if ptype == "Tech":
                                        if pid not in prereqs[node_id]["techs"]:
                                            prereqs[node_id]["techs"].append(pid)
                                    elif ptype in ["Building", "BuildingTech"]:
                                        if pid not in prereqs[node_id]["buildings"]:
                                            prereqs[node_id]["buildings"].append(pid)
                    except Exception as e:
                        print(f"Error reading {filename}: {e}")
    return (
        unit_names,
        tech_names,
        building_names,
        valid_unit_ids,
        valid_tech_ids,
        valid_building_ids,
        prereqs,
        civ_techs,
        tech_ages,
        building_ages,
    )


def extract_effects(eff_obj, tech_id=None):
    effects = []
    for cmd in eff_obj.effect_commands:
        # Dat effect-command convention (verified against empires2_x2_p1.dat):
        # a=unitId, b=class, c=attribute, d=value for types 0 (set), 4 (add),
        # 5 (multiply). The old type-0 branch read the attribute from `b`
        # (the class field); the Thumb Ring / Aznauri Cavalry "fixes" that
        # worked around it are obsolete now that the mapping is correct.
        if cmd.type in [0, 4, 5]:
            attr_id = cmd.c
            # Attribute 63 is overloaded in the dat: Wootz Steel uses it as a
            # +/-1 ignore-armor flag, while Thunderclap Bombs and Ming-Kuang
            # Armor reuse the same id for unrelated numeric specs (values like
            # 18/26). Keep only the flag-shaped usage; the rest stays unmodeled.
            if attr_id == 63 and abs(cmd.d) > 1:
                continue
            if attr_id in VALID_ATTRS:
                effects.append(
                    {
                        "type": cmd.type,
                        "attribute": attr_id,
                        "value": cmd.d,
                        "unitId": cmd.a,
                        "class": cmd.b,
                    }
                )
    return effects


def _inject_curare_effects(techs_out: dict, units_out: dict):
    """Inject Curare poison effects for the Tupi foot-archer line.

    The current .dat encodes Curare only as projectile trail graphics
    (attributes 145-147: TRAILING_UNIT / TRAIL_MODE / TRAIL_DENSITY), so the
    poison damage itself stays a chombat-side mechanic on attribute 25,
    encoded as (duration_seconds << 8) | damage_per_tick.

    Coverage per the AoE2 wiki: "Foot Archers" get poison; the Blackwood
    Archer line (Tupi UU) gets a weaker dose. Camel Archers are excluded
    (mounted archers, not foot archers; the previously hardcoded ids 464/1896
    never matched any parsed unit anyway) and fortifications are excluded
    (buildings are not simulated by CombatSim).

    Values per wiki: 5 per tick over 15s for regular foot archers,
    2 per tick over 15s for Blackwood Archers:
        (15 << 8) | 5 = 3845
        (15 << 8) | 2 = 3842
    """
    curare_key = None
    for key, tech in techs_out.items():
        if tech.get("id") == 1393:
            curare_key = key
            break

    if curare_key is None:
        return

    # If a future .dat encodes poison damage natively, trust it instead.
    if any(e.get("attribute") == 25 for e in techs_out[curare_key].get("effects", [])):
        return

    poison_attr = 25  # poison_damage
    regular_names = {"Archer", "Crossbowman", "Arbalester"}
    blackwood_names = {"Blackwood Archer", "Elite Blackwood Archer"}

    effects = []
    for unit in units_out.values():
        name = unit.get("name")
        if name in regular_names:
            value = (15 << 8) | 5
        elif name in blackwood_names:
            value = (15 << 8) | 2
        else:
            continue
        effects.append(
            {"type": 4, "attribute": poison_attr, "value": value, "unitId": int(unit["id"]), "class": -1}
        )

    if effects:
        techs_out[curare_key]["effects"] = effects


# The current .dat ships internal placeholder names for many unique techs
# ("Huns UT", "Khmer UT", ...). Restore the real display names (as carried by
# the previous .dat revision) for ids whose new name is such a placeholder.
PLACEHOLDER_TECH_NAMES = {
    483: "Marauders",
    484: "Yasama",
    485: "Obsidian Arrows",
    486: "Eupseong",
    487: "Nomads",
    488: "Kamandaran",
    489: "Ironclad",
    492: "Inquisition",
    493: "Chivalry",
    506: "Grand Trunk Road",
    507: "Shatagni",
    513: "Druzhina",
    514: "Corvinian Army",
    515: "Recurve Bow",
    516: "Andean Sling",
    517: "Fabric Shields",
    573: "Arquebus",
    574: "Royal Heirs",
    575: "Torsion Engines",
    576: "Tigui",
    577: "Farimba",
    578: "Kasbah",
    579: "Maghrebi Camels",
    622: "Tusk Swords",
    623: "Double Crossbow",
    624: "Thalassocracy",
    625: "Forced Levy",
    626: "Howdah",
    627: "Manipur Cavalry",
    628: "Chatras",
    629: "Paper Money",
    685: "Stirrups",
    686: "Bagains",
    687: "Silk Armor",
    688: "Timurid Siegecraft",
    689: "Steppe Husbandry",
    690: "Cuman Mercenaries",
    691: "Hill Forts",
    692: "Tower Shields",
}


def _restore_tech_display_names(techs_out: dict):
    """Replace placeholder "<Civ> UT" tech names with their real display names."""
    import re

    placeholder = re.compile(r"^\w+ UT\d?$")
    for key in list(techs_out.keys()):
        tech = techs_out[key]
        name = tech.get("name", "")
        if not placeholder.match(name):
            continue
        real = PLACEHOLDER_TECH_NAMES.get(tech.get("id"))
        if real is None:
            continue
        new_key = re.sub(r"[^a-z0-9]+", "_", real.lower()).strip("_")
        tech["name"] = real
        if new_key != key and new_key not in techs_out:
            techs_out[new_key] = techs_out.pop(key)
        else:
            techs_out[key]["name"] = real


def convert():
    # Resolve project root from utils/ directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)

    dat_path = os.path.join(project_root, "dat/empires2_x2_p1.dat")
    if not os.path.exists(dat_path):
        dat_path = os.path.join(project_root, "chombat/dat/empires2_x2_p1.dat")

    print(f"Loading extra data from Tech Trees...")
    (
        unit_names,
        tech_names,
        building_names,
        valid_unit_ids,
        valid_tech_ids,
        valid_building_ids,
        prereqs,
        civ_techs,
        tech_ages,
        building_ages,
    ) = load_extra_data()

    # (dat path is already handled above, but let's pass it if needed or ensure current dir is correct)
    # The load_extra_data also uses relative paths, let's fix it there too if needed.

    print(f"Loading {dat_path}...")
    dat = DatFile.parse(dat_path)

    units_out = {}
    techs_out = {}
    buildings_out = {}
    civ_bonuses_out = {}

    # Extract Units & Buildings
    processed_ids = set()
    for civ in dat.civs:
        for unit in civ.units:
            if not unit:
                continue

            uid = str(unit.base_id)
            if uid in processed_ids:
                continue

            name_check = unit_names.get(uid, unit.name)
            is_valid_upgrade = uid in valid_unit_ids and (
                name_check.endswith("man")
                or "Guard" in name_check
                or "Elite" in name_check
                or "Halberdier" in name_check
                or "Pikeman" in name_check
                or "Champion" in name_check
                or "Hussar" in name_check
                or "Paladin" in name_check
                or "Cavalier" in name_check
                or "Arbalester" in name_check
            )
            if (uid in valid_unit_ids and unit.creatable and unit.type_50) or (
                is_valid_upgrade and unit.type_50
            ):
                locations = unit.creatable.train_locations if unit.creatable else None
                if getattr(unit, "hide_in_editor", 0) == 1 and not is_valid_upgrade:
                    continue
                if not locations or locations[0].unit_id == -1:
                    continue

                # Allow units trained in buildings from STANDARD_BUILDINGS OR any valid building from the tech tree
                if (
                    locations[0].unit_id not in STANDARD_BUILDINGS
                    and str(locations[0].unit_id) not in valid_building_ids
                ):
                    continue

                atk = unit.type_50.displayed_attack
                parm = 0
                for arm in unit.type_50.armours:
                    if arm.class_ == ARM_PIERCE:
                        parm = arm.amount
                marm = unit.type_50.displayed_melee_armour
                patk = atk if unit.type_50.max_range > 1 else 0
                matk = 0 if unit.type_50.max_range > 1 else atk
                accuracy_percent = unit.type_50.accuracy_percent

                bonuses = {}
                for attack in unit.type_50.attacks:
                    if attack.class_ != ARM_PIERCE and attack.class_ != ARM_MELEE:
                        bonuses[str(attack.class_)] = attack.amount

                armors = {}
                for arm in unit.type_50.armours:
                    armors[str(arm.class_)] = arm.amount

                cost = get_cost(unit.creatable.resource_costs)
                name = unit_names.get(uid, unit.name)
                key = clean_key(name)
                if key in units_out:
                    key = f"{key}_{uid}"
                units_out[key] = {
                    "name": name,
                    "hp": unit.hit_points,
                    "matk": matk,
                    "patk": patk,
                    "marm": marm,
                    "parm": parm,
                    "reload": unit.type_50.reload_time,
                    "range": unit.type_50.max_range,
                    "frame_delay": getattr(unit.type_50, "frame_delay", 0),
                    "accuracy_percent": accuracy_percent,
                    "food": cost["f"],
                    "wood": cost["w"],
                    "gold": cost["g"],
                    "trainTime": locations[0].train_time,
                    "building": locations[0].unit_id,
                    "id": uid,
                    "class": unit.class_,
                    "bonuses": bonuses,
                    "armors": armors,
                    "requires": prereqs.get(uid, {"techs": [], "buildings": []}),
                }
                processed_ids.add(uid)

            elif uid in valid_building_ids and unit.creatable:
                cost = get_cost(unit.creatable.resource_costs)
                name = building_names.get(uid, unit.name)
                key = clean_key(name)
                if key in buildings_out:
                    key = f"{key}_{uid}"
                buildings_out[key] = {
                    "name": name,
                    "food": cost["f"],
                    "wood": cost["w"],
                    "gold": cost["g"],
                    "stone": cost["s"],
                    "time": 50,
                    "id": uid,
                    "age": building_ages.get(uid, 1),
                    "requires": prereqs.get(uid, {"techs": [], "buildings": []}),
                }
                processed_ids.add(uid)

    # Extract Techs
    for tid, tech in enumerate(dat.techs):
        if not tech or not tech.name or tech.name.startswith("Fake"):
            continue
        locations = tech.research_locations
        if not locations:
            continue
        if tid in INVALID_TECHS:
            continue
        cost = get_cost(tech.resource_costs)
        tid_str = str(tid)
        name = tech_names.get(tid_str, tech.name)
        key = clean_key(name)

        effects_out = []
        if tech.effect_id != -1 and tech.effect_id < len(dat.effects):
            effects_out = extract_effects(dat.effects[tech.effect_id], tid)

        if key in techs_out:
            key = f"{key}_{tid}"

        AGE_UP_TECHS = {101, 102, 103}
        reqs = tech.required_techs
        age = 4 if 103 in reqs else 3 if 102 in reqs else 2 if 101 in reqs else tech_ages.get(tid, 1)

        # Fall back to dat file required_techs for prereqs not captured in tech tree JSON (e.g. civ techs)
        requires = prereqs.get(tid_str, {"techs": [], "buildings": []})
        if not requires["techs"]:
            dat_tech_reqs = [r for r in reqs if r > 0 and r not in AGE_UP_TECHS]
            if dat_tech_reqs:
                requires = {"techs": dat_tech_reqs, "buildings": requires["buildings"]}

        techs_out[key] = {
            "name": name,
            "food": cost["f"],
            "wood": cost["w"],
            "gold": cost["g"],
            "time": locations[0].research_time,
            "building": locations[0].location_id,
            "id": tid,
            "requires": requires,
            "effects": effects_out,
            "age": age,
            "civ": tech.civ
        }

        # If a tech is associated with a civ, add to civs
        if tech.civ > 0:
            civ_name = dat.civs[tech.civ].name.strip().upper()
            if civ_name in NON_RANKED_CIVS:
                continue
            
            civ_name = NAME_CONVERSIONS.get(civ_name, civ_name)
            civ_techs[civ_name][tid] = age

    # Extract Civ Bonuses
    for civ_index, civ in enumerate(dat.civs):
        civ_name = civ.name.strip().upper()
        civ_name = NAME_CONVERSIONS.get(civ_name, civ_name)
        if civ_name in NON_RANKED_CIVS:
            continue
        
        print(f"Processing civ: {civ_name} (orig: {civ.name.strip().upper()}) tech_tree_id: {civ.tech_tree_id}")

        raw_effects = []

        # 1. Process technologies associated with this civ (passive bonuses)
        for tid, tech in enumerate(dat.techs):
            if tech.civ == civ_index:
                is_passive = not tech.research_locations or all(loc.location_id == -1 for loc in tech.research_locations)
                if is_passive and tech.effect_id != -1 and tech.effect_id < len(dat.effects):
                    AGE_UP_TECHS = {101, 102, 103}
                    reqs = tech.required_techs
                    age = 4 if 103 in reqs else 3 if 102 in reqs else 2 if 101 in reqs else 1
                    
                    eff_out_raw = extract_effects(dat.effects[tech.effect_id], tid)
                    for e in eff_out_raw:
                        e["age"] = age
                        raw_effects.append(e)

        # 2. Check tech_tree_id
        if civ.tech_tree_id != -1 and civ.tech_tree_id < len(dat.effects):
            seen_effects = set()
            def crawl_effects(eff_id, age_id):
                if eff_id == -1 or eff_id >= len(dat.effects) or eff_id in seen_effects:
                    return
                seen_effects.add(eff_id)
                eff_obj = dat.effects[eff_id]
                
                # Check for age-up linkages first
                for cmd in eff_obj.effect_commands:
                    if cmd.type == 101:
                        new_age = max(age_id, int(cmd.b) + 1)
                        crawl_effects(int(cmd.a), new_age)
                
                # Now extract attribute modifiers
                for e in extract_effects(eff_obj):
                    e["age"] = age_id
                    raw_effects.append(e)
            crawl_effects(civ.tech_tree_id, 1)

        # 3. Collapse effects by age and target to handle cumulative multipliers
        bonus_effects = []
        if raw_effects:
            # Group by target: (type, attribute, unitId, class)
            groups = {}
            for e in raw_effects:
                key = (e["type"], e["attribute"], e["unitId"], e["class"])
                if key not in groups:
                    groups[key] = []
                groups[key].append(e)
            
            for key, effects in groups.items():
                eff_type, attr_id, unit_id, class_id = key
                # Sort by age
                effects.sort(key=lambda x: x["age"])
                
                # Cumulative value tracker
                cum_val = 1.0 if eff_type == 5 else 0.0
                # Encoded armor/attack values pack the class in the high byte;
                # summing raw integers corrupts it (769+769+769 = 2307 decodes
                # as class 9 +3 instead of class 3 +3, e.g. Malians' pierce
                # armor). Accumulate the amount byte per class instead.
                encoded_add = eff_type == 4 and attr_id in (8, 9)
                enc_cls = None
                enc_amt = 0
                age_vals = {} # age -> final_val
                
                for e in effects:
                    if encoded_add:
                        v = int(e["value"])
                        cls_b = (v >> 8) & 0xFF
                        amt_b = v & 0xFF
                        if amt_b >= 128:
                            amt_b -= 256
                        if enc_cls is None:
                            enc_cls = cls_b
                        enc_amt += amt_b
                        cum_val = (enc_cls << 8) | (enc_amt & 0xFF)
                    elif eff_type == 5: # Multiply
                        cum_val *= e["value"]
                    elif eff_type == 4: # Add
                        cum_val += e["value"]
                    else: # Set (0, 1, 2)
                        cum_val = e["value"]
                    age_vals[e["age"]] = cum_val
                
                # Emit one effect per age with the cumulative value
                for age, final_val in sorted(age_vals.items()):
                    # Sanity guard against dat garbage. Some civ-bonus entries
                    # chain dozens of type-5 (multiply) commands on the same key
                    # (Gurjaras has a 30-step chain) which collapse into absurd
                    # ratios like 1e119; a few dat entries carry impossible values
                    # (e.g. 1.2e11). Drop those instead of shipping garbage; the
                    # civ/bonus stays a documented modeling gap. Legitimate
                    # cumulative chains (e.g. Mongol horsemen HP x1.44/x1.69) and
                    # odd single values on units we don't import are kept so prior
                    # behaviour is preserved.
                    if eff_type == 5 and (final_val > 1e6 or final_val < 1e-3):
                        print(f"WARNING: dropping implausible multiplier {final_val} for {civ_name} "
                              f"(type 5, attr {attr_id}, unit {unit_id}, class {class_id}, age {age}, "
                              f"chain_len {len(effects)})")
                        continue
                    bonus_effects.append({
                        "type": eff_type,
                        "attribute": attr_id,
                        "value": final_val,
                        "unitId": unit_id,
                        "class": class_id,
                        "age": age,
                    })

        if bonus_effects:
            print(f"Found {len(bonus_effects)} bonus effects for {civ_name}")
            civ_bonuses_out[civ_name] = {
                "name": civ_name.capitalize() + " Bonuses",
                "effects": bonus_effects,
            }

    # Post-process: drop Incas' static class-4 attack/armor effects. Decoded
    # with the project class table they are "Cav Atk +4" and "Wall Arm +7" on
    # class-4 units — placeholder garbage, not the real bonus. The actual Incas
    # mechanic (villagers benefit from blacksmith infantry upgrades, wiki)
    # cannot be expressed in the dat at all: it needs per-age pickup of the
    # blacksmith techs, which chombat models via techTargetExceptions in
    # TechLogic. Keeping the static effects would double-count.
    incas = civ_bonuses_out.get("INCAS")
    if incas:
        before = len(incas["effects"])
        incas["effects"] = [
            e for e in incas["effects"] if not (e["attribute"] in (8, 9) and e["class"] == 4)
        ]
        if len(incas["effects"]) != before:
            print(f"Dropped {before - len(incas['effects'])} static Incas villager attack/armor effects (modeled via blacksmith exceptions)")

    # Post-process: hard-code the Gurjaras civ bonus. The dat carries a
    # ~99-step type-5 multiplier chain per class that collapses to ~1e119
    # (unusable, dropped by the magnitude guard). Wiki-documented bonus:
    # mounted units deal +20/30/40% bonus damage in Feudal/Castle/Imperial.
    # Mounted = cavalry (12) and cavalry archers (36); scouts (47) inherit 12
    # via CLASS_ALIASES. The team bonus (camel/elephant units train +25%
    # faster) is a team/production effect, out of scope for a 1v1 combat sim.
    # The dat chain collapses to nothing once the magnitude guard drops it,
    # so no GURJARAS entry is created at all; make one here.
    gurjaras = civ_bonuses_out.get("GURJARAS")
    if gurjaras is None:
        gurjaras = {"name": "Gurjaras Bonuses", "effects": []}
        civ_bonuses_out["GURJARAS"] = gurjaras
    gurjaras["effects"] = [
        {"type": 5, "attribute": 9, "value": value, "unitId": -1, "class": cls, "age": age}
        for age, value in ((2, 1.2), (3, 1.3), (4, 1.4))
        for cls in (12, 36)
    ]
    print("Injected hard-coded Gurjaras mounted bonus-damage effects (6)")

    # Post-process: Inject Curare poison effects for Tupi archer line
    # Curare (tech 1393) is a new DOT mechanic not yet in the .dat effects.
    # Values sourced from game balance data; encoded as (duration << 8) | damage
    # When .dat parsing supports poison attribute, this block can be removed.
    _inject_curare_effects(techs_out, units_out)
    _restore_tech_display_names(techs_out)

    units_out = dict(sorted(units_out.items(), key=lambda x: x[1]["name"]))
    techs_out = dict(sorted(techs_out.items(), key=lambda x: x[1]["name"]))
    buildings_out = dict(sorted(buildings_out.items(), key=lambda x: x[1]["name"]))

    src_data_dir = os.path.join(project_root, "src", "data")
    os.makedirs(src_data_dir, exist_ok=True)

    with open(os.path.join(src_data_dir, "units.ts"), "w") as f:
        f.write("import { UnitData } from '../sim/types';\n\n")
        f.write(
            "export const units: Record<string, UnitData> = "
            + json.dumps(units_out, indent=4)
            + ";"
        )
    with open(os.path.join(src_data_dir, "techs.ts"), "w") as f:
        f.write("import { TechData } from '../sim/types';\n\n")
        f.write(
            "export const techs: Record<string, TechData> = "
            + json.dumps(techs_out, indent=4)
            + ";\n\n"
        )
        f.write(
            "export const TECH_MAP: Record<string, number> = "
            + json.dumps(TECH_MAP, indent=4)
            + ";"
        )
    with open(os.path.join(src_data_dir, "buildings.ts"), "w") as f:
        f.write("import { BuildingData } from '../sim/types';\n\n")
        f.write(
            "export const buildings: Record<string, BuildingData> = "
            + json.dumps(buildings_out, indent=4)
            + ";"
        )
    with open(os.path.join(src_data_dir, "civs.ts"), "w") as f:
        f.write("export const GENERIC_CIV = 'GENERIC';\n\n")
        f.write(
            "export const civs: Record<string, Record<number, number>> = "
            + json.dumps(civ_techs, indent=4)
            + ";"
        )
    with open(os.path.join(src_data_dir, "bonuses.ts"), "w") as f:
        f.write("import { CivBonus } from '../sim/types';\n\n")
        f.write(
            "export const bonuses: Record<string, CivBonus> = "
            + json.dumps(civ_bonuses_out, indent=4)
            + ";"
        )

    print(
        f"Successfully converted {len(units_out)} units, {len(techs_out)} techs, {len(buildings_out)} buildings, and {len(civ_techs)} civilizations, and {len(civ_bonuses_out)} civ bonuses to TypeScript."
    )


if __name__ == "__main__":
    convert()
