import { TechTargetException } from '../sim/types';

/**
 * Special rules for tech applicability that cannot be derived from standard game data.
 * These are civilization-specific exceptions to normal tech targeting rules.
 */
export const techTargetExceptions: Record<string, TechTargetException[]> = {
  INCAS: [
    // Inca villagers (class 4) benefit from INFANTRY blacksmith upgrades
    // starting in Castle Age (AoE2 Companion civ card). The blacksmith
    // infantry line targets class 6 (Inf), which villagers never match
    // natively, so bridge them here. Cavalry-line effects (class 12) stay
    // excluded, and the dat's static class-4 attack/armor effects are
    // dropped at import (placeholder garbage, would double-count).
    { unitId: 83, building: 103, targetClass: 6, minAge: 3 },
  ],
};
