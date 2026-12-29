v {xschem version=3.4.7 file_version=1.2}
G {}
K {type=subcircuit}
V {}
S {}
E {}
T {Self-timed access control. Generated layout: devices connect by net label.} 0 -520 0 0 0.6 0.6 {}
C {devices/ipin.sym} 0 -440 0 0 {name=p1 lab=CLKI sim_pinnumber=1}
C {devices/ipin.sym} 160 -440 0 0 {name=p2 lab=CSB_Q sim_pinnumber=2}
C {devices/ipin.sym} 320 -440 0 0 {name=p3 lab=WEB_Q sim_pinnumber=3}
C {devices/ipin.sym} 480 -440 0 0 {name=p4 lab=ADDR7_Q sim_pinnumber=4}
C {devices/opin.sym} 640 -440 0 0 {name=p5 lab=EN sim_pinnumber=5}
C {devices/opin.sym} 800 -440 0 0 {name=p6 lab=PRE_B sim_pinnumber=6}
C {devices/opin.sym} 960 -440 0 0 {name=p7 lab=SAE sim_pinnumber=7}
C {devices/opin.sym} 1120 -440 0 0 {name=p8 lab=WR sim_pinnumber=8}
C {devices/opin.sym} 1280 -440 0 0 {name=p9 lab=SEL sim_pinnumber=9}
C {devices/iopin.sym} 1440 -440 0 0 {name=p10 lab=VDD sim_pinnumber=10}
C {devices/iopin.sym} 1600 -440 0 0 {name=p11 lab=VSS sim_pinnumber=11}
C {sky130_fd_pr/pfet_01v8.sym} 0 0 0 0 {name=MPLD0 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 0 0 0 {name=l1 lab=CLKI}
C {devices/lab_pin.sym} 20 -30 0 0 {name=l2 lab=VDD}
C {devices/lab_pin.sym} 20 30 0 0 {name=l3 lab=ckd0}
C {devices/lab_pin.sym} 20 0 0 0 {name=l4 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 200 0 0 0 {name=MNLD0 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 0 0 0 {name=l5 lab=CLKI}
C {devices/lab_pin.sym} 220 -30 0 0 {name=l6 lab=ckd0}
C {devices/lab_pin.sym} 220 30 0 0 {name=l7 lab=VSS}
C {devices/lab_pin.sym} 220 0 0 0 {name=l8 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 0 0 0 {name=MPLD1 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 0 0 0 {name=l9 lab=ckd0}
C {devices/lab_pin.sym} 420 -30 0 0 {name=l10 lab=VDD}
C {devices/lab_pin.sym} 420 30 0 0 {name=l11 lab=ckd1}
C {devices/lab_pin.sym} 420 0 0 0 {name=l12 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 600 0 0 0 {name=MNLD1 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 0 0 0 {name=l13 lab=ckd0}
C {devices/lab_pin.sym} 620 -30 0 0 {name=l14 lab=ckd1}
C {devices/lab_pin.sym} 620 30 0 0 {name=l15 lab=VSS}
C {devices/lab_pin.sym} 620 0 0 0 {name=l16 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 800 0 0 0 {name=MPLD2 L=0.15 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 0 0 0 {name=l17 lab=ckd1}
C {devices/lab_pin.sym} 820 -30 0 0 {name=l18 lab=VDD}
C {devices/lab_pin.sym} 820 30 0 0 {name=l19 lab=ckd2}
C {devices/lab_pin.sym} 820 0 0 0 {name=l20 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1000 0 0 0 {name=MNLD2 L=0.15 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 0 0 0 {name=l21 lab=ckd1}
C {devices/lab_pin.sym} 1020 -30 0 0 {name=l22 lab=ckd2}
C {devices/lab_pin.sym} 1020 30 0 0 {name=l23 lab=VSS}
C {devices/lab_pin.sym} 1020 0 0 0 {name=l24 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 0 0 0 {name=MPLD3 L=0.15 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 0 0 0 {name=l25 lab=ckd2}
C {devices/lab_pin.sym} 1220 -30 0 0 {name=l26 lab=VDD}
C {devices/lab_pin.sym} 1220 30 0 0 {name=l27 lab=ckd3}
C {devices/lab_pin.sym} 1220 0 0 0 {name=l28 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1400 0 0 0 {name=MNLD3 L=0.15 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 0 0 0 {name=l29 lab=ckd2}
C {devices/lab_pin.sym} 1420 -30 0 0 {name=l30 lab=ckd3}
C {devices/lab_pin.sym} 1420 30 0 0 {name=l31 lab=VSS}
C {devices/lab_pin.sym} 1420 0 0 0 {name=l32 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 0 140 0 0 {name=MPLP0 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 140 0 0 {name=l33 lab=ckd3}
C {devices/lab_pin.sym} 20 110 0 0 {name=l34 lab=VDD}
C {devices/lab_pin.sym} 20 170 0 0 {name=l35 lab=ckp0}
C {devices/lab_pin.sym} 20 140 0 0 {name=l36 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 200 140 0 0 {name=MNLP0 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 140 0 0 {name=l37 lab=ckd3}
C {devices/lab_pin.sym} 220 110 0 0 {name=l38 lab=ckp0}
C {devices/lab_pin.sym} 220 170 0 0 {name=l39 lab=VSS}
C {devices/lab_pin.sym} 220 140 0 0 {name=l40 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 140 0 0 {name=MPLP1 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 140 0 0 {name=l41 lab=ckp0}
C {devices/lab_pin.sym} 420 110 0 0 {name=l42 lab=VDD}
C {devices/lab_pin.sym} 420 170 0 0 {name=l43 lab=ckp1}
C {devices/lab_pin.sym} 420 140 0 0 {name=l44 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 600 140 0 0 {name=MNLP1 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 140 0 0 {name=l45 lab=ckp0}
C {devices/lab_pin.sym} 620 110 0 0 {name=l46 lab=ckp1}
C {devices/lab_pin.sym} 620 170 0 0 {name=l47 lab=VSS}
C {devices/lab_pin.sym} 620 140 0 0 {name=l48 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 800 140 0 0 {name=MPLP2 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 140 0 0 {name=l49 lab=ckp1}
C {devices/lab_pin.sym} 820 110 0 0 {name=l50 lab=VDD}
C {devices/lab_pin.sym} 820 170 0 0 {name=l51 lab=ckp2}
C {devices/lab_pin.sym} 820 140 0 0 {name=l52 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1000 140 0 0 {name=MNLP2 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 140 0 0 {name=l53 lab=ckp1}
C {devices/lab_pin.sym} 1020 110 0 0 {name=l54 lab=ckp2}
C {devices/lab_pin.sym} 1020 170 0 0 {name=l55 lab=VSS}
C {devices/lab_pin.sym} 1020 140 0 0 {name=l56 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 140 0 0 {name=MPCSB L=0.15 W=1.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 140 0 0 {name=l57 lab=CSB_Q}
C {devices/lab_pin.sym} 1220 110 0 0 {name=l58 lab=VDD}
C {devices/lab_pin.sym} 1220 170 0 0 {name=l59 lab=sel_n}
C {devices/lab_pin.sym} 1220 140 0 0 {name=l60 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1400 140 0 0 {name=MNCSB L=0.15 W=0.65 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 140 0 0 {name=l61 lab=CSB_Q}
C {devices/lab_pin.sym} 1420 110 0 0 {name=l62 lab=sel_n}
C {devices/lab_pin.sym} 1420 170 0 0 {name=l63 lab=VSS}
C {devices/lab_pin.sym} 1420 140 0 0 {name=l64 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 0 280 0 0 {name=MPSET_0 L=0.15 W=1.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 280 0 0 {name=l65 lab=ckd3}
C {devices/lab_pin.sym} 20 250 0 0 {name=l66 lab=VDD}
C {devices/lab_pin.sym} 20 310 0 0 {name=l67 lab=set_b}
C {devices/lab_pin.sym} 20 280 0 0 {name=l68 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 200 280 0 0 {name=MPSET_1 L=0.15 W=1.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 280 0 0 {name=l69 lab=ckp2}
C {devices/lab_pin.sym} 220 250 0 0 {name=l70 lab=VDD}
C {devices/lab_pin.sym} 220 310 0 0 {name=l71 lab=set_b}
C {devices/lab_pin.sym} 220 280 0 0 {name=l72 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 400 280 0 0 {name=MPSET_2 L=0.15 W=1.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 280 0 0 {name=l73 lab=sel_n}
C {devices/lab_pin.sym} 420 250 0 0 {name=l74 lab=VDD}
C {devices/lab_pin.sym} 420 310 0 0 {name=l75 lab=set_b}
C {devices/lab_pin.sym} 420 280 0 0 {name=l76 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 600 280 0 0 {name=MNSET_0 L=0.15 W=1.9500000000000002 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 280 0 0 {name=l77 lab=ckd3}
C {devices/lab_pin.sym} 620 250 0 0 {name=l78 lab=set_b}
C {devices/lab_pin.sym} 620 310 0 0 {name=l79 lab=SET_s0}
C {devices/lab_pin.sym} 620 280 0 0 {name=l80 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 800 280 0 0 {name=MNSET_1 L=0.15 W=1.9500000000000002 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 280 0 0 {name=l81 lab=ckp2}
C {devices/lab_pin.sym} 820 250 0 0 {name=l82 lab=SET_s0}
C {devices/lab_pin.sym} 820 310 0 0 {name=l83 lab=SET_s1}
C {devices/lab_pin.sym} 820 280 0 0 {name=l84 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 1000 280 0 0 {name=MNSET_2 L=0.15 W=1.9500000000000002 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 280 0 0 {name=l85 lab=sel_n}
C {devices/lab_pin.sym} 1020 250 0 0 {name=l86 lab=SET_s1}
C {devices/lab_pin.sym} 1020 310 0 0 {name=l87 lab=VSS}
C {devices/lab_pin.sym} 1020 280 0 0 {name=l88 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 280 0 0 {name=MPLQ_0 L=0.15 W=1.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 280 0 0 {name=l89 lab=set_b}
C {devices/lab_pin.sym} 1220 250 0 0 {name=l90 lab=VDD}
C {devices/lab_pin.sym} 1220 310 0 0 {name=l91 lab=q}
C {devices/lab_pin.sym} 1220 280 0 0 {name=l92 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 1400 280 0 0 {name=MPLQ_1 L=0.15 W=1.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 280 0 0 {name=l93 lab=qb}
C {devices/lab_pin.sym} 1420 250 0 0 {name=l94 lab=VDD}
C {devices/lab_pin.sym} 1420 310 0 0 {name=l95 lab=q}
C {devices/lab_pin.sym} 1420 280 0 0 {name=l96 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 0 420 0 0 {name=MNLQ_0 L=0.15 W=1.3 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 420 0 0 {name=l97 lab=set_b}
C {devices/lab_pin.sym} 20 390 0 0 {name=l98 lab=q}
C {devices/lab_pin.sym} 20 450 0 0 {name=l99 lab=LQ_s0}
C {devices/lab_pin.sym} 20 420 0 0 {name=l100 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 200 420 0 0 {name=MNLQ_1 L=0.15 W=1.3 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 420 0 0 {name=l101 lab=qb}
C {devices/lab_pin.sym} 220 390 0 0 {name=l102 lab=LQ_s0}
C {devices/lab_pin.sym} 220 450 0 0 {name=l103 lab=VSS}
C {devices/lab_pin.sym} 220 420 0 0 {name=l104 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 420 0 0 {name=MPLQB_0 L=0.15 W=1.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 420 0 0 {name=l105 lab=q}
C {devices/lab_pin.sym} 420 390 0 0 {name=l106 lab=VDD}
C {devices/lab_pin.sym} 420 450 0 0 {name=l107 lab=qb}
C {devices/lab_pin.sym} 420 420 0 0 {name=l108 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 600 420 0 0 {name=MPLQB_1 L=0.15 W=1.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 420 0 0 {name=l109 lab=rst_b}
C {devices/lab_pin.sym} 620 390 0 0 {name=l110 lab=VDD}
C {devices/lab_pin.sym} 620 450 0 0 {name=l111 lab=qb}
C {devices/lab_pin.sym} 620 420 0 0 {name=l112 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 800 420 0 0 {name=MNLQB_0 L=0.15 W=1.3 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 420 0 0 {name=l113 lab=q}
C {devices/lab_pin.sym} 820 390 0 0 {name=l114 lab=qb}
C {devices/lab_pin.sym} 820 450 0 0 {name=l115 lab=LQB_s0}
C {devices/lab_pin.sym} 820 420 0 0 {name=l116 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 1000 420 0 0 {name=MNLQB_1 L=0.15 W=1.3 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 420 0 0 {name=l117 lab=rst_b}
C {devices/lab_pin.sym} 1020 390 0 0 {name=l118 lab=LQB_s0}
C {devices/lab_pin.sym} 1020 450 0 0 {name=l119 lab=VSS}
C {devices/lab_pin.sym} 1020 420 0 0 {name=l120 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 420 0 0 {name=MPDN1_0 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 420 0 0 {name=l121 lab=q}
C {devices/lab_pin.sym} 1220 390 0 0 {name=l122 lab=VDD}
C {devices/lab_pin.sym} 1220 450 0 0 {name=l123 lab=x1}
C {devices/lab_pin.sym} 1220 420 0 0 {name=l124 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 1400 420 0 0 {name=MPDN1_1 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 420 0 0 {name=l125 lab=q}
C {devices/lab_pin.sym} 1420 390 0 0 {name=l126 lab=VDD}
C {devices/lab_pin.sym} 1420 450 0 0 {name=l127 lab=x1}
C {devices/lab_pin.sym} 1420 420 0 0 {name=l128 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 0 560 0 0 {name=MNDN1_0 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 560 0 0 {name=l129 lab=q}
C {devices/lab_pin.sym} 20 530 0 0 {name=l130 lab=x1}
C {devices/lab_pin.sym} 20 590 0 0 {name=l131 lab=DN1_s0}
C {devices/lab_pin.sym} 20 560 0 0 {name=l132 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 200 560 0 0 {name=MNDN1_1 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 560 0 0 {name=l133 lab=q}
C {devices/lab_pin.sym} 220 530 0 0 {name=l134 lab=DN1_s0}
C {devices/lab_pin.sym} 220 590 0 0 {name=l135 lab=VSS}
C {devices/lab_pin.sym} 220 560 0 0 {name=l136 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 560 0 0 {name=MPDI1 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 560 0 0 {name=l137 lab=x1}
C {devices/lab_pin.sym} 420 530 0 0 {name=l138 lab=VDD}
C {devices/lab_pin.sym} 420 590 0 0 {name=l139 lab=t1}
C {devices/lab_pin.sym} 420 560 0 0 {name=l140 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 600 560 0 0 {name=MNDI1 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 560 0 0 {name=l141 lab=x1}
C {devices/lab_pin.sym} 620 530 0 0 {name=l142 lab=t1}
C {devices/lab_pin.sym} 620 590 0 0 {name=l143 lab=VSS}
C {devices/lab_pin.sym} 620 560 0 0 {name=l144 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 800 560 0 0 {name=MPDN2_0 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 560 0 0 {name=l145 lab=t1}
C {devices/lab_pin.sym} 820 530 0 0 {name=l146 lab=VDD}
C {devices/lab_pin.sym} 820 590 0 0 {name=l147 lab=x2}
C {devices/lab_pin.sym} 820 560 0 0 {name=l148 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 1000 560 0 0 {name=MPDN2_1 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 560 0 0 {name=l149 lab=q}
C {devices/lab_pin.sym} 1020 530 0 0 {name=l150 lab=VDD}
C {devices/lab_pin.sym} 1020 590 0 0 {name=l151 lab=x2}
C {devices/lab_pin.sym} 1020 560 0 0 {name=l152 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1200 560 0 0 {name=MNDN2_0 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 560 0 0 {name=l153 lab=t1}
C {devices/lab_pin.sym} 1220 530 0 0 {name=l154 lab=x2}
C {devices/lab_pin.sym} 1220 590 0 0 {name=l155 lab=DN2_s0}
C {devices/lab_pin.sym} 1220 560 0 0 {name=l156 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 1400 560 0 0 {name=MNDN2_1 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 560 0 0 {name=l157 lab=q}
C {devices/lab_pin.sym} 1420 530 0 0 {name=l158 lab=DN2_s0}
C {devices/lab_pin.sym} 1420 590 0 0 {name=l159 lab=VSS}
C {devices/lab_pin.sym} 1420 560 0 0 {name=l160 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 0 700 0 0 {name=MPDI2 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 700 0 0 {name=l161 lab=x2}
C {devices/lab_pin.sym} 20 670 0 0 {name=l162 lab=VDD}
C {devices/lab_pin.sym} 20 730 0 0 {name=l163 lab=t2}
C {devices/lab_pin.sym} 20 700 0 0 {name=l164 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 200 700 0 0 {name=MNDI2 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 700 0 0 {name=l165 lab=x2}
C {devices/lab_pin.sym} 220 670 0 0 {name=l166 lab=t2}
C {devices/lab_pin.sym} 220 730 0 0 {name=l167 lab=VSS}
C {devices/lab_pin.sym} 220 700 0 0 {name=l168 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 700 0 0 {name=MPDN3_0 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 700 0 0 {name=l169 lab=t2}
C {devices/lab_pin.sym} 420 670 0 0 {name=l170 lab=VDD}
C {devices/lab_pin.sym} 420 730 0 0 {name=l171 lab=x3}
C {devices/lab_pin.sym} 420 700 0 0 {name=l172 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 600 700 0 0 {name=MPDN3_1 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 700 0 0 {name=l173 lab=q}
C {devices/lab_pin.sym} 620 670 0 0 {name=l174 lab=VDD}
C {devices/lab_pin.sym} 620 730 0 0 {name=l175 lab=x3}
C {devices/lab_pin.sym} 620 700 0 0 {name=l176 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 800 700 0 0 {name=MNDN3_0 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 700 0 0 {name=l177 lab=t2}
C {devices/lab_pin.sym} 820 670 0 0 {name=l178 lab=x3}
C {devices/lab_pin.sym} 820 730 0 0 {name=l179 lab=DN3_s0}
C {devices/lab_pin.sym} 820 700 0 0 {name=l180 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 1000 700 0 0 {name=MNDN3_1 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 700 0 0 {name=l181 lab=q}
C {devices/lab_pin.sym} 1020 670 0 0 {name=l182 lab=DN3_s0}
C {devices/lab_pin.sym} 1020 730 0 0 {name=l183 lab=VSS}
C {devices/lab_pin.sym} 1020 700 0 0 {name=l184 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 700 0 0 {name=MPDI3 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 700 0 0 {name=l185 lab=x3}
C {devices/lab_pin.sym} 1220 670 0 0 {name=l186 lab=VDD}
C {devices/lab_pin.sym} 1220 730 0 0 {name=l187 lab=t3}
C {devices/lab_pin.sym} 1220 700 0 0 {name=l188 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1400 700 0 0 {name=MNDI3 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 700 0 0 {name=l189 lab=x3}
C {devices/lab_pin.sym} 1420 670 0 0 {name=l190 lab=t3}
C {devices/lab_pin.sym} 1420 730 0 0 {name=l191 lab=VSS}
C {devices/lab_pin.sym} 1420 700 0 0 {name=l192 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 0 840 0 0 {name=MPDN4_0 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 840 0 0 {name=l193 lab=t3}
C {devices/lab_pin.sym} 20 810 0 0 {name=l194 lab=VDD}
C {devices/lab_pin.sym} 20 870 0 0 {name=l195 lab=x4}
C {devices/lab_pin.sym} 20 840 0 0 {name=l196 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 200 840 0 0 {name=MPDN4_1 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 840 0 0 {name=l197 lab=q}
C {devices/lab_pin.sym} 220 810 0 0 {name=l198 lab=VDD}
C {devices/lab_pin.sym} 220 870 0 0 {name=l199 lab=x4}
C {devices/lab_pin.sym} 220 840 0 0 {name=l200 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 400 840 0 0 {name=MNDN4_0 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 840 0 0 {name=l201 lab=t3}
C {devices/lab_pin.sym} 420 810 0 0 {name=l202 lab=x4}
C {devices/lab_pin.sym} 420 870 0 0 {name=l203 lab=DN4_s0}
C {devices/lab_pin.sym} 420 840 0 0 {name=l204 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 600 840 0 0 {name=MNDN4_1 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 840 0 0 {name=l205 lab=q}
C {devices/lab_pin.sym} 620 810 0 0 {name=l206 lab=DN4_s0}
C {devices/lab_pin.sym} 620 870 0 0 {name=l207 lab=VSS}
C {devices/lab_pin.sym} 620 840 0 0 {name=l208 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 800 840 0 0 {name=MPDI4 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 840 0 0 {name=l209 lab=x4}
C {devices/lab_pin.sym} 820 810 0 0 {name=l210 lab=VDD}
C {devices/lab_pin.sym} 820 870 0 0 {name=l211 lab=t4}
C {devices/lab_pin.sym} 820 840 0 0 {name=l212 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1000 840 0 0 {name=MNDI4 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 840 0 0 {name=l213 lab=x4}
C {devices/lab_pin.sym} 1020 810 0 0 {name=l214 lab=t4}
C {devices/lab_pin.sym} 1020 870 0 0 {name=l215 lab=VSS}
C {devices/lab_pin.sym} 1020 840 0 0 {name=l216 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 840 0 0 {name=MPDN5_0 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 840 0 0 {name=l217 lab=t4}
C {devices/lab_pin.sym} 1220 810 0 0 {name=l218 lab=VDD}
C {devices/lab_pin.sym} 1220 870 0 0 {name=l219 lab=x5}
C {devices/lab_pin.sym} 1220 840 0 0 {name=l220 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 1400 840 0 0 {name=MPDN5_1 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 840 0 0 {name=l221 lab=q}
C {devices/lab_pin.sym} 1420 810 0 0 {name=l222 lab=VDD}
C {devices/lab_pin.sym} 1420 870 0 0 {name=l223 lab=x5}
C {devices/lab_pin.sym} 1420 840 0 0 {name=l224 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 0 980 0 0 {name=MNDN5_0 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 980 0 0 {name=l225 lab=t4}
C {devices/lab_pin.sym} 20 950 0 0 {name=l226 lab=x5}
C {devices/lab_pin.sym} 20 1010 0 0 {name=l227 lab=DN5_s0}
C {devices/lab_pin.sym} 20 980 0 0 {name=l228 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 200 980 0 0 {name=MNDN5_1 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 980 0 0 {name=l229 lab=q}
C {devices/lab_pin.sym} 220 950 0 0 {name=l230 lab=DN5_s0}
C {devices/lab_pin.sym} 220 1010 0 0 {name=l231 lab=VSS}
C {devices/lab_pin.sym} 220 980 0 0 {name=l232 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 980 0 0 {name=MPDI5 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 980 0 0 {name=l233 lab=x5}
C {devices/lab_pin.sym} 420 950 0 0 {name=l234 lab=VDD}
C {devices/lab_pin.sym} 420 1010 0 0 {name=l235 lab=t5}
C {devices/lab_pin.sym} 420 980 0 0 {name=l236 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 600 980 0 0 {name=MNDI5 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 980 0 0 {name=l237 lab=x5}
C {devices/lab_pin.sym} 620 950 0 0 {name=l238 lab=t5}
C {devices/lab_pin.sym} 620 1010 0 0 {name=l239 lab=VSS}
C {devices/lab_pin.sym} 620 980 0 0 {name=l240 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 800 980 0 0 {name=MPDN6_0 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 980 0 0 {name=l241 lab=t5}
C {devices/lab_pin.sym} 820 950 0 0 {name=l242 lab=VDD}
C {devices/lab_pin.sym} 820 1010 0 0 {name=l243 lab=x6}
C {devices/lab_pin.sym} 820 980 0 0 {name=l244 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 1000 980 0 0 {name=MPDN6_1 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 980 0 0 {name=l245 lab=q}
C {devices/lab_pin.sym} 1020 950 0 0 {name=l246 lab=VDD}
C {devices/lab_pin.sym} 1020 1010 0 0 {name=l247 lab=x6}
C {devices/lab_pin.sym} 1020 980 0 0 {name=l248 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1200 980 0 0 {name=MNDN6_0 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 980 0 0 {name=l249 lab=t5}
C {devices/lab_pin.sym} 1220 950 0 0 {name=l250 lab=x6}
C {devices/lab_pin.sym} 1220 1010 0 0 {name=l251 lab=DN6_s0}
C {devices/lab_pin.sym} 1220 980 0 0 {name=l252 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 1400 980 0 0 {name=MNDN6_1 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 980 0 0 {name=l253 lab=q}
C {devices/lab_pin.sym} 1420 950 0 0 {name=l254 lab=DN6_s0}
C {devices/lab_pin.sym} 1420 1010 0 0 {name=l255 lab=VSS}
C {devices/lab_pin.sym} 1420 980 0 0 {name=l256 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 0 1120 0 0 {name=MPDI6 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 1120 0 0 {name=l257 lab=x6}
C {devices/lab_pin.sym} 20 1090 0 0 {name=l258 lab=VDD}
C {devices/lab_pin.sym} 20 1150 0 0 {name=l259 lab=t6}
C {devices/lab_pin.sym} 20 1120 0 0 {name=l260 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 200 1120 0 0 {name=MNDI6 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 1120 0 0 {name=l261 lab=x6}
C {devices/lab_pin.sym} 220 1090 0 0 {name=l262 lab=t6}
C {devices/lab_pin.sym} 220 1150 0 0 {name=l263 lab=VSS}
C {devices/lab_pin.sym} 220 1120 0 0 {name=l264 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 1120 0 0 {name=MPDN7_0 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 1120 0 0 {name=l265 lab=t6}
C {devices/lab_pin.sym} 420 1090 0 0 {name=l266 lab=VDD}
C {devices/lab_pin.sym} 420 1150 0 0 {name=l267 lab=x7}
C {devices/lab_pin.sym} 420 1120 0 0 {name=l268 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 600 1120 0 0 {name=MPDN7_1 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 1120 0 0 {name=l269 lab=q}
C {devices/lab_pin.sym} 620 1090 0 0 {name=l270 lab=VDD}
C {devices/lab_pin.sym} 620 1150 0 0 {name=l271 lab=x7}
C {devices/lab_pin.sym} 620 1120 0 0 {name=l272 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 800 1120 0 0 {name=MNDN7_0 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 1120 0 0 {name=l273 lab=t6}
C {devices/lab_pin.sym} 820 1090 0 0 {name=l274 lab=x7}
C {devices/lab_pin.sym} 820 1150 0 0 {name=l275 lab=DN7_s0}
C {devices/lab_pin.sym} 820 1120 0 0 {name=l276 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 1000 1120 0 0 {name=MNDN7_1 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 1120 0 0 {name=l277 lab=q}
C {devices/lab_pin.sym} 1020 1090 0 0 {name=l278 lab=DN7_s0}
C {devices/lab_pin.sym} 1020 1150 0 0 {name=l279 lab=VSS}
C {devices/lab_pin.sym} 1020 1120 0 0 {name=l280 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 1120 0 0 {name=MPDI7 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 1120 0 0 {name=l281 lab=x7}
C {devices/lab_pin.sym} 1220 1090 0 0 {name=l282 lab=VDD}
C {devices/lab_pin.sym} 1220 1150 0 0 {name=l283 lab=t7}
C {devices/lab_pin.sym} 1220 1120 0 0 {name=l284 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1400 1120 0 0 {name=MNDI7 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 1120 0 0 {name=l285 lab=x7}
C {devices/lab_pin.sym} 1420 1090 0 0 {name=l286 lab=t7}
C {devices/lab_pin.sym} 1420 1150 0 0 {name=l287 lab=VSS}
C {devices/lab_pin.sym} 1420 1120 0 0 {name=l288 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 0 1260 0 0 {name=MPDN8_0 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 1260 0 0 {name=l289 lab=t7}
C {devices/lab_pin.sym} 20 1230 0 0 {name=l290 lab=VDD}
C {devices/lab_pin.sym} 20 1290 0 0 {name=l291 lab=x8}
C {devices/lab_pin.sym} 20 1260 0 0 {name=l292 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 200 1260 0 0 {name=MPDN8_1 L=0.5 W=0.42 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 1260 0 0 {name=l293 lab=q}
C {devices/lab_pin.sym} 220 1230 0 0 {name=l294 lab=VDD}
C {devices/lab_pin.sym} 220 1290 0 0 {name=l295 lab=x8}
C {devices/lab_pin.sym} 220 1260 0 0 {name=l296 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 400 1260 0 0 {name=MNDN8_0 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 1260 0 0 {name=l297 lab=t7}
C {devices/lab_pin.sym} 420 1230 0 0 {name=l298 lab=x8}
C {devices/lab_pin.sym} 420 1290 0 0 {name=l299 lab=DN8_s0}
C {devices/lab_pin.sym} 420 1260 0 0 {name=l300 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 600 1260 0 0 {name=MNDN8_1 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 1260 0 0 {name=l301 lab=q}
C {devices/lab_pin.sym} 620 1230 0 0 {name=l302 lab=DN8_s0}
C {devices/lab_pin.sym} 620 1290 0 0 {name=l303 lab=VSS}
C {devices/lab_pin.sym} 620 1260 0 0 {name=l304 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 800 1260 0 0 {name=MPDI8 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 1260 0 0 {name=l305 lab=x8}
C {devices/lab_pin.sym} 820 1230 0 0 {name=l306 lab=VDD}
C {devices/lab_pin.sym} 820 1290 0 0 {name=l307 lab=t8}
C {devices/lab_pin.sym} 820 1260 0 0 {name=l308 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1000 1260 0 0 {name=MNDI8 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 1260 0 0 {name=l309 lab=x8}
C {devices/lab_pin.sym} 1020 1230 0 0 {name=l310 lab=t8}
C {devices/lab_pin.sym} 1020 1290 0 0 {name=l311 lab=VSS}
C {devices/lab_pin.sym} 1020 1260 0 0 {name=l312 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 1260 0 0 {name=MPRST L=0.15 W=1.0 nf=1 mult=2
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 1260 0 0 {name=l313 lab=t8}
C {devices/lab_pin.sym} 1220 1230 0 0 {name=l314 lab=VDD}
C {devices/lab_pin.sym} 1220 1290 0 0 {name=l315 lab=rst_b}
C {devices/lab_pin.sym} 1220 1260 0 0 {name=l316 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1400 1260 0 0 {name=MNRST L=0.15 W=0.65 nf=1 mult=2
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 1260 0 0 {name=l317 lab=t8}
C {devices/lab_pin.sym} 1420 1230 0 0 {name=l318 lab=rst_b}
C {devices/lab_pin.sym} 1420 1290 0 0 {name=l319 lab=VSS}
C {devices/lab_pin.sym} 1420 1260 0 0 {name=l320 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 0 1400 0 0 {name=MPT1 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 1400 0 0 {name=l321 lab=q}
C {devices/lab_pin.sym} 20 1370 0 0 {name=l322 lab=VDD}
C {devices/lab_pin.sym} 20 1430 0 0 {name=l323 lab=qd1}
C {devices/lab_pin.sym} 20 1400 0 0 {name=l324 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 200 1400 0 0 {name=MNT1 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 1400 0 0 {name=l325 lab=q}
C {devices/lab_pin.sym} 220 1370 0 0 {name=l326 lab=qd1}
C {devices/lab_pin.sym} 220 1430 0 0 {name=l327 lab=VSS}
C {devices/lab_pin.sym} 220 1400 0 0 {name=l328 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 1400 0 0 {name=MPT2 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 1400 0 0 {name=l329 lab=qd1}
C {devices/lab_pin.sym} 420 1370 0 0 {name=l330 lab=VDD}
C {devices/lab_pin.sym} 420 1430 0 0 {name=l331 lab=qd2}
C {devices/lab_pin.sym} 420 1400 0 0 {name=l332 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 600 1400 0 0 {name=MNT2 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 1400 0 0 {name=l333 lab=qd1}
C {devices/lab_pin.sym} 620 1370 0 0 {name=l334 lab=qd2}
C {devices/lab_pin.sym} 620 1430 0 0 {name=l335 lab=VSS}
C {devices/lab_pin.sym} 620 1400 0 0 {name=l336 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 800 1400 0 0 {name=MPT3 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 1400 0 0 {name=l337 lab=qd2}
C {devices/lab_pin.sym} 820 1370 0 0 {name=l338 lab=VDD}
C {devices/lab_pin.sym} 820 1430 0 0 {name=l339 lab=qd3}
C {devices/lab_pin.sym} 820 1400 0 0 {name=l340 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1000 1400 0 0 {name=MNT3 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 1400 0 0 {name=l341 lab=qd2}
C {devices/lab_pin.sym} 1020 1370 0 0 {name=l342 lab=qd3}
C {devices/lab_pin.sym} 1020 1430 0 0 {name=l343 lab=VSS}
C {devices/lab_pin.sym} 1020 1400 0 0 {name=l344 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 1400 0 0 {name=MPT4 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 1400 0 0 {name=l345 lab=qd3}
C {devices/lab_pin.sym} 1220 1370 0 0 {name=l346 lab=VDD}
C {devices/lab_pin.sym} 1220 1430 0 0 {name=l347 lab=qd4}
C {devices/lab_pin.sym} 1220 1400 0 0 {name=l348 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1400 1400 0 0 {name=MNT4 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 1400 0 0 {name=l349 lab=qd3}
C {devices/lab_pin.sym} 1420 1370 0 0 {name=l350 lab=qd4}
C {devices/lab_pin.sym} 1420 1430 0 0 {name=l351 lab=VSS}
C {devices/lab_pin.sym} 1420 1400 0 0 {name=l352 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 0 1540 0 0 {name=MPT5 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 1540 0 0 {name=l353 lab=qd4}
C {devices/lab_pin.sym} 20 1510 0 0 {name=l354 lab=VDD}
C {devices/lab_pin.sym} 20 1570 0 0 {name=l355 lab=qd5}
C {devices/lab_pin.sym} 20 1540 0 0 {name=l356 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 200 1540 0 0 {name=MNT5 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 1540 0 0 {name=l357 lab=qd4}
C {devices/lab_pin.sym} 220 1510 0 0 {name=l358 lab=qd5}
C {devices/lab_pin.sym} 220 1570 0 0 {name=l359 lab=VSS}
C {devices/lab_pin.sym} 220 1540 0 0 {name=l360 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 1540 0 0 {name=MPT6 L=0.5 W=0.84 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 1540 0 0 {name=l361 lab=qd5}
C {devices/lab_pin.sym} 420 1510 0 0 {name=l362 lab=VDD}
C {devices/lab_pin.sym} 420 1570 0 0 {name=l363 lab=qd6}
C {devices/lab_pin.sym} 420 1540 0 0 {name=l364 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 600 1540 0 0 {name=MNT6 L=0.5 W=0.42 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 1540 0 0 {name=l365 lab=qd5}
C {devices/lab_pin.sym} 620 1510 0 0 {name=l366 lab=qd6}
C {devices/lab_pin.sym} 620 1570 0 0 {name=l367 lab=VSS}
C {devices/lab_pin.sym} 620 1540 0 0 {name=l368 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 800 1540 0 0 {name=MPEN0 L=0.15 W=1.0 nf=1 mult=2
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 1540 0 0 {name=l369 lab=q}
C {devices/lab_pin.sym} 820 1510 0 0 {name=l370 lab=VDD}
C {devices/lab_pin.sym} 820 1570 0 0 {name=l371 lab=en_b}
C {devices/lab_pin.sym} 820 1540 0 0 {name=l372 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1000 1540 0 0 {name=MNEN0 L=0.15 W=0.65 nf=1 mult=2
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 1540 0 0 {name=l373 lab=q}
C {devices/lab_pin.sym} 1020 1510 0 0 {name=l374 lab=en_b}
C {devices/lab_pin.sym} 1020 1570 0 0 {name=l375 lab=VSS}
C {devices/lab_pin.sym} 1020 1540 0 0 {name=l376 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 1540 0 0 {name=MPEN1 L=0.15 W=1.0 nf=1 mult=8
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 1540 0 0 {name=l377 lab=en_b}
C {devices/lab_pin.sym} 1220 1510 0 0 {name=l378 lab=VDD}
C {devices/lab_pin.sym} 1220 1570 0 0 {name=l379 lab=EN}
C {devices/lab_pin.sym} 1220 1540 0 0 {name=l380 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1400 1540 0 0 {name=MNEN1 L=0.15 W=0.65 nf=1 mult=8
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 1540 0 0 {name=l381 lab=en_b}
C {devices/lab_pin.sym} 1420 1510 0 0 {name=l382 lab=EN}
C {devices/lab_pin.sym} 1420 1570 0 0 {name=l383 lab=VSS}
C {devices/lab_pin.sym} 1420 1540 0 0 {name=l384 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 0 1680 0 0 {name=MPPRE_0 L=0.15 W=2.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 1680 0 0 {name=l385 lab=q}
C {devices/lab_pin.sym} 20 1650 0 0 {name=l386 lab=VDD}
C {devices/lab_pin.sym} 20 1710 0 0 {name=l387 lab=PRE_s}
C {devices/lab_pin.sym} 20 1680 0 0 {name=l388 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 200 1680 0 0 {name=MPPRE_1 L=0.15 W=2.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 1680 0 0 {name=l389 lab=qd6}
C {devices/lab_pin.sym} 220 1650 0 0 {name=l390 lab=PRE_s}
C {devices/lab_pin.sym} 220 1710 0 0 {name=l391 lab=pre_n}
C {devices/lab_pin.sym} 220 1680 0 0 {name=l392 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 400 1680 0 0 {name=MNPRE_0 L=0.15 W=0.65 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 1680 0 0 {name=l393 lab=q}
C {devices/lab_pin.sym} 420 1650 0 0 {name=l394 lab=pre_n}
C {devices/lab_pin.sym} 420 1710 0 0 {name=l395 lab=VSS}
C {devices/lab_pin.sym} 420 1680 0 0 {name=l396 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 600 1680 0 0 {name=MNPRE_1 L=0.15 W=0.65 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 1680 0 0 {name=l397 lab=qd6}
C {devices/lab_pin.sym} 620 1650 0 0 {name=l398 lab=pre_n}
C {devices/lab_pin.sym} 620 1710 0 0 {name=l399 lab=VSS}
C {devices/lab_pin.sym} 620 1680 0 0 {name=l400 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 800 1680 0 0 {name=MPPB0 L=0.15 W=1.0 nf=1 mult=4
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 1680 0 0 {name=l401 lab=pre_n}
C {devices/lab_pin.sym} 820 1650 0 0 {name=l402 lab=VDD}
C {devices/lab_pin.sym} 820 1710 0 0 {name=l403 lab=pb0}
C {devices/lab_pin.sym} 820 1680 0 0 {name=l404 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1000 1680 0 0 {name=MNPB0 L=0.15 W=0.65 nf=1 mult=4
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 1680 0 0 {name=l405 lab=pre_n}
C {devices/lab_pin.sym} 1020 1650 0 0 {name=l406 lab=pb0}
C {devices/lab_pin.sym} 1020 1710 0 0 {name=l407 lab=VSS}
C {devices/lab_pin.sym} 1020 1680 0 0 {name=l408 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 1680 0 0 {name=MPPB1 L=0.15 W=1.0 nf=1 mult=12
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 1680 0 0 {name=l409 lab=pb0}
C {devices/lab_pin.sym} 1220 1650 0 0 {name=l410 lab=VDD}
C {devices/lab_pin.sym} 1220 1710 0 0 {name=l411 lab=pb1}
C {devices/lab_pin.sym} 1220 1680 0 0 {name=l412 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1400 1680 0 0 {name=MNPB1 L=0.15 W=0.65 nf=1 mult=12
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 1680 0 0 {name=l413 lab=pb0}
C {devices/lab_pin.sym} 1420 1650 0 0 {name=l414 lab=pb1}
C {devices/lab_pin.sym} 1420 1710 0 0 {name=l415 lab=VSS}
C {devices/lab_pin.sym} 1420 1680 0 0 {name=l416 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 0 1820 0 0 {name=MPPB2 L=0.15 W=1.0 nf=1 mult=40
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 1820 0 0 {name=l417 lab=pb1}
C {devices/lab_pin.sym} 20 1790 0 0 {name=l418 lab=VDD}
C {devices/lab_pin.sym} 20 1850 0 0 {name=l419 lab=PRE_B}
C {devices/lab_pin.sym} 20 1820 0 0 {name=l420 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 200 1820 0 0 {name=MNPB2 L=0.15 W=0.65 nf=1 mult=40
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 1820 0 0 {name=l421 lab=pb1}
C {devices/lab_pin.sym} 220 1790 0 0 {name=l422 lab=PRE_B}
C {devices/lab_pin.sym} 220 1850 0 0 {name=l423 lab=VSS}
C {devices/lab_pin.sym} 220 1820 0 0 {name=l424 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 1820 0 0 {name=MPSA_0 L=0.15 W=1.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 1820 0 0 {name=l425 lab=q}
C {devices/lab_pin.sym} 420 1790 0 0 {name=l426 lab=VDD}
C {devices/lab_pin.sym} 420 1850 0 0 {name=l427 lab=sae_n}
C {devices/lab_pin.sym} 420 1820 0 0 {name=l428 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 600 1820 0 0 {name=MPSA_1 L=0.15 W=1.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 1820 0 0 {name=l429 lab=t2}
C {devices/lab_pin.sym} 620 1790 0 0 {name=l430 lab=VDD}
C {devices/lab_pin.sym} 620 1850 0 0 {name=l431 lab=sae_n}
C {devices/lab_pin.sym} 620 1820 0 0 {name=l432 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 800 1820 0 0 {name=MPSA_2 L=0.15 W=1.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 1820 0 0 {name=l433 lab=WEB_Q}
C {devices/lab_pin.sym} 820 1790 0 0 {name=l434 lab=VDD}
C {devices/lab_pin.sym} 820 1850 0 0 {name=l435 lab=sae_n}
C {devices/lab_pin.sym} 820 1820 0 0 {name=l436 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1000 1820 0 0 {name=MNSA_0 L=0.15 W=1.9500000000000002 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 1820 0 0 {name=l437 lab=q}
C {devices/lab_pin.sym} 1020 1790 0 0 {name=l438 lab=sae_n}
C {devices/lab_pin.sym} 1020 1850 0 0 {name=l439 lab=SA_s0}
C {devices/lab_pin.sym} 1020 1820 0 0 {name=l440 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 1200 1820 0 0 {name=MNSA_1 L=0.15 W=1.9500000000000002 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 1820 0 0 {name=l441 lab=t2}
C {devices/lab_pin.sym} 1220 1790 0 0 {name=l442 lab=SA_s0}
C {devices/lab_pin.sym} 1220 1850 0 0 {name=l443 lab=SA_s1}
C {devices/lab_pin.sym} 1220 1820 0 0 {name=l444 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 1400 1820 0 0 {name=MNSA_2 L=0.15 W=1.9500000000000002 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 1820 0 0 {name=l445 lab=WEB_Q}
C {devices/lab_pin.sym} 1420 1790 0 0 {name=l446 lab=SA_s1}
C {devices/lab_pin.sym} 1420 1850 0 0 {name=l447 lab=VSS}
C {devices/lab_pin.sym} 1420 1820 0 0 {name=l448 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 0 1960 0 0 {name=MPSB0 L=0.15 W=1.0 nf=1 mult=4
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 1960 0 0 {name=l449 lab=sae_n}
C {devices/lab_pin.sym} 20 1930 0 0 {name=l450 lab=VDD}
C {devices/lab_pin.sym} 20 1990 0 0 {name=l451 lab=sb0}
C {devices/lab_pin.sym} 20 1960 0 0 {name=l452 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 200 1960 0 0 {name=MNSB0 L=0.15 W=0.65 nf=1 mult=4
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 1960 0 0 {name=l453 lab=sae_n}
C {devices/lab_pin.sym} 220 1930 0 0 {name=l454 lab=sb0}
C {devices/lab_pin.sym} 220 1990 0 0 {name=l455 lab=VSS}
C {devices/lab_pin.sym} 220 1960 0 0 {name=l456 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 1960 0 0 {name=MPSB1 L=0.15 W=1.0 nf=1 mult=12
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 1960 0 0 {name=l457 lab=sb0}
C {devices/lab_pin.sym} 420 1930 0 0 {name=l458 lab=VDD}
C {devices/lab_pin.sym} 420 1990 0 0 {name=l459 lab=sb1}
C {devices/lab_pin.sym} 420 1960 0 0 {name=l460 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 600 1960 0 0 {name=MNSB1 L=0.15 W=0.65 nf=1 mult=12
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 1960 0 0 {name=l461 lab=sb0}
C {devices/lab_pin.sym} 620 1930 0 0 {name=l462 lab=sb1}
C {devices/lab_pin.sym} 620 1990 0 0 {name=l463 lab=VSS}
C {devices/lab_pin.sym} 620 1960 0 0 {name=l464 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 800 1960 0 0 {name=MPSB2 L=0.15 W=1.0 nf=1 mult=40
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 1960 0 0 {name=l465 lab=sb1}
C {devices/lab_pin.sym} 820 1930 0 0 {name=l466 lab=VDD}
C {devices/lab_pin.sym} 820 1990 0 0 {name=l467 lab=SAE}
C {devices/lab_pin.sym} 820 1960 0 0 {name=l468 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1000 1960 0 0 {name=MNSB2 L=0.15 W=0.65 nf=1 mult=40
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 1960 0 0 {name=l469 lab=sb1}
C {devices/lab_pin.sym} 1020 1930 0 0 {name=l470 lab=SAE}
C {devices/lab_pin.sym} 1020 1990 0 0 {name=l471 lab=VSS}
C {devices/lab_pin.sym} 1020 1960 0 0 {name=l472 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 1960 0 0 {name=MPWA_0 L=0.15 W=2.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 1960 0 0 {name=l473 lab=qd2}
C {devices/lab_pin.sym} 1220 1930 0 0 {name=l474 lab=VDD}
C {devices/lab_pin.sym} 1220 1990 0 0 {name=l475 lab=WA_s}
C {devices/lab_pin.sym} 1220 1960 0 0 {name=l476 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 1400 1960 0 0 {name=MPWA_1 L=0.15 W=2.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 1960 0 0 {name=l477 lab=qd4}
C {devices/lab_pin.sym} 1420 1930 0 0 {name=l478 lab=WA_s}
C {devices/lab_pin.sym} 1420 1990 0 0 {name=l479 lab=wr_n}
C {devices/lab_pin.sym} 1420 1960 0 0 {name=l480 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 0 2100 0 0 {name=MNWA_0 L=0.15 W=0.65 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 2100 0 0 {name=l481 lab=qd2}
C {devices/lab_pin.sym} 20 2070 0 0 {name=l482 lab=wr_n}
C {devices/lab_pin.sym} 20 2130 0 0 {name=l483 lab=VSS}
C {devices/lab_pin.sym} 20 2100 0 0 {name=l484 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 200 2100 0 0 {name=MNWA_1 L=0.15 W=0.65 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 2100 0 0 {name=l485 lab=qd4}
C {devices/lab_pin.sym} 220 2070 0 0 {name=l486 lab=wr_n}
C {devices/lab_pin.sym} 220 2130 0 0 {name=l487 lab=VSS}
C {devices/lab_pin.sym} 220 2100 0 0 {name=l488 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 2100 0 0 {name=MPWB_0 L=0.15 W=2.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 2100 0 0 {name=l489 lab=wr_n}
C {devices/lab_pin.sym} 420 2070 0 0 {name=l490 lab=VDD}
C {devices/lab_pin.sym} 420 2130 0 0 {name=l491 lab=WB_s}
C {devices/lab_pin.sym} 420 2100 0 0 {name=l492 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 600 2100 0 0 {name=MPWB_1 L=0.15 W=2.0 nf=1 mult=1
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 2100 0 0 {name=l493 lab=WEB_Q}
C {devices/lab_pin.sym} 620 2070 0 0 {name=l494 lab=WB_s}
C {devices/lab_pin.sym} 620 2130 0 0 {name=l495 lab=wr_i}
C {devices/lab_pin.sym} 620 2100 0 0 {name=l496 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 800 2100 0 0 {name=MNWB_0 L=0.15 W=0.65 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 2100 0 0 {name=l497 lab=wr_n}
C {devices/lab_pin.sym} 820 2070 0 0 {name=l498 lab=wr_i}
C {devices/lab_pin.sym} 820 2130 0 0 {name=l499 lab=VSS}
C {devices/lab_pin.sym} 820 2100 0 0 {name=l500 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 1000 2100 0 0 {name=MNWB_1 L=0.15 W=0.65 nf=1 mult=1
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 2100 0 0 {name=l501 lab=WEB_Q}
C {devices/lab_pin.sym} 1020 2070 0 0 {name=l502 lab=wr_i}
C {devices/lab_pin.sym} 1020 2130 0 0 {name=l503 lab=VSS}
C {devices/lab_pin.sym} 1020 2100 0 0 {name=l504 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 2100 0 0 {name=MPWD0 L=0.15 W=1.0 nf=1 mult=5
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 2100 0 0 {name=l505 lab=wr_i}
C {devices/lab_pin.sym} 1220 2070 0 0 {name=l506 lab=VDD}
C {devices/lab_pin.sym} 1220 2130 0 0 {name=l507 lab=wd0}
C {devices/lab_pin.sym} 1220 2100 0 0 {name=l508 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1400 2100 0 0 {name=MNWD0 L=0.15 W=0.65 nf=1 mult=5
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 2100 0 0 {name=l509 lab=wr_i}
C {devices/lab_pin.sym} 1420 2070 0 0 {name=l510 lab=wd0}
C {devices/lab_pin.sym} 1420 2130 0 0 {name=l511 lab=VSS}
C {devices/lab_pin.sym} 1420 2100 0 0 {name=l512 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 0 2240 0 0 {name=MPWD1 L=0.15 W=1.0 nf=1 mult=20
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 2240 0 0 {name=l513 lab=wd0}
C {devices/lab_pin.sym} 20 2210 0 0 {name=l514 lab=VDD}
C {devices/lab_pin.sym} 20 2270 0 0 {name=l515 lab=WR}
C {devices/lab_pin.sym} 20 2240 0 0 {name=l516 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 200 2240 0 0 {name=MNWD1 L=0.15 W=0.65 nf=1 mult=20
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 2240 0 0 {name=l517 lab=wd0}
C {devices/lab_pin.sym} 220 2210 0 0 {name=l518 lab=WR}
C {devices/lab_pin.sym} 220 2270 0 0 {name=l519 lab=VSS}
C {devices/lab_pin.sym} 220 2240 0 0 {name=l520 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 2240 0 0 {name=MPCS0 L=0.15 W=1.0 nf=1 mult=2
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 380 2240 0 0 {name=l521 lab=ADDR7_Q}
C {devices/lab_pin.sym} 420 2210 0 0 {name=l522 lab=VDD}
C {devices/lab_pin.sym} 420 2270 0 0 {name=l523 lab=cs0}
C {devices/lab_pin.sym} 420 2240 0 0 {name=l524 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 600 2240 0 0 {name=MNCS0 L=0.15 W=0.65 nf=1 mult=2
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 580 2240 0 0 {name=l525 lab=ADDR7_Q}
C {devices/lab_pin.sym} 620 2210 0 0 {name=l526 lab=cs0}
C {devices/lab_pin.sym} 620 2270 0 0 {name=l527 lab=VSS}
C {devices/lab_pin.sym} 620 2240 0 0 {name=l528 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 800 2240 0 0 {name=MPCS1 L=0.15 W=1.0 nf=1 mult=8
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 780 2240 0 0 {name=l529 lab=cs0}
C {devices/lab_pin.sym} 820 2210 0 0 {name=l530 lab=VDD}
C {devices/lab_pin.sym} 820 2270 0 0 {name=l531 lab=cs1}
C {devices/lab_pin.sym} 820 2240 0 0 {name=l532 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1000 2240 0 0 {name=MNCS1 L=0.15 W=0.65 nf=1 mult=8
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 980 2240 0 0 {name=l533 lab=cs0}
C {devices/lab_pin.sym} 1020 2210 0 0 {name=l534 lab=cs1}
C {devices/lab_pin.sym} 1020 2270 0 0 {name=l535 lab=VSS}
C {devices/lab_pin.sym} 1020 2240 0 0 {name=l536 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1200 2240 0 0 {name=MPCS2 L=0.15 W=1.0 nf=1 mult=24
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1180 2240 0 0 {name=l537 lab=cs1}
C {devices/lab_pin.sym} 1220 2210 0 0 {name=l538 lab=VDD}
C {devices/lab_pin.sym} 1220 2270 0 0 {name=l539 lab=cs2}
C {devices/lab_pin.sym} 1220 2240 0 0 {name=l540 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1400 2240 0 0 {name=MNCS2 L=0.15 W=0.65 nf=1 mult=24
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 1380 2240 0 0 {name=l541 lab=cs1}
C {devices/lab_pin.sym} 1420 2210 0 0 {name=l542 lab=cs2}
C {devices/lab_pin.sym} 1420 2270 0 0 {name=l543 lab=VSS}
C {devices/lab_pin.sym} 1420 2240 0 0 {name=l544 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 0 2380 0 0 {name=MPCS3 L=0.15 W=1.0 nf=1 mult=64
model=pfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} -20 2380 0 0 {name=l545 lab=cs2}
C {devices/lab_pin.sym} 20 2350 0 0 {name=l546 lab=VDD}
C {devices/lab_pin.sym} 20 2410 0 0 {name=l547 lab=SEL}
C {devices/lab_pin.sym} 20 2380 0 0 {name=l548 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 200 2380 0 0 {name=MNCS3 L=0.15 W=0.65 nf=1 mult=64
model=nfet_01v8 spiceprefix=X}
C {devices/lab_pin.sym} 180 2380 0 0 {name=l549 lab=cs2}
C {devices/lab_pin.sym} 220 2350 0 0 {name=l550 lab=SEL}
C {devices/lab_pin.sym} 220 2410 0 0 {name=l551 lab=VSS}
C {devices/lab_pin.sym} 220 2380 0 0 {name=l552 lab=VSS}
