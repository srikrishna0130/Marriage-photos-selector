# Roadmap

Ideas the codebase has been deliberately pruned of. Each section lists
what was once there, what was removed, and what would need to come back
if the feature is reinstated. Nothing here is committed work — just notes
for future-you.

## Tagged photo export (file copy)

Originally the export dialog copied photo files into a destination folder
(grouped by category) and produced a `manifest.json`. The current
implementation only exports tag *metadata* — see `TagsDialog`.

**To bring back:**
- Restore `backend/services/export_service.py` from
  `backup/before-cleanup-2026-05-24`.
- Re-add `/api/sessions/:id/export` and `/export/preview` routes.
- Either resurrect the old `ExportDialog` or add a "Copy files" mode to
  `TagsDialog`.

## Automatic clustering (DBSCAN on timestamps)

Photos were grouped into time-based clusters so the reviewer could jump
between event phases (ceremony / reception / etc.). The DB had `clusters`
and `photos.cluster_id` columns; the UI had a `ClusterNavigator` panel.

**To bring back:**
- Re-add `clusters` table + `photos.cluster_id` to `init_db` (with a
  migration).
- Restore `services/clustering_service.py` from the backup branch.
- Add `scikit-learn` to `requirements.txt` (DBSCAN).
- Reintroduce `/api/sessions/:id/cluster`, `/api/sessions/:id/clusters`,
  `/api/clusters/:id`.
- Wire `ClusterNavigator` (still on `backup/before-cleanup-2026-05-24`)
  into `PhotoViewer`.

## Quality scoring (blur, faces, exposure, composite score)

Each photo got a 0–100 quality score from blur (Laplacian variance),
face count (Haar cascade), exposure stats, etc. The UI showed badges in
the viewer and grid.

**To bring back:**
- Restore `services/quality_analyzer.py`, `quality_scorer.py`,
  `models/photo_analysis.py` from the backup branch.
- Add `opencv-python` and `numpy` to `requirements.txt`.
- Reintroduce the `photo_analysis` table in `init_db`.
- Restore `QualityIndicators` component.

## Duplicate / similar photo detection (perceptual hashing)

Burst shots were grouped via image hash distance so the reviewer could
pick the best from a group.

**To bring back:**
- Restore `services/similarity_detector.py`.
- Add `imagehash` to `requirements.txt`.
- Add `photo_analysis.similar_group_id` back.
- Restore `SimilarPhotoGroup` component + `/similar-groups` endpoint.

## Smart sampling (3,452 → ~500 photos)

A sampling pass narrowed a huge library down to a representative ~500
for review.

**To bring back:**
- Restore `services/sampling_service.py`.
- Re-add `photo_selections.is_sampled` to the schema.
- Reintroduce `/api/sessions/:id/sample` and the sampled-only filter
  toggle in the UI.

## Combined analysis pipeline + progress polling

`services/analysis_pipeline.py` ran scan → cluster → quality → sample
together with a progress endpoint the frontend polled while the session
was in `analyzing`.

**To bring back:**
- Restore `analysis_pipeline.py`.
- Reintroduce `/api/sessions/:id/analyze` and `/analysis-progress`.
- Restore the `AnalysisProgress` component + `getAnalysisProgress` API
  call.

## Other deferred work

- **Multi-tag per photo.** Today `photo_selections.category` is a single
  string, so a photo is "YES" or "BRIDE" but not both. Splitting into a
  decision (Yes/No/Maybe) + side (Bride/Groom/Common) tag pair would let
  the UI's two button rows behave independently.
- **Drag-and-drop import.** The Tags dialog uses a file picker; a
  drop-zone would be friendlier.
- **Auto-import on session create.** If a `*.tags.json` sibling exists
  next to the photo directory, offer to import it automatically.
- **Conflict preview on import.** Show a diff of "photos that will get a
  new category" before applying, with a confirm step.
- **Linux / Mac launcher.** `start.bat`, `start_backend.cmd`,
  `start_frontend.cmd` are Windows-only. A `start.sh` would be small.
- **Packaged single-file build.** Bundle Vite output into Flask's static
  folder so the app can be run from a single `python app.py`.

## Where to find the removed code

Everything mentioned above as "restore from the backup branch" is on
`backup/before-cleanup-2026-05-24` locally. Worth pushing that branch to
a remote before pruning local history, or it's gone for good.
