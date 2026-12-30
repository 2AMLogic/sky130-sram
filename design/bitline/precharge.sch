v {xschem version=3.4.7 file_version=1.2}
G {}
K {type=subcircuit}
V {}
S {}
E {}
T {Bitline precharge and equalizer} 0 -140 0 0 0.45 0.45 {}
C {devices/ipin.sym} 0 -90 0 0 {name=p1 lab=PRE_B sim_pinnumber=1}
C {devices/iopin.sym} 0 -60 0 0 {name=p2 lab=BL sim_pinnumber=2}
C {devices/iopin.sym} 0 -30 0 0 {name=p3 lab=BLB sim_pinnumber=3}
C {devices/iopin.sym} 200 -90 0 0 {name=p4 lab=VDD sim_pinnumber=4}
T {Charge both lines} 0 10 0 0 0.45 0.45 {}
T {Equalize the pair} 640 10 0 0 0.45 0.45 {}
C {sky130_fd_pr/pfet_01v8.sym} 80 150 0 0 {name=MBL L=0.15 W=1 nf=1 mult=1}
N 30 150 60 150 {lab=PRE_B}
C {devices/lab_pin.sym} 30 150 0 0 {name=l1 lab=PRE_B}
N 100 150 230 150 {lab=VDD}
C {devices/lab_pin.sym} 230 150 0 1 {name=l2 lab=VDD}
N 100 120 100 90 {lab=VDD}
C {devices/lab_pin.sym} 100 90 0 0 {name=l3 lab=VDD}
N 100 180 100 210 {lab=BL}
C {devices/lab_pin.sym} 100 210 0 0 {name=l4 lab=BL}
C {sky130_fd_pr/pfet_01v8.sym} 370 150 0 0 {name=MBLB L=0.15 W=1 nf=1 mult=1}
N 320 150 350 150 {lab=PRE_B}
C {devices/lab_pin.sym} 320 150 0 0 {name=l5 lab=PRE_B}
N 390 150 520 150 {lab=VDD}
C {devices/lab_pin.sym} 520 150 0 1 {name=l6 lab=VDD}
N 390 120 390 90 {lab=VDD}
C {devices/lab_pin.sym} 390 90 0 0 {name=l7 lab=VDD}
N 390 180 390 210 {lab=BLB}
C {devices/lab_pin.sym} 390 210 0 0 {name=l8 lab=BLB}
C {sky130_fd_pr/pfet_01v8.sym} 720 150 0 0 {name=Meq L=0.15 W=0.42 nf=1 mult=1}
N 670 150 700 150 {lab=PRE_B}
C {devices/lab_pin.sym} 670 150 0 0 {name=l9 lab=PRE_B}
N 740 150 870 150 {lab=VDD}
C {devices/lab_pin.sym} 870 150 0 1 {name=l10 lab=VDD}
N 740 120 740 90 {lab=BL}
C {devices/lab_pin.sym} 740 90 0 0 {name=l11 lab=BL}
N 740 180 740 210 {lab=BLB}
C {devices/lab_pin.sym} 740 210 0 0 {name=l12 lab=BLB}
