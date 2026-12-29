v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {NAND2   •   SKY130 1.8 V} -120 -200 0 0 0.5 0.5 {}
C {sky130_fd_pr/pfet_01v8.sym} -20 0 0 0 {name=Mp0 L=0.15 W=0.84 nf=1 mult=1 model=pfet_01v8 spiceprefix=X}
N 0 -80 0 -30 {}
N 0 30 0 90 {}
C {devices/ipin.sym} -40 0 0 0 {name=p15 lab=A}
N 0 0 100 0 {}
C {devices/lab_pin.sym} 100 0 0 1 {name=p16 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} -20 180 0 0 {name=Mn0 L=0.15 W=0.84 nf=1 mult=1 model=nfet_01v8 spiceprefix=X}
N 0 90 0 150 {}
C {devices/lab_pin.sym} -40 180 0 0 {name=p17 lab=A}
N 0 180 100 180 {}
C {devices/lab_pin.sym} 100 180 0 1 {name=p18 lab=VSS}
C {sky130_fd_pr/pfet_01v8.sym} 190 0 0 0 {name=Mp1 L=0.15 W=0.84 nf=1 mult=1 model=pfet_01v8 spiceprefix=X}
N 210 -80 210 -30 {}
N 210 30 210 90 {}
N 0 -80 210 -80 {}
N 0 90 210 90 {}
C {devices/ipin.sym} 170 0 0 0 {name=p19 lab=B}
N 210 0 310 0 {}
C {devices/lab_pin.sym} 310 0 0 1 {name=p20 lab=VDD}
C {sky130_fd_pr/nfet_01v8.sym} -20 300 0 0 {name=Mn1 L=0.15 W=0.84 nf=1 mult=1 model=nfet_01v8 spiceprefix=X}
N 0 210 0 270 {}
C {devices/lab_pin.sym} -40 300 0 0 {name=p21 lab=B}
N 0 300 100 300 {}
C {devices/lab_pin.sym} 100 300 0 1 {name=p22 lab=VSS}
N 0 -110 0 -80 {}
C {devices/iopin.sym} 0 -110 0 0 {name=p23 lab=VDD}
N 210 90 300 90 {}
C {devices/opin.sym} 300 90 0 0 {name=p24 lab=Y}
N 0 330 0 370 {}
C {devices/iopin.sym} 0 370 0 0 {name=p25 lab=VSS}
