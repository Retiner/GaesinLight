# 원래 잡기 + 접촉 중 질량별 밀림

2026-12-01 사용자 요청에 따라, 평소 들고 다니는 동작을 원래 Physics Handle 방식으로 복원했다. 이전에 적용한 상시 Constraint 추종과 빠른 추종/제동 조정은 현재 잡기 경로에서 사용하지 않는다.

## 현재 동작

- 물건을 집을 때 원래 `PhysicsHandle.GrabComponentAtLocationWithRotation`을 호출한다. 기존 블록의 잡기 위치와 전조등 GrabPoint를 사용한다.
- 다른 물리 물체와 떨어져 있으면 원래 `SetTargetLocationAndRotation`으로 이동과 회전을 처리한다. 기존 목표 위치 계산도 유지한다.
- 잡은 물체 주변에 실제로 Simulate Physics 중인 컴포넌트가 감지되면, 해당 접촉 동안만 질량별 힘 상한이 있는 Constraint를 사용한다. 최대 이동 힘은 `잡은 물체 질량 × GrabMaxAcceleration`이다. 질량 자체는 변경하지 않는다.
- 접촉이 끝나면 Constraint를 해제하고 원래 Physics Handle로 복귀한다. 진입/해제 감지 거리 차이로 접촉 경계에서 빠르게 전환되는 것을 줄인다.
- 벽이나 바닥처럼 물리 시뮬레이션을 하지 않는 물체는 전환 조건에 포함하지 않는다. 이때는 원래 Handle과 기존 충돌 설정이 적용된다.
- 놓을 때 두 방식 모두 해제하고, 기존 블록/전조등의 상태 및 충돌 복원 처리를 실행한다.

## 복원한 설정

| Physics Handle 설정 | 값 |
| --- | ---: |
| Linear Stiffness | 750 |
| Linear Damping | 200 |
| Angular Stiffness | 1500 |
| Angular Damping | 500 |
| Interpolation Speed | 50 |
| MaxHoldGap | 200cm |
| StuckDelay | 0.3초 |

이 값들은 최초 수정 전 백업의 설정과 같다. 기존 자동 놓기 판정도 복원했다.

## 질량별 밀림 설정

`BP_Charactor → Class Defaults → Mass Aware Push`.

| 설정 | 기본값 | 용도 |
| --- | ---: | --- |
| Enable Mass Aware Grab | true | 다른 물리 물체와 접촉할 때 질량 제한을 사용할지 선택한다. 변수 이름은 호환성을 위해 유지했다. |
| Grab Max Acceleration | 2000 | 접촉 중 최대 이동 힘을 질량에 비례해 정한다. 낮추면 미는 힘이 약해진다. |
| Grab Torque Lever Arm | 50cm | 접촉 중 최대 회전 토크 = 이동 힘 상한 × 이 값. |
| Push Contact Enter Margin | 10cm | 잡은 물체의 월드 경계 상자 주변에서 물리 접촉을 감지하는 여유. |
| Push Contact Exit Margin | 16cm | 제한 상태에서 접촉이 끝났는지 검사하는 여유. |

이전 Free Acceleration, Break Distance/Delay, Contact Margin은 현재 동작에서 사용하지 않으며 Deprecated Grab Tuning에 분류했다. Constraint의 Stiffness/Damping 설정은 접촉 중에만 사용하며, 평소 들기의 느낌은 원래 Physics Handle 설정을 따른다.

접촉 검사는 물체의 월드 경계 상자를 사용하므로 가늘거나 오목한 메시의 실제 표면보다 먼저 감지될 수 있다. 밀림에는 실제 질량뿐 아니라 마찰과 접촉 속도도 영향을 준다. 고정 물체에 대한 충돌 특성은 원래 Handle을 따르며, 급격한 목표 변경으로 얇은 벽을 통과하는 문제는 별도의 충돌 설정 사항이다.

## 백업과 검증

- 이번 수정 직전 에디터 BP 백업: `/Game/Developers/CodexBackups/BP_Charactor_PreNativeGrab_20261201_171639`.
- 디스크 백업: `Saved/CodexBackups/MassAwareGrab-20261201-161945/BP_Charactor_PreNativeRestore.uasset`.
- 최초 잡기 수정 전 백업도 같은 폴더의 `BP_Charactor.uasset`으로 보존했다.
- 적용 스크립트: `Tools/MassAwareGrab/NativeGrab.py`.
- 검증 스크립트: `Tools/MassAwareGrab/TestNativeGrab.py`.
- 적용 결과: `Saved/CodexDiagnostics/MassAwareGrab/native-apply.json`.
- 물리 및 원래 Handle 사용 검증: `Saved/CodexDiagnostics/MassAwareGrab/native-test.json`.

검증은 기본 Handle 설정 일치, 잡기 시작 시 원래 Handle 사용, 가벼운 물체/무거운 대상의 밀림 비교, 잡은 질량 차이, 실제 질량 유지, 접촉 때만 제한 사용, 접촉 종료 시 원래 Handle 복귀, 해제 후 물리 유지, 고정 벽에서 원래 Handle 사용, 실제 블록 시점 회전, 블록/전조등 잡기와 놓기를 포함한다. 고정 벽 검사는 기존 Handle 사용을 확인하며 새로운 관통 방지 기능을 검증하는 항목은 아니다. 테스트를 위해 바꾼 에디터 백그라운드 CPU 제한은 종료 시 원래 값으로 복원한다.

최종 PIE 결과는 12개 항목 모두 통과했으며 BP 컴파일 오류는 0개였다. 실제 블록의 시점 회전 검사 전체에서 원래 Physics Handle 사용을 확인했고 잡기 해제는 없었다. 다른 물리 물체를 제거하면 원래 Handle로 복귀했으며, 블록과 전조등 모두 놓기 후 정상 해제됐다.

## 이동 시작 시 추종 지연 수정

이동 입력을 시작하거나 축을 추가·해제하면서 시점을 회전할 때, Handle이 캐릭터가 갱신하기 전의 목표를 소비할 수 있었다. `ConfigureGrabTickOrder`에서 PhysicsHandle에 캐릭터 Actor와 CharacterMovement를 Tick prerequisite로 지정했다. 순서는 `CharacterMovement → 캐릭터의 잡기 목표 갱신 → PhysicsHandle → 물리 시뮬레이션`이 된다. BeginPlay와 잡기 시작 때 이 순서를 설정하며, 추종 강도·보간·질량별 접촉 제한 값은 바꾸지 않는다.

PIE에서 W에 해당하는 전진 입력 시작, 대각선 입력 추가, 한 축 해제, 방향 전환을 시점 회전과 함께 실행해 수정 전후를 비교했다. 수정 전 상태는 해당 테스트 인스턴스에서만 prerequisite를 제거해 재현했다. 물리 접촉 모드 전환과 잡기 해제는 두 조건 모두 0회였다. 평균 잡기 위치 오차는 블록 약 9.0→3.5cm, 전조등 약 8.6→3.7cm로 감소했다. 이는 지연에 대한 수치이며 영상의 모든 시각적 흔들림이 없어졌다는 판정은 아니다.

- 적용 스크립트: `Tools/MassAwareGrab/TickOrder.py`.
- 비교 스크립트: `Tools/MassAwareGrab/TestMovementOrder.py`.
- 결과: `Saved/CodexDiagnostics/MassAwareGrab/tick-order-apply.json`, `movement-order.json`, `movement-order-floodlight.json`.
- 수정 직전 BP 백업: `/Game/Developers/CodexBackups/BP_Charactor_PreGrabTickOrder_20261201_173627` 및 기존 디스크 백업 폴더의 `BP_Charactor_PreTickOrder.uasset`.

## 출발 순간 좌우로 한 번 밀리는 현상

사용자는 위 Handle 순서 변경 후에도 출발 순간 물체가 좌우로 한 번 움직인다고 확인했다. 별도의 고정 시점·전진 검사로 이 현상을 재현했다. `OrientRotationToMovement=true`인 캐릭터가 이전 몸 방향에서 이동 방향으로 회전하는 동안, SpringArm은 기본 PostPhysics 단계에서 갱신됐다. 그보다 앞선 캐릭터 Tick에서는 잠깐 어긋난 Camera 방향과 위치를 읽어 잡기 목표 자체가 옆으로 이동했다. 시점을 고정해도 목표와 물체가 약 20.5cm 옆으로 움직였고 몸 회전이 끝나면 중앙으로 돌아왔다. 질량 제한 모드 전환이나 물체와 플레이어의 충돌은 없었다.

`BeginGrabCameraSync`는 잡기가 초기화된 뒤 SpringArm을 PrePhysics로 옮기고 `CharacterMovement → SpringArm → 캐릭터의 잡기 목표 → PhysicsHandle → 물리` 순서를 만든다. `EndGrabCameraSync`는 놓기 때 추가한 카메라 의존성을 제거하고 SpringArm을 기존 PostPhysics로 복원한다. 캐릭터의 이동 방향 회전 설정, 원래 카메라 기준 목표 계산, Native Handle의 강도와 보간, 접촉 중 질량별 힘 제한은 유지한다.

방향 벡터를 ControlRotation으로 바꾸는 중간 실험은 약 3cm의 위치 오차를 남겼다. 최종 구현은 원래 Camera 좌표 계산을 사용하며 카메라의 위치·방향 갱신을 잡기 전에 완료한다.

저장된 BP의 기능을 사용한 비교 검사에서, 이전 몸 방향을 +90도 및 -90도로 두고 시점을 고정한 채 전진했다. 카메라 동기화를 끈 비교 조건에서는 약 20.5cm의 좌우 이동이 재현됐고, 동기화를 켠 두 조건에서는 최대 좌우 이동이 0.001cm 미만이었다. 검사 중 잡기 해제와 질량 제한 모드 전환은 없었으며 모든 놓기 후 PostPhysics 복원을 확인했다. 이 수치는 해당 재현 조건의 결과다.

- 적용: `Tools/MassAwareGrab/CameraSync.py`.
- 재현/비교: `Tools/MassAwareGrab/TestDeparture.py`.
- 결과: `Saved/CodexDiagnostics/MassAwareGrab/camera-sync-apply.json`, `departure.json`.
- 최종 적용 전 백업: `/Game/Developers/CodexBackups/BP_Charactor_PreCameraSync_20261201_180145`와 디스크 백업 폴더의 `BP_Charactor_PreCameraSync.uasset`.
- 방향 계산 실험 전 백업: `BP_Charactor_PreHoldViewBasis_20261201_175440` 및 같은 디스크 폴더의 `BP_Charactor_PreHoldViewBasis.uasset`.

`NativeGrab.py`로 잡기 함수를 다시 구성할 때는 이후 `TickOrder.py`와 `CameraSync.py`도 적용해 현재 동기화 경로를 유지한다.
