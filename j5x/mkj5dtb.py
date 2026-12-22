#!/usr/bin/env python3
"""Minimal FDT for booting the J5 2016 XNU shim from lk2nd's extlinux loader.
lk2nd fills /memory and /chosen, and starts cpu1-3 through /cpus + qcom,acc,
parking them in reserved-memory/spin-table (address fixed in SweetCPU.cpp)."""
import struct, sys
S = {}; strs = bytearray()
def sid(n):
    if n not in S:
        S[n] = len(strs); strs.extend(n.encode() + b'\0')
    return S[n]
pad = lambda b: b + b'\0' * (-len(b) % 4)
u = lambda *v: struct.pack('>%dI' % len(v), *v)
s = lambda *v: b''.join(x.encode() + b'\0' for x in v)
def node(name, props, kids=()):
    o = u(1) + pad(name.encode() + b'\0')
    for k, v in props:
        o += u(3, len(v), sid(k)) + pad(v)
    return o + b''.join(kids) + u(2)
cpus, socs = [], []
for i in range(4):
    acc, saw = 0x0b088000 + 0x10000 * i, 0x0b089000 + 0x10000 * i
    cpus.append(node('cpu@%d' % i, [('device_type', s('cpu')), ('compatible', s('arm,cortex-a53')),
        ('reg', u(i)), ('enable-method', s('psci')), ('clocks', u(1)), ('next-level-cache', u(2)),
        ('qcom,acc', u(0x10 + i)), ('qcom,saw', u(0x20 + i))]))
    for a, c, p in ((acc, 'qcom,msm8916-acc', 0x10 + i), (saw, 'qcom,msm8916-saw2-v3.0-cpu', 0x20 + i)):
        socs.append(node('power-manager@%x' % a, [('compatible', s(c)), ('reg', u(a, 0x1000)),
            ('status', s('reserved')), ('phandle', u(p))]))
cpus.append(node('l2-cache', [('compatible', s('cache')), ('cache-level', u(2)), ('phandle', u(2))]))
socs.append(node('mailbox@b011000', [('compatible', s('qcom,msm8916-apcs-kpss-global', 'syscon')),
    ('reg', u(0x0b011000, 0x1000)), ('#clock-cells', u(0)), ('phandle', u(1))]))
rsv = [node('%s@%x' % (n, a), [('reg', u(0, a, 0, z)), ('no-map', b'')]) for n, a, z in (
    ('spin-table', 0x8e580000, 0x1000), ('tz-apps', 0x85500000, 0xb00000), ('tz', 0x86000000, 0x300000))]
root = node('', [('#address-cells', u(2)), ('#size-cells', u(2)),
    ('model', s('Samsung Galaxy J5 (2016)')), ('compatible', s('samsung,j5x', 'qcom,msm8916')),
    ('interrupt-parent', u(1))], [
    node('chosen', []), node('memory@80000000', [('device_type', s('memory')), ('reg', u(0, 0x80000000, 0, 0))]),
    node('reserved-memory', [('#address-cells', u(2)), ('#size-cells', u(2)), ('ranges', b'')], rsv),
    node('cpus', [('#address-cells', u(1)), ('#size-cells', u(0))], cpus),
    node('soc', [('#address-cells', u(1)), ('#size-cells', u(1)), ('ranges', u(0, 0, 0xffffffff)),
                 ('compatible', s('simple-bus'))], socs)]) + u(9)
o_rsv = 40; o_st = o_rsv + 16; o_str = o_st + len(root)
hdr = u(0xd00dfeed, o_str + len(strs), o_st, o_str, o_rsv, 17, 16, 0, len(strs), len(root))
open(sys.argv[1], 'wb').write(hdr + b'\0' * 16 + root + strs)
