# Falling Hazard Block: Green Recovery Speed

`BP_FallingHazardBlock`을 선택하고 디테일의 **Green → Recovery Speed**를 조절한다. 녹색 게이지의 감소 속도를 0~1 범위의 게이지 단위/초로 설정한다. 충전 시간과 Green Hold Time은 별도 설정이다.

| Recovery Speed | 게이지 100%에서 0%까지 감소하는 시간 |
| --- | --- |
| 0.25 | 약 4초 |
| 0.5 (기본값) | 약 2초 |
| 1 | 약 1초 |
| 2 | 약 0.5초 |
| 0 | 감소 정지 |
| 음수 | 기존 충전/쿨다운 시간에 따른 감소 방식 |

시간은 게이지가 감소하기 시작한 시점부터 계산한다. 초록빛을 받는 도중의 충전 속도와 정지 효과의 유지 시간에는 영향을 주지 않는다. 충전 도중 빛이 끊겨 게이지가 줄어드는 경로와, 효과 종료 후 쿨다운에서 녹색 게이지가 줄어드는 경로에 모두 적용한다. 게이지는 0 미만으로 내려가지 않는다.

게이지 계산은 부모 `BP_AvilityBlock.AvilityTick`에서 수행하므로 그곳에 Green 조건의 감소율 선택을 추가했다. 부모의 기본값은 `-1`로 두어 기존 블록의 동작을 유지하고, `BP_FallingHazardBlock`의 기본값은 기존 쿨다운 2초에 대응하는 `0.5`로 지정했다. 다른 색의 충전·감소 경로에는 적용되지 않는다.

실제 PIE 인스턴스에서 0.25/2/0의 감소율, 두 감소 경로, 충전 속도 유지, Red 감소율 유지, 부모의 기존 감소 방식 유지와 0 하한을 검증했다. 두 BP 모두 컴파일 오류 없이 저장했다.

- 적용: `Tools/HazardRecovery/Apply.py`.
- 검증: `Tools/HazardRecovery/Test.py`.
- 결과: `Saved/CodexDiagnostics/HazardRecovery/apply.json`, `test.json`.
- 에디터 백업: `/Game/Developers/CodexBackups/BP_AvilityBlock_PreGreenRecovery_20261201_191418`, `/Game/Developers/CodexBackups/BP_FallingHazardBlock_PreGreenRecovery_20261201_191418`.
- 디스크 백업 위치·해시: `Saved/CodexDiagnostics/HazardRecovery-preapply.json`.
