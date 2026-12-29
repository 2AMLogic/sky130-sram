v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {input path: clock buffer and one input register (netlisting top)} 0 -200 0 0 0.4 0.4 {}
C {devices/ipin.sym} -300 0 0 0 {name=p1 lab=D}
C {devices/ipin.sym} -300 40 0 0 {name=p2 lab=CLK}
C {devices/opin.sym} -300 80 0 0 {name=p3 lab=Q}
C {devices/iopin.sym} -300 120 0 0 {name=p4 lab=VPWR}
C {devices/iopin.sym} -300 160 0 0 {name=p5 lab=VGND}
C {clock_buffer.sym} 0 0 0 0 {name=x1}
C {devices/lab_pin.sym} -60 0 0 0 {name=l6 sig_type=std_logic lab=CLK}
C {devices/lab_pin.sym} 60 0 0 0 {name=l7 sig_type=std_logic lab=CLKI}
C {devices/lab_pin.sym} 0 -60 0 0 {name=l8 sig_type=std_logic lab=VPWR}
C {devices/lab_pin.sym} 0 60 0 0 {name=l9 sig_type=std_logic lab=VGND}
C {input_register.sym} 240 0 0 0 {name=x2}
C {devices/lab_pin.sym} 180 -20 0 0 {name=l10 sig_type=std_logic lab=D}
C {devices/lab_pin.sym} 180 20 0 0 {name=l11 sig_type=std_logic lab=CLKI}
C {devices/lab_pin.sym} 300 0 0 0 {name=l12 sig_type=std_logic lab=Q}
C {devices/lab_pin.sym} 240 -60 0 0 {name=l13 sig_type=std_logic lab=VPWR}
C {devices/lab_pin.sym} 240 60 0 0 {name=l14 sig_type=std_logic lab=VGND}
