# ROADMAP.md — Plan Naprawczy i Rozwojowy (`Kroniki Rubieży: Horda` v6.2 -> v7.2.0)

## 0. Protokół Wykonawczy dla Agenta IDE (Antigravity / VS Code)
1. **Atomowość etapów:** Realizuj podetapy ściśle po kolei (`Etap 0` -> `1A` -> `1B` -> `2` -> `3A` -> `3B` -> `3C` -> `4` -> `5` -> `6A` -> `6B` -> `6C` -> `7` -> `8`). **Zabrania się łączenia kilku podetapów (szczególnie 3A, 3B i 3C) w jedną edycję.**
2. **Weryfikacja po każdym podetapie:** Po zakończeniu każdego podetapu uruchom w terminalu:
   - `python generate_horde_quests_scenario.py` (musi zakończyć się sukcesem),
   - `ruff check .` (musi zwrócić `All checks passed!`).
3. **Zakaz cichych wyjątków:** Nigdy nie używaj `try: ... except Exception: pass`. Jeśli wywołanie `AoE2ScenarioParser` zgłosi błąd, zatrzymaj się i napraw przyczynę.

---

## Etap 0: Kontrola stanu repozytorium i kompatybilności formatu triggerów (Preflight Check) [DONE / WDROŻONE]
**Oznaczenie trudności:** `[FLASH-SAFE]`  
**Modyfikowane pliki:** Brak (tylko odczyt i test kompatybilności w terminalu)

### Cel i kroki wykonawcze:
1. Odczytaj wszystkie pliki z lokalnego repozytorium (`generate_horde_quests_scenario.py`, `horde_config.py`, `horde_map.py`, `horde_waves.py`, `horde_quests.py`, `horda.md`) oraz zapisz branch i commit (`git rev-parse HEAD`).
2. Wykonaj test serializacji warunku `trigger_active` oraz wersji triggerów w `template.aoe2scenario` (warunek `TRIGGER_ACTIVE` wymaga `AoE2ScenarioParser >= 1.54` i `trigger_version >= 4.1`):
   ```powershell
   python -c "import tempfile; from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario; from horde_config import INPUT_TEMPLATE; s = AoE2DEScenario.from_file(str(INPUT_TEMPLATE)); tm = s.trigger_manager; t1 = tm.add_trigger('T1'); t2 = tm.add_trigger('T2'); t2.new_condition.trigger_active(trigger_id=t1.trigger_id); tmp = tempfile.mktemp(suffix='.aoe2scenario'); s.write_to_file(tmp); s2 = AoE2DEScenario.from_file(tmp); print('Trigger version:', getattr(s2.trigger_manager, 'trigger_version', 'unknown'), 'Conds:', len(s2.trigger_manager.triggers[-1].conditions), 'Target:', s2.trigger_manager.triggers[-1].conditions[0].trigger_id == t1.trigger_id)"
   ```
3. Jeśli powyższy jednowierszowiec wypisze `Conds: 1 Target: True`, w Etapie 3A użyj wariantu `trigger_active`. Jeśli rzuci wyjątek lub zgubi warunek przy ponownym wczytaniu, zgłoś to i w Etapie 3A użyj opisanego wariantu zapasowego.

### Kryterium akceptacji:
- Potwierdzony hash commitu bazowego oraz jednoznaczny wynik testu round-trip serializacji `trigger_active` na pliku `template.aoe2scenario`.

---

## Etap 1A: Naprawa ścinania drzew przez Moździerze Oblężnicze (`BUG-02`) [DONE / WDROŻONE]
**Oznaczenie trudności:** `[FLASH-SAFE]`  
**Modyfikowane pliki:** `horde_config.py`, `horde_waves.py`

### Cel i miejsce w kodzie:
1. W `horde_config.py` dodaj stałą:
   ```python
   ATTR_BLAST_ATTACK_LEVEL = 44  # 2 = obrażenia obszarowe ranią jednostki i budynki, ale NIE ścinają drzew
   ```
   *(Nie zmieniaj `BALANCE["mortar_blast_width"] = 2.6` — zachowujemy dotychczasowy promień rażenia Moździerza).*
2. W `horde_waves.py` zaimportuj `ATTR_BLAST_ATTACK_LEVEL` z `horde_config` i w triggerze `01b_Apply_Specialized_Unit_Archetypes` (`t_mutate`) dodaj dla `SIEGE_ONAGER_ID` (`PlayerId.SIX`):
   ```python
   safe_modify_attribute(t_mutate, PlayerId.SIX, SIEGE_ONAGER_ID, ATTR_BLAST_ATTACK_LEVEL, Operation.SET, 2)
   ```

### Kryterium akceptacji:
- Skrypt kompiluje się bez błędów, a w wygenerowanym pliku trigger `01b_Apply_Specialized_Unit_Archetypes` posiada efekt `modify_attribute` dla `object_list_unit_id = 588` (`PlayerId.SIX`) z `object_attributes = 44`, `operation = Operation.SET`, `quantity = 2`.

---

## Etap 1B: Centralny Rejestr Jednostek (`ENEMY_UNIT_REGISTRY`), `WaveDefinition` i pełna unifikacja modyfikacji statystyk (`BUG-10`, Balans) [DONE / WDROŻONE]
**Oznaczenie trudności:** `[FLASH-SAFE]`  
**Modyfikowane pliki:** `horde_config.py`, `horde_waves.py`, `horde_quests.py`

### Cel i miejsce w kodzie:
1. W `horde_config.py`:
   - Zdefiniuj `@dataclass(frozen=True) class WaveDefinition` (`wave_num`, `wave_sec`, `wave_title`, `g1_north`, `g1_east`, `g2_snipers`, `g2_mages`, `g3_north`, `g3_east`, `raider_count`) i zmień `get_wave_definitions() -> list[WaveDefinition]`, aby zwracała listę obiektów `WaveDefinition`.
   - Zdefiniuj `@dataclass(frozen=True) class EnemyUnitSpec`:
```python
@dataclass(frozen=True)
class EnemyUnitSpec:
    unit_id: int
    name: str
    base_hp: int                 # Bazowe HP w tym scenariuszu (po 01b i technologiach, przed eskalacją/Sanktuarium)
    attack_class: int | None     # 4 = Base Melee, 3 = Base Pierce, None = ZAKAZ skalowania ataku
    scales_hp: bool              # Czy otrzymuje bonusy HP (eskalacja, Sanktuarium, Questy, Furia)
    receives_mage_shield: bool   # Czy otrzymuje +30/+30 pancerza z Globalnej Aury Arcymaga
    mandatory_min_one: bool      # Czy w scale_comp_for_level ma gwarancję min. 1 szt. na poziomach -2/-1

    @property
    def hp_delta_down(self) -> int:
        """Odwracalna całkowita zmiana HP na stopień trudności w dół (~15% bazowego HP scenariusza)."""
        if not self.scales_hp:
            return 0
        return max(2, (self.base_hp * 15 + 50) // 100)
```
   - Zdefiniuj kompletny słownik `ENEMY_UNIT_REGISTRY: dict[int, EnemyUnitSpec]` z dokładnie poniższymi 26 wpisami (pokrywającymi 100% jednostek z fal, garnizonów, rajdów i odwetów):

| Stała / `unit_id` | `name` | `base_hp` | `hp_delta_down` | `attack_class` | `scales_hp` | `receives_mage_shield` | `mandatory_min_one` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `UnitInfo.MAN_AT_ARMS.ID` (`75`) | `"Man-at-Arms"` | `45` | `7` | `4` | `True` | `True` | `False` |
| `UnitInfo.SPEARMAN.ID` (`93`) | `"Spearman"` | `45` | `7` | `4` | `True` | `True` | `False` |
| `UnitInfo.PIKEMAN.ID` (`358`) | `"Pikeman"` | `55` | `8` | `4` | `True` | `True` | `False` |
| `UnitInfo.HALBERDIER.ID` (`359`) | `"Halberdier"` | `60` | `9` | `4` | `True` | `True` | `False` |
| `UnitInfo.HUSKARL.ID` (`41`) | `"Huskarl"` | `70` | `11` | `4` | `True` | `True` | `False` |
| `ELITE_BERSERK_ID` (`694`) | `"Berserker Szturmowy"` | `185` | `28` | `4` | `True` | `True` | `True` |
| `UnitInfo.SCOUT_CAVALRY.ID` (`448`) | `"Scout Cavalry"` | `65` | `10` | `4` | `True` | `True` | `False` |
| `UnitInfo.STEPPE_LANCER.ID` (`1370`) | `"Steppe Lancer"` | `80` | `12` | `4` | `True` | `True` | `False` |
| `UnitInfo.KNIGHT.ID` (`38`) | `"Knight"` | `120` | `18` | `4` | `True` | `True` | `False` |
| `UnitInfo.CAVALIER.ID` (`283`) | `"Cavalier"` | `140` | `21` | `4` | `True` | `True` | `False` |
| `UnitInfo.PALADIN.ID` (`569`) | `"Paladin"` | `180` | `27` | `4` | `True` | `True` | `False` |
| `UnitInfo.ARCHER.ID` (`4`) | `"Archer"` | `30` | `5` | `3` | `True` | `True` | `False` |
| `UnitInfo.CROSSBOWMAN.ID` (`24`) | `"Crossbowman"` | `35` | `5` | `3` | `True` | `True` | `False` |
| `UnitInfo.ARBALESTER.ID` (`492`) | `"Arbalester"` | `40` | `6` | `3` | `True` | `True` | `False` |
| `UnitInfo.HEAVY_CAVALRY_ARCHER.ID` (`474`) | `"Heavy Cav Archer"` | `80` | `12` | `3` | `True` | `True` | `False` |
| `UnitInfo.ELITE_JANISSARY.ID` (`375`) | `"Snajper Imperialny"` | `90` | `14` | `3` | `True` | `False` | `True` |
| `UnitInfo.MANGONEL.ID` (`280`) | `"Mangonel"` | `50` | `8` | `4` | `True` | `False` | `True` |
| `SIEGE_ONAGER_ID` (`588`) | `"Mozdzierz Oblezniczy"` | `350` | `53` | `4` | `True` | `False` | `True` |
| `ELITE_BATTLE_ELEPHANT_ID` (`1134`) | `"Zelazny Slon-Tank"` | `1450` | `218` | `None` | `True` | `False` | `True` |
| `HUSSAR_ID` (`441`) | `"Szakal Dywersyjny"` | `95` | `14` | `None` | `True` | `False` | `False` |
| `IMAM_UNIT_ID` (`842`) | `"Arcymag Tarczy"` | `240` | `0` | `None` | `False` | `False` | `True` |
| `PETARD_ID` (`440`) | `"Fanatyk Kamikaze"` | `115` | `0` | `None` | `False` | `False` | `True` |
| `FLAMING_CAMEL_ID` (`1263`) | `"Plonacy Wielblad"` | `115` | `0` | `None` | `False` | `False` | `True` |
| `UnitInfo.BATTERING_RAM.ID` (`125`) | `"Battering Ram"` | `175` | `0` | `None` | `False` | `False` | `True` |
| `UnitInfo.CAPPED_RAM.ID` (`422`) | `"Capped Ram"` | `200` | `0` | `None` | `False` | `True` | `True` |
| `UnitInfo.SIEGE_RAM.ID` (`548`) | `"Siege Ram"` | `270` | `0` | `None` | `False` | `True` | `True` |

   - Dodaj w `horde_config.py` również centralne listy dla jednostek i budynków graczy (`Q2` i `Q4`):
     - `PLAYER_RANGED_UNITS`: `ARCHER`, `CROSSBOWMAN`, `ARBALESTER`, `SKIRMISHER`, `ELITE_SKIRMISHER`, `CAVALRY_ARCHER`, `HEAVY_CAVALRY_ARCHER`, `HAND_CANNONEER`.
     - `PLAYER_CAVALRY_UNITS`: `SCOUT_CAVALRY`, `LIGHT_CAVALRY`, `HUSSAR_ID`, `KNIGHT`, `CAVALIER`, `PALADIN`, `STEPPE_LANCER`, `ELITE_STEPPE_LANCER` (`1372`), `CAMEL_RIDER`, `HEAVY_CAMEL_RIDER` (`330`).
     - `PLAYER_INFANTRY_UNITS`: `MILITIA` (`74`), `MAN_AT_ARMS`, `LONG_SWORDSMAN`, `TWO_HANDED_SWORDSMAN`, `CHAMPION`, `SPEARMAN`, `PIKEMAN`, `HALBERDIER`, `EAGLE_SCOUT` (`751`), `EAGLE_WARRIOR` (`753`), `ELITE_EAGLE_WARRIOR` (`752`).
     - `PLAYER_PROD_BUILDINGS`: `BARRACKS`, `STABLE`, `ARCHERY_RANGE`, `CASTLE`, `SIEGE_WORKSHOP`.
2. W `horde_waves.py` i `horde_quests.py`:
   - Usuń lokalne listy `enemy_melee_units` i `enemy_ranged_units` z obu plików oraz ze słownika `ctx`.
   - Usuń zduplikowaną tablicę `wave_definitions` z `horde_waves.py` (dostosuj pętlę w `horde_waves.py` do odczytu pól obiektów `WaveDefinition` zwracanych przez `get_wave_definitions()`).
   - Przebuduj `add_enemy_combat_buff(trigger, ai_players, hp_add, atk_add)` w `horde_waves.py`, aby korzystała wyłącznie z `ENEMY_UNIT_REGISTRY`:
```python
def add_enemy_combat_buff(trigger, ai_players: list[PlayerId], hp_add: int, atk_add: int):
    for ai_p in ai_players:
        for spec in ENEMY_UNIT_REGISTRY.values():
            if spec.scales_hp and hp_add > 0:
                safe_modify_attribute(trigger, ai_p, spec.unit_id, ATTR_HIT_POINTS, Operation.ADD, hp_add)
            if spec.attack_class is not None and atk_add > 0:
                safe_modify_attribute(
                    trigger, ai_p, spec.unit_id, ATTR_ATTACK, Operation.ADD, atk_add, armor_class=spec.attack_class
                )
```
   - W `horde_waves.py` w triggerach Kuźni AI (`01d_AI_Techs_Feudal_8m30s`, `01e_AI_Techs_Castle_18m`, `01f_AI_Techs_Imperial_34m30s`) po zbadaniu technologii przez `PlayerId.EIGHT` (`TECH_FORGING` / `TECH_IRON_CASTING` / `TECH_BLAST_FURNACE`) dodaj natychmiastowy reset ataku Żelaznego Słonia w jednostki:
```python
safe_modify_attribute(
    trig, PlayerId.EIGHT, ELITE_BATTLE_ELEPHANT_ID, ATTR_ATTACK, Operation.SET, BALANCE["tank_unit_atk"], armor_class=4
)
```

### Kryterium akceptacji:
- W całym projekcie nie istnieją już oddzielne listy `enemy_melee_units` / `enemy_ranged_units` — wszystkie bonusy w `horde_waves.py` i `horde_quests.py` przechodzą przez `ENEMY_UNIT_REGISTRY`.
- `ELITE_BATTLE_ELEPHANT_ID` ma `attack_class = None` i reset po technologiach Kuźni P8, dzięki czemu nigdy nie przekracza `3` ataku w jednostki.

---

## Etap 2: Zamknięty matematycznie algorytm skalowania składów `scale_comp_for_level()` (`BUG-04`) [DONE / WDROŻONE]
**Oznaczenie trudności:** `[FLASH-SAFE]`  
**Modyfikowane pliki:** `horde_waves.py`

### Cel i miejsce w kodzie:
W `horde_waves.py` zastąp funkcję `scale_comp(comp, factor)` deterministyczną funkcją `scale_comp_for_level(comp: list[tuple[int, int]], level: int) -> list[tuple[int, int]]`:
```python
def scale_comp_for_level(comp: list[tuple[int, int]], level: int) -> list[tuple[int, int]]:
    if any(cnt < 0 for _, cnt in comp):
        raise ValueError(f"Ujemna liczebnosc w kompozycji: {comp}")
    active_comp = [(u_id, cnt) for u_id, cnt in comp if cnt > 0]
    if not active_comp:
        return []
    if level == 0:
        return list(active_comp)

    pct_map = {-2: 60, -1: 80, 1: 125, 2: 150}
    if level not in pct_map:
        raise ValueError(f"Nieobslugiwany poziom trudnosci: {level}")
    pct = pct_map[level]

    total_orig = sum(cnt for _, cnt in active_comp)
    raw_target = max(1, (total_orig * pct + 50) // 100)  # Zaokrąglanie HALF_UP

    min_reqs = []
    allocations = []
    remainders = []
    for idx, (u_id, cnt) in enumerate(active_comp):
        spec = ENEMY_UNIT_REGISTRY.get(u_id)
        min_req = 1 if (spec is not None and spec.mandatory_min_one) else 0
        min_reqs.append(min_req)
        base_alloc = max(min_req, (cnt * pct) // 100)
        allocations.append(base_alloc)
        rem = (cnt * pct) - base_alloc * 100
        remainders.append((rem, idx))

    effective_target = max(raw_target, sum(min_reqs))
    diff = effective_target - sum(allocations)

    if diff > 0:
        # Sortowanie malejąco po reszcie; przy remisie pierwszeństwo ma mniejszy indeks (wcześniejsza jednostka)
        order = sorted(range(len(active_comp)), key=lambda i: (remainders[i][0], -i), reverse=True)
        for step in range(diff):
            allocations[order[step % len(order)]] += 1
    elif diff < 0:
        # Wieloprzebiegowa redukcja tylko z pozycji posiadających zapas ponad min_reqs[i]
        order = sorted(range(len(active_comp)), key=lambda i: (remainders[i][0], i))
        to_reduce = -diff
        while to_reduce > 0:
            progressed = False
            for i in order:
                if to_reduce <= 0:
                    break
                if allocations[i] > min_reqs[i]:
                    allocations[i] -= 1
                    to_reduce -= 1
                    progressed = True
            if not progressed:
                break

    assert sum(allocations) == effective_target
    assert all(a >= m for a, m in zip(allocations, min_reqs))
    return [(u_id, cnt) for (u_id, _), cnt in zip(active_comp, allocations) if cnt > 0]
```

### Kryterium akceptacji:
- `scale_comp_for_level([(375, 0), (842, 0)], -2)` zwraca `[]`.
- `scale_comp_for_level([(375, 2)], 0)` zwraca `[(375, 2)]`, a dla `level = +1` zwraca `[(375, 3)]`.
- Test wielokrotnej redukcji `diff < 0` (np. 10 pozycji z `mandatory_min_one=True` po `1` szt. oraz 1 pozycja zwykła `10` szt. na `level = -2`) kończy się bez błędu asercji z `sum(allocations) == effective_target == 12`.

---

## Etap 3A: Znaczniki Stanu Trudności (`State_Diff_Lvl_*`) i Bezblokadowe Sanktuarium [DONE / WDROŻONE — zaktualizowane w R4]
**Oznaczenie trudności:** `[ARCHITECT-REVIEW]`  
**Modyfikowane pliki:** `horde_waves.py`, `horde_quests.py`

### Cel i miejsce w kodzie:
1. W `horde_waves.py` utwórz 5 triggerów-znaczników stanu trudności `State_Diff_Lvl_{M2, M1, 0, P1, P2}` (`enabled = (lvl == 0)`, `looping = False`, `timer = 999999`) i zapisz `state_markers` w słowniku `ctx`.
2. W `horde_quests.py` (`wire_difficulty_transition`):
   - Każdy z 8 triggerów przejścia `09_Diff_*` ma dokładnie 1 warunek `OBJECTS_IN_AREA` dla Króla P1 (usunięto sztuczne blokady `State_Sanctuary_Unlocked` oraz `09_Diff_*_Relay2s`).
   - Odwrócony porządek topologiczny utworzenia triggerów (`P1->P2 < 0->P1 < M1->0 < M2->M1` dla padu górnego oraz `M1->M2 < 0->M1 < P1->0 < P2->P1` dla padu dolnego) uniemożliwia kaskadowy przeskok o więcej niż 1 poziom w jednym ticku silnika.
   - Sanktuarium przełącza wyłącznie `state_markers[from_lvl]` -> `state_markers[to_lvl]` i nie dotyka żadnych triggerów fal `03_W*` ani `03_Endless*`.

### Kryterium akceptacji:
- Żaden trigger `09_Diff_*` w `horde_quests.py` nie aktywuje ani nie dezaktywuje triggerów fal.
- W całym scenariuszu nie istnieją triggery `State_Sanctuary_Unlocked`, `Close_Window` ani `Relay2s`.

---

## Etap 3B: Jednorazowy harmonogram Fal 1–14 ze skalowanymi wariantami trudności (`BUG-01`, `BUG-03`) [DONE / WDROŻONE — zaktualizowane w R4]
**Oznaczenie trudności:** `[ARCHITECT-REVIEW]`  
**Modyfikowane pliki:** `horde_waves.py`

### Cel i miejsce w kodzie:
W `horde_waves.py` dla każdej fali `w_def` (`w_num = 1..14`, `w_time = w_def.wave_sec`):
1. Utwórz ogłoszenie `03_W{w_num:02d}_Announce` (`enabled = True`, `looping = False`, `timer = w_time`).
2. Dla każdego aktywnego w tej fali Settlementu `s_key`:
   - Utwórz **Zegar Fali Settlementu**: `t_clock = tm.add_trigger(f"03_W{w_num:02d}_{s_key}_Clock", enabled=True, looping=False)` z warunkiem `timer = w_time`.
   - Utwórz 5 jednorazowych wariantów dispatchu dla `lvl ∈ {-2, -1, 0, 1, 2}`:
     `t_var = tm.add_trigger(f"03_W{w_num:02d}_{s_key}_Diff_{lvl_tag}", enabled=False, looping=False)` z warunkiem `trigger_active(trigger_id=state_markers[lvl].trigger_id)`.
   - `t_clock` aktywuje wszystkie 5 wariantów `t_var` dla `s_key` (a w Fali 14 uzbraja też `endless_gates[s_key]`).
   - Aktywny wariant `t_var` spawnuje przeskalowane wojsko (oraz przeskalowane `Szakale` w `G2_Mages` i `Trade Raid` w `G3_East`), a następnie dezaktywuje wszystkie 5 wariantów braci.

### Kryterium akceptacji:
- Zmiana poziomu trudności przed falą powoduje uruchomienie dokładnie jednego wariantu `03_W*_*_Diff_*` odpowiadającego bieżącemu `State_Diff_Lvl_*`.

---

## Etap 3C: Indywidualne Bramki Endless (`03_Endless_Gate_{s_key}`) i jednorazowe warianty dispatchu Endless [DONE / WDROŻONE — zaktualizowane w R4/R7/R8]
**Oznaczenie trudności:** `[ARCHITECT-REVIEW]`  
**Modyfikowane pliki:** `horde_waves.py`, `horde_quests.py`

### Cel i miejsce w kodzie:
1. Dla każdego z 6 Settlementów `s_key` utwórz pętlową bramkę `03_Endless_Gate_{s_key}` (`enabled = False`, `looping = True`, `timer = 330`), uzbrajaną przez zegar Fali 14 (`4710s`), dzięki czemu pierwszy tick Endless uderza w `5040s` (`84:00`).
2. Dla każdego Settlementu `s_key` utwórz 5 jednorazowych (`looping = False`) wariantów `03_Endless_{s_key}_Diff_{lvl_tag}` z warunkiem `trigger_active(state_markers[lvl].trigger_id)`.
3. W `G2_Mages` Szakale Endless są dzielone na dwie flanki: `(52, 86) -> (32, 118)` (eko P3) oraz `(116, 162) -> (76, 172)` (eko P4) z rozkazem `ActionType.MOVE`.
4. Zniszczenie Settlementu w `05_Settlement_Destroyed_{s_key}` trwale dezaktywuje wszystkie jego zegary fal 1–14, bramkę `03_Endless_Gate_{s_key}` oraz wszystkie warianty.

### Kryterium akceptacji:
- Wszystkie warianty `03_Endless_*_Diff_*` mają `enabled = False` oraz `looping = False`, a bramki `03_Endless_Gate_*` mają `enabled = False`, `looping = True`, `timer = 330`.

---

## Etap 4: Odwracalne delty HP w Sanktuarium Balansu (wszystkie gałęzie z rejestru) i korekta 1. ticku eskalacji (`BUG-07`, `BUG-08`) [DONE / WDROŻONE]
**Oznaczenie trudności:** `[FLASH-SAFE]`  
**Modyfikowane pliki:** `horde_waves.py`, `horde_quests.py`

### Cel i miejsce w kodzie:
1. W `horde_quests.py` przebuduj `apply_king_reset_and_safe_stat_shift(trig, mode: str)`, aby **zarówno dla poziomów dodatnich (`pos_up`, `pos_down`), jak i ujemnych (`neg_down`, `neg_up`) korzystała wyłącznie z `ENEMY_UNIT_REGISTRY`**:
   - `pos_up` (`0 -> +1`, `+1 -> +2`): wywołuje `add_enemy_combat_buff(trig, ai_players, hp_add=BALANCE["diff_step_up_hp"], atk_add=BALANCE["diff_step_up_atk"])`.
   - `pos_down` (`+2 -> +1`, `+1 -> 0`): iteruje po `ENEMY_UNIT_REGISTRY.values()`:
     - jeśli `spec.scales_hp`: odejmuje `BALANCE["diff_step_up_hp"]` (`15`) od `ATTR_HIT_POINTS`,
     - jeśli `spec.attack_class is not None`: odejmuje `BALANCE["diff_step_up_atk"]` (`2`) od `ATTR_ATTACK` dla `armor_class = spec.attack_class`.
   - `neg_down` (`0 -> -1`, `-1 -> -2`): iteruje po `ENEMY_UNIT_REGISTRY.values()` i dla jednostek z `spec.scales_hp` odejmuje `spec.hp_delta_down` od `ATTR_HIT_POINTS` (bez modyfikacji ataku!).
   - `neg_up` (`-2 -> -1`, `-1 -> 0`): iteruje po `ENEMY_UNIT_REGISTRY.values()` i dla jednostek z `spec.scales_hp` dodaje `spec.hp_delta_down` do `ATTR_HIT_POINTS`.
2. W `horde_waves.py` w triggerach `04a_Enable_Escalation_At_20m` (`1200s`), `04c_Enable_LateGame_Escalation_At_45m` (`2700s`) i `04e_Enable_Endgame_Escalation_At_55m` (`3300s`) dodaj wywołanie `add_enemy_combat_buff(...)` oraz `send_highlight_chat(...)`, aby pierwszy tick każdego biegu wchodził punktualnie w `20:00`, `45:00` i `55:00`.

### Kryterium akceptacji:
- Pełny cykl `0 -> +1 -> +2 -> +1 -> 0 -> -1 -> -2 -> -1 -> 0` daje dla każdej z 26 jednostek w `ENEMY_UNIT_REGISTRY` sumaryczną zmianę `ΔHP == 0` oraz `ΔAtk == 0`.
- Pierwsze wzmocnienie eskalacji czasowej pojawia się dokładnie w `20:00` (`1200s`).

---

## Etap 5: Automat skończony dla Globalnej Aury Arcymaga Tarczy (`BUG-05`) [DONE / WDROŻONE]
**Oznaczenie trudności:** `[FLASH-SAFE]`  
**Modyfikowane pliki:** `horde_waves.py`

### Cel i miejsce w kodzie:
W `horde_waves.py` skonfiguruj triggery Aury Arcymaga (`02a`..`02d`) jako dwustanowy automat skończony:
1. Lista jednostek objętych tarczą jest generowana z rejestru:
   `global_shielded_units = [spec.unit_id for spec in ENEMY_UNIT_REGISTRY.values() if spec.receives_mage_shield]`.
2. Usuń z triggerów fal jakiekolwiek wywołania `activate_trigger(t_shield_on.trigger_id)`.
3. Trigger `t_shield_on` (`02a_Mage_Global_Horde_Shield_On`) ustaw na starcie jako **`enabled = True`, `looping = False`**:
   - Warunek: `objects_in_area(source_player=PlayerId.SEVEN, object_list=IMAM_UNIT_ID, area_x1=mx1, area_y1=my1, area_x2=mx2, area_y2=my2, quantity=1)` (bez argumentu `object_list_unit_id`!).
   - Efekty: dodaje `+30` pancerza (`armor_class = 3` i `4`) jednostkom z `global_shielded_units`, dezaktywuje `t_shield_on`, aktywuje `t_mage_heal_pulse`, `t_mage_beacon` oraz `t_shield_off`.
4. Trigger `t_shield_off` (`02d_Mage_Global_Horde_Shield_Off`) ustaw na starcie jako **`enabled = False`, `looping = False`**:
   - Warunek: `objects_in_area(source_player=PlayerId.SEVEN, object_list=IMAM_UNIT_ID, area_x1=mx1, area_y1=my1, area_x2=mx2, area_y2=my2, quantity=1, inverted=1)`.
   - Efekty: odejmuje `30` pancerza (`armor_class = 3` i `4`) jednostkom z `global_shielded_units`, dezaktywuje `t_mage_heal_pulse`, `t_mage_beacon` oraz `t_shield_off`, a następnie **aktywuje `t_shield_on`**.

### Kryterium akceptacji:
- `t_shield_on` i `t_shield_off` nigdy nie są aktywne jednocześnie, a żaden trigger fali nie wywołuje `activate_trigger` na `t_shield_on`.
- Zabicie Imama przed Bramą Centralną zdejmuje tarczę niezależnie od obecności Imama w obozie `G2_Mages`.

---

## Etap 6A: Dezaktywacja garnizonów, detektorów i smyczy po zniszczeniu celu (`BUG-06`) [DONE / WDROŻONE]
**Oznaczenie trudności:** `[FLASH-SAFE]`  
**Modyfikowane pliki:** `horde_waves.py`, `horde_quests.py`, `horde_map.py`

### Cel i miejsce w kodzie:
1. W `horde_waves.py` zmień `add_guarded_camp_with_leash()`, aby zwracała krotkę `(t_spawn, t_leash, detect_triggers)`, i zapisz uchwyty wszystkich 10 obozów (4 Questy + 6 Settlementów) w słowniku `ctx["camp_leash_handles"][camp_key]`.
2. W `horde_quests.py` utwórz funkcję `deactivate_camp_handles(trig, handle_tuple)`, wyłączającą `t_spawn`, `t_leash` i wszystkie 4 `detect_triggers`, i wywołaj ją w `t_q1`, `t_q2`, `t_q3_unlock`, `t_q4` oraz w każdym z 6 `t_destroy` (`05_Settlement_Destroyed_*`).
3. Oczyść słownik `ctx` w `horde_map.py` i `horde_waves.py` z tymczasowych zmiennych pętlowych.

### Kryterium akceptacji:
- Zniszczenie każdego z 10 celów dezaktywuje jego `Garrison_Spawn_*`, `Garrison_Leash_*` oraz 4 triggery `Garrison_Detect_*`.

---

## Etap 6B: Korekta geometrii i czyszczenia wież Karawanseraju po ukończeniu Q1 (`BUG-09`) [DONE / WDROŻONE]
**Oznaczenie trudności:** `[FLASH-SAFE]`  
**Modyfikowane pliki:** `horde_quests.py`

### Cel i miejsce w kodzie:
W `horde_quests.py` w triggerze `06_Quest1_Build_Trade_Wall_And_Pop` (`t_q1`):
1. Przed pętlą budującą mur dodaj efekt `remove_object` usuwający obie wieże strażnicze `PlayerId.FIVE` wokół Karawanseraju:
   ```python
   safe_call(
       t_q1.new_effect.remove_object,
       source_player=PlayerId.FIVE,
       object_list_unit_id=BuildingInfo.GUARD_TOWER.ID,
       area_x1=145, area_y1=182, area_x2=165, area_y2=195,
   )
   ```
2. Przesuń linię budowanego muru `FORTIFIED_WALL` z `y = 188` na `y = 186`, a Baszty (`BuildingInfo.KEEP.ID`) z `y = 190` na `y = 184`.

### Kryterium akceptacji:
- Korytarz handlowy `y = 189..199` jest wolny od Baszt i poza zasięgiem wież P5 z Karawanseraju.

---

## Etap 6C: Uzupełnienie list nagród Q2/Q4 oraz stopniowanie Furii Settlementów (`Grade 1–3`) z użyciem `ENEMY_UNIT_REGISTRY` [DONE / WDROŻONE]
**Oznaczenie trudności:** `[FLASH-SAFE]`  
**Modyfikowane pliki:** `horde_quests.py`

### Cel i miejsce w kodzie:
1. W `horde_quests.py` zaimportuj z `horde_config.py` listy `PLAYER_RANGED_UNITS`, `PLAYER_CAVALRY_UNITS`, `PLAYER_INFANTRY_UNITS`, `PLAYER_PROD_BUILDINGS` i użyj ich w `t_q2` oraz `t_q4`.
2. W `t_q4` zmień docelowe HP Imama (`IMAM_UNIT_ID`) z `140` na `120` (`Operation.SET, 120`).
3. W `t_q1`, `t_q2`, `t_q3_unlock`, `t_q4` oraz w pętli `settlement_defs` wszystkie wzmocnienia Hordy wywołuj wyłącznie przez `add_enemy_combat_buff(trig, ai_players, hp_add=..., atk_add=...)` (opartą na `ENEMY_UNIT_REGISTRY`).
4. W `settlement_defs` uzależnij Furię Hordy i kontratak od klasy obozu (`grade`):
   - `Grade 1` (`G1_North`, `G1_East`): `hp_add = 8, atk_add = 1`, odwet: `8 Cavalier + 10 Pikeman`.
   - `Grade 2` (`G2_Snipers`, `G2_Mages`): `hp_add = 12, atk_add = 1`, odwet: `10 Cavalier + 12 Halberdier`.
   - `Grade 3` (`G3_North`, `G3_East`): `hp_add = 16, atk_add = 2`, odwet: `1 Żelazny Słoń + 12 Paladin + 14 Halberdier`.

### Kryterium akceptacji:
- Żaden bonus w `horde_quests.py` nie modyfikuje ataku Żelaznego Słonia (`1134`) ani Szakala (`441`).
- Nagroda `Q4` obejmuje `Siege Workshop`, a `Q2` obejmuje `Elite Steppe Lancer` i `Heavy Camel Rider`.

---

## Etap 7: Kompleksowy walidator strukturalny scenariusza (`test_horde_scenario.py`) [DONE / WDROŻONE — rozbudowane w R6–R8 do 26 testów]
**Oznaczenie trudności:** `[FLASH-SAFE]`  
**Modyfikowane pliki:** `test_horde_scenario.py`

### Cel i miejsce w kodzie:
Skrypt `test_horde_scenario.py` wykonuje automatyczną budowę scenariusza (jeśli plik wynikowy nie istnieje) oraz weryfikuje:
1. **Testy danych i algorytmów (`unittest`):**
   - Sprawdzenie, że każdy `unit_id` występujący w `CREATE_OBJECT` dla P5–P8 znajduje się w `ENEMY_UNIT_REGISTRY`.
   - Test `scale_comp_for_level` dla pustych kompozycji, kompozycji zerowych, wielokrotnej redukcji `diff < 0` oraz wszystkich `14 fal × 6 Settlementów × 5 poziomów`.
   - Test pełnej odwracalności delt HP i ataku w Sanktuarium Balansu zarówno matematycznie, jak i na skompilowanych efektach `MODIFY_ATTRIBUTE` z 8 triggerów `09_Diff_*`.
2. **Walidację wygenerowanego pliku binarnego po ponownym wczytaniu (`AoE2DEScenario.from_file(str(OUTPUT_SCENARIO))`):**
   - Dokładnie jeden początkowo aktywny `State_Diff_Lvl_0` (`enabled == 1`) i cztery nieaktywne (`enabled == 0`) oraz brak przestarzałych triggerów `Sanctuary_Unlocked` / `Close_Window` / `Relay2s`.
   - Wszystkie oczekiwane zegary fal `03_W{01..14}_{s_key}_Clock` mają `enabled == 1`, `looping == 0` oraz `timer == w_def.wave_sec` (bez pomijania brakujących zegarów).
   - Każdy wariant `Diff_{-2..+2}` (zarówno w Falach 1–14, jak i w Endless) ma na starcie `enabled == 0`, `looping == 0`, dokładnie jeden warunek `trigger_active` wskazujący na właściwy `State_Diff_Lvl_*`.
   - Wszystkie 6 bramek `03_Endless_Gate_{s_key}` mają `enabled == 0`, `looping == 1`, `timer == 330`.
   - **Asercja anty-regresyjna `BUG-01`:** Żaden z 8 triggerów `09_Diff_*` nie dotyka żadnego triggera `03_W*` ani `03_Endless*`.
   - Każdy z 6 triggerów `05_Settlement_Destroyed_{s_key}` dezaktywuje komplet przypisanych do niego zegarów fal, bramek Endless, wariantów oraz smyczy garnizonowej i spawnuje odwet na właściwej bramie kierunkowej.
   - `t_shield_on` i `t_shield_off` tworzą dwustanowy automat skończony.
   - Konfiguracja graczy AI P5–P8 (`human == False`, `lock_civ == True`, cywilizacje `VIKINGS/TURKS/SARACENS/PERSIANS`), domki startowe (`2` dla P1/P3/P4 i `6` dla P2) oraz bezpieczny Zegar Fali w Objectives (`0` efektów `DISPLAY_TIMER`, 169 banerów UI z `timer == 999999` i 168 przełączników co 30s).

### Kryterium akceptacji:
- `python test_horde_scenario.py` kończy się statusem `OK` (26/26 testów), a `ruff check .` zwraca `All checks passed!`.

---

## Etap 8: Aktualizacja dokumentacji `horda.md` oraz opisów w grze (`populate_ingame_scenario_descriptions`) [DONE / WDROŻONE]
**Oznaczenie trudności:** `[FLASH-SAFE]`  
**Modyfikowane pliki:** `horde_config.py`, `horda.md`

### Cel i miejsce w kodzie:
Zaktualizuj `horda.md` oraz teksty w `populate_ingame_scenario_descriptions()` (`horde_config.py`), uwzględniając:
1. **Rzeczywistą semantykę poziomów trudności w Sanktuarium Balansu (`6, 150`):**
   - **Poziom `-2` (Bardzo Łatwy):** celuje w `60%` liczebności bazowej (zachowując minimum 1 szt. dla wskazanych jednostek specjalnych i bossów, więc w małych grupach udział procentowy może być wyższy) oraz odejmuje dwukrotność delty HP (ok. `-30%` bazowego HP scenariusza dla jednostek ze skalowaniem HP).
   - **Poziom `-1` (Łatwy):** celuje w `80%` liczebności bazowej (z zachowaniem minimum 1 szt. dla specjalistów/bossów) oraz odejmuje pojedynczą deltę HP (ok. `-15%` bazowego HP scenariusza, min. `2` HP).
   - **Poziom `0` (Domyślny):** `100%` bazowej liczebności i bazowe statystyki.
   - **Poziom `+1` (Trudny):** `125%` liczebności bazowej oraz `+15 HP` i `+2 Ataku`.
   - **Poziom `+2` (Ekstremalny):** `150%` liczebności bazowej oraz `+30 HP` i `+4 Ataku`.
2. **Jawne wyjątki z bonusów HP i ataku (`ENEMY_UNIT_REGISTRY`):**
   - Wyjaśnij, że bonusy ataku dotyczą jednostek bojowych piechoty, jazdy, strzelców i artylerii, natomiast **Żelazny Słoń-Tank** (zawsze `3` dmg w jednostki, `+220` w budynki) oraz **Szakal Dywersyjny** (zawsze `2` dmg) otrzymują ze skalowania wyłącznie punkty życia (`HP`), a Tarany, Kamikaze i Arcymagowie mają stałe statystyki bazowe.
3. **Tabelę skumulowanej eskalacji czasowej (`20:00`, `45:00`, `55:00`) oraz rozbicie bonusów za Questy (`+36 HP, +4 Ataku`) i stopniowanej Furii za Settlementy (`Grade 1: +8 HP/+1 Atk`, `Grade 2: +12 HP/+1 Atk`, `Grade 3: +16 HP/+2 Atk`, łącznie `+72 HP, +8 Ataku`).**
4. **Informację, że pociski Moździerza Oblężniczego (`P6`) nie ścinają drzew wokół bram (`Blast Attack Level = 2`), a wycinanie lasu następuje wyłącznie w zapowiedzianych akcjach saperskich w Fali 9 (`6×11` kratek na północy) i Fali 12 (`11×6` kratek na wschodzie).**

### Kryterium akceptacji:
- Pełna zgodność wszystkich reguł i liczb między `horda.md`, `populate_ingame_scenario_descriptions()` oraz kodem źródłowym.

---

## Plan Naprawczy Po Audycie i Playteście v6.3 -> v6.7 (Etapy R1–R10)

- **Etap R1 `[FLASH-SAFE]` `[DONE / WDROŻONE]`:** Czyszczenie konfiguracji, usunięcie duplikatów `PLAYER_*` i `populate_ingame_scenario_descriptions`, usunięcie błędnego `object_list_unit_id` z `objects_in_area`, uszczelnienie `safe_call` i usunięcie `try...except` z `safe_modify_attribute`.
- **Etap R2 `[FLASH-SAFE]` `[DONE / WDROŻONE]`:** Unifikacja mutacji 6 archetypów w `01b` dla wszystkich `ai_players` (`P5–P8`), `TECH_BLOODLINES` dla wszystkich `ai_players` w `01d` (z korektą `-20 HP` dla Szakala) oraz `enforce_specialized_unit_caps` w `01d`, `01e`, `01f`.
- **Etap R3 `[FLASH-SAFE]` `[DONE / WDROŻONE]`:** Separacja spawnów i rozkazów `Szakale_EcoRaid` (`P7`) od `G2_Mages` (`BUG-11`), korekta smyczy `ring_inner=14, ring_outer=20` i odsunięcie spawnów fal 6 Settlementów poza promień smyczy (`BUG-17`), uzupełnienie `P7` w `02e`, pełny wóz handlowy i czyszczenie pasa muru w `Q1` oraz korekta tagu Fali 14.
- **Etap R4 `[ARGON/SONNET-REQUIRED]` `[DONE / WDROŻONE]`:** Przebudowa Sanktuarium Balansu — całkowite usunięcie blokad czasowych (`State_Sanctuary_Unlocked`, `03_W*_Close_Window`, `09_Diff_*_Relay2s`), odwrócony porządek topologiczny triggerów `09_Diff_*` oraz pełne skalowanie `Szakale_EcoRaid` i `Trade_Line_Attack` w wariantach fal (`BUG-12`).
- **Etap R5 `[FLASH-SAFE]` `[DONE / WDROŻONE]`:** Synchronizacja dokumentacji `horda.md`, `populate_ingame_scenario_descriptions` i komunikatów czatu z wartościami eskalacji z `BALANCE` (`+5/+9/+10 HP`) oraz rzeczywistymi współrzędnymi 6 Settlementów (`BUG-13`, `BUG-14`).
- **Etap R6 `[ARGON/SONNET-REQUIRED]` `[DONE / WDROŻONE]`:** Rozbudowa i uszczelnienie `test_horde_scenario.py` do 20/20 testów (weryfikacja `assertGreater` na kolekcjach `BUG-16`, realne ID `557`, pełny skan `CREATE_OBJECT` przeciwko `ENEMY_UNIT_REGISTRY`, testy geometrii separacji smyczy i spawnów P7, testy odblokowanego Sanktuarium i porządku topologicznego triggerów).
- **Etap R7 `[ARGON-HIGH AUDIT]` `[DONE / WDROŻONE]`:** Naprawa przepełnienia siatki spawnu do 11 kolumn (`dx = (idx % 11) - 5, dy = (idx // 11) - 5`), zwiększenie bufora polan spawnu do `radius=7` (z pełną ochroną 66 drzew północnej i 66 drzew wschodniej przesieki), korekta współrzędnych spawnu `G1_East` `(117, 178)`, odwetu Settlementów `(116, 114)` i wschodnich Saperów `(115, 140)` zapewniająca odległość Czebyszewa $> 20$ od wszystkich 10 smyczy obozowych (`BUG-20`), pełna unifikacja technologii `01d–01f` dla `P5–P8` z zamrożeniem prędkości Żelaznego Słonia po `Husbandry` (`BUG-21`), podział rajdów Szakali w Trybie Endless na dwie flanki `(52, 86) -> (54, 119)` i `(116, 162) -> (54, 170)` (`BUG-22`), naprawa martwej gałęzi `hasattr(trigger.new_effect, "move")` na `task_object(..., action_type=ActionType.MOVE)` (`BUG-24`), optymalizacja `test_horde_scenario.py` do jednokrotnego odczytu binarnego (~15s, 23/23 testów OK) oraz usunięcie martwych plików `split_into_modules.py` i `generate_horde_quests_scenario_monolith.bak` (`BUG-23`).
- **Etap R8 `[PLAYTEST + EXTERNAL AUDIT v6.5]` `[DONE / WDROŻONE]`:**
  1. **Wymuszenie AI i cywilizacji P5–P8 w pliku scenariusza (`horde_map.py`):** `human = False`, `lock_civ = True`, `allied_victory = True` oraz przypisanie `Civilization.VIKINGS` (P5), `TURKS` (P6), `SARACENS` (P7), `PERSIANS` (P8) wraz z `pm.set_diplomacy_teams(human_players, ai_players)`.
  2. **Poziom trudności AI `Extreme` w `horda.md` i instrukcjach w grze:** Zaktualizowano zalecenia lobby na `Ekstremalny (Extreme)`, aby jednostki AI działały bez błędów taktycznych.
  3. **Domki startowe dla P1–P4 (`horde_map.py`):** P1, P3 i P4 rozpoczynają grę z `2` wybudowanymi domkami ~5 kratek na północ od krawędzi TC (`(cx, cy - 7)`, `(cx + 3, cy - 7)`), a P2 rozpoczyna z `6` domkami (kompensacja 20 popu zajmowanego przez Feitorię w `0:00`).
  4. **Odporny na crashe Zegar Fali (`setup_wave_countdown_timer` w `horde_quests.py`):** Zbudowany bez użycia `display_timer` na 169 statycznych banerach UI w Objectives (`00_Wave_Timer_UI_*`, `order=110`, `timer=999999`) przełączanych co 30s przez 168 triggerów `00_Wave_Timer_Tick_*` wraz z ostrzeżeniami czatu na 1 min przed każdą falą.
  5. **Rozwiązanie kolizji rozkazów Szakali P7 z `02e_Push_Gate_Units_Deep_Into_Base` (`BUG-25`, `horde_waves.py`):** Wykluczenie `PlayerId.SEVEN` ze stref `02e` przy Bramie Północnej, Wschodniej i wyłomach leśnych (pozostawienie P7 wyłącznie w Bramie Centralnej) oraz skierowanie Szakali Endless bezpośrednio w strefy ekonomiczne `(32, 118)` (P3 TC) i `(76, 172)` (P4 TC).
  6. **Normalizacja HP Żelaznego Słonia po `Bloodlines` (`BUG-26`, `horde_waves.py`):** Odjęcie `20 HP` (`Operation.SUBTRACT, 20`) dla `ELITE_BATTLE_ELEPHANT_ID` w `01d_AI_Techs_Feudal_8m30s` dla wszystkich `ai_players` oraz egzekwowanie zasięgu Snajpera (`19`) i prędkości Arcymaga (`0.78`) w `enforce_specialized_unit_caps`.
  7. **Rozszerzenie list `PLAYER_*` o jednostki unikalne i regionalne (`horde_config.py`), kierunkowe spawny odwetów Settlementów (`05_Settlement_Destroyed_*` w `horde_quests.py`) oraz wzmocnienie walidatora `test_horde_scenario.py` do 26/26 testów.**
- **Etap R9 `[PLAYTEST + DUAL AUDIT v6.6]` `[DONE / WDROŻONE]`:**
  1. **Naprawa błędów geometrycznych, wodnych i kolizji spawnu z budynkami (`horde_map.py`, `horde_waves.py`):**
     - Przeniesienie spawnu fal `G3_East` z `(136, 82)` na `(156, 152)` (na południe od grzbietu skalnego `(124, 134)..(158, 134)`) ze skierowaniem na Bramę Wschodnią `(104, 162)` -> `(68, 162)` oraz polaną `mark_no_trees(156, 152, radius=7)`.
     - Eliminacja kolizji `Garrison_Spawn_*` z budynkami i wieżami wszystkich 10 obozów poprzez przekazanie `ctx["occupied_tiles"]` (zawierającego `grid.occupied_tiles` oraz kafelki `TERRAIN_WATER`) i dedykowaną funkcję `add_garrison_spawn_effect` dobierającą wolne kafelki w pierścieniach `r = 3..12` wokół `(cx, cy + 2)` wewnątrz `ring_inner = 14`.
     - Korekta pozycji północno-wschodniej wieży `G2_Snipers (68, 34)` z offsetu `(9, -9)` (w rzece na `77, 25`) na `(5, -9)` (`73, 25` — 100% na suchym lądzie).
     - Zmiana właściciela garnizonu i smyczy `Quest4_BloodAltar` `(105, 20)` z `PlayerId.EIGHT` na `PlayerId.SEVEN`.
  2. **Mechanika rozgrywki, balans fal i czytelność taktyczna (`horde_config.py`, `horde_waves.py`, `horde_quests.py`):**
     - Dodanie efektu `kill_object` (`collapse_camp_buildings` w `cx ± 14, cy ± 14`) zawalającego poboczne wieże, zamki i budynki koszarowe po zniszczeniu rdzenia w `t_q2`, `t_q3_unlock`, `t_q4` oraz 6 triggerach `05_Settlement_Destroyed_{s_key}`.
     - Wczesne zaangażowanie Bramy Centralnej P1 w Fali 2 (`5x Scout Cavalry + 6x Archer`) i Fali 3 (`6x Knight + 1x Battering Ram`) dla `G2_Mages` oraz zwiększenie prędkości Tanka (`0.52 -> 0.72`) i Moździerza (`0.42 -> 0.58`).
     - Nowa gradacja nagród i Furii Settlementów (`G1`: `+700F/+700G`, `+5 HP / +0 Atk`; `G2`: `+1000F/+1000G`, `+10 HP / +1 Atk`; `G3`: `+1500F/+1500G`, `+15 HP / +2 Atk`) oraz złagodzenie Biegu 3 eskalacji (`55:00+`: `+6 HP i +1 Ataku`, łącznie `+20 HP i +3 Ataku` co 5 min).
     - Zmiana celu `Trade_Line_Attack` na `(96, 194)`, dodanie dwóch 2-kratkowych otworów wypadowych (`x = 122..123, 170..171`) w murze `Q1` na `y = 186` z basztami `KEEP` na `x = {115, 122, 145, 160, 170, 190}`, zastąpienie jednostek P5 w wyłomach saperskich jednostkami P6 (`ELITE_JANISSARY`, `ARBALESTER`) oraz wyśrodkowanie strefy Aury Arcymaga (`promień 18`) wokół `(110, 114)` (`x = 92..128, y = 96..132`).
  3. **Ulepszenia UI, listy jednostek DE i asercje antykolizyjne (`horde_config.py`, `horde_waves.py`, `horde_quests.py`, `test_horde_scenario.py`, `horda.md`):**
     - Uzupełnienie `set_as_objective` o `description` i `display_as_objective`, dynamiczny nagłówek trudności (`order = 109`) na `State_Diff_Lvl_{M2, M1, 0, P1, P2}` (zamiast statycznego `00_Obj_Balance_Info`) oraz doprecyzowane etykiety `G2_Snipers` i `G3_East`.
     - Rozszerzenie list `PLAYER_*` (m.in. `Janissary`, `Arambai`, `Chakram Thrower`, `Ratha`, `Savar`, `War Elephant`, `Shrivamsha Rider`, `Camel Scout`, `Serjeant`, `Flemish Militia`, `Donjon`) i dodanie `+12%` prędkości dla konnych strzelców (`PLAYER_MOUNTED_RANGED_UNITS`) w `Q2`.
     - Wymuszenie świeżej kompilacji w `get_compiled_scenario()` oraz twardych asercji antykolizyjnych (0 budynków i 0 jednostek lądowych na `TERRAIN_WATER`, 0 kolizji spawnu z budynkami i drzewami) w `test_horde_scenario.py`.
- **Etap R10 `[RED TEAMING v6.7]` `[DONE / WDROŻONE]`:**
  1. **Ochrona obozów przed snajpieniem trebuszami (`horde_waves.py`):** `detect_radius: int = 20` w `add_guarded_camp_with_leash` (`14` dla `Quest1_Caravan`, `20` dla pozostałych 9 obozów) oraz skrócenie timera smyczy `Garrison_Leash_*` z `3s` na `2s`.
  2. **Ochrona polan spawnu przed zamurowaniem (`horde_waves.py`):** pre-spawn `kill_object` (`ObjectType.BUILDING`) dla `P1–P4` na `spawn_x ± 6, spawn_y ± 6` dla zewnętrznych spawnów (`spawn_x > 105 or spawn_y < 96`), z ograniczeniem `y2 <= 182` dla południowo-wschodnich spawnów (`G1_East`, `Trade_Line_Attack`) chroniącym baszty i Mur Handlowy Q1 (`y=183..186`).
  3. **Odporność na konwersję i cisza na czacie (`horde_waves.py`):** `TECH_FAITH` dla wszystkich `ai_players` (`P5–P8`) w `01e_AI_Techs_Castle_18m` (`1080s`) oraz zmiana interwału flary Arcymaga w `02c_Mage_Visual_Flare_Beacon_8s` z `8s` na `20s`.
  4. **Signature Waves i uzupełnienie `Q2` (`horde_config.py`, `test_horde_scenario.py`):** Fala 7 (*Pancerna Szarża*: `18x Cav` w `G2_Mages`, `16x Cav + 2x Siege Ram` w `G3_North`), Fala 10 (*Noc Szakali*: `22` Szakali), Fala 11 (*Nawałnica Artylerii i Snajperów*: `8x Jan + 4x S.Onag` w `G2_Snipers`, `4x S.Onag` w `G3_East`), Fala 13 (*Straż Przednia Tytanów*: `3x Imam` w `G2_Mages`, po `6x Ele` w `G3_North` i `G3_East`); dopisanie `WAR_WAGON`, `ELITE_WAR_WAGON`, `GENITOUR`, `ELITE_GENITOUR` do `PLAYER_MOUNTED_RANGED_UNITS`; rozszerzenie walidatora `test_horde_scenario.py` do **27/27 testów OK**.
- **Etap R11 `[ROZWÓJ v7.0]` `[DONE / WDROŻONE]`:**
  1. **Zamknięcie uwag `v6.7`:** opcjonalny `output_path` w `build_horde_scenario(output_path=None) -> Path` (`generate_horde_quests_scenario.py`) oraz `detect_y2_max=191` dla `Quest1_Caravan` (`horde_waves.py`).
  2. **Finałowy Boss Fight „Ostatni Szturm Wielkiego Chana” (`07a -> 07b`):** `FINAL_BOSS_HERO_ID = UnitInfo.SUBOTAI.ID` (`698`, `3500 HP`, `45` atk `cl=3`, pancerz `8/10`, speed `1.35`) w `ENEMY_UNIT_REGISTRY` (`29` jednostek) i `01b`; po upadku 6 Settlementów `07a` gasi eskalację i Endless, odsłania `(104, 114)`/`(116, 114)`, spawnuje Bossa z eskortą przed Bramą Centralną i aktywuje `07b_Victory_Final_Boss_Defeated`.
  3. **Dwuetapowe `Q2` i `Q4`:** `Q2` otrzymuje `2x Bombard Tower` osłaniające Uniwersytet (`06_Quest2_Shield_Loop` + `06_Quest2_Batteries_Down`), `1x` Onager w garnizonie oraz `2x Bombard Cannon` (`P3`) + `MAP_REVEALER` na `G2_Snipers`; `Q4` przechodzi w `Stage1` (`RELIC` na `(105, 20)` + 30s kontratak `P7`) -> `Stage2` (dotychczasowe bonusy + `MONASTERY` `P1` na `(58, 152)` oraz `2x MONK` `P1` na `(58, 155)`).
  4. **Posterunek Kwatermistrza `P2` `(20, 162)` i dwa Map PoI:** `UnitInfo.KING` `P2` na `(17, 162)` + flagi Mil/Eco z wspólnym cooldownem `240s` (`4x Elite Conquistador + 2x Bombard Cannon` na `(54, 149)` lub `+300 F/W/G` + naprawa Twierdzy `+500 HP`); PoI 1 `(22, 74)` (`2x Capped Ram + 2x Petard + 200W/G`) oraz PoI 2 `(138, 174)` (`+350F/G + reveal Q1`); pełna walidacja **28/28 testów OK**.

---

## Opcjonalny Backlog R&D na przyszłość (`v7.1+`)

* **Zastąpienie 169-etapowej drabinki `00_Wave_Timer_UI_*` natywnym skryptem XS (`XsManager`) lub pojedynczym licznikiem zmiennych (`Variable`)**, jeśli przyszłe wersje `AoE2ScenarioParser` i silnika DE udostępnią stabilne API tekstowe bez ryzyka crasha `display_timer`.
* **Zrealizowane kierunki z audytu Red Teaming (`v7.0`):**
  1. `[WDROŻONE w Etapie R11 / v7.0]` *Dwuetapowy Q2* (`2x Bombard Tower` + pętla tarczy Uniwersytetu + `2x Bombard Cannon` `P3` i wywiad nad `G2_Snipers`).
  2. `[WDROŻONE w Etapie R11 / v7.0]` *Dwuetapowy Q4* (`RELIC` w ruinach Krwawego Ołtarza + 30s Krwawy Odwet Zakonu `P7` + budowa `MONASTERY` i `2x MONK` `P1` w Twierdzy).
  3. `[WDROŻONE w Etapie R11 / v7.0]` *Zdarzenia eksploracyjne na mapie* (`PoI 1: Obóz Inżynierów (22, 74)` oraz `PoI 2: Zaginiona Karawana (138, 174)`).
  4. `[WDROŻONE w Etapie R11 / v7.0]` *Finałowy Boss Fight po upadku 6 Settlementów (`Wielki Chan Subotai`) oraz aktywny Posterunek Kwatermistrza P2 `(20, 162)`*.

---

## Plan Wdrożeniowy v7.0.1 (Etap R12 — Poprawki po potrójnym audycie Opus / Sonnet / GPT Sol) [DONE / WDROŻONE]

1. **`[KRYTYCZNY]` Separacja spawnu Finałowego Bossa (`07a`), 45-sekundowe ostrzeżenie na powrót armii i dwustopniowe potwierdzenie spawnu (`07b -> 07c`):**
   - Rozbicie `07a` na `07a_All_Settlements_Destroyed_Boss_Warning` (ogłasza alarm, wyłącza eskalację/Endless, czyści `kill_object` budynki graczy w `116±6, 114±6` i uruchamia 45-sekundowy timer, dając armii graczy czas na powrót zza rzeki oraz pozwalając wygasnąć ostatniemu kontratakowi Settlementu) -> `07b_Spawn_Final_Boss_Wave` (`timer=45`: spawnuje Chana `P8` i jego gwardię na `(116, 114)` oraz 2 Arcymagów `P7` na osobnych współrzędnych `(118, 122)` bez kolizji `idx=0`).
   - Dodanie triggera pośredniego `07c_Confirm_Boss_Spawned` (`objects_in_area` dla `FINAL_BOSS_HERO_ID >= 1` bez inwersji), który dopiero po potwierdzeniu fizycznej obecności żywego Subotaia na mapie aktywuje trigger zwycięstwa `07d_Victory_Final_Boss_Defeated` (`inverted=True`). Eliminuje to ryzyko fałszywego zwycięstwa.
   - Zmniejszenie prędkości `FINAL_BOSS_HERO_ID` z `1.35` na **`0.85`**, aby Wielki Chan maszerował w szyku ze swoimi Żelaznymi Słoniami (`0.72`), zamiast wybiegać 40 sekund przed eskortę.

2. **`[KRYTYCZNY]` Naprawa pętli odnowienia `240s` Kwatermistrza P2 (`looping=True`) oraz filtr `UnitInfo.KING.ID`:**
   - Zmiana `06d_P2_QM_Cooldown_240s` z `looping=False` na **`looping=True`** (w silniku Genie jednorazowy trigger `looping=False` po pierwszym osiągnięciu `240s` nie zeruje wewnętrznego licznika przy ponownym `activate_trigger`, co dawałoby `0s` cooldownu przy drugim i kolejnych użyciach; trigger `looping=True` z efektem autodezaktywacji poprawnie resetuje zegar przy każdym cyklu).
   - Dodanie filtra `object_list=UnitInfo.KING.ID` w warunkach `objects_in_area` oraz `object_list_unit_id=UnitInfo.KING.ID` w efektach `teleport_object` dla `06d_P2_QM_Military_Drop` i `06d_P2_QM_Eco_Drop` (tylko Król-Kwatermistrz P2 może aktywować rozkazy).
   - Odróżnienie wizualne obu flag Kwatermistrza (np. różne ID flag/posągów na `(20, 158)` i `(20, 166)`).

3. **`[WYSOKI]` Bramka czasowa `10:00` (`timer=600`) dla Kwatermistrza P2 i `PoI 1` (ochrona wczesnej gry przed jednostkami z Imperium w `0:10`):**
   - Na starcie gry triggery `06d_P2_QM_Military_Drop`, `06d_P2_QM_Eco_Drop` oraz `06e_PoI1_Engineers_P1..P4` są nieaktywne (`enabled=False`).
   - Nowy trigger `06d_Unlock_Quartermaster_And_PoI1_10m` (`timer=600`, po Fali 1) aktywuje Posterunek Kwatermistrza P2 oraz Obóz Inżynierów `PoI 1` i informuje graczy na czacie.

4. **`[WYSOKI]` Naprawa geometrii `PoI 1` (wyprowadzenie z wnętrza lasu `(20, 74)`) i `PoI 2`:**
   - Przesunięcie `PoI 1` z `(22, 74)` (gdzie polana `r=4` była zamknięta wewnątrz kępy `FOREST_PINE (20, 74)` o `r=7.0`) na otwarty teren przed lasem: **`(30, 76)`**.
   - Przesunięcie `PoI 2` z `(138, 174)` na **`(128, 174)`** (poza pierścień smyczy `Q1` i z dala od detektora `G1_East`).

5. **`[WYSOKI]` Rozsunięcie współrzędnych `create_object` dla wielojednostkowych nagród (brak nakładania jednostek na jednym kafelku):**
   - Rozłożenie spawnowanych jednostek na sąsiednie kafelki `(x + dx, y + dy)` dla: zrzutu Kwatermistrza P2 wokół `(54, 149)` (6 jednostek na 6 różnych polach), nagrody `Q2` wokół `(28, 36)` (2 Kolubryny na `(27, 36)` i `(29, 36)`), nagrody `Q4` (2 Mnichy na `(57, 155)` i `(59, 155)`) oraz `PoI 1` wokół `(30, 76)` (4 jednostki na 4 różnych polach).

6. **`[ŚREDNI]` Dopracowanie `Q2` i `Q4` oraz ochrona placu `(58, 152)`:**
   - W `Q2`: włączenie pętli `06_Quest2_Shield_Loop` dopiero po obudzeniu garnizonu `Q2` oraz dopisanie w etykiecie Objectives informacji: `"Q2: Klif Artylerii (zniszcz 2 Baszty Bombardowe, by zdjac tarcze Uniwersytetu)"`.
   - W `Q4`: zastąpienie w kontrataku `4x HUSSAR_ID` (będących osłabionymi Szakalami z atakiem 2) przez `4x UnitInfo.ELITE_STEPPE_LANCER.ID`, postawienie wizualnych flag granicznych na `(58, 152)` oraz dodanie `kill_object` (`ObjectType.BUILDING` dla `P1–P4` w `56..60, 150..154`) tuż przed postawieniem Wielkiego Klasztoru.

7. **`[ŚREDNI]` Ograniczenie naprawy budynków Kwatermistrza P2 (brak overhealu Feitorii) i uwzględnienie Muru Handlowego `Q1`:**
   - Użycie bezpiecznego leczenia dla murów/wież (oraz objęcie pasu Muru Handlowego `105..199, 183..187`) bez sztucznego pompowania HP Feitorii ponad jej limit.

8. **`[ŚREDNI]` Rozszerzenie walidatora w `test_horde_scenario.py`:**
   - Dodanie weryfikacji unikalności współrzędnych `CREATE_OBJECT` w obrębie każdego triggera, sprawdzenie pełnego footprintu `3×3` Klasztoru `Q4` na `(58, 152)` oraz ponowne wczytanie pliku wygenerowanego do `TemporaryDirectory` przez `AoE2DEScenario.from_file()`.

---

## Plan Wdrożeniowy v7.0.2 (Etap R13 — Pełna izolacja komnat, 3-poziomowy Kwatermistrz P2, Objectives TL;DR, PoI 3 i Tarcza Gwardii Bossa) [DONE / WDROŻONE]

1. **Pełna izolacja Sanktuarium Balansu P1 `(4, 138)` i Kwatermistrza P2 `(4, 164)` + pas leśny (`horde_map.py`, `horde_waves.py`, `horde_quests.py`):**
   - Przeniesienie obu komnat na samą zachodnią krawędź mapy (`x=1..7`): wnętrza `ROAD` (`2..6 × 134..142` oraz `2..6 × 160..168`), szczelne obwody z klifów `ROCK_CLIFF_ID` bez luk, stałe `MAP_REVEALER` dla `P1–P4` oraz nieprzebrana ściana dębów `TREE_OAK_ID` na `x=8..13, y=128..176` i `x=1..13, y=144..158`.
2. **Trójstopniowe skalowanie Kwatermistrza P2 (`10–20m`, `20–30m`, `30m+`) (`horde_quests.py`):**
   - Progi `T1` (`4x Conquistador + 1x Mangonel` lub `+125F/+125W/+100G` bez naprawy murów), `T2` w `1200s` (`4x Conquistador + 2x Bombard Cannon` lub `+200 F/W/G + 250 HP`) i `T3` w `1800s` (`6x Elite Conquistador + 2x Bombard Cannon + 2x Siege Ram` lub `+300 F/W/G + 500 HP`) ze wspólnym pętlowym cooldownem `240s` (`looping=True` z autodezaktywacją), filtrem `UnitInfo.KING.ID` i `teleport_object` + `stop_object`.
3. **Naprawa zakładki `Objectives` w oknie dialogowym gry (`horde_quests.py`, `horde_config.py`):**
   - Utworzenie 4 triggerów `00_TLDR_Modal_1..4` (`timer=999999`, `display_as_objective=1`, `display_on_screen=0`, `order=210..207`) widocznych na górze zakładki `Objectives` po otwarciu okna dialogowego bez zaśmiecania stałego HUD-u, oraz umieszczenie bloku `TL;DR` również na początku `hints`.
4. **Domknięcie opcjonalnych usprawnień z backlogu (`horde_map.py`, `horde_quests.py`):**
   - `PoI 3: Kamień Wędrowca i Zwiadowcy` na `(64, 88)` (`06e_PoI3_Scout_P1..P4` -> `2x Light Cavalry`, `+150S/+150G` dla `P1–P4`, `MAP_REVEALER` na bród `(122, 62)`).
   - `07b_Boss_Elephant_Guard_Heal` (`+120 HP/3s` dopóki żyje `≥1` `ELITE_BATTLE_ELEPHANT_ID` `P8`) i `07b_Boss_Elephants_Slain_Disable_Heal`.
   - Komunikat czatu z flarą `(28, 30)` w `Garrison_Spawn_Quest2_SniperCliff` oraz czat Sanktuarium `09_Diff_*` dla wszystkich 4 graczy.
5. **Weryfikacja 8-kierunkowego BFS izolacji komnat w `test_horde_scenario.py` (`29/29 testów OK`):**
   - Walidacja szczelności obu komnat flood-fillem `8-way BFS` (dokładnie `45` osiągalnych pól wewnątrz każdej z nich), obsadzenia pasa leśnego, wszystkich progów Kwatermistrza P2, `00_TLDR_Modal_1..4`, `PoI 3` oraz regeneracji Bossa.

---

## Plan Wdrożeniowy v7.0.3 (Etap R14 — Uszczelnienie detektorów, rebalans i 3-bramowy Boss Fight) [DONE / WDROŻONE]

1. **Rozłączenie detektorów `PoI` od garnizonów oraz filtr `ObjectType.MILITARY` (`horde_map.py`, `horde_waves.py`, `horde_quests.py`):**
   - Przeniesiono `PoI 2 (Zaginiona Karawana)` z `(128, 174)` na `(124, 178)` oraz `PoI 3 (Kamień Wędrowca i Zwiadowcy)` z `(64, 88)` na `(50, 90)`; wszystkie 3 detektory `PoI 1–3` używają promienia `3` (`PoI 1`: `27..33, 73..79`, `PoI 2`: `121..127, 175..181`, `PoI 3`: `47..53, 87..93`), dzięki czemu żaden detektor `PoI` nie przecina detektorów garnizonów obozowych.
   - W `add_guarded_camp_with_leash` dodano filtr `object_type=ObjectType.MILITARY` i jednolity próg `quantity=1` dla `P1–P4` (eliminacja ryzyka obudzenia obozu przez `MAP_REVEALER`).
   - W `06_Quest2_Shield_Loop` dodano `object_type=ObjectType.BUILDING` do `heal_object`, a w `06d_P2_QM_Eco_T2/T3` zmieniono drugi prostokąt leczenia Muru Handlowego P4 na `(111..199, 183..187)` (brak nakładania na `(0..110, 95..199)`).
2. **Rebalans Tarczy Arcymaga, `Q3`, Eskalacji, Szakali, Palisad, Furii i Wyłomów (`horde_config.py`, `horde_waves.py`, `horde_quests.py`):**
   - Tarcza Arcymaga: `+8/+8` pancerza zamiast `+30/+30`; `UnitInfo.ELITE_MAMELUKE.ID` w rejestrze `base_hp=100` (`hp_delta_down=15`, `-30` na `-2`).
   - Skarbiec `Q3`: pasywny dochód skorygowany na `+100F, +100W, +90G, +20S` co `60s` dla każdego `P1–P4`.
   - Eskalacja czasowa: Bieg 2 (`45:00+`) `+9 HP, +0 Atk`, Bieg 3 (`55:00+`) `+6 HP, +1 Atk` (`+19` Ataku w `80:00` / `+17` w F14 `78:30`); atak Szakala podniesiony z `2` do `7`; bonus Słonia przeciw budynkom zmniejszony z `+220` na `+140`; palisady i bramy palisadowe `P1–P4` wzmocnione o `+600 HP` w `01_Init`.
   - Furia Settlementów wzmocniona do `Grade 1: +8 HP, +1 Atk`, `Grade 2: +14 HP, +1 Atk`, `Grade 3: +20 HP, +2 Atk`.
   - Wyprzedzenie alarmów saperskich wydłużone z `15s` do `45s` (`3015s` = `50:15` oraz `4005s` = `66:45`).
3. **Wzmocnienie i uszczelnienie Finałowego Boss Fightu (`horde_config.py`, `horde_quests.py`):**
   - `setup_wave_countdown_timer` zwraca `(wave_timer_triggers, t_boss_banner)`; `07a` zatrzymuje wszystkie triggery zegara fal, przełącza nagłówek na `00_Wave_Timer_Boss_Banner` i daje `timer=60` sekund na powrót armii.
   - `FINAL_BOSS_HERO_ID` (`Subotai`) wzmocniony do `4500 HP`, a jego Tarcza Gwardii Słoni w `07b_Boss_Elephant_Guard_Heal` do `+180 HP / 3s` przy ograniczeniu strefy warunku Słoni `P8` w `07b_Boss_Elephant_Guard_Heal` i `07b_Boss_Elephants_Slain_Disable_Heal` do obszaru `(40, 90, 135, 175)`.
   - `07b_Spawn_Final_Boss_Wave` uderza jednocześnie na 3 bramy: Centralna `(116, 114) -> (54, 146)` (`1x Subotai, 6x Iron Elephant, 16x Paladin, 4x Siege Ram` + `2x Imam P7` z `(118, 122)`), Północna `(68, 60) -> (48, 136)` oraz Wschodnia `(116, 162) -> (68, 152)` (po `10x Paladin, 10x Heavy Cav Archer, 2x Siege Ram`).
4. **Rozszerzenie walidacji (`test_horde_scenario.py` — `30/30 testów OK`) oraz aktualizacja kompletu dokumentacji (`v7.0.3`).**

---

## Plan Wdrożeniowy v7.0.4 (Etap R15 — Wnioski z 62-minutowego playtestu co-op 2026-11-16) [DONE / WDROŻONE]

1. **Rozrzedzenie Fal F7–F14, Tryb Endless co `600 s` i 2-minutowe ostrzeżenia o Wyłomach (`horde_config.py`, `horde_waves.py`, `horde_quests.py`):**
   - Wydłużenie harmonogramu F7–F14 (`40:30, 47:00, 54:00, 61:00, 68:30, 76:00, 84:00, 92:00`), ustawienie Trybu Endless na start w `102:00` (`6120 s`) co `600 s` (`10` min) i rozszerzenie Zegara Fal `00_Wave_Timer_*` (`205` banerów UI + `204` przełączniki).
   - Dodanie wczesnych alarmów saperskich `120 s` przed wyłomem (`03_W09_Forest_Breach_North_Warn_2m` w `3120 s` z flarą `78, 95` oraz `03_W12_Forest_Breach_East_Warn_2m` w `4440 s` z flarą `109, 140`, deaktywowanych po zniszczeniu `G2_Snipers`) oraz przesunięcie drugiego ostrzeżenia z pre-spawnem na `30 s` przed wycinką (`3210 s` i `4530 s`).
2. **Naprawa i Twardy Limit (`65:30`) Eskalacji Czasowej + Przesunięcie Fazowe Anty-OOS (`horde_config.py`, `horde_waves.py`):**
   - Zmiana interwału `02e_Push_Gate_Units_Deep_Into_Base` z `15 s` na `17 s` i przesunięcie startu Biegów Eskalacji o `+17 s` (`1217 s`, `2117 s`, `3317 s`).
   - Rozłączenie pętli eskalacji (`04c` wyłącza `04b`, `04e` wyłącza `04d`) i dodanie `04g_Cap_All_Time_Escalation_At_65m` (`3930 s` / `65:30`), który wyłącza `04b`, `04d`, `04f` na stałym pułapie `+67 HP, +9 Ataku`.
3. **Rebalans Moździerza (`Glass Cannon` + spowolnione pociski `3.2`) bez zmniejszania liczebności (`horde_config.py`, `horde_waves.py`):**
   - Zachowanie pełnej liczby `SIEGE_ONAGER_ID` we wszystkich falach (`8` szt. w Fali 11), zmiana w `ENEMY_UNIT_REGISTRY` (`base_hp=70`, `hp_delta_up=10`, `hp_delta_down=15`, `scales_hp=False`, `scales_atk=False`, `attack_class=None`), ustawienie w `01b` `HP=70`, pancerza `0/3` i prędkości pocisków `ONAGER_PROJECTILE_IDS` (`551, 552, 369, 468`) na `3.2` dla `P6` i `P8`.
4. **Lokalna Aura Imama (`+8/+8` wyłącznie dla `P7` i leczenie `+25 HP/3s`) (`horde_config.py`, `horde_waves.py`):**
   - Ograniczenie pancerza `+8/-8` w `02a`/`02d` wyłącznie do `PlayerId.SEVEN` (bez globalnego buffa dla `P5, P6, P8`) oraz wzmocnienie leczenia obszarowego w `02b` z `15` na `25 HP/3s`.
5. **Rozszerzenie `test_horde_scenario.py` (`31/31 testów OK`) oraz pełna synchronizacja dokumentacji i dodanie empirycznej telemetrii z playtestu 2026-11-16 do `SCENARIO_DOSSIER.md` i `BALANCE_DOSSIER.md`.**

---

## Plan Wdrożeniowy v7.0.5 (Etap R16 — Finalny szlif przed meczem rewanżowym po audycie Opus 5.5 / Sonnet 5.5 / GPT 5.6 Sol) [DONE / WDROŻONE]

1. **Powiadomienia Kwatermistrza P2 (`240s`) i Skalowanie Wyłomów Saperskich `F9`/`F12` (`horde_waves.py`, `horde_quests.py`):**
   - W `06d_P2_QM_Cooldown_T1..T3_240s` dodano flarę na `(4, 164)`, sygnał dźwiękowy `Play_Tribute_Received` dla `PlayerId.TWO` oraz wyróżniony komunikat czatu `[KWATERMISTRZ P2 - GOTOWY!]`.
   - Rozbito spawny jednostek obu wyłomów (`03_W09_Forest_Breach_North_Warn/_Execute` oraz `03_W12_Forest_Breach_East_Warn/_Execute`) na 5 wariantów `_Diff_{M2..P2}` przez `scale_comp_for_level` (20 wariantów podpiętych pod dezaktywację po zburzeniu `G2_Snipers`).
2. **Odciążenie Fali 12 na Wschodzie (przesunięcie 3. Rajdu Handlowego z `F12` do `F13`) (`horde_config.py`, `horde_waves.py`):**
   - Przeniesiono 3. Rajd Handlowy (`39` jedn.: `3x Siege Ram, 18x Paladin, 18x Heavy Cav Archer`) z Fali 12 (`4560 s`) do Fali 13 (`5040 s`); rajdy wypadają teraz w falach `F8, F10, F13, F14` i `Endless`.
3. **Arytmetyczne rozdzielenie timerów `02e`, `01d–01f` i `04c`/`04e` (`horde_config.py`, `horde_waves.py`):**
   - Ustawiono `02e_Push_Gate_Units_Deep_Into_Base` jako `enabled=False` ze startem w `t=11s` przez `02e_Start_Push_Loop_At_11s` (odpalenia w sekundach $11 + 17k$ — zero kolizji z falami aż do 192. minuty gry).
   - Przesunięto badania AI (`01d–01f`) o `+23 s` na `533 s`, `1103 s`, `2093 s` oraz przełączniki Biegów Eskalacji `04c`/`04e` o `+1 s` na `2118 s` i `3318 s`.
4. **Dopracowanie Finałowego Boss Fightu i Wskazówek Strategicznych (`horde_config.py`, `horde_quests.py`, `horda.md`, `PRZEWODNIK_GRACZA.md`):**
   - Dodano `07a_Reset_Mage_Shield_If_Active` (zdejmujący aktywną tarczę `+8/+8` z `P7` jeśli `02d` było aktywne), wyłączono triggery aury Imama (`02a–02d`) w `07a`, zdjęto połowę Furii Settlementów z `P8` (`-42 HP, -4 Ataku`) oraz rozszerzono strefę detekcji żywych Słoni Bossa w `07b_Boss_Elephant_Guard_Heal` i `07b_Boss_Elephants_Slain_Disable_Heal` z `(40, 90, 135, 175)` na `(15, 85, 140, 185)`.
   - Dopisano rekomendowaną kolejność celów wypraw (`Q1 -> Q3 -> G2 Akademia/Klasztor -> najbliższe G1 na koniec`) oraz adnotację w `SCENARIO_DOSSIER.md` i `GEMINI.md` o celowym auto-deployu `OUTPUT_SCENARIO`.
5. **Weryfikacja (`test_horde_scenario.py` — `32/32` testów OK, `ruff check .` — `All checks passed!`) oraz pełna synchronizacja wszystkich 7 plików dokumentacji do `v7.0.5`.**

---

## Backlog Rozwojowy v7.1 — Pakiet „Wywiad, Front i Odciążenie” `[DONE / WDROŻONE w v7.2.0 / Etap R18]`
**Status:** `[DONE / WDROŻONE]` *(zrealizowano w `v7.2.0 / Etap R18` dla wszystkich trzech wariantów `4P`, `3P`, `2P`; `1235` triggerów w `4P`, `1227` w `3P`, `1218` w `2P`, `7` zmiennych scenariusza)*  
**Szacowany przyrost triggerów:** `+105..135` triggerów (łącznie `~1170–1200` triggerów, `+3..6` aktywnych pętli).

### Założenia techniczne i budżet faz timerów (wspólne dla v7.1):
- **Łańcuch losujący `Chance` + zmienne (`AoE2ScenarioParser 0.9.8`):** potwierdzony round-trip `tm.add_variable()`, `new_condition.chance(quantity=...)`, `new_condition.variable_value(variable=..., comparison=Comparison.*, quantity=...)` oraz `new_effect.change_variable(variable=..., operation=Operation.*, quantity=...)`. Ponieważ silnik Genie ewaluuje `Chance` w każdym ticku aktywnego triggera, losowanie 1 z 3 bram musi działać jako **1-tickowa kaskada w kolejności ID** (`T1 < T2 < T3`): `T1` (`var==0` + `chance(33) -> var=1`), `T2` (`var==0` + `chance(50) -> var=2`), `T3` (`var==0`, 100% fallback `-> var=3`), z wzajemną dezaktywacją braci.
- **Separacja faz timerów (poza siatką `:00/:30` i `11 + 17k` z `02e`):**
  - Zapowiedź Głównego Uderzenia: `w_sec - 83` (`-1:23` przed falą; zweryfikowane `0` kolizji z `11 + 17k` dla wszystkich fal F5–F14 oraz brak kolizji z alarmami saperskimi `-120s/-30s`).
  - Spawn Kuriera Chana: `w_sec + 47` (`0` kolizji z `11 + 17k`, `:00/:30` i technologiami AI `+23s`).
  - Alerty Przeciążenia Bramy: startery jednorazowe `5s / 7s / 9s` (Północ / Centralna / Wschód) uruchamiające pętle co `11s` (lub `13s`) z cooldownem `61s`.
  - Autopilot Kwatermistrza P2: timer bezczynności `107s` (względnie pierwsza z `17` i `30`).

### Elementy pakietu v7.1:
1. **Główne Uderzenie (Losowy Front Fali, zapowiadany `-83s` / `~1,5 min` przed falą):**
   - Od **Fali 5 do Fali 14** jednorazowa kaskada `Chance` (`33% / 50% / 100%`) losuje jedną z 3 bram (`1=Północ`, `2=Centralna`, `3=Wschód`) do zmiennej `var_main_push_gate`, uruchamia flarę + komunikat czatu + 1 z 3 banerów w `Objectives` (`order=108`), a w momencie fali dosypuje na wylosowaną bramę `+20–25%` piechoty/jazdy (`P5`/`P8`, **bez Żelaznych Słoni i Imamów**).
   - **Architektura skalowania (bilans triggerów):** zamiast pełnej siatki `10 fal × 3 bramy × 5 poziomów` (`~190` triggerów), rekomendowany jest wariant **3 koszyków erowych** (`Castle F5–F6`, `Early Imp F7–F10`, `Late Imp F11–F14`) z pełnym `scale_comp_for_level` (`-2..+2`) sterowanym przez `State_Diff_Lvl_*` oraz `var_main_push_gate`: daje to **~65–85 triggerów** przy 100% zgodności z Sanktuarium Balansu i walidatorem `test_horde_scenario.py`.

2. **Kurier Chana (Przechwytywanie między falami, synergia z pkt 1):**
   - W oknach po falach **F5, F7, F9, F11, F13** (`w_sec + 47s`) pojawia się szybki bohater-kurier `PlayerId.EIGHT` z `ATTR_HERO_STATUS = 1` (odporność na konwersję i złota poświata).
   - **Jednostka i rejestr:** rekomendowane ID `UnitInfo.RELIC_CART.ID (1304)` lub `UnitInfo.OX_WAGON.ID (1273)` (nieuzbrojony wóz — nie zatrzymuje się do walki przy `ActionType.MOVE`, nie koliduje z wozami handlowymi graczy `TRADE_CART_*`). Wymaga dopisania do `ENEMY_UNIT_REGISTRY` (`scales_hp=False, attack_class=None, receives_mage_shield=False, mandatory_min_one=False`), aby przeszedł test `test_registry_completeness_across_all_spawns`.
   - **Ograniczenia silnika (smycze `P8`, `02e` i mgła wojny):**
     * Ponieważ smycze `Garrison_Leash_*` obozów `P8` (`G3_North`, `G3_East`, `Q3`) oraz `02e_Push_Gate_Units_Deep_Into_Base` nie filtrują po `unit_id`, trasy muszą w 100% omijać pierścienie `r=14..20` obozów `P8` i 5 stref `02e`. Ruch po punktach pośrednich realizowany przez potwierdzony round-tripem `task_object(..., action_type=ActionType.MOVE, queue_action=1)`.
     * `MAP_REVEALER` jest obiektem statycznym (nie podąża za jednostką) — śledzenie Kuriera zrealizować przez okresowe flary (co `13s` w aktywnej strefie) lub przejściowe `MAP_REVEALER` na 2–3 punktach kontrolnych usuwane po ucieczce/śmierci.
   - **3 zweryfikowane, w 100% czyste trasy (`0` zablokowanych kratek, `0` wody, `0` kolizji ze smyczami `P8` i strefami `02e`, bufor `3×3` na końcach):**
     * **Trasa 1 (Centralna przez środkowy bród `(122, 62)`, dł. ~60):** `(88, 66)` [NE od `G1_North`] → `(112, 72)` → `(122, 62)` → `(132, 52)` → `(148, 58)` [N od `G2_Mages`].
     * **Trasa 2 (Przedpole Bram, dł. ~94):** `(76, 86)` [S od `G1_North`] → `(96, 88)` → `(114, 96)` → `(116, 114)` [Przedpole Centralnej, poza `02e`] → `(118, 132)` → `(118, 152)` [W od `G1_East`].
     * **Trasa 3 (Północna przez bród `(84, 30)`, dł. ~62):** `(54, 40)` [W od `G2_Snipers`] → `(74, 38)` → `(84, 30)` → `(105, 34)` [S od `Q4`] → `(116, 36)` [przed `G3_North`]. *(Alternatywna Trasa 4 Południowo-Wschodnia, dł. ~82: `(154, 178) → (138, 166) → (120, 162) → (118, 132) → (116, 114)` — również 0 kolizji).*
   - **Nagroda i synergia:** zabicie Kuriera przed dotarciem do mety daje drużynie pakiet zasobów (np. `+250G/+250F`) oraz ustawia zmienną `var_main_push_gate = 0`, **anulując dodatek najbliższego Głównego Uderzenia** (komunikat wywiadowczy).

3. **Odciążenie uwagi graczy (na bazie telemetrii z playtestu 2026-11-16):**
   - **Autopilot Kwatermistrza P2:** równolegle z aktywacją flag `T1/T2/T3` uruchamiany jest jednorazowy timer bezczynności `107s` (dezaktywowany natychmiast przy ręcznym użyciu flagi Mil/Eco). Jeśli P2 nie użyje flag w ciągu `107s`, Autopilot automatycznie wypłaca **60% pakietu Eko** (bez naprawy murów lub z połową naprawy), informuje czat i uruchamia standardowy cooldown `240s`. Ręczne wejście Królem P2 nadal daje 100% Eko lub pełny zrzut Militarny.
   - **Alert Przeciążenia Bramy:** 3 niezależne detektory pętlowe (`timer=11s`, fazy startowe `5s/7s/9s`) sprawdzające `objects_in_area` (`quantity >= 35`, `object_type=ObjectType.MILITARY` łącznie lub próg per główny gracz AI `P5/P6/P7/P8`, ew. zliczenie przez `count_units_into_variable` do wspólnej zmiennej sumującej `P5–P8`!) -> flara na zagrożonej bramie, dźwięk i komunikat czatu + wyciszenie na `61s`. *(Uwaga techniczna: pojedynczy warunek `objects_in_area` filtruje 1 gracza `source_player`, więc do dokładnej sumy `P5+P6+P7+P8 >= 35` użyć efektu `count_units_into_variable` + `variable_value(LARGER_OR_EQUAL, 35)`, dostępnego w `AoE2ScenarioParser 0.9.8`!).*
   - **(Opcjonalnie) Ostatnia Reduta Cytadeli (`Feitoria` P2):** zweryfikowano istnienie `new_condition.object_hp(unit_object=allied_citadel.reference_id, comparison=Comparison.LESS, quantity=...)`.
     * **Krytyczne ograniczenie silnika DE:** `object_hp` sprawdza **bezwzględne HP, nie procent Max HP**. Ponieważ `01_Init` używa obecnie `Operation.ADD, 3000` (co przy bazowej Feitorii DE daje wartość zależną od patcha/technologii murarskich), przed wdrożeniem należy w `01_Init` ustalić jawne `Operation.SET` (np. `6000 HP`) i ustawić próg bezwzględny `2400 HP` (`40%`).
     * **Ochrona przed kolizją z `08_Defeat_Citadel_Lost`:** trigger musi zawierać drugi warunek `object_hp(unit_object=allied_citadel.reference_id, comparison=Comparison.LARGER, quantity=0)` (lub `destroy_object(..., inverted=1)`), aby nie odpalił na `HP == 0` w chwili przegranej.

---

## Backlog Rozwojowy v8.0 — Duże Rozszerzenia Regrywalności [BACKLOG]
**Status:** `[PROPOZYCJA / BACKLOG PO REWANŻU]` *(wymaga rozszerzenia walidatora `test_horde_scenario.py` o zmienne scenariusza)*  
**Szacowany przyrost triggerów:** `+65..90` triggerów (łącznie `~1240–1290` triggerów przy pełnym pakiecie `v7.1 + v8.0`).

1. **Beczki Prochu na 3 bramach (Północna, Centralna, Wschodnia):**
   - Za każdą z 3 głównych bram stoi jednorazowy, oznakowany budynek obrońcy (np. `OUTPOST` lub dedykowany obiekt o unikalnym ID przypisany do `P3/P1/P4`). Usunięcie (`Delete`) — lub zniszczenie go przez wroga — detonuje strefę bramy: 4 efekty `damage_object(source_player=ai_p, object_type=ObjectType.MILITARY, quantity=..., area=...)` dla `P5–P8` (potwierdzony round-trip w `v1.59`; `damage_object` zadaje obrażenia ignorujące pancerz, bez kolizji z pętlą `02e_Push_Gate_Units_Deep_Into_Base`).
   - **Koszt taktyczny:** detonacja zawala własną bramę i mur w przełęczy. **Ograniczenie techniczne:** nie używać ogólnego `kill_object(object_type=ObjectType.BUILDING)` na bramie (skasowałoby to sąsiednie Zamki/Wieże graczy) — usuwać wyłącznie jawne ID murów i bram (`FORTIFIED_PALISADE_ID`, `STONE_WALL`, `FORTIFIED_WALL` oraz ID bram).
   - **Odnawianie po zburzeniu Settlementu `Grade 2/3`:** nowo spawnowane przez `create_object` beczki nie mają statycznego `reference_id`, więc detekcję detonacji odnowionych beczek należy oprzeć na `objects_in_area(source_player=owner, object_list=BARREL_ID, area=..., quantity=1, inverted=1)` uzbrajanym z 2-sekundowym opóźnieniem po spawnie (analogicznie do `07c -> 07d`).

2. **Omen Hordy (1 losowy mutator meczu losowany w `1:07` / `67s`):**
   - Jednorazowy łańcuch `Chance` + zmienna `var_match_omen` uruchamiany w **`67s`** (poza `60s` Zegara Fal i poza `11 + 17k`, bo `67 ≡ 16 mod 17`) losuje 1 mutator na całą partię i wyświetla stały baner w `Objectives` (`order=107`).
   - **Twarda zasada architektoniczna:** wyłącznie mutatory **składowe, czasowe lub wyłączające/przełączające mechaniki** (np. *Szakalowy Zmierzch*: częstsze rajdy Szakali bez wyłomów leśnych; *Oblężenie Żelaza*: więcej taranów zamiast strzelców; *Nawałnica Saperów*: wcześniejsze wyłomy z dłuższym ostrzeżeniem; *Spokojny Szlak*: brak Rajdów Handlowych w zamian za silniejszą Bramę Centralną) — **bez globalnych modyfikacji HP/Ataku**, aby zachować 100% kompatybilność z testem zerowego dryfu Sanktuarium (`test_sanctuary_cycle_mathematical_zero_drift`) oraz księgowaniem Furii.

3. **Łupy Zwycięzcy (3 sztandary wyboru w ruinach każdego z 6 Settlementów, okno 60s):**
   - Po zburzeniu rdzenia Settlementu w `05_Settlement_Destroyed_{s_key}` zamiast natychmiastowej stałej nagrody pojawiają się 3 rozróżnialne sztandary/pola wyboru (np. `FLAG_A / FLAG_B / TORCH` w promieniu `±5` kratek od ruin) aktywne przez `60s` (domyślny fallback po `60s` = opcja 1):
     1. *Pełny łup + Furia:* 100% obecnej nagrody surowcowej + pełna Furia Settlementu (`Grade 1–3`).
     2. *Ostrożne plądrowanie (50% łupu, bez Furii):* połowa surowców bez podnoszenia HP/Ataku pozostałych obozów.
     3. *Trofeum Sektora:* mniejszy łup surowcowy w zamian za jednorazowy perk taktyczny (np. odnowienie Beczek Prochu / stały `MAP_REVEALER` na sąsiedni obóz / pakiet oblężniczy).
   - **Wymaganie architektoniczne pod `07a` (Finałowy Boss):** ponieważ skumulowana Furia Settlementów przestaje być stałą (`84 HP / 8 Atk`), każde wybranie opcji z Furią musi księgować przyznane bonusy w zmiennych scenariusza (`var_fury_hp_acc`, `var_fury_atk_acc`), a `07a_All_Settlements_Destroyed_Boss_Warning` musi obliczać połowę tej puli (`Operation.DIVIDE, 2`) i zdejmować ją z `PlayerId.EIGHT` za pomocą zweryfikowanego efektu **`modify_attribute_by_variable`** (zamiast sztywnej stałej `final_boss_fury_relief_hp = 42, atk = 4`).


---

## Plan Wdrożeniowy v7.1.0 (Etap R17 — Warianty `4P / 3P / 2P` i Pasywne Garnizony Sojusznicze) `[DONE / WDROŻONE]`

- **`horde_config.py` i `generate_horde_quests_scenario.py`:** Wprowadzono `VARIANT_PROFILES` (`4P`, `3P`, `2P`) oraz `scale_eco_reward()`, wyeksportowano `OUTPUT_SCENARIO_3P` i `OUTPUT_SCENARIO_2P`, sparametryzowano `build_horde_scenario(player_count=4, output_path=None)` oraz dodano `build_all_horde_scenarios()` budujące domyślnie wszystkie 3 warianty do `SCENARIO_FOLDER`.
- **Role, mapa i pasywne Garnizony Sojusznicze (`horde_map.py`, `horde_waves.py`, `horde_quests.py`):**
  - W `3P` i `2P` gracz `P2` przejmuje bazę wschodnią `(76, 166)`, Bramę Wschodnią i Mur Handlowy `Q1` (zachowując Kwatermistrza w komnacie `(4, 164)`), natomiast `P4` staje się pasywnym Sojusznikiem AI (`NoneAi`, brak TC/wieśniaków) kontrolującym Cytadelę `Feitoria (54, 146)` oraz Market do handlu i bronionym przez Straż Cytadeli (`06f_Ally_P4_Citadel_*`, cykl `853s / 360s`, limit `12` w `3P` / `10` w `2P`).
  - W `2P` dodatkowo `P3` staje się pasywnym Garnizonem Bramy Północnej (`NoneAi`, wzmocniony Zamek + 2 Wieże Strażnicze, brak TC/wieśniaków, cykl `733s / 300s`, limit `14`, triggery `06f_Ally_P3_North_*`), a `06f_Ally_Contain_Inside_Fortress` co `5s` pilnuje pozostawania garnizonów wewnątrz murów.
  - Przeskalowano składy fal, wyłomów, rajdów i garnizonów przez `horde_scale` (`1.00 / 0.78 / 0.58`), nagrody ekonomiczne przez `eco_reward_mult` (`1.00 / 1.25 / 1.50`), populację (`250 / 275 / 325`), dodatkowych wieśniaków startowych (`0 / +1 / +2`), `q2_shield_heal` (`400 / 300 / 220`), `boss_regen_per_3s` (`180 / 135 / 100`) oraz ograniczono rotację Szakali wyłącznie do żywych TC graczy ludzkich.
- **Weryfikacja (`test_horde_scenario.py`):** Utrzymano 32 asercje dla `4P` (`09_Diff_*` ID `595..602`) i dodano 4 testy dla `3P` i `2P` (`TestMultiPlayerVariants3PAnd2P`).

---

## Plan Wdrożeniowy v7.2.0 (Etap R18 — Pakiet „Wywiad, Front i Odciążenie” dla `4P / 3P / 2P`) `[DONE / WDROŻONE]`

- **Główne Uderzenie (`horde_config.py`, `horde_waves.py`):** Zarejestrowano zmienne scenariusza (`var_main_thrust`, `var_thrust_cancelled`, `var_courier_route`, `var_gate_tmp`, `var_gate_north`, `var_gate_center`, `var_gate_east`); od F5 do F14 na `-83s` (`w_sec - 83`) 1-tickowa kaskada `Chance` (`T_Canc < T1(33%) < T2(50%) < T3`) losuje zagrożoną bramę, puszcza flarę i baner `order=108`, a w chwili fali wysyła skalowany przez `horde_scale` i `scale_comp_for_level` koszyk posiłków (`B1: F5–6`, `B2: F7–10`, `B3: F11–14` — wyłącznie piechota/łucznicy/jazda bez Słoni, Moździerzy i Imamów), po czym `03_MT_PostSpawn_Reset` zeruje zmienne.
- **Kurier Chana (`horde_config.py`, `horde_map.py`, `horde_waves.py`):** Zarejestrowano `RELIC_CART (1304)` jako 31. jednostkę `ENEMY_UNIT_REGISTRY` (`250 HP`, `Hero=1`, `speed=1.05`, pancerz `2/4`). Po `F5, F7, F9, F11, F13` (`w_sec + 47`) wóz jedzie 1 z 3 czystych tras (z flarami `0s / 60s / 120s`, timeout `220s`, `0` kolizji ze smyczami `P8`, `02e`, strefą Imama i wodą); przechwycenie daje `+200G / +200F` (`× eco_reward_mult`) dla `human_players` i ustawia `var_thrust_cancelled = 1` (anulując najbliższe Główne Uderzenie).
- **Odciążenie Uwagi Graczy (`horde_quests.py`, `horde_waves.py`):**
  - **Autopilot Kwatermistrza `P2` (`06d_P2_QM_Autopilot_T{1,2,3}`):** `timer=107`, przy bezczynności wypłaca `60%` pakietu Eko (zaokrąglone do `5`, bez naprawy murów) i uruchamia cooldown `240s`.
  - **Alerty Przeciążenia Bramy (`06h_Gate_Alert_*`):** startery `5s / 7s / 9s` -> pętle `30s` (`count_units_into_variable` `P5–P8`) -> próg `35 / 28 / 22` (`4P / 3P / 2P`) -> SOS + flara + dźwięk + cooldown `60s`.
  - **Ostatnia Reduta Cytadeli (`08a_Last_Stand_Citadel_40pct`):** jawne `SET 6000 HP` Feitorii w `01_Init` oraz podwójny warunek `object_hp(< 2400)` i `object_hp(> 0)` -> `+1000 HP` i `6x Halberdier + 6x Arbalester` na `(50..55, 151..152)` dla `citadel_owner`.
- **Weryfikacja (`test_horde_scenario.py` — `39/39` OK, `ruff` — `All checks passed!`):** Dodano `TestR18IntelligenceFrontAndRelief` obejmujący wszystkie 3 warianty (`4P`, `3P`, `2P`).

---

## Plan Wdrożeniowy v7.3.0 (Etap R19 — wnioski z powtórki 3P `01:07:20`) `[DONE / WDROŻONE]`

- **Naprawa flar (`274`), dźwięków Wwise i banera gotowości Kwatermistrza `P2` (`horde_config.py`, `horde_waves.py`, `horde_quests.py`):** zmieniono `FLARE_UNIT_ID = OtherInfo.FLARE.ID (274)` i wydzielono `TEMP_MAP_REVEAL_ID = OtherInfo.SMALL_TEMP_MAP_REVEAL.ID (112)`; dodano `SOUND_TRIBUTE = "Play_Tribute"`, `SOUND_ALARM = "Play_Under_Attack"`, `SOUND_BOSS_HORN = "Play_Wonder_Started"`, obsługę `reveal: bool` w `send_highlight_chat()` oraz statyczny baner `06d_P2_QM_Ready_Banner` (`order=107`).
- **Widoczny i łapalny Kurier Chana (`horde_config.py`, `horde_waves.py`):** zmniejszono prędkość `1304` z `1.05` na **`0.48`** (~130–170 s biegu, timeout `190 s`), dodano nazwy sektorów (`CENTRUM` / `WSCHÓD` / `PÓŁNOC`) i 3 pingi z `flara 274 + reveal 112` w `0s / 45s / 90s`.
- **Stopniowane zamknięcie exploitu samobójczego snipe’a (`horde_config.py`, `horde_map.py`, `horde_waves.py`, `horde_quests.py`):** wielobudynkowe cele i czyszczenie strefy (`<=3` jedn. w `±16`/`±18`) dla `Q3`, `G2_Snipers`, `G2_Mages`, `G3_North`, `G3_East`; lokalna odsiecz antykawalerii (`06c_Relief_*`); tarcza Zamków bocznych `G3` (`+250 HP/2s` i warn `<4750 HP`); ciężka odsiecz `G3` ze Słoniami; `var_settlements_cleared == 6` w `07a`.
- **Wzmocnienie balansu `3P`/`2P` i Gwardia Chana `W06–W14` (`horde_config.py`, `horde_waves.py`):** `3P` (`0.92`, `pop_cap=260`, `eco=1.10`, `boss_scale_floor=0.85`), `2P` (`0.68`, `eco=1.30`, `boss_scale_floor=0.70`), koszyki `B2=46` / `B3=62` oraz stała Gwardia Chana `setup_khan_guard_system` (`W06–W14`, wyłączana dopiero w `07a`).
- **Wyraźny i wymagający Finał z Wielkim Chanem (`horde_config.py`, `horde_quests.py`):** Subotai `6500 HP` i `10/12` pancerza; rozdzielenie skrzydeł `07a2_Boss_Vanguard_Flanks_30s` (`30s`), alert `-15s` w `07a3_Boss_Warning_15s` (`45s`), `07b` (`60s`) z potrójną flarą `274` + `112` + `Play_Wonder_Started` oraz pętla `07b_Boss_Beacon_15s`.
- **Weryfikacja (`test_horde_scenario.py` — `45/45` OK w `262.558s`, `ruff` — `All checks passed!`):** dodano `TestR19FlaresCourierAntiSnipeBalanceAndBoss` pokrywające wszystkie 3 warianty (`4P`, `3P`, `2P`).

---

## Backlog Wariantów 2P/3P — Wykorzystanie Wolnych Slotów Graczy [PROPOZYCJA]

1. **Przekupny Klan Najemników (`3P` / `2P`):**
   - Wolny slot gracza AI startuje jako **Neutralny / Wrogi** wobec drużyny graczy i Hordy (albo z własnym małym obozem najemniczym na rubieżach mapy).
   - Po wysłaniu określonego trybutu złota (lub interakcji z placówką Najemników) zmienia dyplomację na **Sojusznika** na stałe lub na określone okno fal, wysyłając lekkie oddziały rajdowe (np. konnicę / harcowników) na wyznaczone obozy Hordy, odciążając front na czas przełomowych fal.
2. **Finansowanie Garnizonu Sojusznika (`P3` / `P4` w `3P` / `2P`):**
   - Mechanika inwestycyjna pozwalająca graczom ludzkim przekazywać surowce (trybut lub dedykowane flagi wyboru w okolicach Cytadeli/Kwatermistrza) bezpośrednio na wzmocnienie pasywnych garnizonów `P4` (Cytadela) oraz `P3` (Brama Północna).
   - Kolejne progi dofinansowania odblokowują sojusznikom wyższe technologie kuźni/uniwersytetu, zwiększają limit żywych obrońców w strefie oraz odblokowują cięższe jednostki (np. Czempionów, Puszkarzy lub Skorpionów w bramach).
3. **Trzecia Strona Konfliktu / Buntownicy (tylko `2P`):**
   - Wykorzystanie jednego z dwóch wolnych slotów (`P3`) w wariancie `2P` jako niezależnej frakcji **Buntowników / Łupieżców Rubieży** o wzajemnej wrogości zarówno z graczami (`P1–P2`), jak i z Hordą (`P5–P8`).
   - Tworzy dynamiczne starcia trójstronne w strefie niczyjej: Buntownicy atakują wysunięte patrole Hordy i obozy przy ścieżkach, ale mogą też zagrozić konwojom handlowym graczy, jeśli ci nie zabezpieczą traktów lub nie zniszczą ich kryjówki.
4. **Osobny slot dla Wielkiego Chana i Kuriera (`3P` / `2P`):**
   - Przeniesienie finałowego Bossa (**Wielkiego Chana** oraz jednostek specjalnych eskorty lub **Kurierów**) z `P8` do dedykowanego wolnego slotu gracza (np. `P4` w `3P` lub `P3` w `2P`, o ile drugi wariant garnizonowy nie jest użyty).
   - Zapewnia to pełną izolację statystyk, pancerza, technologii oraz logiki rozkazów Bossa od pętli smyczy obozowych `Garrison_Leash_*` i aury/Furii Settlementów przypisanej do `P8`.
