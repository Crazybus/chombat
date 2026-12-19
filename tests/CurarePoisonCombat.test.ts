import { describe, it, expect } from 'vitest';
import { CombatSim } from '../src/sim/CombatSim';
import { units } from '../src/data/units';
import { techs } from '../src/data/techs';
import { TechData } from '../src/sim/types';

const techsById: Record<number | string, TechData> = {};
Object.values(techs).forEach((t) => (techsById[t.id] = t));

function runSim(withCurare: boolean) {
  const curare = techs['curare']!;
  const bonusesA = withCurare ? [{ id: curare.id.toString(), effects: curare.effects.map(() => true) }] : [];
  const sim = new CombatSim(
    units['archer'],
    units['longbowman'],
    { preset: 'archer', age: '4', civ: 'TUPI', bonuses: bonusesA, count: 1 },
    { preset: 'longbowman', age: '4', civ: 'ENGLISH', count: 1 },
    techsById,
    units,
  );
  return sim.run();
}

function hpAtTime(result: ReturnType<typeof runSim>, t: number) {
  let best = result.history[0];
  for (const h of result.history) {
    if (Math.abs(h.time - t) < Math.abs(best.time - t)) best = h;
  }
  return best.hpB;
}

describe('Curare poison DOT in combat', () => {
  it('poison turns a losing archer matchup into a winning one', () => {
    const withPoison = runSim(true);
    const withoutPoison = runSim(false);

    // Without Curare the archer loses to the longbowman; with Curare the
    // longbowman dies first (t=4s vs t=8.25s).
    expect(withoutPoison.duration).toBeGreaterThan(withPoison.duration);
    expect(hpAtTime(withPoison, 4)).toBe(0);
    expect(hpAtTime(withoutPoison, 4)).toBeGreaterThan(0);
  });

  it('lands a 5-point poison tick in a window with no direct hit', () => {
    const result = runSim(true);
    // History is sampled every 0.25s. Between t=0.75 and t=1.00 the only
    // damage source is the first poison tick (5 dmg), no attack lands.
    const before = hpAtTime(result, 0.75);
    const after = hpAtTime(result, 1.0);
    expect(before - after).toBe(5);
  });
});
