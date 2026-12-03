# BP_MovingRestartBox

에셋: `/Game/BluePrint/BP_MovingRestartBox` — BP_MovingRestartLaser 자식. 플레이어가 활성 Box에 닿으면 기존 레이저와 동일하게 레벨 전체를 재시작하고 지정 위치로 복귀시킨다.

## 디테일 설정

| 설정 | 의미 |
|---|---|
| Restart Box > Box Half Extent | 각 축 반크기(cm). 기본 (750,100,750)은 전체 1500×200×1500cm |
| Restart Box > Enable Signal Channel | 영역 활성화 신호, 기본 0 |
| Restart Box > Disable Signal Channel | 영역 비활성화 신호, 기본 1 |
| Laser Movement > Move Point | 시작 위치 기준 로컬 좌표 배열. 순서대로 이동 후 마지막 지점에서 정지 |
| Laser Movement > Laser Move Speed | 이동 속도 cm/s, 기본 200 |
| Laser Movement > Move Signal Channel | 이동 시작 신호, 기본 10 |
| Laser Movement > Return Signal Channel | 시작점 복귀 신호, 기본 11 |
| Level Restart > Respawn Destination Actor | 복귀할 TargetPoint 등. 해당 액터의 위치·회전 사용 |
| Respawn Signal > Start Enabled | 시작부터 활성화할지 여부. 기본 false |

레이저 뒤에 BP를 배치하고 Box Half Extent, Move Point, 속도, 스폰 액터를 설정한다. 버튼·트리거·신호 중계기의 Target으로 이 BP를 지정하고 필요한 채널을 연결한다. 채널 번호는 서로 겹치지 않게 설정한다.

Move Point의 (0,0,1000)은 시작점에서 위로 10m다. 시작 액터의 회전·스케일도 경로에 반영된다. 영역 활성화와 이동은 독립적이다. 짧은 활성화 신호로도 영역이 켜진 상태를 유지한다. Turn Off On Enable Signal Release를 켜면 활성화 신호 해제 시 꺼진다.

Box 컴포넌트의 Box Extent를 직접 바꿔도 Box Half Extent 설정으로 다시 적용되므로 액터 설정을 수정한다. Respawn Destination Actor를 비우면 기존 Player Respawn Location을 시작 시 월드 위치로 변환해 사용한다. 전체 레벨 재시작 시 배치 당시 위치와 초기 설정으로 돌아간다.

## 구현과 검증 (2026-12-01)

ConfigureLaserGeometry / UpdateLaserEndpoint / UpdateZoneVisual / ReceiveTick 재정의. 레이저 메시·Niagara·끝점 화살표를 숨기고 레이저 외형 갱신·가림 추적 없이 기존 Box와 이동/리스타트 기능을 사용한다. 상속된 레이저 외형 설정은 이 BP에서 사용하지 않는다.

새 BP 저장 완료. 컴파일 오류 0·경고 0. Level_Main_2 PIE 검사 22개 통과: 초기 비활성, 크기, 신호 활성/비활성, 표시 숨김, 사용자 채널, 짧은 신호 유지, 200/600cm/s, 회전된 MovePoint 2개 순서 이동, 크기 유지, 시작점 복귀. 실제 플레이어 접촉으로 리셋 예약·레벨 재로드·지정 TargetPoint 위치 복귀·플레이어 이동 복원·테스트 액터 제거 확인.

테스트 액터는 PIE에서만 생성했다. 레벨 배치·저장과 부모 BP 수정은 수행하지 않았다.
