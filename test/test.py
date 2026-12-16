# SPDX-FileCopyrightText: © 2026 Robby Kurniawan Harahap
# SPDX-License-Identifier: Apache-2.0
#
# Tests for tt_um_robbyku13_sipo8 (8-bit serial-in parallel-out with hold register).
# Only top-level ports are used, so the same tests run at RTL and gate level.
#
# Pin map:
#   ui_in[0]    D (serial data, LSB first)
#   uo_out[7:0] Y7..Y0 (held byte)
#   uio[2:0]    clock counter (0..7)
#   uio[3]      F (high while the 8th bit is on D)

import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, RisingEdge


def cnt_of(dut):
    return int(dut.uio_out.value) & 0x7


def f_of(dut):
    return (int(dut.uio_out.value) >> 3) & 0x1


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


async def send_byte(dut, value, prev, noise=False):
    """Shift `value` in LSB first. Must be called right after a falling edge.

    Checks on every bit: counter, F, and that Y still holds `prev`.
    Returns at the falling edge after the 8th rising edge.
    """
    for i in range(8):
        assert cnt_of(dut) == i, f"bit {i}: cnt={cnt_of(dut)}, expected {i}"
        assert f_of(dut) == (1 if i == 7 else 0), f"bit {i}: F={f_of(dut)}"
        assert int(dut.uo_out.value) == prev, (
            f"bit {i}: Y=0x{int(dut.uo_out.value):02X}, expected hold 0x{prev:02X}"
        )
        bit = (value >> i) & 1
        upper = (random.getrandbits(7) << 1) if noise else 0  # ui_in[7:1] must be ignored
        dut.ui_in.value = upper | bit
        if noise:
            dut.uio_in.value = random.getrandbits(8)  # uio inputs must be ignored
        await RisingEdge(dut.clk)
        await FallingEdge(dut.clk)
    assert int(dut.uo_out.value) == value, (
        f"after byte: Y=0x{int(dut.uo_out.value):02X}, expected 0x{value:02X}"
    )


@cocotb.test()
async def test_reset_state(dut):
    """After reset: Y=0, counter=0, F=0, uio_oe=0x0F."""
    await reset(dut)
    assert int(dut.uo_out.value) == 0
    assert cnt_of(dut) == 0
    assert f_of(dut) == 0
    assert int(dut.uio_oe.value) == 0x0F
    assert (int(dut.uio_out.value) >> 4) == 0, "uio_out[7:4] must be 0"
    dut._log.info("reset state OK")


@cocotb.test()
async def test_counter_and_f(dut):
    """Counter runs 0..7 and wraps; F is high only when counter == 7."""
    await reset(dut)
    seen = []
    for k in range(24):
        c, f = cnt_of(dut), f_of(dut)
        seen.append(c)
        assert c == k % 8, f"cycle {k}: cnt={c}"
        assert f == (1 if c == 7 else 0), f"cycle {k}: F={f} with cnt={c}"
        await RisingEdge(dut.clk)
        await FallingEdge(dut.clk)
    dut._log.info(f"counter sequence: {seen}")


@cocotb.test()
async def test_fixed_bytes(dut):
    """Known patterns, back to back, with hold checked during the next byte."""
    await reset(dut)
    prev = 0
    for b in [0xA5, 0x3C, 0xFF, 0x00, 0x81, 0x01, 0x80, 0x5A]:
        await send_byte(dut, b, prev)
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
        await send_byte(dut, b, prev, noise=True)
        prev = b
    dut._log.info("200 random bytes OK")


@cocotb.test()
async def test_reset_midstream(dut):
    """Reset in the middle of a byte: Y and counter clear, next byte frames correctly."""
    await reset(dut)
    await send_byte(dut, 0xC3, 0)
    # shift 3 bits of a byte that is never completed
    for bit in (1, 0, 1):
        dut.ui_in.value = bit
        await RisingEdge(dut.clk)
        await FallingEdge(dut.clk)
    assert cnt_of(dut) == 3
    assert int(dut.uo_out.value) == 0xC3
    # reset for 2 cycles
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 2)
    await FallingEdge(dut.clk)
    assert int(dut.uo_out.value) == 0 and cnt_of(dut) == 0
    dut.rst_n.value = 1
    await send_byte(dut, 0x96, 0)
    dut._log.info("mid-stream reset OK")
