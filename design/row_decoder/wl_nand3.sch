v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {NAND3   •   SKY130 1.8 V} -120 -200 0 0 0.5 0.5 {}
C {sky130_fd_pr/pfet_01v8.sym} -20 0 0 0 {name=Mp0 L=0.15 W=0.84 nf=1 mult=1 model=pfet_01v8 spiceprefix=X}
N 0 -80 0 -30 {}
N 0 30 0 90 {}
C {devices/ipin.sym} -40 0 0 0 {name=p26 lab=A}
N 0 0 100 0 {}
C {devices/lab_pin.sym} 100 0 0 1 {name=p27 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} -20 180 0 0 {name=Mn0 L=0.15 W=1.26 nf=1 mult=1 model=nfet_01v8 spiceprefix=X}
N 0 90 0 150 {}
C {devices/lab_pin.sym} -40 180 0 0 {name=p28 lab=A}
N 0 180 100 180 {}
C {devices/lab_pin.sym} 100 180 0 1 {name=p29 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 190 0 0 0 {name=Mp1 L=0.15 W=0.84 nf=1 mult=1 model=pfet_01v8 spiceprefix=X}
N 210 -80 210 -30 {}
N 210 30 210 90 {}
N 0 -80 210 -80 {}
N 0 90 210 90 {}
C {devices/ipin.sym} 170 0 0 0 {name=p30 lab=B}
N 210 0 310 0 {}
C {devices/lab_pin.sym} 310 0 0 1 {name=p31 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} -20 300 0 0 {name=Mn1 L=0.15 W=1.26 nf=1 mult=1 model=nfet_01v8 spiceprefix=X}
N 0 210 0 270 {}
C {devices/lab_pin.sym} -40 300 0 0 {name=p32 lab=B}
N 0 300 100 300 {}
C {devices/lab_pin.sym} 100 300 0 1 {name=p33 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 400 0 0 0 {name=Mp2 L=0.15 W=0.84 nf=1 mult=1 model=pfet_01v8 spiceprefix=X}
N 420 -80 420 -30 {}
N 420 30 420 90 {}
N 210 -80 420 -80 {}
N 210 90 420 90 {}
C {devices/ipin.sym} 380 0 0 0 {name=p34 lab=C}
N 420 0 520 0 {}
C {devices/lab_pin.sym} 520 0 0 1 {name=p35 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} -20 420 0 0 {name=Mn2 L=0.15 W=1.26 nf=1 mult=1 model=nfet_01v8 spiceprefix=X}
N 0 330 0 390 {}
C {devices/lab_pin.sym} -40 420 0 0 {name=p36 lab=C}
N 0 420 100 420 {}
C {devices/lab_pin.sym} 100 420 0 1 {name=p37 lab=VSS}
N 0 -110 0 -80 {}
C {devices/iopin.sym} 0 -110 0 0 {name=p38 lab=VDD}
N 420 90 510 90 {}
C {devices/opin.sym} 510 90 0 0 {name=p39 lab=Y}
N 0 450 0 490 {}
C {devices/iopin.sym} 0 490 0 0 {name=p40 lab=VSS}
