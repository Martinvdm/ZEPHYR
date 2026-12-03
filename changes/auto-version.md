### Versions from change notes: no more conflicts between pull requests
- A pull request no longer changes the version in `manifest.json` or the CHANGELOG. It adds `changes/<branch>.md` (first line `### <title>`, without a version; see `changes/README.md`).
- After the merge the release workflow gives each note the next patch version (`tools/apply_changes.py`), puts it at the top of the CHANGELOG, sets `manifest.json`, removes the note, pushes that as one commit to `main` and creates the release.
- A new check on pull requests fails when one edits `CHANGELOG.md` or changes the version; `tests/core/test_changes.py` checks the notes.
