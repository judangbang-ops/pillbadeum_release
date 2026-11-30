#!/usr/bin/env python3
"""RR-26 on a disposable API 34 emulator, with a debug-signed APK."""
import json, os, subprocess, time, traceback
from pathlib import Path
from backup_restore_check import (PKG, adb, sh, install, uninstall, launch_app, add_item_and_record,
    become_root, wait_boot, setup_transport, set_transport_params, wipe_backup, backup_now,
    backup_entries, only_db_files, package_result, read_state)

out = Path(os.environ['QA_OUT']); out.mkdir(parents=True, exist_ok=True)
apk = Path(os.environ['APK']); results = []
def save(name, value): (out / name).write_text(str(value), encoding='utf-8')
def command(*args): return subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout
try:
    save('environment.txt', command('adb', 'version') + command('adb', 'shell', 'getprop', 'ro.build.fingerprint'))
    wait_boot(); become_root(); setup_transport(); set_transport_params('is_encrypted=true')
    save('transport.txt', sh('bmgr list transports; bmgr list sets; settings get secure backup_local_transport_parameters', check=False))
    uninstall(); time.sleep(2); wipe_backup(); install(apk); launch_app(); add_item_and_record('RestoreTest')
    for number in range(1, 21):
        prefix = f'{number:02}'
        result = {'round': number, 'status': 'error'}
        try:
            adb('logcat', '-c'); backup = backup_now(); entries = backup_entries()
            save(f'{prefix}-bmgr-backup.txt', backup)
            save(f'{prefix}-backup-entries.txt', entries)
            if 'with result: Success' not in package_result(backup) or not only_db_files(entries):
                raise RuntimeError('backup or backup entries failed precondition')
            before = read_state()
            if not before.readable or before.active_records != 1:
                raise RuntimeError(f'expected one record before uninstall: {before}')
            uninstall(); time.sleep(2); save(f'{prefix}-install.txt', install(apk))
            after = read_state(); save(f'{prefix}-restore-state.txt', repr(after))
            result['status'] = 'pass' if after.exists and after.readable and after.active_records == 1 else 'restore_failed'
            launch_app(); final = read_state(); save(f'{prefix}-after-launch.txt', repr(final))
            if result['status'] == 'pass' and (not final.readable or final.active_records != 1): result['status'] = 'post_launch_failed'
        except Exception:
            result['error'] = traceback.format_exc(); save(f'{prefix}-error.txt', result['error'])
        finally:
            save(f'{prefix}-logcat.txt', command('adb', 'logcat', '-d', '-v', 'threadtime'))
            save(f'{prefix}-bmgr-state.txt', sh('bmgr list transports; bmgr list sets; dumpsys backup', check=False))
            results.append(result); save('results.json', json.dumps(results, ensure_ascii=False, indent=2))
        if result['status'] != 'pass':
            # Restart with new synthetic data, but retain the failed iteration and its logs.
            uninstall(); time.sleep(2); wipe_backup(); install(apk); launch_app(); add_item_and_record('RestoreTest')
    if any(r['status'] != 'pass' for r in results): raise SystemExit(1)
except Exception:
    save('fatal.txt', traceback.format_exc()); save('fatal-logcat.txt', command('adb', 'logcat', '-d', '-v', 'threadtime')); raise
