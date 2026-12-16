/*
 * Copyright (c) 2026 Robby Kurniawan Harahap
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none

module tt_um_robbyku13_sipo8 (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);

  wire [7:0] q;
  wire [7:0] y;
  wire [2:0] cnt;
  wire       f;

  sipo8 u_sipo8 (
      .clk  (clk),
      .rst_n(rst_n),
      .d    (ui_in[0]),
      .q    (q),
      .y    (y),
      .cnt  (cnt),
      .f    (f)
  );

  // uo_out[7:0] = Y7..Y0 (held parallel byte)
  assign uo_out  = y;

  // uio[2:0] = counter, uio[3] = F, uio[7:4] unused
  assign uio_out = {4'b0000, f, cnt};
  assign uio_oe  = 8'b0000_1111;

  // List all unused inputs to prevent warnings
  wire _unused = &{ena, ui_in[7:1], uio_in, q, 1'b0};

endmodule
