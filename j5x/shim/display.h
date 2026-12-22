#pragma once
#include <stdint.h>
struct disp_state {
	uint32_t pipe, addr, stride, format, unpack, size;
};
/* 0 = scanout now at FB_BASE, 24-bit; <0 = no active pipe / unexpected size */
int display_takeover(struct disp_state *s);
