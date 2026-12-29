v {xschem version=3.4.7 file_version=1.2}
G {}
K {type=subcircuit}
V {}
S {}
E {}
T {Masked differential write driver} 0 -140 0 0 0.45 0.45 {}
C {devices/ipin.sym} 0 -90 0 0 {name=p1 lab=WR sim_pinnumber=1}
C {devices/ipin.sym} 0 -60 0 0 {name=p2 lab=MASK sim_pinnumber=2}
C {devices/ipin.sym} 0 -30 0 0 {name=p3 lab=DIN sim_pinnumber=3}
C {devices/iopin.sym} 200 -90 0 0 {name=p4 lab=IO sim_pinnumber=4}
C {devices/iopin.sym} 200 -60 0 0 {name=p5 lab=IOB sim_pinnumber=5}
C {devices/iopin.sym} 200 -30 0 0 {name=p6 lab=VDD sim_pinnumber=6}
C {devices/iopin.sym} 400 -90 0 0 {name=p7 lab=VSS sim_pinnumber=7}
T {Write inhibit} 0 20 0 0 0.45 0.45 {}
C {sky130_fd_pr/pfet_01v8.sym} 80 170 0 0 {name=MpINHIBIT0 L=0.15 W=1.5 nf=1 mult=1}
N 30 170 60 170 {lab=WR}
C {devices/lab_pin.sym} 30 170 0 0 {name=l1 lab=WR}
N 100 170 230 170 {lab=VDD}
C {devices/lab_pin.sym} 230 170 0 1 {name=l2 lab=VDD}
N 100 110 100 140 {lab=VDD}
N 100 200 100 230 {lab=INHIBIT}
C {sky130_fd_pr/pfet_01v8.sym} 370 170 0 0 {name=MpINHIBIT1 L=0.15 W=1.5 nf=1 mult=1}
N 320 170 350 170 {lab=MASK}
C {devices/lab_pin.sym} 320 170 0 0 {name=l3 lab=MASK}
N 390 170 520 170 {lab=VDD}
C {devices/lab_pin.sym} 520 170 0 1 {name=l4 lab=VDD}
N 390 110 390 140 {lab=VDD}
N 390 200 390 230 {lab=INHIBIT}
N 100 110 390 110 {lab=VDD}
N 100 230 390 230 {lab=INHIBIT}
C {devices/lab_pin.sym} 100 110 0 0 {name=l5 lab=VDD}
C {devices/lab_pin.sym} 100 230 0 0 {name=l6 lab=INHIBIT}
C {sky130_fd_pr/nfet_01v8.sym} 80 440 0 0 {name=MnINHIBIT0 L=0.15 W=1 nf=1 mult=1}
N 30 440 60 440 {lab=WR}
C {devices/lab_pin.sym} 30 440 0 0 {name=l7 lab=WR}
N 100 440 230 440 {lab=VSS}
C {devices/lab_pin.sym} 230 440 0 1 {name=l8 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 80 540 0 0 {name=MnINHIBIT1 L=0.15 W=1 nf=1 mult=1}
N 30 540 60 540 {lab=MASK}
C {devices/lab_pin.sym} 30 540 0 0 {name=l9 lab=MASK}
N 100 540 230 540 {lab=VSS}
C {devices/lab_pin.sym} 230 540 0 1 {name=l10 lab=VSS}
N 100 410 100 380 {lab=INHIBIT}
C {devices/lab_pin.sym} 100 380 0 0 {name=l11 lab=INHIBIT}
N 100 470 100 510 {lab=netINHIBIT}
N 100 570 100 600 {lab=VSS}
C {devices/lab_pin.sym} 100 600 0 0 {name=l12 lab=VSS}
T {Data complement} 630 20 0 0 0.45 0.45 {}
C {sky130_fd_pr/pfet_01v8.sym} 720 170 0 0 {name=MpDINB L=0.15 W=1 nf=1 mult=1}
N 670 170 700 170 {lab=DIN}
C {devices/lab_pin.sym} 670 170 0 0 {name=l13 lab=DIN}
N 740 170 870 170 {lab=VDD}
C {devices/lab_pin.sym} 870 170 0 1 {name=l14 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 720 310 0 0 {name=MnDINB L=0.15 W=0.65 nf=1 mult=1}
N 670 310 700 310 {lab=DIN}
C {devices/lab_pin.sym} 670 310 0 0 {name=l15 lab=DIN}
N 740 310 870 310 {lab=VSS}
C {devices/lab_pin.sym} 870 310 0 1 {name=l16 lab=VSS}
N 740 140 740 110 {lab=VDD}
C {devices/lab_pin.sym} 740 110 0 0 {name=l17 lab=VDD}
N 740 200 740 240 {lab=DINB}
N 740 240 740 280 {lab=DINB}
N 740 240 840 240 {lab=DINB}
C {devices/lab_pin.sym} 840 240 0 1 {name=l18 lab=DINB}
N 740 340 740 370 {lab=VSS}
C {devices/lab_pin.sym} 740 370 0 0 {name=l19 lab=VSS}
T {Write zero} 0 700 0 0 0.45 0.45 {}
C {sky130_fd_pr/pfet_01v8.sym} 80 850 0 0 {name=MpLOW00 L=0.15 W=2 nf=1 mult=1}
N 30 850 60 850 {lab=INHIBIT}
C {devices/lab_pin.sym} 30 850 0 0 {name=l20 lab=INHIBIT}
N 100 850 230 850 {lab=VDD}
C {devices/lab_pin.sym} 230 850 0 1 {name=l21 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 80 950 0 0 {name=MpLOW01 L=0.15 W=2 nf=1 mult=1}
N 30 950 60 950 {lab=DIN}
C {devices/lab_pin.sym} 30 950 0 0 {name=l22 lab=DIN}
N 100 950 230 950 {lab=VDD}
C {devices/lab_pin.sym} 230 950 0 1 {name=l23 lab=VDD}
N 100 820 100 790 {lab=VDD}
C {devices/lab_pin.sym} 100 790 0 0 {name=l24 lab=VDD}
N 100 880 100 920 {lab=netLOW0}
N 100 980 100 1010 {lab=LOW0}
C {devices/lab_pin.sym} 100 1010 0 0 {name=l25 lab=LOW0}
C {sky130_fd_pr/nfet_01v8.sym} 80 1120 0 0 {name=MnLOW00 L=0.15 W=0.65 nf=1 mult=1}
N 30 1120 60 1120 {lab=INHIBIT}
C {devices/lab_pin.sym} 30 1120 0 0 {name=l26 lab=INHIBIT}
N 100 1120 230 1120 {lab=VSS}
C {devices/lab_pin.sym} 230 1120 0 1 {name=l27 lab=VSS}
N 100 1060 100 1090 {lab=LOW0}
N 100 1150 100 1180 {lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 370 1120 0 0 {name=MnLOW01 L=0.15 W=0.65 nf=1 mult=1}
N 320 1120 350 1120 {lab=DIN}
C {devices/lab_pin.sym} 320 1120 0 0 {name=l28 lab=DIN}
N 390 1120 520 1120 {lab=VSS}
C {devices/lab_pin.sym} 520 1120 0 1 {name=l29 lab=VSS}
N 390 1060 390 1090 {lab=LOW0}
N 390 1150 390 1180 {lab=VSS}
N 100 1060 390 1060 {lab=LOW0}
N 100 1180 390 1180 {lab=VSS}
C {devices/lab_pin.sym} 100 1060 0 0 {name=l30 lab=LOW0}
C {devices/lab_pin.sym} 100 1180 0 0 {name=l31 lab=VSS}
T {Write one} 630 700 0 0 0.45 0.45 {}
C {sky130_fd_pr/pfet_01v8.sym} 720 850 0 0 {name=MpLOW10 L=0.15 W=2 nf=1 mult=1}
N 670 850 700 850 {lab=INHIBIT}
C {devices/lab_pin.sym} 670 850 0 0 {name=l32 lab=INHIBIT}
N 740 850 870 850 {lab=VDD}
C {devices/lab_pin.sym} 870 850 0 1 {name=l33 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 720 950 0 0 {name=MpLOW11 L=0.15 W=2 nf=1 mult=1}
N 670 950 700 950 {lab=DINB}
C {devices/lab_pin.sym} 670 950 0 0 {name=l34 lab=DINB}
N 740 950 870 950 {lab=VDD}
C {devices/lab_pin.sym} 870 950 0 1 {name=l35 lab=VDD}
N 740 820 740 790 {lab=VDD}
C {devices/lab_pin.sym} 740 790 0 0 {name=l36 lab=VDD}
N 740 880 740 920 {lab=netLOW1}
N 740 980 740 1010 {lab=LOW1}
C {devices/lab_pin.sym} 740 1010 0 0 {name=l37 lab=LOW1}
C {sky130_fd_pr/nfet_01v8.sym} 720 1120 0 0 {name=MnLOW10 L=0.15 W=0.65 nf=1 mult=1}
N 670 1120 700 1120 {lab=INHIBIT}
C {devices/lab_pin.sym} 670 1120 0 0 {name=l38 lab=INHIBIT}
N 740 1120 870 1120 {lab=VSS}
C {devices/lab_pin.sym} 870 1120 0 1 {name=l39 lab=VSS}
N 740 1060 740 1090 {lab=LOW1}
N 740 1150 740 1180 {lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 1010 1120 0 0 {name=MnLOW11 L=0.15 W=0.65 nf=1 mult=1}
N 960 1120 990 1120 {lab=DINB}
C {devices/lab_pin.sym} 960 1120 0 0 {name=l40 lab=DINB}
N 1030 1120 1160 1120 {lab=VSS}
C {devices/lab_pin.sym} 1160 1120 0 1 {name=l41 lab=VSS}
N 1030 1060 1030 1090 {lab=LOW1}
N 1030 1150 1030 1180 {lab=VSS}
N 740 1060 1030 1060 {lab=LOW1}
N 740 1180 1030 1180 {lab=VSS}
C {devices/lab_pin.sym} 740 1060 0 0 {name=l42 lab=LOW1}
C {devices/lab_pin.sym} 740 1180 0 0 {name=l43 lab=VSS}
T {Open-drain outputs} 1280 700 0 0 0.45 0.45 {}
C {sky130_fd_pr/nfet_01v8.sym} 1390 850 0 0 {name=MIO L=0.15 W=0.42 nf=1 mult=drive_units}
N 1340 850 1370 850 {lab=LOW0}
C {devices/lab_pin.sym} 1340 850 0 0 {name=l44 lab=LOW0}
N 1410 850 1540 850 {lab=VSS}
C {devices/lab_pin.sym} 1540 850 0 1 {name=l45 lab=VSS}
N 1410 820 1410 790 {lab=IO}
C {devices/lab_pin.sym} 1410 790 0 0 {name=l46 lab=IO}
N 1410 880 1410 910 {lab=VSS}
C {devices/lab_pin.sym} 1410 910 0 0 {name=l47 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 1390 1110 0 0 {name=MIOB L=0.15 W=0.42 nf=1 mult=drive_units}
N 1340 1110 1370 1110 {lab=LOW1}
C {devices/lab_pin.sym} 1340 1110 0 0 {name=l48 lab=LOW1}
N 1410 1110 1540 1110 {lab=VSS}
C {devices/lab_pin.sym} 1540 1110 0 1 {name=l49 lab=VSS}
N 1410 1080 1410 1050 {lab=IOB}
C {devices/lab_pin.sym} 1410 1050 0 0 {name=l50 lab=IOB}
N 1410 1140 1410 1170 {lab=VSS}
C {devices/lab_pin.sym} 1410 1170 0 0 {name=l51 lab=VSS}
C {devices/param.sym} 1290 610 0 0 {name=drive value="drive_units=8"}
