# spec

The target spec and its decision records. A record's status line is set to
`RATIFIED` in the pull request that ratifies it, before any review is
requested, and the merge of that pull request, after the independent EE review
and the market review of its head and the operator's ratification, is the
ratification act (`CLAUDE.md`: ratification is a merged pull request, and the
status line merges with it).

| File | What it is |
|---|---|
| [`target-spec.md`](target-spec.md) | The target spec: every parameter row as target and stretch, its test condition, the external load model, and the PVT and statistical corner matrices. `README.md`'s table is a row-for-row copy of its summary table. |
| [`decision-records/DR-0001-target-spec.md`](decision-records/DR-0001-target-spec.md) | The decision record for the target spec (issue #1): the public comparison, the topology selection, the PDK device and metal choices, and the adopt-or-keep decisions against the sibling SRAM repos |
