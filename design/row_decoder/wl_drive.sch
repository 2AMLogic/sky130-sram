v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {INV ×8   •   SKY130 1.8 V} -120 -200 0 0 0.5 0.5 {}
C {sky130_fd_pr/pfet_01v8.sym} -20 0 0 0 {name=Mp0 L=0.15 W=6.72 nf=1 mult=1 model=pfet_01v8 spiceprefix=X}
N 0 -80 0 -30 {}
N 0 30 0 90 {}
C {devices/ipin.sym} -40 0 0 0 {name=p8 lab=A}
N 0 0 100 0 {}
C {devices/lab_pin.sym} 100 0 0 1 {name=p9 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} -20 180 0 0 {name=Mn0 L=0.15 W=3.36 nf=1 mult=1 model=nfet_01v8 spiceprefix=X}
N 0 90 0 150 {}
C {devices/lab_pin.sym} -40 180 0 0 {name=p10 lab=A}
N 0 180 100 180 {}
C {devices/lab_pin.sym} 100 180 0 1 {name=p11 lab=VSS}
N 0 -110 0 -80 {}
C {devices/iopin.sym} 0 -110 0 0 {name=p12 lab=VDD}
N 0 90 90 90 {}
C {devices/opin.sym} 90 90 0 0 {name=p13 lab=Y}
N 0 210 0 250 {}
C {devices/iopin.sym} 0 250 0 0 {name=p14 lab=VSS}
