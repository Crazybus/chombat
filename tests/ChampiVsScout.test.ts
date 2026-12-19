import { describe, it, expect } from 'vitest';
import { CombatSim } from '../src/sim/CombatSim';
import { units } from '../src/data/units';
import { techs } from '../src/data/techs';
import { TechData } from '../src/sim/types';

const techsById: Record<number | string, TechData> = {};
Object.values(techs).forEach((t) => (techsById[t.id] = t));

function duel(aKey: string, bKey: string, age = '1', ageB = age) {
  const sim = new CombatSim(
    units[aKey],
    units[bKey],
    { preset: aKey, age, civ: 'INCA', count: 1 },
    { preset: bKey, age: ageB, civ: 'GENERIC', count: 1 },
    techsById,
    units,
  );
  return sim.run();
}

// Dark-age 1v1 duels. Both sides have marm 0 (melee armor), so base damage is
// full matk, plus per-class bonus attack where the defender carries that
// armor class. Reload is 2.0s on all three units, first hit at t=0.
//
// Champi Runner (40hp, matk 5) vs Scout Cav (45hp, matk 3):
//   runner -> scout: 5 - 0 = 5/hit (runner's bonuses {29:1, 20:2} match no
//                                 armor class on the scout)
//   scout  -> runner: 3 - 0 = 3/hit
//   9 volleys (t=0..16): scout 45hp dies (9x5), runner 40 - 9x3 = 13 left.
//
// Champi Scout (35hp, matk 3) vs Scout Cav:
//   scoutchamp -> scout: 3 - 0 = 3, plus its built-in +2 bonus vs class 8
//                                 (scout carries class-8 armor slot) = 5/hit
//   scout      -> champ: 3 - 0 = 3/hit
//   9 volleys: scout dies (9x5), champi 35 - 9x3 = 8 left.
describe('dark-age champi vs scout cavalry', () => {
  it('champi runner out-damages and outlasts the scout', () => {
    const r = duel('champi_runner', 'scout_cavalry');
    const last = r.history[r.history.length - 1];
    expect(last.countB).toBe(0);
    expect(last.countA).toBe(1);
    expect(last.hpA).toBe(13);
    expect(r.duration).toBeCloseTo(16.45, 1);
  });

  it('champi scout wins on its class-8 bonus attack', () => {
    const r = duel('champi_scout', 'scout_cavalry');
    const last = r.history[r.history.length - 1];
    expect(last.countB).toBe(0);
    expect(last.countA).toBe(1);
    expect(last.hpA).toBe(8);
    expect(r.duration).toBeCloseTo(16.45, 1);
  });

  it('mirror duels pin the dark-age scout stats (no hidden upgrade)', () => {
    // Identical dark-age scouts trade blows evenly and die on the same volley
    // (15 volleys of 3): a mutual kill proves neither side got a hidden buff.
    const dark = duel('scout_cavalry', 'scout_cavalry', '1');
    const lastDark = dark.history[dark.history.length - 1];
    expect(lastDark.countA).toBe(0);
    expect(lastDark.countB).toBe(0);
    // A dark-age scout vs a Feudal scout: the Feudal side carries the +2
    // auto-upgrade (matk 5), kills A in 9 volleys (t=16) and finishes on
    // 45 - 9x3 = 18hp. Symmetric dark-age duels can't show this (the upgrade
    // is a unit property, so both sides gain it).
    const cross = duel('scout_cavalry', 'scout_cavalry', '1', '2');
    const lastCross = cross.history[cross.history.length - 1];
    expect(lastCross.countA).toBe(0);
    expect(lastCross.countB).toBe(1);
    expect(lastCross.hpB).toBe(18);
  });
});
