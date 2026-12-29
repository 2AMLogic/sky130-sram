v {xschem version=3.4.7 file_version=1.2}
G {}
K {type=subcircuit}
V {}
S {}
E {}
T {Candidate 6T bit cell, widths from DR-0001 section C (not ratified)} 0 -180 0 0 0.45 0.45 {}
C {devices/ipin.sym} 0 -150 0 0 {name=p1 lab=WL sim_pinnumber=1}
C {devices/iopin.sym} 0 -120 0 0 {name=p2 lab=BL sim_pinnumber=2}
C {devices/iopin.sym} 0 -90 0 0 {name=p3 lab=BLB sim_pinnumber=3}
C {devices/iopin.sym} 0 -60 0 0 {name=p4 lab=VDD sim_pinnumber=4}
C {devices/iopin.sym} 0 -30 0 0 {name=p5 lab=VSS sim_pinnumber=5}
C {sky130_fd_pr/pfet_01v8.sym} 100 60 0 0 {name=MPUL L=0.15 W=0.42 nf=1 mult=1}
C {devices/lab_pin.sym} 80 60 0 0 {name=l1 lab=QB}
C {devices/lab_pin.sym} 120 60 0 1 {name=l2 lab=VDD}
C {devices/lab_pin.sym} 120 30 0 0 {name=l3 lab=VDD}
C {devices/lab_pin.sym} 120 90 0 0 {name=l4 lab=Q}
C {sky130_fd_pr/pfet_01v8.sym} 400 60 0 0 {name=MPUR L=0.15 W=0.42 nf=1 mult=1}
C {devices/lab_pin.sym} 380 60 0 0 {name=l5 lab=Q}
C {devices/lab_pin.sym} 420 60 0 1 {name=l6 lab=VDD}
C {devices/lab_pin.sym} 420 30 0 0 {name=l7 lab=VDD}
C {devices/lab_pin.sym} 420 90 0 0 {name=l8 lab=QB}
C {sky130_fd_pr/nfet_01v8.sym} 100 200 0 0 {name=MPDL L=0.15 W=0.84 nf=1 mult=1}
C {devices/lab_pin.sym} 80 200 0 0 {name=l9 lab=QB}
C {devices/lab_pin.sym} 120 200 0 1 {name=l10 lab=VSS}
C {devices/lab_pin.sym} 120 170 0 0 {name=l11 lab=Q}
C {devices/lab_pin.sym} 120 230 0 0 {name=l12 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 400 200 0 0 {name=MPDR L=0.15 W=0.84 nf=1 mult=1}
C {devices/lab_pin.sym} 380 200 0 0 {name=l13 lab=Q}
C {devices/lab_pin.sym} 420 200 0 1 {name=l14 lab=VSS}
C {devices/lab_pin.sym} 420 170 0 0 {name=l15 lab=QB}
C {devices/lab_pin.sym} 420 230 0 0 {name=l16 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 700 200 0 0 {name=MAXL L=0.15 W=0.42 nf=1 mult=1}
C {devices/lab_pin.sym} 680 200 0 0 {name=l17 lab=WL}
C {devices/lab_pin.sym} 720 200 0 1 {name=l18 lab=VSS}
C {devices/lab_pin.sym} 720 170 0 0 {name=l19 lab=BL}
C {devices/lab_pin.sym} 720 230 0 0 {name=l20 lab=Q}
C {sky130_fd_pr/nfet_01v8.sym} 1000 200 0 0 {name=MAXR L=0.15 W=0.42 nf=1 mult=1}
C {devices/lab_pin.sym} 980 200 0 0 {name=l21 lab=WL}
C {devices/lab_pin.sym} 1020 200 0 1 {name=l22 lab=VSS}
C {devices/lab_pin.sym} 1020 170 0 0 {name=l23 lab=BLB}
C {devices/lab_pin.sym} 1020 230 0 0 {name=l24 lab=QB}
