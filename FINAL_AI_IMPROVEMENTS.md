# 최종 AI 개선 사항

## 개선 요청사항
1. ✅ 스킬별로 직업을 할당해서 해당 직업 스킬만 사용
2. ✅ 스킬을 쓸 수 있으면 우선적으로 스킬 사용 (둘러싸임보다 우선)

## 구현된 변경사항

### 1. 스킬별 직업 제한 시스템

#### skills.csv에 class_type 컬럼 추가
```csv
skill_id,skill_name,skill_type,...,class_type
whirlwind,Whirlwind,AOE,...,Melee
meteor,Meteor,Ultimate,...,Ranged
backstab,Backstab,Single,...,Agile
holy_smite,Holy Smite,AOE,...,Tank
death_coil,Death Coil,Projectile,...,Summoner
```

#### 직업별 스킬 분류

| 직업 타입 | 캐릭터 | 사용 가능 스킬 |
|-----------|--------|---------------|
| **Melee** | Barbarian | whirlwind, cleave, ground_slam, leap_slam, berserk |
| **Ranged** | Wizard | meteor, fireball, frost_nova, chain_lightning |
| **Agile** | Assassin | backstab, shadow_step, dash |
| **Tank** | Paladin | divine_shield, holy_smite |
| **Summoner** | Necromancer | raise_dead, death_coil, curse |

#### 스킬 추가 시 직업 검증 (entity.py)
```python
def add_skill(self, skill_id: str):
    skill_data = loader.get_skill(skill_id)

    # 직업 호환성 체크
    if skill_data.class_type != "Any" and skill_data.class_type != self.class_type:
        print(f"Warning: Skill {skill_id} ({skill_data.class_type}) "
              f"is not compatible with {self.class_type} class")
        return  # 스킬 추가 거부

    self.skills.add_skill(skill_id, skill_data.cooldown)
```

### 2. AI 우선순위 재조정 - 스킬 우선!

#### 변경 전 우선순위:
```
1. 포션 사용
2. 긴급 탈출
3. 선제적 포션
4. 둘러싸임 회피 ← 너무 빨리 도망침!
5. 방어적 플레이
6. AOE 스킬
7. ...
```

#### 변경 후 우선순위:
```
1. 포션 사용 (HP < 35%)
2. 긴급 탈출 (HP < 25% + 적 3명)
3. 선제적 포션 (HP < 60% + 적 2명)
4. ★ AOE 스킬 (밀집 5명+) - SKILLS FIRST!
5. ★ AOE 스킬 (밀집 3명+)
6. ★ Cone 스킬 (앞쪽 2명+)
7. ★ Single 스킬 (엘리트/보스)
8. 마나 포션 (마나 < 15%)
9. 저비용 스킬 (마나 < 30%)
10. 둘러싸임 회피 ← 스킬 다 써보고 나서!
11. 포지셔닝
12. 기본 공격
```

#### 핵심 변경 (hackslash_ai.py:116-167)
```python
# Priority 4: Efficient AOE skill usage - USE SKILLS FIRST!
dense_group_size = self._count_dense_group(nearby_enemies)

if dense_group_size >= 5:  # Large group
    ultimate_decision = self._try_ultimate_skills(ready_skills, nearby_enemies)
    if ultimate_decision:
        return ultimate_decision

if dense_group_size >= 3:  # Medium group
    aoe_decision = self._try_aoe_skills(ready_skills, nearby_enemies, min_targets=3)
    if aoe_decision:
        return aoe_decision

# Priority 5-8: 다른 스킬들...

# Priority 9: Anti-surrounding - ONLY if no skills available
# 스킬을 모두 시도한 후에만 회피
if self._check_surrounded(nearby_enemies):
    movement_decision = self._plan_anti_surrounding_movement(nearby_enemies)
    if movement_decision:
        return movement_decision
```

## 테스트 결과

### Test 1: 직업 제한 검증
```
Barbarian + [meteor, fireball] (Wizard 스킬)
→ Warning: Skill meteor (Ranged) is not compatible with Melee class
→ Warning: Skill fireball (Ranged) is not compatible with Melee class
→ Skills loaded: []
✓ 성공: 호환되지 않는 스킬 거부됨
```

### Test 2: 스킬 사용 빈도 (30초 테스트)

#### Barbarian (Melee)
```
Skills: whirlwind, cleave, ground_slam, leap_slam
Skills Used: 18
Time: 30.0s
Skills/sec: 0.60
Kills: 71
✓ AI가 적극적으로 스킬 사용 (도망만 치지 않음)
```

#### Wizard (Ranged)
```
Skills: meteor, fireball, frost_nova, chain_lightning
Skills Used: 29
Time: 30.0s
Skills/sec: 0.97
Kills: 71
✓ Wizard가 활발하게 스킬 시전
```

#### 종합 결과
```
Total Skills: 47
Average: 0.78 skills/sec
[SUCCESS] AI가 스킬 사용을 우선시함
```

## 개선 효과

### Before (이전)
- ❌ 모든 직업이 모든 스킬 사용 가능
- ❌ 둘러싸이면 스킬도 안 쓰고 도망만 침
- ❌ 적극적인 전투 회피
- ❌ 낮은 스킬 사용 빈도

### After (개선 후)
- ✅ 직업별 스킬만 사용 가능 (Melee는 Melee 스킬만)
- ✅ 스킬을 먼저 사용하고, 안 되면 회피
- ✅ 적극적인 전투 참여
- ✅ 높은 스킬 사용 빈도 (0.6-1.0/초)
- ✅ 포션 시스템과 완벽 통합

## 전투 행동 패턴 비교

### 이전 AI 행동
```
적 발견 → HP 체크 → 둘러싸임? → 도망! → (스킬은 나중에...)
```

### 개선된 AI 행동
```
적 발견 → HP 체크 → 포션 필요? → 스킬 사용 가능? → ★ 스킬 시전! ★
                                    ↓ (스킬 없을 때만)
                                   도망 또는 기본 공격
```

## 관련 파일

### 수정된 파일
1. **data/skills.csv**
   - class_type 컬럼 추가
   - 모든 스킬에 직업 할당

2. **simulation/data_loader.py**
   - SkillData에 class_type 필드 추가
   - load_skills()에서 class_type 로드

3. **core/entity.py**
   - Player.add_skill()에 직업 검증 로직 추가

4. **ai/hackslash_ai.py**
   - AI 우선순위 재정렬
   - 스킬 사용을 우선순위 4-7로 상향
   - 둘러싸임 회피를 우선순위 9로 하향

### 테스트 파일
- **test_improved_ai.py**: 직업 제한 테스트
- **test_skill_priority.py**: 스킬 우선순위 테스트

## 실전 전투 시나리오

### 시나리오 1: 대규모 전투
```
상황: 적 10명이 둘러쌈
이전: 도망감 → 스킬 안 씀 → 체력 소모 → 결국 사망
개선: Whirlwind → Ground Slam → Cleave → 적 섬멸!
```

### 시나리오 2: 마나 부족
```
상황: 마나 20%, 적 5명
이전: 도망만 침
개선: 저비용 스킬 (Cleave) → 기본 공격 → 마나 회복
```

### 시나리오 3: 잘못된 스킬 로드
```
상황: Barbarian에 Meteor 스킬 추가 시도
이전: 추가됨 (버그)
개선: "Warning: Skill meteor (Ranged) is not compatible with Melee class"
      → 스킬 추가 거부
```

## 직업별 전투 스타일

### Barbarian (Melee)
- 근접 전투 특화
- AOE 스킬로 밀집 적 처리
- 높은 체력으로 버티면서 공격
- 스킬: Whirlwind, Cleave, Ground Slam, Leap Slam

### Wizard (Ranged)
- 원거리 마법 공격
- 화력 중심, 체력 낮음
- AOE와 Projectile로 안전 거리 유지
- 스킬: Meteor, Fireball, Frost Nova, Chain Lightning

### Assassin (Agile)
- 빠른 이동과 순간 화력
- Single target 고데미지
- Movement 스킬로 기동성 확보
- 스킬: Backstab, Shadow Step, Dash

## 결론

AI가 다음과 같이 **극적으로 개선**되었습니다:

1. ✅ **직업별 스킬 제한**: 각 직업의 특성에 맞는 스킬만 사용
2. ✅ **스킬 우선 사용**: 도망가기 전에 스킬로 적극 대응
3. ✅ **전투 효율 증가**: 스킬 사용 빈도 0.6-1.0/초
4. ✅ **지능적 판단**: 상황에 맞는 스킬 선택

**더 이상 도망만 치지 않고, 진정한 전사처럼 싸웁니다!** ⚔️
