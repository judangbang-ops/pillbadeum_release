"""Repeatable synthetic demonstrations on a disposable Android emulator."""
import json, os, subprocess, time, traceback, xml.etree.ElementTree as ET
from pathlib import Path
from backup_restore_check import adb, sh, install, launch_app, become_root, tap, dump_ui, PKG
from explore import tap_exact, tap_scrolled, type_item_name, exact
from screens_check import seek, to_home
from release_check import seek_node
from screens2_check import pick_platform_time
from card_export_check import seed_card_fixtures, SHORT, open_export, foreground_activity

out=Path(os.environ['DEMO_OUT']); out.mkdir(exist_ok=True,parents=True); results=[]
def reset():
    sh('input keyevent KEYCODE_HOME',check=False)
    sh('am force-stop com.google.android.gm',check=False)
    sh(f'am force-stop {PKG}',check=False)
    launch_app(); time.sleep(1)
def card():
    to_home(); tap_exact('건강 카드'); tap(seek(lambda n:n.desc==f'{SHORT}의 건강 카드','가상 카드'))
    assert exact('보여 주기') is not None
def form(): to_home(); tap_scrolled('항목 추가')
def ready_edit(): card(); tap(seek(lambda n:'가상 질환' in n.desc or '가상 질환' in n.text,'질환')); assert exact('저장')
def visible(text):
    if not exact(text,timeout=8): raise RuntimeError(f'{text} 화면을 찾지 못함')
def show(): tap_exact('보여 주기'); visible('사용자가 적은 내용이며 의료기관의 기록이 아니에요. 적지 않은 종류는 보이지 않아요(없다는 뜻이 아니에요)')
def open_card(): tap_exact('건강 카드'); tap(seek(lambda n:n.desc==f'{SHORT}의 건강 카드','가상 카드')); visible('보여 주기')
def edit_save():
    boxes=[n for n in dump_ui() if n.cls.endswith('EditText')]
    if not boxes: raise RuntimeError('입력칸 없음')
    tap(boxes[0]); sh('input keyevent KEYCODE_MOVE_END'); sh('input text demo'); sh('input keyevent KEYCODE_BACK'); tap_exact('저장'); time.sleep(1)
    tap(seek(lambda n:'가상 질환demo' in n.desc or '가상 질환demo' in n.text,'저장된 질환')); visible('저장')
def emergency(): tap_exact('응급 대비 문장'); visible('모두 복사'); tap_exact('모두 복사'); visible('이제 긴급 정보에 붙여 넣어 주세요.')
def copy_line():
    tap(seek_node(lambda n:n.desc.endswith(' 복사') and n.desc!='모두 복사','칸별 복사',tries=10)); visible('이제 긴급 정보에 붙여 넣어 주세요.')
    sh('input keyevent KEYCODE_BACK'); tap(seek(lambda n:'가상 질환' in n.desc or '가상 질환' in n.text,'질환'))
    boxes=[n for n in dump_ui() if n.cls.endswith('EditText')]
    if not boxes: raise RuntimeError('붙여 넣을 입력칸 없음')
    tap(boxes[-1]); sh('input keyevent KEYCODE_PASTE'); time.sleep(2)
    if not any('가상 원인' in n.text for n in dump_ui()): raise RuntimeError('붙여 넣은 복사 내용 미확인')

def share():
    tap_exact('보내기')
    for _ in range(30):
        if 'ChooserActivity' in foreground_activity(): time.sleep(2); return
        time.sleep(.5)
    raise RuntimeError('공유 시트 미확인')
def choose_png(): tap_exact('사진(PNG)'); visible('보내기')
def feedback_prepare():
    sh('pm disable-user --user 0 com.google.android.gm',check=False); to_home(); tap_exact('설정')
def feedback():
    tap(seek_node(lambda n:n.text.startswith('의견 보내기') or n.desc.startswith('의견 보내기'),'의견 보내기'))
    visible('메일 앱을 열 수 없어요. 이 주소로 보내 주세요')

def med():
    type_item_name('DemoPills'); sh('input keyevent KEYCODE_BACK'); tap_scrolled('매일'); tap_scrolled('아침')
    tap_scrolled('약 더하기'); sh('input text DemoA'); sh('input keyevent KEYCODE_BACK')
    tap_scrolled('약 더하기'); sh('input text DemoB'); sh('input keyevent KEYCODE_BACK')
    tap_exact('저장'); time.sleep(2)
    if not any('DemoPills' in n.text or 'DemoPills' in n.desc for n in dump_ui()): raise RuntimeError('두 약을 넣은 항목 저장 미확인')

def limit():
    type_item_name('abcdefghijklmnopqrstuvwxyz1234567890')
    if not any('30자' in n.text or '30자' in n.desc for n in dump_ui()): raise RuntimeError('제한 안내 미확인')
def alarm_prepare():
    form(); type_item_name('DemoAlarm'); sh('input keyevent KEYCODE_BACK')
def alarm():
    tap(seek_node(lambda n:n.desc=='알림 받기','알림 받기'))
    tap(seek_node(lambda n:n.desc.startswith('첫 알림 시각, '),'첫 알림 시각')); time.sleep(1)
    pick_platform_time(9,0); tap_exact('저장'); time.sleep(2)
    if exact('확인',timeout=2): tap_exact('확인')
    if not any('DemoAlarm' in n.text or 'DemoAlarm' in n.desc for n in dump_ui()): raise RuntimeError('알람 항목 저장 미확인')

def people():
    tap(seek_node(lambda n:n.desc.startswith('대상자 관리') or n.text.startswith('대상자 관리'),'대상자 관리')); tap(seek(lambda n:n.desc.startswith(SHORT+','),'가상 사람')); tap_exact(f'{SHORT}의 건강 카드'); visible('보여 주기')
def privacy():
    sh('input keyevent KEYCODE_HOME'); time.sleep(1); sh('input keyevent KEYCODE_APP_SWITCH'); time.sleep(2)
    items=dump_ui(); texts=' '.join(n.text+' '+n.desc for n in items)
    if '가상 질환' in texts or '가상 원인' in texts: raise RuntimeError('최근 앱에서 가상 카드 내용 보임')
def judge_prep():
    sh(f'am start -n {PKG}/.MainActivity --ez demo_delay true'); time.sleep(1)
    tap(seek(lambda n:n.desc=='가상 항목 판정 고치기','판정 고치기')); visible('지금 먹었어')
def judge():
    tap_exact('지금 먹었어'); time.sleep(2)
    dump_ui(); root=ET.fromstring(sh('cat /data/local/tmp/ui.xml')); disabled=[n for n in root.iter('node') if n.get('text')=='지금 먹었어' and n.get('enabled')=='false']
    if not disabled: raise RuntimeError('저장 중 비활성 버튼을 덤프에서 확인하지 못함')
    time.sleep(12)
def record(name,title,description,prepare,action):
    remote=f'/sdcard/{name}.mp4'; ok=False; detail=''
    try:
        reset(); prepare(); time.sleep(2)
        proc=subprocess.Popen(['adb','shell','screenrecord','--size','720x1560','--bit-rate','1800000','--time-limit','40',remote]); time.sleep(1)
        start=time.monotonic()
        try:
            action(); ok=True; detail='대본 동작 완료'
        except Exception as e: detail=f'{type(e).__name__}: {e}'; traceback.print_exc()
        time.sleep(max(2,14-(time.monotonic()-start)))
        sh('pkill -INT screenrecord',check=False)
        try: proc.wait(timeout=20)
        except subprocess.TimeoutExpired: proc.kill(); proc.wait()
        subprocess.run(['adb','pull',remote,str(out/f'{name}.mp4')],check=False)
        sh(f'rm -f {remote}',check=False)
    except Exception as e: detail=f'시작 화면 준비 실패: {type(e).__name__}: {e}'; traceback.print_exc()
    results.append(dict(file=f'{name}.mp4',title=title,expected=description,ok=ok,detail=detail))
    (out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))

become_root(); install(Path(os.environ['APK'])); launch_app(); seed_card_fixtures()
scenes=[
 ('01-card','건강 카드 열기','가상 사람의 건강 카드를 열어요',lambda:to_home(),open_card),
 ('02-edit','건강 카드 칸 입력','질환을 적고 저장한 뒤 다시 열어요',ready_edit,edit_save),
 ('03-show','건강 카드 보여 주기','보여 주기를 눌러 내용을 확인해요',card,show),
 ('04-emergency','응급 대비 문장','응급 문장을 열고 모두 복사해요',card,emergency),
 ('05-pdf','PDF 내보내기','PDF 미리보기에서 공유 창을 열어요',lambda:open_export(SHORT),share),
 ('06-png','PNG 내보내기','사진 PNG를 눌러 미리보기를 바꿔요',lambda:open_export(SHORT),choose_png),
 ('07-feedback','의견 보내기','설정에서 의견 보내기를 눌러요',feedback_prepare,feedback),
 ('08-medication','복용 항목에 약 추가','약 두 줄을 적고 항목을 저장해요',form,med),
 ('09-name-limit','항목 이름 30자 제한','긴 이름을 입력해 제한 안내를 확인해요',form,limit),
 ('10-alarm','첫 알람 시각','알림 시각을 바꾸고 항목을 저장해요',alarm_prepare,alarm),
 ('11-copy-line','응급 문장 칸별 복사','한 칸을 복사해 입력칸에 붙여요',lambda:(card(),tap_exact('응급 대비 문장')),copy_line),
 ('12-people','사람 관리에서 카드 열기','대상자 관리에서 건강 카드를 열어요',lambda:(to_home(),tap_exact('설정')),people),
 ('13-privacy','최근 앱 개인정보 보호','최근 앱 화면에서 카드가 가려져요',card,privacy),
 ('14-saving','판정 저장 중 버튼 잠금','시험용 지연 중 버튼이 비활성화돼요',judge_prep,judge),
]
selection={s.strip() for s in os.environ.get('DEMO_ONLY','').split(',') if s.strip()}
for scene in scenes:
    if not selection or scene[0][:2] in selection: record(*scene)
