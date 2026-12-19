import { describe, it, expect } from 'vitest';
import { CombatSim } from '../src/sim/CombatSim';
import { units } from '../src/data/units';
import { techs } from '../src/data/techs';
import { getEffectLabel } from '../src/sim/TechLogic';
import { TechData } from '../src/sim/types';

const techsById: Record<number | string, TechData> = {};
Object.values(techs).forEach((t) => (techsById[t.id] = t));

function runSim(attackerKey: string, defenderKey: string, bonusIds: Array<{ id: number; effects: boolean[] }>) {
  const sim = new CombatSim(
    units[attackerKey],
    units[defenderKey],
    {
      preset: attackerKey,
      age: '4',
      civ: 'DRAVIDIANS',
      count: 1,
      bonuses: bonusIds.map((b) => ({ id: String(b.id), effects: b.effects })),
    },
    { preset: defenderKey, age: '4', civ: 'GENERIC', count: 1 },
    techsById,
    units,
  );
  return sim.run();
}

describe('Wootz Steel (attribute 63, ignore armor)', () => {
  it('is a Dravidian tech with class-wide ignore-armor effects', () => {
    const t = techs['wootz_steel'];
    expect(t).toBeDefined();
    expect(t.id).toBe(832);
    const flag = t.effects.filter((e: any) => e.attribute === 63);
    expect(flag.length).toBeGreaterThanOrEqual(3);
    // Infantry (6), Scouts (47) and Cavalry (12) gain the flag...
    const cls = new Set(flag.filter((e: any) => e.unitId === -1).map((e: any) => e.class));
    expect(cls.has(6)).toBe(true);
    expect(cls.has(12)).toBe(true);
    expect(cls.has(47)).toBe(true);
    // ...with unit-specific -1 exclusions for ids that are not in the unit table.
    const excl = flag.filter((e: any) => e.unitId !== -1);
    expect(excl.length).toBeGreaterThan(0);
    for (const e of excl) expect(e.value).toBe(-1);
  });

  it('infantry attacks ignore the defender armor with the tech researched', () => {
    const plain = runSim('urumi_swordsman', 'knight', []);
    const wootz = runSim('urumi_swordsman', 'knight', [{ id: 832, effects: [true, true, true, false, false] }]);

    // Urumi matk 9 vs Knight marm 2: plain hits for 7, armor-ignoring for 9.
    expect(plain.history[0].dpsA).toBeCloseTo(7, 5);
    expect(wootz.history[0].dpsA).toBeCloseTo(9, 5);
    // When the urumi fall, the armor-ignoring ones have worn the knight down more.
    const plainEnd = plain.history[plain.history.length - 1].hpB;
    const wootzEnd = wootz.history[wootz.history.length - 1].hpB;
    expect(wootzEnd).toBeLessThan(plainEnd);
  });

  it('cavalry attackers also ignore armor', () => {
    const plain = runSim('knight', 'champion', []);
    const wootz = runSim('knight', 'champion', [{ id: 832, effects: [true, true, true, false, false] }]);
    // Knight matk 10 vs Champion marm 1: 9 plain, 10 ignoring armor.
    expect(plain.history[0].dpsA).toBeCloseTo(9, 5);
    expect(wootz.history[0].dpsA).toBeCloseTo(10, 5);
  });

  it('labels the effect as Ignores Armor', () => {
    expect(getEffectLabel({ type: 4, attribute: 63, value: 1 })).toBe('Ignores Armor');
    expect(getEffectLabel({ type: 4, attribute: 63, value: -1 })).toBe('');
  });
});
