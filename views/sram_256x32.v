// sram_256x32 -- behavioural (functional-only) Verilog model TEMPLATE of the
// 256 x 32 single-port synchronous SRAM macro (sky130-sram issue #7).
//
// TEMPLATE, not a ratified interface. The port names follow issue #1's draft
// (CLK, CEB, WEB, WMASK[3:0], ADDR[7:0], DIN[31:0], DOUT[31:0]; CEB is that
// draft's CEB/CSB either/or) plus VDD and VSS, and stay provisional until
// spec/target-spec.md is ratified: views/check_pinlist.py fails if this
// header, the pin table in views/README.md, the spec, the LEF abstract or the
// Liberty view name a pin the others do not -- so a ratified change lands in
// this header and that table together, and the validator shows whatever else
// still disagrees.
// Written after 2AMLogic/gf180-sram's views/sram_256x32.v (issue #468 there),
// with that macro's active-low per-bit WEN replaced by this spec's 4-byte
// write mask.
//
// Behaviour, all explicit:
//   * one 256 x 32 memory array and one registered read port; nothing happens
//     between rising CLK edges
//   * CEB    chip enable, active low. CEB = 1 at a rising edge is an idle
//           cycle: nothing is written and DOUT keeps its value
//   * WEB    write enable, active low, sampled with CEB at each rising CLK
//           edge: WEB = 0 writes DIN into the word at ADDR, WEB = 1 reads
//           that word
//   * WMASK  per-byte write mask, active HIGH: WMASK[b] = 1 writes byte b of
//           DIN (DIN[8b+7:8b]) into byte b of the word; WMASK[b] = 0 leaves
//           byte b unchanged. WMASK all low with WEB = 0 is a no-op write.
//           WMASK is ignored on a read
//   * DOUT   X before the first read; takes the word at ADDR at the rising
//           edge that accepts a read; holds it across later writes and idle
//           cycles (no write-through)
//   * no reset pin: the consumer holds CEB high during reset
//
// Scope: functional only, NO timing -- no specify block, no delays, no
// setup/hold checks. Not evidence for any spec row and not a substitute for
// the Liberty view. VDD and VSS are ports so every view names the same pins;
// the model reads neither.
//
// Self-checking bench: views/tb_sram_256x32.v, run by
//   python3 views/check_pinlist.py      (pin lists, then iverilog + vvp)

`timescale 1ns/1ps

module sram_256x32 (
    input  wire        CLK,
    input  wire        CEB,
    input  wire        WEB,
    input  wire [3:0]  WMASK,
    input  wire [7:0]  ADDR,
    input  wire [31:0] DIN,
    output reg  [31:0] DOUT,
    inout  wire        VDD,
    inout  wire        VSS
);

    reg [31:0] mem [0:255];

    // "DOUT is X before the first read" -- explicit, though an unassigned
    // reg would read as X anyway.
    initial DOUT = {32{1'bx}};

    // one mask bit fanned out to its byte
    wire [31:0] byte_mask = {{8{WMASK[3]}}, {8{WMASK[2]}}, {8{WMASK[1]}}, {8{WMASK[0]}}};

    always @(posedge CLK) begin
        if (!CEB) begin
            if (!WEB) begin
                // bytes under a low mask bit keep their value; with WMASK all
                // low this assigns the word its own value -- the no-op write
                mem[ADDR] <= (DIN & byte_mask) | (mem[ADDR] & ~byte_mask);
            end else begin
                // registered read; DOUT keeps this value across later writes
                // and idle cycles (no write-through)
                DOUT <= mem[ADDR];
            end
        end
    end

endmodule
