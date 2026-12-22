/*
 * Point the display pipe the bootloader left running at FB_BASE, 720x1280,
 * 24-bit, stride 2160. That is the exact state the Redmi 2 bootloader leaves
 * behind and the kernel expects, so XNU's framebuffer code needs no change.
 * Registers: lk2nd platform/msm8916 iomap.h, mdp5.h and cont-splash/pipe.c.
 */
#include "console.h"
#include "display.h"

#define MDP_VIG0	0x01a05000UL
#define MDP_RGB0	0x01a15000UL
#define MDP_DMA0	0x01a25000UL
#define MDP_CTL0_FLUSH	(0x01a02000UL + 0x18)

#define SRC_SIZE	0x00
#define SRC0_ADDR	0x14
#define SRC_YSTRIDE	0x24
#define SRC_FORMAT	0x30
#define SRC_UNPACK	0x34

/* SRC_BPP=3, 8-bit components, UNPACK_TIGHT, 3 components */
#define FMT_RGB888	((2U << 9) | (3U << 4) | (3U << 2) | 3U | (1U << 17) | (2U << 12))
#define UNPACK_RGB888	((2U << 16) | (0U << 8) | 1U)

static inline uint32_t rd(uintptr_t a) { return *(volatile uint32_t *)a; }
static inline void wr(uintptr_t a, uint32_t v) { *(volatile uint32_t *)a = v; }

int display_takeover(struct disp_state *s)
{
	static const uint32_t flush_bit[3] = { 1U << 0, 1U << 3, 1U << 11 };
	uintptr_t base = 0;
	int which = 0;

	for (int i = 0; i < 3; i++) {
		uintptr_t b = i == 0 ? MDP_VIG0 : i == 1 ? MDP_RGB0 : MDP_DMA0;
		if (rd(b + SRC0_ADDR)) {
			base = b;
			which = i;
			break;
		}
	}
	s->pipe = (uint32_t)base;
	s->addr = s->stride = s->format = s->unpack = s->size = 0;
	if (!base)
		return -1;
	s->addr = rd(base + SRC0_ADDR);
	s->stride = rd(base + SRC_YSTRIDE);
	s->format = rd(base + SRC_FORMAT);
	s->unpack = rd(base + SRC_UNPACK);
	s->size = rd(base + SRC_SIZE);
	if (s->size != ((uint32_t)FB_H << 16 | FB_W))
		return -2;

	wr(base + SRC_FORMAT, FMT_RGB888);
	wr(base + SRC_UNPACK, UNPACK_RGB888);
	wr(base + SRC_YSTRIDE, FB_STRIDE);
	wr(base + SRC0_ADDR, FB_BASE);
	__asm__ volatile("dsb sy" ::: "memory");
	wr(MDP_CTL0_FLUSH, flush_bit[which]);
	__asm__ volatile("dsb sy" ::: "memory");
	return which == 1 ? 0 : 1;	/* 1: works, but the kernel only reads RGB0 */
}
