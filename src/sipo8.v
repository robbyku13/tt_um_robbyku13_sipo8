/*
 * Copyright (c) 2026 Robby Kurniawan Harahap
 * SPDX-License-Identifier: Apache-2.0
 *
 * sipo8 - 8-bit serial-in parallel-out converter with output hold register.
 *
 * Synchronous re-implementation of the original schematic:
 *   - shift register  : D -> Q7 -> Q6 -> ... -> Q0   (the first bit ends up in Q0/Y0, LSB-first)
 *   - clock counter   : counts 0..7, one step per clock
 *   - F               : high while the 8th bit of a byte is on D (cnt == 7)
 *   - PIPO register   : loads the complete byte on the clock edge where F is high,
 *                       then holds it for the next 8 clocks
 *
 * Difference from the schematic: the schematic clocks the PIPO register with F
 * (a combinational, glitch-prone derived clock that races with the shift edge).
 * Here everything runs on the single clock `clk`, and F is used as a clock enable.
 */

`default_nettype none

module sipo8 (
    input  wire       clk,
    input  wire       rst_n,   // synchronous, active low
    input  wire       d,       // serial data in
    output reg  [7:0] q,       // shift register (Q7..Q0)
    output reg  [7:0] y,       // held parallel output (Y7..Y0)
    output reg  [2:0] cnt,     // clock counter
    output wire       f        // byte-complete flag
);

  assign f = (cnt == 3'd7);

  always @(posedge clk) begin
    if (!rst_n) begin
      q   <= 8'd0;
      y   <= 8'd0;
      cnt <= 3'd0;
    end else begin
      q   <= {d, q[7:1]};
      cnt <= cnt + 3'd1;
      if (f) y <= {d, q[7:1]};
    end
  end

endmodule
