# 0.1.0.466 남은 기기 확인과 복원 조사 (2026-11-30 UTC)

기준 앱 코드는 `v0.1.0.466`과 `origin/main`의 `067c3fff56b17c27d657a3ff3cea9981ed0efe5c`다. 이 브랜치에서 추가한 코드는 수동 시험 워크플로와 시험 스크립트뿐이고 앱 코드는 바꾸지 않았다. GitHub Actions의 별도 API 34 Google APIs 에뮬레이터, 가상 데이터, Android 디버그 서명을 사용했다. 앱 코드가 같은 후속 QA 브랜치에서 빌드했으므로 APK의 버전 번호는 출시 APK와 다를 수 있다.

이 기록만 별도 PR로 main에 병합하며 시험 코드·스크립트·워크플로는 [PR #86](https://github.com/judangbang-ops/pillbadeum_release/pull/86)에 남는다.

## 화면 확인

[화면 산출물](https://github.com/judangbang-ops/pillbadeum_release/actions/runs/46376033536/artifacts/15357116881)에 단계별 PNG 캡처, 접근성 XML, `results.json`, logcat이 있다. 독립 리뷰 지적을 반영해 기대값 불일치와 실행 오류는 실패와 비영 종료 코드로 기록하고, 시험 불가능한 조건만 미확인으로 남겼다. 수정 후 실행에서도 PNG·약 두 줄·알람·입력 중 회전은 통과했고, 실행 자체의 성공은 미확인 항목의 통과를 뜻하지 않는다.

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

## 남은 위험: 제어된 Robolectric 시험 (2026-11-30)

Android API 35 Robolectric·실제 Room DB·가상 시계에서 `JudgeScreenTest` 세 시험을 실행해 3/3 통과했다. `onDataChanged` 주입 함수에서 `CompletableDeferred`로 저장 **후처리**를 붙잡은 강제 조건이며 실제 기기의 후처리 중단을 재현한 것은 아니다. 기록은 `ee24f92`의 시험 코드와 동일한 내용이고 이름만 명확히 고쳤다.

| 위험 | 결과 |
|---|---|
| 저장 중 뒤로 가기 경합 | DB에 판정 한 건이 커밋된 뒤 후처리를 붙잡고 화면의 뒤로 버튼을 누른 실험에서는 해제 후 다시 열어도 활성 판정 한 건으로, 이 경로의 손실·중복은 보이지 않았다. DB 쓰기 **전 또는 진행 중**의 경합과 시스템 뒤로 버튼은 확인 못 함: `DidITakeCore` 쓰기 호출에 테스트용 교체점이 없다. |
| 판정 저장 중 버튼 잠금 | DB 커밋 후 후처리 대기 중 세 판정 버튼이 비활성이고 해제 후 다시 활성화됨. 실제 DB 쓰기 진행 중의 잠금은 위 주입점이 없어 확인 못 함. |
| `afterWrite` 시간 제한 없음 | **문제 재현(강제 조건)**: 콜백을 돌려주지 않으면 DB에는 활성 판정 한 건이 남지만, Compose 시험 시계를 60초 전진해도 판정 버튼이 잠겨 있고 콜백을 풀어야 갱신·해제된다. 시계 전진은 실제 경과 시간이나 실기기에서 이 콜백이 멈출 확률을 측정한 것이 아니다. |

쓰기 진행 중을 검사하려면 기본 동작은 `core.record`를 호출하면서 테스트에서만 지연 가능한 suspend 기록 함수를 주입하도록 `App`에 최소 주입점이 필요하다. `afterWrite` 장애는 후처리 단계별 시간 제한과 실패 표시·재시도 또는 별도 비차단 처리의 안전성을 설계하고 중복 호출과 알람 일관성을 검토한 뒤 고칠 것을 제안한다. 앱 본 코드는 변경하지 않았다.

화면 회전: 항목 이름 `RotateTest` 입력 중 가로·세로 회전에서 이름이 유지됐다 (`rotation-before`, `rotation-landscape`, `rotation-portrait`). 이 한 경로에서 재현되지 않았으며 모든 화면과 저장 중 회전은 미확인이다.

## 후속

실제 DB 쓰기 진행 중 버튼과 뒤로 가기를 테스트할 주입점 설계, afterWrite 무한 지연 대응 및 독립 리뷰가 남았다. PR 병합은 사용자 승인까지 하지 않는다.
