# BattleSimulator V3

핵앤슬래시 웨이브 전투를 자동으로 돌려 보는 시뮬레이터입니다. AI가 조종하는 캐릭터가 5개 웨이브를 상대로 싸우고, 그 과정을 브라우저에서 보거나 여러 번 돌려 결과를 비교할 수 있습니다.

## 실행

### 웹 버전

Python 3만 있으면 됩니다. 추가 패키지는 없지만 [Pyodide](https://pyodide.org)를 내려받기 때문에 인터넷 연결이 필요합니다.

```bash
python run_web.py
```

브라우저에 `simulator.html`이 열립니다. 기본 포트는 8765이고, 사용 중이면 다음 빈 포트를 씁니다. 전투 엔진은 JavaScript로 다시 만든 것이 아니라 이 저장소의 Python 코드를 브라우저에서 그대로 실행합니다.

| 탭 | 하는 일 |
|---|---|
| 전투 보기 | 캐릭터·스킬(최대 4개)·난이도·시드를 골라 전투를 0.5~8배속으로 관전 |
| 일괄 시뮬레이션 | 같은 조건을 여러 번 돌려 결과 비교 |
| 게임 데이터 | 캐릭터·스킬·몬스터·웨이브 표 |

### 데스크톱 버전 (pygame)

```bash
pip install -r requirements.txt
python main_menu.py
```

## 들어 있는 것

- **캐릭터 5종**: Barbarian, Wizard, Assassin, Paladin, Necromancer
- **플레이어 AI**: 체력·마나·주변 적 수를 보고 포션, 회피, 스킬, 기본 공격 중에서 고릅니다.
- **몬스터 AI**: 돌격, 거리 유지, 순간이동 등 종류별 공격 패턴이 있습니다.
- **데이터 분리**: 캐릭터·스킬·몬스터·웨이브 수치는 `data/*.csv`에 있어 코드를 고치지 않고 바꿀 수 있습니다.
- **재현 가능**: 같은 설정과 시드는 같은 결과가 나옵니다.

## 현재 밸런스

보통 난이도에서 직업마다 시드 6개로 180초까지 돌린 결과입니다.

| 직업 | 승리 | 도달 웨이브 | 처치 수 |
|---|---|---|---|
| Barbarian | 6/6 | 5 | 147 |
| Paladin | 6/6 | 5 | 147 |
| Wizard | 0/6 | 5 | 116~133 |
| Assassin | 0/6 | 3~4 | 51~92 |
| Necromancer | 0/6 | 3 | 44~47 |

Assassin과 Necromancer는 웨이브 3부터 몰리는 피해를 버티지 못합니다. 직업 수치 조정은 남은 과제입니다.

## 구조

```
core/           엔티티, 전투 컴포넌트, 스킬, 충돌(공간 그리드)
ai/             플레이어 AI, 몬스터 AI
simulation/     전투 루프, 웨이브, 난이도, CSV 로더
data/           수치 데이터
visualization/  pygame 화면
web/bridge.py   엔진과 웹 화면 연결
simulator.html  웹 화면
```

## 개발 기록

- [AI 개선](AI_IMPROVEMENTS_README.md) · [최종 AI 개선](FINAL_AI_IMPROVEMENTS.md) · [포션 시스템](POTION_SYSTEM_README.md): 작성 당시의 설계 문서라 현재 코드와 다른 부분이 있습니다.
- `README_CHECK_REPORT.html`: 위 문서와 실제 구현을 대조하고 버그를 고친 기록입니다. 내려받아 브라우저로 여세요.
