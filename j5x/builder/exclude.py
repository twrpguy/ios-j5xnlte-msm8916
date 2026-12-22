# exclude.py OSROOT OUT: big or useless files (rsync patterns) so iOS fits the J5.
import os, sys
R = sys.argv[1]
x=['/usr/standalone/update','/System/Library/NanoTimeKit/FaceBundles/*','/System/Library/Assistant/FlowDelegatePlugins/*','/System/Library/Health/Assets/*','/System/Library/PrivateFrameworks/TextToSpeechMauiSupport.framework/TTSResources/*']
for a in 'Bridge Maps Books FindMy Music Freeform Podcasts Weather Fitness Home MobileMail News Measure Health AppleTV SequoiaTranslator Stocks Tips FaceTime Passbook MobileStore'.split():
    assert os.path.isdir(f'{R}/private/var/staged_system_apps/{a}.app'),a
    x.append(f'/private/var/staged_system_apps/{a}.app')
for a in 'SharingDeviceAssets VoiceServices_VoiceResources VoiceServices_CustomVoice VoiceTriggerAssets VoiceTriggerHSAssets SpeakerRecognitionAssets SpeechEndpointAssets'.split():
    x.append(f'/System/Library/PreinstalledAssetsV2/RequiredByOs/com_apple_MobileAsset_{a}')
L=R+'/System/Library/LinguisticData'
for d in os.listdir(L):
    if d.startswith('RequiredAssets_') and d not in ('RequiredAssets_en.bundle','RequiredAssets_ru.bundle','RequiredAssets_root.bundle'):
        s=sum(os.lstat(os.path.join(p,f)).st_size for p,_,fs in os.walk(f'{L}/{d}') for f in fs)
        if s>=5<<20: x.append(f'/System/Library/LinguisticData/{d}')
open(sys.argv[2],'w').write('\n'.join(x)+'\n'); print(len(x), 'items left out')
