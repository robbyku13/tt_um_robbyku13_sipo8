/*
 * Copyright (c) 2026 Robby Kurniawan Harahap
 * SPDX-License-Identifier: Apache-2.0
 *
 * sipo8 - "dump accumulator": 8-bit serial-to-parallel converter with output hold register.
 *
 * Synchronous re-implementation of the original schematic:
 *   - Modified Johnson Counter (accumulator): D -> Q7 -> Q6 -> ... -> Q0 on every clock.
 *     The AND gate in front of every flip-flop clears the register (synchronous) on
 *     reset or when F is high, so every packet starts from an empty register.
 *     The first bit received ends up in Q0/Y0 (LSB first).
 *   - Clock Counter (D3..D0): 4-bit counter 0,1,...,7,8,0,...  (9 states)
 *       D0' = ~D0 & ~D3,  D1' = D1 ^ D0,  D2' = D2 ^ (D1 & D0),  D3' = D2 & D1 & D0
 *   - F = 1 in state 8 (eight bits have been accumulated).
 *   - PIPO register: copies Q7..Q0 to Y7..Y0 on the clock edge where F is high,
 *     then holds it until the next packet is complete.
 *
 * One packet = 9 clocks: 8 data bits (counter 0..7) + 1 dump cycle (counter 8, D ignored).
 *
 * Difference from the schematic: the schematic clocks the PIPO register with F
 * (a derived, glitch-prone clock that races with the shift edge). Here everything
 * runs on the single clock `clk` and F is a clock enable.
 */

`default_nettype none

module sipo8 (
    input  wire       clk,
    input  wire       rst_n,   // synchronous, active low
    input  wire       d,       // serial data in
    output reg  [7:0] q,       // accumulator (Q7..Q0)
    output reg  [7:0] y,       // held parallel output (Y7..Y0)
    output reg  [3:0] cnt,     // clock counter (D3..D0)
    output wire       f        // flag: packet complete
);

  assign f = cnt[3];  // cnt is 8 (4'b1000) only in the dump state

  always @(posedge clk) begin
    if (!rst_n) begin
      q   <= 8'd0;
      y   <= 8'd0;
      cnt <= 4'd0;
    end else begin
      // Clock counter, gate-level equations of the schematic
      cnt[0] <= ~cnt[0] & ~cnt[3];
      cnt[1] <= cnt[1] ^ cnt[0];
      cnt[2] <= cnt[2] ^ (cnt[1] & cnt[0]);
      cnt[3] <= cnt[2] & cnt[1] & cnt[0];

      if (f) begin
        y <= q;      // dump the complete packet
        q <= 8'd0;   // clear the accumulator
      end else begin
        q <= {d, q[7:1]};
      end
    end
  end

endmodule
