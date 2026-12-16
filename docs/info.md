<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

This project is a **dump accumulator**: an 8-bit serial-to-parallel converter that only updates its
parallel output after a complete packet has been received. It has three blocks, all clocked by the
single project clock:

1. **Modified Johnson Counter (accumulator, Q7..Q0).** On every rising clock edge the serial input
   `D` (`ui[0]`) enters Q7 and all bits move one place towards Q0. Data is sent **LSB first**: after
   8 clocks the first bit is in Q0. The register shifts continuously and is only cleared by reset.
2. **Clock Counter (D3..D0).** A 4-bit counter that counts 0, 1, ..., 7, 8 and then back to 0
   (9 states). It is visible on `uio[3:0]`. Next-state equations:
   D0' = ~D0 & ~D3, D1' = D1 ^ D0, D2' = D2 ^ (D1 & D0), D3' = D2 & D1 & D0.
3. **PIPO register (Y7..Y0).** When the counter goes from 7 to 8, eight bits have been accumulated and
   the flag `F` (`uio[4]`) rises. On that same clock edge Q7..Q0 is copied to Y7..Y0 (`uo[7:0]`) and held
   until the next packet is complete. While `F` is high the new byte is already on `Y`, so `F` can be
   used as a "data valid" strobe by the next block.

One packet takes **9 clocks**: 8 data bits plus 1 dump cycle. `D` is ignored during the dump cycle.

| Clock period | D on `ui[0]` | Counter | F | Y on `uo` |
|---|---|---|---|---|
| 1 | bit 0 (LSB) | 0 | 0 | previous byte |
| 2 ... 8 | bit 1 ... bit 7 (MSB) | 1 ... 7 | 0 | previous byte |
| 9 | ignored (dump) | 8 | 1 | **new byte** |
| 10 | bit 0 of next packet | 0 | 0 | new byte (held) |

Reset (`rst_n` low, synchronous) clears the accumulator, the counter and Y. The first packet starts
on the first clock after reset is released. There is no separate start signal: the transmitter must
stay in step with the counter, which it can do by watching `F` or the counter pins.

Design note: the original schematic clocks the PIPO register with the rising edge of `F`. This version
loads Y on the same clock edge on which `F` rises, using the counter's next-state signal D3' = D2 & D1 & D0
as a clock enable, so the whole design runs on one clock and the pin timing matches the Cadence simulation.
This avoids glitches on a derived clock and a race between the shift edge and the load edge. Synthesis may remove flip-flops whose value is
never observable.

## How to test

1. Select the project and set a slow clock (for example 1 kHz to 1 MHz) from the demo board.
2. Pulse `rst_n` low for at least one clock, then release it.
3. Change `D` (`ui[0]`) while the clock is low, one bit per clock, LSB first, for 8 clocks.
4. After the 8th bit, `uio[4]` (F) is high and `uo[7:0]` already shows the byte.
5. Give one more clock (the dump cycle). The value of `D` does not matter. The byte stays on `uo[7:0]`
   during the next packet.

Example: to receive 0xA5 (1010 0101), send 1, 0, 1, 0, 0, 1, 0, 1, then one dump clock.

| Pin | Direction | Function |
|---|---|---|
| `ui[0]` | in | D, serial data |
| `ui[7:1]` | in | unused |
| `uo[7:0]` | out | Y7..Y0, held byte |
| `uio[3:0]` | out | D3..D0, clock counter |
| `uio[4]` | out | F, packet complete flag |
| `uio[7:5]` | in | unused |

## External hardware

None. The demo board's DIP switches, clock and LEDs (or the RP2040) are enough.
