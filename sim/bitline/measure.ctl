* Four independent DC starts. Every DUT and its idle twin share solver timepoints.
foreach col 0 1
  alter Vaddr = $col
  if $col = 0
    set other = 1
  else
    set other = 0
  end
  foreach bit 0 1
    alter Vdata = $bit
    if $bit = 0
      set low = bl
      set high = blb
      set lowbus = io
      set highbus = iob
    else
      set low = blb
      set high = bl
      set lowbus = iob
      set highbus = io
    end
    tran 5p 7.4n 0 5p
    if abs(time[length(time)-1] - 7.4n) > 1e-18
      echo Error: incomplete transient
      quit 1
    end
    set case = s{$col}d{$bit}
    * TERMINAL_VOLTAGES
    meas tran low_v MIN v(w_{$low}{$col}) FROM=1n TO=3n
    meas tran weak_v MIN v(k_{$low}{$col}) FROM=1n TO=3n
    let const.{$case}_vdrv_v = low_v
    let const.{$case}_weak_v = weak_v
    let const.{$case}_size_delta_v = weak_v - low_v

    * Check the voltage ordering at both ends, with expected sign set by DIN.
    foreach op w r
      let array_diff = v({$op}_{$high}{$col}) - v({$op}_{$low}{$col})
      let bus_diff = v({$op}_{$highbus}) - v({$op}_{$lowbus})
      meas tran arr FIND array_diff AT=3n
      meas tran bus FIND bus_diff AT=3n
      let const.{$case}_{$op}_array_diff_v = arr
      let const.{$case}_{$op}_bus_diff_v = bus

      * Find the last native transient sample outside either band after assertion.
      let bl_error = abs(v({$op}_bl{$col}) - v(vdd))
      let blb_error = abs(v({$op}_blb{$col}) - v(vdd))
      meas tran start_bl FIND v({$op}_bl{$col}) AT=3.4n
      meas tran start_blb FIND v({$op}_blb{$col}) AT=3.4n
      let const.{$case}_{$op}_start_bl_v = start_bl
      let const.{$case}_{$op}_start_blb_v = start_blb
      let diff = abs(array_diff)
      let bad = (bl_error gt 20m) or (blb_error gt 20m) or (diff gt 10m)
      let index = vector(length(time))
      let last_bad = vecmax(index * bad * (time ge 3.4n - 1e-18))
      let const.{$case}_{$op}_end_diff_v = diff[length(time)-1]
      if bad[length(time)-1]
        let recovery_ns = -1
      else
        if last_bad > 0
          let recovery_ns = (time[last_bad+1] - 3.4n) / 1n
        else
          let recovery_ns = 0
        end
      end
      let const.{$case}_{$op}_recovery_ns = recovery_ns
    end

    * Peak deviation on each protected line during the 2 ns write window.
    foreach op w m
      foreach line bl blb
        let dev = abs(v({$op}_{$line}{$other}) - v({$op}i_{$line}{$other}))
        meas tran peak MAX dev FROM=1n TO=3n
        let const.{$case}_{$op}_other_{$line}_v = peak
      end
    end
    foreach line bl blb
      let dev = abs(v(m_{$line}{$col}) - v(mi_{$line}{$col}))
      meas tran peak MAX dev FROM=1n TO=3n
      let const.{$case}_m_selected_{$line}_v = peak
    end
    let const.{$case}_masked_gate_v = max(vecmax(v(xm_drv.low0)), vecmax(v(xm_drv.low1)))
  end
end
