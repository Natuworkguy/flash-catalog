# The Approved list

The extensions Flash's store shows under Approved: looked over and
approved by XN Software. Flash reads `catalog.json` from this repository's
main branch, so a change here reaches everyone without a new Flash.

- `"official": true` marks one made by XN Software (the Official tag).
- Any other entry is a community extension, and names the `"commit"` that
  was approved (all 40 characters). It installs exactly that commit, and
  moves only when the commit here changes.
- Icons and screenshots sit beside `catalog.json`.

## Signing

Flash only takes `catalog.json` with a good `catalog.json.sig` beside it,
signed by a key whose public half ships with Flash. Without one, Flash
keeps the last list it took, so nobody between you and Flash can swap in
a list that points at a fake extension, or an older one.

Once, on your computer:

```sh
pip install cryptography
python3 sign.py keygen
git config core.hooksPath hooks
```

`keygen` keeps the key at `~/.flash-catalog/signing.key` (never in this
folder), adds its public half to `keys.txt`, and prints that line for
Flash's `flash/web/store/catalog-keys.txt`.

After that, committing a changed `catalog.json` signs it by itself (or
run `python3 sign.py`). Each signing raises `"serial"` by one; Flash never
goes back to a lower one. `python3 sign.py check` says whether the
signature is good, and runs on every push.
