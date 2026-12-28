# STROYKIT Content Studio v1.1 — first functional release

Content Studio is a **separate section** of the existing Audience Graph application, using the **same Supabase project**, the **same Render service** and the **same HTTP Basic authentication**.

## What the first version does

- `GET /studio` provides a separate Content Studio interface. The old Audience Graph remains available at `/`.
- Ideas use an approved B01–B14 pain, one real STROYKIT product, a concrete problem and an independent mass-audience hook. Existing portrait IDs are optional references, not an audience-reach restriction.
- The scenario generator suggests **three distinct strategies** for each product: mass entry, a bridge to purchase, and deep technical utility. It selectively uses Anderson, SCQA, Reynolds, Heath, Berger and Fitzpatrick. These are editorial drafts, not tested facts or predictions.
- Preproduction stores the selected scenario, characters, locations, visual plan, technical proof, sound/music plan, brand/product integration, timing, budget and approvals.
- Production stores links to keyframes, silent MP4, final video and QA gates (continuity, technical truth, sound, safe area).
- Publication stores date, platform, mode (trial/regular), creative version, URL and caption.
- Analysis links **actual imported platform metrics** by `strategy_id = Studio project UUID`. Only the latest snapshot per (platform, post_id) is shown, so periodically exported metrics are not falsely summed.
- User-reviewed change proposals use the existing `rule_change_proposals` table. Approving a proposal does not silently rewrite Audience Graph logic.
- A new cycle creates a linked idea/project (`parent_project_id`, incremented `cycle`); earlier cycle history is preserved.
- Projects and history are persisted to two new private Supabase tables: `studio_projects`, `studio_events`.

## Deployment order (important)

1. In the **same existing Supabase project**, open SQL Editor and run **`studio_migration.sql`** once. It is idempotent and only adds two new tables, their indexes, and RLS. It does **not** change existing portraits or graph tables.
2. Extract **all files** from this ZIP to the **root** of the existing GitHub repository `paramour541-lang/stroykit-audience-graph`, replacing the files with the same names. Do not upload a parent folder.
3. Manually deploy the existing Render service `stroykit-audience-graph` (auto-deploy is disabled). The app remains at `https://stroykit-audience-graph.onrender.com` and the studio is at `https://stroykit-audience-graph.onrender.com/studio`.
4. Log in using existing dashboard credentials. They do not appear in client-side code or ZIP.
5. Create one test project, select snow guards, generate three scenarios, save and approve a preproduction stage, and confirm the project persists after reloading the page.
6. Import real social analytics through the Studio analysis stage or the original Audience Graph analytics section. Required columns include `platform`, `post_id`, `post_url`, `measured_at` (ISO timestamp with timezone) and `source_type=platform_export`. The Studio importer adds the project UUID, product ID, pain and creative version automatically.

**Compatibility:** The adapter supports both `SUPABASE_SERVICE_KEY` and the already configured `SUPABASE_SERVICE_ROLE_KEY` on Render. No changes to the existing secret value are required.

## Scope and limitations

- This is a working *first version* of the studio code, **not an already deployed live application**. The build was tested against mocked databases and browsers; live authenticated Supabase persistence must be verified after migration and Git/Render deployment.
- It does not automatically create media or spend fal/MiniMax credits.
- The initial generator uses product-specific, hand-authored mechanical/story starting points; it is **not** an AI model that independently researches any possible new problem. Editors can rewrite all preproduction fields and choose/approve the final scenario.
- Google Sheets portrait matrix is untouched. Product and pain choice lists reuse the existing application taxonomy; optional portrait references are stored as IDs. Live Sheets-to-Supabase sync is not added here.
- No direct publishing to social networks; entries describe actual manual publication.
- No fabricated views or conversions; performance suggestions are explicitly proposals for testing rather than causal claims.
- CSV imports may hold multiple snapshots; summary displays the latest snapshot per publication. Distinct video versions must have stable, unique `post_id` values supplied by the platform and meaningful `creative_version` labels.
- For reliable commercial conclusions, Ozon conversions require proper attribution; the studio does not infer a sale from a view.

## Project lifecycle

```
EXISTING MATRIX (read-only context)
      |
      v
 IDEA → PREPRODUCTION → PRODUCTION → PUBLICATION → ANALYSIS
  ^                                                   |
  |                   next cycle                      |
  +---------------------------------------------------+
```

A decision from the analysis is not an automatic rule update; a separate human-reviewed change proposal is required.

## Files changed/added

- Updated `server.py`, `supabase_adapter.py`, `index.html`.
- Added `content_studio.py`, `studio.html`, `studio_migration.sql`.
- Added test modules `test_content_studio.py` and `test_studio_api.py`.
- Existing Audience Graph routes, assortment content engine, metrics importer and tests retained.

## Verification

```sh
python -m unittest discover -p 'test_*.py' -v
python -m compileall -q server.py content_studio.py supabase_adapter.py live_research.py profile_strategy.py video_analytics.py
node --check /path/to/extracted/studio.js  # syntax of inline studio.html script
```

A browser smoke test with mocked API responses navigated from idea through analysis. It did not contact the actual Supabase project or Render service.
