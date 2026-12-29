v {xschem version=3.4.7 file_version=1.2
* sense_amp -- latch-type sense amplifier with precharged inputs (StrongARM),
* output inverters, NOR SR latch and DOUT buffer. One per data bit.
}
G {}
K {}
V {}
S {}
E {}
C {sky130_fd_pr/nfet_01v8.sym} 0 0 0 0 {name=MTAIL
W=2
L=0.15
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 20 -30 0 0 {name=l1 lab=tail}
C {lab_pin.sym} 20 30 0 0 {name=l2 lab=VSS}
C {lab_pin.sym} -20 0 0 0 {name=l3 lab=SAE}
C {lab_pin.sym} 20 0 0 0 {name=l4 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 220 0 0 0 {name=MINP
W=8
L=0.15
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 240 -30 0 0 {name=l5 lab=x}
C {lab_pin.sym} 240 30 0 0 {name=l6 lab=tail}
C {lab_pin.sym} 200 0 0 0 {name=l7 lab=BL}
C {lab_pin.sym} 240 0 0 0 {name=l8 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 440 0 0 0 {name=MINN
W=8
L=0.15
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 460 -30 0 0 {name=l9 lab=y}
C {lab_pin.sym} 460 30 0 0 {name=l10 lab=tail}
C {lab_pin.sym} 420 0 0 0 {name=l11 lab=BLB}
C {lab_pin.sym} 460 0 0 0 {name=l12 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 660 0 0 0 {name=MNC1
W=8
L=0.15
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 680 -30 0 0 {name=l13 lab=outn}
C {lab_pin.sym} 680 30 0 0 {name=l14 lab=x}
C {lab_pin.sym} 640 0 0 0 {name=l15 lab=outp}
C {lab_pin.sym} 680 0 0 0 {name=l16 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 880 0 0 0 {name=MNC2
W=8
L=0.15
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 900 -30 0 0 {name=l17 lab=outp}
C {lab_pin.sym} 900 30 0 0 {name=l18 lab=y}
C {lab_pin.sym} 860 0 0 0 {name=l19 lab=outn}
C {lab_pin.sym} 900 0 0 0 {name=l20 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1100 0 0 0 {name=MPC1
W=2
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 1120 -30 0 0 {name=l21 lab=VDD}
C {lab_pin.sym} 1120 30 0 0 {name=l22 lab=outn}
C {lab_pin.sym} 1080 0 0 0 {name=l23 lab=outp}
C {lab_pin.sym} 1120 0 0 0 {name=l24 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 0 160 0 0 {name=MPC2
W=2
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 20 130 0 0 {name=l25 lab=VDD}
C {lab_pin.sym} 20 190 0 0 {name=l26 lab=outp}
C {lab_pin.sym} -20 160 0 0 {name=l27 lab=outn}
C {lab_pin.sym} 20 160 0 0 {name=l28 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 220 160 0 0 {name=MPRE1
W=2
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 240 130 0 0 {name=l29 lab=VDD}
C {lab_pin.sym} 240 190 0 0 {name=l30 lab=outn}
C {lab_pin.sym} 200 160 0 0 {name=l31 lab=SAE}
C {lab_pin.sym} 240 160 0 0 {name=l32 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 440 160 0 0 {name=MPRE2
W=2
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 460 130 0 0 {name=l33 lab=VDD}
C {lab_pin.sym} 460 190 0 0 {name=l34 lab=outp}
C {lab_pin.sym} 420 160 0 0 {name=l35 lab=SAE}
C {lab_pin.sym} 460 160 0 0 {name=l36 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 660 160 0 0 {name=MPRE3
W=2
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 680 130 0 0 {name=l37 lab=VDD}
C {lab_pin.sym} 680 190 0 0 {name=l38 lab=x}
C {lab_pin.sym} 640 160 0 0 {name=l39 lab=SAE}
C {lab_pin.sym} 680 160 0 0 {name=l40 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 880 160 0 0 {name=MPRE4
W=2
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 900 130 0 0 {name=l41 lab=VDD}
C {lab_pin.sym} 900 190 0 0 {name=l42 lab=y}
C {lab_pin.sym} 860 160 0 0 {name=l43 lab=SAE}
C {lab_pin.sym} 900 160 0 0 {name=l44 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 1100 160 0 0 {name=MBSP
W=1
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 1120 130 0 0 {name=l45 lab=VDD}
C {lab_pin.sym} 1120 190 0 0 {name=l46 lab=set}
C {lab_pin.sym} 1080 160 0 0 {name=l47 lab=outn}
C {lab_pin.sym} 1120 160 0 0 {name=l48 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 0 320 0 0 {name=MBSN
W=0.65
L=0.15
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 20 290 0 0 {name=l49 lab=set}
C {lab_pin.sym} 20 350 0 0 {name=l50 lab=VSS}
C {lab_pin.sym} -20 320 0 0 {name=l51 lab=outn}
C {lab_pin.sym} 20 320 0 0 {name=l52 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 220 320 0 0 {name=MBRP
W=1
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 240 290 0 0 {name=l53 lab=VDD}
C {lab_pin.sym} 240 350 0 0 {name=l54 lab=rst}
C {lab_pin.sym} 200 320 0 0 {name=l55 lab=outp}
C {lab_pin.sym} 240 320 0 0 {name=l56 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 440 320 0 0 {name=MBRN
W=0.65
L=0.15
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 460 290 0 0 {name=l57 lab=rst}
C {lab_pin.sym} 460 350 0 0 {name=l58 lab=VSS}
C {lab_pin.sym} 420 320 0 0 {name=l59 lab=outp}
C {lab_pin.sym} 460 320 0 0 {name=l60 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 660 320 0 0 {name=MAP1
W=2
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 680 290 0 0 {name=l61 lab=VDD}
C {lab_pin.sym} 680 350 0 0 {name=l62 lab=pa}
C {lab_pin.sym} 640 320 0 0 {name=l63 lab=rst}
C {lab_pin.sym} 680 320 0 0 {name=l64 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 880 320 0 0 {name=MAP2
W=2
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 900 290 0 0 {name=l65 lab=pa}
C {lab_pin.sym} 900 350 0 0 {name=l66 lab=q}
C {lab_pin.sym} 860 320 0 0 {name=l67 lab=qb}
C {lab_pin.sym} 900 320 0 0 {name=l68 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 1100 320 0 0 {name=MAN1
W=0.65
L=0.15
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 1120 290 0 0 {name=l69 lab=q}
C {lab_pin.sym} 1120 350 0 0 {name=l70 lab=VSS}
C {lab_pin.sym} 1080 320 0 0 {name=l71 lab=rst}
C {lab_pin.sym} 1120 320 0 0 {name=l72 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 0 480 0 0 {name=MAN2
W=0.65
L=0.15
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 20 450 0 0 {name=l73 lab=q}
C {lab_pin.sym} 20 510 0 0 {name=l74 lab=VSS}
C {lab_pin.sym} -20 480 0 0 {name=l75 lab=qb}
C {lab_pin.sym} 20 480 0 0 {name=l76 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 220 480 0 0 {name=MBP1
W=2
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 240 450 0 0 {name=l77 lab=VDD}
C {lab_pin.sym} 240 510 0 0 {name=l78 lab=pb}
C {lab_pin.sym} 200 480 0 0 {name=l79 lab=set}
C {lab_pin.sym} 240 480 0 0 {name=l80 lab=VDD}
C {sky130_fd_pr/pfet_01v8.sym} 440 480 0 0 {name=MBP2
W=2
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 460 450 0 0 {name=l81 lab=pb}
C {lab_pin.sym} 460 510 0 0 {name=l82 lab=qb}
C {lab_pin.sym} 420 480 0 0 {name=l83 lab=q}
C {lab_pin.sym} 460 480 0 0 {name=l84 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 660 480 0 0 {name=MBN1
W=0.65
L=0.15
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 680 450 0 0 {name=l85 lab=qb}
C {lab_pin.sym} 680 510 0 0 {name=l86 lab=VSS}
C {lab_pin.sym} 640 480 0 0 {name=l87 lab=set}
C {lab_pin.sym} 680 480 0 0 {name=l88 lab=VSS}
C {sky130_fd_pr/nfet_01v8.sym} 880 480 0 0 {name=MBN2
W=0.65
L=0.15
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 900 450 0 0 {name=l89 lab=qb}
C {lab_pin.sym} 900 510 0 0 {name=l90 lab=VSS}
C {lab_pin.sym} 860 480 0 0 {name=l91 lab=q}
C {lab_pin.sym} 900 480 0 0 {name=l92 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 1100 480 0 0 {name=MI1P
W=1
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 1120 450 0 0 {name=l93 lab=VDD}
C {lab_pin.sym} 1120 510 0 0 {name=l94 lab=qn}
C {lab_pin.sym} 1080 480 0 0 {name=l95 lab=q}
C {lab_pin.sym} 1120 480 0 0 {name=l96 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 0 640 0 0 {name=MI1N
W=0.65
L=0.15
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 20 610 0 0 {name=l97 lab=qn}
C {lab_pin.sym} 20 670 0 0 {name=l98 lab=VSS}
C {lab_pin.sym} -20 640 0 0 {name=l99 lab=q}
C {lab_pin.sym} 20 640 0 0 {name=l100 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 220 640 0 0 {name=MI2P
W=3
L=0.15
nf=1
mult=1
model=pfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 240 610 0 0 {name=l101 lab=VDD}
C {lab_pin.sym} 240 670 0 0 {name=l102 lab=DOUT}
C {lab_pin.sym} 200 640 0 0 {name=l103 lab=qn}
C {lab_pin.sym} 240 640 0 0 {name=l104 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} 440 640 0 0 {name=MI2N
W=2
L=0.15
nf=1
mult=1
model=nfet_01v8
spiceprefix=X
}
C {lab_pin.sym} 460 610 0 0 {name=l105 lab=DOUT}
C {lab_pin.sym} 460 670 0 0 {name=l106 lab=VSS}
C {lab_pin.sym} 420 640 0 0 {name=l107 lab=qn}
C {lab_pin.sym} 460 640 0 0 {name=l108 lab=VSS}
C {ipin.sym} -260 0 0 0 {name=p1 lab=BL}
C {ipin.sym} -260 40 0 0 {name=p2 lab=BLB}
C {ipin.sym} -260 80 0 0 {name=p3 lab=SAE}
C {iopin.sym} -260 120 0 0 {name=p4 lab=VDD}
C {iopin.sym} -260 160 0 0 {name=p5 lab=VSS}
C {opin.sym} -260 200 0 0 {name=p6 lab=outp}
C {opin.sym} -260 240 0 0 {name=p7 lab=outn}
C {opin.sym} -260 280 0 0 {name=p8 lab=DOUT}
