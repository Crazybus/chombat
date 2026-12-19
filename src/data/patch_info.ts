/**
 * Currency stamp for the shipped game data.
 *
 * `update` + `date` identify the AoE2:DE patch the unit/tech/building data in
 * src/data was imported from. `notesUrl` points at the official release-notes
 * hub (newest first) so visitors can compare it against the live game and tell
 * whether this build is up to date.
 *
 * Manual file (not generated): bump these three values whenever `make data`
 * is re-run from newer .dat files.
 */
export const GAME_DATA_PATCH = {
    update: 188329,
    date: '2026-10-27',
    notesUrl: 'https://www.ageofempires.com/news/category/releases?game=aoeii',
} as const;
