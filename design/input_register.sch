v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {rising-edge input register: data delay, local clock phases, TG master-slave} 0 -200 0 0 0.4 0.4 {}
C {devices/ipin.sym} -200 0 0 0 {name=p1 lab=D}
C {devices/ipin.sym} -200 40 0 0 {name=p2 lab=CLKI}
C {devices/opin.sym} -200 80 0 0 {name=p3 lab=Q}
C {devices/iopin.sym} -200 120 0 0 {name=p4 lab=VPWR}
C {devices/iopin.sym} -200 160 0 0 {name=p5 lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 0 0 0 0 {name=MPD1
W=0.64
L=0.4
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 20 30 0 0 {name=l6 sig_type=std_logic lab=d1}
C {devices/lab_pin.sym} -20 0 0 0 {name=l7 sig_type=std_logic lab=D}
C {devices/lab_pin.sym} 20 -30 0 0 {name=l8 sig_type=std_logic lab=VPWR}
C {devices/lab_pin.sym} 20 0 0 0 {name=l9 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 0 160 0 0 {name=MND1
W=0.42
L=0.4
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 20 130 0 0 {name=l10 sig_type=std_logic lab=d1}
C {devices/lab_pin.sym} -20 160 0 0 {name=l11 sig_type=std_logic lab=D}
C {devices/lab_pin.sym} 20 190 0 0 {name=l12 sig_type=std_logic lab=VGND}
C {devices/lab_pin.sym} 20 160 0 0 {name=l13 sig_type=std_logic lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 160 0 0 0 {name=MPD2
W=0.64
L=0.4
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 180 30 0 0 {name=l14 sig_type=std_logic lab=dd}
C {devices/lab_pin.sym} 140 0 0 0 {name=l15 sig_type=std_logic lab=d1}
C {devices/lab_pin.sym} 180 -30 0 0 {name=l16 sig_type=std_logic lab=VPWR}
C {devices/lab_pin.sym} 180 0 0 0 {name=l17 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 160 160 0 0 {name=MND2
W=0.42
L=0.4
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 180 130 0 0 {name=l18 sig_type=std_logic lab=dd}
C {devices/lab_pin.sym} 140 160 0 0 {name=l19 sig_type=std_logic lab=d1}
C {devices/lab_pin.sym} 180 190 0 0 {name=l20 sig_type=std_logic lab=VGND}
C {devices/lab_pin.sym} 180 160 0 0 {name=l21 sig_type=std_logic lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 320 0 0 0 {name=MPCK1
W=1.0
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 340 30 0 0 {name=l22 sig_type=std_logic lab=clkb}
C {devices/lab_pin.sym} 300 0 0 0 {name=l23 sig_type=std_logic lab=CLKI}
C {devices/lab_pin.sym} 340 -30 0 0 {name=l24 sig_type=std_logic lab=VPWR}
C {devices/lab_pin.sym} 340 0 0 0 {name=l25 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 320 160 0 0 {name=MNCK1
W=0.65
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 340 130 0 0 {name=l26 sig_type=std_logic lab=clkb}
C {devices/lab_pin.sym} 300 160 0 0 {name=l27 sig_type=std_logic lab=CLKI}
C {devices/lab_pin.sym} 340 190 0 0 {name=l28 sig_type=std_logic lab=VGND}
C {devices/lab_pin.sym} 340 160 0 0 {name=l29 sig_type=std_logic lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 480 0 0 0 {name=MPCK2
W=1.0
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 500 30 0 0 {name=l30 sig_type=std_logic lab=clkp}
C {devices/lab_pin.sym} 460 0 0 0 {name=l31 sig_type=std_logic lab=clkb}
C {devices/lab_pin.sym} 500 -30 0 0 {name=l32 sig_type=std_logic lab=VPWR}
C {devices/lab_pin.sym} 500 0 0 0 {name=l33 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 480 160 0 0 {name=MNCK2
W=0.65
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 500 130 0 0 {name=l34 sig_type=std_logic lab=clkp}
C {devices/lab_pin.sym} 460 160 0 0 {name=l35 sig_type=std_logic lab=clkb}
C {devices/lab_pin.sym} 500 190 0 0 {name=l36 sig_type=std_logic lab=VGND}
C {devices/lab_pin.sym} 500 160 0 0 {name=l37 sig_type=std_logic lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 640 0 0 0 {name=MPTM
W=1.0
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 660 30 0 0 {name=l38 sig_type=std_logic lab=m}
C {devices/lab_pin.sym} 620 0 0 0 {name=l39 sig_type=std_logic lab=clkp}
C {devices/lab_pin.sym} 660 -30 0 0 {name=l40 sig_type=std_logic lab=dd}
C {devices/lab_pin.sym} 660 0 0 0 {name=l41 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 640 160 0 0 {name=MNTM
W=0.65
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 660 130 0 0 {name=l42 sig_type=std_logic lab=m}
C {devices/lab_pin.sym} 620 160 0 0 {name=l43 sig_type=std_logic lab=clkb}
C {devices/lab_pin.sym} 660 190 0 0 {name=l44 sig_type=std_logic lab=dd}
C {devices/lab_pin.sym} 660 160 0 0 {name=l45 sig_type=std_logic lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 800 0 0 0 {name=MPM1
W=1.0
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 820 30 0 0 {name=l46 sig_type=std_logic lab=mb}
C {devices/lab_pin.sym} 780 0 0 0 {name=l47 sig_type=std_logic lab=m}
C {devices/lab_pin.sym} 820 -30 0 0 {name=l48 sig_type=std_logic lab=VPWR}
C {devices/lab_pin.sym} 820 0 0 0 {name=l49 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 800 160 0 0 {name=MNM1
W=0.65
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 820 130 0 0 {name=l50 sig_type=std_logic lab=mb}
C {devices/lab_pin.sym} 780 160 0 0 {name=l51 sig_type=std_logic lab=m}
C {devices/lab_pin.sym} 820 190 0 0 {name=l52 sig_type=std_logic lab=VGND}
C {devices/lab_pin.sym} 820 160 0 0 {name=l53 sig_type=std_logic lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 960 0 0 0 {name=MPM2
W=0.42
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 980 30 0 0 {name=l54 sig_type=std_logic lab=mf}
C {devices/lab_pin.sym} 940 0 0 0 {name=l55 sig_type=std_logic lab=mb}
C {devices/lab_pin.sym} 980 -30 0 0 {name=l56 sig_type=std_logic lab=VPWR}
C {devices/lab_pin.sym} 980 0 0 0 {name=l57 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 960 160 0 0 {name=MNM2
W=0.42
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 980 130 0 0 {name=l58 sig_type=std_logic lab=mf}
C {devices/lab_pin.sym} 940 160 0 0 {name=l59 sig_type=std_logic lab=mb}
C {devices/lab_pin.sym} 980 190 0 0 {name=l60 sig_type=std_logic lab=VGND}
C {devices/lab_pin.sym} 980 160 0 0 {name=l61 sig_type=std_logic lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 1120 0 0 0 {name=MPTMF
W=0.42
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 1140 30 0 0 {name=l62 sig_type=std_logic lab=m}
C {devices/lab_pin.sym} 1100 0 0 0 {name=l63 sig_type=std_logic lab=clkb}
C {devices/lab_pin.sym} 1140 -30 0 0 {name=l64 sig_type=std_logic lab=mf}
C {devices/lab_pin.sym} 1140 0 0 0 {name=l65 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 1120 160 0 0 {name=MNTMF
W=0.42
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 1140 130 0 0 {name=l66 sig_type=std_logic lab=m}
C {devices/lab_pin.sym} 1100 160 0 0 {name=l67 sig_type=std_logic lab=clkp}
C {devices/lab_pin.sym} 1140 190 0 0 {name=l68 sig_type=std_logic lab=mf}
C {devices/lab_pin.sym} 1140 160 0 0 {name=l69 sig_type=std_logic lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 1280 0 0 0 {name=MPTS
W=1.0
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 1300 30 0 0 {name=l70 sig_type=std_logic lab=s}
C {devices/lab_pin.sym} 1260 0 0 0 {name=l71 sig_type=std_logic lab=clkb}
C {devices/lab_pin.sym} 1300 -30 0 0 {name=l72 sig_type=std_logic lab=mb}
C {devices/lab_pin.sym} 1300 0 0 0 {name=l73 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 1280 160 0 0 {name=MNTS
W=0.65
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 1300 130 0 0 {name=l74 sig_type=std_logic lab=s}
C {devices/lab_pin.sym} 1260 160 0 0 {name=l75 sig_type=std_logic lab=clkp}
C {devices/lab_pin.sym} 1300 190 0 0 {name=l76 sig_type=std_logic lab=mb}
C {devices/lab_pin.sym} 1300 160 0 0 {name=l77 sig_type=std_logic lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 1440 0 0 0 {name=MPS1
W=1.0
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 1460 30 0 0 {name=l78 sig_type=std_logic lab=sb}
C {devices/lab_pin.sym} 1420 0 0 0 {name=l79 sig_type=std_logic lab=s}
C {devices/lab_pin.sym} 1460 -30 0 0 {name=l80 sig_type=std_logic lab=VPWR}
C {devices/lab_pin.sym} 1460 0 0 0 {name=l81 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 1440 160 0 0 {name=MNS1
W=0.65
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 1460 130 0 0 {name=l82 sig_type=std_logic lab=sb}
C {devices/lab_pin.sym} 1420 160 0 0 {name=l83 sig_type=std_logic lab=s}
C {devices/lab_pin.sym} 1460 190 0 0 {name=l84 sig_type=std_logic lab=VGND}
C {devices/lab_pin.sym} 1460 160 0 0 {name=l85 sig_type=std_logic lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 1600 0 0 0 {name=MPS2
W=0.42
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 1620 30 0 0 {name=l86 sig_type=std_logic lab=sf}
C {devices/lab_pin.sym} 1580 0 0 0 {name=l87 sig_type=std_logic lab=sb}
C {devices/lab_pin.sym} 1620 -30 0 0 {name=l88 sig_type=std_logic lab=VPWR}
C {devices/lab_pin.sym} 1620 0 0 0 {name=l89 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 1600 160 0 0 {name=MNS2
W=0.42
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 1620 130 0 0 {name=l90 sig_type=std_logic lab=sf}
C {devices/lab_pin.sym} 1580 160 0 0 {name=l91 sig_type=std_logic lab=sb}
C {devices/lab_pin.sym} 1620 190 0 0 {name=l92 sig_type=std_logic lab=VGND}
C {devices/lab_pin.sym} 1620 160 0 0 {name=l93 sig_type=std_logic lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 1760 0 0 0 {name=MPTSF
W=0.42
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 1780 30 0 0 {name=l94 sig_type=std_logic lab=s}
C {devices/lab_pin.sym} 1740 0 0 0 {name=l95 sig_type=std_logic lab=clkp}
C {devices/lab_pin.sym} 1780 -30 0 0 {name=l96 sig_type=std_logic lab=sf}
C {devices/lab_pin.sym} 1780 0 0 0 {name=l97 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 1760 160 0 0 {name=MNTSF
W=0.42
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 1780 130 0 0 {name=l98 sig_type=std_logic lab=s}
C {devices/lab_pin.sym} 1740 160 0 0 {name=l99 sig_type=std_logic lab=clkb}
C {devices/lab_pin.sym} 1780 190 0 0 {name=l100 sig_type=std_logic lab=sf}
C {devices/lab_pin.sym} 1780 160 0 0 {name=l101 sig_type=std_logic lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 1920 0 0 0 {name=MPQ
W=2.0
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 1940 30 0 0 {name=l102 sig_type=std_logic lab=Q}
C {devices/lab_pin.sym} 1900 0 0 0 {name=l103 sig_type=std_logic lab=s}
C {devices/lab_pin.sym} 1940 -30 0 0 {name=l104 sig_type=std_logic lab=VPWR}
C {devices/lab_pin.sym} 1940 0 0 0 {name=l105 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 1920 160 0 0 {name=MNQ
W=1.26
L=0.15
nf=1
mult=1
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 1940 130 0 0 {name=l106 sig_type=std_logic lab=Q}
C {devices/lab_pin.sym} 1900 160 0 0 {name=l107 sig_type=std_logic lab=s}
C {devices/lab_pin.sym} 1940 190 0 0 {name=l108 sig_type=std_logic lab=VGND}
C {devices/lab_pin.sym} 1940 160 0 0 {name=l109 sig_type=std_logic lab=VGND}
