# AI 개선 사항

PC AI의 전투 행동이 크게 개선되었습니다.

## 개선된 기능

### 1. 스킬 낭비 방지
**문제점:** 적이 없어도 스킬을 사용하여 마나를 낭비함

**해결:**
- 적이 600→800 반경 내에 없으면 스킬 사용 대신 탐색 모드로 전환
- 스킬 실행 전 타겟 유효성 검증
- 불필요한 스킬 사용 방지

### 2. 적극적인 탐색 시스템
**문제점:** 적이 없으면 가만히 대기만 함

**해결:**
```python
def _plan_exploration(self, current_time):
    """
    탐색 전략:
    1. 마지막으로 본 적의 위치로 이동
    2. 해당 위치 도달 시 나선형 패턴으로 탐색
    3. 위치 정보 없으면 랜덤 방향 탐색
    4. 2초마다 탐색 방향 변경
    """
```

**특징:**
- 마지막 알려진 적 위치 추적
- 600 반경의 나선형 탐색
- 2초마다 방향 전환 (빠른 탐색)
- Wave 4+ 에서 남은 적 찾기 개선

### 3. 둘러싸임 방지 포지셔닝
**문제점:** 적에게 둘러싸여 집중 공격을 받음

**해결:**
```python
def _check_surrounded(self, nearby_enemies):
    """
    둘러싸임 판정:
    - 적이 3명 이상
    - 적들이 사방에 분산 (최대 각도 차이 < 90도)
    """

def _plan_anti_surrounding_movement(self, nearby_enemies):
    """
    탈출 전략:
    - 8방향 샘플링
    - 각 방향의 적 숫자 계산
    - 가장 적이 적은 방향으로 이동
    """
```

**우선순위:**
- Priority 4: 둘러싸임 감지 시 즉시 탈출
- 방어적 플레이와 결합

### 4. 직업별 스킬 제한
**문제점:** 모든 직업이 모든 스킬 사용 가능

**해결:**

#### skills.csv에 class_type 추가:
```csv
skill_id,skill_name,class_type
whirlwind,Whirlwind,Melee
meteor,Meteor,Ranged
backstab,Backstab,Agile
holy_smite,Holy Smite,Tank
death_coil,Death Coil,Summoner
```

#### Player.add_skill() 검증:
```python
def add_skill(self, skill_id: str):
    skill_data = loader.get_skill(skill_id)

    # 직업 호환성 체크
    if skill_data.class_type != "Any" and skill_data.class_type != self.class_type:
        print(f"Warning: Skill {skill_id} ({skill_data.class_type}) is not compatible with {self.class_type} class")
        return

    self.skills.add_skill(skill_id, skill_data.cooldown)
```

## 직업별 스킬 분류

| 직업 | Class Type | 사용 가능 스킬 |
|------|-----------|--------------|
| Barbarian | Melee | whirlwind, cleave, ground_slam, leap_slam, berserk |
| Wizard | Ranged | meteor, fireball, frost_nova, chain_lightning |
| Assassin | Agile | backstab, shadow_step, dash |
| Paladin | Tank | divine_shield, holy_smite |
| Necromancer | Summoner | raise_dead, death_coil, curse |

## AI 의사결정 우선순위 (개선 후)

```
1. CRITICAL SURVIVAL - HP < 35%: 체력 포션 사용
2. Emergency escape - HP < 25% + 적 3명: 포션 또는 도망
3. Proactive potion - HP < 60% + 적 2명: 체력 포션 사용
4. Anti-surrounding - 둘러싸임 감지: 탈출
5. Health management - HP < 40%: 방어적 플레이
6. Efficient AOE - 밀집 그룹 5명+: 강력한 AOE
7. Efficient AOE - 밀집 그룹 3명+: 일반 AOE
8. Mana management - 마나 < 15% + 적 3명: 마나 포션
9. Mana conservation - 마나 < 30%: 저비용 스킬
10. Cone skills - 앞쪽 적 2명+
11. Single-target - 엘리트/보스 우선
12. Repositioning - 포지션 최적화
13. Basic attack - 가장 가까운 적
```

## 테스트 결과

### Test 1: 클래스 제한
```
Barbarian + [meteor, fireball] (Wizard 스킬)
→ Warning: Skill meteor (Ranged) is not compatible with Melee class
→ Warning: Skill fireball (Ranged) is not compatible with Melee class
→ Skills loaded: []
✓ 성공적으로 거부됨
```

### Test 2: Barbarian (Melee)
```
Skills: whirlwind, cleave, ground_slam, leap_slam
Wave 1: 완료 (15 kills)
Wave 2: 완료 (34 kills total)
Wave 3: 71 kills
포션 사용: 1회 (HP 65% → 93%)
```

### Test 3: Wizard (Ranged)
```
Skills: meteor, fireball, frost_nova, chain_lightning
Wave 1: 완료 (16 kills)
Wave 2: 완료 (21 kills total)
Wave 3: 52 kills에서 사망
포션 사용: 1회 (HP 44% → 61%)
```

### Test 4: Assassin (Agile)
```
Skills: backstab, shadow_step, dash
Wave 1: 완료 (13 kills)
Wave 2: 38 kills에서 사망
포션 사용: 5회 모두 소진!
```

## 개선 전/후 비교

| 항목 | 개선 전 | 개선 후 |
|------|---------|---------|
| 적 없을 때 | 대기만 함 | 적극적으로 탐색 |
| 스킬 사용 | 타겟 없이 낭비 | 타겟 검증 후 사용 |
| 둘러싸임 | 그대로 맞음 | 탈출 시도 |
| 스킬 제한 | 없음 | 직업별 제한 |
| 탐색 반경 | 600 | 800 |
| 탐색 빈도 | 느림 (3초) | 빠름 (2초) |
| 포션 사용 | HP < 30% | HP < 60% (상황별) |

## 알려진 이슈

### Wave 클리어 버그
**증상:** 적이 1명 남았을 때 찾지 못하고 무한 대기

**부분 해결:**
- 탐색 반경 확대: 600 → 800
- 탐색 빈도 증가: 3초 → 2초
- 탐색 범위 확대: 400 → 600

**추가 개선 필요:**
- 전체 맵 스캔 로직
- Wave 상태 확인 후 전역 탐색
- 마지막 적 특수 처리

## 관련 파일

- `ai/hackslash_ai.py`: 메인 AI 로직
  - `_plan_exploration()`: 탐색 로직
  - `_check_surrounded()`: 둘러싸임 판정
  - `_plan_anti_surrounding_movement()`: 탈출 로직
  - `_update_last_known_enemy_position()`: 적 위치 추적

- `core/entity.py`: Player 클래스
  - `add_skill()`: 스킬 추가 (직업 검증)

- `simulation/data_loader.py`: 데이터 로더
  - `SkillData`: class_type 필드 추가

- `data/skills.csv`: 스킬 데이터
  - class_type 컬럼 추가

- `test_improved_ai.py`: 테스트 코드

## 향후 개선 방향

1. **Wave 클리어 버그 완전 해결**
   - 남은 적 1명일 때 전역 탐색
   - Wave Manager와 연동

2. **더 스마트한 포지셔닝**
   - 지형/장애물 고려
   - 적 유형별 대응 (원거리/근거리)

3. **팀 플레이 AI** (미래)
   - 다수 플레이어 협력
   - 역할 분담 (탱커/딜러/힐러)

4. **적응형 AI**
   - 전투 패턴 학습
   - 난이도 자동 조절

## 결론

PC AI가 다음과 같이 개선되었습니다:
- ✓ 적이 없을 때 **탐색**
- ✓ 스킬 **낭비 방지**
- ✓ **둘러싸임 회피**
- ✓ **직업별 스킬 제한**
- ✓ 포션 시스템과 **완벽 통합**

더 이상 도망만 치지 않고, 전략적으로 전투에 임합니다!
