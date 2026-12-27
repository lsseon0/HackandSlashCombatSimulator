# BattleSimulator V3

핵앤슬래시 웨이브 전투를 자동으로 돌려 보는 시뮬레이터입니다. AI가 조종하는 캐릭터 한 명이 몬스터 웨이브 5개를 상대로 싸웁니다. 전투를 브라우저에서 관전하거나, 여러 번 돌려 직업별 승률을 비교할 수 있습니다.

![Wizard가 웨이브 2에서 Chain Lightning으로 여러 적을 맞히는 전투 화면](docs/images/battle-wizard.jpg)

이런 질문에 답하려고 만들었습니다.

- 이 직업은 이 스킬 조합으로 몇 웨이브까지 버티는가
- 체력과 마나는 언제 바닥나고, 포션은 언제 쓰는가
- CSV의 수치 하나를 바꾸면 승률이 어떻게 달라지는가

## 목차

- [빠른 시작](#빠른-시작)
- [웹 화면](#웹-화면)
- [데스크톱 화면](#데스크톱-화면)
- [전투 규칙](#전투-규칙)
- [AI가 행동을 고르는 방법](#ai가-행동을-고르는-방법)
- [현재 밸런스](#현재-밸런스)
- [수치 바꾸기](#수치-바꾸기)
- [코드 구조](#코드-구조)
- [알려진 문제](#알려진-문제)

## 빠른 시작

```bash
git clone https://github.com/lsseon0/BattleSimulator_V3.git
cd BattleSimulator_V3
python run_web.py
```

브라우저에 시뮬레이터가 열리면 캐릭터를 고르고 **전투 시작**을 누릅니다.

- Python 3만 있으면 되고 추가 패키지는 없습니다. Python 3.13에서 확인했습니다.
- [Pyodide](https://pyodide.org)를 내려받으므로 인터넷 연결이 필요합니다.
- 기본 포트는 8765입니다. 사용 중이면 다음 빈 포트를 쓰고 바뀐 주소를 알려 줍니다. `python run_web.py 9000`처럼 직접 정할 수도 있습니다.
- `simulator.html`을 더블클릭해서 열면 동작하지 않습니다. 반드시 `run_web.py`로 여세요.

웹 화면은 전투를 JavaScript로 다시 만든 것이 아닙니다. 이 저장소의 Python 엔진을 브라우저 안에서 그대로 실행합니다.

## 웹 화면

### 전투 보기

캐릭터, 스킬(최대 4개), 난이도, 시드를 고르고 0.5~8배속으로 관전합니다. 스페이스 키로 일시정지합니다.

![Barbarian이 웨이브 3에서 Whirlwind로 10명을 맞힌 화면](docs/images/battle-barbarian.jpg)

| 위치 | 보이는 것 |
|---|---|
| 가운데 | 전장. 파란 원이 플레이어, 빨간 원이 일반 몬스터, 보라 원이 엘리트. 점선 원은 기본 공격 사거리 |
| 전장 아래 | 스킬별 남은 재사용 대기시간과 마나 비용 |
| 오른쪽 위 | 체력, 마나, 포션, 걸려 있는 효과, 처치 수와 준 피해 |
| 오른쪽 가운데 | 체력과 마나 추이. 노란 점선은 웨이브 시작 |
| 오른쪽 아래 | 스킬, 포션, 웨이브 기록 |

아래는 Necromancer입니다. 해골 두 마리를 소환해 함께 싸우고, 저주로 약해진 적은 초록 테두리로 표시됩니다.

![Necromancer가 해골 두 마리와 함께 싸우는 화면](docs/images/battle-necromancer.jpg)

### 일괄 시뮬레이션

직업마다 시드를 바꿔 가며 여러 번 돌립니다. 한 칸이 전투 한 번이고, 칸 안의 숫자는 도달한 웨이브입니다.

![다섯 직업을 6번씩 돌린 일괄 시뮬레이션 결과](docs/images/batch.jpg)

### 게임 데이터

`data/*.csv`의 캐릭터, 스킬, 몬스터, 웨이브 수치를 표로 봅니다.

![캐릭터와 스킬 수치 표](docs/images/data.jpg)

## 데스크톱 화면

같은 엔진을 pygame 창으로도 볼 수 있습니다.

```bash
pip install -r requirements.txt
python main_menu.py
```

![pygame으로 그린 Paladin 전투 화면](docs/images/desktop.jpg)

메뉴에서 실시간 관전, 통계 시뮬레이션, 캐릭터·웨이브 정보를 고릅니다.

| 키 | 동작 |
|---|---|
| Space | 일시정지 |
| B | 밸런스 정보 켜기/끄기 |
| D | 디버그 정보 켜기/끄기 |
| + / - | 확대 / 축소 |
| Esc | 종료 |

## 전투 규칙

### 캐릭터

| 캐릭터 | 유형 | 체력 | 마나 | 공격력 | 방어 | 사거리 | 스킬 |
|---|---|---|---|---|---|---|---|
| Barbarian | 근접 | 500 | 100 | 60 | 40 | 80 | Whirlwind, Cleave, Ground Slam, Leap Slam, Berserk |
| Wizard | 원거리 | 300 | 200 | 40 | 20 | 200 | Meteor, Fireball, Frost Nova, Chain Lightning |
| Assassin | 민첩 | 350 | 150 | 50 | 25 | 100 | Dash, Shadow Step, Backstab |
| Paladin | 탱커 | 600 | 120 | 45 | 60 | 90 | Divine Shield, Holy Smite |
| Necromancer | 소환사 | 280 | 250 | 35 | 15 | 180 | Raise Dead, Death Coil, Curse |

피해를 주는 것 말고 다른 효과가 있는 스킬은 이렇게 동작합니다.

| 스킬 | 효과 |
|---|---|
| Divine Shield | 3초 동안 피해를 받지 않음 |
| Berserk | 6초 동안 공격력 1.5배 |
| Curse | 주변 적의 공격력을 6초 동안 0.7배로 낮춤 |
| Raise Dead | 12초 동안 싸우는 해골 2마리 소환 (최대 4마리) |
| Death Coil | 준 피해의 50%만큼 체력 회복 |

### 웨이브

| 웨이브 | 일반 | 엘리트 | 보스 | 합계 |
|---|---|---|---|---|
| 1 | 18 | – | – | 18 |
| 2 | 20 | Orc Berserker 1 | – | 21 |
| 3 | 30 | Orc Berserker 2, Dark Mage 1 | – | 33 |
| 4 | 28 | Armored Knight 2, Dark Mage 2, Troll Champion 1 | – | 33 |
| 5 | 34 | Troll Champion 2, Armored Knight 3, Orc Berserker 2 | Demon Lord | 42 |

- 몬스터는 플레이어에게서 떨어진 곳에 나타나고, 나타난 뒤 1초 동안은 공격하지 않습니다.
- 웨이브를 깨면 3초 쉽니다. AI는 이때 체력이 70%, 마나가 50%보다 적으면 포션을 마십니다.
- 웨이브 5까지 모두 처치하면 승리합니다.

### 포션

체력 포션과 마나 포션을 5개씩 들고 시작합니다. 적을 처치할 때마다 한 개씩 다시 채워집니다(일부 스킬 제외, [알려진 문제](#알려진-문제) 참고).

| 포션 | 즉시 회복 | 지속 회복 |
|---|---|---|
| 체력 | 최대 체력의 30% | 5초에 걸쳐 10% |
| 마나 | 최대 마나의 40% | 4초에 걸쳐 15% |

### 몬스터 특수 행동

| 몬스터 | 행동 |
|---|---|
| Goblin Archer | 가까이 붙으면 물러나며 사격 |
| Skeleton | 동료가 주변에 모이면 빨라짐 |
| Imp | 순간이동으로 거리 조절 |
| Orc Berserker | 돌진해서 1.5배 피해 |
| Dark Mage | 거리를 두고 공격하며 주변에 광역 피해 |
| Armored Knight | 체력이 절반 아래면 방어 강화 |
| Troll Champion | 2초마다 체력 2% 회복 |

## AI가 행동을 고르는 방법

플레이어 AI는 매 순간 아래 목록을 위에서부터 확인하고, 처음 맞는 행동을 합니다.

1. 체력 35% 미만이면 체력 포션
2. 체력 25% 미만이고 포위됐으면 탈출
3. 체력 60% 미만이고 적이 붙어 있으면 체력 포션, 50% 미만이면 방어 버프
4. 소환, 저주, 공격 버프 같은 준비 스킬
5. 적이 5명 이상 뭉쳐 있으면 궁극기, 3명 이상이면 범위 스킬
6. 앞에 적이 모여 있으면 부채꼴 스킬
7. 엘리트와 보스에게 단일 대상 스킬
8. 마나가 부족하면 마나 포션이나 값싼 스킬
9. 쓸 스킬이 없고 포위됐으면 위치 이동
10. 가장 가까운 적에게 다가가 기본 공격

자세한 조건은 [`ai/hackslash_ai.py`](ai/hackslash_ai.py)의 `decide_action`에 있습니다.

## 현재 밸런스

Normal 난이도에서 직업마다 시드 0~5로 180초까지 돌린 결과입니다. 웹의 일괄 시뮬레이션 기본값과 같은 조건이라 그대로 다시 확인할 수 있습니다.

| 직업 | 승리 | 도달 웨이브 | 처치 수 |
|---|---|---|---|
| Barbarian | 6/6 | 5 | 147 |
| Paladin | 6/6 | 5 | 147 |
| Wizard | 0/6 | 5 | 116~133 |
| Assassin | 0/6 | 3~4 | 51~92 |
| Necromancer | 0/6 | 3 | 44~47 |

체력과 방어가 높은 두 직업은 항상 이기고 나머지는 한 번도 이기지 못합니다. Assassin과 Necromancer는 웨이브 3부터 짧은 시간에 몰리는 피해를 버티지 못합니다.

## 수치 바꾸기

수치는 대부분 CSV에 있어 코드를 고치지 않고 바꿀 수 있습니다. 저장한 뒤 웹 페이지를 새로 고치면 반영됩니다.

| 파일 | 내용 |
|---|---|
| `data/character_stats.csv` | 캐릭터 체력, 마나, 공격력, 방어, 속도, 사거리 |
| `data/skills.csv` | 스킬 배율, 범위, 마나, 재사용 대기시간 |
| `data/monsters.csv` | 몬스터 능력치와 행동 유형 |
| `data/waves.csv` | 웨이브별 몬스터 종류와 수 |

웨이브 진행 규칙은 코드의 상수입니다.

| 상수 | 기본값 | 위치 |
|---|---|---|
| `WAVE_INTERMISSION` | 3초 | `simulation/combat_simulator.py` |
| `SPAWN_RADIUS` | 800 | `simulation/combat_simulator.py` |
| `SPAWN_GRACE` | 1초 | `ai/advanced_monster_ai.py` |

## 코드 구조

```
core/            엔티티, 전투 컴포넌트, 스킬, 충돌(공간 그리드)
ai/              플레이어 AI, 몬스터 AI
simulation/      전투 루프, 웨이브, 난이도, CSV 로더
data/            수치 데이터
visualization/   pygame 화면
web/bridge.py    엔진의 상태와 이벤트를 웹 화면에 전달
simulator.html   웹 화면
run_web.py       웹 화면용 로컬 서버
main_menu.py     데스크톱 버전 시작점
test_*.py        AI와 포션 동작을 출력으로 확인하는 스크립트
```

## 알려진 문제

- **Normal 외의 난이도는 정상이 아닙니다.** 난이도 배율이 몬스터가 나올 때마다 원본 수치에 거듭 곱해집니다. Extreme에서는 웨이브 1에 체력 75인 Goblin Warrior가 웨이브 2에는 2,883이 되고, Easy에서는 반대로 계속 약해집니다. 다른 난이도를 한 번 돌리면 이후 Normal 전투에도 영향이 남으므로, 그때는 페이지를 새로 고치세요.
- 난이도의 몬스터 수 배율은 아직 적용되지 않습니다.
- Frost Nova의 감속, Ground Slam의 밀쳐내기, Demon Lord의 소환은 데이터에만 있고 구현되지 않았습니다. 두 스킬은 피해만 줍니다.
- Backstab 같은 단일 대상 스킬과 이동 스킬로 처치하면 포션이 채워지지 않습니다.
- Lich King과 Ancient Dragon은 데이터에 있지만 어느 웨이브에도 나오지 않습니다.

## 개발 기록

- [AI 개선](AI_IMPROVEMENTS_README.md), [최종 AI 개선](FINAL_AI_IMPROVEMENTS.md), [포션 시스템](POTION_SYSTEM_README.md): 작성 당시의 설계 문서라 현재 코드와 다른 부분이 있습니다.
- `README_CHECK_REPORT.html`: 위 문서와 실제 구현을 대조하고 버그를 고친 기록입니다. 내려받아 브라우저로 여세요.
