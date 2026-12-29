v {xschem version=3.4.7 file_version=1.2}
G {}
K {type=subcircuit}
V {}
S {}
E {}
T {2:1 differential column mux} 0 -140 0 0 0.45 0.45 {}
C {devices/ipin.sym} 0 -90 0 0 {name=p1 lab=SEL sim_pinnumber=1}
C {devices/iopin.sym} 0 -60 0 0 {name=p2 lab=BL0 sim_pinnumber=2}
C {devices/iopin.sym} 0 -30 0 0 {name=p3 lab=BLB0 sim_pinnumber=3}
C {devices/iopin.sym} 200 -90 0 0 {name=p4 lab=BL1 sim_pinnumber=4}
C {devices/iopin.sym} 200 -60 0 0 {name=p5 lab=BLB1 sim_pinnumber=5}
C {devices/iopin.sym} 200 -30 0 0 {name=p6 lab=IO sim_pinnumber=6}
C {devices/iopin.sym} 400 -90 0 0 {name=p7 lab=IOB sim_pinnumber=7}
C {devices/iopin.sym} 400 -60 0 0 {name=p8 lab=VDD sim_pinnumber=8}
C {devices/iopin.sym} 400 -30 0 0 {name=p9 lab=VSS sim_pinnumber=9}
T {Address complement} 0 0 0 0 0.45 0.45 {}
C {sky130_fd_pr/pfet_01v8.sym} 80 150 0 0 {name=MpSELB L=0.15 W=1 nf=1 mult=1}
N 30 150 60 150 {lab=SEL}
C {devices/lab_pin.sym} 30 150 0 0 {name=l1 lab=SEL}
N 100 150 230 150 {lab=VDD}
C {devices/lab_pin.sym} 230 150 0 1 {name=l2 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 80 290 0 0 {name=MnSELB L=0.15 W=0.65 nf=1 mult=1}
N 30 290 60 290 {lab=SEL}
C {devices/lab_pin.sym} 30 290 0 0 {name=l3 lab=SEL}
N 100 290 230 290 {lab=VSS}
C {devices/lab_pin.sym} 230 290 0 1 {name=l4 lab=VSS}
N 100 120 100 90 {lab=VDD}
C {devices/lab_pin.sym} 100 90 0 0 {name=l5 lab=VDD}
N 100 180 100 220 {lab=SELB}
N 100 220 100 260 {lab=SELB}
N 100 220 200 220 {lab=SELB}
C {devices/lab_pin.sym} 200 220 0 1 {name=l6 lab=SELB}
N 100 320 100 350 {lab=VSS}
C {devices/lab_pin.sym} 100 350 0 0 {name=l7 lab=VSS}
T {Column 0} 430 0 0 0 0.45 0.45 {}
C {sky130_fd_pr/nfet_01v8.sym} 410 160 0 0 {name=MnBL0 L=0.30 W=2 nf=1 mult=1}
N 360 160 390 160 {lab=SELB}
C {devices/lab_pin.sym} 360 160 0 0 {name=l8 lab=SELB}
N 430 160 560 160 {lab=VSS}
C {devices/lab_pin.sym} 560 160 0 1 {name=l9 lab=VSS}
N 430 80 430 130 {lab=BL0}
N 430 190 430 240 {lab=IO}
C {sky130_fd_pr/pfet_01v8.sym} 700 160 0 0 {name=MpBL0 L=0.30 W=3 nf=1 mult=1}
N 650 160 680 160 {lab=SEL}
C {devices/lab_pin.sym} 650 160 0 0 {name=l10 lab=SEL}
N 720 160 850 160 {lab=VDD}
C {devices/lab_pin.sym} 850 160 0 1 {name=l11 lab=VDD}
N 720 80 720 130 {lab=BL0}
N 720 190 720 240 {lab=IO}
N 430 80 720 80 {lab=BL0}
N 430 240 720 240 {lab=IO}
C {devices/lab_pin.sym} 430 80 0 0 {name=l12 lab=BL0}
C {devices/lab_pin.sym} 430 240 0 0 {name=l13 lab=IO}
C {sky130_fd_pr/nfet_01v8.sym} 410 440 0 0 {name=MnBLB0 L=0.30 W=2 nf=1 mult=1}
N 360 440 390 440 {lab=SELB}
C {devices/lab_pin.sym} 360 440 0 0 {name=l14 lab=SELB}
N 430 440 560 440 {lab=VSS}
C {devices/lab_pin.sym} 560 440 0 1 {name=l15 lab=VSS}
N 430 360 430 410 {lab=BLB0}
N 430 470 430 520 {lab=IOB}
C {sky130_fd_pr/pfet_01v8.sym} 700 440 0 0 {name=MpBLB0 L=0.30 W=3 nf=1 mult=1}
N 650 440 680 440 {lab=SEL}
C {devices/lab_pin.sym} 650 440 0 0 {name=l16 lab=SEL}
N 720 440 850 440 {lab=VDD}
C {devices/lab_pin.sym} 850 440 0 1 {name=l17 lab=VDD}
N 720 360 720 410 {lab=BLB0}
N 720 470 720 520 {lab=IOB}
N 430 360 720 360 {lab=BLB0}
N 430 520 720 520 {lab=IOB}
C {devices/lab_pin.sym} 430 360 0 0 {name=l18 lab=BLB0}
C {devices/lab_pin.sym} 430 520 0 0 {name=l19 lab=IOB}
T {Column 1} 1080 0 0 0 0.45 0.45 {}
C {sky130_fd_pr/nfet_01v8.sym} 1060 160 0 0 {name=MnBL1 L=0.30 W=2 nf=1 mult=1}
N 1010 160 1040 160 {lab=SEL}
C {devices/lab_pin.sym} 1010 160 0 0 {name=l20 lab=SEL}
N 1080 160 1210 160 {lab=VSS}
C {devices/lab_pin.sym} 1210 160 0 1 {name=l21 lab=VSS}
N 1080 80 1080 130 {lab=BL1}
N 1080 190 1080 240 {lab=IO}
C {sky130_fd_pr/pfet_01v8.sym} 1350 160 0 0 {name=MpBL1 L=0.30 W=3 nf=1 mult=1}
N 1300 160 1330 160 {lab=SELB}
C {devices/lab_pin.sym} 1300 160 0 0 {name=l22 lab=SELB}
N 1370 160 1500 160 {lab=VDD}
C {devices/lab_pin.sym} 1500 160 0 1 {name=l23 lab=VDD}
N 1370 80 1370 130 {lab=BL1}
N 1370 190 1370 240 {lab=IO}
N 1080 80 1370 80 {lab=BL1}
N 1080 240 1370 240 {lab=IO}
C {devices/lab_pin.sym} 1080 80 0 0 {name=l24 lab=BL1}
C {devices/lab_pin.sym} 1080 240 0 0 {name=l25 lab=IO}
C {sky130_fd_pr/nfet_01v8.sym} 1060 440 0 0 {name=MnBLB1 L=0.30 W=2 nf=1 mult=1}
N 1010 440 1040 440 {lab=SEL}
C {devices/lab_pin.sym} 1010 440 0 0 {name=l26 lab=SEL}
N 1080 440 1210 440 {lab=VSS}
C {devices/lab_pin.sym} 1210 440 0 1 {name=l27 lab=VSS}
N 1080 360 1080 410 {lab=BLB1}
N 1080 470 1080 520 {lab=IOB}
C {sky130_fd_pr/pfet_01v8.sym} 1350 440 0 0 {name=MpBLB1 L=0.30 W=3 nf=1 mult=1}
N 1300 440 1330 440 {lab=SELB}
C {devices/lab_pin.sym} 1300 440 0 0 {name=l28 lab=SELB}
N 1370 440 1500 440 {lab=VDD}
C {devices/lab_pin.sym} 1500 440 0 1 {name=l29 lab=VDD}
N 1370 360 1370 410 {lab=BLB1}
N 1370 470 1370 520 {lab=IOB}
N 1080 360 1370 360 {lab=BLB1}
N 1080 520 1370 520 {lab=IOB}
C {devices/lab_pin.sym} 1080 360 0 0 {name=l30 lab=BLB1}
C {devices/lab_pin.sym} 1080 520 0 0 {name=l31 lab=IOB}
