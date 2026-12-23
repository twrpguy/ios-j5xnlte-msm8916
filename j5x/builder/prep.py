import os,plistlib,sys
# prep.py ROOT BOOTHASH: files this port needs in the iOS root.
R=sys.argv[1]; V=R+'/private/var'; B='20H392'
def d(p,u,g,m):
    os.makedirs(p,exist_ok=True); os.chown(p,u,g); os.chmod(p,m)
def w(p,o,u=501,g=501,m=0o600):
    plistlib.dump(o,open(p,'wb'),fmt=plistlib.FMT_BINARY); os.chown(p,u,g); os.chmod(p,m)
h=sys.argv[2]; assert len(h)==96
q=R+'/private/preboot/'+h
for s in ('','/usr','/usr/standalone','/usr/standalone/firmware'): d(q+s,0,0,0o755)
# shared cache for dyld at ignition level 1, and cryptex files dyld will not search for
C=R+'/private/preboot/Cryptexes'; src=C+'/OS/System/Library/Caches/com.apple.dyld'; dst=R+'/System/Library/Caches/com.apple.dyld'
os.makedirs(dst,exist_ok=True); n=0
for f in os.listdir(src):
    if not os.path.lexists(dst+'/'+f): os.link(src+'/'+f,dst+'/'+f); n+=1
k=0
for c in ('OS','App'):
    base=C+'/'+c
    for p,ds,fs in os.walk(base):
        for f in fs+[x for x in ds if os.path.islink(p+'/'+x)]:
            s=p+'/'+f; r=os.path.relpath(s,base)
            if r.startswith('System/Library/Caches/com.apple.dyld/'): continue
            t=R+'/'+r
            if os.path.lexists(t): continue
            os.makedirs(os.path.dirname(t),exist_ok=True); k+=1
            if os.path.islink(s): os.symlink(os.readlink(s),t); os.lchown(t,0,0)
            else: os.link(s,t)
print('dyld links',n,'cryptex links',k)
db=V+'/db'
d(db+'/diagnostics',272,272,0o751); d(db+'/uuidtext',272,272,0o755); d(db+'/diagnostics/timesync',272,272,0o755)
for x in ('diagnostics','uuidtext','diagnostics/timesync'):
    p=f'{db}/{x}/.migrated'; open(p,'w').close(); os.chown(p,272,272); os.chmod(p,0o644)
d(V+'/keybags',0,0,0o700); p=V+'/keybags/systembag.kb'
open(p,'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict><key>KeyBagKeys</key><data>U1dFRVQ=</data></dict></plist>\n'); os.chown(p,0,0); os.chmod(p,0o600)
# LaunchServices scaffolding (launchservices-block.md 14.1-14.7)
for x,u in (('',0),('/Bundle',33),('/Shared',0),('/Shared/SystemGroup',0),('/Temp',0),('/Data',0),('/Data/System',0)): d(V+'/containers'+x,u,u,0o755)
d(V+'/containers/Bundle/Application',33,33,0o755); d(V+'/containers/Data/Application',501,501,0o755)
L=V+'/mobile/Library'
for x in ('MobileInstallation','FrontBoard','Caches','Caches/com.apple.LaunchServices','Caches/com.apple.springboard','Preferences','Preferences/ByHost'): d(L+'/'+x,501,501,0o700 if 'LaunchServices' in x else 0o755)
d(V+'/installd/Library',33,33,0o755); d(V+'/installd/Library/MobileInstallation',33,33,0o755)
# no first-boot data migration
U='2A9A3CB8-9A63-582D-B863-291B2BD1CC0F'; P=L+'/Preferences/'
w(P+'com.apple.migration.plist',{'LastSystemVersion':B,'DMUserDataDisposition':{'SyntheticDidUpgrade':False,'buildVersion':B}})
for u in (U,U.lower()): w(P+f'ByHost/com.apple.migration.{u}.plist',{'LastSystemVersion':B})
w(P+'com.apple.DataMigration.plist',{'LastSystemVersion':B})
w(P+'com.apple.springboard.plist',{'BKNoWatchdogs':True,'FBLaunchWatchdogExceptions':{'com.apple.purplebuddy':100.0},'MCForceShowCloudConfigurationUI':False,'SBAutoDimTime':-1,'SBAutoLockTime':-1})
# skip the setup assistant
w(P+'com.apple.purplebuddy.plist',{'SetupDone':True,'SetupFinishedAllSteps':True,'SetupVersion':11,'daemonizeNeedsToRun':False})
w(P+'com.apple.purplebuddy.notbackedup.plist',dict({f'ShouldRun{x}MiniBuddy':False for x in ('Diagnostics','HSA2','KeychainSync','Mesa','Payment','Standard')},SilentICDPUpgrade=False))
w(P+'com.apple.managedconfiguration.notbackedup.plist',{'LockdownActivationIndicatesCloudConfigurationAvailable':False})
p=P+'.GlobalPreferences.plist'; s=plistlib.load(open(p,'rb')) if os.path.exists(p) else {}
s.update(AppleLanguages=['en-US'],AppleLocale='en_US'); w(p,s)
def edit(p,f,fmt):
    o=plistlib.load(open(p,'rb')); st=os.stat(p); f(o); plistlib.dump(o,open(p,'wb'),fmt=fmt); os.chown(p,st.st_uid,st.st_gid); os.chmod(p,st.st_mode&0o7777)
# a crashing daemon must not panic the kernel; there is no modem for CommCenter
def daemons(o):
    D=o['LaunchDaemons']
    for j in D.values():
        if '_PanicOnCrash' in j: j['_PanicOnCrasX']=j.pop('_PanicOnCrash')
    # no Bluetooth driver: bluetoothd exits and is restarted every 10 s forever
    j=D['/System/Library/LaunchDaemons/com.apple.bluetoothd.plist']; del j['RunAtLoad']; j['Disabled']=True
    for x in ('CommCenter','CommCenter-noncellular'): del D[f'/System/Library/LaunchDaemons/com.apple.{x}.plist']
edit(R+'/System/Library/xpc/launchd.plist',daemons,plistlib.FMT_BINARY)
# no audio, camera or video hardware
for x in ('D22','D221','Default'): edit(R+f'/System/Library/Frameworks/MediaToolbox.framework/{x}/SubServerConfiguration.plist',lambda o:o.update(StartRecorderServer=False),plistlib.FMT_XML)
os.rename(R+'/Library/Audio/Plug-Ins/HAL',R+'/Library/Audio/Plug-Ins/HAL.disabled'); d(R+'/Library/Audio/Plug-Ins/HAL',0,0,0o755)
# ExtensionKit refuses unsigned caches otherwise
for x in ('','/Domain'): d(V+'/preferences/FeatureFlags'+x,0,0,0o755)
p=V+'/preferences/FeatureFlags/Domain/ExtensionKit.plist'; plistlib.dump({'enforce_xpc_cache_code_signing':{'Enabled':False}},open(p,'wb')); os.chown(p,0,0); os.chmod(p,0o644)
for x in ('sbin/launchd','System/Library/CoreServices/SystemVersion.plist','System/Library/Caches/com.apple.dyld/dyld_shared_cache_arm64','usr/lib/dyld','private/etc/passwd'): assert os.path.exists(R+'/'+x),x
print(open(R+'/System/Library/CoreServices/SystemVersion.plist').read().count('20H392'),'ok')
