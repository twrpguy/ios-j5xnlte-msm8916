# pack.py IMAGE OUTDIR INSTALLERDIR: cut the used blocks into 11 TWRP zips.
import ctypes,os,struct,subprocess,sys,tempfile,threading,zipfile
IMG,OUT,INST=sys.argv[1:4]; N=11; LVL=os.environ.get('ZSTD_LEVEL','12')
f=open(IMG,'rb'); f.seek(1024); h=f.read(512); BS=4096; tot=struct.unpack('>I',h[44:48])[0]; assert tot*BS==12138295296
size=struct.unpack('>Q',h[112:120])[0]; ext=struct.unpack('>16I',h[128:192]); bm=b''
for i in range(8):
    if ext[2*i+1]: f.seek(ext[2*i]*BS); bm+=f.read(ext[2*i+1]*BS)
bm=bm[:(tot+7)//8]; used=lambda b: bm[b>>3]>>(7-(b&7))&1
runs=[];b=0
while b<tot:
    if b%8==0 and bm[b>>3]==0: b+=8; continue
    if not used(b): b+=1; continue
    s=b
    while b<tot and used(b):
        if b%8==0 and bm[b>>3]==255 and b+8<=tot: b+=8
        else: b+=1
    if runs and s-runs[-1][1]<=256: runs[-1][1]=b
    else: runs.append([s,b])
assert runs[0][0]==0 and runs[-1][1]==tot, (runs[0],runs[-1],tot)
runs[0][0]=1                    # block 0 (volume header) goes last, so a half-done install never mounts
total=sum(e-s for s,e in runs); print('used',total>>8,'MiB',flush=True)
# cut where a quick trial compression says the zips will be about the same size
def trial(rs):
    z=subprocess.Popen(['zstd','-q','-1','-c'],stdin=subprocess.PIPE,stdout=subprocess.PIPE); got=[0]
    def rd():
        while True:
            d=z.stdout.read(1<<20)
            if not d: return
            got[0]+=len(d)
    t=threading.Thread(target=rd); t.start()
    for s,e in rs:
        f.seek(s*BS); l=(e-s)*BS
        while l: d=f.read(min(l,4<<20)); z.stdin.write(d); l-=len(d)
    z.stdin.close(); t.join(); z.wait(); return got[0]
CH=16384; est=[]; cur=[]; q=0
for s,e in runs:
    while s<e:
        k=min(CH-q,e-s); cur.append((s,s+k)); s+=k; q+=k
        if q==CH: est.append((q,trial(cur))); cur=[]; q=0
if cur: est.append((q,trial(cur)))
T_=sum(x for _,x in est); cuts=[]; acc=0.0; blk=0
for c,x in est:
    for o in range(0,c,256):
        k=min(256,c-o); acc+=x*k/c; blk+=k
        if len(cuts)<N-1 and acc>=T_*(len(cuts)+1)/N: cuts.append(blk)
cuts.append(total)
parts=[[] for _ in range(N)]; i=0; room=cuts[0]
for s,e in runs:
    while s<e:
        k=min(room,e-s); parts[i].append((s,s+k)); s+=k; room-=k
        if room==0 and i<N-1: i+=1; room=cuts[i]-cuts[i-1]
parts[-1].append((0,1))
tmp=tempfile.mkdtemp(dir=OUT+'/work')
open(tmp+'/mix.c','w').write('''#include <stdint.h>
#include <string.h>
uint64_t mix(uint64_t h, const uint8_t *p, size_t n)
{ for (size_t i = 0; i + 8 <= n; i += 8) { uint64_t v; memcpy(&v, p + i, 8); h = (h ^ v) * 0x100000001b3ull; h ^= h >> 29; } return h; }
''')
subprocess.check_call(['cc','-O2','-shared','-fPIC','-o',tmp+'/mix.so',tmp+'/mix.c'])
lib=ctypes.CDLL(tmp+'/mix.so'); lib.mix.restype=ctypes.c_uint64; lib.mix.argtypes=[ctypes.c_uint64,ctypes.c_char_p,ctypes.c_size_t]
for n,p in enumerate(parts,1):
    o=tmp+'/part.zst'; t=sum(e-s for s,e in p)*BS
    z=subprocess.Popen(['zstd','-q','-f','-'+LVL,'--long=27','-T0','-o',o],stdin=subprocess.PIPE)
    z.stdin.write(b'J5IOS01\0'+struct.pack('<Q',t)); H=0xcbf29ce484222325
    for s,e in p:
        z.stdin.write(struct.pack('<QQ',s*BS,(e-s)*BS)); f.seek(s*BS); l=(e-s)*BS
        while l:
            d=f.read(min(l,4<<20)); H=lib.mix(H,d,len(d)); z.stdin.write(d); l-=len(d)
    z.stdin.write(struct.pack('<QQ',2**64-1,H)); z.stdin.close(); assert z.wait()==0
    zp=f'{OUT}/hackios-j5x-ios-part{n:02d}of{N}.zip'; P='META-INF/com/google/android/'
    with zipfile.ZipFile(zp,'w',zipfile.ZIP_DEFLATED) as zf:
        for a,b,m in ((P+'update-binary',open(INST+'/part-binary.sh').read().replace('@N@',str(n)),0o755),(P+'updater-script','# see update-binary',0o644)):
            i=zipfile.ZipInfo(a,(2026,12,22,0,0,0)); i.external_attr=m<<16; zf.writestr(i,b,zipfile.ZIP_DEFLATED)
        zf.write(INST+'/j5flash.arm','j5flash'); zf.write(o,'part.zst',zipfile.ZIP_STORED)
    print(os.path.basename(zp),os.path.getsize(zp)>>20,'MiB',flush=True)
