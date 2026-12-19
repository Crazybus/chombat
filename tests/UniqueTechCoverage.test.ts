import { describe, it, expect } from 'vitest';
import { CombatSim } from '../src/sim/CombatSim';
import { units } from '../src/data/units';
import { techs } from '../src/data/techs';
import { civs } from '../src/data/civs';
import { TechData, UnitData } from '../src/sim/types';

// Civ-unique technologies that carry at least one effect chombat models.
// Audited from dat/CivTechTrees/*.json (techs appearing in exactly one civ
// tree) against the generated techs.ts; refresh with
// `python utils/audit_unique_techs.py` whenever the dat changes. Civs in
// NON_RANKED_CIVS (utils/import_game_data.py) are excluded, matching the
// generated civ data.
const UNIQUE_TECHS: Array<[number, string, string]> = [
  [3, 'BRITONS', 'british_yeoman'], // attrs=[9, 12],

  [4, 'MAYANS', 'mayan_el_dorado'], // attrs=[0],

  [5, 'CELTS', 'celtic_furor_celtica'], // attrs=[0],

  [7, 'PERSIANS', 'citadels'], // attrs=[9, 24],

  [10, 'TURKS', 'turkish_artillery'], // attrs=[12],

  [11, 'TEUTONS', 'teuton_crenellations'], // attrs=[12],

  [49, 'VIKINGS', 'bogsveigar'], // attrs=[9],

  [52, 'CHINESE', 'chinese_rocketry'], // attrs=[9],

  [59, 'JAPANESE', 'japanese_kataparuto'], // attrs=[10],

  [440, 'SPANISH', 'spanish_supremacy'], // attrs=[0, 8, 9],

  [445, 'KOREANS', 'korean_catapults'], // attrs=[10, 12],

  [454, 'SARACENS', 'counterweights'], // attrs=[9],

  [455, 'SLAVS', 'detinets'], // attrs=[104, 106],

  [460, 'AZTECS', 'aztec_sacrifice'], // attrs=[9, 12],

  [461, 'BRITONS', 'britons_city_rights'], // attrs=[11],

  [462, 'CHINESE', 'chinese_great_wall'], // attrs=[0],

  [463, 'VIKINGS', 'viking_chieftains'], // attrs=[9],

  [464, 'BYZANTINES', 'byzantines_greek_fire'], // attrs=[12],

  [482, 'CELTS', 'stronghold'], // attrs=[10],

  [486, 'KOREANS', 'eupseong'], // attrs=[12],

  [488, 'PERSIANS', 'kamandaran'], // attrs=[104, 105],

  [489, 'TEUTONS', 'ironclad'], // attrs=[8],

  [491, 'TURKS', 'sipahi'], // attrs=[0],

  [499, 'ITALIANS', 'silk_route'], // attrs=[100],

  [507, 'HINDUSTANIS', 'shatagni'], // attrs=[12],

  [514, 'MAGYARS', 'corvinian_army'], // attrs=[103, 105],

  [515, 'MAGYARS', 'recurve_bow'], // attrs=[9, 12],

  [516, 'INCAS', 'andean_sling'], // attrs=[9],

  [517, 'INCAS', 'fabric_shields'], // attrs=[8],

  [573, 'PORTUGUESE', 'arquebus'], // attrs=[5],

  [574, 'ETHIOPIANS', 'royal_heirs'], // attrs=[8],

  [577, 'MALIANS', 'farimba'], // attrs=[9],

  [622, 'KHMER', 'tusk_swords'], // attrs=[9],

  [625, 'MALAY', 'forced_levy'], // attrs=[103, 105],

  [626, 'BURMESE', 'howdah'], // attrs=[8],

  [627, 'BURMESE', 'manipur_cavalry'], // attrs=[9],

  [628, 'VIETNAMESE', 'chatras'], // attrs=[0],

  [685, 'BULGARIANS', 'stirrups'], // attrs=[10],

  [686, 'BULGARIANS', 'bagains'], // attrs=[8],

  [687, 'TATARS', 'silk_armor'], // attrs=[8],

  [688, 'TATARS', 'timurid_siegecraft'], // attrs=[12],

  [692, 'LITHUANIANS', 'tower_shields'], // attrs=[8],

  [757, 'SICILIANS', 'hauberk'], // attrs=[8],

  [782, 'POLES', 'szlachta_privileges'], // attrs=[105],

  [784, 'BOHEMIANS', 'wagenburg_tactics'], // attrs=[5],

  [785, 'BOHEMIANS', 'hussite_reforms'], // attrs=[103, 105],

  [832, 'DRAVIDIANS', 'wootz_steel'], // attrs=[63],

  [833, 'BENGALIS', 'paiks'], // attrs=[10],

  [835, 'GURJARAS', 'kshatriyas'], // attrs=[103],

  [836, 'GURJARAS', 'frontier_guards'], // attrs=[8],

  [883, 'ROMANS', 'ballistas'], // attrs=[9, 10],

  [902, 'ITALIANS', 'pirotecnia'], // attrs=[11],

  [921, 'ARMENIANS', 'fereters'], // attrs=[0],

  [922, 'ARMENIANS', 'cilician_fleet'], // attrs=[12],

  [923, 'GEORGIANS', 'svan_towers'], // attrs=[9],

  [1062, 'WEI', 'ming_kuang_armor'], // attrs=[8],

  [1365, 'MUISCA', 'herbalism'], // attrs=[5],

  [1366, 'MUISCA', 'huaracas'], // attrs=[12],

  [1392, 'TUPI', 'caciques'], // attrs=[10],

  [1393, 'TUPI', 'curare'], // attrs=[25],

  [1483, 'DANES', 'northmens_fury'], // attrs=[9, 12],

  [1491, 'SAXONS', 'clerical_recruitment'], // attrs=[12],

  [1496, 'FRANKS', 'ordonnance_companies'], // attrs=[105]
];

// Unique techs whose modelled effects only target buildings, or units and
// buildings the import does not carry in units.ts/buildings.ts (ids 82/79/
// 234-236 are buildings; 380/368/506/... are not imported). They cannot affect
// unit combat, so the liveness check skips them; utils/generate_effect_tests.py
// reports the same list as "no unit matches".
// 455 detinets: wood/stone cost conversion on building 79, no unit effects.
const BUILDING_OR_UNIMPORTED_TARGET_TECHS = new Set<number>([7, 11, 455, 462, 482, 486, 573, 923]);

// Techs whose only combat effects use the encoded type-5 attack family
// (value = (class << 8) | percent, e.g. 2956 = class 11 +40%). Modelling them
// needs a "% attack vs defender class" mechanic the engine does not have yet,
// so they intentionally change no unit stat and are skipped by the liveness
// check. Chinese Rocketry (52) and Counterweights (454) are pure encoded-type-5
// techs; Northmen's Fury (1483) still passes via its +1 range effects.
const ENCODED_TYPE5_ATTACK_TECHS = new Set<number>([52, 454]);

const MODELLED_FIELDS = [
  'hp',
  'matk',
  'patk',
  'marm',
  'parm',
  'reload',
  'range',
  'speed',
  'accuracy_percent',
  'food',
  'wood',
  'gold',
  'poisonDamage',
  'damageResistance',
  'ignoreArmor',
];

function changed(base: UnitData, out: any): boolean {
  for (const f of MODELLED_FIELDS) if (out[f] !== (base as any)[f]) return true;
  if (JSON.stringify(out.bonuses) !== JSON.stringify(base.bonuses || {})) return true;
  if (JSON.stringify(out.armors) !== JSON.stringify(base.armors || {})) return true;
  return false;
}

describe('Civ-unique tech coverage', () => {
  it('every modeled civ-unique tech changes at least one unit stat when researched', () => {
    const techsById: Record<number | string, TechData> = {};
    Object.values(techs).forEach((t) => (techsById[t.id] = t));
    const sim = new CombatSim(
      units['militia'],
      units['militia'],
      { preset: 'militia', age: '4', civ: 'GENERIC', count: 1 },
      { preset: 'militia', age: '4', civ: 'GENERIC', count: 1 },
      techsById,
      units,
    );

    const dead: string[] = [];
    for (const [id, , key] of UNIQUE_TECHS) {
      const t = techsById[id];
      expect(t, `tech ${id} (${key}) missing from generated data`).toBeDefined();
      if (BUILDING_OR_UNIMPORTED_TARGET_TECHS.has(id) || ENCODED_TYPE5_ATTACK_TECHS.has(id)) continue;
      let live = false;
      outer: for (const unitKey of Object.keys(units)) {
        const base = units[unitKey] as UnitData;
        // Diff against the same unit without the tech: applyBonuses always
        // applies the scout/eagle auto-upgrade at age >= 2, which would make
        // every tech look alive otherwise.
        const baseline = sim.applyBonuses(
          base,
          { preset: unitKey, age: '4', civ: 'GENERIC', count: 1 },
          4,
          techsById,
          units,
        );
        const out = sim.applyBonuses(
          base,
          { preset: unitKey, age: '4', civ: 'GENERIC', count: 1, bonuses: [{ id: String(id), effects: [true] }] },
          4,
          techsById,
          units,
        );
        if (changed(baseline, out)) {
          live = true;
          break outer;
        }
      }
      if (!live) dead.push(`${id}:${key}`);
    }
    // A dead tech here means its effects stopped matching any unit (import or
    // class-matching regression), not that the tech is economy-only: cost and
    // stat effects both count as changes.
    expect(dead).toEqual([]);
  });

  it('each unique tech is listed under its owning civ in the generated civ data', () => {
    const missing: string[] = [];
    for (const [id, civ, key] of UNIQUE_TECHS) {
      const owned = civs[civ] as Record<string, number> | undefined;
      if (!owned || owned[String(id)] === undefined) missing.push(`${id}:${key} not in ${civ}`);
    }
    expect(missing).toEqual([]);
  });
});
