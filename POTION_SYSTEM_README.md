# Potion System (Diablo/POE Style)

디아블로 및 Path of Exile 스타일의 포션 시스템이 성공적으로 구현되었습니다.

## 주요 기능

### 1. 포션 종류
- **체력 포션 (Health Potion)**
  - 즉시 회복: 최대 HP의 30%
  - 지속 회복 (HoT): 5초 동안 초당 최대 HP의 2% (총 10%)
  - 총 회복량: 최대 HP의 40%
  - 최대 충전: 5회
  - 쿨다운: 3초

- **마나 포션 (Mana Potion)**
  - 즉시 회복: 최대 마나의 40%
  - 지속 회복 (HoT): 4초 동안 초당 최대 마나의 3.75% (총 15%)
  - 총 회복량: 최대 마나의 55%
  - 최대 충전: 5회
  - 쿨다운: 2초

### 2. POE 스타일 충전 시스템
- 몬스터를 처치할 때마다 포션이 1회 재충전됩니다
- 최대 충전 수를 초과할 수 없습니다
- 전투 중 지속적으로 포션을 사용할 수 있습니다

### 3. AI 자동 사용
AI는 다음 상황에서 자동으로 포션을 사용합니다:

**체력 포션:**
- HP < 35%: 즉시 사용
- HP < 60% + 근처 적 2명 이상: 위험 상황에서 선제적 사용
- HP < 25% + 근처 적 3명 이상: 긴급 상황

**마나 포션:**
- 마나 < 15% + 대규모 적 집단 (3명 이상): AOE 스킬 지속 사용을 위해

## 구현된 컴포넌트

### PotionSlot (components.py)
```python
@dataclass
class PotionSlot:
    potion_type: str  # "health" or "mana"
    instant_amount: float  # 즉시 회복량
    duration: float  # HoT 지속 시간
    hot_per_second: float  # 초당 회복량
    max_charges: int  # 최대 충전
    current_charges: int  # 현재 충전
    cooldown: float  # 쿨다운
```

### Potions Component (components.py)
플레이어 엔티티에 추가된 포션 인벤토리:
- `add_health_potion()`: 체력 포션 추가
- `add_mana_potion()`: 마나 포션 추가
- `use_health_potion()`: 체력 포션 사용
- `use_mana_potion()`: 마나 포션 사용
- `recharge_on_kill()`: 몬스터 처치 시 재충전
- `update_all()`: HoT 효과 적용 및 쿨다운 업데이트

### Player Methods (entity.py)
- `use_health_potion()`: 체력 포션 사용
- `use_mana_potion()`: 마나 포션 사용
- `on_monster_kill()`: 몬스터 처치 시 호출 (포션 재충전)

### AI Integration (hackslash_ai.py)
AI 의사결정에 포션 사용 로직 추가:
- Priority 1-3: 체력 포션 사용
- Priority 4: 마나 포션 사용

## 테스트 결과

### Normal 난이도 (Wizard)
```
Wave 1 complete
Wave 2:
  - 10.0s: HP 7% (위험 상태)
  - 15.0s: HP 38% (포션 사용으로 회복!)
Wave 3에서 사망
총 킬: 39
포션 사용: 1H/0M
```

### Normal 난이도 (Barbarian)
```
Wave 1-2 complete
Wave 3:
  - 15.0s: HP 35% (위험 상태)
  - 20.0s: HP 65% (포션 사용으로 회복!)
총 킬: 71
생존 시간: 크게 증가
```

## 게임 플레이 개선점

### Before (포션 없음)
- AI가 체력이 낮으면 **도망만** 침
- 전투 지속 능력 부족
- 빠른 사망

### After (포션 있음)
- AI가 체력 관리를 **능동적**으로 수행
- 전투 지속 능력 크게 향상
- 포션 충전 시스템으로 장기전 가능
- 더 공격적이고 전략적인 플레이 가능

## 사용 방법

### 코드에서 포션 시스템 사용
```python
from simulation.combat_simulator import CombatSimulator

# 시뮬레이터 생성 (포션 자동으로 포함됨)
sim = CombatSimulator(
    character_id="wizard",
    skill_ids=["meteor", "fireball", "frost_nova"],
    ai_aggression=0.7,
    difficulty="normal"
)

# 시뮬레이션 실행
result = sim.run_simulation(max_time=180.0, verbose=True)

# 상태 출력에 포션 정보 포함됨:
# [10.0s] Wave 2 | HP: 35% | Mana: 50% | Potions: 4H/5M | Kills: 23
```

### 테스트 실행
```bash
# 포션 시스템 테스트
python test_potion_system.py

# 바바리안 테스트
python test_potion_barbarian.py

# 디버그 테스트
python test_potion_debug.py
```

## 향후 개선 방향

1. **포션 타입 확장**
   - 버프 포션 (공격력, 방어력 증가)
   - 유틸리티 포션 (이동속도 증가, 무적 등)

2. **포션 등급 시스템**
   - Lesser/Normal/Greater 포션
   - 회복량과 충전 수 차등화

3. **시각화 추가**
   - 포션 사용 시 이펙트
   - UI에 포션 충전 수 표시
   - HoT 효과 시각화

4. **밸런스 조정**
   - 난이도별 포션 효율 조정
   - 캐릭터별 포션 특성 차별화

## 관련 파일

- `core/components.py`: PotionSlot, Potions 컴포넌트
- `core/entity.py`: Player 포션 메서드
- `core/skill_system.py`: 몬스터 킬 시 재충전
- `ai/hackslash_ai.py`: AI 포션 사용 로직
- `simulation/combat_simulator.py`: 시뮬레이션 통합
- `test_potion_system.py`: 테스트 코드
- `test_potion_barbarian.py`: 바바리안 테스트
- `test_potion_debug.py`: 디버그 테스트

## 결론

디아블로/POE 스타일의 포션 시스템이 성공적으로 구현되었습니다. AI가 더 이상 체력이 부족할 때 도망만 치지 않고, 포션을 사용하여 전투를 지속하며, 몬스터 처치를 통해 포션을 재충전하는 전략적인 플레이가 가능해졌습니다.
