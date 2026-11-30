#!/usr/bin/env python3
"""UI follow-up on a disposable emulator; screenshots and UI dumps use synthetic data."""
import json, os, subprocess, sys, tempfile, time, traceback
from pathlib import Path
from backup_restore_check import PKG, adb, sh, install, launch_app, become_root, tap, dump_ui
from explore import tap_exact, tap_scrolled, type_item_name, exact, tile
from screens_check import seek, to_home
from screens2_check import pick_platform_time
from release_check import seek_node
from feedback_check import build_fixture
from card_export_check import (seed_card_fixtures, SHORT, open_export, send_file, tap_share_target,
    files_save_button, FIXTURE)

out=Path(os.environ['QA_OUT']); out.mkdir(parents=True, exist_ok=True); results=[]
def shot(name):
    with (out/f'{name}.png').open('wb') as f: subprocess.run(['adb','exec-out','screencap','-p'],stdout=f,check=True)
    dump_ui(); (out/f'{name}.xml').write_text(sh('cat /data/local/tmp/ui.xml',check=False),encoding='utf-8')
def check(name, fn):
    try:
        fn(); result={'case':name,'result':'pass'}
    except Exception:
        result={'case':name,'result':'fail','error':traceback.format_exc()}
    try: shot(name+'-end')
    except Exception: result['screenshot_error']=traceback.format_exc()
    results.append(result); (out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
def form(): to_home(); tap_scrolled('항목 추가')
def png():
    with tempfile.TemporaryDirectory() as tmp:
        fixture=build_fixture(Path(tmp),'card_export_fixture',f'{FIXTURE}.SaveCardFile'); adb('install',str(fixture))
        open_export(SHORT); tap_exact('사진(PNG)'); shot('png-preview'); path=send_file('png'); shot('png-share-sheet')
        source=out/'generated.png'; adb('pull',path,str(source)); assert source.read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
        tap_share_target(); shot('png-receiver'); tap_exact('Save in Files'); tap(files_save_button(type('R',(),{'shot':lambda self,n:shot(n)})()))
        assert exact('PDF saved in Files',timeout=30), 'receiver save did not complete'
        names=sh('ls -1 /sdcard/Download',check=False).splitlines(); matches=[n for n in names if n.startswith(Path(path).stem)]; assert matches, names
        dest=out/'saved.png'; adb('pull','/sdcard/Download/'+matches[-1],str(dest)); assert dest.read_bytes()==source.read_bytes(); shot('png-saved')
def meds():
    form(); type_item_name('DemoPills'); sh('input keyevent KEYCODE_BACK'); tap_scrolled('매일'); tap_scrolled('아침')
    tap_scrolled('약 더하기'); sh('input text DemoA'); sh('input keyevent KEYCODE_BACK')
    tap_scrolled('약 더하기'); sh('input text DemoB'); sh('input keyevent KEYCODE_BACK'); shot('med-before-save')
    tap_scrolled('저장'); time.sleep(2); row=tile('DemoPills'); assert row; tap(row); time.sleep(2)
    for i in range(4):
        nodes=dump_ui(); texts=' '.join(n.text+' '+n.desc for n in nodes)
        if 'DemoA' in texts and 'DemoB' in texts: shot('med-reopened'); return
        sh('input swipe 500 1700 500 700 500'); time.sleep(1)
    raise RuntimeError('both medications not simultaneously visible after reopen')
def alarm():
    form(); type_item_name('DemoAlarm'); sh('input keyevent KEYCODE_BACK'); tap(seek_node(lambda n:n.desc=='알림 받기','알림'))
    tap(seek_node(lambda n:n.desc.startswith('첫 알림 시각, '),'첫 알림')); pick_platform_time(9,0); shot('alarm-before-save')
    tap_scrolled('저장'); time.sleep(2)
    if exact('확인',timeout=2): tap_exact('확인')
    row=tile('DemoAlarm'); assert row; tap(row); time.sleep(1)
    node=seek_node(lambda n:n.desc.startswith('첫 알림 시각, '),'저장한 시각')
    assert '9시' in node.desc, node.desc
    shot('alarm-reopened')
def rotation():
    form(); type_item_name('RotateTest'); sh('input keyevent KEYCODE_BACK'); shot('rotation-before')
    sh('settings put system accelerometer_rotation 0'); sh('settings put system user_rotation 1'); time.sleep(4); shot('rotation-landscape')
    assert any('RotateTest' in (n.text+n.desc) for n in dump_ui()), 'draft missing after rotation'
    sh('settings put system user_rotation 0'); time.sleep(4); assert any('RotateTest' in (n.text+n.desc) for n in dump_ui())
    shot('rotation-portrait')
def race():
    form(); type_item_name('BackRace'); sh('input keyevent KEYCODE_BACK'); tap_scrolled('저장'); sh('input keyevent KEYCODE_BACK'); time.sleep(3); shot('back-after-save')
    # Observe immediate navigation only; this does not establish an in-flight write.
    return
become_root(); install(Path(os.environ['APK'])); launch_app(); seed_card_fixtures()
for name,fn in [('png',png),('medications',meds),('alarm',alarm),('rotation',rotation),('back-race',race)]:
    try:
        sh(f'am force-stop {FIXTURE}',check=False); launch_app(); to_home()
    except Exception:
        results.append({'case':name,'result':'fail','error':traceback.format_exc()}); (out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8'); continue
    if name == 'back-race':
        try:
            fn(); results.append({'case':name,'result':'unconfirmed','reason':'in-flight timing was not established'})
        except Exception:
            results.append({'case':name,'result':'fail','error':traceback.format_exc()})
        (out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    else:
        check(name,fn)
results.extend([{'case':'judge-lock','result':'unconfirmed','reason':'no controlled delay in the released debug build'}, {'case':'afterWrite-timeout','result':'unconfirmed','reason':'cannot force an afterWrite stall without changing application code'}]); (out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
(out/'logcat.txt').write_text(subprocess.run(['adb','logcat','-d','-v','threadtime'],stdout=subprocess.PIPE,text=True).stdout,encoding='utf-8')

if any(result['result'] == 'fail' for result in results): sys.exit(1)
