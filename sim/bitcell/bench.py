"""Schematic read and write fixtures for the DR-0001 candidate bitcell."""

from pathlib import Path
import re

from sim.bitline.prepare import voltage_analyses
from sim.bitline.results import VOLTAGE_RANGES_V

ROOT = Path(__file__).resolve().parents[2]
CELL = ROOT / "design/bitcell/bitcell.spice"
DECODER = ROOT / "design/row_decoder/row_decoder.spice"
BITLINE = ROOT / "design/bitline"
MODEL = "$PDK_ROOT/sky130A/libs.tech/ngspice/sky130.lib.spice"


def header(name, point, weak):
    cell = CELL.read_text()
    if weak:
        # Leave the access diffusion geometry and the four latch devices alone.
        cell, count = re.subn(r"(?m)^(XMAQ[B]? .*? L=)0\.15 ", r"\g<1>8 ", cell)
        if count != 2:
            raise ValueError("expected two access transistors for the long-channel control")
    driver = re.search(r"(?ims)^\.subckt wl_drive .*?^\.ends\b[^\n]*", DECODER.read_text())
    if driver is None:
        raise ValueError("wl_drive missing from the exported row decoder")
    return f"""* {name}
.lib "{MODEL}" {point.corner.name}
.temp {point.temp_c:g}
.option scale=1u reltol=1e-4
{cell}
{driver.group()}
Vdd vdd 0 {point.vdd:g}
"""


def range_checks(circuit, step):
    """Use the same bidirectional terminal-voltage checks as the bitline bench."""
    measures = voltage_analyses(circuit, fixtures=("dut",))
    fields = " ".join(f"$&const.sample_dut_{key}" for key in VOLTAGE_RANGES_V)
    return "\n".join(["set case = sample", *measures,
                      f"echo {step} {fields} >> ranges.dat"])


def read_deck(name, point, weak):
    """Force opposite nodes on two copies. Sense DC current on a third closed latch."""
    vdd = point.vdd
    circuit = header(name, point, weak) + f"""
Xdut_wl 0 wl vdd 0 wl_drive
Vsweep sweep 0 0
Xdut_a vdd vdd wl sweep out_a vdd 0 bitcell
Xdut_b vdd vdd wl out_b sweep vdd 0 bitcell
Vsense vdd bl 0
Xdut_read bl vdd wl q qb vdd 0 bitcell
Cbl bl 0 65f
.nodeset v(q)=0 v(qb)={vdd}
"""
    return circuit + f""".control
set wr_singlescale
set wr_vecnames
set numdgt=12
dc Vsweep 0 {vdd} {vdd / 400:.12g}
echo step {" ".join(VOLTAGE_RANGES_V)} > ranges.dat
{range_checks(circuit, 0)}
wrdata read.dat v(out_a) v(out_b) i(Vsense) v(q) v(qb) v(wl)
quit
.endc
.end
"""


def write_deck(name, point, state, weak):
    vdd = point.vdd
    low, high = ("bl", "blb") if state == 0 else ("blb", "bl")
    mux_pair = "raw blb" if state == 0 else "bl raw"
    periphery = "\n".join((BITLINE / f"{block}.spice").read_text()
                          for block in ("column_mux", "write_driver", "precharge"))
    # The first attempt has no floor and measures the real driver. Each
    # following transient starts from the same DC operating point. Measuring
    # the gate crossings on every level also accounts for Miller coupling.
    last_step = round(1000 * vdd) // 25
    circuit = header(name, point, weak) + f"""
{periphery}
Vpre pre_b 0 PWL(0 0 1n 0 1.1n {vdd})
Vwr wr 0 PWL(0 0 1.5n 0 1.6n {vdd} 7.5n {vdd} 7.6n 0)
Xdut_pc pre_b bl blb vdd precharge
Xdut_idle 0 idle idleb vdd precharge
Xdut_drv wr vdd {'vdd' if state else '0'} io iob vdd 0 write_driver
Xdut_mux 0 {mux_pair} idle idleb io iob vdd 0 column_mux
Cbl bl 0 65f
Cblb blb 0 65f
Cidle idle 0 65f
Cidleb idleb 0 65f
Cio io 0 5f
Ciob iob 0 5f
* Series test source carries cell and column current through the selected
* driver. It inserts zero volts in the unperturbed (-1 V) reference run.
Vlevel level 0 -1
Bfloor {low} raw V=max(0,V(level)-V(raw))
Vwidth width 0 2
Bselect sel_b 0 V={vdd}*(1-min(1,max(0,(time-4n)/100p))+min(1,max(0,(time-4n-V(width)*1n)/100p)))
Xdut_driver sel_b near vdd 0 wl_drive
Rstrap near far 114.29
Cstrap far 0 43.92f
Cother far 0 '93.46f*63/64'
Rtap far wl 321.33
Xdut_cell bl blb wl q qb vdd 0 bitcell
.ic v(q)={vdd if state == 0 else 0} v(qb)={vdd if state == 1 else 0}
"""
    return circuit + f""".control
set numdgt=12
echo step {" ".join(VOLTAGE_RANGES_V)} > ranges.dat
let step = -1
let width_ns = 2
echo step t_rise_s t_fall_s initial_diff_v end_diff_v held_diff_v low_min_v pre_bl_v pre_blb_v high_end_v > write.dat
while step <= {last_step}
  let level_v = step*0.025
  if step < 0
    let level_v = -1
  end
  alter Vlevel = $&level_v
  let error_ns = 1
  let iteration = 0
  while abs(error_ns) > 0.001 & iteration < 5
    alter Vwidth = $&width_ns
    tran 10p 9n 0 10p
    meas tran onset when v(wl)={vdd/2} rise=1
    meas tran finish when v(wl)={vdd/2} fall=1
    let const.error_ns = 2 - (finish-onset)*1e9
    let const.width_ns = width_ns + error_ns
    let const.iteration = iteration+1
    if abs(error_ns) > 0.001 & iteration < 5
      destroy $curplot
    end
  end
  {range_checks(circuit, "$&step")}
  let diff = v(q)-v(qb)
  meas tran initial find diff at=3.95n
  meas tran ending find diff at=$&finish
  meas tran held find diff at=9n
  meas tran low_min min v({low}) from=$&onset to=$&finish
  meas tran pre_bl find v(bl) at=0.9n
  meas tran pre_blb find v(blb) at=0.9n
  meas tran high_end find v({high}) at=$&finish
  echo $&step $&onset $&finish $&initial $&ending $&held $&low_min $&pre_bl $&pre_blb $&high_end >> write.dat
  destroy $curplot
  let step = step+1
end
quit
.endc
.end
"""
