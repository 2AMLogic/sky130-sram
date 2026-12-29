v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {internal clock buffer: two inverters, non-inverting, drives 46 register clock pins} 0 -200 0 0 0.4 0.4 {}
C {devices/ipin.sym} -200 0 0 0 {name=p1 lab=CLK}
C {devices/opin.sym} -200 40 0 0 {name=p2 lab=CLKI}
C {devices/iopin.sym} -200 80 0 0 {name=p3 lab=VPWR}
C {devices/iopin.sym} -200 120 0 0 {name=p4 lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 0 0 0 0 {name=MP1
W=1.6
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
C {devices/lab_pin.sym} 20 30 0 0 {name=l5 sig_type=std_logic lab=c1}
C {devices/lab_pin.sym} -20 0 0 0 {name=l6 sig_type=std_logic lab=CLK}
C {devices/lab_pin.sym} 20 -30 0 0 {name=l7 sig_type=std_logic lab=VPWR}
C {devices/lab_pin.sym} 20 0 0 0 {name=l8 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 0 160 0 0 {name=MN1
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
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 20 130 0 0 {name=l9 sig_type=std_logic lab=c1}
C {devices/lab_pin.sym} -20 160 0 0 {name=l10 sig_type=std_logic lab=CLK}
C {devices/lab_pin.sym} 20 190 0 0 {name=l11 sig_type=std_logic lab=VGND}
C {devices/lab_pin.sym} 20 160 0 0 {name=l12 sig_type=std_logic lab=VGND}
C {sky130_fd_pr/pfet_01v8.sym} 160 0 0 0 {name=MP2
W=1.6
L=0.15
nf=1
mult=5
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=pfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 180 30 0 0 {name=l13 sig_type=std_logic lab=CLKI}
C {devices/lab_pin.sym} 140 0 0 0 {name=l14 sig_type=std_logic lab=c1}
C {devices/lab_pin.sym} 180 -30 0 0 {name=l15 sig_type=std_logic lab=VPWR}
C {devices/lab_pin.sym} 180 0 0 0 {name=l16 sig_type=std_logic lab=VPWR}
C {sky130_fd_pr/nfet_01v8.sym} 160 160 0 0 {name=MN2
W=1.0
L=0.15
nf=1
mult=5
ad="expr('int((@nf + 1)/2) * @W / @nf * 0.29')"
pd="expr('2*int((@nf + 1)/2) * (@W / @nf + 0.29)')"
as="expr('int((@nf + 2)/2) * @W / @nf * 0.29')"
ps="expr('2*int((@nf + 2)/2) * (@W / @nf + 0.29)')"
nrd="expr('0.29 / @W ')" nrs="expr('0.29 / @W ')"
sa=0 sb=0 sd=0
model=nfet_01v8
spiceprefix=X
}
C {devices/lab_pin.sym} 180 130 0 0 {name=l17 sig_type=std_logic lab=CLKI}
C {devices/lab_pin.sym} 140 160 0 0 {name=l18 sig_type=std_logic lab=c1}
C {devices/lab_pin.sym} 180 190 0 0 {name=l19 sig_type=std_logic lab=VGND}
C {devices/lab_pin.sym} 180 160 0 0 {name=l20 sig_type=std_logic lab=VGND}
