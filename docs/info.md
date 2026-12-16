<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

This project is an 8-bit serial-to-parallel converter (SIPO) with an output hold register.
It has three blocks, all clocked by the single project clock:

1. **Shift register (Q7..Q0).** On every rising clock edge the serial input `D` (`ui[0]`) enters Q7
   and all bits move one place towards Q0. Data is sent **LSB first**: after 8 clocks the first bit is in Q0.
2. **Clock counter (CNT2..CNT0).** A 3-bit counter counts 0 to 7 and wraps. It is visible on `uio[2:0]`.
3. **Hold register (Y7..Y0).** When the counter is 7, the flag `F` (`uio[3]`) is high. This means the
   8th bit of the byte is on `D`. On that clock edge the complete byte is loaded into Y7..Y0 (`uo[7:0]`)
   and held there for the next 8 clocks, while the next byte is being shifted in.

Timing, starting after reset (each line is one clock period):

| Clock period | D on `ui[0]` | CNT | F | Y on `uo` |
|---|---|---|---|---|
| 1 | bit 0 (LSB) | 0 | 0 | previous byte |
| 2 ... 7 | bit 1 ... bit 6 | 1 ... 6 | 0 | previous byte |
| 8 | bit 7 (MSB) | 7 | 1 | previous byte |
| 9 | bit 0 of next byte | 0 | 0 | **new byte** |

Reset (`rst_n` low, synchronous) clears the shift register, the counter and Y. The first byte is framed
from the first clock after reset is released. There is no separate start signal: the transmitter must
stay in step with the counter, which it can do by watching `F` or `CNT`.

Design note: the original schematic clocks the hold register with `F`. This version uses `F` as a clock
enable instead, so the whole design runs on one clock. This avoids glitches on a derived clock and a race
between the shift edge and the load edge.

## How to test

1. Select the project and set a slow clock (for example 1 kHz to 1 MHz) from the demo board.
2. Pulse `rst_n` low for at least one clock, then release it.
3. Change `D` (`ui[0]`) while the clock is low, one bit per clock, LSB first.
4. After the 8th bit, `uo[7:0]` shows the byte and keeps it for the next 8 clocks.
5. `uio[3]` (F) is high for one clock per byte and can be used as a "byte complete" strobe.
   `uio[2:0]` shows the bit position.

Example: to receive 0xA5 (1010 0101), send 1, 0, 1, 0, 0, 1, 0, 1.

| Pin | Direction | Function |
|---|---|---|
| `ui[0]` | in | D, serial data |
| `ui[7:1]` | in | unused |
| `uo[7:0]` | out | Y7..Y0, held byte |
| `uio[2:0]` | out | CNT2..CNT0 |
| `uio[3]` | out | F, byte complete |
| `uio[7:4]` | in | unused |

## External hardware

None. The demo board's DIP switches, clock and LEDs (or the RP2040) are enough.
