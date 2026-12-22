import plistlib,struct,re,hashlib,glob,os,sys
W='/home/claude/ios/root/Library/Wallpaper/Collections/iOS_16~iphone.wallpaperCollection/Wallpapers/7400.WWDC_2022-375w-812h@3x~iphone.wallpaper/'
C=W+'7400.WWDC_2022_%s-375w-812h@3x~iphone.ca/'
out={}
# metadata: same content, screen class "any", binary plist padded before its offset table
p=W+'Wallpaper.plist'; old=open(p,'rb').read(); m=plistlib.loads(old); m['logicalScreenClass']='any'
b=plistlib.dumps(m,fmt=plistlib.FMT_BINARY); osz,rsz,no,top,ot=struct.unpack('>6xBBQQQ',b[-32:]); pad=len(old)-len(b); assert pad>=0
if ot+pad>255*0+0xffff: raise SystemExit
b=b[:ot]+b'\0'*pad+b[ot:-32]+struct.pack('>6xBBQQQ',osz,rsz,no,top,ot+pad)
assert len(b)==len(old) and plistlib.loads(b)==m; out[p]=b
ST='<states>'+''.join(f'<LKState name="{s}"><elements/></LKState>' for s in('Locked','Unlock','Sleep'))+'</states>'
def caml(name,inner):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n\n<caml xmlns="http://www.apple.com/CoreAnimation/1.0">\n  <CALayer allowsEdgeAntialiasing="0" allowsGroupOpacity="0" bounds="0 0 360 640" contentsFormat="RGBA8" geometryFlipped="1" hidden="0" name="Root Layer" position="180 320">\n    <sublayers>\n'
     f'      <CALayer id="{name}" anchorPoint="0 0" bounds="0 0 360 640" contentsFormat="RGBA8" geometryFlipped="0" hidden="0" name="{name}" position="0 0">{inner}</CALayer>\n    </sublayers>\n    <scriptComponents/>\n    {ST}\n    <stateTransitions/>\n  </CALayer>\n</caml>\n')
pic='<sublayers><CALayer bounds="0 0 360 640" contentsFormat="RGBA8" hidden="0" name="Head.HEIC" opaque="1" position="180 320"><contents type="CGImage" src="assets/Head.HEIC"/></CALayer></sublayers>'
for n,i in(('Background',pic),('Floating',''),('Foreground','')):
    p=C%n+'main.caml'; old=open(p,'rb').read(); t=caml(n,i).encode(); assert len(t)<=len(old); t+=b' '*(len(old)-len(t)-1)+b'\n'; out[p]=t
    import xml.dom.minidom; xml.dom.minidom.parseString(t)
p=C%'Background'+'assets/Head.HEIC'; old=open(p,'rb').read(); g=open(sys.argv[1],'rb').read(); assert len(g)<=len(old),(len(g),len(old)); out[p]=g+b'\0'*(len(old)-len(g))
