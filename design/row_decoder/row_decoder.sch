v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {7-to-128 row decoder and word-line drivers} 0 -240 0 0 0.9 0.9 {}
C {devices/ipin.sym} 180 -100 0 0 {name=p41 lab=A[6:0]}
C {devices/ipin.sym} 490 -100 0 0 {name=p42 lab=EN}
C {devices/opin.sym} 800 -100 0 0 {name=p43 lab=WL[127:0]}
C {devices/iopin.sym} 1110 -100 0 0 {name=p44 lab=VDD}
C {devices/iopin.sym} 1420 -100 0 0 {name=p45 lab=VSS}
T {Address complements} 0 0 0 0 0.5 0.5 {}
C {row_decoder/wl_inv.sym} 190 140 0 0 {name=Xa[6:0]}
C {devices/lab_pin.sym} 115 140 0 0 {name=p46 lab=A[6:0]}
C {devices/lab_pin.sym} 265 140 0 1 {name=p47 lab=AB[6:0]}
C {devices/lab_pin.sym} 190 80 0 1 {name=p48 lab=VDD}
C {devices/lab_pin.sym} 190 200 0 1 {name=p49 lab=VSS}
T {Low • A[2:0]} 40 300 0 0 0.5 0.5 {}
C {row_decoder/wl_nand3.sym} 160 460 0 0 {name=XnL0}
C {devices/lab_pin.sym} 85 440 0 0 {name=p50 lab=AB[0]}
C {devices/lab_pin.sym} 85 460 0 0 {name=p51 lab=AB[1]}
C {devices/lab_pin.sym} 85 480 0 0 {name=p52 lab=AB[2]}
C {devices/lab_pin.sym} 160 400 0 1 {name=p53 lab=VDD}
C {devices/lab_pin.sym} 160 520 0 1 {name=p54 lab=VSS}
N 235 460 385 460 {}
C {devices/lab_pin.sym} 310 460 0 0 {name=p55 lab=nL0}
C {row_decoder/wl_drive.sym} 460 460 0 0 {name=XdL0}
C {devices/lab_pin.sym} 535 460 0 1 {name=p56 lab=L[0]}
C {devices/lab_pin.sym} 460 400 0 1 {name=p57 lab=VDD}
C {devices/lab_pin.sym} 460 520 0 1 {name=p58 lab=VSS}
C {row_decoder/wl_nand3.sym} 160 650 0 0 {name=XnL1}
C {devices/lab_pin.sym} 85 630 0 0 {name=p59 lab=A[0]}
C {devices/lab_pin.sym} 85 650 0 0 {name=p60 lab=AB[1]}
C {devices/lab_pin.sym} 85 670 0 0 {name=p61 lab=AB[2]}
C {devices/lab_pin.sym} 160 590 0 1 {name=p62 lab=VDD}
C {devices/lab_pin.sym} 160 710 0 1 {name=p63 lab=VSS}
N 235 650 385 650 {}
C {devices/lab_pin.sym} 310 650 0 0 {name=p64 lab=nL1}
C {row_decoder/wl_drive.sym} 460 650 0 0 {name=XdL1}
C {devices/lab_pin.sym} 535 650 0 1 {name=p65 lab=L[1]}
C {devices/lab_pin.sym} 460 590 0 1 {name=p66 lab=VDD}
C {devices/lab_pin.sym} 460 710 0 1 {name=p67 lab=VSS}
C {row_decoder/wl_nand3.sym} 160 840 0 0 {name=XnL2}
C {devices/lab_pin.sym} 85 820 0 0 {name=p68 lab=AB[0]}
C {devices/lab_pin.sym} 85 840 0 0 {name=p69 lab=A[1]}
C {devices/lab_pin.sym} 85 860 0 0 {name=p70 lab=AB[2]}
C {devices/lab_pin.sym} 160 780 0 1 {name=p71 lab=VDD}
C {devices/lab_pin.sym} 160 900 0 1 {name=p72 lab=VSS}
N 235 840 385 840 {}
C {devices/lab_pin.sym} 310 840 0 0 {name=p73 lab=nL2}
C {row_decoder/wl_drive.sym} 460 840 0 0 {name=XdL2}
C {devices/lab_pin.sym} 535 840 0 1 {name=p74 lab=L[2]}
C {devices/lab_pin.sym} 460 780 0 1 {name=p75 lab=VDD}
C {devices/lab_pin.sym} 460 900 0 1 {name=p76 lab=VSS}
C {row_decoder/wl_nand3.sym} 160 1030 0 0 {name=XnL3}
C {devices/lab_pin.sym} 85 1010 0 0 {name=p77 lab=A[0]}
C {devices/lab_pin.sym} 85 1030 0 0 {name=p78 lab=A[1]}
C {devices/lab_pin.sym} 85 1050 0 0 {name=p79 lab=AB[2]}
C {devices/lab_pin.sym} 160 970 0 1 {name=p80 lab=VDD}
C {devices/lab_pin.sym} 160 1090 0 1 {name=p81 lab=VSS}
N 235 1030 385 1030 {}
C {devices/lab_pin.sym} 310 1030 0 0 {name=p82 lab=nL3}
C {row_decoder/wl_drive.sym} 460 1030 0 0 {name=XdL3}
C {devices/lab_pin.sym} 535 1030 0 1 {name=p83 lab=L[3]}
C {devices/lab_pin.sym} 460 970 0 1 {name=p84 lab=VDD}
C {devices/lab_pin.sym} 460 1090 0 1 {name=p85 lab=VSS}
C {row_decoder/wl_nand3.sym} 160 1220 0 0 {name=XnL4}
C {devices/lab_pin.sym} 85 1200 0 0 {name=p86 lab=AB[0]}
C {devices/lab_pin.sym} 85 1220 0 0 {name=p87 lab=AB[1]}
C {devices/lab_pin.sym} 85 1240 0 0 {name=p88 lab=A[2]}
C {devices/lab_pin.sym} 160 1160 0 1 {name=p89 lab=VDD}
C {devices/lab_pin.sym} 160 1280 0 1 {name=p90 lab=VSS}
N 235 1220 385 1220 {}
C {devices/lab_pin.sym} 310 1220 0 0 {name=p91 lab=nL4}
C {row_decoder/wl_drive.sym} 460 1220 0 0 {name=XdL4}
C {devices/lab_pin.sym} 535 1220 0 1 {name=p92 lab=L[4]}
C {devices/lab_pin.sym} 460 1160 0 1 {name=p93 lab=VDD}
C {devices/lab_pin.sym} 460 1280 0 1 {name=p94 lab=VSS}
C {row_decoder/wl_nand3.sym} 160 1410 0 0 {name=XnL5}
C {devices/lab_pin.sym} 85 1390 0 0 {name=p95 lab=A[0]}
C {devices/lab_pin.sym} 85 1410 0 0 {name=p96 lab=AB[1]}
C {devices/lab_pin.sym} 85 1430 0 0 {name=p97 lab=A[2]}
C {devices/lab_pin.sym} 160 1350 0 1 {name=p98 lab=VDD}
C {devices/lab_pin.sym} 160 1470 0 1 {name=p99 lab=VSS}
N 235 1410 385 1410 {}
C {devices/lab_pin.sym} 310 1410 0 0 {name=p100 lab=nL5}
C {row_decoder/wl_drive.sym} 460 1410 0 0 {name=XdL5}
C {devices/lab_pin.sym} 535 1410 0 1 {name=p101 lab=L[5]}
C {devices/lab_pin.sym} 460 1350 0 1 {name=p102 lab=VDD}
C {devices/lab_pin.sym} 460 1470 0 1 {name=p103 lab=VSS}
C {row_decoder/wl_nand3.sym} 160 1600 0 0 {name=XnL6}
C {devices/lab_pin.sym} 85 1580 0 0 {name=p104 lab=AB[0]}
C {devices/lab_pin.sym} 85 1600 0 0 {name=p105 lab=A[1]}
C {devices/lab_pin.sym} 85 1620 0 0 {name=p106 lab=A[2]}
C {devices/lab_pin.sym} 160 1540 0 1 {name=p107 lab=VDD}
C {devices/lab_pin.sym} 160 1660 0 1 {name=p108 lab=VSS}
N 235 1600 385 1600 {}
C {devices/lab_pin.sym} 310 1600 0 0 {name=p109 lab=nL6}
C {row_decoder/wl_drive.sym} 460 1600 0 0 {name=XdL6}
C {devices/lab_pin.sym} 535 1600 0 1 {name=p110 lab=L[6]}
C {devices/lab_pin.sym} 460 1540 0 1 {name=p111 lab=VDD}
C {devices/lab_pin.sym} 460 1660 0 1 {name=p112 lab=VSS}
C {row_decoder/wl_nand3.sym} 160 1790 0 0 {name=XnL7}
C {devices/lab_pin.sym} 85 1770 0 0 {name=p113 lab=A[0]}
C {devices/lab_pin.sym} 85 1790 0 0 {name=p114 lab=A[1]}
C {devices/lab_pin.sym} 85 1810 0 0 {name=p115 lab=A[2]}
C {devices/lab_pin.sym} 160 1730 0 1 {name=p116 lab=VDD}
C {devices/lab_pin.sym} 160 1850 0 1 {name=p117 lab=VSS}
N 235 1790 385 1790 {}
C {devices/lab_pin.sym} 310 1790 0 0 {name=p118 lab=nL7}
C {row_decoder/wl_drive.sym} 460 1790 0 0 {name=XdL7}
C {devices/lab_pin.sym} 535 1790 0 1 {name=p119 lab=L[7]}
C {devices/lab_pin.sym} 460 1730 0 1 {name=p120 lab=VDD}
C {devices/lab_pin.sym} 460 1850 0 1 {name=p121 lab=VSS}
T {Middle • A[4:3]} 720 300 0 0 0.5 0.5 {}
C {row_decoder/wl_nand2.sym} 840 460 0 0 {name=XnM0}
C {devices/lab_pin.sym} 765 450 0 0 {name=p122 lab=AB[3]}
C {devices/lab_pin.sym} 765 470 0 0 {name=p123 lab=AB[4]}
C {devices/lab_pin.sym} 840 400 0 1 {name=p124 lab=VDD}
C {devices/lab_pin.sym} 840 520 0 1 {name=p125 lab=VSS}
N 915 460 1065 460 {}
C {devices/lab_pin.sym} 990 460 0 0 {name=p126 lab=nM0}
C {row_decoder/wl_drive.sym} 1140 460 0 0 {name=XdM0}
C {devices/lab_pin.sym} 1215 460 0 1 {name=p127 lab=M[0]}
C {devices/lab_pin.sym} 1140 400 0 1 {name=p128 lab=VDD}
C {devices/lab_pin.sym} 1140 520 0 1 {name=p129 lab=VSS}
C {row_decoder/wl_nand2.sym} 840 650 0 0 {name=XnM1}
C {devices/lab_pin.sym} 765 640 0 0 {name=p130 lab=A[3]}
C {devices/lab_pin.sym} 765 660 0 0 {name=p131 lab=AB[4]}
C {devices/lab_pin.sym} 840 590 0 1 {name=p132 lab=VDD}
C {devices/lab_pin.sym} 840 710 0 1 {name=p133 lab=VSS}
N 915 650 1065 650 {}
C {devices/lab_pin.sym} 990 650 0 0 {name=p134 lab=nM1}
C {row_decoder/wl_drive.sym} 1140 650 0 0 {name=XdM1}
C {devices/lab_pin.sym} 1215 650 0 1 {name=p135 lab=M[1]}
C {devices/lab_pin.sym} 1140 590 0 1 {name=p136 lab=VDD}
C {devices/lab_pin.sym} 1140 710 0 1 {name=p137 lab=VSS}
C {row_decoder/wl_nand2.sym} 840 840 0 0 {name=XnM2}
C {devices/lab_pin.sym} 765 830 0 0 {name=p138 lab=AB[3]}
C {devices/lab_pin.sym} 765 850 0 0 {name=p139 lab=A[4]}
C {devices/lab_pin.sym} 840 780 0 1 {name=p140 lab=VDD}
C {devices/lab_pin.sym} 840 900 0 1 {name=p141 lab=VSS}
N 915 840 1065 840 {}
C {devices/lab_pin.sym} 990 840 0 0 {name=p142 lab=nM2}
C {row_decoder/wl_drive.sym} 1140 840 0 0 {name=XdM2}
C {devices/lab_pin.sym} 1215 840 0 1 {name=p143 lab=M[2]}
C {devices/lab_pin.sym} 1140 780 0 1 {name=p144 lab=VDD}
C {devices/lab_pin.sym} 1140 900 0 1 {name=p145 lab=VSS}
C {row_decoder/wl_nand2.sym} 840 1030 0 0 {name=XnM3}
C {devices/lab_pin.sym} 765 1020 0 0 {name=p146 lab=A[3]}
C {devices/lab_pin.sym} 765 1040 0 0 {name=p147 lab=A[4]}
C {devices/lab_pin.sym} 840 970 0 1 {name=p148 lab=VDD}
C {devices/lab_pin.sym} 840 1090 0 1 {name=p149 lab=VSS}
N 915 1030 1065 1030 {}
C {devices/lab_pin.sym} 990 1030 0 0 {name=p150 lab=nM3}
C {row_decoder/wl_drive.sym} 1140 1030 0 0 {name=XdM3}
C {devices/lab_pin.sym} 1215 1030 0 1 {name=p151 lab=M[3]}
C {devices/lab_pin.sym} 1140 970 0 1 {name=p152 lab=VDD}
C {devices/lab_pin.sym} 1140 1090 0 1 {name=p153 lab=VSS}
T {High • EN and A[6:5]} 1400 300 0 0 0.5 0.5 {}
C {row_decoder/wl_nand3.sym} 1520 460 0 0 {name=XnH0}
C {devices/lab_pin.sym} 1445 440 0 0 {name=p154 lab=AB[5]}
C {devices/lab_pin.sym} 1445 460 0 0 {name=p155 lab=AB[6]}
C {devices/lab_pin.sym} 1445 480 0 0 {name=p156 lab=EN}
C {devices/lab_pin.sym} 1520 400 0 1 {name=p157 lab=VDD}
C {devices/lab_pin.sym} 1520 520 0 1 {name=p158 lab=VSS}
N 1595 460 1745 460 {}
C {devices/lab_pin.sym} 1670 460 0 0 {name=p159 lab=nH0}
C {row_decoder/wl_drive.sym} 1820 460 0 0 {name=XdH0}
C {devices/lab_pin.sym} 1895 460 0 1 {name=p160 lab=H[0]}
C {devices/lab_pin.sym} 1820 400 0 1 {name=p161 lab=VDD}
C {devices/lab_pin.sym} 1820 520 0 1 {name=p162 lab=VSS}
C {row_decoder/wl_nand3.sym} 1520 650 0 0 {name=XnH1}
C {devices/lab_pin.sym} 1445 630 0 0 {name=p163 lab=A[5]}
C {devices/lab_pin.sym} 1445 650 0 0 {name=p164 lab=AB[6]}
C {devices/lab_pin.sym} 1445 670 0 0 {name=p165 lab=EN}
C {devices/lab_pin.sym} 1520 590 0 1 {name=p166 lab=VDD}
C {devices/lab_pin.sym} 1520 710 0 1 {name=p167 lab=VSS}
N 1595 650 1745 650 {}
C {devices/lab_pin.sym} 1670 650 0 0 {name=p168 lab=nH1}
C {row_decoder/wl_drive.sym} 1820 650 0 0 {name=XdH1}
C {devices/lab_pin.sym} 1895 650 0 1 {name=p169 lab=H[1]}
C {devices/lab_pin.sym} 1820 590 0 1 {name=p170 lab=VDD}
C {devices/lab_pin.sym} 1820 710 0 1 {name=p171 lab=VSS}
C {row_decoder/wl_nand3.sym} 1520 840 0 0 {name=XnH2}
C {devices/lab_pin.sym} 1445 820 0 0 {name=p172 lab=AB[5]}
C {devices/lab_pin.sym} 1445 840 0 0 {name=p173 lab=A[6]}
C {devices/lab_pin.sym} 1445 860 0 0 {name=p174 lab=EN}
C {devices/lab_pin.sym} 1520 780 0 1 {name=p175 lab=VDD}
C {devices/lab_pin.sym} 1520 900 0 1 {name=p176 lab=VSS}
N 1595 840 1745 840 {}
C {devices/lab_pin.sym} 1670 840 0 0 {name=p177 lab=nH2}
C {row_decoder/wl_drive.sym} 1820 840 0 0 {name=XdH2}
C {devices/lab_pin.sym} 1895 840 0 1 {name=p178 lab=H[2]}
C {devices/lab_pin.sym} 1820 780 0 1 {name=p179 lab=VDD}
C {devices/lab_pin.sym} 1820 900 0 1 {name=p180 lab=VSS}
C {row_decoder/wl_nand3.sym} 1520 1030 0 0 {name=XnH3}
C {devices/lab_pin.sym} 1445 1010 0 0 {name=p181 lab=A[5]}
C {devices/lab_pin.sym} 1445 1030 0 0 {name=p182 lab=A[6]}
C {devices/lab_pin.sym} 1445 1050 0 0 {name=p183 lab=EN}
C {devices/lab_pin.sym} 1520 970 0 1 {name=p184 lab=VDD}
C {devices/lab_pin.sym} 1520 1090 0 1 {name=p185 lab=VSS}
N 1595 1030 1745 1030 {}
C {devices/lab_pin.sym} 1670 1030 0 0 {name=p186 lab=nH3}
C {row_decoder/wl_drive.sym} 1820 1030 0 0 {name=XdH3}
C {devices/lab_pin.sym} 1895 1030 0 1 {name=p187 lab=H[3]}
C {devices/lab_pin.sym} 1820 970 0 1 {name=p188 lab=VDD}
C {devices/lab_pin.sym} 1820 1090 0 1 {name=p189 lab=VSS}
T {Row select • one eight-row slice per gate pair} 0 2020 0 0 0.65 0.65 {}
C {row_decoder/wl_nand3.sym} 160 2200 0 0 {name=Xnrow00[7:0]}
C {devices/lab_pin.sym} 85 2180 0 0 {name=p190 lab=L[7:0]}
C {devices/lab_pin.sym} 85 2200 0 0 {name=p191 lab=M[0]}
C {devices/lab_pin.sym} 85 2220 0 0 {name=p192 lab=H[0]}
C {devices/lab_pin.sym} 160 2140 0 1 {name=p193 lab=VDD}
C {devices/lab_pin.sym} 160 2260 0 1 {name=p194 lab=VSS}
N 235 2200 385 2200 {}
C {devices/lab_pin.sym} 310 2200 0 0 {name=p195 lab=nrow00[7:0]}
C {row_decoder/wl_drive.sym} 460 2200 0 0 {name=Xdrow00[7:0]}
C {devices/lab_pin.sym} 535 2200 0 1 {name=p196 lab=WL[7:0]}
C {devices/lab_pin.sym} 460 2140 0 1 {name=p197 lab=VDD}
C {devices/lab_pin.sym} 460 2260 0 1 {name=p198 lab=VSS}
C {row_decoder/wl_nand3.sym} 160 2400 0 0 {name=Xnrow01[15:8]}
C {devices/lab_pin.sym} 85 2380 0 0 {name=p199 lab=L[7:0]}
C {devices/lab_pin.sym} 85 2400 0 0 {name=p200 lab=M[1]}
C {devices/lab_pin.sym} 85 2420 0 0 {name=p201 lab=H[0]}
C {devices/lab_pin.sym} 160 2340 0 1 {name=p202 lab=VDD}
C {devices/lab_pin.sym} 160 2460 0 1 {name=p203 lab=VSS}
N 235 2400 385 2400 {}
C {devices/lab_pin.sym} 310 2400 0 0 {name=p204 lab=nrow01[15:8]}
C {row_decoder/wl_drive.sym} 460 2400 0 0 {name=Xdrow01[15:8]}
C {devices/lab_pin.sym} 535 2400 0 1 {name=p205 lab=WL[15:8]}
C {devices/lab_pin.sym} 460 2340 0 1 {name=p206 lab=VDD}
C {devices/lab_pin.sym} 460 2460 0 1 {name=p207 lab=VSS}
C {row_decoder/wl_nand3.sym} 160 2600 0 0 {name=Xnrow02[23:16]}
C {devices/lab_pin.sym} 85 2580 0 0 {name=p208 lab=L[7:0]}
C {devices/lab_pin.sym} 85 2600 0 0 {name=p209 lab=M[2]}
C {devices/lab_pin.sym} 85 2620 0 0 {name=p210 lab=H[0]}
C {devices/lab_pin.sym} 160 2540 0 1 {name=p211 lab=VDD}
C {devices/lab_pin.sym} 160 2660 0 1 {name=p212 lab=VSS}
N 235 2600 385 2600 {}
C {devices/lab_pin.sym} 310 2600 0 0 {name=p213 lab=nrow02[23:16]}
C {row_decoder/wl_drive.sym} 460 2600 0 0 {name=Xdrow02[23:16]}
C {devices/lab_pin.sym} 535 2600 0 1 {name=p214 lab=WL[23:16]}
C {devices/lab_pin.sym} 460 2540 0 1 {name=p215 lab=VDD}
C {devices/lab_pin.sym} 460 2660 0 1 {name=p216 lab=VSS}
C {row_decoder/wl_nand3.sym} 160 2800 0 0 {name=Xnrow03[31:24]}
C {devices/lab_pin.sym} 85 2780 0 0 {name=p217 lab=L[7:0]}
C {devices/lab_pin.sym} 85 2800 0 0 {name=p218 lab=M[3]}
C {devices/lab_pin.sym} 85 2820 0 0 {name=p219 lab=H[0]}
C {devices/lab_pin.sym} 160 2740 0 1 {name=p220 lab=VDD}
C {devices/lab_pin.sym} 160 2860 0 1 {name=p221 lab=VSS}
N 235 2800 385 2800 {}
C {devices/lab_pin.sym} 310 2800 0 0 {name=p222 lab=nrow03[31:24]}
C {row_decoder/wl_drive.sym} 460 2800 0 0 {name=Xdrow03[31:24]}
C {devices/lab_pin.sym} 535 2800 0 1 {name=p223 lab=WL[31:24]}
C {devices/lab_pin.sym} 460 2740 0 1 {name=p224 lab=VDD}
C {devices/lab_pin.sym} 460 2860 0 1 {name=p225 lab=VSS}
C {row_decoder/wl_nand3.sym} 790 2200 0 0 {name=Xnrow10[39:32]}
C {devices/lab_pin.sym} 715 2180 0 0 {name=p226 lab=L[7:0]}
C {devices/lab_pin.sym} 715 2200 0 0 {name=p227 lab=M[0]}
C {devices/lab_pin.sym} 715 2220 0 0 {name=p228 lab=H[1]}
C {devices/lab_pin.sym} 790 2140 0 1 {name=p229 lab=VDD}
C {devices/lab_pin.sym} 790 2260 0 1 {name=p230 lab=VSS}
N 865 2200 1015 2200 {}
C {devices/lab_pin.sym} 940 2200 0 0 {name=p231 lab=nrow10[39:32]}
C {row_decoder/wl_drive.sym} 1090 2200 0 0 {name=Xdrow10[39:32]}
C {devices/lab_pin.sym} 1165 2200 0 1 {name=p232 lab=WL[39:32]}
C {devices/lab_pin.sym} 1090 2140 0 1 {name=p233 lab=VDD}
C {devices/lab_pin.sym} 1090 2260 0 1 {name=p234 lab=VSS}
C {row_decoder/wl_nand3.sym} 790 2400 0 0 {name=Xnrow11[47:40]}
C {devices/lab_pin.sym} 715 2380 0 0 {name=p235 lab=L[7:0]}
C {devices/lab_pin.sym} 715 2400 0 0 {name=p236 lab=M[1]}
C {devices/lab_pin.sym} 715 2420 0 0 {name=p237 lab=H[1]}
C {devices/lab_pin.sym} 790 2340 0 1 {name=p238 lab=VDD}
C {devices/lab_pin.sym} 790 2460 0 1 {name=p239 lab=VSS}
N 865 2400 1015 2400 {}
C {devices/lab_pin.sym} 940 2400 0 0 {name=p240 lab=nrow11[47:40]}
C {row_decoder/wl_drive.sym} 1090 2400 0 0 {name=Xdrow11[47:40]}
C {devices/lab_pin.sym} 1165 2400 0 1 {name=p241 lab=WL[47:40]}
C {devices/lab_pin.sym} 1090 2340 0 1 {name=p242 lab=VDD}
C {devices/lab_pin.sym} 1090 2460 0 1 {name=p243 lab=VSS}
C {row_decoder/wl_nand3.sym} 790 2600 0 0 {name=Xnrow12[55:48]}
C {devices/lab_pin.sym} 715 2580 0 0 {name=p244 lab=L[7:0]}
C {devices/lab_pin.sym} 715 2600 0 0 {name=p245 lab=M[2]}
C {devices/lab_pin.sym} 715 2620 0 0 {name=p246 lab=H[1]}
C {devices/lab_pin.sym} 790 2540 0 1 {name=p247 lab=VDD}
C {devices/lab_pin.sym} 790 2660 0 1 {name=p248 lab=VSS}
N 865 2600 1015 2600 {}
C {devices/lab_pin.sym} 940 2600 0 0 {name=p249 lab=nrow12[55:48]}
C {row_decoder/wl_drive.sym} 1090 2600 0 0 {name=Xdrow12[55:48]}
C {devices/lab_pin.sym} 1165 2600 0 1 {name=p250 lab=WL[55:48]}
C {devices/lab_pin.sym} 1090 2540 0 1 {name=p251 lab=VDD}
C {devices/lab_pin.sym} 1090 2660 0 1 {name=p252 lab=VSS}
C {row_decoder/wl_nand3.sym} 790 2800 0 0 {name=Xnrow13[63:56]}
C {devices/lab_pin.sym} 715 2780 0 0 {name=p253 lab=L[7:0]}
C {devices/lab_pin.sym} 715 2800 0 0 {name=p254 lab=M[3]}
C {devices/lab_pin.sym} 715 2820 0 0 {name=p255 lab=H[1]}
C {devices/lab_pin.sym} 790 2740 0 1 {name=p256 lab=VDD}
C {devices/lab_pin.sym} 790 2860 0 1 {name=p257 lab=VSS}
N 865 2800 1015 2800 {}
C {devices/lab_pin.sym} 940 2800 0 0 {name=p258 lab=nrow13[63:56]}
C {row_decoder/wl_drive.sym} 1090 2800 0 0 {name=Xdrow13[63:56]}
C {devices/lab_pin.sym} 1165 2800 0 1 {name=p259 lab=WL[63:56]}
C {devices/lab_pin.sym} 1090 2740 0 1 {name=p260 lab=VDD}
C {devices/lab_pin.sym} 1090 2860 0 1 {name=p261 lab=VSS}
C {row_decoder/wl_nand3.sym} 1420 2200 0 0 {name=Xnrow20[71:64]}
C {devices/lab_pin.sym} 1345 2180 0 0 {name=p262 lab=L[7:0]}
C {devices/lab_pin.sym} 1345 2200 0 0 {name=p263 lab=M[0]}
C {devices/lab_pin.sym} 1345 2220 0 0 {name=p264 lab=H[2]}
C {devices/lab_pin.sym} 1420 2140 0 1 {name=p265 lab=VDD}
C {devices/lab_pin.sym} 1420 2260 0 1 {name=p266 lab=VSS}
N 1495 2200 1645 2200 {}
C {devices/lab_pin.sym} 1570 2200 0 0 {name=p267 lab=nrow20[71:64]}
C {row_decoder/wl_drive.sym} 1720 2200 0 0 {name=Xdrow20[71:64]}
C {devices/lab_pin.sym} 1795 2200 0 1 {name=p268 lab=WL[71:64]}
C {devices/lab_pin.sym} 1720 2140 0 1 {name=p269 lab=VDD}
C {devices/lab_pin.sym} 1720 2260 0 1 {name=p270 lab=VSS}
C {row_decoder/wl_nand3.sym} 1420 2400 0 0 {name=Xnrow21[79:72]}
C {devices/lab_pin.sym} 1345 2380 0 0 {name=p271 lab=L[7:0]}
C {devices/lab_pin.sym} 1345 2400 0 0 {name=p272 lab=M[1]}
C {devices/lab_pin.sym} 1345 2420 0 0 {name=p273 lab=H[2]}
C {devices/lab_pin.sym} 1420 2340 0 1 {name=p274 lab=VDD}
C {devices/lab_pin.sym} 1420 2460 0 1 {name=p275 lab=VSS}
N 1495 2400 1645 2400 {}
C {devices/lab_pin.sym} 1570 2400 0 0 {name=p276 lab=nrow21[79:72]}
C {row_decoder/wl_drive.sym} 1720 2400 0 0 {name=Xdrow21[79:72]}
C {devices/lab_pin.sym} 1795 2400 0 1 {name=p277 lab=WL[79:72]}
C {devices/lab_pin.sym} 1720 2340 0 1 {name=p278 lab=VDD}
C {devices/lab_pin.sym} 1720 2460 0 1 {name=p279 lab=VSS}
C {row_decoder/wl_nand3.sym} 1420 2600 0 0 {name=Xnrow22[87:80]}
C {devices/lab_pin.sym} 1345 2580 0 0 {name=p280 lab=L[7:0]}
C {devices/lab_pin.sym} 1345 2600 0 0 {name=p281 lab=M[2]}
C {devices/lab_pin.sym} 1345 2620 0 0 {name=p282 lab=H[2]}
C {devices/lab_pin.sym} 1420 2540 0 1 {name=p283 lab=VDD}
C {devices/lab_pin.sym} 1420 2660 0 1 {name=p284 lab=VSS}
N 1495 2600 1645 2600 {}
C {devices/lab_pin.sym} 1570 2600 0 0 {name=p285 lab=nrow22[87:80]}
C {row_decoder/wl_drive.sym} 1720 2600 0 0 {name=Xdrow22[87:80]}
C {devices/lab_pin.sym} 1795 2600 0 1 {name=p286 lab=WL[87:80]}
C {devices/lab_pin.sym} 1720 2540 0 1 {name=p287 lab=VDD}
C {devices/lab_pin.sym} 1720 2660 0 1 {name=p288 lab=VSS}
C {row_decoder/wl_nand3.sym} 1420 2800 0 0 {name=Xnrow23[95:88]}
C {devices/lab_pin.sym} 1345 2780 0 0 {name=p289 lab=L[7:0]}
C {devices/lab_pin.sym} 1345 2800 0 0 {name=p290 lab=M[3]}
C {devices/lab_pin.sym} 1345 2820 0 0 {name=p291 lab=H[2]}
C {devices/lab_pin.sym} 1420 2740 0 1 {name=p292 lab=VDD}
C {devices/lab_pin.sym} 1420 2860 0 1 {name=p293 lab=VSS}
N 1495 2800 1645 2800 {}
C {devices/lab_pin.sym} 1570 2800 0 0 {name=p294 lab=nrow23[95:88]}
C {row_decoder/wl_drive.sym} 1720 2800 0 0 {name=Xdrow23[95:88]}
C {devices/lab_pin.sym} 1795 2800 0 1 {name=p295 lab=WL[95:88]}
C {devices/lab_pin.sym} 1720 2740 0 1 {name=p296 lab=VDD}
C {devices/lab_pin.sym} 1720 2860 0 1 {name=p297 lab=VSS}
C {row_decoder/wl_nand3.sym} 2050 2200 0 0 {name=Xnrow30[103:96]}
C {devices/lab_pin.sym} 1975 2180 0 0 {name=p298 lab=L[7:0]}
C {devices/lab_pin.sym} 1975 2200 0 0 {name=p299 lab=M[0]}
C {devices/lab_pin.sym} 1975 2220 0 0 {name=p300 lab=H[3]}
C {devices/lab_pin.sym} 2050 2140 0 1 {name=p301 lab=VDD}
C {devices/lab_pin.sym} 2050 2260 0 1 {name=p302 lab=VSS}
N 2125 2200 2275 2200 {}
C {devices/lab_pin.sym} 2200 2200 0 0 {name=p303 lab=nrow30[103:96]}
C {row_decoder/wl_drive.sym} 2350 2200 0 0 {name=Xdrow30[103:96]}
C {devices/lab_pin.sym} 2425 2200 0 1 {name=p304 lab=WL[103:96]}
C {devices/lab_pin.sym} 2350 2140 0 1 {name=p305 lab=VDD}
C {devices/lab_pin.sym} 2350 2260 0 1 {name=p306 lab=VSS}
C {row_decoder/wl_nand3.sym} 2050 2400 0 0 {name=Xnrow31[111:104]}
C {devices/lab_pin.sym} 1975 2380 0 0 {name=p307 lab=L[7:0]}
C {devices/lab_pin.sym} 1975 2400 0 0 {name=p308 lab=M[1]}
C {devices/lab_pin.sym} 1975 2420 0 0 {name=p309 lab=H[3]}
C {devices/lab_pin.sym} 2050 2340 0 1 {name=p310 lab=VDD}
C {devices/lab_pin.sym} 2050 2460 0 1 {name=p311 lab=VSS}
N 2125 2400 2275 2400 {}
C {devices/lab_pin.sym} 2200 2400 0 0 {name=p312 lab=nrow31[111:104]}
C {row_decoder/wl_drive.sym} 2350 2400 0 0 {name=Xdrow31[111:104]}
C {devices/lab_pin.sym} 2425 2400 0 1 {name=p313 lab=WL[111:104]}
C {devices/lab_pin.sym} 2350 2340 0 1 {name=p314 lab=VDD}
C {devices/lab_pin.sym} 2350 2460 0 1 {name=p315 lab=VSS}
C {row_decoder/wl_nand3.sym} 2050 2600 0 0 {name=Xnrow32[119:112]}
C {devices/lab_pin.sym} 1975 2580 0 0 {name=p316 lab=L[7:0]}
C {devices/lab_pin.sym} 1975 2600 0 0 {name=p317 lab=M[2]}
C {devices/lab_pin.sym} 1975 2620 0 0 {name=p318 lab=H[3]}
C {devices/lab_pin.sym} 2050 2540 0 1 {name=p319 lab=VDD}
C {devices/lab_pin.sym} 2050 2660 0 1 {name=p320 lab=VSS}
N 2125 2600 2275 2600 {}
C {devices/lab_pin.sym} 2200 2600 0 0 {name=p321 lab=nrow32[119:112]}
C {row_decoder/wl_drive.sym} 2350 2600 0 0 {name=Xdrow32[119:112]}
C {devices/lab_pin.sym} 2425 2600 0 1 {name=p322 lab=WL[119:112]}
C {devices/lab_pin.sym} 2350 2540 0 1 {name=p323 lab=VDD}
C {devices/lab_pin.sym} 2350 2660 0 1 {name=p324 lab=VSS}
C {row_decoder/wl_nand3.sym} 2050 2800 0 0 {name=Xnrow33[127:120]}
C {devices/lab_pin.sym} 1975 2780 0 0 {name=p325 lab=L[7:0]}
C {devices/lab_pin.sym} 1975 2800 0 0 {name=p326 lab=M[3]}
C {devices/lab_pin.sym} 1975 2820 0 0 {name=p327 lab=H[3]}
C {devices/lab_pin.sym} 2050 2740 0 1 {name=p328 lab=VDD}
C {devices/lab_pin.sym} 2050 2860 0 1 {name=p329 lab=VSS}
N 2125 2800 2275 2800 {}
C {devices/lab_pin.sym} 2200 2800 0 0 {name=p330 lab=nrow33[127:120]}
C {row_decoder/wl_drive.sym} 2350 2800 0 0 {name=Xdrow33[127:120]}
C {devices/lab_pin.sym} 2425 2800 0 1 {name=p331 lab=WL[127:120]}
C {devices/lab_pin.sym} 2350 2740 0 1 {name=p332 lab=VDD}
C {devices/lab_pin.sym} 2350 2860 0 1 {name=p333 lab=VSS}
