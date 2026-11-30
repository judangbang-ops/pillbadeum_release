# 0.1.0.466 남은 기기 확인과 복원 조사 (2026-11-30 UTC)

기준 앱 코드는 `v0.1.0.466`과 `origin/main`의 `067c3fff56b17c27d657a3ff3cea9981ed0efe5c`다. 이 브랜치에서 추가한 코드는 수동 시험 워크플로와 시험 스크립트뿐이고 앱 코드는 바꾸지 않았다. GitHub Actions의 별도 API 34 Google APIs 에뮬레이터, 가상 데이터, Android 디버그 서명을 사용했다. 앱 코드가 같은 후속 QA 브랜치에서 빌드했으므로 APK의 버전 번호는 출시 APK와 다를 수 있다.

## 화면 확인

[화면 산출물](https://github.com/judangbang-ops/pillbadeum_release/actions/runs/46368854174/artifacts/15354675077)에 단계별 PNG 캡처, 접근성 XML, `results.json`, logcat이 있다. 실행 자체의 성공은 미확인 항목의 통과를 뜻하지 않는다.

| 확인 | 결과와 근거 |
|---|---|
| PNG 공유와 파일 저장 | 됨. 공유 시트와 시험 수신 앱, 시스템 파일 저장 화면 캡처. 생성 PNG와 저장 파일의 바이트가 같음. 수신 앱은 시험용 fixture이며 저장 Intent의 MIME은 PDF이므로 다른 실제 수신 앱까지 확인한 것은 아님. |
| 약 두 줄 저장 후 다시 열기 | 됨. `med-reopened.png`와 XML에 `DemoA`, `DemoB`가 함께 있음. |
| 첫 알람 시각 저장 완료 | 됨. 09:00 설정 뒤 저장하고 다시 연 `alarm-reopened.png`와 XML에 `첫 알림 시각, 9시`가 있음. 실제 알림 발화는 이 확인의 범위가 아님. |
| 판정 저장 중 버튼 잠금 | 확인 못 함. 배포 코드의 debug 빌드에서 저장을 의도적으로 지연할 수 없어 저장 중 프레임을 확보하지 못함. 기존 단위 시험과는 별개임. |

첫 화면 실행 [46367665086](https://github.com/judangbang-ops/pillbadeum_release/actions/runs/46367665086)은 PNG 저장 후 검사 스크립트가 파일 이름을 잘못 예상하고 이후 화면 복귀에 실패했다. [산출물](https://github.com/judangbang-ops/pillbadeum_release/actions/runs/46367665086/artifacts/15352903723)을 보존했으며, 스크립트 수정 후 위의 실행으로 다시 검사했다.

## Auto Backup 복원: 실패 0/40

[첫 실행 산출물](https://github.com/judangbang-ops/pillbadeum_release/actions/runs/46367508106/artifacts/15354110334)과 [둘째 실행 산출물](https://github.com/judangbang-ops/pillbadeum_release/actions/runs/46367665086/artifacts/15353353061)의 `results.json`에서 각 20/20, 총 40/40 통과했다. 두 에뮬레이터에서 각각 연속 20회이며 독립 기기 40대 시험은 아니다. API 34 빌드 `google/sdk_gphone64_x86_64/emu64xa:14/UE1A.230829.050/12077443:userdebug/dev-keys`, ADB 37.0.3, LocalTransport `is_encrypted=true`다. 가상 항목의 활성 판정 1건을 매회 백업하고 앱 제거·2초 대기·재설치 직후와 첫 실행 후 DB에서 확인했다. 매회 백업 성공·백업 파일 목록, `bmgr` 및 `dumpsys backup`, logcat, 설치 출력과 DB 상태를 보존했다. 시험 스크립트는 위젯 경로가 아니라 앱에서 판정을 만든다. Google 클라우드 백업이나 실제 기기 시험이 아니며 40회 성공으로 실패 불가능이나 발생률을 증명하지 못한다.

[이전 실패 조사](2026-11-28-restore-investigation.md)에 따르면 실패 당시 복원 에이전트 연결 대기 중 `clearApplicationUserData`가 시작 중인 앱 프로세스를 종료한 뒤 `Unable to create agent`, `Unable to finalize restore`가 기록됐다. OS의 데이터 삭제 완료와 에이전트 시작 사이 경쟁이 가설이나, 이번에 재현하지 못해 촉발 원인, 앱·시험 환경의 관여, 실기기 영향을 확정할 수 없다. 제안: 같은 Android 빌드에서 원본 로그와 시스템 삭제 완료 통지를 더 계측하고, 안전한 예비 기기와 시험 데이터로 Google 백업도 별도 확인한 뒤 원인에 맞는 계층을 수정하고 독립 회귀 시험한다. 자동 재시도나 고정 대기 연장으로 실패를 감추지 않는다.

## 남은 위험

| 위험 | 결과 |
|---|---|
| 저장 중 뒤로 가기 경합 | 미확인. 저장 직후 뒤로 가기를 시도했으나 쓰기가 진행 중이었는지 확인하지 못함 (`back-after-save.png`). |
| 화면 회전 시 상태 초기화 | 항목 이름 `RotateTest` 입력 중 가로·세로 회전에서 이름이 유지됨 (`rotation-before`, `rotation-landscape`, `rotation-portrait`). 이 한 경로에서 재현되지 않았으며 모든 화면과 저장 중 회전은 미확인. |
| `afterWrite` 시간 제한 없음 | 미확인. 앱 코드를 변경하지 않고 해당 작업만 정지시키지 못해 무한 지연 시 사용자 영향을 재현하지 못함. |

## 후속

판정 저장 중 버튼 잠금, 저장 중 뒤로 가기, `afterWrite` 정지는 앱의 시험 전용 계측 또는 제어 가능한 테스트 환경으로 재현하고, 저장 중 회전을 별도 확인한다. 독립 코드 리뷰와 PR 체크를 확인하고 병합은 사용자 승인까지 하지 않는다.
