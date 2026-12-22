/*
 * MSM8916 Cortex-A53 clock. XNU has no clock driver for it, so the CPUs stay
 * at whatever the bootloader chose. Same registers, order and top rate as
 * Linux (a53-pll.c, clk-pll.c, clk-regmap-mux-div.c, msm8916.dtsi). 998.4 MHz
 * is the highest rate Linux uses without raising the CPU voltage; do not go
 * above it here, because nothing in this port controls that voltage.
 */
#include <stdint.h>
#include "console.h"
#include "cpuclk.h"

#ifndef CPUCLK_HOST_TEST
static inline uint32_t rd32(uintptr_t a) { return *(volatile uint32_t *)a; }
static inline void wr32(uintptr_t a, uint32_t v)
{
	*(volatile uint32_t *)a = v;
	__asm__ volatile("dsb sy" ::: "memory");
}
#define rsr(r) ({ uint64_t _v; __asm__ volatile("isb; mrs %0, " r : "=r"(_v)); _v; })
#define wsr(r, v) __asm__ volatile("msr " r ", %0; isb" : : "r"((uint64_t)(v)))

static void delay_us(unsigned us)
{
	uint64_t end = rsr("cntpct_el0") + (uint64_t)us * 192 / 10 + 1;
	while (rsr("cntpct_el0") < end)
		;
}

/* CPU cycles counted against the fixed 19.2 MHz timer, for 1 ms. */
static uint32_t measure_mhz(void)
{
	uint64_t pmcr = rsr("pmcr_el0"), en = rsr("pmcntenset_el0"), filt = rsr("pmccfiltr_el0");

	wsr("pmccfiltr_el0", 0);
	wsr("pmcntenset_el0", 1UL << 31);
	wsr("pmcr_el0", (pmcr | 1) & ~(1UL << 3));
	uint64_t t0 = rsr("cntpct_el0"), c0 = rsr("pmccntr_el0"), t1;
	while ((t1 = rsr("cntpct_el0")) - t0 < 19200)
		;
	uint64_t c1 = rsr("pmccntr_el0");
	wsr("pmcr_el0", pmcr);
	if (!(en >> 31 & 1))
		wsr("pmcntenclr_el0", 1UL << 31);
	wsr("pmccfiltr_el0", filt);
	return (uint32_t)((c1 - c0) * 192 / 10 / (t1 - t0));
}
#endif

#define CMD_RCGR	0x0b011050UL
#define CFG_RCGR	0x0b011054UL
#define PLL_MODE	0x0b016000UL
#define PLL_L		0x0b016004UL
#define PLL_M		0x0b016008UL
#define PLL_N		0x0b01600cUL
#define PLL_STATUS	0x0b01601cUL
#define SRC_GPLL0	4
#define SRC_A53PLL	5
#define DIV1		1	/* 2 * div - 1 */
#define L_998		52	/* 19.2 MHz * 52 */

static int set_mux(uint32_t src, uint32_t div)
{
	wr32(CFG_RCGR, (rd32(CFG_RCGR) & ~0x71fU) | src << 8 | div);
	wr32(CMD_RCGR, rd32(CMD_RCGR) | 1);
	for (int i = 0; i < 500; i++) {
		if (!(rd32(CMD_RCGR) & 1))
			return 0;
		delay_us(1);
	}
	return -1;
}

static int start_pll(void)
{
	wr32(PLL_MODE, rd32(PLL_MODE) & ~7U);
	wr32(PLL_L, L_998);
	wr32(PLL_M, 0);
	wr32(PLL_N, 1);
	wr32(PLL_MODE, rd32(PLL_MODE) | 2);	/* out of bypass */
	delay_us(10);
	wr32(PLL_MODE, rd32(PLL_MODE) | 4);	/* out of reset */
	for (int i = 0; i < 200; i++) {
		if (rd32(PLL_STATUS) & (1U << 16)) {
			wr32(PLL_MODE, rd32(PLL_MODE) | 1);	/* output on */
			return 0;
		}
		delay_us(1);
	}
	wr32(PLL_MODE, rd32(PLL_MODE) & ~7U);
	return -1;
}

/* con_hex2 prints hex: make its digits read as decimal. */
static uint32_t dec(uint32_t v)
{
	uint32_t r = 0;
	for (int sh = 0; v && sh < 32; sh += 4, v /= 10)
		r |= (v % 10) << sh;
	return r;
}

int cpuclk_max(void)
{
	uint32_t cfg = rd32(CFG_RCGR), src = cfg >> 8 & 7, before = measure_mhz();
	int rc = 0;

	con_hex2("CLK REG", "cmd=", rd32(CMD_RCGR), "cfg=", cfg);
	con_hex2("CLK PLL", "mode=", rd32(PLL_MODE), "L=", rd32(PLL_L));
	if (before >= 990)
		rc = 1;				/* already there */
	else if (rd32(CMD_RCGR) & 0x11)
		rc = -1;			/* a change is pending: leave it */
	else if (src == SRC_A53PLL && set_mux(SRC_GPLL0, DIV1))
		rc = -2;			/* cannot leave the PLL to retune it */
	else if (start_pll())
		rc = -3;
	else if (set_mux(SRC_A53PLL, DIV1))
		rc = -4;
	con_hex2("CPU MHZ", "was=", dec(before), "now=", dec(measure_mhz()));
	con_hex2("CLK", "rc=", (uint32_t)rc, "cfg=", rd32(CFG_RCGR));
	return rc;
}
