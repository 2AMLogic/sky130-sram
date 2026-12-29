# signoff

The block's graded T1 state, as `klt signoff` reads it.

| File | What it is |
|---|---|
| `block-manifest.json` | The block manifest `klt signoff --manifest` grades: `sky130-sram`, `kind: analog`, and per T1 item the evidence it cites, each pinned to a `content_hash`. `pdk` is informational only; the grader reads `block`, `kind` and `evidence`. |
| `item10.json` | The T1 item 10 (repo hygiene) attestation inventory: the hygiene files bound and the audit command run. |
| `item10.envelope.json` | The item 10 attestation envelope, minted by `klt signoff --attest 10` at the pinned release and cited by the manifest. |
| `klt-version` | The one owner of the `klayout-tools` pin: a released PyPI version that every install reads (`git grep klt-version`). |

## Verdict today

Spec stage. Item 10 (repo hygiene) is `met`; items 1-9 and 11 are `unmet` /
`no_evidence`; `tier: null`, exit 3. The [row-decoder experiment](../sim/row-decoder/README.md)
and the [bitline measurements](../sim/bitline/) each characterize one periphery
component. The remaining T1 items require macro-level evidence. Each later design or verification PR cites its own passing evidence
and the manifest tightens with it: a citation only ever names evidence that
exists and grades `met`.

Reproduce from the repository root (manifest paths resolve against the working
directory):

```
uvx --from "klayout-tools==$(cat signoff/klt-version)" klt signoff --manifest signoff/block-manifest.json
```

## What CI gates (`signoff` job in `.github/workflows/ci.yml`)

1. `klt signoff --attest 10 --inventory signoff/item10.json --check signoff/item10.envelope.json`
   re-attests, re-runs the audit command and diffs against the committed
   envelope. Exit 0 means the envelope still reproduces and the hygiene gate
   still passes.
2. `klt signoff --manifest signoff/block-manifest.json --format json` renders
   the tier verdict. Exit 0 (T1) passes. Exit 3 passes only when every unmet
   T1 item is `no_evidence` and no evidence key is unmatched, so a broken,
   stale, wrong-kind or failing citation fails CI instead of hiding behind the
   same exit 3. Exit 1 or 2 (invalid manifest, grader error) fails.

## Re-minting item 10 is the repo owner's sign-off

The envelope binds `LICENSE` and `scripts/check_repo_hygiene.py` by raw-byte
hash; binds `.github/workflows/ci.yml` by its canonical YAML parse (a comment
or a reformat is not drift, any job, step or command change is); and binds
`README.md` by presence only, because its status fence is a living surface.
The audit command is `python3 scripts/check_repo_hygiene.py`.

Editing a content-bound file, changing `ci.yml` semantically, editing the
inventory, or making the audit command fail turns the envelope stale and CI
goes red. An agent must not re-mint to clear a red check: the re-mint is the
owner's action, it belongs in a pull request whose subject is the hygiene
change, and that pull request's body names the files changed.

```
uvx --from "klayout-tools==$(cat signoff/klt-version)" klt signoff --attest 10 \
  --inventory signoff/item10.json -o signoff/item10.envelope.json
```

Use the pinned release and `-o`: never the `klt` on `PATH` (an unreleased build
stamps its dev version into a committed artifact) and never `--format json >`
(that form adds a `manifest_entry` block the pinned `--check` rejects). To add
or remove a hygiene file, edit `signoff/item10.json`, re-mint, then set the
manifest's item 10 `content_hash` to the inventory hash the mint prints.

## Bumping the pin

Edit `signoff/klt-version`, re-mint, and commit both together. A new grading
build can re-word the checklist; re-read the verdict rather than assuming it
did not move.
