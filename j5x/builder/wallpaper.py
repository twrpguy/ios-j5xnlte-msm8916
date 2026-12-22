# wallpaper.py OSROOT OUT: the stock iOS 16 wallpaper as one 720x1280 picture that
# WallpaperKit accepts on this 360x640 pt screen. OUT is copied over the root.
import glob, io, os, plistlib, sys
import xml.dom.minidom
REL = 'Library/Wallpaper/Collections/iOS_16~iphone.wallpaperCollection/Wallpapers/7400.WWDC_2022-375w-812h@3x~iphone.wallpaper/'
SRC, DST = sys.argv[1] + '/' + REL, sys.argv[2] + '/' + REL
CA = '7400.WWDC_2022_%s-375w-812h@3x~iphone.ca/'
from pillow_heif import register_heif_opener; register_heif_opener()
from PIL import Image, ImageChops
import numpy as np
A={f.split('/')[-1]:Image.open(f).convert('RGBA') for f in glob.glob(glob.escape(SRC) + '*.ca/assets/*')}
S=0.961538*0.96*2      # overall scale * fit width * 2 px/pt
W,H=720,1280
def put(c,name,cx,cy,w,h,k=1,img=None):
    # centre in the 390x844 space
    im=(img or A[name]).resize((round(w*S*k),round(h*S*k)),Image.LANCZOS)
    l=Image.new('RGBA',(W,H)); x=W/2+(cx-195)*S; y=H/2+(cy-422)*S
    l.paste(im,(round(x-im.width/2),round(y-im.height/2))); return Image.alpha_composite(c,l)
cols=np.array([[.00479,.4334,.7858],[.06029,.5409,.7977],[.09558,.2828,.6444]])
ys=((np.arange(H)+.5-H/2)/S+422-(422-487.5))/975
t=np.where(ys<.22,ys/.22,(ys-.22)/.78)
def bez(x,a,b,c,d):
    u=np.linspace(0,1,2001); X=3*(1-u)**2*u*a+3*(1-u)*u*u*c+u**3; Y=3*(1-u)**2*u*b+3*(1-u)*u*u*d+u**3; return np.interp(x,X,Y)
e=np.where(ys<.22,bez(t,0,0,.58,1),bez(t,.42,0,.58,1))[:,None]
g=np.where((ys<.22)[:,None],cols[0]+(cols[1]-cols[0])*e,cols[1]+(cols[2]-cols[1])*e)
c=Image.fromarray(np.repeat((np.clip(g,0,1)*255+.5).astype('uint8')[:,None,:],W,1)).convert('RGBA')
c=put(c,'Leg.HEIC',195-260+260,682.83-227.67+227.17,520,455.33)
h=A['Head.HEIC']; m=A['Head Mask.HEIC'].resize(h.size,Image.LANCZOS); h=h.copy(); h.putalpha(m.getchannel('A'))
c=put(c,None,195-260+303,191-260+227.5+12,433.33,455.33,img=h)
c=put(c,'Body.HEIC',195-260+270,518-390+401.5+12,498.67,715.33)
c=put(c,'Arm.HEIC',195-260+260,365-281.5+259.5+12,520,520.33)
ST='<states>'+''.join(f'<LKState name="{s}"><elements/></LKState>' for s in('Locked','Unlock','Sleep'))+'</states>'
def caml(name,inner):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n\n<caml xmlns="http://www.apple.com/CoreAnimation/1.0">\n  <CALayer allowsEdgeAntialiasing="0" allowsGroupOpacity="0" bounds="0 0 360 640" contentsFormat="RGBA8" geometryFlipped="1" hidden="0" name="Root Layer" position="180 320">\n    <sublayers>\n'
     f'      <CALayer id="{name}" anchorPoint="0 0" bounds="0 0 360 640" contentsFormat="RGBA8" geometryFlipped="0" hidden="0" name="{name}" position="0 0">{inner}</CALayer>\n    </sublayers>\n    <scriptComponents/>\n    {ST}\n    <stateTransitions/>\n  </CALayer>\n</caml>\n')
pic='<sublayers><CALayer bounds="0 0 360 640" contentsFormat="RGBA8" hidden="0" name="Head.HEIC" opaque="1" position="180 320"><contents type="CGImage" src="assets/Head.HEIC"/></CALayer></sublayers>'
def put_file(rel, data):
    os.makedirs(os.path.dirname(DST + rel), exist_ok=True)
    open(DST + rel, 'wb').write(data)
m = plistlib.load(open(SRC + 'Wallpaper.plist', 'rb'))
m['logicalScreenClass'] = 'any'      # there is no wallpaper for 360w-640h@2x
put_file('Wallpaper.plist', plistlib.dumps(m, fmt=plistlib.FMT_BINARY))
for n, i in (('Background', pic), ('Floating', ''), ('Foreground', '')):
    xml.dom.minidom.parseString(caml(n, i))
    put_file(CA % n + 'main.caml', caml(n, i).encode())
b = io.BytesIO(); c.convert('RGB').save(b, 'PNG'); put_file(CA % 'Background' + 'assets/Head.HEIC', b.getvalue())
print('wallpaper ok')
