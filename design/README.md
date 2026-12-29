# design

Schematics (xschem) and the netlists derived from them.

| Schematic | Netlist | What it is |
|---|---|---|
| `sense_amp.sch` | `netlist/sense_amp.spice` | read sense amplifier, one per data bit: StrongARM latch with an NMOS input pair on `BL`/`BLB`, output inverters, NOR SR latch and `DOUT` buffer. `DOUT = 1` when `V(BL) > V(BLB)` at enable. |

Regenerate and check (the netlist is never edited by hand):

```sh
klt netlist design/sense_amp.sch -o design/netlist/sense_amp.spice --block \
    --rcfile design/xschemrc --relative-paths          # add --check to verify
```
