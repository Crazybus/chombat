import { describe, it, expect } from 'vitest';
import { CombatSim } from '../src/sim/CombatSim';
import { units } from '../src/data/units';
import { techs } from '../src/data/techs';
import { bonuses as allBonuses } from '../src/data/bonuses';
import { TechData, UnitData } from '../src/sim/types';

const techsById: Record<number | string, TechData> = {};
Object.values(techs).forEach((t) => (techsById[t.id] = t));

function runSim(defender: UnitData) {
  const sim = new CombatSim(
    units['champion'],
    defender,
    { preset: 'champion', age: '4', civ: 'GENERIC', count: 1 },
    { preset: 'champion', age: '4', civ: 'GENERIC', count: 1 },
    techsById,
    units,
  );
  return sim.run();
}

describe('Bonus damage resistance (attribute 24)', () => {
  it('SICILIANS civ bonus should carry attr 24 damage resistance', () => {
    const sicilians = (allBonuses as any)['SICILIANS'];
    expect(sicilians).toBeDefined();
    const resist = sicilians.effects.filter((e: any) => e.attribute === 24);
    expect(resist.length).toBeGreaterThan(0);
    for (const e of resist) {
      expect(e.value).toBeCloseTo(0.4, 5);
    }
  });

  it('damage resistance reduces incoming damage in combat', () => {
    const plain = units['champion'];
    const resistant = { ...units['champion'], damageResistance: 0.4 };

    const plainResult = runSim(plain);
    const resistResult = runSim(resistant);

    // Damage per hit onto the resistant defender is 40% lower...
    expect(resistResult.history[0].dpsA).toBeCloseTo(plainResult.history[0].dpsA * 0.6, 5);
    // ...so at the moment the fight ends the resistant side is still standing
    // while the plain one is wiped out.
    expect(resistResult.armyB.remaining).toBeGreaterThan(plainResult.armyB.remaining);
  });

  it('resistance is clamped so units can never become immune', () => {
    const immune = { ...units['champion'], damageResistance: 1.5 };
    const result = runSim(immune);
    expect(result.duration).toBeGreaterThan(0);
    // Clamped at 0.9, so the defender still takes damage (never fully immune).
    expect(result.armyB.totalHp).toBeLessThan(result.armyB.initialTotalHp);
  });
});
