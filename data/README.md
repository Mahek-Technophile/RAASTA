# RAASTA data folder

This folder holds reference data that is safe to ship and review. It does not
contain real personal or business data.

| Path | Purpose |
| --- | --- |
| `regulatory_sources/source_registry.json` | Snapshot of the 7 official sources seeded into the `regulatory_sources` table at startup. |
| `seed/voltforge_demo_profile.json` | The synthetic VoltForge ChargePoint Pvt. Ltd. demonstration scenario, the fields seeded on demo start, the fields intentionally left blank, the synthetic values loaded by the "Fill synthetic demo values" button, and the sample document list. |
| `fixtures/field_requirements.json` | Snapshot of the 40 MSEDCL form fields, their options, required flags, technical-confirmation flags and source IDs. |
| `fixtures/document_checklist.json` | Snapshot of the 4 document requirements, including the D-1 `BEFORE_CONNECTION_RELEASE` stage. |
| `fixtures/sample_prompts.json` | The 12 manual demo/test prompts used in the Demo Guide. |

## Runtime data (not shipped in the ZIP)

When the backend runs, it creates:

- `backend/data/raasta.db` — default SQLite database.
- `backend/data/uploads/` — uploaded/sample documents stored under random names.

Both are excluded from `RAASTA_COMPLETE_PROJECT.zip` and from git.

The live application reads the source registry and rules from the database,
which is seeded from the Python modules in `backend/app/regulatory/`. The JSON
files here are snapshots for documentation, review and offline use. If you edit
the Python modules, regenerate the snapshots (or update the JSON to match).
