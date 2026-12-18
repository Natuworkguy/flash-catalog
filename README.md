# The Approved list

The extensions Flash's store shows under Approved: looked over and
approved by XN Software. Flash reads `catalog.json` from this repository's
main branch, so a change here reaches everyone without a new Flash.

- `"official": true` marks one made by XN Software (the Official tag).
- Any other entry is a community extension, and names the `"commit"` that
  was approved (all 40 characters). It installs exactly that commit, and
  moves only when the commit here changes.
- Icons and screenshots sit beside `catalog.json`.
