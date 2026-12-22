import sys,mmap,hashlib,os,zipfile,tarfile,io,json,time
sys.argv=['b','d_bil.png']; exec(open('build.py').read())
f=open('/home/claude/j5x/wp/test.img','rb'); M=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ); recs=[]
for p,new in out.items():
    old=open(p,'rb').read(); n=(len(old)+4095)//4096; key=old[:4096]; hits=[]; o=334000000
    while True:
        o=M.find(key,o,345000000)
        if o<0: break
        if o%4096==0: hits.append(o)
        o+=1
    good=[h for h in hits if M[h:h+len(old)]==old]
    print(os.path.basename(p),len(old),n,hits,good)
    if len(good)>1: good=[h for h in good if 0<h-recs[1][0]*4096<200000]   # same folder as the background caml
    assert len(good)==1; h=good[0]; blk=M[h:h+n*4096]; assert not any(blk[len(old):]),'slack'
    nb=new+blk[len(old):]; assert len(nb)==n*4096
    recs.append((h//4096,n,hashlib.md5(blk).hexdigest(),hashlib.md5(nb).hexdigest(),nb))
json.dump([r[:4] for r in recs],open('recs.json','w'))
sh=open('update-binary.in').read().replace('@W0@',recs[0][3]).replace('@RECS@','\n'.join(f'{i} {r[0]} {r[1]} {r[2]} {r[3]}' for i,r in enumerate(recs)))
z=zipfile.ZipFile('/home/claude/j5x/rel/hackios-j5x-wallpaper2.zip','w',zipfile.ZIP_DEFLATED)
for a,b in(('META-INF/com/google/android/update-binary',sh),('META-INF/com/google/android/updater-script','# see update-binary\n')):
    i=zipfile.ZipInfo(a,(2026,12,22,21,20,0)); i.external_attr=0o755<<16; z.writestr(i,b,zipfile.ZIP_DEFLATED)
for i,r in enumerate(recs): z.writestr(f'w{i}',r[4])
import subprocess
H=0xcbf29ce484222325; body=b''
for b0,n,_,_,nb in recs:
    body+=struct.pack('<QQ',b0*4096,len(nb))+nb
    for (v,) in struct.iter_unpack('<Q',nb): H=((H^v)*0x100000001b3)&(2**64-1); H^=H>>29
raw=b'J5IOS01\0'+struct.pack('<Q',sum(len(r[4]) for r in recs))+body+struct.pack('<QQ',2**64-1,H)
z.writestr('wall.zst',subprocess.run(['zstd','-19','-q','-c'],input=raw,stdout=subprocess.PIPE,check=True).stdout,zipfile.ZIP_STORED)
z.write('/home/claude/j5x/flash/j5flash.arm','j5flash')
z.close(); print(os.path.getsize(z.filename))
