# SPDX-FileCopyrightText: © 2026 Robby Kurniawan Harahap
# SPDX-License-Identifier: Apache-2.0
#
# Tests for tt_um_robbyku13_sipo8 (dump accumulator, 8-bit serial-in parallel-out).
# Only top-level ports are used, so the same tests run at RTL and gate level.
#
# Pin map:
#   ui_in[0]    D (serial data, LSB first)
#   uo_out[7:0] Y7..Y0 (held byte)
#   uio[3:0]    clock counter D3..D0 (0..8)
#   uio[4]      F (high in counter state 8 = dump cycle)
#
# One packet = 9 clocks: 8 data bits (counter 0..7) + 1 dump cycle (counter 8, D ignored).
# Y changes on the same clock edge on which F rises (as in the Cadence simulation),
# so the new byte is already on Y while F = 1.

import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, RisingEdge


def cnt_of(dut):
    return int(dut.uio_out.value) & 0xF


def f_of(dut):
    return (int(dut.uio_out.value) >> 4) & 0x1


async def tick(dut):
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)


async def reset(dut):
    """Start clock, hold reset, release on a falling edge (inputs change on falling edges)."""
    cocotb.start_soon(Clock(dut.clk, 1, unit="us").start())  # 1 MHz
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1


def drive(dut, bit, noise):
    upper = (random.getrandbits(7) << 1) if noise else 0  # ui_in[7:1] must be ignored
    dut.ui_in.value = upper | bit
    if noise:
        dut.uio_in.value = random.getrandbits(8)  # uio inputs must be ignored


async def send_packet(dut, value, prev, noise=False):
    """Send one 9-clock packet. Must be called right after a falling edge, counter = 0.

    Checks every clock: counter, F, and that Y still holds `prev` until F rises.
    While F = 1 the new byte must already be on Y.
    In the dump cycle D gets a random value, which must not reach Y (now or in the next packet).
    Returns at the falling edge after the dump edge (counter back to 0).
    """
    for i in range(8):
        assert cnt_of(dut) == i, f"bit {i}: cnt={cnt_of(dut)}, expected {i}"
        assert f_of(dut) == 0, f"bit {i}: F={f_of(dut)}, expected 0"
        assert int(dut.uo_out.value) == prev, (
            f"bit {i}: Y=0x{int(dut.uo_out.value):02X}, expected hold 0x{prev:02X}"
        )
        drive(dut, (value >> i) & 1, noise)
        await tick(dut)
    # dump cycle
    assert cnt_of(dut) == 8, f"dump: cnt={cnt_of(dut)}, expected 8"
    assert f_of(dut) == 1, "dump: F must be 1"
    assert int(dut.uo_out.value) == value, (
        f"F=1: Y=0x{int(dut.uo_out.value):02X}, expected new byte 0x{value:02X}"
    )
    drive(dut, random.getrandbits(1), noise)  # D is ignored in the dump cycle
    await tick(dut)
    assert cnt_of(dut) == 0, f"after dump: cnt={cnt_of(dut)}, expected 0"
    assert f_of(dut) == 0
    assert int(dut.uo_out.value) == value, (
        f"after dump: Y=0x{int(dut.uo_out.value):02X}, expected 0x{value:02X}"
    )


@cocotb.test()
async def test_reset_state(dut):
    """After reset: Y=0, counter=0, F=0, uio_oe=0x1F, uio_out[7:5]=0."""
    await reset(dut)
    assert int(dut.uo_out.value) == 0
    assert cnt_of(dut) == 0
    assert f_of(dut) == 0
    assert int(dut.uio_oe.value) == 0x1F
    assert (int(dut.uio_out.value) >> 5) == 0, "uio_out[7:5] must be 0"
    dut._log.info("reset state OK")


@cocotb.test()
async def test_counter_and_f(dut):
    """Counter runs 0..8 and wraps (9 states); F is high only in state 8."""
    await reset(dut)
    seen = []
    for k in range(27):
        c, f = cnt_of(dut), f_of(dut)
        seen.append(c)
        assert c == k % 9, f"cycle {k}: cnt={c}, expected {k % 9}"
        assert f == (1 if c == 8 else 0), f"cycle {k}: F={f} with cnt={c}"
        await tick(dut)
    dut._log.info(f"counter sequence: {seen}")


@cocotb.test()
async def test_fixed_bytes(dut):
    """Known patterns, back to back, with hold checked during the next packet."""
    random.seed(1)
    await reset(dut)
    prev = 0
    for b in [0xA5, 0x3C, 0xFF, 0x00, 0x81, 0x01, 0x80, 0x5A]:
        await send_packet(dut, b, prev)
        dut._log.info(f"Y = 0x{b:02X} OK")
        prev = b


@cocotb.test()
async def test_random_bytes_with_noise(dut):
    """200 random bytes; unused inputs ui_in[7:1] and uio_in toggle randomly."""
    random.seed(1234)
    await reset(dut)
    prev = 0
    for _ in range(200):
        b = random.getrandbits(8)
        await send_packet(dut, b, prev, noise=True)
        prev = b
    dut._log.info("200 random bytes OK")


@cocotb.test()
async def test_reset_midstream(dut):
    """Reset in the middle of a packet: Y and counter clear, next packet frames correctly."""
    random.seed(7)
    await reset(dut)
    await send_packet(dut, 0xC3, 0)
    for bit in (1, 0, 1):  # 3 bits of a packet that is never completed
        dut.ui_in.value = bit
        await tick(dut)
    assert cnt_of(dut) == 3
    assert int(dut.uo_out.value) == 0xC3
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 2)
    await FallingEdge(dut.clk)
    assert int(dut.uo_out.value) == 0 and cnt_of(dut) == 0
    dut.rst_n.value = 1
    await send_packet(dut, 0x96, 0)
    dut._log.info("mid-stream reset OK")
