import struct,subprocess,sys,os
IMG='/home/claude/ios/ios.img'; OUT='/home/claude/ios/parts'; N=int(sys.argv[1]); LVL=sys.argv[2]
os.makedirs(OUT,exist_ok=True)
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
total=sum(e-s for s,e in runs); print('runs',len(runs),'MiB',total>>8)
# cut where the estimated compressed size is even (MiB per 1075 MiB, from the 8-part run)
dens=[373,345,300,516,584,484,541,432]; seg=1075*256; T_=sum(dens); cuts=[]; acc=0.0; blk=0
for q in range(0,total,256):
    acc+=dens[min(q//seg,7)]/1075
    if len(cuts)<N-1 and acc>=T_*(len(cuts)+1)/N: cuts.append(q+256)
cuts.append(total)
parts=[[] for _ in range(N)]; i=0; room=cuts[0]
for s,e in runs:
    while s<e:
        k=min(room,e-s); parts[i].append((s,s+k)); s+=k; room-=k
        if room==0 and i<N-1: i+=1; room=cuts[i]-cuts[i-1]
parts[-1].append((0,1))
pow_=0x100000001b3; 
import ctypes
lib=ctypes.CDLL('/tmp/mix.so'); lib.mix.restype=ctypes.c_uint64; lib.mix.argtypes=[ctypes.c_uint64,ctypes.c_char_p,ctypes.c_size_t]
for n,p in enumerate(parts,1):
    o=f'{OUT}/part{n}.zst'; t=sum(e-s for s,e in p)*BS
    z=subprocess.Popen(['zstd','-q','-f','-'+LVL,'--long=27','-T2','-o',o],stdin=subprocess.PIPE)
    z.stdin.write(b'J5IOS01\0'+struct.pack('<Q',t)); H=0xcbf29ce484222325
    for s,e in p:
        z.stdin.write(struct.pack('<QQ',s*BS,(e-s)*BS)); f.seek(s*BS); l=(e-s)*BS
        while l:
            d=f.read(min(l,4<<20)); H=lib.mix(H,d,len(d)); z.stdin.write(d); l-=len(d)
    z.stdin.write(struct.pack('<QQ',2**64-1,H)); z.stdin.close(); assert z.wait()==0
    print(n,t>>20,'MiB ->',os.path.getsize(o)>>20,'MiB',len(p),'records',flush=True)
