/*
 * j5flash DEVICE STATUSFD  <  part stream (zstd)
 * Decompressed stream: "J5IOS01\0", then records { u64 off, u64 len, data },
 * then { ~0, u64 fnv1a-style hash of all data }. Writes each record, syncs,
 * drops the cache, reads everything back and compares the hash.
 */
#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>
#include "zstddeclib.c"

#define BUF (4u << 20)
#define MAXREC 65536
static ZSTD_DStream *ds;
static uint8_t *ibuf, *obuf, *io;
static ZSTD_inBuffer in;
static ZSTD_outBuffer out;
static size_t opos;
static struct { uint64_t off, len; } rec[MAXREC];
static int sfd = -1;

static void ui(const char *m)
{
	char b[300];
	int n = snprintf(b, sizeof b, "ui_print %s\nui_print\n", m);
	if (sfd >= 0) { if (write(sfd, b, n)) {} } else puts(m);
}
static void die(const char *m) { char b[256]; snprintf(b, sizeof b, "ERROR: %s (%s)", m, strerror(errno)); ui(b); exit(1); }
static void prog(double f) { char b[64]; int n = snprintf(b, sizeof b, "set_progress %.3f\n", f); if (sfd >= 0 && write(sfd, b, n)) {} }

/* read exactly n decompressed bytes; 0 at clean end, -1 on damage */
static int rd(void *p, size_t n)
{
	uint8_t *d = p;
	while (n) {
		if (opos < out.pos) {
			size_t k = out.pos - opos; if (k > n) k = n;
			memcpy(d, obuf + opos, k); opos += k; d += k; n -= k; continue;
		}
		if (in.pos == in.size) {
			ssize_t r = read(0, ibuf, BUF);
			if (r <= 0) return -1;
			in.src = ibuf; in.size = r; in.pos = 0;
		}
		out.dst = obuf; out.size = BUF; out.pos = 0; opos = 0;
		size_t z = ZSTD_decompressStream(ds, &out, &in);
		if (ZSTD_isError(z)) { errno = EIO; return -1; }
	}
	return 1;
}
static uint64_t mix(uint64_t h, const uint8_t *p, size_t n)
{
	for (size_t i = 0; i + 8 <= n; i += 8) { uint64_t v; memcpy(&v, p + i, 8); h = (h ^ v) * 0x100000001b3ull; h ^= h >> 29; }
	return h;
}
int main(int c, char **v)
{
	uint64_t h = 0xcbf29ce484222325ull, want, total, done = 0, h2;
	char m[8], msg[128]; unsigned n = 0;
	if (c < 3) return 2;
	sfd = atoi(v[2]);
	int fd = open(v[1], O_RDWR);
	if (fd < 0) die("cannot open the data partition");
	ibuf = malloc(BUF); obuf = malloc(BUF); io = aligned_alloc(4096, BUF);
	ds = ZSTD_createDStream();
	if (!ibuf || !obuf || !io || !ds) die("out of memory");
	ZSTD_DCtx_setParameter(ds, ZSTD_d_windowLogMax, 27);
	if (rd(m, 8) != 1 || memcmp(m, "J5IOS01", 8)) die("not a HackiOS part");
	if (rd(&total, 8) != 1) die("damaged part");
	for (;;) {
		uint64_t o, l;
		if (rd(&o, 8) != 1 || rd(&l, 8) != 1) die("part is cut off");
		if (o == ~0ull) { want = l; break; }
		if (n == MAXREC || (o | l) & 4095) die("damaged part");
		rec[n].off = o; rec[n++].len = l;
		while (l) {
			size_t k = l > BUF ? BUF : l;
			if (rd(io, k) != 1) die("part is cut off");
			h = mix(h, io, k);
			for (size_t w = 0; w < k;) { ssize_t r = pwrite(fd, io + w, k - w, o + w); if (r <= 0) die("write failed"); w += r; }
			o += k; l -= k; done += k;
			if (!(done & (BUF * 8 - 1))) prog(0.8 * done / total);
		}
	}
	if (h != want) { errno = EIO; die("part is damaged, copy it again"); }
	if (fsync(fd)) die("sync failed");
	ui("Written. Checking...");
	posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED);
	int k3 = open("/proc/sys/vm/drop_caches", O_WRONLY); if (k3 >= 0) { if (write(k3, "3\n", 2)) {} close(k3); }
	h2 = 0xcbf29ce484222325ull; done = 0;
	for (unsigned i = 0; i < n; i++)
		for (uint64_t o = rec[i].off, l = rec[i].len; l;) {
			size_t k = l > BUF ? BUF : l;
			for (size_t w = 0; w < k;) { ssize_t r = pread(fd, io + w, k - w, o + w); if (r <= 0) die("read back failed"); w += r; }
			h2 = mix(h2, io, k); o += k; l -= k; done += k;
			if (!(done & (BUF * 8 - 1))) prog(0.8 + 0.2 * done / total);
		}
	if (h2 != h) { errno = EIO; die("storage did not keep the data"); }
	prog(1.0);
	snprintf(msg, sizeof msg, "OK: %llu MiB written and verified", (unsigned long long)(total >> 20)); ui(msg);
	return 0;
}
