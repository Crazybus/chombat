#!/usr/bin/env python3
"""Audit civ-unique tech coverage for chombat.

A tech is "civ-unique" when it appears in exactly one civ tech tree under
dat/CivTechTrees/ (those trees are fetched from the game, not committed; see
AGENTS.md). For every unique tech this script reports:

  * the owning civ, after NON_RANKED_CIVS / NAME_CONVERSIONS filtering
    (import_game_data.py is the single source of truth for both),
  * the effect attributes chombat models (import VALID_ATTRS),
  * whether any file under tests/ references the tech.

Civs in NON_RANKED_CIVS (Athenians, Spartans, Achamenids, Macedonians,
Thracians, Puru) are not part of the ranked ladder and are skipped entirely.

Usage:
    .venv311/bin/python utils/audit_unique_techs.py [dat_dir] [repo_root]

The companion guard test, tests/UniqueTechCoverage.test.ts, hard-codes the
modelled unique-tech list; refresh that list whenever this audit changes
(entries are `[techId, 'CIV', 'tech_key'], // attrs=[...]`).
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from import_game_data import NAME_CONVERSIONS, NON_RANKED_CIVS, VALID_ATTRS  # noqa: E402

TREE_TYPES = ("Research", "UnitUpgrade", "UniqueTech")


def load_trees(dat_dir: str):
    """stem -> set of tech ids, plus id -> set of stems."""
    trees = {}
    for path in sorted(glob.glob(os.path.join(dat_dir, "CivTechTrees", "*.json"))):
        stem = os.path.basename(path)[: -len(".json")]
        with open(path) as fh:
            data = json.load(fh)
        nodes = data.get("civ_techs_buildings", []) + data.get("civ_techs_units", [])
        trees[stem] = {n["Node ID"] for n in nodes if n.get("Node Type") in TREE_TYPES}
    stems_of = {}
    for stem, ids in trees.items():
        for tid in ids:
            stems_of.setdefault(tid, set()).add(stem)
    return trees, stems_of


def load_generated(repo_root: str):
    """tech id -> (key, modelled attrs) from the generated techs.ts."""
    with open(os.path.join(repo_root, "src", "data", "techs.ts")) as fh:
        src = fh.read()
    out = {}
    for match in re.finditer(r"^  (\w+): \{(.*?)^  \},", src, re.M | re.S):
        id_match = re.search(r"id: (\d+),", match.group(2))
        if not id_match:
            continue
        tid = int(id_match.group(1))
        attrs = {int(a) for a in re.findall(r"attribute: (\d+),", match.group(2))}
        out[tid] = (match.group(1), attrs & VALID_ATTRS)
    return out


GUARD_TEST = "UniqueTechCoverage.test.ts"


def test_references(repo_root: str):
    """tech keys mentioned in tests other than the liveness guard itself."""
    refs = set()
    for path in glob.glob(os.path.join(repo_root, "tests", "*.ts")):
        if os.path.basename(path) == GUARD_TEST:
            continue  # the guard lists every key by design; it is not a dedicated test
        with open(path) as fh:
            refs |= set(re.findall(r"\b[a-z][a-z0-9_]{3,}\b", fh.read()))
    return refs


def main():
    dat_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "dat")
    repo_root = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..")
    _, stems_of = load_trees(dat_dir)
    generated = load_generated(repo_root)
    refs = test_references(repo_root)

    unique_ids = {tid for tid, stems in stems_of.items() if len(stems) == 1}
    rows = []
    for tid in sorted(unique_ids):
        stem = next(iter(stems_of[tid]))
        if stem in NON_RANKED_CIVS:
            continue  # not part of the ranked ladder; chombat ignores these
        civ = NAME_CONVERSIONS.get(stem, stem)
        key, attrs = generated.get(tid, (None, set()))
        if key is None or not attrs:
            continue  # unique tech with no modelled effects: nothing to cover
        rows.append((tid, civ, key, sorted(attrs), key in refs))

    modelled = [r for r in rows]
    untested = [r for r in rows if not r[4]]
    print(f"unique techs owned by ranked civs with modelled effects: {len(modelled)}")
    print(f"  referenced by a dedicated test: {len(modelled) - len(untested)}")
    print(f"  covered by UniqueTechCoverage liveness only: {len(untested)}")
    for tid, civ, key, attrs, tested in rows:
        flag = "test " if tested else "liveness"
        print(f"  {tid:>5} {civ:<12} {key:<28} attrs={attrs} [{flag}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())