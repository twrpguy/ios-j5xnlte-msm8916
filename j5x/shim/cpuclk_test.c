/* Model of the mux and PLL: the CPU must never run from a stopped clock. */
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
static uint32_t cmd, cfg, active, mode, L, M = 0, N = 1, lockable = 1, stuck;
static uint32_t rate(uint32_t c)
{
	uint32_t s = c >> 8 & 7, d = (c & 31) + 1, p = s == 4 ? 800 : s == 5 ? ((mode & 7) == 7 ? L * 192 / 10 : 0) : s == 0 ? 19 : 0;
	return d < 2 ? p : p * 2 / d;
}
static uint32_t rd32(uintptr_t a)
{
	switch (a & 0xfffff) {
	case 0x11050: return cmd; case 0x11054: return cfg;
	case 0x16000: return mode; case 0x16004: return L; case 0x16008: return M; case 0x1600c: return N;
	case 0x1601c: return ((mode & 6) == 6 && lockable) ? 1U << 16 : 0;
	}
	assert(0);
}
static void wr32(uintptr_t a, uint32_t v)
{
	switch (a & 0xfffff) {
	case 0x11050: cmd = v; if ((v & 1) && !stuck) { assert(rate(cfg)); active = cfg; cmd &= ~1U; } break;
	case 0x11054: cfg = v; break;
	case 0x16000: mode = v; break;
	case 0x16004: assert(!(mode & 1)); L = v; break;
	case 0x16008: M = v; break; case 0x1600c: N = v; break;
	default: assert(0);
	}
	assert(rate(active));
	assert(rate(active) <= 998);
}
static void delay_us(unsigned us) { (void)us; }
static uint32_t measure_mhz(void) { return rate(active); }
#define CPUCLK_HOST_TEST
#include "cpuclk.c"
void con_hex2(const char *l, const char *a, uint32_t va, const char *b, uint32_t vb) { (void)l; (void)a; (void)va; (void)b; (void)vb; }
static int run(uint32_t c, uint32_t m, uint32_t l) { cmd = 0; cfg = active = c; mode = m; L = l; return cpuclk_max(); }
int main(void)
{
	assert(run(0x401, 0, 0) == 0 && rate(active) == 998);	/* 800 MHz */
	assert(run(0x403, 0, 0) == 0 && rate(active) == 998);	/* 400 MHz */
	assert(run(0x000, 0, 0) == 0 && rate(active) == 998);	/* 19.2 MHz */
	assert(run(0x501, 7, 40) == 0 && rate(active) == 998);	/* slower PLL */
	assert(run(0x501, 7, 52) == 1 && rate(active) == 998);	/* already */
	lockable = 0;
	assert(run(0x401, 0, 0) == -3 && rate(active) == 800);
	lockable = 1; stuck = 1;
	assert(run(0x401, 0, 0) == -4 && rate(active) == 800);
	printf("cpuclk_test PASSED\n");
	return 0;
}
