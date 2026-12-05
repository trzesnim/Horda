# DEBUG_LOG.md — Dokumentacja Architektury, Stanu Bazowego i Błędów (`Kroniki Rubieży: Horda i Ekspedycje` v6.3 -> v7.1.0)

## 0. Identyfikacja stanu bazowego i zasady dla Agenta IDE (Antigravity / VS Code)
- **Repozytorium bazowe:** `https://github.com/trzesnim/AoE_Scenarios/tree/main` (stan odpowiadający wersji `v6.3 -> v6.4` po audycie kodu i testów).
- **Zasady nienaruszalne dla Agenta (AGY Initialization Rules):**
  1. Przed pierwszą edycją odczytaj wszystkie 5 plików `.py` z dysku i zapisz hash commitu (`git rev-parse HEAD`).
  2. Nie modyfikuj elementów oznaczonych w Sekcji 3 jako **STREFA CHRONIONA**.
  3. Nigdy nie używaj konstrukcji `try: ... except Exception: pass` wokół wywołań warunków lub efektów `AoE2ScenarioParser`.
  4. Wykonuj pracę ściśle według podetapów z `ROADMAP.md` (`Etap 0` -> `1A` -> `1B` -> `2` -> `3A` -> `3B` -> `3C` -> `4` -> `5` -> `6A` -> `6B` -> `6C` -> `7` -> `8`), weryfikując po każdym podetapie kompilację scenariusza i linter `ruff check`.

---

## 1. Struktura plików projektu i proces kompilacji

Projekt generuje 4-osobowy scenariusz kooperacyjny RPG/RTS do *Age of Empires II: Definitive Edition* przy użyciu biblioteki `AoE2ScenarioParser`. Składa się z 5 modułów Pythona oraz dokumentacji:

1. **`generate_horde_quests_scenario.py` (~35 linii) — Punkt wejścia (Runner):**
   - Udostępnia funkcję `build_horde_scenario(output_path: Path | str | None = None) -> Path` (domyślnie używa `OUTPUT_SCENARIO` i zwraca ścieżkę zapisanego pliku).
   - Wczytuje plik szablonu `INPUT_TEMPLATE` (`template.aoe2scenario`) przez `AoE2DEScenario.from_file()` i wywołuje kolejno `populate_ingame_scenario_descriptions`, `build_map_and_entities`, `setup_init_aura_and_waves`, `setup_sanctuary_quests_and_victory`.
2. **`horde_config.py` — Konfiguracja, stałe ID, rejestr jednostek i definicje fal:**
   - Zawiera stałe ID obiektów, jednostek specjalnych, pocisków Onagera (`ONAGER_PROJECTILE_IDS`: `551, 552, 369, 468`), Bossa (`FINAL_BOSS_HERO_ID = 698`, `4500 HP`), zasobów (`RES_*`), atrybutów silnika Genie (`ATTR_*`) oraz technologii (`TECH_*`), a także rejestr `ENEMY_UNIT_REGISTRY` (`30` jednostek wroga, w tym Moździerz `588` o `70 HP`, `scales_hp=False`, `scales_atk=False`).
   - Definiuje słownik `BALANCE` (czasy fal F7–F14 rozrzedzone `40:30..92:00`, Endless od `6120s` co `600s`, przesunięta o `+17s` eskalacja `1217/2117/3317s` z limitem `3930s`, statystyki 6 archetypów + Bossa `Subotai`, wartości nagród za Questy i Furii).
   - Definiuje funkcje: `find_scenario_folder()`, `populate_ingame_scenario_descriptions(scenario)` (`v7.0.4`, z blokiem `TL;DR` umieszczonym zarówno w `instructions`, jak i na początku `hints`) oraz `get_wave_definitions()`.
3. **`horde_map.py` — Silnik geometryczny mapy i spawner obiektów startowych:**
   - Zawiera klasę siatki antykolizyjnej `SafeMapGrid` (`mark_footprint`, `mark_no_trees`) oraz funkcje rzeźby terenu, biomu, lasów, rzeki, klifów, baz graczy, odizolowanych komnat Sanktuarium P1 `(4, 138)` i Kwatermistrza P2 `(4, 164)` (z pasem gęstego lasu `x=8..13, y=128..176` i `x=1..13, y=144..158` oraz stałymi `MAP_REVEALER` dla `P1–P4`), 3 Map PoI (`(30, 76)`, `(124, 178)`, `(50, 90)`), przełęczy i Settlementów.
   - Główna funkcja `build_map_and_entities(scenario) -> dict` buduje mapę `200x200` i zwraca słownik `ctx` z referencjami do obiektów i współrzędnych.
4. **`horde_waves.py` — Inicjalizacja AI, mutacje jednostek, Lokalna Aura Maga, eskalacja i fale 1–14:**
   - Zawiera funkcje pomocnicze triggerów (`safe_call`, `safe_modify_attribute`, `add_enemy_combat_buff`, `set_as_objective`, `send_highlight_chat`, `add_player_resource`, `research_techs`, `add_guarded_camp_with_leash` z `detect_y2_max` i `object_type=ObjectType.MILITARY`, `add_spawn_and_attack_effect`, `scale_comp_for_level`).
   - Główna funkcja `setup_init_aura_and_waves(scenario, ctx)` tworzy triggery dyplomacji (`+600 HP` palisad i bram palisadowych), technologii AI, mutacji jednostek specjalnych (Moździerz `70 HP`, `0/3` pancerza, pociski `3.2` dla `P6/P8`) i Bossa (`01b`), garnizonów, Lokalnej Aury Arcymaga (`+8/+8` wyłącznie dla `P7` i leczenie `+25 HP/3s` w strefie), popychania bram (`02e` co `17s`), rozłącznej 3-stopniowej eskalacji z twardym limitem w `65:30` (`04a–04g`: `+67 HP, +9 Atk`) oraz 14 fal Hordy (alarmy wyłomów z `120s` i `30s` wyprzedzenia: `3120/3210s` i `4440/4530s`) + Endless co `600s` od `6120s` (eksportuje `escalation_triggers` i `endless_triggers`).
5. **`horde_quests.py` — Zegar Fali, TL;DR w Objectives, Sanktuarium Balansu, Questy Q1–Q4, 3-poziomowy Kwatermistrz P2, PoI 1–3, Settlementy i Boss Finałowy:**
   - Główna funkcja `setup_sanctuary_quests_and_victory(scenario, ctx)` tworzy Zegar Fali do `102:00` (`00_Wave_Timer_*` zwracający `wave_timer_triggers` i `00_Wave_Timer_Boss_Banner`) i 4 triggery `00_TLDR_Modal_1..4` (`display_as_objective=1, display_on_screen=0, order=210..207`), maszynę stanów Sanktuarium Balansu (`09_Diff_*`, ID `574..581`), dwuetapowe Questy `Q1–Q4` (`06_Quest*`), 3-poziomowy Posterunek Kwatermistrza P2 (`06d_*`), Map PoI 1–3 (`06e_*`, `r=3`), zniszczenie 6 Settlementów (`05_Settlement_Destroyed_*`, Furia `8/1, 14/1, 20/2`), czterofazowy Boss Fight na 3 bramy z Tarczą Gwardii Słoni (`07a -> 07b (+ 07b_Boss_Elephant_Guard_Heal) -> 07c -> 07d`) oraz warunek porażki (`08_Defeat_*`).
6. **`horda.md` — Dokumentacja scenariusza dla graczy.**

### Uruchamianie kompilacji
```powershell
python generate_horde_quests_scenario.py
```

---

## 2. Konfiguracja graczy i geometria mapy (`MAP_SIZE = 200`)

### Gracze ludzcy (`human_players = [PlayerId.ONE, PlayerId.TWO, PlayerId.THREE, PlayerId.FOUR]`)
Wszyscy 4 gracze są w sojuszu (`DiplomacyState.ALLY`), mają od `0:01` zbadaną Kartografię (`TECH_CARTOGRAPHY = 19`) i startują z zasobami `500` Food, `600` Wood, `400` Gold, `300` Stone (`BALANCE["human_start_res"]`), 6 wieśniakami i 1 skautem wewnątrz Twierdzy Sojuszu w SW części mapy (`x = 0..104, y = 100..199`):
- **`PlayerId.ONE` (Niebieski):** Town Center na `(76, 124)`. Posiada nieśmiertelnego Króla (`UnitInfo.KING.ID`) w szczelnie odizolowanym Sanktuarium Balansu na `(4, 138)` oraz stałe obiekty `MAP_REVEALER_ID = 837` nad celami na mapie (oraz wspólnie z `P2–P4` nad `(4, 138)` i `(4, 164)`).
- **`PlayerId.TWO` (Czerwony):** Town Center na `(32, 164)`. Właściciel centralnej **Cytadeli Sojuszu** (`FEITORIA_ID = 1021` na `54, 146`, +3000 HP; w `0:01` otrzymuje `+20` do `RES_BONUS_POP_CAP = 32`) oraz szczelnie odizolowanego **Posterunku Kwatermistrza Twierdzy `(4, 164)`** (`UnitInfo.KING.ID` na `(4, 164)`, flagi wsparcia militarnego `(4, 161)` i konwoju `(4, 167)`, cooldown `240s`, 3-stopniowe skalowanie w `10:00`, `20:00` i `30:00`).
- **`PlayerId.THREE` (Zielony):** Town Center na `(32, 122)`. Odpowiada za umocnienia Bramy Północnej `(48, 100)`.
- **`PlayerId.FOUR` (Żółty):** Town Center na `(76, 168)`. Odpowiada za umocnienia Bramy Wschodniej `(104, 162)` i Bramy Handlowej `(104, 193)`.

### Gracze AI (`ai_players = [PlayerId.FIVE, PlayerId.SIX, PlayerId.SEVEN, PlayerId.EIGHT]`)
Wszyscy 4 gracze AI są w sojuszu między sobą i w stanie wojny (`DiplomacyState.ENEMY`) z `P1–P4`. Startują z `0` wszystkich surowców, bez wieśniaków i bez mobilnych jednostek na mapie w `0:00`. Wszyscy 4 gracze AI otrzymują zunifikowany zestaw technologii Kuźni, Koszar, Stajni, Uniwersytetu i Klasztoru (`01d` w `8:30`: `Forging`, `Scale Mail`, `Scale Barding`, `Fletching`, `Bloodlines` z korektą `-20 HP` dla Szakala i Słonia; `01e` w `18:00`: `Iron Casting`, `Chain Mail`, `Squires`, `Chain Barding`, `Bodkin Arrow`, `Ballistics`, `Husbandry`, `Faith`; `01f` w `34:30`: `Blast Furnace`, `Plate Mail`, `Plate Barding`, `Bracer`, `Chemistry`, `Siege Engineers`), po których `enforce_specialized_unit_caps` zamraża statystyki jednostek specjalnych:
- **`PlayerId.FIVE` (Turkusowy — Szturmowcy i Kamikaze):**
  - Jednostki specjalne: Berserker Szturmowy (`ELITE_BERSERK_ID = 694`), Fanatyk Kamikaze (`PETARD_ID = 440`), Płonący Wielbłąd (`FLAMING_CAMEL_ID = 1263`).
  - Budynki: Settlement `G1_North` `(76, 72)`, Settlement `G1_East` `(132, 152)`, Quest 1 Karawanseraj `(154, 190)`.
- **`PlayerId.SIX` (Fioletowy — Artyleria i Snajperzy):**
  - Jednostki specjalne: Snajper Imperialny (`UnitInfo.ELITE_JANISSARY.ID = 557`), Moździerz Oblężniczy (`SIEGE_ONAGER_ID = 588`).
  - Budynki: Settlement `G2_Snipers` `(68, 34)`, Quest 2 Klif Artylerii `(28, 32)`.
- **`PlayerId.SEVEN` (Szary — Arcymagowie i Dywersja):**
  - Jednostki specjalne: Arcymag Tarczy (`IMAM_UNIT_ID = 842`), Szakal Dywersyjny (`HUSSAR_ID = 441`).
  - Budynki: Settlement `G2_Mages` `(148, 72)`, Quest 4 Krwawy Ołtarz `(105, 20)`.
- **`PlayerId.EIGHT` (Pomarańczowy — Tytani i Elita Hordy):**
  - Dodatkowa technologia: `TECH_FAITH` (`0:01`).
  - Jednostki specjalne: Taran-Żółw / Żelazny Słoń (`ELITE_BATTLE_ELEPHANT_ID = 1134`).
  - Budynki: Settlement `G3_North` `(142, 24)`, Settlement `G3_East` `(176, 56)`, Quest 3 Skarbiec Krasnoludów `(142, 118)`.

### Kluczowe strefy i współrzędne na mapie
- **Przełęcze Twierdzy Sojuszu (`build_fortified_pass_defenses`):**
  - `gate_north = (48, 100)` (`along_x=True`, Brama `789`, właściciel `P3`),
  - `gate_center = (104, 114)` (`along_x=False`, Brama `793`, właściciel `P1`),
  - `gate_east = (104, 162)` (`along_x=False`, Brama `793`, właściciel `P4`),
  - `gate_trade = (104, 193)` (`along_x=False`, Brama `793`, właściciel `P4`).
- **Punkty docelowe `attack_move` dla fal głównych (głęboko wewnątrz bazy):**
  - `deep_target_north = (48, 138)`, `deep_target_center = (54, 146)`, `deep_target_east = (68, 162)`.
- **Cele rajdów ekonomicznych Szakali (`eco_raid_targets`):**
  - `(32, 118)` (eko P3), `(76, 120)` (eko P1), `(32, 168)` (eko P2), `(76, 172)` (eko P4).
- **Korytarze wyrębu lasu przez Saperów:**
  - `north_breach_box = (75, 95, 80, 105)` (wymiar `6×11` kratek — Fala 9 w `54:00`, alarmy `52:00` i `53:30`),
  - `east_breach_box = (99, 137, 109, 142)` (wymiar `11×6` kratek — Fala 12 w `76:00`, alarmy `74:00` i `75:30`).
- **Sanktuarium Balansu i Kwatermistrz P2 (pełna izolacja na zachodniej krawędzi):**
  - Środek komnaty Sanktuarium P1: `(4, 138)` (`sanctuary_cx = 4, sanctuary_cy = 138`, obrys klifów `x = 1..7, y = 133..143`, wnętrze `ROAD` `2..6, 134..142`).
  - Górna flaga (`pad_up_box` — Trudniej, `FLAG_A`): `(2, 134)` do `(6, 136)` (flaga na `(4, 135)`).
  - Dolna flaga (`pad_down_box` — Łatwiej, `FLAG_B`): `(2, 140)` do `(6, 142)` (flaga na `(4, 141)`).
  - Środek komnaty Kwatermistrza P2: `(4, 164)` (obrys klifów `x = 1..7, y = 159..169`, wnętrze `ROAD` `2..6, 160..168`, flaga militarna `FLAG_A` na `(4, 161)`, flaga zaopatrzeniowa `FLAG_B` na `(4, 167)`).
  - Nieprzebrana ściana dębów `TREE_OAK_ID` na pasie buforowym `x = 8..13, y = 128..176` i między komnatami `x = 1..13, y = 144..158`.
- **Układ Szlaku Handlowego (Południe):**
  - Plac pod Targowiska graczy w lewym dolnym rogu: `x = 2..24, y = 176..198`.
  - 10-kratkowy korytarz wzdłuż dolnej krawędzi: `x = 2..199, y = 189..199` (brukowana droga na `y = 194`).
  - Po ukończeniu Q1: pojedynczy sojuszniczy Market (`P2`) staje w prawym dolnym rogu na `(195, 194)`.

---

## 3. Co już działa i zostało potwierdzone w grze (STREFA CHRONIONA — zakaz przebudowy)

1. **Dwuwarstwowa siatka antykolizyjna `SafeMapGrid` (`horde_map.py`):**
   - Rozdział `occupied_tiles` (dokładne obrysy obiektów + spiralne szukanie wolnego pola w `place_unit`) od `no_tree_zones` (strefy ochronne sprawdzane wyłącznie przez `populate_forest_trees`).
   - Dwuprzebiegowe wygładzanie elewacji `apply_smooth_elevation(mm)` wymuszające warunek $|\Delta h| \le 1$.
2. **Szczelne lasy i przełęcze (`horde_map.py`):**
   - Fizyczne sadzenie obiektów drzew (`TREE_OAK_ID = 349`, `TREE_PINE_ID = 350`) na pełnym zakresie `0..MAP_SIZE-1`.
   - Wycinanie przełęczy prostokątem `mark_no_trees_box(gx - 6, gy - 6, gx + 6, gy + 6)` i stawianie Wzmocnionej Palisady (`FORTIFIED_PALISADE_ID = 119`) od `-7` do `+7` z `clear_trees_around=False`.
3. **Stały punktowy podgląd budynków zadań (`reveal_building_center_permanent`):**
   - Na środku każdego z 4 Questów i 6 Settlementów stoi stały obiekt `MAP_REVEALER_ID = 837` należący do `PlayerId.ONE` z zasięgiem widzenia ustawionym w `t_init` na `ATTR_LINE_OF_SIGHT = 4`.
   - W detektorach zbliżeniowych garnizonów (`add_guarded_camp_with_leash`) warunek `objects_in_area` wymaga `quantity = 2` dla `PlayerId.ONE` (1 Revealer + 1 jednostka P1) oraz `quantity = 1` dla `PlayerId.TWO..FOUR`.
4. **Ochrona przed błędem przepełnienia `uint8` (`5 + 247` ataku):**
   - Jednostki wręcz mają modyfikowany wyłącznie `armor_class = 4` (Base Melee), a jednostki strzeleckie wyłącznie `armor_class = 3` (Base Pierce).
5. **Kolejność inicjalizacji statystyk AI (`0:01` Ery -> `0:03` Mutacje):**
   - Ery AI (`TECH_FEUDAL_AGE`, `TECH_CASTLE_AGE`, `TECH_IMPERIAL_AGE`) są badane w `0:01` (`t_init`), a modyfikacje statystyk 6 klas specjalnych (`modify_attribute`) w osobnym triggerze `01b_Apply_Specialized_Unit_Archetypes` z warunkiem `timer = 3`.
6. **Komunikacja UI i Flary (`send_highlight_chat`, `set_as_objective`, `populate_ingame_scenario_descriptions`):**
   - Brak `display_timer` i `display_instructions`. Powiadomienia idą przez `send_chat` + efekt `flare` + utworzenie obiektu `FLARE_UNIT_ID = 112`. Lista zadań w prawym górnym rogu jest sortowana malejąco po `description_order`.

---

## 4. Lista znanych błędów (Bugs) z playtestów i audytu technicznego

### BUG-01 [KRYTYCZNY — WDROŻONY / NAPRAWIONY w Etapie 3A+3B]: Zwiększenie trudności o `+1` na starcie gry uruchamia Falę 14 (Endgame Endless) już w ~6. minucie gry przed Falą 1
- **Objaw w grze:** Gdy na początku meczu Gracz 1 przesunie Króla w Sanktuarium Balansu na górną flagę (`+1`), po 5,5 minuty (w ~6. minucie gry, jeszcze przed Falą 1 z `8:30`!) na bazę uderzają Huskarle, specjalni Berserkerzy, Siege Ramy, Moździerze Oblężnicze, Paladyni, Imamowie i Żelazne Słonie 1450 HP, a atak ten powtarza się cyklicznie co 5,5 minuty.
- **Miejsce w kodzie:** `setup_init_aura_and_waves()` w `horde_waves.py` oraz `wire_difficulty_transition()` w `horde_quests.py`.
- **Przyczyna techniczna:**
  1. Dla Fali 14 (`is_endless_last = True`) czas warunku `timer` został podmieniony z czasu fali (`4710s` = `78:30`) na interwał pętli Endless (`cond_time = BALANCE["wave_interval_sec"] = 330s`).
  2. Warstwy `03_W14_{s_key}_TierP1` (`enabled=False`, `looping=True`, `timer=330`) zostały dopisane do globalnej listy `tier_p1_wave_triggers`.
  3. Gdy Gracz 1 wszedł na flagę `+1` w 1. minucie gry, trigger `09_Diff_Up_0_to_P1` wykonał `activate_trigger` na wszystkich triggerach z listy `tier_p1_wave_triggers` — **włączając od razu pętlowe triggery Fali 14 (`TierP1`)**, które wybuchły po 330 sekundach!
  4. Ponadto w silniku AoE2: DE warunek `timer` w triggerze z `enabled=False` nie odlicza czasu od `0:00`, lecz startuje od `0` dopiero w momencie aktywacji triggera, a ponowne wykonanie `activate_trigger` na już wykonanych falach niepętlowych uruchamia je po raz drugi.

### BUG-02 [KRYTYCZNY — WDROŻONY / NAPRAWIONY w Etapie 1A]: Moździerze Oblężnicze (`SIEGE_ONAGER_ID = 588`) wycinają drzewa przy bramach podczas zwykłego ostrzału
- **Objaw w grze:** Moździerze Oblężnicze (`P6`) strzelając w bramy, palisady i wieże graczy niszczą sąsiednie drzewa pasa leśnego, wybijając nieplanowane dziury w lesie.
- **Miejsce w kodzie:** `01b_Apply_Specialized_Unit_Archetypes` w `horde_waves.py`.
- **Przyczyna techniczna:** Jednostka `Siege Onager` (`588`) ma w silniku Genie domyślnie `Blast Attack Level = 1` (pociski ścinają drzewa, które mają `Blast Defense Level = 1`). Aby pociski Moździerza raniły jednostki i budynki, ale nie ścinały drzew (tak jak u zwykłego Mangonela), należy ustawić atrybut **`ATTR_BLAST_ATTACK_LEVEL = 44`** na wartość **`2`** *(UWAGA: atrybut o ID `21` to `AMOUNT_OF_1ST_RESOURCE_STORAGE` — nie wolno mylić `21` z `44`!)*.

### BUG-03 [KRYTYCZNY — WDROŻONY / NAPRAWIONY w Etapie 3B+3C]: Główne warstwy Fali 14 (`Base`, `TierM1`, `Tier0`) są martwe i nigdy się nie aktywują
- **Objaw w grze:** W `78:30` (Fala 14) na domyślnym poziomie `0` główne oddziały z 6 Settlementów w ogóle się nie pojawiają (wychodzą tylko Szakale, atak na Trade Line i Saperzy).
- **Miejsce w kodzie:** `setup_init_aura_and_waves()` w `horde_waves.py` (pętla `for layer_name, l_comp, start_enabled, layer_list in layer_specs:`).
- **Przyczyna techniczna:** Dla Fali 14 `is_endless_last = True`, więc dla warstw `Base`, `TierM1` i `Tier0` ustawiane jest `start_enabled = not is_endless_last` (`False`), a warunek tworzenia triggera uzbrajającego pętlę Endless brzmi `if is_endless_last and start_enabled:` (`True and False`), przez co triggery `03_Enable_Endless_*` nigdy nie powstają.

### BUG-04 [WYSOKI — WDROŻONY / NAPRAWIONY w Etapie 2]: Błąd zaokrąglania w `scale_comp()` gubiący jednostki specjalne nawet na domyślnym Poziomie `0` (`100%`)
- **Objaw w grze:** Dla grup liczących `2` jednostki w definicji fali (np. 2 Snajperów w Fali 3, 2 Arcymagów w Falach 8–11, 2 Moździerze w Falach 8–11, 2 Żelazne Słonie w Falach 7–8) na **każdym poziomie trudności od `-2` do `+2` spawnuje się tylko 1 jednostka**. Z kolei dla `3` jednostek na poziomie `0` spawnuje się `4`.
- **Miejsce w kodzie:** `scale_comp()` w `horde_waves.py`.
- **Przyczyna techniczna:** Niezależne zaokrąglanie `round()` (ties-to-even) pięciu warstw (`0.60`, `0.20`, `0.20`, `0.25`, `0.25`). Dla `cnt = 2`: `round(1.2) = 1`, `round(0.4) = 0`, `round(0.4) = 0`, `round(0.5) = 0`, co daje w sumie `1` jednostkę zamiast `2` lub `3`.

### BUG-05 [WYSOKI — WDROŻONY / NAPRAWIONY w Etapie 5]: Błędy w cyklu Globalnej Aury Arcymaga Tarczy (`02a` / `02d`) — blokada wyłączenia przez obozowego Imama oraz ryzyko kumulacji `+60/+60` pancerza
- **Objaw w grze:**
  1. Po zabiciu Imama (`P7`) przed Bramą Centralną `(104, 114)` jednostki Hordy (`P5–P8`) nie tracą bonusu `+30/+30` pancerza, jeśli w obozie `G2_Mages` `(148, 72)` został wcześniej zespawnowany drugi Imam.
  2. Jeśli Imam z Fali 4 przeżyje pod bramą do nadejścia Fali 5, fala ponownie wykonuje `activate_trigger(t_shield_on)`, nakładając bonus `+30/+30` po raz drugi (`+60/+60` pancerza).
- **Miejsce w kodzie:** `t_shield_on` (`02a`) oraz `t_shield_off` (`02d`) w `horde_waves.py`.
- **Przyczyna techniczna:** `t_shield_off` używa globalnego warunku `own_fewer_objects(..., quantity=0)` na całą mapę zamiast sprawdzenia strefy 25 kratek wokół Bramy Centralnej (`objects_in_area` z `inverted=1`), a triggery fal bezwarunkowo wywołują `activate_trigger(t_shield_on)`.

### BUG-06 [ŚREDNI — WDROŻONY / NAPRAWIONY w Etapie 6A]: Smycz terytorialna (`Garrison_Leash_*`) i detektory nie są wyłączane po zniszczeniu Questu lub Settlementu
- **Objaw w grze:** Gdy fala Hordy przechodzi w pobliżu ruin wcześniej zniszczonego Settlementu lub Questu, działający w pętli co 3s trigger `Garrison_Leash_*` przechwytuje jednostki z fali i zawraca je rozkazem `attack_move` do środka ruin. Ponadto zburzenie budynku z daleka zostawia uzbrojony detektor.
- **Miejsce w kodzie:** `add_guarded_camp_with_leash()` w `horde_waves.py` oraz `t_q1..t_q4` i `t_destroy` w `horde_quests.py`.

### BUG-07 [ŚREDNI — WDROŻONY / NAPRAWIONY w Etapie 4]: Kumulacyjny dryf HP przy przełączaniu poziomów ujemnych (`-1`, `-2`) w Sanktuarium Balansu
- **Objaw w grze:** Kilkukrotne przejście `0 -> -1 -> 0` w Sanktuarium Balansu trwale zmienia HP jednostek wroga.
- **Miejsce w kodzie:** `apply_king_reset_and_safe_stat_shift()` w `horde_quests.py`.
- **Przyczyna techniczna:** Użycie `Operation.MULTIPLY` z `0.85` przy zejściu w dół i `1.18` przy powrocie w górę ($0.85 \times 1.18 = 1.003$ oraz obcinanie części ułamkowych po każdej operacji).

### BUG-08 [ŚREDNI — WDROŻONY / NAPRAWIONY w Etapie 4]: Opóźnienie pierwszego ticku wszystkich 3 biegów eskalacji o +5 minut
- **Objaw w grze:** Pierwszy bonus eskalacji z `20:00` wpada dopiero w `25:00`, drugi bieg z `45:00` dopiero w `50:00`, a trzeci z `55:00` dopiero w `60:00`.
- **Miejsce w kodzie:** `04a_Enable_Escalation_At_20m` .. `04f_Endgame_Horde_Escalation_Every_5m` w `horde_waves.py`.
- **Przyczyna techniczna:** Trigger włączający (`04a`, `04c`, `04e`) jedynie aktywuje trigger pętlowy (`04b`, `04d`, `04f` z `timer=300`), który odlicza swoje pierwsze 300s dopiero od momentu aktywacji.

### BUG-09 [ŚREDNI — WDROŻONY / NAPRAWIONY w Etapie 6B]: Kolizja Baszt (`KEEP`) i wież strażniczych Karawanseraju (`Q1`) ze szlakiem handlowym
- **Objaw w grze:** Po zburzeniu Targowiska Q1 `(154, 190)` dwie boczne wieże strażnicze P5 na `(149, 187)` i `(159, 187)` nadal ostrzeliwują wozy handlowe w korytarzu `y = 189..199`, a Baszty (`KEEP`) stawiane na `y = 190` wchodzą w światło drogi handlowej.
- **Miejsce w kodzie:** `06_Quest1_Build_Trade_Wall_And_Pop` w `horde_quests.py`.

### BUG-10 [NISKI — WDROŻONY / NAPRAWIONY w Etapie 1B]: Duplikacja `wave_definitions` i zanieczyszczenie słownika `ctx`
- **Miejsce w kodzie:** W `horde_waves.py` znajduje się zduplikowana tablica `wave_definitions`, a słownik `ctx` przekazuje z `horde_map.py` i `horde_waves.py` zmienne tymczasowe z pętli (`ai_p`, `h_p`, `m_id`, `r_id`, `s_key`, `sx`, `sy`, `u_id`, `wx`).

### BUG-11 [ŚREDNI — WDROŻONY / NAPRAWIONY w Etapie R3]: Kolizja spawnów i rozkazów `Szakale_EcoRaid` (`P7`) z armią `G2_Mages` na `(116, 114)`
- **Objaw w grze:** W falach nieparzystych oraz trybie Endless Szakale spawnowały się na tych samych współrzędnych `(116, 114)` co główna armia z Klasztoru `G2_Mages`, a rozkaz `move` wydawany Szakalom w promieniu 8 kratek nadpisywał `attack_move` armii głównej.
- **Naprawa:** Rozdzielono punkty spawnu: w falach nieparzystych i Endless Szakale spawnują się na `(52, 86)` pod Bramą Północną, a w falach parzystych na `(116, 162)`.

### BUG-12 [ŚREDNI — WDROŻONY / NAPRAWIONY w Etapie R4]: Blokowanie Sanktuarium Balansu przez `State_Sanctuary_Unlocked` i brak skalowania rajdów
- **Objaw w grze:** Gracz 1 mógł zmienić poziom trudności wyłącznie w wąskich oknach czasowych między falami (`State_Sanctuary_Unlocked`), a rajdy Szakali i Ataki na Szlak Handlowy nie skalowały się z poziomem trudności.
- **Naprawa:** Całkowite odblokowanie Sanktuarium (usunięcie `State_Sanctuary_Unlocked`, `Close_Window` oraz `Relay2s`), odwrócona topologiczna rejestracja 8 triggerów `09_Diff_*` zabezpieczająca przed wielokrotnym przeskokiem poziomu w jednym ticku silnika oraz wbudowanie skalowania `scale_comp_for_level` dla ataków na szlak handlowy i rajdów Szakali bezpośrednio w warianty fal `Diff_{tag}`.

### BUG-13 [NISKI — WDROŻONY / NAPRAWIONY w Etapie R5]: Rozbieżność wartości eskalacji w dokumentacji i komunikatach czatu
- **Objaw w grze:** Teksty w `horda.md` i czacie podawały inne przyrosty HP eskalacji niż stałe zaimplementowane w słowniku `BALANCE` (`+5/+9/+10 HP`).
- **Naprawa:** Zsynchronizowano opisy eskalacji w `horde_config.py` (`populate_ingame_scenario_descriptions`), `horda.md` oraz powiadomieniach czatu: od 20:00 +5 HP/+1 Atak co 5 min; od 45:00 dodatkowo +9 HP/+1 Atak co 5 min (suma: +14/+2); od 55:00 dodatkowo +10 HP/+2 Atak co 5 min (suma: +24/+4).

### BUG-14 [NISKI — WDROŻONY / NAPRAWIONY w Etapie R5]: Błędne współrzędne Settlementów w `horda.md`
- **Objaw w grze:** Dokumentacja `horda.md` podawała historyczne współrzędne obozów sprzed optymalizacji ukształtowania terenu.
- **Naprawa:** Zaktualizowano współrzędne 6 Settlementów w `horda.md` do rzeczywistych: G1 Północny (76, 72), G1 Wschodni (132, 152), G2 Snajperzy (68, 34), G2 Magowie (148, 72), G3 Północ (142, 24), G3 Wschód (176, 56).

### BUG-15 [NISKI — WDROŻONY / NAPRAWIONY w Etapie R1]: Zduplikowane listy `PLAYER_*` oraz cichy filtr nieznanych argumentów w `safe_call`
- **Objaw w kodzie:** Podwójna definicja `PLAYER_RANGED_UNITS` itp. w `horde_config.py` oraz ukrywanie literówek w argumentach funkcji parsera przez `safe_call`.
- **Naprawa:** Usunięto duplikaty oparte na surowych ID, uszczelniono `safe_call` rzucający `TypeError` przy nieznanych kluczach oraz usunięto błędny parametr `object_list_unit_id` w `objects_in_area`.

### BUG-16 [ŚREDNI — WDROŻONY / NAPRAWIONY w Etapie R6]: Luki w testach jednostkowych (`all()` na pustych kolekcjach i pominięte ID)
- **Objaw w testach:** Asercje `all(...)` przechodziły na pustych kolekcjach (vacuous truth), a testy jednostkowe sprawdzały fikcyjne ID `375` i nie weryfikowały pełnego zestawu obiektów `create_object` w pliku binarnym.
- **Naprawa:** Uszczelniono asercje w `test_horde_scenario.py` (dodano `assertGreater(len(...), 0)`), zamieniono ID na `UnitInfo.ELITE_JANISSARY.ID` (557), wdrożono pełny skan wszystkich triggerów AI pod kątem `ENEMY_UNIT_REGISTRY`, dodano test geometrii separacji smyczy i spawnów P7 oraz testy odwróconego porządku topologicznego triggerów `09_Diff_*`. Łączna liczba testów wzrosła do 20/20.

### BUG-17 [ŚREDNI — WDROŻONY / NAPRAWIONY w Etapie R3]: Przechwytywanie nowo narodzonych fal przez smycze garnizonowe (`Garrison_Leash_*`)
- **Objaw w grze:** Wcześniejszy promień smyczy (`ring_inner=9, ring_outer=20`) kolidował ze spawnami fal Settlementów położonymi zbyt blisko obozów (np. `(120, 162)` przy `G1_East`), co powodowało zawracanie jednostek fali do wnętrza obozu.
- **Naprawa:** Zwiększono `ring_inner` do `14`, dodano zabezpieczenie przed degenerate bounding box (`ax1 >= ax2 or ay1 >= ay2`) oraz odsunięto wszystkie punkty spawnu fal na odległość Czebyszewa `>= 24` od obozów danego gracza AI.

### BUG-18 [ŚREDNI — WDROŻONY / NAPRAWIONY w Etapie R2]: Brak mutacji archetypów `01b` dla wszystkich graczy AI i nadpisywanie statystyk przez technologie Kuźni/Stajni/Uniwersytetu (`01d–01f`)
- **Objaw w grze:** Jednostki specjalne należące do innych graczy AI (np. Onagery P8 z `G3_East`, Berserkerzy P6 z wyłomów) nie otrzymywały archetypów specjalnych i `ATTR_BLAST_ATTACK_LEVEL = 2`. Ponadto zbadanie technologii Kuźni/Stajni w `01d–01f` nadpisywało zbalansowane statystyki (np. atak i pancerz Żelaznego Słonia, Szakala, Berserkera, Kamikaze).
- **Naprawa:** Zastosowano mutacje `01b` w pętli dla wszystkich `ai_players` (P5–P8), wdrożono `TECH_BLOODLINES` w `01d` dla wszystkich AI z korektą `-20 HP` dla Szakala, oraz wprowadzono funkcję `enforce_specialized_unit_caps` wymuszającą stałe pułapy statystyk na końcu `01d`, `01e` i `01f`.

### BUG-19 [NISKI — WDROŻONY / NAPRAWIONY w Etapie R3]: Brak buffa prędkości dla `TRADE_CART_FULL`, brak `PlayerId.SEVEN` w `02e` oraz ryzyko zablokowania budowy muru Q1 przez jednostki
- **Objaw w grze:** Po zrobieniu Q1 pełne wozy handlowe jeździły z bazową prędkością, jednostki P7 przed bramami nie były spychane w głąb bazy w `02e`, a jednostki stojące na linii budowy muru na `y=186` mogły zablokować spawn segmentów muru.
- **Naprawa:** Dodano `teleport_object` dla pasa `105..199, 183..187`, dodano buff dla `TRADE_CART_FULL` w Q1 oraz włączono P7 do pętli `02e`.

### BUG-20 [KRYTYCZNY — WDROŻONY / NAPRAWIONY w Etapie R7]: Przepełnienie 6-kolumnowej siatki spawnu (`dy > 8`) i kolizje skrajnych kolumn ze smyczami `Garrison_Leash_*` oraz drzewami
- **Objaw w grze:** Przy 6 kolumnach (`dx = (idx % 6) - 3, dy = (idx // 6) - 3`) w późnych falach (do 93 jednostek w `G3_North` i 92 w `G1_North` na poziomie `+2`) współrzędna `dy` osiągała `+12`, wykraczając poza wyciętą polanę (`radius=6`) i poza obszar rozkazu `attack_move` (`±8`), przez co do 21 jednostek na obóz lądowało w lesie lub stało bezczynnie do końca gry. Ponadto skrajne kolumny spawnu `G1_East` `(108, 162)` (`x=103` za bramą graczy oraz `x=113` w odległości `19 <= 20` od smyczy obozu `132, 152`) i odwetu `05_Settlement_Destroyed_*` `(118, 114)` (`x=123` w odległości `19 <= 20` od smyczy `Quest3_SiegeVault` `142, 118`) wchodziły w pierścienie `Garrison_Leash_*`, a spawny saperskie na wschodzie `(110, 140)` zahaczały o nieścięty las (`x=105..109, y=135..136`).
- **Naprawa:** Poszerzono siatkę w `add_spawn_and_attack_effect` do 11 kolumn (`dx = (idx % 11) - 5, dy = (idx // 11) - 5`, mieszcząc do 121 jednostek w `[-5..+5, -5..+5]`), zwiększono promień wycinania drzew wokół punktów zbiórki fal w `horde_map.py` do `radius=7` (z zachowaniem pełnych 66 drzew w `north_breach_box` i 66 drzew w `east_breach_box`), przesunięto spawn fal `G1_East` na `(117, 178)`, odwet Settlementów na `(116, 114)` oraz wschodni spawn saperski na `(115, 140)`.

### BUG-21 [WYSOKI — WDROŻONY / NAPRAWIONY w Etapie R7]: Niekompletne technologie Kuźni/Stajni/Koszar/Uniwersytetu dla jednostek regularnych AI (`01d–01f`)
- **Objaw w grze:** Gracze AI badali tylko wycinkowe technologie (np. `P8` nie badał technologii łuczniczych dla `Crossbowman`/`Arbalester`/`Heavy Cav Archer` ani pancerza piechoty dla `Pikeman`/`Halberdier`; `P7` nie badał pancerza kawalerii dla `Knight`/`Cavalier`/`Paladin`; `P6` nie badał ulepszeń piechoty dla `Halberdier`/`Huskarl`; `P5` nie badał ulepszeń kawalerii i łuczników).
- **Naprawa:** Zunifikowano badanie pełnego zestawu technologii w `01d` (`8:30`), `01e` (`18:00`) i `01f` (`34:30`) dla wszystkich `ai_players` (`P5–P8`) oraz rozszerzono `enforce_specialized_unit_caps` o zamrożenie prędkości Żelaznego Słonia (`0.52`) po zbadaniu `TECH_HUSBANDRY`.

### BUG-22 [ŚREDNI — WDROŻONY / NAPRAWIONY w Etapie R7]: Jednoflankowe rajdy Szakali w Trybie Endless (`03_Endless_G2_Mages_Diff_*`)
- **Objaw w grze:** W Trybie Endless wszystkie Szakale spawnowały się wyłącznie na północy `(52, 86)` i uderzały tylko na `eco_raid_targets[0]` (bazę P3), zostawiając południowo-wschodnią flankę ekonomiczną (P2 i P4) bez presji.
- **Naprawa:** Podzielono Szakale w `03_Endless_G2_Mages_Diff_*` na dwie równomierne grupy: `n_north = (total_r + 1) // 2` ze spawnu `(52, 86)` z rozkazem `move` na `(54, 119)` (pomiędzy P3 i P1) oraz `n_east = total_r // 2` ze spawnu `(116, 162)` z rozkazem `move` na `(54, 170)` (pomiędzy P2 i P4).

### BUG-23 [NISKI — WDROŻONY / NAPRAWIONY w Etapie R7]: Podwójne wczytywanie pliku binarnego w `test_horde_scenario.py` i martwe pliki w repozytorium
- **Objaw w kodzie:** `AoE2DEScenario.from_file(str(OUTPUT_SCENARIO))` było wywoływane dwukrotnie (~31.4s), na końcu `test_horde_scenario.py` znajdował się zduplikowany blok `if __name__ == "__main__":`, w `DEBUG_LOG.md` zduplikowana sekcja `Wdrożenie 7`, a w katalogu roboczym leżały martwe pliki `split_into_modules.py` oraz `generate_horde_quests_scenario_monolith.bak`.
- **Naprawa:** Wprowadzono cache `get_compiled_scenario()` skracający czas testów o połowę (~15s), rozbudowano zestaw testów do 23/23, oczyszczono duplikaty i usunięto martwe pliki pomocnicze.

### BUG-24 [WYSOKI — WDROŻONY / NAPRAWIONY w Etapie R7]: Martwa gałąź `hasattr(trigger.new_effect, "move")` w `add_spawn_and_attack_effect` (`horde_waves.py`)
- **Objaw w grze:** W `AoE2ScenarioParser` efekt ruchu bez zatrzymywania się na froncie nazywa się `task_object` (`EffectId.TASK_OBJECT` z `action_type=ActionType.MOVE`), a nie `move`. Przez użycie cichego warunku `if ignore_frontline_move_only and hasattr(trigger.new_effect, "move"):` parametr `ignore_frontline_move_only=True` dla Szakali Dywersyjnych był zawsze ignorowany i Szakale otrzymywały zwykły `attack_move`, zatrzymując się na pierwszych murach/jednostkach przed bramą zamiast wjeżdżać pod Town Centery graczy.
- **Naprawa:** Zastąpiono martwy warunek `hasattr(..., "move")` bezpośrednim wywołaniem `trigger.new_effect.task_object(..., action_type=ActionType.MOVE)`.

### BUG-27 [WYSOKI — WDROŻONY / NAPRAWIONY w Etapie R14]: Przecięcia detektorów `PoI 2`/`PoI 3` z garnizonami, budzenie garnizonów przez `MAP_REVEALER`, brak filtrów leczenia `Q2`/`P4` oraz wyścig Zegara Fal z Boss Fightem
- **Objaw w grze:**
  1. `PoI 3 (64, 88)` leżał wewnątrz detektora `G1_North (56..96, 52..92)`, a `PoI 2 (128, 174)` zahaczał o detektor `G1_East (112..152, 132..172)`.
  2. Detektory `Garrison_Detect_*` bez filtra `object_type=ObjectType.MILITARY` liczyły dowolne obiekty (w tym `MAP_REVEALER`).
  3. `06_Quest2_Shield_Loop` nie filtrował `ObjectType.BUILDING` (mógł leczyć stojące w środku jednostki), a `06d_P2_QM_Eco_T2/T3` miał nakładające się prostokąty leczenia dla `P4` (`0..110` vs `105..199`).
  4. `07a` nie zatrzymywał Zegara Fal (`00_Wave_Timer_*`), a warunek Słoni w `07b_Boss_Elephant_Guard_Heal` obejmował całą mapę `0..199` (samotny Słoń w ruinach `G3` leczył Chana).
- **Naprawa:** Przeniesiono `PoI 2` na `(124, 178)` i `PoI 3` na `(50, 90)` z detektorami `r=3` (`PoI 1`: `27..33, 73..79`, `PoI 2`: `121..127, 175..181`, `PoI 3`: `47..53, 87..93`), dodano `object_type=ObjectType.MILITARY` (`quantity=1`) w `add_guarded_camp_with_leash`, dodano `object_type=ObjectType.BUILDING` w `06_Quest2_Shield_Loop`, przesunięto mur P4 na `111..199, 183..187`, wyłączono Zegar Fal w `07a` (`00_Wave_Timer_Boss_Banner`) oraz ograniczono strefę warunku Słoni w `07b_Boss_Elephant_Guard_Heal` / `Disable_Heal` do `(40, 90, 135, 175)`.

### BUG-28 [KRYTYCZNY — WDROŻONY / NAPRAWIONY w Etapie R15]: Desynchronizacja *Out of Sync* w `40:00`, nakładająca się bez limitu eskalacja `04b+04d+04f`, globalna aura Imama na wszystkich frontach oraz zbyt pancerne Moździerze (wnioski z playtestu 2026-11-16)
- **Objaw w grze:** Podczas pierwszego pełnego, 62-minutowego playtestu kooperacyjnego (`v7.0.3`, 2026-11-16) w `40:00` (`2400 s`) wystąpiła desynchronizacja *OOS* w chwili jednoczesnego spawnu Fali 7, pętli `04b` (`300 s`) i `02e` (`15 s`); w późnej grze (Fale 9–11, porażka o `62:21`) trzy pętle eskalacji działały równocześnie bez górnego pułapu (`+20 HP / +2 Atk` co 5 min), Arcymag dawał `+8/+8` pancerza wszystkim armiom `P5–P8` na całej mapie, Moździerze skalowały się z `350 HP` w górę, a krótkie `45s` ostrzeżenie o wyłomie oraz ciasne fale co `5,5 min` uniemożliwiały kontratak.
- **Naprawa (`v7.0.4`):** Rozrzedzono Fale 7–14 (`2430..5520 s`) i Endless (`6120 s+`, co `600 s`), dodano wczesne alarmy wyłomów na `120 s` przed wycinką (`3120 s` i `4440 s`) + `30 s` (`3210 s` i `4530 s`), przesunięto fazowo `02e` na `17 s` oraz Biegi Eskalacji na `+17 s` (`1217/2117/3317 s`) z wzajemnym wyłączaniem `04b -> 04d -> 04f` i twardym wyłącznikiem `04g` w `65:30` (`+67 HP, +9 Atk`), zawężono pancerz Imama `+8/+8` wyłącznie do `PlayerId.SEVEN` (z podniesieniem leczenia obszarowego w strefie do `+25 HP/3s`) oraz zmieniono Moździerze na rolę *Glass Cannon* (`70 HP`, pancerz `0/3`, `scales_hp=False`, spowolnione pociski `3.2` dla `P6/P8`).

### BUG-29 [WYSOKI — WDROŻONY / NAPRAWIONY w Etapie R16]: Kolizje fazowe timerów (`02e`, `01d–01f`, `04c`/`04e`), kumulacja 154 jedn. w F12, nieskalowane wyłomy F9/F12, cichy cooldown Kwatermistrza P2 oraz artefakty finału (audyt `Opus 5.5` / `Sonnet 5.5` / `GPT 5.6 Sol`)
- **Objaw w grze:** (1) Odnowienie Kwatermistrza `P2` co `240s` było słabo widoczne w walce (brak dźwięku i wyróżnionego komunikatu); (2) Wyłomy saperskie `F9`/`F12` spawnowały stałą liczbę jednostek niezależnie od Sanktuarium `-2..+2`; (3) W Fali 12 (`76:00`) na wschodzie kumulowały się F12 + Wyłom Wschodni (`42`) + 3. Rajd Handlowy (`39`) dając `154` jednostki naraz; (4) `02e` (`17k`) wypadał w `510s` (F1) i wielokrotnościach `510s`, badania `01d–01f` (`510/1080/2070s`) nakładały się dokładnie na spawny F1/F3/F6, a `04c`/`04e` (`2117/3317s`) trafiały w tę samą sekundę co ticki `04b`/`04d`; (5) W `07a`/`07b` aura Imama `02a–02d` pozostawała aktywna w finale (mogąc zostawić `+8/+8` na `P7`), pełna Furia Settlementów (`+84 HP / +8 Atk`) zawyżała HP eskorty Chana, a prostokąt Słoni `(40..135, 90..175)` nie obejmował okolic TC `P2/P3` (`x=32`).
- **Naprawa (`v7.0.5`):** Dodano dźwięk `Play_Tribute_Received` (`P2`), flarę `(4, 164)` i czytelny alert w `06d_P2_QM_Cooldown_T*_240s`; rozbito spawny wyłomów F9/F12 na 5 wariantów `_Diff_{M2..P2}` przez `scale_comp_for_level` (podpiętych pod `G2_Snipers`); przeniesiono 3. Rajd Handlowy z F12 (`4560s`) na F13 (`5040s`); opóźniono start `02e` o `11s` (`02e_Start_Push_Loop_At_11s` -> `11 + 17k` s), przesunięto `01d–01f` o `+23s` (`533/1103/2093s`) oraz `04c`/`04e` o `+1s` (`2118/3318s`); w `07a` dodano `07a_Reset_Mage_Shield_If_Active`, wyłączono `02a–02d`, zdjęto połowę Furii Settlementów z `P8` (`-42 HP, -4 Atk`) oraz rozszerzono strefę Słoni Bossa na `(15, 85, 140, 185)`.

### BUG-30 [WYSOKI — WDROŻONY / NAPRAWIONY w Etapie R19]: Niewidoczne flary (`112`), brakujący dźwięk QM (`"Play_Tribute_Received"`), niełapalny Kurier (`1.05`), samobójczy snipe obozów (`Q3/G2/G3`), zapadanie fal `W06–W14` oraz słaby i mało czytelny finał `07b` (wnioski z powtórki `3P` `01:07:20`)
- **Objaw w grze:** Analiza pełnej powtórki `3P` (`01:07:20`, zero OOS) ujawniła: (1) stała `FLARE_UNIT_ID = 112` wskazywała na `SMALL_TEMP_MAP_REVEAL` zamiast prawdziwej flary mapy (`274`), a `"Play_Tribute_Received"` nie istniał w tabeli zdarzeń Wwise AoE2:DE i Kwatermistrzowi `P2` brakowało stałego banera gotowości w `Objectives`; (2) Kurier Chana poruszał się z prędkością `1.05` pod Mgłą Wojny i uciekał za szybko; (3) pojedyncze budynki główne w `Q3`, `G2` i `G3` umożliwiały samobójczy snipe kawalerią/taranami bez oczyszczenia obozu; (4) po wczesnym zburzeniu Settlementów fale `W06–W14` traciły presję, a profil `3P` (`0.78`) / `2P` (`0.58`) był zbyt łagodny ekonomicznie i liczebnie; (5) jednoczesne uderzenie 3 bram z `07b` (`4500 HP`) bez wcześniejszego beaconu było zbyt ciche i mało wyczuwalne.
- **Naprawa (`v7.3.0`):** Rozdzielono `FLARE_UNIT_ID = 274` i `TEMP_MAP_REVEAL_ID = 112`, dodano poprawne dźwięki (`Play_Tribute`, `Play_Under_Attack`, `Play_Wonder_Started`), `reveal: bool` w `send_highlight_chat()` oraz baner `06d_P2_QM_Ready_Banner`; spowolniono Kuriera do `0.48` z nazwami sektorów i 3 pingami `flara 274 + reveal 112` (`0s/45s/90s`); wdrożono wielobudynkowe cele, czyszczenie strefy (`<=3` w `±16`/`±18`), lokalną odsiecz antykawalerii (`06c_Relief_*`) oraz tarczę Zamków bocznych `G3` (`+250 HP/2s`); podbito skalę `3P`/`2P`, koszyki `B2/B3` i dodano stałą Gwardię Chana (`W06–W14`); podniesiono Chana na `6500 HP` (`10/12`), dodano podłogę `boss_scale_floor` (`0.85/0.70`), rozdzielono skrzydła `07a2` (`30s`) i ostrzeżenie `07a3` (`45s`) od `07b` (`60s`, potrójna flara `274` + `112` + `Play_Wonder_Started`) oraz pętlę `07b_Boss_Beacon_15s`.

---

## 5. Definicja Bazowego HP, Centralny Rejestr Jednostek i Balans

### Definicja `base_hp` w `ENEMY_UNIT_REGISTRY`
Wartość `base_hp` w rejestrze oznacza **bazowe HP jednostki w tym scenariuszu po zastosowaniu jej archetypu specjalnego w `01b` i ulepszeń ery Imperialnej (oraz `Bloodlines` dla jednostek konnych `P7`), ale przed modyfikacją Sanktuarium Balansu, eskalacją czasową, adaptacją Questów i Furią Settlementów**.  
Na podstawie `base_hp` dla każdej jednostki ze skalowaniem HP (`scales_hp = True`) wyliczana jest stała, odwracalna delta całkowita dla poziomów ujemnych (`-1` oraz `-2`):
$$\text{hp\_delta\_down} = \max\left(2, \left\lfloor \frac{\text{base\_hp} \times 15 + 50}{100} \right\rfloor\right)$$
Dzięki temu przejście `0 -> -1` odejmuje dokładnie `hp_delta_down` (ok. 15% bazowego HP), `0 -> -2` odejmuje `2 * hp_delta_down` (ok. 30% bazowego HP), a powrót `-2 -> -1 -> 0` dodaje dokładnie te same liczby całkowite (zerowy dryf).

### Problemy balansowe i pokrycia jednostek do naprawy:
1. **Ochrona niskiego ataku Żelaznego Słonia-Tanka (`ELITE_BATTLE_ELEPHANT_ID = 1134`, P8):**
   - Żelazny Słoń ma zadawać dokładnie `3` obrażenia jednostkom (`armor_class = 4`) i `+220` budynkom (`armor_class = 11, 21`).
   - Musi mieć ustawione `attack_class = None` oraz `scales_hp = True` w `ENEMY_UNIT_REGISTRY` (aby żadne źródło — ani eskalacja, ani Sanktuarium, ani Questy, ani Furia Settlementów — nie zwiększało mu ataku w jednostki), a w triggerach Kuźni AI (`01d`, `01e`, `01f`) po zbadaniu `Forging` / `Iron Casting` / `Blast Furnace` przez `P8` jego atak w klasie `4` musi być natychmiast resetowany do `3`.
2. **Jednolita funkcja modyfikacji statystyk we wszystkich modułach:**
   - Zabrania się utrzymywania lokalnych list `enemy_melee_units` i `enemy_ranged_units` w `horde_quests.py`. Wszystkie bonusy w `horde_waves.py` i `horde_quests.py` muszą wywoływać wspólne funkcje oparte wyłącznie na `ENEMY_UNIT_REGISTRY`.
3. **Uzupełnienie list jednostek/budynków graczy (`Q2` i `Q4`) oraz stopniowanie Furii Settlementów (`Grade 1–3`):**
   - W `Q2` dopisać `ELITE_STEPPE_LANCER` (`1372`) i `HEAVY_CAMEL_RIDER` (`330`).
   - W `Q4` dopisać `BuildingInfo.SIEGE_WORKSHOP.ID` (`49`), `MILITIA` (`74`) i linię `EAGLE_WARRIOR` (`751`, `753`, `752`), a docelowe HP Imama po `Q4` ustawić na `120`.

---

## 6. Twarde reguły techniczne silnika AoE2: DE i `AoE2ScenarioParser`

1. **Zakaz efektów wywołujących crash C++ (`AoE2DE_s.exe`):**
   - **NIGDY** nie używaj `new_effect.display_timer`, `new_effect.display_instructions` ani ujemnego `new_effect.tribute`. Do zasobów i limitu populacji (`RES_BONUS_POP_CAP = 32`) używaj wyłącznie `modify_resource` z `Operation.ADD`.
2. **Zabezpieczenie przed `uint8` underflow (`5 + 247` ataku) w `modify_attribute`:**
   - Nigdy nie modyfikuj `armor_class = 4` (melee) na jednostkach strzeleckich ani `armor_class = 3` (pierce) na jednostkach wręcz.
   - Nigdy nie odejmuj ataku ani pancerza (`Operation.SUBTRACT`) poniżej wartości bazowych.
3. **Oficjalne ID atrybutów silnika Genie:**
   - `ATTR_HIT_POINTS = 0`, `ATTR_LINE_OF_SIGHT = 1`, `ATTR_MOVEMENT_SPEED = 5`, `ATTR_ARMOR = 8`, `ATTR_ATTACK = 9`, `ATTR_ATTACK_RELOAD_TIME = 10`, `ATTR_MAXIMUM_RANGE = 12`, `ATTR_WORK_RATE = 13`, `ATTR_MINIMUM_RANGE = 20`, `ATTR_BLAST_WIDTH = 22`, `ATTR_SEARCH_RADIUS = 23`, `ATTR_HERO_STATUS = 40`, **`ATTR_BLAST_ATTACK_LEVEL = 44`**, `ATTR_REGENERATION_RATE = 109`.
4. **Parametry `objects_in_area` w `AoE2ScenarioParser`:**
   - Warunek `new_condition.objects_in_area` przyjmuje `source_player`, `object_list` (ID jednostki), `area_x1`, `area_y1`, `area_x2`, `area_y2`, `quantity`, `inverted`. Nie przekazuj nieistniejącego argumentu `object_list_unit_id` do `objects_in_area`.
5. **Zgodność z linterem Ruff:**
   - Kod musi przechodzić `ruff check` bez ostrzeżeń (`I001`, `F401`, `PIE808`, `PLR1730`, `SIM102`, `RUF046`, `SIM210`, `S110`, `BLE001`).

---

## 7. Historia wdrożeń i weryfikacji binarnej

### Wdrożenie 1: Etap 0 oraz Etap 1A (`BUG-02`) [STATUS: OK]
- **Commit bazowy:** `8ed70e5a390b399aab71a059a624b7956f18bd8b`.
- **Preflight Check (Etap 0):** Serializacja `trigger_active` round-trip powiodła się (`Conds: 1 Target: True`).
- **BUG-02 (Etap 1A):** Ustawiono `ATTR_BLAST_ATTACK_LEVEL = 44` na wartość `2` dla `SIEGE_ONAGER_ID` (`PlayerId.SIX`) w triggerze `01b_Apply_Specialized_Unit_Archetypes`.
- **Weryfikacja binarna:** Potwierdzono obecność efektu `modify_attribute` (`object_attributes == 44`, `quantity == 2`) w wyjściowym pliku `.aoe2scenario`.

### Wdrożenie 2: Etap 1B (`BUG-10`, Balans), Etap 2 (`BUG-04`), Etap 6B (`BUG-09`) [STATUS: OK]
- **BUG-10 & Balans (Etap 1B):**
  - Utworzono dataclasses `WaveDefinition` i `EnemyUnitSpec` oraz `ENEMY_UNIT_REGISTRY` (26 typów jednostek wroga) w `horde_config.py`.
  - Zunifikowano funkcję `add_enemy_combat_buff` (wyłącznie `ENEMY_UNIT_REGISTRY`).
  - W triggerach Kuźni AI `01d`, `01e`, `01f` dodano natychmiastowy reset ataku Żelaznego Słonia (`1134`) do `3` (`BALANCE["tank_unit_atk"]`).
  - Usunięto 100 linii zduplikowanej tablicy `wave_definitions` z `horde_waves.py` oraz niepotrzebne klucze `enemy_melee_units` / `enemy_ranged_units` z `ctx`.
- **BUG-04 (Etap 2):**
  - Zaimplementowano deterministyczny algorytm `scale_comp_for_level` z metodą największych reszt, `HALF_UP` i gwarancją `mandatory_min_one`.
- **BUG-09 (Etap 6B):**
  - W `06_Quest1_Build_Trade_Wall_And_Pop` dodano `remove_object` dla wrogich Guard Tower P5 na `(145..165, 182..195)`.
  - Przesunięto mur na `y = 186` i baszty Keep na `y = 184`.
  - W `horde_map.py` zabezpieczono pas `x = 104..199, y = 183..188` przed spawnem drzew i nierównościami terenu.
- **Weryfikacja binarna:**
  - `01d`, `01e`, `01f`: potwierdzono reset ataku Słonia do `3`.
  - Testy jednostkowe `scale_comp_for_level`: puste składy `[]`, poziom `0` zachowany, poziom `+1` poprawnie zaokrąglony w górę, zachowanie `mandatory_min_one`.
  - `06_Quest1`: potwierdzono obecność `remove_object` (effect_type 15) dla wież P5 oraz 95 segmentów muru na `y = 186` i 6 baszt Keep na `y = 184`.
  - Analiza obiektów mapy: dokładnie 0 drzew w pasie `x = 105..199, y = 183..188`.


### Wdrożenie 4: Etap 4 (`BUG-07`, `BUG-08`), Etap 5 (`BUG-05`), Etap 6A (`BUG-06`) [STATUS: OK]
- **Etap 4 (Odwracalne delty HP i korekta 1. ticku eskalacji – naprawa `BUG-07`, `BUG-08`):**
  - W `apply_king_reset_and_safe_stat_shift` w `horde_quests.py` zastąpiono mnożenie floatami (`0.85` / `1.18`) stałymi liczbami całkowitymi `Operation.SUBTRACT` / `Operation.ADD` z `spec.hp_delta_down` z `ENEMY_UNIT_REGISTRY`.
  - W `horde_waves.py` w triggerach `04a_Enable_Escalation_At_20m`, `04c_Enable_LateGame_Escalation_At_45m` oraz `04e_Enable_Endgame_Escalation_At_55m` dodano natychmiastowe nałożenie pierwszego buffa `add_enemy_combat_buff` oraz powiadomienie czatu (punkty czasowe `20:00`, `45:00`, `55:00`).
- **Etap 5 (Dwustanowy automat Aury Arcymaga – naprawa `BUG-05`):**
  - W `horde_waves.py` triggery `02a` i `02d` przebudowano w automat skończony oparty na liście jednostek z `spec.receives_mage_shield` z `ENEMY_UNIT_REGISTRY`.
  - `02a_Mage_Global_Horde_Shield_On` ustawiono na starcie jako `enabled = True`, `looping = False`.
  - `02d_Mage_Global_Horde_Shield_Off` ustawiono na starcie jako `enabled = False`, `looping = False` z warunkiem `objects_in_area` (Imam P7 na 25 kratek wokół Bramy Centralnej) z `inverted = 1`, który po zniknięciu Imama zdejmuje pancerz i re-aktywuje `02a`.
  - Usunięto z triggerów fal jakiekolwiek aktywacje `02a`.
- **Etap 6A (Dezaktywacja garnizonów i smyczy po zniszczeniu – naprawa `BUG-06`):**
  - `add_guarded_camp_with_leash` zwraca teraz `(t_spawn, t_leash, detect_triggers)`, a uchwyty 10 obozów są przekazywane przez `ctx["camp_leash_handles"]`.
  - W `horde_quests.py` zdefiniowano `deactivate_camp_handles` i podpięto wyłączenie spawnu, smyczy oraz 4 detektorów graczy pod zniszczenie każdego z 4 Questów (`t_q1`, `t_q2`, `t_q3_unlock`, `t_q4`) oraz 6 Settlementów (`05_Settlement_Destroyed_*`).
  - Oczyszczono słownik zwracany przez `horde_map.py` ze zmiennych tymczasowych pętli.
- **Weryfikacja binarna wyjściowego `.aoe2scenario`:**
  - Przetestowano pełną symulację cyklu trudności `0 -> +1 -> +2 -> +1 -> 0 -> -1 -> -2 -> -1 -> 0` (928 efektów `modify_attribute`): dla wszystkich 26 jednostek z rejestru wykazano **dokładnie zerowy dryf statystyk ($\Delta\text{HP} == 0, \Delta\text{Atk} == 0$)**.
  - Potwierdzono obecność efektów `modify_attribute` oraz czatu w `04a`, `04c`, `04e` dla natychmiastowego pierwszego ticku eskalacji.
  - Potwierdzono stany początkowe automatu Arcymaga (`02a`: `enabled=1, looping=0`, `02d`: `enabled=0, looping=0` z `inverted=1` na obszarze Bramy Centralnej) oraz brak jakichkolwiek aktywacji `02a` z poziomu fal `03_W*`.
  - Potwierdzono deaktywację wszystkich 10 garnizonów (60 powiązań deaktywujących: 10× `Garrison_Spawn`, 10× `Garrison_Leash`, 40× `Garrison_Detect`).

### Wdrożenie 5: Etap 6C, Etap 7, Etap 8 [STATUS: OK] – ZAMKNIĘCIE ROADMAPY v6.3
- **Etap 6C (Nagrody Q2/Q4 i stopniowanie Furii Settlementów Grade 1–3):**
  - W `horde_config.py` wyeksportowano scentralizowane listy: `PLAYER_RANGED_UNITS`, `PLAYER_CAVALRY_UNITS`, `PLAYER_INFANTRY_UNITS`, `PLAYER_PROD_BUILDINGS`.
  - W `horde_quests.py` zaktualizowano triggery Q2 i Q4 (obejmując m.in. `Elite Steppe Lancer`, `Heavy Camel Rider`, `Siege Workshop`, `Militia` oraz linię `Eagle Warrior`).
  - W Q4 ustawiono docelowe HP Imama (`PlayerId.SEVEN`) na `120`.
  - Wdrożono trójstopniową gradację Furii Settlementów i kontrataków (`settlement_defs`):
    * **Grade 1 (`G1_North`, `G1_East`):** `+8 HP, +1 Atak`, odwet: `8x Cavalier + 10x Pikeman`.
    * **Grade 2 (`G2_Snipers`, `G2_Mages`):** `+12 HP, +1 Atak`, odwet: `10x Cavalier + 12x Halberdier`.
    * **Grade 3 (`G3_North`, `G3_East`):** `+16 HP, +2 Atak`, odwet: `1x Zelazny Slon + 12x Paladin + 14x Halberdier`.
- **Etap 7 (Kompleksowy walidator `test_horde_scenario.py`):**
  - Utworzono stały skrypt `test_horde_scenario.py` (19 testów jednostkowych, integracyjnych i binarnych w module `unittest`).
  - Pokrycie: algorytm `scale_comp_for_level` (puste składy, wielokrotne redukcje, monotoniczność 14 fal × 6 obozów × 5 poziomów), kompletność `ENEMY_UNIT_REGISTRY` (wszystkie 26 jednostek), matematyczny zerowy dryf Sanktuarium Balansu ($\Delta\text{HP} == 0, \Delta\text{Atk} == 0$), asercje binarne `.aoe2scenario` (znaczniki, izolacja BUG-01, zegary i bramki Endless BUG-03, automat Arcymaga BUG-05, deaktywacje garnizonów BUG-06, reset Kuźni, Blast Attack Level = 2 BUG-02, eskalacja BUG-08, mur i wieże Q1 BUG-09, gradacja Furii i nagrody Q2/Q4).
  - Wynik testu: **19/19 testów zaliczonych sukcesem (OK)**.
- **Etap 8 (Synchronizacja opisów i dokumentacji):**
  - Zaktualizowano `populate_ingame_scenario_descriptions` w `horde_config.py` oraz całą dokumentację `horda.md` do specyfikacji v6.3.
  - Zastosowano ścisłą precyzję matematyczną delty HP: **`-15% HP` na poziomie `-1`** oraz **`-30% HP` na poziomie `-2`** (dwukrotność delty 15%), natychmiastowe pierwsze ticki eskalacji w 20:00, 45:00 i 55:00 oraz dokładne wymiary wyrębu lasu (`6×11` na północy, `11×6` na wschodzie).

### Wdrożenie 7: Etapy R4, R5 oraz R6 — Zamknięcie v6.4 [STATUS: OK]
- **Etap R4 (Całkowite odblokowanie Sanktuarium Balansu i skalowanie rajdów — BUG-12):**
  - W `horde_waves.py` usunięto trigger `State_Sanctuary_Unlocked`, usunięto triggery zamykające okno `03_W*_Close_Window` oraz wbudowano skalowanie `scale_comp_for_level` dla `Szakale_EcoRaid` i `Trade_Line_Attack` bezpośrednio do wariantów `Diff_{tag}` obozów `G2_Mages` i `G3_East`.
  - W `horde_quests.py` usunięto `t_sanc_unlocked`, usunięto triggery przekaźnikowe `_Relay2s`, a 8 triggerów `09_Diff_*` zarejestrowano w odwróconym porządku topologicznym:
    * Pad górny: `id(P1->P2) < id(0->P1) < id(M1->0) < id(M2->M1)`
    * Pad dolny: `id(M1->M2) < id(0->M1) < id(P1->0) < id(P2->P1)`
    Gwarantuje to, że aktywowany kolejny trigger ma zawsze niższy `trigger_id` niż trigger aktualnie wykonywany, co uniemożliwia wielokrotny przeskok poziomu w jednym ticku silnika AoE2 bez konieczności stosowania blokad czasowych.
  - Zaktualizowano powitanie w `t_init` na wersję `v6.4`.
- **Etap R5 (Synchronizacja dokumentacji i opisów w grze — BUG-13, BUG-14):**
  - W `horde_config.py` w `populate_ingame_scenario_descriptions` zaktualizowano wersję na `v6.4`, usunięto opis blokad Sanktuarium, zaktualizowano opis eskalacji (od 20:00 +5 HP/+1 Atak co 5 min; od 45:00 dodatkowo +9 HP/+1 Atak co 5 min; od 55:00 dodatkowo +10 HP/+2 Atak co 5 min).
  - W `horda.md` zaktualizowano wersję na `v6.4`, zaktualizowano opis działania Sanktuarium (brak blokad czasowych, pełne skalowanie), zaktualizowano punkty eskalacji oraz zaktualizowano współrzędne 6 Settlementów do rzeczywistych pozycji na mapie.
- **Etap R6 (Rozbudowa i uszczelnienie walidatora testowego — BUG-16):**
  - W `test_horde_scenario.py` zaktualizowano `test_single_unit_scaling` do `UnitInfo.ELITE_JANISSARY.ID` (557).
  - W `test_registry_completeness_across_all_spawns` wdrożono bezpośrednią weryfikację wszystkich obiektów `CREATE_OBJECT` w triggerach graczy AI przeciwko `ENEMY_UNIT_REGISTRY`.
  - W `test_state_markers_and_sanctuary_lock` zweryfikowano brak triggerów z `Sanctuary_Unlocked`, `Close_Window` oraz `Relay2s`.
  - W `test_difficulty_transitions_isolation_bug01` zweryfikowano dokładnie 1 warunek w każdym triggerze `09_Diff_*` oraz porządek topologiczny `trigger_id` dla obu padów.
  - W `test_siege_onager_blast_attack_level_bug02` oraz `test_iron_elephant_attack_resets_in_forge` zweryfikowano aplikację dla wszystkich 4 graczy AI (`len == 4`).
  - W `test_settlement_fury_gradation_and_retaliations` dodano asercje `assertGreater(len(...), 0)` chroniące przed błędem pustej kolekcji.
  - W `test_wave_clocks_variants_and_endless_gates_bug03` zweryfikowano bramki i warianty Endless.
  - Dodano nowy test `test_leash_and_p7_spawn_separation_geometry` weryfikujący, że spawny Szakala P7 leżą w odległości Czebyszewa $> 20$ od smyczy Magów `(116, 114)`.

### Wdrożenie 8: Etap R7 — Audyt Główny Argon High i Usprawnienia Inżynieryjne A–D [STATUS: OK]
- **Zadanie A (`BUG-20` — Siatka spawnu 11×11, promień polan `radius=7`, separacja od smyczy i drzew):**
  - W `add_spawn_and_attack_effect` (`horde_waves.py`) zmieniono siatkę spawnu z 6-kolumnowej na 11-kolumnową (`dx = (idx % 11) - 5, dy = (idx // 11) - 5`), dzięki czemu największa fala (93 jednostki w `G3_North` na poziomie `+2`) mieści się w obrysie `dx ∈ [-5, +5], dy ∈ [-5, +3]` (wewnątrz polany `radius=7` i rozkazu `±8`).
  - W `horde_map.py` zwiększono promień wycinania drzew wokół punktów zbiórki fal do `radius=7` oraz skorygowano środki wycinania przy przesiekach `(78, 87)` i `(117, 140)`, zachowując pełne 66 drzew w `north_breach_box (6×11)` i 66 drzew w `east_breach_box (11×6)`.
  - Przesunięto punkt spawnu fal `G1_East` z `(108, 162)` na `(117, 178)`, spawn odwetu `05_Settlement_Destroyed_*` z `(118, 114)` na `(116, 114)` oraz wschodni spawn saperski na `(115, 140)`, gwarantując dla 100% spawnów w scenariuszu odległość Czebyszewa $> 20$ od wszystkich obozów (6 Settlementów i 4 Questów) tego samego gracza AI.
- **Zadanie B (`BUG-21` — Zunifikowane technologie `01d–01f` i pułapy `enforce_specialized_unit_caps`):**
  - Ujednolicono technologie w `01d` (`8:30`), `01e` (`18:00`) i `01f` (`34:30`) dla wszystkich `ai_players` (`P5–P8`) oraz dodano reset prędkości Żelaznego Słonia (`0.52`) w `enforce_specialized_unit_caps` po `TECH_HUSBANDRY`.
- **Zadanie C (`BUG-22` — Dwuflankowe rajdy Szakali w Trybie Endless):**
  - W `03_Endless_G2_Mages_Diff_*` podzielono Szakale na dwie grupy: `n_north = (total_r + 1) // 2` na `(52, 86)` z rozkazem `move` na `(54, 119)` oraz `n_east = total_r // 2` na `(116, 162)` z rozkazem `move` na `(54, 170)`.
- **Zadanie D (`BUG-23` — Optymalizacja i rozbudowa `test_horde_scenario.py`, higiena repozytorium):**
  - Zoptymalizowano wczytywanie binarne `.aoe2scenario` w `test_horde_scenario.py` do pojedynczego wywołania (`get_compiled_scenario()`), skracając czas wykonania testów z ~31.4s do ~15s.
  - Dodano 3 nowe testy kompleksowe (`test_spawn_grid_11col_and_all_camp_leash_separation`, `test_ai_techs_completeness_and_specialized_unit_caps`, `test_endless_jackal_dual_flank_raids`) — łącznie **23/23 testów OK**.
  - Usunięto martwe pliki `split_into_modules.py` oraz `generate_horde_quests_scenario_monolith.bak`.

### Wdrożenie 9: Etap R8 — Poprawki po Playteście i Audycie Zewnętrznym (v6.5) [STATUS: OK]
- **1. Narzucenie AI i zablokowanych cywilizacji P5–P8 w pliku scenariusza (`horde_map.py`):**
  - W `build_map_and_entities` ustawiono dla `P1–P4`: `p.human = True, p.lock_civ = False, p.allied_victory = True`.
  - Dla `P5–P8` ustawiono `p.human = False, p.lock_civ = True, p.allied_victory = True` oraz narzucono cywilizacje i zestawy architektoniczne (`Civilization.VIKINGS` dla P5, `Civilization.TURKS` dla P6, `Civilization.SARACENS` dla P7, `Civilization.PERSIANS` dla P8) wraz z `pm.set_diplomacy_teams(human_players, ai_players)`.
- **2. Aktualizacja poziomu trudności AI w `horda.md` na `Extreme (Ekstremalny)`:**
  - W `horda.md` oraz `populate_ingame_scenario_descriptions` (`horde_config.py`) zaktualizowano zalecenia lobby na `Ekstremalny (Extreme)`, aby jednostki AI działały rozsądnie taktycznie i nie blokowały się podczas szturmów.
- **3. Domki startowe dla graczy P1–P4 (`horde_map.py`, `horde_config.py`):**
  - W `spawn_symmetrical_player_base` każdy z graczy `P1, P3, P4` otrzymuje na starcie `2` wybudowane domki (`BuildingInfo.HOUSE.ID`, `size_tiles=2`) w odległości ~5 kafelków na północ od krawędzi TC (`(cx, cy - 7)` i `(cx + 3, cy - 7)`), z dala od skupisk zasobów.
  - Gracz `P2` otrzymuje na starcie `6` domków (`(-3, -7), (0, -7), (3, -7), (-3, -10), (0, -10), (3, -10)`), co daje `+30` populacji z domków i w pełni kompensuje `20` populacji zajmowane w `0:00` przez pre-postawioną Feitorię (Cytadelę Sojuszu), eliminując stan *housed* na starcie.
- **4. Odporny na crashe Zegar Fali (`setup_wave_countdown_timer` w `horde_quests.py`):**
  - Ponieważ natywny efekt `display_timer` w `AoE2ScenarioParser` potrafi powodować crashe wątku UI silnika C++ przy odświeżaniu/wygasaniu, wdrożono w 100% bezpieczny licznik oparty na 169 statycznych banerach UI w panelu Objectives (`00_Wave_Timer_UI_000_0000s` .. `00_Wave_Timer_UI_168_5040s`, `order=110`, `is_header=True`, `timer=999999` — nigdy nie ulegają przekreśleniu) przełączanych co 30 sekund przez 168 triggerów `00_Wave_Timer_Tick_001_0030s` .. `00_Wave_Timer_Tick_168_5040s` za pomocą `deactivate_trigger` / `activate_trigger`.
  - Dodatkowo na 1 minutę przed każdą z 14 fal (oraz 30 sekund przed Falą 1 i 1 minutę przed Trybem Endless) zegar wysyła ostrzeżenie na czacie (`[ZEGAR FALI]`).
  - Triggery zegara są rejestrowane na końcu `setup_sanctuary_quests_and_victory`, dzięki czemu topologiczne `trigger_id` (`565..572`) przejść Sanktuarium `09_Diff_*` pozostają nienaruszone.
- **5. Eliminacja konfliktu rozkazów Szakali P7 z `02e_Push_Gate_Units_Deep_Into_Base` oraz korekta celów Endless (`BUG-25`, `horde_waves.py`):**
  - W `02e_Push_Gate_Units_Deep_Into_Base` wykluczono `PlayerId.SEVEN` ze stref popychających przy Bramie Północnej, Bramie Wschodniej oraz obu wyłomach leśnych (`PlayerId.SEVEN` pozostaje w `02e` wyłącznie w strefie Bramy Centralnej `(96, 106)..(108, 122)`, którędy maszeruje główna fala `G2_Mages`). Dzięki temu globalny `attack_move` co 15s nigdy nie nadpisuje rozkazów `ActionType.MOVE` Szakali P7 przechodzących przez Bramę Północną lub Wschodnią.
  - W `03_Endless_G2_Mages_Diff_*` zmieniono cele `ActionType.MOVE` obu grup Szakali z pustego śródpobocza `(54, 119)` / `(54, 170)` bezpośrednio na strefy ekonomiczne graczy: `(32, 118)` (TC P3) oraz `(76, 172)` (TC P4).
- **6. Normalizacja HP Żelaznego Słonia po `Bloodlines` oraz uzupełnienie `enforce_specialized_unit_caps` (`BUG-26`, `horde_waves.py`):**
  - W `01d_AI_Techs_Feudal_8m30s` po zbadaniu `TECH_BLOODLINES` dodano odjęcie `-20 HP` (`Operation.SUBTRACT, 20`) dla `ELITE_BATTLE_ELEPHANT_ID` u wszystkich `ai_players` (analogicznie do `HUSSAR_ID`), dzięki czemu Żelazny Słoń zachowuje dokładnie `1450 HP` bazowego życia (z zachowaniem ewentualnych delt trudności/questów).
  - W `enforce_specialized_unit_caps` dodano jawne egzekwowanie zasięgu Snajpera Imperialnego (`ELITE_JANISSARY.ID -> 19`) oraz prędkości Arcymaga Tarczy (`IMAM_UNIT_ID -> 0.78`).
- **7. Rozszerzenie list `PLAYER_*` o jednostki unikalne/regionalne, kierunkowe odwety Settlementów i synchronizacja komunikatów (`horde_config.py`, `horde_quests.py`, `horda.md`):**
  - Rozszerzono `PLAYER_RANGED_UNITS`, `PLAYER_CAVALRY_UNITS`, `PLAYER_INFANTRY_UNITS` i `PLAYER_PROD_BUILDINGS` o jednostki unikalne i regionalne (m.in. `Longbowman`, `Cataphract`, `Leitis`, `Teutonic Knight`, `Huskarl`, `Woad Raider`, `Conquistador`, `Genoese Crossbowman`, `Obuch`, `Winged Hussar`, `Legionary`, `Centurion`, `Coustillier`, `Magyar Huszar`, `Ghulam`, `Imperial Camel Rider`, `Imperial Skirmisher`, `Krepost`).
  - Zróżnicowano punkty spawnu i cele odwetów w `05_Settlement_Destroyed_*`: obozy północne (`G1_North`, `G2_Snipers`) uderzają z `(48, 86) -> (48, 138)`, obozy centralne (`G2_Mages`, `G3_North`) z `(116, 114) -> (54, 146)`, a obozy wschodnie (`G1_East`, `G3_East`) z `(117, 178) -> (68, 162)` (wszystkie punkty posiadają polany `radius=7` i leżą w odległości Czebyszewa $> 20$ od smyczy P8).
  - Uzupełniono komunikaty czatu `Q1–Q4`, opisy w grze oraz `horda.md` o informację o Adaptacji Hordy po Questach (`+8/+8/+10/+10 HP`), dochodzie Q3 dla każdego gracza oraz rozróżnieniu globalnego pancerza (`+30/+30`) i lokalnego leczenia (`50×50`) Arcymaga.
- **8. Rozbudowa i uszczelnienie `test_horde_scenario.py` (26/26 testów OK):**
  - Dodano automatyczną kompilację scenariusza w `get_compiled_scenario()`, jeśli plik wynikowy nie istnieje.
  - Uszczelniono `test_sanctuary_cycle_mathematical_zero_drift` (weryfikacja na rzeczywistych efektach `MODIFY_ATTRIBUTE` z 8 skompilowanych triggerów `09_Diff_*`) oraz `test_wave_clocks_variants_and_endless_gates_bug03` (usunięcie warunkowego `if clock_name in self.t_map:`, ścisła weryfikacja wszystkich oczekiwanych zegarów, wartości `timer` i warunków `trigger_active`).
  - Dodano nowe testy binarne: `test_lobby_ai_players_and_locked_civilizations`, `test_starting_houses_per_player_and_distance` oraz `test_crash_safe_wave_countdown_timer`.

### Wdrożenie 10: Etap R9 — Wdrożenie poprawek v6.6 (Grupy 1–3 po dwóch audytach) [STATUS: OK]
- **Grupa 1 (Naprawa błędów geometrycznych, wodnych i kolizji spawnu z budynkami):**
  - **1. Przeniesienie spawnu fal `G3_East` na `(156, 152)` i skierowanie na Bramę Wschodnią (`horde_map.py`, `horde_waves.py`):**
    * Dotychczasowy punkt `(136, 82)` kolidował z rzeką (`TERRAIN_WATER = 1` na `135..139, 76..80`) oraz z południowo-zachodnią wieżą `G2_Mages` `(139, 81)` i kierował wojsko przez Bramę Centralną.
    * Przeniesiono punkt spawnu `G3_East` w `settlement_spawn_configs`, `per_settlement_wave` oraz wycięcie polany `mark_no_trees(..., radius=7)` na `(156, 152)` (na południe od grzbietu skalnego `(124, 134)..(158, 134)`), z celem `deep_target_east = (68, 162)`. Odległość Czebyszewa od wszystkich obozów `P8` wynosi $\ge 38$ dla środka ($\ge 33 > 20$ dla skrajnych kratek $\pm 5$).
  - **2. Eliminacja kolizji `Garrison_Spawn_*` z budynkami głównymi i wieżami 10 obozów (`horde_map.py`, `horde_waves.py`):**
    * W `horde_map.py` wyeksportowano `ctx["occupied_tiles"]` zawierający wszystkie kafelki zajęte przez budynki, mury, klify i drzewa oraz wszystkie kafelki `TERRAIN_WATER`.
    * W `horde_waves.py` utworzono dedykowaną funkcję `add_garrison_spawn_effect`, która dla każdego z 10 obozów wyszukuje wolne kafelki w pierścieniach `r = 3..12` wokół `(cx, cy + 2)` wewnątrz `ring_inner = 14` (`max(|nx - cx|, |ny - cy|) < 13`) i wydaje rozkaz `attack_move` na obszar `cx ± 13, cy ± 13`.
  - **3. Korekta pozycji wieży strażniczej `G2_Snipers` stojącej w rzece (`horde_map.py`):**
    * W `spawn_settlement_buildings` (`grade == 2`) zmieniono offset północno-wschodniej wieży `GUARD_TOWER` z `(9, -9)` na `(5, -9)`. W `G2_Snipers (68, 34)` wieża staje na `(73, 25)` (obrys `[72, 73] × [24, 25]`), całkowicie na suchym lądzie przed korytem rzeki (`x >= 74`).
  - **4. Spójność właściciela garnizonu `Quest4_BloodAltar` (`horde_waves.py`):**
    * Zmieniono właściciela garnizonu i smyczy `Quest4_BloodAltar` `(105, 20)` z `PlayerId.EIGHT` na `PlayerId.SEVEN` (zgodnie z właścicielem budynków Q4).
- **Grupa 2 (Mechanika rozgrywki, balans fal i czytelność taktyczna):**
  - **1. Zawalenie się budynków pobocznych obozu po zniszczeniu rdzenia (`horde_quests.py`):**
    * Dodano funkcję `collapse_camp_buildings` wywołującą `kill_object` w prostokącie `cx ± 14, cy ± 14` dla 9 typów budynków obozowych (`CASTLE`, `KEEP`, `GUARD_TOWER`, `BARRACKS`, `STABLE`, `ARCHERY_RANGE`, `SIEGE_WORKSHOP`, `MONASTERY`, `FORTIFIED_WALL`) w `t_q2`, `t_q3_unlock`, `t_q4` oraz we wszystkich 6 triggerach `05_Settlement_Destroyed_{s_key}`.
  - **2. Wczesne zaangażowanie Bramy Centralnej P1 w Falach 2 i 3 oraz synchronizacja prędkości Tanka/Moździerza (`horde_config.py`, `horde_waves.py`):**
    * W `get_wave_definitions()` dodano dla `g2_mages`: Fala 2 (`13:00`): `[(SCOUT_CAVALRY, 5), (ARCHER, 6)]`, Fala 3 (`18:00`): `[(KNIGHT, 6), (BATTERING_RAM, 1)]`.
    * Zwiększono `BALANCE["tank_speed"]` z `0.52` na `0.72` oraz `BALANCE["mortar_speed"]` z `0.42` na `0.58` (egzekwowane również w `enforce_specialized_unit_caps`).
  - **3. Korekta Risk/Reward dla Settlementów `G1–G3` i wyważenie eskalacji Late-Game (`horde_config.py`, `horde_waves.py`, `horde_quests.py`):**
    * Uzależniono nagrodę surowcową i Furię w `settlement_defs` od stopnia obozu: Grade 1 (`+700F/+700G`, Furia `+5 HP / +0 Atk`), Grade 2 (`+1000F/+1000G`, Furia `+10 HP / +1 Atk`), Grade 3 (`+1500F/+1500G`, Furia `+15 HP / +2 Atk`).
    * Złagodzono Bieg 3 eskalacji (`55:00+`): `endgame_escalation_hp_add = 6`, `atk_add = 1` w `04e` i `04f` (łącznie `+20 HP i +3 Ataku` co 5 min od 55. minuty).
  - **4. Korekta celu `Trade_Line_Attack`, bramy wypadowe w murze `Q1` oraz Saperzy P6 (`horde_waves.py`, `horde_quests.py`):**
    * Zmieniono cel `attack_move` dla `Trade_Line_Attack` z `(190, 194)` na `(96, 194)` w Falach 8, 10, 12, 14 i Endless.
    * W `06_Quest1_Build_Trade_Wall_And_Pop` pozostawiono w murze na `y = 186` dwa 2-kratkowe otwory wypadowe (`x = 122..123` oraz `x = 170..171`) osłonięte przesuniętymi basztami `KEEP` na `x = {115, 122, 145, 160, 170, 190}` (91 segmentów muru).
    * W wyłomach saperskich (`03_W09_Forest_Breach_North_Execute`, `03_W12_Forest_Breach_East_Execute`, `03_Endless_Forest_Breach_Assault`) zastąpiono `ELITE_BERSERK_ID` i `HUSKARL` jednostkami frakcji `P6` (`ELITE_JANISSARY` i `ARBALESTER`).
  - **5. Doprecyzowanie strefy Aury Arcymaga (`horde_config.py`, `horde_waves.py`):**
    * Zmniejszono `BALANCE["mage_local_radius"]` z `25` na `18` i wyśrodkowano strefę detekcji `(mx1, my1)..(mx2, my2)` wokół punktu `(110, 114)` (`x = 92..128, y = 96..132`).
- **Grupa 3 (Ulepszenia UI, listy jednostek DE, niezawodność testów i dokumentacja):**
  - **1. Ulepszenia UI w panelu Objectives (`horde_waves.py`, `horde_quests.py`):**
    * W `set_as_objective` dodano ustawianie `trigger.description = text` oraz `trigger.display_as_objective = 1` (gdy `not is_header`).
    * Usunięto statyczny `00_Obj_Balance_Info` z `horde_quests.py` i podpięto `set_as_objective(..., order=109, is_header=True)` bezpośrednio pod 5 znaczników `State_Diff_Lvl_{M2, M1, 0, P1, P2}`.
    * Doprecyzowano etykiety `G2_Snipers` (`usuwa Snajperow, Mozdzierze i Saperow`) oraz `G3_East` (`usuwa Slonie Wsch. i Rajdy Handlowe`).
  - **2. Uzupełnienie list `PLAYER_*` i prędkości Łuczników Konnych w `Q2` (`horde_config.py`, `horde_quests.py`):**
    * Rozszerzono `PLAYER_RANGED_UNITS` (`JANISSARY`, `ELITE_JANISSARY`, `ARAMBAI`, `ELITE_ARAMBAI`, `CHAKRAM_THROWER`, `ELITE_CHAKRAM_THROWER`, `RATHA_RANGED`), `PLAYER_CAVALRY_UNITS` (`SAVAR`, `WAR_ELEPHANT`, `ELITE_WAR_ELEPHANT`, `SHRIVAMSHA_RIDER`, `ELITE_SHRIVAMSHA_RIDER`, `CAMEL_SCOUT`, `RATHA_MELEE`), `PLAYER_INFANTRY_UNITS` (`SERJEANT`, `ELITE_SERJEANT`, `FLEMISH_MILITIA`) i `PLAYER_PROD_BUILDINGS` (`BuildingInfo.DONJON.ID`).
    * Utworzono listę `PLAYER_MOUNTED_RANGED_UNITS` (15 jednostek konnych strzelców) otrzymującą w `t_q2` mnożnik `1.12` do `ATTR_MOVEMENT_SPEED`.
  - **3. Wymuszenie świeżej kompilacji i twarde asercje antykolizyjne w `test_horde_scenario.py`:**
    * `get_compiled_scenario()` zawsze wykonuje świeżą kompilację `build_horde_scenario()`.
    * Dodano pełną rekonstrukcję obrysów wszystkich budynków startowych oraz kafelków wody (`TERRAIN_WATER = 1`) i potwierdzono w teście binarnym: **0 kafelków budynków na wodzie, 0 kolizji budynków między sobą, 0 efektów `CREATE_OBJECT` na wodzie oraz 0 jednostek lądowych spawnowanych na budynkach lub drzewach (26/26 testów OK)**.

### Wdrożenie 11: Etap R10 — Punktowa aktualizacja v6.7 (Zamknięcie exploitów Red Teaming + Signature Waves) [STATUS: OK]
* **Zmodyfikowane pliki:** `horde_config.py`, `horde_waves.py`, `test_horde_scenario.py`, `horda.md`, `ROADMAP.md`, `SCENARIO_DOSSIER.md`, `DEBUG_LOG.md`.
* **Opis zmian i przyczyny:**
  * **1. Ochrona obozów przed snajpieniem trebuszami i szybsza smycz (`horde_waves.py`):**
    * W `add_guarded_camp_with_leash` dodano parametr `detect_radius: int = 20` (zamiast sztywnego `15`); dla `"Quest1_Caravan"` `(154, 190)` przekazano `detect_radius=14`, aby wozy handlowe jadące drogą na `y=194` nie budziły garnizonu Q1, a pozostałe 9 obozów (`Q2–Q4`, `G1–G3`) używają domyślnego `detect_radius=20`.
    * Zmniejszono timer smyczy `t_leash` z `timer=3` na `timer=2`.
  * **2. Ochrona polan spawnu przed zamurowaniem (`horde_waves.py`):**
    * W `add_spawn_and_attack_effect` bezpośrednio przed pętlą `create_object` dodano dla `PlayerId.ONE..FOUR` efekt `kill_object(..., object_type=ObjectType.BUILDING)` (`ObjectType.BUILDING == 2`) w prostokącie `spawn_x ± 6, spawn_y ± 6` dla zewnętrznych spawnów (`spawn_x > 105 or spawn_y < 96`).
    * Dla spawnów południowo-wschodnich (`spawn_x > 105 and spawn_y >= 172`, tj. `G1_East` `(117, 178)` i `Trade_Line_Attack` `(162, 180)`) zastosowano ograniczenie `ky2 = min(ky2, 182)`, aby czyszczenie strefy spawnu nigdy nie uszkodziło budynków nagrody Q1 (`Keep` na `y=184`, `Fortified Wall` na `y=186`).
  * **3. `TECH_FAITH` i ograniczenie spamu flar Arcymaga (`horde_waves.py`):**
    * W `01e_AI_Techs_Castle_18m` (`1080s`) dodano `TECH_FAITH` dla wszystkich `ai_players` (`P5–P8`).
    * W `02c_Mage_Visual_Flare_Beacon_8s` zmieniono timer z `8` na `20`.
    * Zaktualizowano ciąg wersji w czacie `t_init` (`v6.6` -> `v6.7`).
  * **4. Signature Waves i `PLAYER_MOUNTED_RANGED_UNITS` (`horde_config.py`):**
    * W `get_wave_definitions()` nadano profil falom: Fala 7 (`Fala 7/14 (40:00 - Wczesny Imperial: PANCERNA SZARZA!)`: `g2_mages` `CAVALIER` `14->18`, `g3_north` `CAVALIER` `12->16` + `2x SIEGE_RAM`), Fala 10 (`Fala 10/14 (56m - NOC SZAKALI + ATAK NA TRADE LINE!)`: `raider_count=22`), Fala 11 (`Fala 11/14 (62m - NAWALNICA ARTYLERII I SNAJPEROW!)`: `g2_snipers` `ELITE_JANISSARY` `5->8` i `SIEGE_ONAGER_ID` `2->4`, `g3_east` `SIEGE_ONAGER_ID` `2->4`), Fala 13 (`Fala 13/14 (73m - STRAZ PRZEDNIA TYTANOW!)`: `g2_mages` `3x IMAM_UNIT_ID`, `g3_north` i `g3_east` `ELITE_BATTLE_ELEPHANT_ID` `5->6`).
    * Uzupełniono `PLAYER_MOUNTED_RANGED_UNITS` o `WAR_WAGON`, `ELITE_WAR_WAGON`, `GENITOUR`, `ELITE_GENITOUR` (łącznie 19 jednostek) oraz podbito nagłówek w `populate_ingame_scenario_descriptions` do `v6.7`.
* **Weryfikacja binarna:**
  * `python -m ruff check .` -> `All checks passed!`.
  * `python test_horde_scenario.py -v` -> `Ran 27 tests in 38.434s` (`OK`, `27/27` testów w tym `test_v67_camp_detectors_leash_beacon_and_spawn_clearing` oraz weryfikacja `TECH_FAITH` w `01e_AI_Techs_Castle_18m`).

### Wdrożenie 12: Etap R11 — Rozwojowa aktualizacja v7.0 (Boss Fight, Dwuetapowe Q2/Q4, Kwatermistrz P2, Map PoI) [STATUS: OK]
* **Zmodyfikowane pliki:** `generate_horde_quests_scenario.py`, `horde_config.py`, `horde_map.py`, `horde_waves.py`, `horde_quests.py`, `test_horde_scenario.py`, `horda.md`, `SCENARIO_DOSSIER.md`, `DEBUG_LOG.md`, `ROADMAP.md`, `GEMINI.md`.
* **Opis wdrożonych zmian:**
  * **1. Zamknięcie uwag z audytu `v6.7` (`generate_horde_quests_scenario.py`, `horde_waves.py`):**
    * `build_horde_scenario(output_path: Path | str | None = None) -> Path` umożliwia zapis do wskazanej ścieżki i zwraca `Path`.
    * W `add_guarded_camp_with_leash` dodano `detect_y2_max: int | None = None`; dla `Quest1_Caravan (154, 190)` przekazano `detect_radius=14, detect_y2_max=191`, zatrzymując strefę detekcji na `(140..168, 176..191)` przed drogą handlową `y = 194`.
  * **2. Finałowy Boss Fight: „Ostatni Szturm Wielkiego Chana” (`horde_config.py`, `horde_waves.py`, `horde_quests.py`):**
    * Zarejestrowano `FINAL_BOSS_HERO_ID = UnitInfo.SUBOTAI.ID` (`698`, spatchowane z `HeroInfo.SUBOTAI`, właściciel `PlayerId.EIGHT`) w `ENEMY_UNIT_REGISTRY` (`29` jednostek; `base_hp=3500`, `base_atk=45`, `is_ranged=True`, `scales_hp=False`, `scales_atk=False`, `receives_mage_shield=False`). W `01b` ustawiono `3500 HP`, `Hero Status=1`, pancerz `8/10`, atak `cl=3: 45` i prędkość `1.35`.
    * Zastąpiono `07_Victory_All_6_Settlements_Destroyed` dwufazowym łańcuchem **`07a_All_Settlements_Destroyed_Spawn_Final_Boss`** (`enabled=True` -> wyłącza eskalację `04a–04f` oraz Endless, puszcza dźwięk i flarę `(116, 114)`, tworzy `MAP_REVEALER` dla `P1–P4` na `(104, 114)` i `(116, 114)`, spawnuje na `(116, 114)` -> `(54, 146)` armię `[Subotai, 4x Iron Elephant, 14x Paladin, 3x Siege Ram]` `P8` + `[2x Imam]` `P7`, aktywuje `07b`) -> **`07b_Victory_Final_Boss_Defeated`** (`enabled=False`, `order=99`, warunki `timer=10` + odwrócony `objects_in_area` `0..199` dla `FINAL_BOSS_HERO_ID` `P8` `ObjectState.ALIVE` -> flary i `declare_victory` dla `P1–P4`).
  * **3. Dwuetapowe `Q2: Klif Artylerii` i `Q4: Krwawy Ołtarz` (`horde_map.py`, `horde_waves.py`, `horde_quests.py`):**
    * `Q2`: dodano 2 `BOMBARD_TOWER` `P6` na `(24, 34)` i `(32, 34)` (oraz `BOMBARD_TOWER.ID` w `collapse_camp_buildings`), zmniejszono `SIEGE_ONAGER_ID` w garnizonie `Quest2_SniperCliff` z `2` do `1`, dodano `06_Quest2_Shield_Loop` (`timer=2`, `heal_object` Uniwersytetu P6 o `+400 HP`) i `06_Quest2_Batteries_Down` (oba deaktywowane także w `t_q2`), a w nagrodzie `t_q2` dodano `2x BOMBARD_CANNON` (`P3`) na `(28, 36)` i `MAP_REVEALER` (`P1–P4`) na `G2_Snipers (68, 34)`.
    * `Q4`: rozbito na `06_Quest4_Stage1_Altar_Broken` (zawalenie obozu, `RELIC` `GAIA` na `(105, 20)`, kontratak `P7` na `(105, 34) -> (105, 20)`: `6x Heavy Camel Rider + 6x Elite Mameluke + 4x Hussar`, aktywacja Stage 2) i `06_Quest4_Stage2_Ritual_Complete` (`timer=30`: bonusy bojowe Q4, `Imam=120 HP`, Adaptacja Hordy `+10/+1` oraz budowa `MONASTERY` `P1` na `(58, 152)` + `2x MONK` `P1` na `(58, 155)` na oczyszczonym placu).
  * **4. Aktywna rola Gracza 2 — Posterunek Kwatermistrza `(20, 162)` (`horde_map.py`, `horde_quests.py`):**
    * `UnitInfo.KING.ID` `P2` na `(17, 162)` + flagi `FLAG_A (600)` i pochodnie `GAIA` na `(20, 158)` i `(20, 166)`; triggery `State_P2_QM_Ready`, `06d_P2_QM_Cooldown_240s`, `06d_P2_QM_Military_Drop` (teleport powrotny + `4x Elite Conquistador + 2x Bombard Cannon` na dziedziniec `(54, 149)`) i `06d_P2_QM_Eco_Drop` (teleport powrotny + `+300 F/W/G` dla `P1–P4` + naprawa budynków w Twierdzy `0..110, 95..199` o `+500 HP`).
  * **5. Dwa Zdarzenia Eksploracyjne — Map PoI (`horde_map.py`, `horde_quests.py`):**
    * PoI 1 `(22, 74)` (`OUTPOST` na `(22, 73)` + 2 pochodnie; `06e_PoI1_Engineers_P1..P4` wzajemnie się dezaktywują, dają `2x Capped Ram + 2x Petard` odkrywcy i `+200W/+200G` dla `P1–P4`).
    * PoI 2 `(138, 174)` (`GOLD_MINE` + 2 pochodnie; `06e_PoI2_Caravan_P1..P4` wzajemnie się dezaktywują, dają `+350F/+350G` dla `P1–P4` i `MAP_REVEALER` na `Q1 (154, 190)`).
* **Weryfikacja binarna:**
  * `python -m ruff check .` -> `All checks passed!`.
  * `python test_horde_scenario.py -v` -> `Ran 28 tests in 57.448s` (`OK`, `28/28` testów z nową pełną walidacją `test_v70_final_boss_two_stage_quests_p2_qm_and_pois`).
  * Metryki binarnego `Kroniki_Rubiezy_Horda_Coop.aoe2scenario`: **`231 679` bajtów**, **`947` triggerów**, **`5159` obiektów startowych** (`P0=4959, P1=35, P2=16, P3=24, P4=37, P5=13, P6=12, P7=10, P8=53`), topologiczne `trigger_id` Sanktuarium `09_Diff_*` nienaruszone (`571..578`).

### Wdrożenie 13: Etap R12 — Aktualizacja v7.0.1 (Finałowy Boss Fight 45s, Kwatermistrz P2, Geometria PoI, Q2/Q4 oraz TL;DR) [STATUS: OK]
* **Zmodyfikowane pliki:** `horde_config.py`, `horde_map.py`, `horde_waves.py`, `horde_quests.py`, `test_horde_scenario.py`, `horda.md`, `PRZEWODNIK_GRACZA.md`, `SCENARIO_DOSSIER.md`, `DEBUG_LOG.md`, `ROADMAP.md`, `GEMINI.md`.
* **Opis wdrożonych zmian:**
  * **1. Czterofazowy Finałowy Boss Fight `07a -> 07b -> 07c -> 07d` (`horde_config.py`, `horde_map.py`, `horde_quests.py`):**
    * Zmniejszono `BALANCE["final_boss_speed"]` z `1.35` na **`0.85`**, dzięki czemu Wielki Chan Subotai maszeruje w szyku ze swoimi Żelaznymi Słoniami (`0.72`).
    * Rozbito finał na: `07a_All_Settlements_Destroyed_Boss_Warning` (dezaktywuje eskalację i Endless, czyści `kill_object` budynki `P1–P4` na `(110..124, 108..128)`, odsłania `(104, 114)`/`(116, 114)`, wysyła 45-sekundowy alarm na powrót armii) -> `07b_Spawn_Final_Boss_Wave` (`timer=45`: spawnuje gwardię `P8` na `(116, 114)` i osobno `2x Imam` `P7` na wolnej polanie `(118, 122)`) -> `07c_Confirm_Boss_Spawned` (warunek `objects_in_area` dla `FINAL_BOSS_HERO_ID` `P8` `Alive` bez inwersji potwierdzający obecność Bossa na mapie) -> `07d_Victory_Final_Boss_Defeated` (`timer=5` + `inverted=True` -> `declare_victory` dla `P1–P4`).
  * **2. Naprawa Kwatermistrza `P2` (`horde_config.py`, `horde_map.py`, `horde_quests.py`):**
    * Odróżniono wizualnie flagi na mapie: `FLAG_A_ID` (`600`) na `(20, 158)` i `FLAG_B_ID` (`601`) na `(20, 166)`.
    * Ustawiono `06d_P2_QM_Cooldown_240s` na `looping=True` z efektem autodezaktywacji, gwarantującym pełny reset zegara `240s` przy każdym użyciu.
    * Dodano filtr `UnitInfo.KING.ID` w warunkach `objects_in_area` i `teleport_object` dla obu flag oraz bramkę `06d_Unlock_Quartermaster_And_PoI1_10m` (`timer=600`), która w `10:00` odblokowuje Posterunek Kwatermistrza `P2` i `PoI 1`.
    * Rozsunięto zrzut militarny na 6 osobnych kafelków wokół `(54, 149)` (`4x Elite Conquistador` `(52..53/55..56, 149)` + `2x Bombard Cannon` `(53/55, 150)`) oraz dodano w `06d_P2_QM_Eco_Drop` naprawę Muru Handlowego `Q1` (`P4` w `105..199, 183..187`, `+500 HP`).
  * **3. Geometria `PoI 1`/`PoI 2` i poprawki `Q2`/`Q4` (`horde_config.py`, `horde_map.py`, `horde_quests.py`):**
    * Przeniesiono `PoI 1` na otwarty teren przed lasem NW `(30, 76)` (`OUTPOST` na `(30, 75)`, detekcja `26..34, 72..80`, spawny na `(29/31, 76..77)`) oraz `PoI 2` na `(128, 174)` (detekcja `124..132, 170..178`).
    * W `Q2`: pętla `06_Quest2_Shield_Loop` startuje wyłączona i jest włączana przez `Garrison_Spawn_Quest2_SniperCliff`, zaktualizowano etykietę Objectives (`"Q2: Klif Artylerii (28,30) - zniszcz 2 Baszty Bombardowe, by zdjac tarcze Uniwersytetu"`) i rozsunięto `2x Bombard Cannon` `P3` na `(27, 36)` i `(29, 36)`.
    * W `Q4`: dodano `UnitInfo.ELITE_STEPPE_LANCER.ID` (`1372`) do `ENEMY_UNIT_REGISTRY` (`30` jednostek) i zastąpiono nim `4x HUSSAR_ID` w kontrataku `Stage 1`; oznaczono plac `(58, 152)` w `grid.mark_footprint(size_tiles=3, no_tree_margin=1)` oraz pochodniami `(56, 150)` i `(60, 154)`, dodano `kill_object` (`P1–P4`, `56..60, 150..154`) przed budową Klasztoru i rozsunięto `2x Monk` `P1` na `(57, 155)` i `(59, 155)`.
  * **4. Sekcja `TL;DR` i aktualizacja przewodnika (`horde_config.py`, `PRZEWODNIK_GRACZA.md`, `GEMINI.md`):**
    * Dodano zwięzłą sekcję `TL;DR` na początek `PRZEWODNIK_GRACZA.md` oraz pola `instructions` w `populate_ingame_scenario_descriptions()`.
* **Weryfikacja binarna:**
  * `python -m ruff check .` -> `All checks passed!`.
  * `python test_horde_scenario.py -v` -> `Ran 28 tests in 78.407s` (`OK`, `28/28` testów, w tym pełna walidacja R12, unikalność współrzędnych `CREATE_OBJECT`, footprint `3×3` Klasztoru `Q4` i odczyt round-trip z `TemporaryDirectory`).
  * Metryki binarnego `Kroniki_Rubiezy_Horda_Coop.aoe2scenario`: **`234 812` bajtów**, **`950` triggerów**, **`5183` obiektów startowych** (`P0=4983, P1=35, P2=16, P3=24, P4=37, P5=13, P6=12, P7=10, P8=53`), topologiczne `trigger_id` Sanktuarium `09_Diff_*` nienaruszone (`571..578`).

### Wdrożenie 14: Etap R13 — Aktualizacja v7.0.2 (Izolacja komnat, 3-poziomowy Kwatermistrz P2, Objectives TL;DR, PoI 3 i Tarcza Gwardii Słoni) [STATUS: OK]
* **Zmodyfikowane pliki:** `horde_config.py`, `horde_map.py`, `horde_waves.py`, `horde_quests.py`, `test_horde_scenario.py`, `horda.md`, `PRZEWODNIK_GRACZA.md`, `SCENARIO_DOSSIER.md`, `DEBUG_LOG.md`, `ROADMAP.md`, `GEMINI.md`.
* **Opis wdrożonych zmian i przyczyn:**
  * **1. Pełna izolacja Sanktuarium P1 `(4, 138)` i Kwatermistrza P2 `(4, 164)` + bufor leśny (`horde_map.py`, `horde_waves.py`, `horde_quests.py`):**
    * Przeniesiono obie komnaty na zachodnią krawędź mapy (`x=1..7`): Sanktuarium P1 `(4, 138)` (`build_balance_sanctuary`, pady `(4, 135)` i `(4, 141)`, `pad_up_box=(2,134,6,136)`, `pad_down_box=(2,140,6,142)`) oraz Kwatermistrza P2 `(4, 164)` (`build_quartermaster_chamber`, flagi `(4, 161)` i `(4, 167)`). Obie komnaty mają wnętrze `ROAD` `5×9`, szczelny obwód klifów `ROCK_CLIFF_ID` bez ani jednej luki, stałe `MAP_REVEALER` dla `P1–P4` oraz gęsty pas dębów `TREE_OAK_ID` na `x=8..13, y=128..176` i `x=1..13, y=144..158`.
  * **2. Trójstopniowe skalowanie Kwatermistrza P2 (`10–20m`, `20–30m`, `30m+`) (`horde_quests.py`):**
    * Zastąpiono pojedynczą parę `06d_P2_QM_Military_Drop`/`Eco_Drop` wspólnym fabrykatorem 3 progów czasowych: **T1 (`10:00–20:00`)** (`4x Conquistador + 1x Mangonel` na 5 polach lub `+125F/+125W/+100G` bez naprawy murów), **T2 (`20:00–30:00`, przełącznik `06d_Upgrade_Quartermaster_Tier2_20m` w `1200s`)** (`4x Conquistador + 2x Bombard Cannon` na 6 polach lub `+200F/W/G` + naprawa Twierdzy i Muru Q1 `+250 HP`) oraz **T3 (`30:00+`, przełącznik `06d_Upgrade_Quartermaster_Tier3_30m` w `1800s`)** (`6x Elite Conquistador + 2x Bombard Cannon + 2x Siege Ram` na 10 polach lub `+300F/W/G` + naprawa `+500 HP`). Każdy poziom korzysta z własnego pętlowego cooldownu `240s` (`looping=True` z autodezaktywacją), filtruje `UnitInfo.KING.ID` i wykonuje `teleport_object` + `stop_object`.
  * **3. Naprawa zakładki `Objectives` w oknie dialogowym gry (`horde_quests.py`, `horde_config.py`):**
    * Dodano w `setup_wave_countdown_timer` (po `09_Diff_*`, co zachowuje ich topologiczne ID `571..578`) 4 triggery `00_TLDR_Modal_1..4` (`timer=999999`, `display_as_objective=1`, `display_on_screen=0`, `description_order=210..207`), dzięki czemu skrót `TL;DR` wyświetla się na samej górze zakładki `Objectives` bez zaśmiecania stałego HUD-u podczas rozgrywki. Ten sam blok `TL;DR` umieszczono również na początku `hints` w `populate_ingame_scenario_descriptions()`.
  * **4. Dokończenie opcjonalnych punktów `ROADMAP.md` (`horde_map.py`, `horde_quests.py`):**
    * Dodano **PoI 3: Kamień Wędrowca i Zwiadowcy `(64, 88)`** (`OUTPOST` + 2 pochodnie, `06e_PoI3_Scout_P1..P4` -> `2x Light Cavalry` `(63/65, 88)`, `+150 Stone/+150 Gold` dla `P1–P4` i `MAP_REVEALER` na bród `(122, 62)`).
    * Dodano **Tarczę Gwardii Słoni Chana** (`07b_Boss_Elephant_Guard_Heal`: `+120 HP` co `3s` dla `FINAL_BOSS_HERO_ID`, dopóki żyje `≥1` `ELITE_BATTLE_ELEPHANT_ID` `P8`; oraz `07b_Boss_Elephants_Slain_Disable_Heal`: po wybiciu Słoni wyłącza leczenie i ogłasza to na czacie).
    * Dodano komunikat czatu z flarą `(28, 30)` w `Garrison_Spawn_Quest2_SniperCliff` ostrzegający o 2 Basztach Bombardowych `(24, 34)` i `(32, 34)`.
  * **5. Rozbudowa testów w `test_horde_scenario.py` (29/29 testów OK):**
    * Dodano test `test_v702_chamber_bfs_isolation_tldr_modal_and_r13_features` z **8-kierunkowym BFS (flood-fill)** weryfikującym szczelną izolację Królów P1 `(4, 138)` i P2 `(4, 164)` w komnatach `2..6 × (cy-4..cy+4)` (dokładnie `45` osiągalnych kafelków) i pełne zalesienie bufora `x=8..13, y=128..176` / `x=1..13, y=144..158`, a także pełne testy 3 progów Kwatermistrza P2, `00_TLDR_Modal_1..4`, `PoI 3` oraz regeneracji Bossa.
* **Weryfikacja binarna:**
  * `python -m ruff check .` -> `All checks passed!`.
  * `python test_horde_scenario.py -v` -> `Ran 29 tests in 78.690s` (`OK`, `29/29` testów zaliczonych).
  * Metryki binarnego `Kroniki_Rubiezy_Horda_Coop.aoe2scenario` w docelowym folderze gry: **`239 193` bajtów**, **`968` triggerów**, **`5321` obiektów startowych** (`P0=5113, P1=37, P2=18, P3=26, P4=39, P5=13, P6=12, P7=10, P8=53`), topologiczne `trigger_id` Sanktuarium `09_Diff_*` nienaruszone (`571..578`).

### Wdrożenie 15: Etap R14 — Aktualizacja v7.0.3 (Izolacja detektorów PoI/garnizonów, rebalans i 3-bramowy Boss Fight) [STATUS: OK]
* **Zmodyfikowane pliki:** `horde_config.py`, `horde_map.py`, `horde_waves.py`, `horde_quests.py`, `test_horde_scenario.py`, `horda.md`, `PRZEWODNIK_GRACZA.md`, `SCENARIO_DOSSIER.md`, `BALANCE_DOSSIER.md`, `DEBUG_LOG.md`, `ROADMAP.md`, `GEMINI.md`.
* **Opis wdrożonych zmian i przyczyn:**
  * **1. Naprawa przecięć detektorów i filtrów (`horde_map.py`, `horde_waves.py`, `horde_quests.py`):**
    * Przeniesiono `PoI 3` z `(64, 88)` na `(50, 90)` (`OUTPOST (50, 89)`, pochodnie `(48/52, 90)`, `2x LIGHT_CAVALRY` `(49/51, 90)`) oraz `PoI 2` z `(128, 174)` na `(124, 178)` (`GOLD_MINE (124, 178)`, pochodnie `(122/126, 178)`). Zmniejszono promień wszystkich detektorów `PoI 1–3` na `r=3` (`27..33, 73..79`, `121..127, 175..181`, `47..53, 87..93`), uzyskując całkowitą rozłączność prostokątów względem wszystkich 40 detektorów `Garrison_Detect_*`.
    * W `add_guarded_camp_with_leash` ustawiono filtr `object_type=ObjectType.MILITARY` i jednolity próg `quantity=1` dla `P1–P4`, eliminując ryzyko obudzenia garnizonów przez obiekty `MAP_REVEALER`.
    * W `06_Quest2_Shield_Loop` dodano `object_type=ObjectType.BUILDING` do `heal_object`, a w `06d_P2_QM_Eco_T2/T3` rozdzielono drugi prostokąt leczenia Muru Handlowego `P4` na `(111..199, 183..187)`.
  * **2. Rebalans Tarczy Arcymaga, `Q3`, Eskalacji, Szakali, Palisad, Furii i Wyłomów (`horde_config.py`, `horde_waves.py`, `horde_quests.py`):**
    * Zmniejszono Tarczę Arcymaga z `+30/+30` na `+8/+8` pancerza (`mage_shield_armor = 8`); ujednolicono `UnitInfo.ELITE_MAMELUKE.ID` (`556`) w `ENEMY_UNIT_REGISTRY` na `base_hp=100` (`hp_delta_down=15`, `-30` na `-2`).
    * Skorygowano pasywny dochód `Q3` (`06b_Quest3_Passive_Resource_Trickle`) na `+100 Food, +100 Wood, +90 Gold, +20 Stone` co `60s` dla każdego `P1–P4`.
    * Skorygowano eskalację czasową (`04c/04d`: `+9 HP, +0 Atk`, `04e/04f`: `+6 HP, +1 Atk`, łącznie `+17` ataku w F14 `78:30` i `+19` w `80:00`), podniesiono bazowy atak Szakala z `2` na `7`, zmniejszono bonus Żelaznego Słonia przeciw budynkom z `+220` na `+140`, wzmocniono palisady i bramy palisadowe `P1–P4` o `+600 HP` w `01_Init` oraz wzmocniono Furię Settlementów (`Grade 1: +8/+1`, `Grade 2: +14/+1`, `Grade 3: +20/+2`).
    * Wydłużono ostrzeżenie o wyłomach saperskich do `45s` przed wycinką (`3015s` / `50:15` w Fali 9 i `4005s` / `66:45` w Fali 12).
  * **3. Wzmocnienie i uszczelnienie Finałowego Boss Fightu (`horde_config.py`, `horde_quests.py`):**
    * `setup_wave_countdown_timer` zwraca `(wave_timer_triggers, t_boss_banner)`; `07a` wyłącza wszystkie `337` triggerów Zegara Fal, aktywuje `00_Wave_Timer_Boss_Banner` i daje `timer=60s`.
    * Wzmocniono `Subotaia (698)` do `4500 HP`, jego regenerację od Gwardii Słoni w `07b_Boss_Elephant_Guard_Heal` do `+180 HP / 3s` oraz ograniczono warunek obecności Słoni `P8` w `07b_Boss_Elephant_Guard_Heal` / `Disable_Heal` do strefy bitwy `(40, 90, 135, 175)`.
    * Rozbudowano `07b_Spawn_Final_Boss_Wave` o jednoczesny szturm na 3 bramy: Centralna `(116, 114) -> (54, 146)` (`1x Subotai, 6x Żelazny Słoń, 16x Paladyn, 4x Siege Ram` + `2x Imam` `(118, 122)`), Północna `(68, 60) -> (48, 136)` i Wschodnia `(116, 162) -> (68, 152)` (po `10x Paladyn, 10x Heavy Cav Archer, 2x Siege Ram`).
  * **4. Rozszerzenie walidatora testowego (`test_horde_scenario.py` — `30/30 testów OK`):**
    * Dodano test `test_v703_r14_detector_isolation_and_balance` sprawdzający rozłączność prostokątów `06e_PoI*` i `Garrison_Detect_*`, filtr `MILITARY`, filtr `UNIVERSITY`/`BUILDING` w `Q2`, rozłączność leczenia `Q1` dla `P4`, wyłączenie Zegara Fal w `07a`, strefę `(40, 90, 135, 175)` Bossa oraz wszystkie wartości rebalansu `v7.0.3`.
* **Weryfikacja binarna:**
  * `python -m ruff check .` -> `All checks passed!`.
  * `python test_horde_scenario.py -v` -> `Ran 30 tests in 81.279s` (`OK`, `30/30` testów zaliczonych).
  * Metryki binarnego `Kroniki_Rubiezy_Horda_Coop.aoe2scenario` w docelowym folderze gry: **`243 043` bajtów**, **`969` triggerów**, **`5350` obiektów startowych** (`P0=5142, P1=37, P2=18, P3=26, P4=39, P5=13, P6=12, P7=10, P8=53`), topologiczne `trigger_id` Sanktuarium `09_Diff_*` nienaruszone (`571..578`).

### Wdrożenie 16: Etap R15 — Aktualizacja v7.0.4 (Rozrzedzenie Fal F7–F14, Limit Eskalacji 65:30 + Anty-OOS, Moździerz Glass Cannon, Lokalny Imam P7) [STATUS: OK]
* **Zmodyfikowane pliki:** `horde_config.py`, `horde_waves.py`, `horde_quests.py`, `test_horde_scenario.py`, `horda.md`, `PRZEWODNIK_GRACZA.md`, `SCENARIO_DOSSIER.md`, `BALANCE_DOSSIER.md`, `DEBUG_LOG.md`, `ROADMAP.md`, `GEMINI.md` (+ usunięte tymczasowe skrypty po analizie `.aoe2record`).
* **Opis wdrożonych zmian i przyczyn (`BUG-28`, wnioski z 62-min playtestu 2026-11-16):**
  * **1. Rozrzedzenie Fal 7–14, Endless co 10 min (`600 s`) i 2-minutowe alarmy wyłomów (`horde_config.py`, `horde_waves.py`, `horde_quests.py`):**
    * Wydłużono odstępy Fal 7–14 (`2430, 2820, 3240, 3660, 4110, 4560, 5040, 5520 s`, tj. `40:30` do `92:00`), ustawiono `endless_repeat_interval = 600` (`10 min`) i `endless_start_sec = 6120` (`102:00`) oraz rozciągnięto Zegar Fali `00_Wave_Timer_UI_000..204` (`205` banerów UI i `204` przełączniki co `30 s`).
    * Dodano wczesne triggery alarmowe `03_W09_Forest_Breach_North_Warn_2m` (`timer=3120`, flara `78, 95`) oraz `03_W12_Forest_Breach_East_Warn_2m` (`timer=4440`, flara `109, 140`) na `120 s` przed wyłomem (z deaktywacją po upadku `G2_Snipers`), przesuwając drugi alarm + pre-spawn (`_Warn`) na `30 s` przed (`3210 s` i `4530 s`).
  * **2. Eliminacja OOS z `40:00`, rozłączne Biegi Eskalacji 1–3 i Twardy Limit `65:30` (`horde_config.py`, `horde_waves.py`):**
    * Zmieniono interwał `02e_Push_Gate_Units_Deep_Into_Base` z `15 s` na **`17 s`** (liczba pierwsza) oraz przesunięto starty Biegów Eskalacji o `+17 s`: `04a` (`1217 s`), `04c` (`2117 s`), `04e` (`3317 s`).
    * Przebudowano `04a–04g` w rozłączną sekwencję: `04a` włącza `04b` (`+5/+1`, 3 ticki: `25:17..35:17`), `04c` **wyłącza `04b`** i włącza `04d` (`+8/+1`, 4 ticki: `40:17..55:17`), `04e` **wyłącza `04d`** i włącza `04f` (`+10/+1`, 2 ticki: `60:17, 65:17`), a nowy trigger **`04g_Cap_All_Time_Escalation_At_65m` (`timer=3930` / `65:30`)** wyłącza wszystkie trzy pętle na pułapie **`+67 HP, +9 Ataku`**.
  * **3. Rebalans Moździerza (`Glass Cannon` + spowolnione pociski `3.2`) bez redukcji liczebności (`horde_config.py`, `horde_waves.py`):**
    * Zachowano pełną liczebność `SIEGE_ONAGER_ID` we wszystkich falach (w tym `4 + 4 = 8` szt. w F11).
    * W `ENEMY_UNIT_REGISTRY`: `base_hp=70`, `hp_delta_up=10`, `hp_delta_down=15`, `scales_hp=False`, `scales_atk=False`, `attack_class=None`; w `01b`: `ATTR_HIT_POINTS=70`, `armor cl=3: 3`, `cl=4: 0`, oraz `ATTR_MOVEMENT_SPEED=3.2` dla `ONAGER_PROJECTILE_IDS` (`551, 552, 369, 468` z `ProjectileInfo`) dla `PlayerId.SIX` i `PlayerId.EIGHT`.
  * **4. Lokalna Aura Imama (`+8/+8` wyłącznie dla `P7` i leczenie `+25 HP/3s`) (`horde_config.py`, `horde_waves.py`):**
    * W `02a` i `02d` ograniczono modyfikację pancerza `+8 / -8` wyłącznie do `PlayerId.SEVEN` (bez `P5, P6, P8`), a w `02b_Mage_AoE_Heal_Pulse_3s` podniesiono `mage_aoe_heal_3s` z `15` na **`25 HP / 3s`**.
  * **5. Rozszerzenie testów (`test_horde_scenario.py` — `31/31 testów OK`) i aktualizacja kompletu dokumentacji + telemetrii w dossierach.**
* **Weryfikacja binarna:**
  * `python -m ruff check .` -> `All checks passed!`.
  * `python test_horde_scenario.py -v` -> `Ran 31 tests in 80.203s` (`OK`, `31/31` testów zaliczonych, w tym `test_v704_r15_pacing_escalation_cap_mortar_and_local_imam`).
  * Metryki binarnego `Kroniki_Rubiezy_Horda_Coop.aoe2scenario` w docelowym folderze gry: **`239 537` bajtów**, **`1044` triggerów**, **`5350` obiektów startowych** (`P0=5142, P1=37, P2=18, P3=26, P4=39, P5=13, P6=12, P7=10, P8=53`), topologiczne `trigger_id` Sanktuarium `09_Diff_*` (`574..581`, porządek zachowany).

### Wdrożenie 17: Etap R16 — Aktualizacja v7.0.5 (Finalny szlif przed rewanżem po audycie Opus 5.5 / Sonnet 5.5 / GPT 5.6 Sol) [STATUS: OK]
* **Zmodyfikowane pliki:** `horde_config.py`, `horde_waves.py`, `horde_quests.py`, `test_horde_scenario.py`, `horda.md`, `PRZEWODNIK_GRACZA.md`, `SCENARIO_DOSSIER.md`, `BALANCE_DOSSIER.md`, `DEBUG_LOG.md`, `ROADMAP.md`, `GEMINI.md`.
* **Opis wdrożonych zmian i przyczyn (`BUG-29`):**
  * **1. Powiadomienia Kwatermistrza P2 (`horde_quests.py`):** w `06d_P2_QM_Cooldown_T1..T3_240s` dodano efekt `play_sound` (`Play_Tribute_Received` dla `PlayerId.TWO`), flarę na `(4, 164)` oraz wyróżniony komunikat czatu `[KWATERMISTRZ P2 - GOTOWY!]`.
  * **2. Skalowanie Wyłomów Saperskich `F9`/`F12` (`horde_waves.py`):** wyodrębniono pomocnik `add_scaled_breach_variants` rozbijający spawn jednostek w `_Warn` i `_Execute` Fali 9 oraz Fali 12 na 5 wariantów `_Diff_{M2..P2}` przez `scale_comp_for_level` (łącznie 20 wariantów podpiętych pod dezaktywację po zburzeniu `G2_Snipers`), pozostawiając pojedyncze triggery wycinki drzew/komunikatów.
  * **3. Przesunięcie 3. Rajdu Handlowego z F12 na F13 (`horde_config.py`, `horde_waves.py`):** zmieniono zbiór fal rajdowych z `(8, 10, 12, 14)` na `trade_raid_counts = {8: 10, 10: 14, 13: 18, 14: 22}`, odciążając wschodni sektor `P4` w F12 (`154 -> 115` jedn.) i wyrównując presję w F13 (`82 -> 121` jedn.) oraz aktualizując tytuły fal w `get_wave_definitions()`.
  * **4. Arytmetyczne rozdzielenie timerów `02e`, `01d–01f`, `04c`/`04e` (`horde_config.py`, `horde_waves.py`):** ustawiono `02e_Push_Gate_Units_Deep_Into_Base` jako `enabled=False` z nowym triggerem startowym `02e_Start_Push_Loop_At_11s` (`timer=11` -> odpalenia `11 + 17k` s bez kolizji z falami aż do 192. min), przesunięto badania AI w `BALANCE` (`533`, `1103`, `2093` s = `+23 s` po F1/F3/F6) oraz przełączniki `04c`/`04e` o `+1 s` (`2118` i `3318` s).
  * **5. Dopracowanie Finałowego Boss Fightu (`horde_config.py`, `horde_quests.py`):** dodano `07a_Reset_Mage_Shield_If_Active` przed `07a` (gasi tarczę `+8/+8` na `P7`, jeśli `02d` było aktywne), wyłączono w `07a` triggery aury Imama (`02a–02d`) i zdjęto połowę Furii Settlementów z `P8` (`-42 HP, -4 Atk`), oraz rozszerzono strefę detekcji Słoni Bossa w `07b_Boss_Elephant_Guard_Heal` i `07b_Boss_Elephants_Slain_Disable_Heal` z `(40, 90, 135, 175)` na `(15, 85, 140, 185)`.
* **Weryfikacja binarna:**
  * `python -m ruff check .` -> `All checks passed!`.
  * `python test_horde_scenario.py -v` -> `Ran 32 tests in 81.288s` (`OK`, `32/32` testów zaliczonych, w tym `test_v705_r16_qm_flares_breach_scaling_f13_trade_timers_and_boss`).
  * Metryki binarnego `Kroniki_Rubiezy_Horda_Coop.aoe2scenario` w docelowym folderze gry (`OUTPUT_SCENARIO` — celowy mechanizm auto-deployu): **`242 918` bajtów**, **`1066` triggerów**, **`5350` obiektów startowych** (`P0=5142, P1=37, P2=18, P3=26, P4=39, P5=13, P6=12, P7=10, P8=53`), topologiczne `trigger_id` Sanktuarium `09_Diff_*` (`595..602`, porządek zachowany).

### Wdrożenie 18: Etap R17 — Aktualizacja v7.1.0 (Warianty `4P / 3P / 2P` i Pasywne Garnizony Sojusznicze) [STATUS: OK]
* **Zmodyfikowane pliki:** `horde_config.py`, `generate_horde_quests_scenario.py`, `horde_map.py`, `horde_waves.py`, `horde_quests.py`, `test_horde_scenario.py`, `horda.md`, `PRZEWODNIK_GRACZA.md`, `SCENARIO_DOSSIER.md`, `BALANCE_DOSSIER.md`, `DEBUG_LOG.md`, `ROADMAP.md`, `GEMINI.md`.
* **Opis wdrożonych zmian:**
  * **1. Parametryzacja profili `4P / 3P / 2P` (`horde_config.py`, `generate_horde_quests_scenario.py`):** dodano `@dataclass VariantProfile`, `VARIANT_PROFILES[4/3/2]`, `OUTPUT_SCENARIOS`, `scale_eco_reward()`, stałe technologii `TECH_MASONRY/ARCHITECTURE/KEEP/CROSSBOWMAN/PIKEMAN/ARBALESTER/MURDER_HOLES/HALBERDIER`, sparametryzowane opisy `populate_ingame_scenario_descriptions(scenario, variant=...)` oraz `build_horde_scenario(player_count=4, output_path=None)` + `build_all_horde_scenarios()`.
  * **2. Mapa i pasywne AI sojuszników (`horde_map.py`, `horde_waves.py`):** w `3P` i `2P` `P2` startuje na Wschodzie `(76, 166)` (Brama Wschodnia/Handlowa + Mur `Q1`), `P4` (`NoneAi`, `Byzantines`, `CASTLE_AGE`) otrzymuje `Feitorię (54, 146)` i `Market (46, 148)`; w `2P` `P3` (`NoneAi`, `Britons`, `CASTLE_AGE`) otrzymuje Bramę Północną `(48, 100)` i wzmocniony `Castle (48, 110)` (`+2000 HP`) + `2x Guard Tower` (`+500 HP`), bez własnego TC/wieśniaków. Gracze ludzcy otrzymują `extra_start_vills` (`+1` w `3P`, `+2` w `2P`) oraz startowy `RES_BONUS_POP_CAP` (`+25` w `3P`, `+75` w `2P`).
  * **3. Pasywne Garnizony Sojusznicze (`06f_*`, `horde_quests.py`):** po rejestracji `09_Diff_*` dodano `setup_allied_passive_garrisons`: Straż Cytadeli `P4` (`853s / 360s`, limit `12` w `3P`, `10` w `2P`, `2x Pikeman+2x Crossbowman -> 2x Halberdier+2x Arbalester` o `2107s`), Garnizon Bramy Północnej `P3` w `2P` (`733s / 300s`, limit `14`, `3x Pikeman+3x Crossbowman -> 3x Halberdier+3x Arbalester` o `2105s`) oraz smycz `06f_Ally_Contain_Inside_Fortress` (`5s`) utrzymującą obrońców wewnątrz Twierdzy.
  * **4. Skalowanie Hordy, nagród i celów (`horde_waves.py`, `horde_quests.py`):** dodano `scale_comp_by_factor` (`1.00 / 0.78 / 0.58`) na falach, wyłomach, rajdach, garnizonach, kontratakach i Bossa (`1x Subotai`), przeskalowano nagrody przez `scale_eco_reward`, ograniczono rotację Szakali wyłącznie do istniejących TC ludzkich oraz dostosowano `Q2` (`q2_shield_heal`, Kolubryny `P1` w `2P`), `PoI 1–3`, naprawy `QM`, `07b_Boss_Elephant_Guard_Heal` (`boss_regen_per_3s`), `07d`/`08` i `00_TLDR_Modal_1..4`.
  * **5. Walidacja (`test_horde_scenario.py` — `36/36` testów OK) i aktualizacja dokumentacji + `Backlog Wariantów 2P/3P` w `ROADMAP.md`.**
* **Weryfikacja binarna i metryki wszystkich 3 wariantów:**
  * `python -m ruff check .` -> `All checks passed!`.
  * `python test_horde_scenario.py -v` -> `36/36` testów OK (32 testy `4P` bez regresji + 4 testy `3P`/`2P`).
  * **`4P` (`Kroniki_Rubiezy_Horda_Coop.aoe2scenario`):** **`242 887` B**, **`1066` triggerów**, **`5350` obiektów** (`P0=5142, P1=37, P2=18, P3=26, P4=39, P5=13, P6=12, P7=10, P8=53`), `09_Diff_*` ID `595..602`.
  * **`3P` (`Kroniki_Rubiezy_Horda_Coop_3P.aoe2scenario`):** **`216 570` B**, **`1058` triggerów**, **`5225` obiektów** (`P0=5029, P1=38, P2=41, P3=27, P4=2, P5=13, P6=12, P7=10, P8=53`), `09_Diff_*` ID `585..592`.
  * **`2P` (`Kroniki_Rubiezy_Horda_Coop_2P.aoe2scenario`):** **`193 521` B**, **`1049` triggerów**, **`5057` obiektów** (`P0=4871, P1=39, P2=42, P3=15, P4=2, P5=13, P6=12, P7=10, P8=53`), `09_Diff_*` ID `575..582`.

### Wdrożenie 19: Etap R18 — Aktualizacja v7.2.0 (Pakiet „Wywiad, Front i Odciążenie” dla `4P / 3P / 2P`) [STATUS: OK]
* **Zmodyfikowane pliki:** `horde_config.py`, `horde_map.py`, `horde_waves.py`, `horde_quests.py`, `test_horde_scenario.py`, `horda.md`, `PRZEWODNIK_GRACZA.md`, `SCENARIO_DOSSIER.md`, `BALANCE_DOSSIER.md`, `DEBUG_LOG.md`, `ROADMAP.md`, `GEMINI.md`.
* **Opis wdrożonych zmian:**
  * **1. Główne Uderzenie (`setup_main_thrust_system` w `horde_waves.py`, `horde_config.py`):** zarejestrowano zmienne scenariusza (`var_main_thrust`, `var_thrust_cancelled`, `var_courier_route`, `var_gate_tmp`, `var_gate_north`, `var_gate_center`, `var_gate_east`); od F5 do F14 na `-83s` (`w_sec - 83`, zero kolizji z `:00/:30` i `11+17k`) zegary `03_MT_W*_Roll_Clock` wyzwalają 1-tickową kaskadę w kolejności ID `03_MT_Roll_Cancelled < 03_MT_Roll_North (33%) < 03_MT_Roll_Center (50%) < 03_MT_Roll_East (fallback)`, zapalającą flarę nad wylosowaną bramą i baner `03_MT_Banner_*` (`order=108`). W `w_sec` `03_MT_W*_Spawn_Clock` uruchamia odpowiedni koszyk erowy (`B1: F5–6`, `B2: F7–10`, `B3: F11–14` — wyłącznie piechota/łucznicy/jazda, bez Słoni, Moździerzy i Imamów, skalowanych `horde_scale` i `scale_comp_for_level`), po czym `03_MT_PostSpawn_Reset` zeruje obie zmienne i gasi banery.
  * **2. Kurier Chana (`setup_khan_courier_system` w `horde_waves.py`, `horde_config.py`, `horde_map.py`):** dopisano `COURIER_UNIT_ID = UnitInfo.RELIC_CART.ID (1304)` jako 31. jednostkę w `ENEMY_UNIT_REGISTRY` (`250 HP`, `Hero=1`, `speed=1.05`, pancerz `2/4` w `01b`). W `w_sec + 47` po `F5, F7, F9, F11, F13` losowana jest 1 z 3 czystych tras `COURIER_ROUTES` (z wyczyszczonymi pasami bez drzew `r=2` w `horde_map.py` oraz `0` kolizji ze smyczami `P8`, strefami `02e`, strefą Imama i wodą — trasa wschodnia poprowadzona korytarzem `(118,146)->(118,162)->(138,164)->(160,164)->(166,142)` omijającym smycz `Q3 (142,118)` i grzbiet `y=134`) z `task_object(MOVE, queue_action=1)` i flarami na starcie, w `60s` i `120s`. Ścisła kolejność ID `Reached < Timeout (220s) < Killed` gwarantuje, że zabicie Kuriera ustawia `var_thrust_cancelled = 1` (anulując najbliższe Główne Uderzenie) i daje każdemu z `human_players` po `+200G / +200F` (`× eco_reward_mult`).
  * **3. Pakiet Odciążenia Uwagi Graczy (`horde_quests.py`, `horde_waves.py`):**
    * **Autopilot Kwatermistrza `P2` (`06d_P2_QM_Autopilot_T{1,2,3}`):** pętlowe triggery `timer=107` uzbrajane równolegle z flagami `QM` i wyłączane każdym ręcznym wyborem oraz awansem Tieru; przy bezczynności wypłacają `60%` pakietu Eko (zaokrąglone do `5` przez `scale_eco_reward`, bez naprawy murów) i uruchamiają cooldown `240s`.
    * **Alerty Przeciążenia Bramy (`setup_gate_overload_alerts`):** startery `5s / 7s / 9s` uruchamiają pętle `timer=30` (`count_units_into_variable` `P5–P8`); przekroczenie `gate_alert_threshold` (`4P: 35`, `3P: 28`, `2P: 22`) odpala SOS z flarą, dźwiękiem i cooldownem `60s`.
    * **Ostatnia Reduta Cytadeli (`08a_Last_Stand_Citadel_40pct`):** zmieniono HP Feitorii w `01_Init` na jawne `Operation.SET 6000 HP`, oczyszczono plac `(54, 152)` niezależnie od wariantu oraz dodano trigger z dwoma warunkami `object_hp(< 2400)` i `object_hp(> 0)` leczący Cytadelę o `+1000 HP` i spawnujący `6x Halberdier + 6x Arbalester` na 12 wolnych polach `(50..55, 151..152)` dla `citadel_owner`. W `07a` dodano dezaktywację `main_thrust_triggers` i `courier_triggers`.
  * **4. Testy (`test_horde_scenario.py` — `39/39` OK) i pełna aktualizacja dokumentacji (`v7.2.0`).**
* **Weryfikacja binarna i metryki wszystkich 3 wariantów:**
  * `python -m ruff check .` -> `All checks passed!`.
  * `python test_horde_scenario.py -v` -> `Ran 39 tests in 235.088s` (`OK`, `39/39` testów zaliczonych: 32 `4P` + 3 `3P/2P` + 3 `R18` dla wszystkich wariantów + 1 dodatkowy z istniejących 36 -> łącznie `39` testów).
  * **`4P` (`Kroniki_Rubiezy_Horda_Coop.aoe2scenario`):** **`268 041` B**, **`1235` triggerów**, **`7` zmiennych**, **`5350` obiektów** (`P0=5142, P1=37, P2=18, P3=26, P4=39, P5=13, P6=12, P7=10, P8=53`), `09_Diff_*` ID `595..602`.
  * **`3P` (`Kroniki_Rubiezy_Horda_Coop_3P.aoe2scenario`):** **`238 809` B**, **`1227` triggerów**, **`7` zmiennych**, **`5225` obiektów** (`P0=5029, P1=38, P2=41, P3=27, P4=2, P5=13, P6=12, P7=10, P8=53`), `09_Diff_*` ID `585..592`.
  * **`2P` (`Kroniki_Rubiezy_Horda_Coop_2P.aoe2scenario`):** **`214 053` B**, **`1218` triggerów**, **`7` zmiennych**, **`5057` obiektów** (`P0=4871, P1=39, P2=42, P3=15, P4=2, P5=13, P6=12, P7=10, P8=53`), `09_Diff_*` ID `575..582`.


### Wdrożenie 20: Hotfix v7.2.1 (Domknięcie audytu v7.1.0 + v7.2.0) [STATUS: OK]
* **Zmodyfikowane pliki:** `horde_config.py`, `horde_waves.py`, `horde_quests.py`, `test_horde_scenario.py`, `horda.md`, `PRZEWODNIK_GRACZA.md`, `SCENARIO_DOSSIER.md`, `BALANCE_DOSSIER.md`, `GEMINI.md`, `DEBUG_LOG.md`.
* **Przyczyna i rozwiązanie:** (1) `courier_timeout_sec` 220 -> 190 (Kurier F5 kończy bieg najpóźniej w F5+237 s, 10 s przed losowaniem F6 w F5+247 s; trigger `*_Timeout_190s`), `07a` usuwa Kuriera `1304` `P8` z całej mapy; (2) startery Alertów Bram 5/7/9 s -> 5/13/19 s (okres 30 s, brak zbieżności 7 mod 30 z `w_sec - 83`); (3) weryfikacja: eskorta `07b` i kontrataki `05_*` już przechodziły przez `scale_comp_by_factor(horde_scale)`, a Mur/Wieże `Q1` już używały `variant.q1_owner` - bez zmian w kodzie; (4) `06d_P2_QM_Mil_*`/`Eco_*` miały już niższe `trigger_id` niż `Autopilot_T*` - dopisano asercję (`test_v721_qm_manual_before_autopilot_and_07a_courier_cleanup`); (5) poprawki dokumentacji i bump wersji do v7.2.1 (opisy w grze, GEMINI.md).
* **Weryfikacja:** `python -m ruff check .` -> All checks passed!; `python test_horde_scenario.py -v` -> Ran 40 tests, OK (4P/3P/2P).

### Wdrożenie 21: Etap R19 — Aktualizacja v7.3.0 (Flary 274/Dźwięki/QM Baner, Kurier 0.48, Anty-Snipe Q3/G2/G3, Gwardia Chana W06–W14 & Balans 3P/2P, Finał 6500 HP) [STATUS: OK]
* **Zmodyfikowane pliki:** `horde_config.py`, `horde_map.py`, `horde_waves.py`, `horde_quests.py`, `test_horde_scenario.py`, `horda.md`, `PRZEWODNIK_GRACZA.md`, `SCENARIO_DOSSIER.md`, `BALANCE_DOSSIER.md`, `DEBUG_LOG.md`, `ROADMAP.md`, `GEMINI.md`.
* **Opis wdrożonych zmian (`BUG-30` — wnioski z pełnej powtórki `3P` `01:07:20`, zero OOS):**
  * **1. Naprawa flar (`274`), dźwięków Wwise i banera gotowości Kwatermistrza `P2` (`horde_config.py`, `horde_waves.py`, `horde_quests.py`):** zmieniono `FLARE_UNIT_ID = OtherInfo.FLARE.ID (274)` i wydzielono `TEMP_MAP_REVEAL_ID = OtherInfo.SMALL_TEMP_MAP_REVEAL.ID (112)`; dodano stałe `SOUND_TRIBUTE = "Play_Tribute"`, `SOUND_ALARM = "Play_Under_Attack"`, `SOUND_BOSS_HORN = "Play_Wonder_Started"`. W `send_highlight_chat()` usunięto martwą gałąź `flare`, dodano tworzenie prawdziwych flar `274` dla każdego z `human_players`, opcjonalne `reveal: bool` (`112`) i `sound_name`. Dodano statyczny baner `06d_P2_QM_Ready_Banner` (`order=107`, `[KWATERMISTRZ P2: GOTOWY!]`) zapalany z flagami `QM` i gaszony przez ręczny wybór lub Autopilot `107s`.
  * **2. Widoczny i łapalny Kurier Chana (`horde_config.py`, `horde_waves.py`):** obniżono prędkość `COURIER_UNIT_ID (1304)` z `1.05` na **`0.48`** (~130–170 s na przejazd, timeout `190 s`), dodano `COURIER_ROUTE_SECTORS` (`{1: 'CENTRUM', 2: 'WSCHÓD', 3: 'PÓŁNOC'}`) i 3 pingi z `flara 274 + reveal 112` w `0s` (`pts[0]`), `45s` (`pts[2]`) oraz `90s` (`pts[3]`).
  * **3. Stopniowane zamknięcie exploitu samobójczego snipe’a (`horde_config.py`, `horde_map.py`, `horde_quests.py`, `horde_waves.py`):**
    * `G1`: 1 cel główny (bez zmian).
    * `Q3`, `G2_Snipers`, `G2_Mages`: wyeksportowano w `ctx` kluczowe budynki osłonowe (`q3_key_keeps`, `g2_snipers_key_bldgs`, `g2_mages_key_bldgs`); zaliczenie wymaga zniszczenia wszystkich 3 budynków + `<= 3` żywych jednostek wojskowych właściciela w `±16`. Dodano jednorazowe triggery lokalnej odsieczy `06c_Relief_*` (`< 1950 HP` w `Q3` / `< 3600 HP` w `G2` lub utrata budynku osłonowego -> `8x Halberdier + 6x Heavy Camel Rider`, skal. `horde_scale`, w środku obozu).
    * `G3_North`, `G3_East`: wyeksportowano `g3_north_flank_castles` i `g3_east_flank_castles`; zaliczenie wymaga wszystkich 3 Zamków + `<= 3` jednostek `P8` w `±18`, po czym `collapse_camp_buildings(..., radius=16)` i `var_settlements_cleared += 1` (`07a` wymaga `== 6`). Dodano pętlę Tarczy Zamków Bocznych `05_{s_key}_Center_Shield_Loop` (`+250 HP/2s` dopóki żyje flank_a lub flank_b + ostrzeżenie `< 4750 HP`) oraz ciężką odsiecz `06c_Relief_*` (`< 3840 HP` lub 1. flank -> `10x Halberdier + 8x Heavy Camel Rider + 2x Iron Elephant`, skal. `horde_scale`).
  * **4. Wzmocnienie balansu `3P`/`2P`, `MAIN_THRUST_BASKETS` i Gwardia Chana `W06–W14` (`horde_config.py`, `horde_waves.py`):** `3P`: `horde_scale 0.78 -> 0.92`, `pop_cap 275 -> 260`, `eco_reward_mult 1.25 -> 1.10`, `boss_scale_floor = 0.85`; `2P`: `horde_scale 0.58 -> 0.68`, `eco_reward_mult 1.50 -> 1.30`, `boss_scale_floor = 0.70`; `B2`: `46` jedn. (`19 Halb, 16 Arb, 11 Cav`), `B3`: `62` jedn. (`25 Halb, 20 Arb, 17 Pal`); dodano `setup_khan_guard_system` (`03_KG_W06..W14_Clock` + `Early/Late_Diff_*`) dla `P8` na Bramie Centralnej, wyłączany dopiero w `07a`.
  * **5. Wyraźny i wymagający Finał z Wielkim Chanem (`horde_config.py`, `horde_quests.py`):** `FINAL_BOSS_HERO_ID (698)` wzmocniony do **`6500 HP`** i **`10/12` pancerza**; eskorta i skrzydła skalowane `max(horde_scale, boss_scale_floor)`; rozdzielenie skrzydeł do `07a2_Boss_Vanguard_Flanks_30s` (`30s`), alert `-15s` w `07a3_Boss_Warning_15s` (`45s`), spawn Subotaia w `07b` (`60s`) z `Play_Wonder_Started` + potrójną flarą `274` + `112` oraz stały beacon `07b_Boss_Beacon_15s` (wyłączany w `07d`).
* **Weryfikacja binarna i metryki wszystkich 3 wariantów (`test_horde_scenario.py` + `ruff`):**
  * `python -m ruff check .` -> `All checks passed!` (kod wyjścia `0`).
  * `python test_horde_scenario.py -v` -> **`Ran 45 tests in 262.558s`** (`OK`, kod wyjścia `0`; pełny zestaw dla `4P/3P/2P` wraz z `TestR19FlaresCourierAntiSnipeBalanceAndBoss`).
  * **`4P` (`Kroniki_Rubiezy_Horda_Coop.aoe2scenario`):** **`282 412` B**, **`1284` triggerów**, **`8` zmiennych**, **`5350` obiektów** (`P0=5142, P1=37, P2=18, P3=26, P4=39, P5=13, P6=12, P7=10, P8=53`), `09_Diff_*` ID `595..602`.
  * **`3P` (`Kroniki_Rubiezy_Horda_Coop_3P.aoe2scenario`):** **`262 955` B**, **`1276` triggerów**, **`8` zmiennych**, **`5225` obiektów** (`P0=5029, P1=38, P2=41, P3=27, P4=2, P5=13, P6=12, P7=10, P8=53`), `09_Diff_*` ID `585..592`.
  * **`2P` (`Kroniki_Rubiezy_Horda_Coop_2P.aoe2scenario`):** **`230 601` B**, **`1267` triggerów**, **`8` zmiennych**, **`5057` obiektów** (`P0=4871, P1=39, P2=42, P3=15, P4=2, P5=13, P6=12, P7=10, P8=53`), `09_Diff_*` ID `575..582`.