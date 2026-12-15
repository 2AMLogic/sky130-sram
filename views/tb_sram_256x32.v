// tb_sram_256x32 -- self-checking bench for views/sram_256x32.v (issue #7).
//
// Covers, in order:
//   * DOUT all-X before the first read, and still X after a write (a write
//     never drives DOUT -- no write-through), then the read-back;
//   * the per-byte write mask: one byte, two bytes, and an all-low mask as a
//     no-op write (the word is unchanged and DOUT holds);
//   * CEB high as an idle cycle: no write lands and DOUT holds; DOUT holds
//     across a write to another address and across an idle cycle.
//
// Self-verdict for views/check_pinlist.py (iverilog + vvp): prints
// "TB-RESULT: FAIL" on any mismatch and "TB-RESULT: PASS" exactly once, after
// the last check. T = 10 ns is for readability only; the model asserts
// nothing about timing, so no check in here depends on a delay.

`timescale 1ns/1ps

module tb_sram_256x32;

    localparam integer T = 10;           // ns, the CLK period
    localparam [31:0] M32 = 32'hFFFFFFFF;
    localparam [3:0]  M4 = 4'hF;

    reg         CLK = 1'b0;
    reg         CEB = 1'b1;
    reg         WEB = 1'b1;
    reg  [3:0]  WMASK = 4'h0;            // safe default: nothing writable
    reg  [7:0]  ADDR = 8'h00;
    reg  [31:0] DIN = 32'h00000000;
    wire [31:0] DOUT;
    wire        VDD = 1'b1;
    wire        VSS = 1'b0;

    integer errors = 0;

    sram_256x32 dut (
        .CLK(CLK), .CEB(CEB), .WEB(WEB), .WMASK(WMASK),
        .ADDR(ADDR), .DIN(DIN), .DOUT(DOUT), .VDD(VDD), .VSS(VSS)
    );

    always #(T/2) CLK = ~CLK;

    task check(input [8*48-1:0] label, input [31:0] got, input [31:0] exp);
        begin
            if (got !== exp) begin
                errors = errors + 1;
                $display("  FAIL %0s: DOUT=%h expected %h", label, got, exp);
            end else begin
                $display("  ok   %0s: DOUT=%h", label, got);
            end
        end
    endtask

    task check_x(input [8*48-1:0] label, input [31:0] val);
        begin
            if (val !== {32{1'bx}}) begin
                errors = errors + 1;
                $display("  FAIL %0s: DOUT=%h expected all-X", label, val);
            end else begin
                $display("  ok   %0s: DOUT is all-X", label);
            end
        end
    endtask

    // Drive one cycle's inputs while CLK is low; return on the following
    // falling edge, after the registered update.
    task op(input ceb, input web, input [3:0] wmask, input [7:0] addr, input [31:0] din);
        begin
            CEB = ceb; WEB = web; WMASK = wmask; ADDR = addr; DIN = din;
            @(negedge CLK);
        end
    endtask

    initial begin
        $display("phase 1: X before the first read; a write never drives DOUT");
        #(T/4);
        check_x("DOUT all-X before any edge", DOUT);
        op(1'b0, 1'b0, M4, 8'hA7, 32'hDEADBEEF);                 // write A7, all four bytes
        check_x("DOUT all-X after the write", DOUT);
        op(1'b0, 1'b1, 4'h0, 8'hA7, 32'h00000000);               // read A7
        check("read back the full write", DOUT, 32'hDEADBEEF);

        $display("phase 2: the per-byte write mask");
        op(1'b0, 1'b0, M4, 8'h3C, 32'h00000000);                 // clear 3C
        check("DOUT holds across the clear write", DOUT, 32'hDEADBEEF);
        op(1'b0, 1'b0, 4'b0010, 8'h3C, 32'hFFFFFFFF);            // byte 1 only
        op(1'b0, 1'b1, 4'h0, 8'h3C, 32'h00000000);               // read 3C
        check("masked write landed byte 1 only", DOUT, 32'h0000FF00);
        op(1'b0, 1'b0, 4'b1001, 8'h3C, 32'hAABBCCDD);            // bytes 3 and 0 only
        op(1'b0, 1'b1, 4'h0, 8'h3C, 32'h00000000);
        check("masked write landed bytes 3 and 0 only", DOUT, 32'hAA00FFDD);
        op(1'b0, 1'b1, 4'b1111, 8'h3C, 32'h00000000);            // a read ignores WMASK
        check("WMASK is ignored on a read", DOUT, 32'hAA00FFDD);
        op(1'b0, 1'b0, 4'h0, 8'h3C, 32'h600DF00D);               // the no-op "write"
        check("DOUT holds across the no-op write", DOUT, 32'hAA00FFDD);
        op(1'b0, 1'b1, 4'h0, 8'h3C, 32'h00000000);
        check("the all-low mask wrote nothing", DOUT, 32'hAA00FFDD);

        $display("phase 3: CEB high is idle; DOUT holds across writes and idle cycles");
        op(1'b0, 1'b1, 4'h0, 8'hA7, 32'h00000000);               // read A7
        check("read A7", DOUT, 32'hDEADBEEF);
        op(1'b1, 1'b0, M4, 8'hA7, 32'h12345678);                 // CEB high: no write
        check("DOUT holds across the CEB-high cycle", DOUT, 32'hDEADBEEF);
        op(1'b0, 1'b1, 4'h0, 8'hA7, 32'h00000000);
        check("the CEB-high write did not land", DOUT, 32'hDEADBEEF);
        op(1'b0, 1'b0, M4, 8'h11, 32'hCAFEBABE);                 // write another address
        check("DOUT holds across a write to another address", DOUT, 32'hDEADBEEF);
        op(1'b1, 1'b1, 4'h0, 8'h00, 32'h00000000);               // idle
        check("DOUT holds across an idle cycle", DOUT, 32'hDEADBEEF);
        op(1'b0, 1'b1, 4'h0, 8'h11, 32'h00000000);               // read 11
        check("read 11", DOUT, 32'hCAFEBABE);
        op(1'b0, 1'b1, 4'h0, 8'hA7, 32'h00000000);               // read A7 again
        check("read A7 after the CEB-high cycle", DOUT, 32'hDEADBEEF);

        if (errors == 0) begin
            $display("TB-RESULT: PASS (all sram_256x32 model checks)");
        end else begin
            $display("TB-RESULT: FAIL (%0d check error(s))", errors);
        end
        $finish;
    end

endmodule
