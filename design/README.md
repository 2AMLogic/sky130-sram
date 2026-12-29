# design

Schematics (xschem). Set `PDK_ROOT` to the pinned PDK store (default `~/.ciel`);
`xschemrc` here adds the symbol paths.

| File | Contents |
|---|---|
| `input_register.sch` / `.sym` | rising-edge input register (`sky130_fd_pr__nfet_01v8` / `pfet_01v8` only) |
| `clock_buffer.sch` / `.sym` | internal clock buffer for the 46 register clock inputs |
| `input_path.sch` | netlisting top: the buffer and one register |
| `netlist/input_path.spice` | derived netlist; do not edit |

Regenerate the netlist from the repository root, after any schematic change:

```
klt netlist design/input_path.sch -o design/netlist/input_path.spice \
  --rcfile design/xschemrc --block --canonical-wrap --relative-paths
```

Add `--check` to verify the committed file. Characterization:
[`../sim/input-register`](../sim/input-register/README.md).
