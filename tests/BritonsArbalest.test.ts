import { describe, it, expect } from 'vitest';
import { analyzeArmy, getRecommendedTechs } from '../src/sim/ArmyAnalyzer';
import { units } from '../src/data/units';
import { techs } from '../src/data/techs';
import { civs } from '../src/data/civs';
import { TechData } from '../src/sim/types';

describe('Imperial Age Britons Arbalest (Real Data)', () => {
  const arbalest = units['arbalester'];

  const techsById: Record<number, TechData> = {};
  Object.values(techs).forEach((t) => (techsById[t.id] = t));

  it('should apply exactly expected techs to a Britons Arbalest', () => {
    const ageId = 4; // Imperial
    const civKey = 'BRITONS';
    const availableTechs = civs[civKey] || {};

    const recommended = getRecommendedTechs(arbalest, ageId, civKey, techsById, availableTechs);
    const names = recommended.map((t) => t.name).sort();

    const expected = [
      'Ballistics',
      'Bodkin Arrow',
      'Bracer',
      'C-Bonus, +1 Archer range',
      'C-Bonus, archer range +1',
      'Chemistry',
      'Fletching',
      'Leather Archer Armor',
      'Padded Archer Armor',
      'Ring Archer Armor',
      'British Yeoman', // renamed from "Yeomen" in the current .dat
    ].sort();

    expect(names).toEqual(expected);
  });

  it('should result in exactly 10 pierce attack and 11 range (with techs only)', () => {
    const ageId = 4;
    const civKey = 'BRITONS';
    const availableTechs = civs[civKey] || {};

    const recommended = getRecommendedTechs(arbalest, ageId, civKey, techsById, availableTechs);
    const bonuses = recommended.map((t) => ({ id: t.id.toString(), effects: t.effects.map(() => true) }));

    const analysis = analyzeArmy(
      { preset: 'arbalester', age: '4', civ: civKey, bonuses },
      { arbalester: arbalest },
      techsById,
    );

    expect(analysis?.effectiveStats.patk).toBe(10);
    expect(analysis?.effectiveStats.range).toBe(11);
  });
});
