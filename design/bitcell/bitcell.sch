v {xschem version=3.4.7 file_version=1.2}
G {}
K {type=subcircuit}
V {}
S {}
E {}
T {6T candidate bitcell} 0 -150 0 0 0.6 0.6 {}
C {devices/iopin.sym} 0 -80 0 0 {name=p1 lab=BL sim_pinnumber=1}
C {devices/iopin.sym} 0 -50 0 0 {name=p2 lab=BLB sim_pinnumber=2}
C {devices/ipin.sym} 160 -80 0 0 {name=p3 lab=WL sim_pinnumber=3}
C {devices/iopin.sym} 270 -80 0 0 {name=p4 lab=Q sim_pinnumber=4}
C {devices/iopin.sym} 270 -50 0 0 {name=p5 lab=QB sim_pinnumber=5}
C {devices/iopin.sym} 420 -80 0 0 {name=p6 lab=VDD sim_pinnumber=6}
C {devices/iopin.sym} 420 -50 0 0 {name=p7 lab=VSS sim_pinnumber=7}
C {sky130_fd_pr/pfet_01v8.sym} 170 100 0 0 {name=MPQ L=0.15 W=0.42 nf=1 mult=1}
C {sky130_fd_pr/nfet_01v8.sym} 170 270 0 0 {name=MNQ L=0.15 W=0.84 nf=1 mult=1}
N 190 130 190 240 {lab=Q}
N 190 185 240 185 {lab=Q}
C {devices/lab_pin.sym} 240 185 0 1 {name=l1 lab=Q}
N 150 100 120 100 {lab=QB}
N 120 100 120 270 {lab=QB}
N 120 270 150 270 {lab=QB}
C {devices/lab_pin.sym} 120 185 0 0 {name=l2 lab=QB}
C {devices/lab_pin.sym} 190 70 0 0 {name=l3 lab=VDD}
C {devices/lab_pin.sym} 190 100 0 1 {name=l4 lab=VDD}
C {devices/lab_pin.sym} 190 300 0 0 {name=l5 lab=VSS}
C {devices/lab_pin.sym} 190 270 0 1 {name=l6 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 420 100 0 0 {name=MPQB L=0.15 W=0.42 nf=1 mult=1}
C {sky130_fd_pr/nfet_01v8.sym} 420 270 0 0 {name=MNQB L=0.15 W=0.84 nf=1 mult=1}
N 440 130 440 240 {lab=QB}
N 440 185 490 185 {lab=QB}
C {devices/lab_pin.sym} 490 185 0 1 {name=l7 lab=QB}
N 400 100 370 100 {lab=Q}
N 370 100 370 270 {lab=Q}
N 370 270 400 270 {lab=Q}
C {devices/lab_pin.sym} 370 185 0 0 {name=l8 lab=Q}
C {devices/lab_pin.sym} 440 70 0 0 {name=l9 lab=VDD}
C {devices/lab_pin.sym} 440 100 0 1 {name=l10 lab=VDD}
C {devices/lab_pin.sym} 440 300 0 0 {name=l11 lab=VSS}
C {devices/lab_pin.sym} 440 270 0 1 {name=l12 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 50 430 0 0 {name=MAQ L=0.15 W=0.42 nf=1 mult=1}
C {devices/lab_pin.sym} 70 400 0 0 {name=l13 lab=BL}
C {devices/lab_pin.sym} 70 460 0 0 {name=l14 lab=Q}
C {devices/lab_pin.sym} 30 430 0 0 {name=l15 lab=WL}
C {devices/lab_pin.sym} 70 430 0 1 {name=l16 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 550 430 0 0 {name=MAQB L=0.15 W=0.42 nf=1 mult=1}
C {devices/lab_pin.sym} 570 400 0 0 {name=l17 lab=BLB}
C {devices/lab_pin.sym} 570 460 0 0 {name=l18 lab=QB}
C {devices/lab_pin.sym} 530 430 0 0 {name=l19 lab=WL}
C {devices/lab_pin.sym} 570 430 0 1 {name=l20 lab=VSS}
