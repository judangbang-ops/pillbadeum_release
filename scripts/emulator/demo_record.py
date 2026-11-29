"""Disposable emulator demo; every value is synthetic. Results are recorded separately."""
import json, os, signal, subprocess, time, traceback
from pathlib import Path
from backup_restore_check import adb, sh, install, launch_app, become_root, tap
from explore import tap_exact, tap_scrolled, type_item_name
from backup_restore_check import dump_ui
from screens_check import seek, to_home
from release_check import seek_node
from card_export_check import seed_card_fixtures, SHORT, open_export

out=Path(os.environ['DEMO_OUT']); out.mkdir(exist_ok=True, parents=True)
results=[]
def card():
    to_home(); tap_exact('건강 카드'); tap(seek(lambda n: n.desc == f'{SHORT}의 건강 카드', '가상 카드'))
def record(name, title, expected, action):
    remote=f'/sdcard/{name}.mp4'
    proc=subprocess.Popen(['adb','shell','screenrecord','--size','720x1560','--bit-rate','1800000','--time-limit','40',remote])
    time.sleep(2); start=time.monotonic(); ok=True; detail='화면 이동 확인'
    try: action(); time.sleep(max(2, 13-(time.monotonic()-start)))
    except Exception as e: ok=False; detail=f'{type(e).__name__}: {e}'; traceback.print_exc(); time.sleep(2)
    sh("pkill -INT screenrecord", check=False)
    try: proc.wait(timeout=20)
    except subprocess.TimeoutExpired: proc.kill(); proc.wait()
    subprocess.run(['adb','pull',remote,str(out/f'{name}.mp4')],check=False)
    sh(f'rm -f {remote}',check=False)
    results.append(dict(file=f'{name}.mp4',title=title,expected=expected,ok=ok,detail=detail))
    (out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
def open_show(): card(); tap_exact('보여 주기')
def emergency(): card(); tap_exact('응급 대비 문장'); tap_exact('모두 복사')
def pdf(): open_export(SHORT)
def png(): open_export(SHORT); tap_exact('사진(PNG)')
def feedback(): to_home(); tap_exact('설정'); tap(seek(lambda n: n.text.startswith('의견 보내기') or n.desc.startswith('의견 보내기'),'의견 보내기'))
def edit(): card(); tap(seek(lambda n: '가상 질환' in n.desc or '가상 질환' in n.text,'질환'))
def item_form(): to_home(); tap_scrolled('항목 추가')
def medication(): item_form(); tap_scrolled('약 더하기')
def name_limit():
    item_form(); type_item_name('abcdefghijklmnopqrstuvwxyz1234567890')
    if not any('30자' in n.text or '30자' in n.desc for n in dump_ui()):
        raise RuntimeError('30자 제한 안내를 확인하지 못함')
def alarm():
    item_form(); tap(seek_node(lambda n: n.desc == '알림 받기', '알림 받기'))
    sh('input swipe 500 1300 500 400 500'); time.sleep(1)
    tap(seek(lambda n: n.desc.startswith('첫 알림 시각, '), '첫 알림 시각'))
def emergency_line():
    card(); tap_exact('응급 대비 문장'); tap(seek_node(lambda n: n.desc.endswith(' 복사') and n.desc != '모두 복사', '칸별 복사', tries=10))


become_root(); install(Path(os.environ['APK'])); launch_app(); seed_card_fixtures()
for args in [
 ('01-card','건강 카드 열기','건강 카드에서 가상 사람을 선택해요',card),
 ('02-edit','건강 카드 칸 입력','질환을 눌러 입력 화면을 열어요',edit),
 ('03-show','건강 카드 보여 주기','보여 주기를 눌러 한눈에 확인해요',open_show),
 ('04-emergency','응급 대비 문장','응급 대비 문장을 열고 복사해요',emergency),
 ('05-pdf','PDF 내보내기','내보내기에서 PDF 미리보기를 확인해요',pdf),
 ('06-png','PNG 내보내기','사진 PNG를 눌러 미리보기를 확인해요',png),
 ('07-feedback','의견 보내기','설정에서 의견 보내기를 눌러요',feedback),
 ('08-medication','복용 항목에 약 추가','항목 추가에서 약 더하기를 눌러요',medication),
 ('09-name-limit','항목 이름 30자 제한','긴 이름을 입력해 제한 안내를 확인해요',name_limit),
 ('10-alarm','첫 알람 시각','알림을 켜고 화면을 내려 시각을 눌러요',alarm),
 ('11-copy-line','응급 문장 칸별 복사','한 칸의 복사를 눌러요',emergency_line),
]: record(*args)
