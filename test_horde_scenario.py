"""
test_horde_scenario.py - Kompleksowy zestaw testow jednostkowych, integracyjnych
oraz walidacji binarnej plikow .aoe2scenario dla scenariusza Kroniki Rubiezy: Horda (v7.3.0 - 4P/3P/2P).
"""

import tempfile
import unittest
from collections import deque
from pathlib import Path

from AoE2ScenarioParser.datasets.buildings import BuildingInfo
from AoE2ScenarioParser.datasets.conditions import ConditionId
from AoE2ScenarioParser.datasets.effects import EffectId
from AoE2ScenarioParser.datasets.object_support import Civilization
from AoE2ScenarioParser.datasets.other import OtherInfo
from AoE2ScenarioParser.datasets.players import PlayerId
from AoE2ScenarioParser.datasets.trigger_lists import (
    ActionType,
    Comparison,
    ObjectState,
    ObjectType,
    Operation,
)
from AoE2ScenarioParser.datasets.units import UnitInfo
from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario

from generate_horde_quests_scenario import build_horde_scenario
from horde_config import (
    ATTR_ARMOR,
    ATTR_ATTACK,
    ATTR_BLAST_ATTACK_LEVEL,
    ATTR_HERO_STATUS,
    ATTR_HIT_POINTS,
    ATTR_MAXIMUM_RANGE,
    ATTR_MOVEMENT_SPEED,
    BALANCE,
    COURIER_ROUTE_SECTORS,
    COURIER_ROUTES,
    COURIER_UNIT_ID,
    ELITE_BATTLE_ELEPHANT_ID,
    ELITE_BERSERK_ID,
    ENEMY_UNIT_REGISTRY,
    FEITORIA_ID,
    FINAL_BOSS_HERO_ID,
    FLAG_A_ID,
    FLAG_B_ID,
    FLAMING_CAMEL_ID,
    FLARE_UNIT_ID,
    FORTIFIED_PALISADE_ID,
    HUSSAR_ID,
    IMAM_UNIT_ID,
    KHAN_GUARD_COMPS,
    KREPOST_ID,
    MAIN_THRUST_BASKETS,
    MAP_REVEALER_ID,
    MAP_SIZE,
    ONAGER_PROJECTILE_IDS,
    OUTPUT_SCENARIO,
    OUTPUT_SCENARIO_2P,
    OUTPUT_SCENARIO_3P,
    OUTPUT_SCENARIOS,
    PALISADE_GATE_NW_SE_ID,
    PALISADE_GATE_SW_NE_ID,
    PETARD_ID,
    PLAYER_MOUNTED_RANGED_UNITS,
    RELIC_ID,
    RES_BONUS_POP_CAP,
    RES_FOOD,
    RES_GOLD,
    RES_STONE,
    RES_WOOD,
    ROCK_CLIFF_ID,
    SIEGE_ONAGER_ID,
    SOUND_ALARM,
    SOUND_BOSS_HORN,
    SOUND_TRIBUTE,
    TECH_ARBALESTER,
    TECH_ARCHITECTURE,
    TECH_BALLISTICS,
    TECH_BLAST_FURNACE,
    TECH_BLOODLINES,
    TECH_BODKIN_ARROW,
    TECH_BRACER,
    TECH_CHAIN_BARDING,
    TECH_CHAIN_MAIL,
    TECH_CHEMISTRY,
    TECH_CROSSBOWMAN,
    TECH_FAITH,
    TECH_FLETCHING,
    TECH_FORGING,
    TECH_HALBERDIER,
    TECH_HUSBANDRY,
    TECH_IMPERIAL_AGE,
    TECH_IRON_CASTING,
    TECH_KEEP,
    TECH_MASONRY,
    TECH_MURDER_HOLES,
    TECH_PIKEMAN,
    TECH_PLATE_BARDING,
    TECH_PLATE_MAIL,
    TECH_SCALE_BARDING,
    TECH_SCALE_MAIL,
    TECH_SIEGE_ENGINEERS,
    TECH_SQUIRES,
    TEMP_MAP_REVEAL_ID,
    TERRAIN_WATER,
    TORCH_ID,
    TREE_OAK_ID,
    TREE_PINE_ID,
    VARIANT_PROFILES,
    get_wave_definitions,
    scale_eco_reward,
)
from horde_waves import scale_comp_by_factor, scale_comp_for_level

_CACHED_SCENARIO: AoE2DEScenario | None = None
_CACHED_VARIANT_SCENARIOS: dict[int, AoE2DEScenario] = {}


def get_compiled_scenario() -> AoE2DEScenario:
    global _CACHED_SCENARIO
    if _CACHED_SCENARIO is None:
        build_horde_scenario()
        _CACHED_SCENARIO = AoE2DEScenario.from_file(str(OUTPUT_SCENARIO))
    return _CACHED_SCENARIO


def get_compiled_variant_scenario(player_count: int) -> AoE2DEScenario:
    if player_count == 4:
        return get_compiled_scenario()
    if player_count not in _CACHED_VARIANT_SCENARIOS:
        out_path = build_horde_scenario(player_count=player_count)
        _CACHED_VARIANT_SCENARIOS[player_count] = AoE2DEScenario.from_file(str(out_path))
    return _CACHED_VARIANT_SCENARIOS[player_count]


class TestWaveScalingAlgorithm(unittest.TestCase):
    """Testy deterministycznego algorytmu skalowania kompozycji jednostek (Etap 2 / BUG-04)."""

    def test_empty_and_zero_compositions(self):
        self.assertEqual(scale_comp_for_level([], -2), [])
        self.assertEqual(scale_comp_for_level([], 0), [])
        self.assertEqual(scale_comp_for_level([], 2), [])
        self.assertEqual(scale_comp_for_level([(UnitInfo.ELITE_JANISSARY.ID, 0), (IMAM_UNIT_ID, 0)], -2), [])
        self.assertEqual(scale_comp_for_level([(UnitInfo.ELITE_JANISSARY.ID, 0)], 1), [])

    def test_single_unit_scaling(self):
        u_id = UnitInfo.ELITE_JANISSARY.ID
        # Poziom 0: dokladna tozsamosc
        self.assertEqual(scale_comp_for_level([(u_id, 2)], 0), [(u_id, 2)])
        # Poziom +1 (+25%): round_half_up(2 * 1.25) = round_half_up(2.5) = 3
        self.assertEqual(scale_comp_for_level([(u_id, 2)], 1), [(u_id, 3)])
        # Poziom +2 (+50%): 2 * 1.5 = 3
        self.assertEqual(scale_comp_for_level([(u_id, 2)], 2), [(u_id, 3)])
        # Poziom -1 (-20%): 2 * 0.8 = 1.6 -> 2
        self.assertEqual(scale_comp_for_level([(u_id, 2)], -1), [(u_id, 2)])
        # Poziom -2 (-40%): 2 * 0.6 = 1.2 -> 1
        self.assertEqual(scale_comp_for_level([(u_id, 2)], -2), [(u_id, 1)])

    def test_multi_pass_reduction_with_mandatory_units(self):
        # 10 pozycji ze specjalistami (mandatory_min_one=True, np. Snajper Imperialny = 557) po 1 szt.
        # oraz 1 pozycja zwykla (np. PIKEMAN = 358) 10 szt. na poziomie -2 (60%).
        # Sumarycznie: 20 jednostek * 0.60 = 12 jednostek docelowo.
        # Wszyscy specjalisci musza zachowac minimum 1 szt. (10 * 1 = 10),
        # wiec zwykla jednostka musi zostac zredukowana do 2 szt.
        comp = [(557, 1)] * 10 + [(358, 10)]
        scaled = scale_comp_for_level(comp, -2)
        total_scaled = sum(cnt for _, cnt in scaled)
        self.assertEqual(total_scaled, 12)
        # Specjalisci zachowuja min. 1 sztuke
        for i in range(10):
            self.assertEqual(scaled[i], (557, 1))
        # Pikinierzy zredukowani do 2
        self.assertEqual(scaled[10], (358, 2))

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            scale_comp_for_level([(UnitInfo.ELITE_JANISSARY.ID, -1)], 0)
        with self.assertRaises(ValueError):
            scale_comp_for_level([(UnitInfo.ELITE_JANISSARY.ID, 2)], 99)

    def test_full_wave_sweep_monotonicity_and_integrity(self):
        """Sprawdza wszystkie 14 fal, wszystkie obozy i poziomy -2..+2 pod katem monotonicznosci."""
        wave_defs = get_wave_definitions()
        s_keys = ["g1_north", "g1_east", "g2_snipers", "g2_mages", "g3_north", "g3_east"]

        for w_def in wave_defs:
            for s_key in s_keys:
                comp = getattr(w_def, s_key)
                if not comp:
                    continue
                orig_total = sum(cnt for _, cnt in comp)

                totals = {}
                for lvl in [-2, -1, 0, 1, 2]:
                    scaled = scale_comp_for_level(comp, lvl)
                    t_sum = sum(cnt for _, cnt in scaled)
                    totals[lvl] = t_sum
                    self.assertGreater(t_sum, 0, f"Fala {w_def.wave_num} {s_key} lvl {lvl} ma 0 jednostek!")

                # Poziom 0 musi miec dokladnie orig_total
                self.assertEqual(totals[0], orig_total)
                # Monotonicznosc: sum(-2) <= sum(-1) <= sum(0) <= sum(1) <= sum(2)
                self.assertLessEqual(totals[-2], totals[-1])
                self.assertLessEqual(totals[-1], totals[0])
                self.assertLessEqual(totals[0], totals[1])
                self.assertLessEqual(totals[1], totals[2])


class TestEnemyUnitRegistryAndSanctuary(unittest.TestCase):
    """Testy spojnosci rejestru jednostek oraz odwracalnosci zmian trudnosci w Sanktuarium."""

    def test_registry_completeness_across_all_spawns(self):
        """Wszystkie ID uzywane w triggerach spawnu Hordy P5-P8 musza byc w ENEMY_UNIT_REGISTRY."""
        scenario = get_compiled_scenario()
        ai_players = {PlayerId.FIVE.value, PlayerId.SIX.value, PlayerId.SEVEN.value, PlayerId.EIGHT.value}
        spawned_unit_ids = set()

        for tr in scenario.trigger_manager.triggers:
            for eff in tr.effects:
                if eff.effect_type == EffectId.CREATE_OBJECT and eff.source_player in ai_players:
                    spawned_unit_ids.add(eff.object_list_unit_id)

        self.assertGreater(len(spawned_unit_ids), 0, "Brak spawnujacych sie jednostek AI!")
        for u_id in spawned_unit_ids:
            self.assertIn(u_id, ENEMY_UNIT_REGISTRY, f"Brak jednostki ID {u_id} w ENEMY_UNIT_REGISTRY!")

    def test_iron_elephant_and_jackal_attack_immunity(self):
        """Zelazny Slon i Szakal nie moga miec attack_class, aby nie dostawac bonusow ataku."""
        elephant_spec = ENEMY_UNIT_REGISTRY[ELITE_BATTLE_ELEPHANT_ID]
        self.assertIsNone(elephant_spec.attack_class)
        self.assertTrue(elephant_spec.scales_hp)

        jackal_spec = ENEMY_UNIT_REGISTRY[HUSSAR_ID]
        self.assertIsNone(jackal_spec.attack_class)
        self.assertTrue(jackal_spec.scales_hp)

    def test_sanctuary_cycle_mathematical_zero_drift(self):
        """Symulacja pelnego cyklu 0 -> +1 -> +2 -> +1 -> 0 -> -1 -> -2 -> -1 -> 0 daje dokladnie zero driftu."""
        sim_hp = {u_id: 0 for u_id in ENEMY_UNIT_REGISTRY}
        sim_atk = {u_id: 0 for u_id in ENEMY_UNIT_REGISTRY}

        cycle_transitions = ["pos_up", "pos_up", "pos_down", "pos_down", "neg_down", "neg_down", "neg_up", "neg_up"]

        for mode in cycle_transitions:
            if mode == "pos_up":
                for u_id, spec in ENEMY_UNIT_REGISTRY.items():
                    if spec.scales_hp:
                        sim_hp[u_id] += BALANCE["diff_step_up_hp"]
                    if spec.attack_class is not None:
                        sim_atk[u_id] += BALANCE["diff_step_up_atk"]
            elif mode == "pos_down":
                for u_id, spec in ENEMY_UNIT_REGISTRY.items():
                    if spec.scales_hp:
                        sim_hp[u_id] -= BALANCE["diff_step_up_hp"]
                    if spec.attack_class is not None:
                        sim_atk[u_id] -= BALANCE["diff_step_up_atk"]
            elif mode == "neg_down":
                for u_id, spec in ENEMY_UNIT_REGISTRY.items():
                    if spec.scales_hp:
                        sim_hp[u_id] -= spec.hp_delta_down
            elif mode == "neg_up":
                for u_id, spec in ENEMY_UNIT_REGISTRY.items():
                    if spec.scales_hp:
                        sim_hp[u_id] += spec.hp_delta_down

        for u_id, spec in ENEMY_UNIT_REGISTRY.items():
            self.assertEqual(sim_hp[u_id], 0, f"Dryf HP dla {spec.name} ({u_id}): {sim_hp[u_id]}")
            self.assertEqual(sim_atk[u_id], 0, f"Dryf Ataku dla {spec.name} ({u_id}): {sim_atk[u_id]}")

        # Weryfikacja bezposrednio na skompilowanych efektach MODIFY_ATTRIBUTE w 8 triggerach 09_Diff_*
        scenario = get_compiled_scenario()
        t_map = {t.name: t for t in scenario.trigger_manager.triggers}
        cycle_trigger_names = [
            "09_Diff_Up_0_to_P1",
            "09_Diff_Up_P1_to_P2",
            "09_Diff_Down_P2_to_P1",
            "09_Diff_Down_P1_to_0",
            "09_Diff_Down_0_to_M1",
            "09_Diff_Down_M1_to_M2",
            "09_Diff_Up_M2_to_M1",
            "09_Diff_Up_M1_to_0",
        ]
        ai_players = [PlayerId.FIVE.value, PlayerId.SIX.value, PlayerId.SEVEN.value, PlayerId.EIGHT.value]
        bin_hp = {(ai_p, u_id): 0 for ai_p in ai_players for u_id in ENEMY_UNIT_REGISTRY}
        bin_atk = {(ai_p, u_id): 0 for ai_p in ai_players for u_id in ENEMY_UNIT_REGISTRY}

        for trig_name in cycle_trigger_names:
            self.assertIn(trig_name, t_map)
            tr = t_map[trig_name]
            mod_effs = [e for e in tr.effects if e.effect_type == EffectId.MODIFY_ATTRIBUTE]
            self.assertGreater(len(mod_effs), 0, f"{trig_name} nie posiada efektow MODIFY_ATTRIBUTE!")
            for eff in mod_effs:
                key = (eff.source_player, eff.object_list_unit_id)
                self.assertIn(key, bin_hp)
                sign = 1 if eff.operation == Operation.ADD.value else -1
                self.assertIn(eff.operation, (Operation.ADD.value, Operation.SUBTRACT.value))
                if eff.object_attributes == ATTR_HIT_POINTS:
                    bin_hp[key] += sign * eff.quantity
                elif eff.object_attributes == ATTR_ATTACK:
                    val = eff.armour_attack_quantity if eff.armour_attack_quantity is not None else (eff.quantity % 65536)
                    bin_atk[key] += sign * val

        for key, drift_hp in bin_hp.items():
            self.assertEqual(drift_hp, 0, f"Binarny dryf HP dla {key}: {drift_hp}")
        for key, drift_atk in bin_atk.items():
            self.assertEqual(drift_atk, 0, f"Binarny dryf Ataku dla {key}: {drift_atk}")


class TestScenarioBinaryStructure(unittest.TestCase):
    """Asercje na wygenerowanym binarnym pliku .aoe2scenario."""

    @classmethod
    def setUpClass(cls):
        cls.scenario = get_compiled_scenario()
        cls.tm = cls.scenario.trigger_manager
        cls.triggers = cls.tm.triggers
        cls.t_map = {t.name: t for t in cls.triggers}

    def test_state_markers_and_sanctuary_lock(self):
        """Tylko State_Diff_Lvl_0 jest aktywny na starcie i stanowi dynamiczny baner Objectives (order=109). Mechanizmy blokad i relay zostaly usuniete."""
        for lvl_tag in ["M2", "M1", "0", "P1", "P2"]:
            name = f"State_Diff_Lvl_{lvl_tag}"
            self.assertIn(name, self.t_map)
            tr = self.t_map[name]
            expected_enabled = 1 if lvl_tag == "0" else 0
            self.assertEqual(tr.enabled, expected_enabled, f"{name} ma zly stan enabled!")
            self.assertEqual(tr.looping, 0)
            self.assertEqual(tr.display_on_screen, 1)
            self.assertEqual(tr.description_order, 109)
            self.assertEqual(tr.header, 1)
            self.assertEqual(tr.description, tr.short_description)
            self.assertIn("Poziom Trudnosci (4,138):", tr.short_description)

        self.assertNotIn("00_Obj_Balance_Info", self.t_map)

        # Upewnij sie, ze stare triggery blokujace i przekaznikowe nie istnieja
        for t_name in self.t_map:
            self.assertNotIn("Sanctuary_Unlocked", t_name, f"Znaleziono stary trigger {t_name}!")
            self.assertNotIn("Close_Window", t_name, f"Znaleziono stary trigger {t_name}!")
            self.assertNotIn("Relay2s", t_name, f"Znaleziono stary trigger {t_name}!")

    def test_difficulty_transitions_isolation_bug01(self):
        """Asercja anty-regresyjna BUG-01: triggery 09_Diff_* nie dotykaja zadnych fal i maja wlasciwy porzadek topologiczny."""
        diff_names = [
            "09_Diff_Up_0_to_P1", "09_Diff_Up_P1_to_P2", "09_Diff_Down_P2_to_P1", "09_Diff_Down_P1_to_0",
            "09_Diff_Down_0_to_M1", "09_Diff_Down_M1_to_M2", "09_Diff_Up_M2_to_M1", "09_Diff_Up_M1_to_0",
        ]

        for d_name in diff_names:
            self.assertIn(d_name, self.t_map)
            tr = self.t_map[d_name]

            # Dokladnie 1 warunek: OBJECTS_IN_AREA dla Krola P1
            self.assertEqual(len(tr.conditions), 1, f"{d_name} powinien miec dokladnie 1 warunek!")
            cond = tr.conditions[0]
            self.assertEqual(cond.condition_type, ConditionId.OBJECTS_IN_AREA)
            self.assertEqual(cond.source_player, PlayerId.ONE.value)
            self.assertEqual(cond.object_list, UnitInfo.KING.ID)

            # Teleport i Stop Krola
            has_teleport = any(e.effect_type == EffectId.TELEPORT_OBJECT for e in tr.effects)
            has_stop = any(e.effect_type == EffectId.STOP_OBJECT for e in tr.effects)
            self.assertTrue(has_teleport, f"{d_name} brak teleport_object!")
            self.assertTrue(has_stop, f"{d_name} brak stop_object!")

            # Zero wplywu na fale 03_W* i 03_Endless*
            for eff in tr.effects:
                if eff.effect_type in (EffectId.ACTIVATE_TRIGGER, EffectId.DEACTIVATE_TRIGGER):
                    target_tr = self.tm.triggers[eff.trigger_id]
                    self.assertFalse(
                        target_tr.name.startswith("03_W") or target_tr.name.startswith("03_Endless"),
                        f"{d_name} modyfikuje trigger fali {target_tr.name}! (Regresja BUG-01)",
                    )

        # Porzadek topologiczny trigger_id (595..602)
        # Pad GORNY: P1->P2 (595) < 0->P1 (596) < M1->0 (597) < M2->M1 (598)
        id_up_p1_p2 = self.t_map["09_Diff_Up_P1_to_P2"].trigger_id
        id_up_0_p1 = self.t_map["09_Diff_Up_0_to_P1"].trigger_id
        id_up_m1_0 = self.t_map["09_Diff_Up_M1_to_0"].trigger_id
        id_up_m2_m1 = self.t_map["09_Diff_Up_M2_to_M1"].trigger_id
        self.assertEqual((id_up_p1_p2, id_up_0_p1, id_up_m1_0, id_up_m2_m1), (595, 596, 597, 598))

        # Pad DOLNY: M1->M2 (599) < 0->M1 (600) < P1->0 (601) < P2->P1 (602)
        id_down_m1_m2 = self.t_map["09_Diff_Down_M1_to_M2"].trigger_id
        id_down_0_m1 = self.t_map["09_Diff_Down_0_to_M1"].trigger_id
        id_down_p1_0 = self.t_map["09_Diff_Down_P1_to_0"].trigger_id
        id_down_p2_p1 = self.t_map["09_Diff_Down_P2_to_P1"].trigger_id
        self.assertEqual((id_down_m1_m2, id_down_0_m1, id_down_p1_0, id_down_p2_p1), (599, 600, 601, 602))

    def test_siege_onager_blast_attack_level_bug02(self):
        """01b musi ustawiac ATTR_BLAST_ATTACK_LEVEL = 44 na 2 dla SIEGE_ONAGER_ID dla wszystkich 4 graczy AI."""
        tr_01b = self.t_map["01b_Apply_Specialized_Unit_Archetypes"]
        blast_effects = [
            eff for eff in tr_01b.effects
            if (
                eff.effect_type == EffectId.MODIFY_ATTRIBUTE
                and eff.object_list_unit_id == SIEGE_ONAGER_ID
                and eff.object_attributes == ATTR_BLAST_ATTACK_LEVEL
            )
        ]
        self.assertEqual(len(blast_effects), 4, f"Oczekiwano 4 efektow blast_attack_level, znaleziono {len(blast_effects)}!")
        ai_players = {PlayerId.FIVE.value, PlayerId.SIX.value, PlayerId.SEVEN.value, PlayerId.EIGHT.value}
        found_players = {eff.source_player for eff in blast_effects}
        self.assertEqual(found_players, ai_players)
        for eff in blast_effects:
            self.assertEqual(eff.quantity, 2)

    def test_iron_elephant_attack_resets_in_forge(self):
        """01d, 01e, 01f musza resetowac atak Zelaznego Slonia (do 3) i Szakala (do 2) dla wszystkich 4 graczy AI."""
        ai_players = {PlayerId.FIVE.value, PlayerId.SIX.value, PlayerId.SEVEN.value, PlayerId.EIGHT.value}
        for t_name in ["01d_AI_Techs_Feudal_8m30s", "01e_AI_Techs_Castle_18m", "01f_AI_Techs_Imperial_34m30s"]:
            tr = self.t_map[t_name]

            # Reset ataku Zelaznego Slonia
            elephant_resets = [
                eff for eff in tr.effects
                if (
                    eff.effect_type == EffectId.MODIFY_ATTRIBUTE
                    and eff.object_list_unit_id == ELITE_BATTLE_ELEPHANT_ID
                    and eff.object_attributes == ATTR_ATTACK
                )
            ]
            self.assertEqual(len(elephant_resets), 4, f"{t_name} brak 4 resetow ataku Slonia (jest {len(elephant_resets)})!")
            self.assertEqual({e.source_player for e in elephant_resets}, ai_players)
            for eff in elephant_resets:
                val = eff.armour_attack_quantity if eff.armour_attack_quantity is not None else (eff.quantity % 65536)
                self.assertEqual(val, BALANCE["tank_unit_atk"])

            # Reset ataku Szakala
            jackal_resets = [
                eff for eff in tr.effects
                if (
                    eff.effect_type == EffectId.MODIFY_ATTRIBUTE
                    and eff.object_list_unit_id == HUSSAR_ID
                    and eff.object_attributes == ATTR_ATTACK
                )
            ]
            self.assertEqual(len(jackal_resets), 4, f"{t_name} brak 4 resetow ataku Szakala (jest {len(jackal_resets)})!")
            self.assertEqual({e.source_player for e in jackal_resets}, ai_players)
            for eff in jackal_resets:
                val = eff.armour_attack_quantity if eff.armour_attack_quantity is not None else (eff.quantity % 65536)
                self.assertEqual(val, BALANCE["raider_atk"])

    def test_escalation_prompt_buffs_bug08(self):
        """04a/04c/04e przełączają rozłącznie Biegi 1-3 (+17s), 04b/04d/04f aplikują buffy, a 04g nakłada twardy limit w 65:30."""
        t_04a = self.t_map["04a_Enable_Escalation_At_20m"]
        t_04b = self.t_map["04b_Global_Horde_Escalation_Every_5m"]
        t_04c = self.t_map["04c_Enable_LateGame_Escalation_At_45m"]
        t_04d = self.t_map["04d_LateGame_Horde_Overdrive_Every_5m"]
        t_04e = self.t_map["04e_Enable_Endgame_Escalation_At_55m"]
        t_04f = self.t_map["04f_Endgame_Horde_Escalation_Every_5m"]
        t_04g = self.t_map["04g_Cap_All_Time_Escalation_At_65m"]

        self.assertEqual(t_04a.conditions[0].timer, 1217)
        self.assertEqual(t_04c.conditions[0].timer, 2118)
        self.assertEqual(t_04e.conditions[0].timer, 3318)
        self.assertEqual(t_04g.conditions[0].timer, 3930)

        self.assertIn(t_04b.trigger_id, {e.trigger_id for e in t_04a.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER})
        self.assertIn(t_04b.trigger_id, {e.trigger_id for e in t_04c.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER})
        self.assertIn(t_04d.trigger_id, {e.trigger_id for e in t_04c.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER})
        self.assertIn(t_04d.trigger_id, {e.trigger_id for e in t_04e.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER})
        self.assertIn(t_04f.trigger_id, {e.trigger_id for e in t_04e.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER})
        self.assertEqual(
            {e.trigger_id for e in t_04g.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER},
            {t_04b.trigger_id, t_04d.trigger_id, t_04f.trigger_id},
        )

        for esc_loop in (t_04b, t_04d, t_04f):
            self.assertEqual((esc_loop.enabled, esc_loop.looping), (0, 1))
            self.assertEqual(esc_loop.conditions[0].timer, 300)
            mod_effects = [e for e in esc_loop.effects if e.effect_type == EffectId.MODIFY_ATTRIBUTE]
            self.assertGreater(len(mod_effects), 0, f"{esc_loop.name} brak efektow modify_attribute!")
            chat_effects = [e for e in esc_loop.effects if e.effect_type in (EffectId.DISPLAY_INSTRUCTIONS, EffectId.SEND_CHAT)]
            self.assertGreater(len(chat_effects), 0, f"{esc_loop.name} brak czatu!")

        for esc_ctrl in (t_04a, t_04c, t_04e, t_04g):
            chat_effects = [e for e in esc_ctrl.effects if e.effect_type in (EffectId.DISPLAY_INSTRUCTIONS, EffectId.SEND_CHAT)]
            self.assertGreater(len(chat_effects), 0, f"{esc_ctrl.name} brak czatu!")

    def test_archmage_aura_automaton_bug05(self):
        """Aura Arcymaga 02a/02d musi tworzyc dwustanowy automat z inverted=1."""
        t_on = self.t_map["02a_Mage_Global_Horde_Shield_On"]
        t_off = self.t_map["02d_Mage_Global_Horde_Shield_Off"]

        self.assertEqual(t_on.enabled, 1)
        self.assertEqual(t_on.looping, 0)
        self.assertEqual(t_off.enabled, 0)
        self.assertEqual(t_off.looping, 0)

        # 02a i 02d maja wycentrowana strefe detekcji (92, 96)..(128, 132) a 02d ma inverted=1
        cond_on = [c for c in t_on.conditions if c.condition_type == ConditionId.OBJECTS_IN_AREA]
        self.assertEqual(len(cond_on), 1)
        self.assertEqual((cond_on[0].area_x1, cond_on[0].area_y1, cond_on[0].area_x2, cond_on[0].area_y2), (92, 96, 128, 132))
        cond_oia = [c for c in t_off.conditions if c.condition_type == ConditionId.OBJECTS_IN_AREA]
        self.assertEqual(len(cond_oia), 1)
        self.assertEqual(cond_oia[0].inverted, 1)
        self.assertEqual((cond_oia[0].area_x1, cond_oia[0].area_y1, cond_oia[0].area_x2, cond_oia[0].area_y2), (92, 96, 128, 132))

        # 02d reaktywuje 02a
        act_effs = [e.trigger_id for e in t_off.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER]
        self.assertIn(t_on.trigger_id, act_effs)

        # Zadna fala nie aktywuje 02a
        for tr in self.triggers:
            if tr.name.startswith("03_W"):
                for e in tr.effects:
                    if e.effect_type == EffectId.ACTIVATE_TRIGGER:
                        self.assertNotEqual(e.trigger_id, t_on.trigger_id, f"{tr.name} aktywuje 02a!")

    def test_trade_wall_geometry_and_cleaning_bug09(self):
        """Q1: Usuniecie wiez P5, mur na y=186 z otworami wypadowymi x=122..123 i 170..171, baszty na y=184."""
        t_q1 = self.t_map["06_Quest1_Build_Trade_Wall_And_Pop"]

        # remove_object wiez P5
        rem_effs = [
            e for e in t_q1.effects
            if e.effect_type == EffectId.REMOVE_OBJECT and e.source_player == PlayerId.FIVE.value
        ]
        self.assertGreater(len(rem_effs), 0, "Q1 nie usuwa wiez P5!")

        # mury i baszty
        wall_y_values = set()
        wall_x_values = set()
        keep_y_values = set()
        keep_x_values = set()
        for eff in t_q1.effects:
            if eff.effect_type == EffectId.CREATE_OBJECT:
                if eff.object_list_unit_id == BuildingInfo.FORTIFIED_WALL.ID:
                    wall_y_values.add(eff.location_y)
                    wall_x_values.add(eff.location_x)
                elif eff.object_list_unit_id == BuildingInfo.KEEP.ID:
                    keep_y_values.add(eff.location_y)
                    keep_x_values.add(eff.location_x)

        self.assertEqual(wall_y_values, {186}, f"Mury Q1 na zlym Y: {wall_y_values}")
        self.assertEqual(keep_y_values, {184}, f"Baszty Q1 na zlym Y: {keep_y_values}")
        self.assertEqual(keep_x_values, {115, 122, 145, 160, 170, 190})
        expected_wall_x = set(range(105, MAP_SIZE)) - {122, 123, 170, 171}
        self.assertEqual(wall_x_values, expected_wall_x)

    def test_camp_deactivations_bug06(self):
        """Zniszczenie kazdego z 10 obozow musi dezaktywowac spawn, leash i 4 detektory oraz zawalic budynki poboczne (kill_object)."""
        camps = [
            ("06_Quest1_Build_Trade_Wall_And_Pop", "Quest1_Caravan", None),
            ("06_Quest2_Sniper_Cliff_Buff", "Quest2_SniperCliff", PlayerId.SIX.value),
            ("06a_Quest3_Siege_Vault_Unlock", "Quest3_SiegeVault", PlayerId.EIGHT.value),
            ("06_Quest4_Stage1_Altar_Broken", "Quest4_BloodAltar", PlayerId.SEVEN.value),
            ("05_Settlement_Destroyed_G1_North", "Settle_G1_North", PlayerId.FIVE.value),
            ("05_Settlement_Destroyed_G1_East", "Settle_G1_East", PlayerId.FIVE.value),
            ("05_Settlement_Destroyed_G2_Snipers", "Settle_G2_Snipers", PlayerId.SIX.value),
            ("05_Settlement_Destroyed_G2_Mages", "Settle_G2_Mages", PlayerId.SEVEN.value),
            ("05_Settlement_Destroyed_G3_North", "Settle_G3_North", PlayerId.EIGHT.value),
            ("05_Settlement_Destroyed_G3_East", "Settle_G3_East", PlayerId.EIGHT.value),
        ]

        for dest_name, camp_tag, kill_owner in camps:
            tr_dest = self.t_map[dest_name]
            deact_ids = {e.trigger_id for e in tr_dest.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER}

            t_spawn = self.t_map[f"Garrison_Spawn_{camp_tag}"]
            t_leash = self.t_map[f"Garrison_Leash_{camp_tag}"]
            self.assertIn(t_spawn.trigger_id, deact_ids)
            self.assertIn(t_leash.trigger_id, deact_ids)

            for p in range(1, 5):
                t_det = self.t_map[f"Garrison_Detect_{camp_tag}_P{p}"]
                self.assertIn(t_det.trigger_id, deact_ids)

            if kill_owner is not None:
                kill_effs = [
                    e for e in tr_dest.effects
                    if e.effect_type == EffectId.KILL_OBJECT and e.source_player == kill_owner
                ]
                self.assertEqual(len(kill_effs), 10, f"{dest_name} powinien miec 10 efektow KILL_OBJECT dla budynkow obozu!")

    def test_settlement_fury_gradation_and_retaliations(self):
        """Gradacja Furii i Nagrod Settlementow Grade 1-3 oraz kierunkowe punkty spawnu odwetow w 05_Settlement_Destroyed_*."""
        grades = {
            "05_Settlement_Destroyed_G1_North": (700, 8, 1, 48, 86, 48, 138, "G1 - Polnocny (usuwa Berserkerow i Petardy)"),
            "05_Settlement_Destroyed_G1_East": (700, 8, 1, 117, 178, 68, 162, "G1 - Wschodni (usuwa Huskarlow i Wielblady)"),
            "05_Settlement_Destroyed_G2_Snipers": (1000, 14, 1, 48, 86, 48, 138, "G2 - Akademia (usuwa Snajperow, Mozdzierze i Saperow)"),
            "05_Settlement_Destroyed_G2_Mages": (1000, 14, 1, 116, 114, 54, 146, "G2 - Klasztor (usuwa Magow i Szakale)"),
            "05_Settlement_Destroyed_G3_North": (1500, 20, 2, 116, 114, 54, 146, "G3 - Cytadela Pln. (usuwa Slonie-Tanki Pln.)"),
            "05_Settlement_Destroyed_G3_East": (1500, 20, 2, 117, 178, 68, 162, "G3 - Cytadela Wsch. (usuwa Slonie Wsch. i Rajdy Handlowe)"),
        }

        for trig_name, (exp_res, exp_hp, exp_atk, exp_sx, exp_sy, exp_tx, exp_ty, exp_label) in grades.items():
            tr = self.t_map[trig_name]
            self.assertEqual(tr.short_description, exp_label)
            self.assertEqual(tr.description, exp_label)
            self.assertEqual(tr.display_on_screen, 1)
            self.assertEqual(tr.display_as_objective, 1)

            res_mods = [
                e.quantity for e in tr.effects
                if e.effect_type == EffectId.MODIFY_RESOURCE and e.tribute_list in (RES_FOOD, RES_GOLD)
            ]
            self.assertEqual(len(res_mods), 8, f"{trig_name} powinien dawac zywnosc i zloto 4 graczom!")
            self.assertTrue(all(val == exp_res for val in res_mods), f"{trig_name} zla nagroda surowcowa: {res_mods}")

            hp_mods = [e.quantity for e in tr.effects if e.effect_type == EffectId.MODIFY_ATTRIBUTE and e.object_attributes == ATTR_HIT_POINTS]
            self.assertGreater(len(hp_mods), 0, f"{trig_name} brak modyfikacji HP!")
            self.assertTrue(all(val == exp_hp for val in hp_mods), f"{trig_name} zly buff HP: {hp_mods}")

            atk_mods = [
                (e.armour_attack_quantity if e.armour_attack_quantity is not None else (e.quantity % 65536))
                for e in tr.effects if e.effect_type == EffectId.MODIFY_ATTRIBUTE and e.object_attributes == ATTR_ATTACK
            ]
            if exp_atk == 0:
                self.assertEqual(len(atk_mods), 0, f"{trig_name} nie powinien zwiekszac ataku dla Grade 1!")
            else:
                self.assertGreater(len(atk_mods), 0, f"{trig_name} brak modyfikacji Atk!")
                self.assertTrue(all(val == exp_atk for val in atk_mods), f"{trig_name} zly buff Atk: {atk_mods}")

            creates = [e for e in tr.effects if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.EIGHT.value]
            self.assertGreater(len(creates), 0, f"{trig_name} brak jednostek odwetu!")
            self.assertEqual((creates[0].location_x + 5, creates[0].location_y + 5), (exp_sx, exp_sy))

            atk_moves = [e for e in tr.effects if e.effect_type == EffectId.ATTACK_MOVE and e.source_player == PlayerId.EIGHT.value]
            self.assertEqual(len(atk_moves), 1)
            self.assertEqual((atk_moves[0].location_x, atk_moves[0].location_y), (exp_tx, exp_ty))

    def test_player_perks_q2_and_q4(self):
        """Perki graczy w Q2 i Q4 obejmuja rozszerzone listy jednostek (w tym UU, strzelcow konnych, Krepost i Donjon)."""
        t_q2 = self.t_map["06_Quest2_Sniper_Cliff_Buff"]
        q2_units = {e.object_list_unit_id for e in t_q2.effects if e.effect_type == EffectId.MODIFY_ATTRIBUTE}
        # Elite Steppe Lancer (1372), Heavy Camel (330), Longbowman, Cataphract, Leitis, Janissary, Arambai, Chakram, Ratha, Savar, Shrivamsha
        self.assertIn(1372, q2_units)
        self.assertIn(330, q2_units)
        self.assertIn(UnitInfo.ELITE_LONGBOWMAN.ID, q2_units)
        self.assertIn(UnitInfo.ELITE_CATAPHRACT.ID, q2_units)
        self.assertIn(UnitInfo.ELITE_LEITIS.ID, q2_units)
        self.assertIn(UnitInfo.ELITE_JANISSARY.ID, q2_units)
        self.assertIn(UnitInfo.ELITE_ARAMBAI.ID, q2_units)
        self.assertIn(UnitInfo.ELITE_CHAKRAM_THROWER.ID, q2_units)
        self.assertIn(UnitInfo.RATHA_RANGED.ID, q2_units)
        self.assertIn(UnitInfo.SAVAR.ID, q2_units)
        self.assertIn(UnitInfo.ELITE_WAR_ELEPHANT.ID, q2_units)
        self.assertIn(UnitInfo.ELITE_SHRIVAMSHA_RIDER.ID, q2_units)
        self.assertIn(UnitInfo.CAMEL_SCOUT.ID, q2_units)
        self.assertIn(UnitInfo.RATHA_MELEE.ID, q2_units)

        # Weryfikacja +12% predkosci dla jednostek konnych z PLAYER_RANGED_UNITS (PLAYER_MOUNTED_RANGED_UNITS)
        q2_speed_units = {
            e.object_list_unit_id for e in t_q2.effects
            if e.effect_type == EffectId.MODIFY_ATTRIBUTE and e.object_attributes == ATTR_MOVEMENT_SPEED
        }
        for mr_id in PLAYER_MOUNTED_RANGED_UNITS:
            self.assertIn(mr_id, q2_speed_units, f"Brak buffa szybkosci w Q2 dla strzelca konnego ID={mr_id}!")

        t_q4 = self.t_map["06_Quest4_Stage2_Ritual_Complete"]
        q4_units = {e.object_list_unit_id for e in t_q4.effects if e.effect_type == EffectId.MODIFY_ATTRIBUTE}
        # Militia (74), Eagle Scout (751), Siege Workshop (49), Krepost (1251), Donjon, Serjeant, Flemish Militia, Teutonic Knight, Huskarl
        self.assertIn(74, q4_units)
        self.assertIn(751, q4_units)
        self.assertIn(49, q4_units)
        self.assertIn(KREPOST_ID, q4_units)
        self.assertIn(BuildingInfo.DONJON.ID, q4_units)
        self.assertIn(UnitInfo.ELITE_SERJEANT.ID, q4_units)
        self.assertIn(UnitInfo.FLEMISH_MILITIA.ID, q4_units)
        self.assertIn(UnitInfo.ELITE_TEUTONIC_KNIGHT.ID, q4_units)
        self.assertIn(UnitInfo.ELITE_HUSKARL.ID, q4_units)

        # Imam HP = 120
        imam_mod = [
            e for e in t_q4.effects
            if e.effect_type == EffectId.MODIFY_ATTRIBUTE and e.object_list_unit_id == IMAM_UNIT_ID and e.object_attributes == ATTR_HIT_POINTS
        ]
        self.assertEqual(len(imam_mod), 1)
        self.assertEqual(imam_mod[0].quantity, 120)
        self.assertEqual(imam_mod[0].operation, Operation.SET.value)

    def test_wave_clocks_variants_and_endless_gates_bug03(self):
        """Sprawdza strukture Zegarow fal 1-14 oraz indywidualnych bramek i wariantow Endless (bez pomijania brakujacych)."""
        wave_defs = get_wave_definitions()
        s_keys = [
            ("G1_North", "g1_north"),
            ("G1_East", "g1_east"),
            ("G2_Snipers", "g2_snipers"),
            ("G2_Mages", "g2_mages"),
            ("G3_North", "g3_north"),
            ("G3_East", "g3_east"),
        ]

        for w_def in wave_defs:
            w_num = w_def.wave_num
            for s_key, attr_name in s_keys:
                comp = getattr(w_def, attr_name)
                has_raiders = (s_key == "G2_Mages" and w_def.raider_count > 0)
                has_trade_raid = (s_key == "G3_East" and w_num in (8, 10, 13, 14))
                should_exist = bool(comp) or has_raiders or has_trade_raid
                clock_name = f"03_W{w_num:02d}_{s_key}_Clock"

                if not should_exist:
                    self.assertNotIn(clock_name, self.t_map)
                    continue

                self.assertIn(clock_name, self.t_map, f"Brak oczekiwanego zegara {clock_name}!")
                tr_c = self.t_map[clock_name]
                self.assertEqual(tr_c.enabled, 1)
                self.assertEqual(tr_c.looping, 0)
                self.assertEqual(len(tr_c.conditions), 1)
                self.assertEqual(tr_c.conditions[0].condition_type, ConditionId.TIMER)
                self.assertEqual(tr_c.conditions[0].timer, w_def.wave_sec)

                for lvl_tag in ["M2", "M1", "0", "P1", "P2"]:
                    v_name = f"03_W{w_num:02d}_{s_key}_Diff_{lvl_tag}"
                    self.assertIn(v_name, self.t_map)
                    tr_v = self.t_map[v_name]
                    self.assertEqual(tr_v.enabled, 0)
                    self.assertEqual(tr_v.looping, 0)
                    self.assertEqual(len(tr_v.conditions), 1)
                    self.assertEqual(tr_v.conditions[0].condition_type, ConditionId.TRIGGER_ACTIVE)
                    self.assertEqual(tr_v.conditions[0].trigger_id, self.t_map[f"State_Diff_Lvl_{lvl_tag}"].trigger_id)

        # Endless Gates i Warianty Endless
        for s_key, _ in s_keys:
            gate_name = f"03_Endless_Gate_{s_key}"
            self.assertIn(gate_name, self.t_map)
            tr_g = self.t_map[gate_name]
            self.assertEqual(tr_g.enabled, 0)
            self.assertEqual(tr_g.looping, 1)
            self.assertEqual(len(tr_g.conditions), 1)
            self.assertEqual(tr_g.conditions[0].condition_type, ConditionId.TIMER)
            self.assertEqual(tr_g.conditions[0].timer, BALANCE["endless_repeat_interval"])

            for lvl_tag in ["M2", "M1", "0", "P1", "P2"]:
                var_name = f"03_Endless_{s_key}_Diff_{lvl_tag}"
                self.assertIn(var_name, self.t_map)
                tr_ev = self.t_map[var_name]
                self.assertEqual(tr_ev.enabled, 0)
                self.assertEqual(tr_ev.looping, 0)
                self.assertEqual(len(tr_ev.conditions), 1)
                self.assertEqual(tr_ev.conditions[0].condition_type, ConditionId.TRIGGER_ACTIVE)
                self.assertEqual(tr_ev.conditions[0].trigger_id, self.t_map[f"State_Diff_Lvl_{lvl_tag}"].trigger_id)

    def test_leash_and_p7_spawn_separation_geometry(self):
        """Weryfikacja, ze punkty spawnu Szakala P7 sa oddalone od smyczy Magow (116, 114) o > 20 kratek."""
        mage_camp_x, mage_camp_y = 116, 114
        leash_outer_radius = 20

        checked_spawns = 0
        for tr in self.triggers:
            if tr.name.startswith("03_W") or tr.name.startswith("03_Endless"):
                for eff in tr.effects:
                    if (
                        eff.effect_type == EffectId.CREATE_OBJECT
                        and eff.source_player == PlayerId.SEVEN.value
                        and eff.object_list_unit_id == HUSSAR_ID
                    ):
                        sx, sy = eff.location_x, eff.location_y
                        chebyshev_dist = max(abs(sx - mage_camp_x), abs(sy - mage_camp_y))
                        self.assertGreater(
                            chebyshev_dist,
                            leash_outer_radius,
                            f"{tr.name} spawnuje Szakala P7 na ({sx}, {sy}), co lezy w obrebie smyczy Magow (d={chebyshev_dist} <= {leash_outer_radius})!",
                        )
                        checked_spawns += 1

        self.assertGreater(checked_spawns, 0, "Brak sprawdzonych spawnów Szakala P7!")

    def test_spawn_grid_11col_and_all_camp_leash_separation(self):
        """Weryfikuje 11-kolumnowa siatke fal, pierscienie garnizonow, brak kolizji z woda, budynkami, smyczami i drzewami."""
        camps_by_player = {
            PlayerId.FIVE.value: [
                ("Settle_G1_North", 76, 72),
                ("Settle_G1_East", 132, 152),
                ("Quest1_Caravan", 154, 190),
            ],
            PlayerId.SIX.value: [
                ("Settle_G2_Snipers", 68, 34),
                ("Quest2_SniperCliff", 28, 32),
            ],
            PlayerId.SEVEN.value: [
                ("Settle_G2_Mages", 148, 72),
                ("Quest4_BloodAltar", 105, 20),
            ],
            PlayerId.EIGHT.value: [
                ("Settle_G3_North", 142, 24),
                ("Settle_G3_East", 176, 56),
                ("Quest3_SiegeVault", 142, 118),
            ],
        }
        ring_inner = 14
        ring_outer = 20

        mm = self.scenario.map_manager
        water_tiles = {
            (x, y)
            for x in range(MAP_SIZE)
            for y in range(MAP_SIZE)
            if mm.get_tile(x, y).terrain_id == TERRAIN_WATER
        }
        self.assertGreater(len(water_tiles), 0, "Brak kafelkow TERRAIN_WATER na mapie!")

        # Rekonstrukcja footprintow wszystkich budynkow i murów na mapie startowej oraz weryfikacja braku wody/kolizji
        bldg_size_map = {
            FEITORIA_ID: 5,
            BuildingInfo.TOWN_CENTER.ID: 4,
            BuildingInfo.MARKET.ID: 4,
            BuildingInfo.WONDER.ID: 4,
            BuildingInfo.CASTLE.ID: 4,
            BuildingInfo.UNIVERSITY.ID: 4,
            KREPOST_ID: 4,
            BuildingInfo.BARRACKS.ID: 3,
            BuildingInfo.STABLE.ID: 3,
            BuildingInfo.ARCHERY_RANGE.ID: 3,
            BuildingInfo.SIEGE_WORKSHOP.ID: 3,
            BuildingInfo.MONASTERY.ID: 3,
            BuildingInfo.BLACKSMITH.ID: 3,
            BuildingInfo.HOUSE.ID: 2,
            BuildingInfo.GUARD_TOWER.ID: 2,
            BuildingInfo.KEEP.ID: 2,
            BuildingInfo.BOMBARD_TOWER.ID: 2,
            BuildingInfo.OUTPOST.ID: 1,
            BuildingInfo.FORTIFIED_WALL.ID: 1,
            FORTIFIED_PALISADE_ID: 1,
            ROCK_CLIFF_ID: 1,
        }
        gate_ids = {PALISADE_GATE_NW_SE_ID, PALISADE_GATE_SW_NE_ID}

        building_tiles: set[tuple[int, int]] = set()
        for p_idx in range(9):
            for u in self.scenario.unit_manager.units[p_idx]:
                u_tiles: list[tuple[int, int]] = []
                if u.unit_const in bldg_size_map:
                    sz = bldg_size_map[u.unit_const]
                    half = sz // 2
                    cx, cy = int(u.x), int(u.y)
                    if sz % 2 == 0:
                        u_tiles = [(x, y) for x in range(cx - half, cx + half) for y in range(cy - half, cy + half)]
                    else:
                        u_tiles = [(x, y) for x in range(cx - half, cx + half + 1) for y in range(cy - half, cy + half + 1)]
                elif u.unit_const in gate_ids:
                    cx, cy = int(u.x), int(u.y)
                    if u.x % 1 == 0.0:
                        u_tiles = [(x, cy) for x in range(cx - 2, cx + 2)]
                    else:
                        u_tiles = [(cx, y) for y in range(cy - 2, cy + 2)]

                for tx, ty in u_tiles:
                    self.assertNotIn(
                        (tx, ty),
                        water_tiles,
                        f"Budynek unit_const={u.unit_const} gracza P{p_idx} na ({u.x}, {u.y}) stoi na wodzie ({tx}, {ty})!",
                    )
                    self.assertNotIn(
                        (tx, ty),
                        building_tiles,
                        f"Budynek unit_const={u.unit_const} gracza P{p_idx} na ({u.x}, {u.y}) koliduje z innym budynkiem na ({tx}, {ty})!",
                    )
                    building_tiles.add((tx, ty))

        # Zbierz wspolrzedne drzew na mapie (poza drzewami wycinanymi przez Saperow w Fali 9 i 12)
        breach_n_tr = self.t_map["03_W09_Forest_Breach_North_Execute"]
        breach_e_tr = self.t_map["03_W12_Forest_Breach_East_Execute"]
        breach_n_units_tr = self.t_map["03_W09_Forest_Breach_North_Execute_Diff_0"]
        breach_e_units_tr = self.t_map["03_W12_Forest_Breach_East_Execute_Diff_0"]
        endless_breach_tr = self.t_map["03_Endless_Forest_Breach_Assault"]
        expected_breach_units = {
            "03_W09_Forest_Breach_North_Execute_Diff_0": {
                SIEGE_ONAGER_ID, UnitInfo.HALBERDIER.ID, UnitInfo.ELITE_JANISSARY.ID,
            },
            "03_W12_Forest_Breach_East_Execute_Diff_0": {
                SIEGE_ONAGER_ID, UnitInfo.HALBERDIER.ID, UnitInfo.ARBALESTER.ID,
            },
            "03_Endless_Forest_Breach_Assault": {
                SIEGE_ONAGER_ID, UnitInfo.HALBERDIER.ID, UnitInfo.ELITE_JANISSARY.ID, UnitInfo.ARBALESTER.ID,
            },
        }
        for b_tr in (breach_n_units_tr, breach_e_units_tr, endless_breach_tr):
            b_units = {
                e.object_list_unit_id
                for e in b_tr.effects
                if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id not in (FLARE_UNIT_ID, TEMP_MAP_REVEAL_ID)
            }
            self.assertEqual(
                b_units,
                expected_breach_units[b_tr.name],
                f"{b_tr.name} ma nieprawidlowy zestaw jednostek P6: {b_units}!",
            )

        n_removed_ids = {
            eff.selected_object_ids[0]
            for eff in breach_n_tr.effects
            if eff.effect_type == EffectId.REMOVE_OBJECT and eff.selected_object_ids
        }
        e_removed_ids = {
            eff.selected_object_ids[0]
            for eff in breach_e_tr.effects
            if eff.effect_type == EffectId.REMOVE_OBJECT and eff.selected_object_ids
        }
        self.assertEqual(len(n_removed_ids), 66, f"Przesieka polnocna 6x11 powinna wycinac 66 drzew, wycina {len(n_removed_ids)}!")
        self.assertEqual(len(e_removed_ids), 66, f"Przesieka wschodnia 11x6 powinna wycinac 66 drzew, wycina {len(e_removed_ids)}!")

        permanent_tree_tiles = set()
        for u in self.scenario.unit_manager.units[PlayerId.GAIA.value]:
            if u.unit_const in (TREE_OAK_ID, TREE_PINE_ID) and u.reference_id not in (n_removed_ids | e_removed_ids):
                permanent_tree_tiles.add((int(u.x), int(u.y)))

        # Weryfikacja, ze ZADEN create_object w calym scenariuszu nie laduje na wodzie, a jednostki ladowe nie laduja na budynkach/drzewach
        q1_build_bldg_ids = {
            BuildingInfo.FORTIFIED_WALL.ID,
            BuildingInfo.KEEP.ID,
            BuildingInfo.MARKET.ID,
            BuildingInfo.MONASTERY.ID,
        }
        for tr in self.triggers:
            for eff in tr.effects:
                if eff.effect_type == EffectId.CREATE_OBJECT:
                    ux, uy = eff.location_x, eff.location_y
                    self.assertNotIn(
                        (ux, uy),
                        water_tiles,
                        f"{tr.name} tworzy obiekt unit={eff.object_list_unit_id} na wodzie ({ux}, {uy})!",
                    )
                    if (
                        eff.object_list_unit_id not in q1_build_bldg_ids
                        and eff.object_list_unit_id not in (FLARE_UNIT_ID, TEMP_MAP_REVEAL_ID, MAP_REVEALER_ID)
                        and not (
                            tr.name == "06_Quest4_Stage1_Altar_Broken"
                            and eff.object_list_unit_id == RELIC_ID
                        )
                    ):
                        self.assertNotIn(
                            (ux, uy),
                            building_tiles,
                            f"{tr.name} spawnuje jednostke unit={eff.object_list_unit_id} na budynku ({ux}, {uy})!",
                        )
                        self.assertNotIn(
                            (ux, uy),
                            permanent_tree_tiles,
                            f"{tr.name} spawnuje jednostke unit={eff.object_list_unit_id} na drzewie ({ux}, {uy})!",
                        )

        # Weryfikacja celu Trade_Line_Attack -> (96, 194) oraz nowego spawnu G3_East -> (156, 152)
        g3_east_diff_triggers = [t for t in self.triggers if "G3_East_Diff_" in t.name]
        self.assertGreater(len(g3_east_diff_triggers), 0)
        trade_raid_triggers = [
            t for t in g3_east_diff_triggers
            if any(tag in t.name for tag in ("03_W08_", "03_W10_", "03_W13_", "03_W14_", "03_Endless_"))
        ]
        self.assertEqual(len(trade_raid_triggers), 25)
        for g3_tr in g3_east_diff_triggers:
            first_cr = next(e for e in g3_tr.effects if e.effect_type == EffectId.CREATE_OBJECT)
            self.assertEqual((first_cr.location_x + 5, first_cr.location_y + 5), (156, 152))
            am_effs = [e for e in g3_tr.effects if e.effect_type == EffectId.ATTACK_MOVE]
            if g3_tr in trade_raid_triggers:
                self.assertEqual(len(am_effs), 2)
                self.assertEqual((am_effs[0].location_x, am_effs[0].location_y), (68, 162))
                self.assertEqual((am_effs[1].location_x, am_effs[1].location_y), (96, 194))
            else:
                self.assertEqual(len(am_effs), 1)
                self.assertEqual((am_effs[0].location_x, am_effs[0].location_y), (68, 162))

        max_group_size = 0
        total_spawn_groups = 0

        for tr in self.triggers:
            current_creates = []
            for eff in tr.effects:
                if eff.effect_type == EffectId.CREATE_OBJECT and eff.source_player in camps_by_player:
                    current_creates.append(eff)
                elif eff.effect_type in (EffectId.ATTACK_MOVE, EffectId.TASK_OBJECT) and current_creates:
                    total_spawn_groups += 1
                    group_len = len(current_creates)
                    max_group_size = max(max_group_size, group_len)
                    self.assertLessEqual(group_len, 121, f"{tr.name} spawnuje {group_len} > 121 jednostek!")

                    if tr.name.startswith("Garrison_Spawn_") or tr.name.startswith("06c_Relief_"):
                        camp_key = tr.name.replace("Garrison_Spawn_", "").replace("06c_Relief_", "").replace("_Spawn", "")
                        own_camp = next(
                            (c for c in camps_by_player[current_creates[0].source_player] if c[0] == camp_key),
                            None,
                        )
                        self.assertIsNotNone(own_camp, f"Brak obozu {camp_key} u gracza P{current_creates[0].source_player}!")
                        _, cx, cy = own_camp
                        self.assertEqual(eff.area_x1, max(0, cx - 13))
                        self.assertEqual(eff.area_y1, max(0, cy - 13))
                        self.assertEqual(eff.area_x2, min(199, cx + 13))
                        self.assertEqual(eff.area_y2, min(199, cy + 13))

                        seen_coords = set()
                        for cr_eff in current_creates:
                            ux, uy = cr_eff.location_x, cr_eff.location_y
                            self.assertNotIn((ux, uy), seen_coords, f"{tr.name} duplikuje wspolrzedne ({ux}, {uy})!")
                            seen_coords.add((ux, uy))
                            for c_name, ocx, ocy in camps_by_player[cr_eff.source_player]:
                                dist = max(abs(ux - ocx), abs(uy - ocy))
                                if c_name == camp_key:
                                    self.assertLess(
                                        dist,
                                        ring_inner,
                                        f"{tr.name} spawnuje garnizon w obrebie smyczy ({ux}, {uy}), d={dist}!",
                                    )
                                else:
                                    self.assertGreater(
                                        dist,
                                        ring_outer,
                                        f"{tr.name} spawnuje jednostke w smyczy innego obozu {c_name} ({ux}, {uy}), d={dist}!",
                                    )
                    elif tr.name.startswith("06g_Courier_"):
                        self.assertEqual(group_len, 1)
                        cr_eff = current_creates[0]
                        self.assertEqual(cr_eff.object_list_unit_id, COURIER_UNIT_ID)
                        sx, sy = cr_eff.location_x, cr_eff.location_y
                        self.assertEqual(eff.area_x1, max(0, sx - 2))
                        self.assertEqual(eff.area_y1, max(0, sy - 2))
                        self.assertEqual(eff.area_x2, min(199, sx + 2))
                        self.assertEqual(eff.area_y2, min(199, sy + 2))
                        for camp_name, cx, cy in camps_by_player[cr_eff.source_player]:
                            dist = max(abs(sx - cx), abs(sy - cy))
                            self.assertGreater(
                                dist,
                                ring_outer,
                                f"{tr.name} spawnuje Kuriera na ({sx}, {sy}) w zasiegu smyczy {camp_name} ({cx}, {cy}), d={dist}!",
                            )
                    else:
                        # Srodek spawnu wyznaczony z pierwszej jednostki (idx=0 -> dx=-5, dy=-5) i zgodny z obszarem rozkazu +-8
                        spawn_x = current_creates[0].location_x + 5
                        spawn_y = current_creates[0].location_y + 5
                        self.assertEqual(eff.area_x1, max(0, spawn_x - 8))
                        self.assertEqual(eff.area_y1, max(0, spawn_y - 8))
                        self.assertEqual(eff.area_x2, min(199, spawn_x + 8))
                        self.assertEqual(eff.area_y2, min(199, spawn_y + 8))

                        for idx, cr_eff in enumerate(current_creates):
                            dx = cr_eff.location_x - spawn_x
                            dy = cr_eff.location_y - spawn_y
                            self.assertEqual(dx, (idx % 11) - 5, f"{tr.name} zla kolumna dx dla idx={idx}")
                            self.assertEqual(dy, (idx // 11) - 5, f"{tr.name} zly wiersz dy dla idx={idx}")
                            self.assertGreaterEqual(dx, -5)
                            self.assertLessEqual(dx, 5)
                            self.assertGreaterEqual(dy, -5)
                            self.assertLessEqual(dy, 5)

                            ux, uy = cr_eff.location_x, cr_eff.location_y
                            for camp_name, cx, cy in camps_by_player[cr_eff.source_player]:
                                if tr.name == "06_Quest4_Stage1_Altar_Broken" and camp_name == "Quest4_BloodAltar":
                                    continue
                                dist = max(abs(ux - cx), abs(uy - cy))
                                self.assertGreater(
                                    dist,
                                    ring_outer,
                                    f"{tr.name} spawnuje jednostke na ({ux}, {uy}) w zasiegu smyczy {camp_name} ({cx}, {cy}), d={dist} <= {ring_outer}!",
                                )
                    current_creates = []

        self.assertGreater(total_spawn_groups, 0)
        self.assertEqual(max_group_size, 93, f"Najwieksza grupa spawnu (W14 G3_North P2) powinna liczyc 93 jednostki, a liczy {max_group_size}!")

    def test_ai_techs_completeness_and_specialized_unit_caps(self):
        """Weryfikuje pelen zestaw technologii w 01d, 01e, 01f oraz pulapy enforce_specialized_unit_caps."""
        ai_players = {PlayerId.FIVE.value, PlayerId.SIX.value, PlayerId.SEVEN.value, PlayerId.EIGHT.value}
        expected_techs = {
            "01d_AI_Techs_Feudal_8m30s": {
                TECH_FORGING, TECH_SCALE_MAIL, TECH_SCALE_BARDING, TECH_FLETCHING, TECH_BLOODLINES,
            },
            "01e_AI_Techs_Castle_18m": {
                TECH_IRON_CASTING, TECH_CHAIN_MAIL, TECH_SQUIRES, TECH_CHAIN_BARDING,
                TECH_BODKIN_ARROW, TECH_BALLISTICS, TECH_HUSBANDRY, TECH_FAITH,
            },
            "01f_AI_Techs_Imperial_34m30s": {
                TECH_BLAST_FURNACE, TECH_PLATE_MAIL, TECH_PLATE_BARDING,
                TECH_BRACER, TECH_CHEMISTRY, TECH_SIEGE_ENGINEERS,
            },
        }

        for t_name, tech_set in expected_techs.items():
            tr = self.t_map[t_name]
            for ai_p in ai_players:
                researched = {
                    e.technology
                    for e in tr.effects
                    if e.effect_type == EffectId.RESEARCH_TECHNOLOGY and e.source_player == ai_p
                }
                self.assertEqual(researched, tech_set, f"{t_name} niekompletne technologie dla gracza P{ai_p}: {researched}")

            # Sprawdz, ze wszystkie efekty MODIFY_ATTRIBUTE wystepuja PO efektach RESEARCH_TECHNOLOGY
            last_tech_idx = max(i for i, e in enumerate(tr.effects) if e.effect_type == EffectId.RESEARCH_TECHNOLOGY)
            first_mod_idx = min(i for i, e in enumerate(tr.effects) if e.effect_type == EffectId.MODIFY_ATTRIBUTE)
            self.assertGreater(first_mod_idx, last_tech_idx, f"{t_name}: modyfikacje atrybutow musza byc po technologiach!")

            # Sprawdz pulapy statystyk (enforce_specialized_unit_caps) dla wszystkich 4 graczy AI
            for ai_p in ai_players:
                p_mods = [
                    e for e in tr.effects
                    if e.effect_type == EffectId.MODIFY_ATTRIBUTE and e.source_player == ai_p and e.operation == Operation.SET.value
                ]

                def get_set_val(
                    unit_id: int,
                    attr_id: int,
                    armor_class: int | None = None,
                    mods=p_mods,
                    trig_label=t_name,
                    player_id=ai_p,
                ):
                    matches = [
                        e for e in mods
                        if e.object_list_unit_id == unit_id
                        and e.object_attributes == attr_id
                        and (armor_class is None or e.armour_attack_class == armor_class)
                    ]
                    self.assertEqual(
                        len(matches),
                        1,
                        f"{trig_label} P{player_id} brak SET dla unit={unit_id}, attr={attr_id}, class={armor_class}",
                    )
                    eff = matches[0]
                    if armor_class is not None:
                        return eff.armour_attack_quantity if eff.armour_attack_quantity is not None else (eff.quantity % 65536)
                    return eff.quantity

                # Zelazny Slon: atak 3, pancerz 10/12, predkosc 0.72
                self.assertEqual(get_set_val(ELITE_BATTLE_ELEPHANT_ID, ATTR_ATTACK, 4), BALANCE["tank_unit_atk"])
                self.assertEqual(get_set_val(ELITE_BATTLE_ELEPHANT_ID, ATTR_ARMOR, 4), BALANCE["tank_melee_armor"])
                self.assertEqual(get_set_val(ELITE_BATTLE_ELEPHANT_ID, ATTR_ARMOR, 3), BALANCE["tank_pierce_armor"])
                self.assertAlmostEqual(get_set_val(ELITE_BATTLE_ELEPHANT_ID, ATTR_MOVEMENT_SPEED), BALANCE["tank_speed"], places=2)

                # Szakal: atak 2, predkosc 1.62, pancerz 0/6
                self.assertEqual(get_set_val(HUSSAR_ID, ATTR_ATTACK, 4), BALANCE["raider_atk"])
                self.assertAlmostEqual(get_set_val(HUSSAR_ID, ATTR_MOVEMENT_SPEED), BALANCE["raider_speed"], places=2)
                self.assertEqual(get_set_val(HUSSAR_ID, ATTR_ARMOR, 3), BALANCE["raider_pierce_armor"])
                self.assertEqual(get_set_val(HUSSAR_ID, ATTR_ARMOR, 4), 0)

                # Berserker: pancerz strzelecki 0, predkosc 1.40
                self.assertEqual(get_set_val(ELITE_BERSERK_ID, ATTR_ARMOR, 3), 0)
                self.assertAlmostEqual(get_set_val(ELITE_BERSERK_ID, ATTR_MOVEMENT_SPEED), BALANCE["berserk_speed"], places=2)

                # Kamikaze (Petard + Flaming Camel): pancerz strzelecki 0, predkosc 1.50
                for kam_id in (PETARD_ID, FLAMING_CAMEL_ID):
                    self.assertEqual(get_set_val(kam_id, ATTR_ARMOR, 3), 0)
                    self.assertAlmostEqual(get_set_val(kam_id, ATTR_MOVEMENT_SPEED), BALANCE["kamikaze_speed"], places=2)

                # Mozdzierz Oblezniczy: zasieg 21, predkosc 0.58
                self.assertEqual(get_set_val(SIEGE_ONAGER_ID, ATTR_MAXIMUM_RANGE), BALANCE["mortar_range"])
                self.assertAlmostEqual(get_set_val(SIEGE_ONAGER_ID, ATTR_MOVEMENT_SPEED), BALANCE["mortar_speed"], places=2)

                # Snajper Imperialny: zasieg 19 oraz Arcymag Tarczy: predkosc 0.78
                self.assertEqual(get_set_val(UnitInfo.ELITE_JANISSARY.ID, ATTR_MAXIMUM_RANGE), BALANCE["sniper_range"])
                self.assertAlmostEqual(get_set_val(IMAM_UNIT_ID, ATTR_MOVEMENT_SPEED), BALANCE["mage_speed"], places=2)

        # Korekta -20 HP dla HUSSAR_ID oraz ELITE_BATTLE_ELEPHANT_ID w 01d po zbadaniu Bloodlines
        tr_01d = self.t_map["01d_AI_Techs_Feudal_8m30s"]
        for cav_id in (HUSSAR_ID, ELITE_BATTLE_ELEPHANT_ID):
            cav_hp_subs = [
                e for e in tr_01d.effects
                if (
                    e.effect_type == EffectId.MODIFY_ATTRIBUTE
                    and e.object_list_unit_id == cav_id
                    and e.object_attributes == ATTR_HIT_POINTS
                    and e.operation == Operation.SUBTRACT.value
                )
            ]
            self.assertEqual(len(cav_hp_subs), 4, f"Brak 4 odjec 20 HP dla unit_id={cav_id} w 01d!")
            self.assertEqual({e.source_player for e in cav_hp_subs}, ai_players)
            for e in cav_hp_subs:
                self.assertEqual(e.quantity, 20)

    def test_endless_jackal_dual_flank_raids(self):
        """Weryfikuje podzial Szakali w 03_Endless_G2_Mages_Diff_* na dwie flanki do stref eko oraz wykluczenie P7 z 02e na polnocy/wschodzie."""
        w14_raiders = get_wave_definitions()[-1].raider_count
        diff_tags = {-2: "M2", -1: "M1", 0: "0", 1: "P1", 2: "P2"}

        for lvl, tag in diff_tags.items():
            tr = self.t_map[f"03_Endless_G2_Mages_Diff_{tag}"]
            expected_total = sum(cnt for _, cnt in scale_comp_for_level([(HUSSAR_ID, w14_raiders)], lvl))
            expected_north = (expected_total + 1) // 2
            expected_east = expected_total // 2

            hussar_spawns = [
                e for e in tr.effects
                if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == HUSSAR_ID
            ]
            self.assertEqual(len(hussar_spawns), expected_total)

            north_spawns = [e for e in hussar_spawns if 44 <= e.location_x <= 60 and 78 <= e.location_y <= 94]
            east_spawns = [e for e in hussar_spawns if 108 <= e.location_x <= 124 and 154 <= e.location_y <= 170]
            self.assertEqual(len(north_spawns), expected_north)
            self.assertEqual(len(east_spawns), expected_east)

            move_effs = [
                e for e in tr.effects
                if e.effect_type == EffectId.TASK_OBJECT
                and e.source_player == PlayerId.SEVEN.value
                and e.action_type == ActionType.MOVE.value
            ]
            self.assertEqual(len(move_effs), 2)
            self.assertEqual((move_effs[0].location_x, move_effs[0].location_y), (32, 118))
            self.assertEqual((move_effs[1].location_x, move_effs[1].location_y), (76, 172))

        # Weryfikacja, ze 02e_Push_Gate_Units_Deep_Into_Base NIE wydaje rozkazow P7 przy Bramie Polnocnej ani Wschodniej
        tr_02e = self.t_map["02e_Push_Gate_Units_Deep_Into_Base"]
        p7_push_effs = [
            e for e in tr_02e.effects
            if e.effect_type == EffectId.ATTACK_MOVE and e.source_player == PlayerId.SEVEN.value
        ]
        # P7 ma rozkaz 02e wylacznie w Bramie Centralnej (96..108, 106..122 -> 54, 146)
        self.assertEqual(len(p7_push_effs), 1)
        self.assertEqual(
            (p7_push_effs[0].area_x1, p7_push_effs[0].area_y1, p7_push_effs[0].area_x2, p7_push_effs[0].area_y2),
            (96, 106, 108, 122),
        )

    def test_lobby_ai_players_and_locked_civilizations(self):
        """Gracze P1-P4 musza byc ludzmi (odblokowane civ), a P5-P8 AI z zablokowanymi cywilizacjami."""
        pm = self.scenario.player_manager
        self.assertEqual(pm.active_players, 8)

        for h_p in [PlayerId.ONE, PlayerId.TWO, PlayerId.THREE, PlayerId.FOUR]:
            p = pm.players[h_p]
            self.assertTrue(bool(p.human), f"Gracz {h_p.name} powinien miec human=True!")
            self.assertFalse(bool(p.lock_civ), f"Gracz {h_p.name} powinien miec lock_civ=False!")
            self.assertTrue(bool(p.allied_victory))

        expected_ai_civs = {
            PlayerId.FIVE: Civilization.VIKINGS,
            PlayerId.SIX: Civilization.TURKS,
            PlayerId.SEVEN: Civilization.SARACENS,
            PlayerId.EIGHT: Civilization.PERSIANS,
        }
        for ai_p, exp_civ in expected_ai_civs.items():
            p = pm.players[ai_p]
            self.assertFalse(bool(p.human), f"Gracz AI {ai_p.name} powinien miec human=False!")
            self.assertTrue(bool(p.lock_civ), f"Gracz AI {ai_p.name} powinien miec lock_civ=True!")
            self.assertEqual(p.civilization, exp_civ, f"Gracz AI {ai_p.name} ma zla cywilizacje: {p.civilization}")
            self.assertEqual(p.architecture_set, exp_civ)
            self.assertTrue(bool(p.allied_victory))

    def test_starting_houses_per_player_and_distance(self):
        """P1, P3, P4 startuja z 2 domkami, a P2 z 6 domkami (na polnoc od TC, ~5 kratek od krawedzi TC)."""
        um = self.scenario.unit_manager
        expected_counts = {
            PlayerId.ONE: BALANCE["human_start_houses"],
            PlayerId.TWO: BALANCE["p2_start_houses"],
            PlayerId.THREE: BALANCE["human_start_houses"],
            PlayerId.FOUR: BALANCE["human_start_houses"],
        }
        tc_coords = {
            PlayerId.ONE: (76.0, 124.0),
            PlayerId.TWO: (32.0, 164.0),
            PlayerId.THREE: (32.0, 122.0),
            PlayerId.FOUR: (76.0, 168.0),
        }

        for h_p, exp_cnt in expected_counts.items():
            p_units = um.units[h_p.value]
            houses = [u for u in p_units if u.unit_const == BuildingInfo.HOUSE.ID]
            self.assertEqual(len(houses), exp_cnt, f"Gracz {h_p.name} ma {len(houses)} domkow zamiast {exp_cnt}!")
            tc_x, tc_y = tc_coords[h_p]
            for h in houses:
                # Domki znajduja sie na polnoc od TC (dy = -7 lub -10, czyli ~5-8 kafelkow od krawedzi TC)
                self.assertLess(h.y, tc_y - 4.0, f"Domek gracza {h_p.name} na ({h.x}, {h.y}) jest za blisko TC!")
                self.assertGreaterEqual(h.y, tc_y - 11.0)
                self.assertLessEqual(abs(h.x - tc_x), 4.0)

    def test_crash_safe_wave_countdown_timer(self):
        """Weryfikuje bezpieczny Zegar Fali w Objectives (brak DISPLAY_TIMER, timer=999999 na UI, 204 kroki co 30s do 102:00)."""
        for tr in self.triggers:
            for eff in tr.effects:
                self.assertNotEqual(
                    eff.effect_type,
                    EffectId.DISPLAY_TIMER,
                    f"Trigger {tr.name} uzywa niebezpiecznego efektu DISPLAY_TIMER!",
                )

        ui_triggers = [t for t in self.triggers if t.name.startswith("00_Wave_Timer_UI_")]
        tick_triggers = [t for t in self.triggers if t.name.startswith("00_Wave_Timer_Tick_")]
        self.assertEqual(len(ui_triggers), 205)
        self.assertEqual(len(tick_triggers), 204)

        for idx, t_ui in enumerate(ui_triggers):
            self.assertEqual(t_ui.enabled, 1 if idx == 0 else 0)
            self.assertEqual(t_ui.looping, 0)
            self.assertEqual(t_ui.display_on_screen, 1)
            self.assertEqual(t_ui.description_order, 110)
            self.assertEqual(t_ui.header, 1)
            self.assertEqual(len(t_ui.conditions), 1)
            self.assertEqual(t_ui.conditions[0].condition_type, ConditionId.TIMER)
            self.assertEqual(t_ui.conditions[0].timer, 999999)

        for idx, t_tick in enumerate(tick_triggers, start=1):
            self.assertEqual(t_tick.enabled, 1)
            self.assertEqual(t_tick.looping, 0)
            self.assertEqual(len(t_tick.conditions), 1)
            self.assertEqual(t_tick.conditions[0].condition_type, ConditionId.TIMER)
            self.assertEqual(t_tick.conditions[0].timer, idx * 30)

            deact_ids = [e.trigger_id for e in t_tick.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER]
            act_ids = [e.trigger_id for e in t_tick.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER]
            self.assertEqual(deact_ids, [ui_triggers[idx - 1].trigger_id])
            self.assertEqual(act_ids, [ui_triggers[idx].trigger_id])

    def test_v67_camp_detectors_leash_beacon_and_spawn_clearing(self):
        """Weryfikuje zmiany Red Teaming v6.7: detect_radius (14 dla Q1, 20 dla 9 obozow), smycz 2s, flare 20s, czyszczenie polan spawnu, Signature Waves i Q2."""
        camps = [
            ("Quest1_Caravan", 154, 190, 14),
            ("Quest2_SniperCliff", 28, 32, 20),
            ("Quest3_SiegeVault", 142, 118, 20),
            ("Quest4_BloodAltar", 105, 20, 20),
            ("Settle_G1_North", 76, 72, 20),
            ("Settle_G1_East", 132, 152, 20),
            ("Settle_G2_Snipers", 68, 34, 20),
            ("Settle_G2_Mages", 148, 72, 20),
            ("Settle_G3_North", 142, 24, 20),
            ("Settle_G3_East", 176, 56, 20),
        ]
        for camp_tag, cx, cy, exp_r in camps:
            t_leash = self.t_map[f"Garrison_Leash_{camp_tag}"]
            self.assertEqual(len(t_leash.conditions), 1)
            self.assertEqual(t_leash.conditions[0].condition_type, ConditionId.TIMER)
            self.assertEqual(t_leash.conditions[0].timer, 2)

            exp_y2 = min(MAP_SIZE - 1, cy + exp_r, 191) if camp_tag == "Quest1_Caravan" else min(MAP_SIZE - 1, cy + exp_r)
            exp_box = (max(0, cx - exp_r), max(0, cy - exp_r), min(MAP_SIZE - 1, cx + exp_r), exp_y2)
            for p in range(1, 5):
                t_det = self.t_map[f"Garrison_Detect_{camp_tag}_P{p}"]
                self.assertEqual(len(t_det.conditions), 1)
                cond = t_det.conditions[0]
                self.assertEqual(cond.condition_type, ConditionId.OBJECTS_IN_AREA)
                self.assertEqual(cond.object_type, ObjectType.MILITARY.value)
                self.assertEqual(cond.quantity, 1)
                self.assertEqual((cond.area_x1, cond.area_y1, cond.area_x2, cond.area_y2), exp_box)

        t_beacon = self.t_map["02c_Mage_Visual_Flare_Beacon_8s"]
        timer_conds = [c for c in t_beacon.conditions if c.condition_type == ConditionId.TIMER]
        self.assertEqual(len(timer_conds), 1)
        self.assertEqual(timer_conds[0].timer, 20)

        # Weryfikacja czyszczenia polan spawnu przed budynkami graczy P1-P4 oraz ochrony murow/baszt Q1 (y=183..186)
        human_ids = {PlayerId.ONE.value, PlayerId.TWO.value, PlayerId.THREE.value, PlayerId.FOUR.value}
        expected_spawn_clearings = [
            ("03_W07_G3_North_Diff_0", 106, 72, 182),
            ("03_W08_G1_East_Diff_0", 117, 178, 182),
            ("03_W08_G3_East_Diff_0", 162, 180, 182),
            ("03_W09_Forest_Breach_North_Execute_Diff_0", 78, 94, 199),
            ("03_W12_Forest_Breach_East_Execute_Diff_0", 115, 140, 199),
        ]
        for trig_name, sx, sy, max_y2 in expected_spawn_clearings:
            tr = self.t_map[trig_name]
            exp_rect = (max(0, sx - 6), max(0, sy - 6), min(MAP_SIZE - 1, sx + 6), min(MAP_SIZE - 1, sy + 6, max_y2))
            kill_bldgs = [
                e for e in tr.effects
                if e.effect_type == EffectId.KILL_OBJECT
                and e.object_type == ObjectType.BUILDING.value
                and (e.area_x1, e.area_y1, e.area_x2, e.area_y2) == exp_rect
            ]
            self.assertEqual({e.source_player for e in kill_bldgs}, human_ids, f"{trig_name} brak kill_object dla P1-P4 na {exp_rect}!")
            first_kill_idx = min(
                i for i, e in enumerate(tr.effects)
                if e.effect_type == EffectId.KILL_OBJECT and e.object_type == ObjectType.BUILDING.value
            )
            first_create_idx = min(i for i, e in enumerate(tr.effects) if e.effect_type == EffectId.CREATE_OBJECT)
            self.assertLess(first_kill_idx, first_create_idx)

        # Upewnij sie, ze zaden KILL_OBJECT ze spawnow nie nachodzi na mury/baszty Q1 na y=183..186
        for tr in self.triggers:
            if tr.name.startswith("03_W") or tr.name.startswith("03_Endless") or tr.name.startswith("05_Settlement_Destroyed_"):
                for e in tr.effects:
                    if e.effect_type == EffectId.KILL_OBJECT and e.source_player in human_ids and e.area_x2 >= 105:
                        self.assertLessEqual(
                            e.area_y2, 182,
                            f"{tr.name} ma KILL_OBJECT na P{e.source_player} siegajacy y2={e.area_y2} > 182 (kolizja z Q1 Keep/Wall)!",
                        )

        # Signature Waves 7, 10, 11, 13 oraz uzupelnione PLAYER_MOUNTED_RANGED_UNITS
        for u_id in (UnitInfo.WAR_WAGON.ID, UnitInfo.ELITE_WAR_WAGON.ID, UnitInfo.GENITOUR.ID, UnitInfo.ELITE_GENITOUR.ID):
            self.assertIn(u_id, PLAYER_MOUNTED_RANGED_UNITS)

        wave_map = {w.wave_num: w for w in get_wave_definitions()}
        self.assertEqual(wave_map[7].wave_title, "Fala 7/14 (40:30 - Wczesny Imperial: PANCERNA SZARZA!)")
        self.assertEqual(dict(wave_map[7].g2_mages)[UnitInfo.CAVALIER.ID], 18)
        self.assertEqual(dict(wave_map[7].g3_north)[UnitInfo.CAVALIER.ID], 16)
        self.assertEqual(dict(wave_map[7].g3_north)[UnitInfo.SIEGE_RAM.ID], 2)

        self.assertEqual(wave_map[10].wave_title, "Fala 10/14 (61:00 - NOC SZAKALI + ATAK NA TRADE LINE!)")
        self.assertEqual(wave_map[10].raider_count, 22)

        self.assertEqual(wave_map[11].wave_title, "Fala 11/14 (68:30 - NAWALNICA ARTYLERII I SNAJPEROW!)")
        self.assertEqual(dict(wave_map[11].g2_snipers)[UnitInfo.ELITE_JANISSARY.ID], 8)
        self.assertEqual(dict(wave_map[11].g2_snipers)[SIEGE_ONAGER_ID], 4)
        self.assertEqual(dict(wave_map[11].g3_east)[SIEGE_ONAGER_ID], 4)

        self.assertEqual(wave_map[13].wave_title, "Fala 13/14 (84:00 - STRAZ PRZEDNIA TYTANOW + ATAK NA TRADE LINE!)")
        self.assertEqual(dict(wave_map[13].g2_mages)[IMAM_UNIT_ID], 3)
        self.assertEqual(dict(wave_map[13].g3_north)[ELITE_BATTLE_ELEPHANT_ID], 6)
        self.assertEqual(dict(wave_map[13].g3_east)[ELITE_BATTLE_ELEPHANT_ID], 6)

    def test_v70_final_boss_two_stage_quests_p2_qm_and_pois(self):
        """Weryfikuje funkcje v7.0 - v7.3.0: Boss Fight 07a->07a2->07a3->07b->07c->07d z tarcza sloni, 2-etapowe Q2 i Q4, 3-poziomowego Kwatermistrza P2, Map PoI 1-3 oraz opcjonalny output_path."""
        # 1. Statystyki Bossa (Subotai) w rejestrze oraz 01b
        spec_boss = ENEMY_UNIT_REGISTRY[FINAL_BOSS_HERO_ID]
        self.assertEqual(spec_boss.base_hp, 6500)
        self.assertEqual(spec_boss.base_atk, 45)
        self.assertTrue(spec_boss.is_ranged)
        self.assertFalse(spec_boss.scales_hp)
        self.assertFalse(spec_boss.scales_atk)
        self.assertFalse(spec_boss.receives_mage_shield)

        t_mut = self.t_map["01b_Apply_Specialized_Unit_Archetypes"]
        boss_mods = [
            e for e in t_mut.effects
            if e.effect_type == EffectId.MODIFY_ATTRIBUTE
            and e.source_player == PlayerId.EIGHT.value
            and e.object_list_unit_id == FINAL_BOSS_HERO_ID
        ]
        self.assertTrue(any(e.object_attributes == ATTR_HIT_POINTS and e.quantity == 6500 for e in boss_mods))
        self.assertTrue(any(e.object_attributes == ATTR_HERO_STATUS and e.quantity == 1 for e in boss_mods))

        def _armor_atk_val(e):
            return e.armour_attack_quantity if e.armour_attack_quantity is not None else (e.quantity % 65536)

        self.assertTrue(any(e.object_attributes == ATTR_ARMOR and e.armour_attack_class == 4 and _armor_atk_val(e) == 10 for e in boss_mods))
        self.assertTrue(any(e.object_attributes == ATTR_ARMOR and e.armour_attack_class == 3 and _armor_atk_val(e) == 12 for e in boss_mods))
        self.assertTrue(any(e.object_attributes == ATTR_ATTACK and e.armour_attack_class == 3 and _armor_atk_val(e) == 45 for e in boss_mods))
        self.assertTrue(any(e.object_attributes == ATTR_MOVEMENT_SPEED and abs(e.quantity - 0.85) < 1e-6 for e in boss_mods))

        # 2. Wielofazowe zwyciestwo 07a -> 07a2 (30s) -> 07a3 (45s) -> 07b (60s) + Beacon -> 07c -> 07d
        self.assertNotIn("07_Victory_All_6_Settlements_Destroyed", self.t_map)
        self.assertNotIn("07a_All_Settlements_Destroyed_Spawn_Final_Boss", self.t_map)
        self.assertNotIn("07b_Victory_Final_Boss_Defeated", self.t_map)

        t_07a = self.t_map["07a_All_Settlements_Destroyed_Boss_Warning"]
        t_07a2 = self.t_map["07a2_Boss_Vanguard_Flanks_30s"]
        t_07a3 = self.t_map["07a3_Boss_Warning_15s"]
        t_07b = self.t_map["07b_Spawn_Final_Boss_Wave"]
        t_boss_beacon = self.t_map["07b_Boss_Beacon_15s"]
        t_boss_heal = self.t_map["07b_Boss_Elephant_Guard_Heal"]
        t_boss_heal_off = self.t_map["07b_Boss_Elephants_Slain_Disable_Heal"]
        t_07c = self.t_map["07c_Confirm_Boss_Spawned"]
        t_07d = self.t_map["07d_Victory_Final_Boss_Defeated"]
        t_boss_banner = self.t_map["00_Wave_Timer_Boss_Banner"]

        self.assertEqual((t_07a.enabled, t_07a.looping), (1, 0))
        self.assertEqual((t_07a2.enabled, t_07a2.looping), (0, 0))
        self.assertEqual((t_07a3.enabled, t_07a3.looping), (0, 0))
        self.assertEqual((t_07b.enabled, t_07b.looping), (0, 0))
        self.assertEqual((t_boss_beacon.enabled, t_boss_beacon.looping), (0, 1))
        self.assertEqual((t_boss_heal.enabled, t_boss_heal.looping), (0, 1))
        self.assertEqual((t_boss_heal_off.enabled, t_boss_heal_off.looping), (0, 0))
        self.assertEqual((t_07c.enabled, t_07c.looping), (0, 0))
        self.assertEqual((t_07d.enabled, t_07d.looping), (0, 0))
        self.assertEqual(t_07d.description_order, 99)

        self.assertEqual(len([c for c in t_07a.conditions if c.condition_type == ConditionId.DESTROY_OBJECT]), 6)
        deact_07a = {e.trigger_id for e in t_07a.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER}
        for esc_name in [tr.name for tr in self.triggers if tr.name.startswith("04") or tr.name.startswith("03_Endless_") or tr.name.startswith("03_KG_")]:
            self.assertIn(self.t_map[esc_name].trigger_id, deact_07a, f"07a nie dezaktywuje {esc_name}!")

        kill_07a = [
            e for e in t_07a.effects
            if e.effect_type == EffectId.KILL_OBJECT
            and e.object_type == ObjectType.BUILDING.value
            and (e.area_x1, e.area_y1, e.area_x2, e.area_y2) == (110, 108, 124, 128)
        ]
        self.assertEqual({e.source_player for e in kill_07a}, {1, 2, 3, 4})

        revealers_07a = {
            (e.source_player, e.location_x, e.location_y)
            for e in t_07a.effects
            if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == MAP_REVEALER_ID
        }
        for p_idx in range(1, 5):
            self.assertIn((p_idx, 104, 114), revealers_07a)
            self.assertIn((p_idx, 116, 114), revealers_07a)
        self.assertEqual(
            {e.trigger_id for e in t_07a.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER},
            {t_07a2.trigger_id, t_07a3.trigger_id, t_07b.trigger_id, t_boss_banner.trigger_id},
        )

        # 07a2: skrzydla na 30s
        self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 30 for c in t_07a2.conditions))
        p8_ids_07a2 = [
            e.object_list_unit_id for e in t_07a2.effects
            if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.EIGHT.value
        ]
        self.assertEqual(p8_ids_07a2.count(UnitInfo.PALADIN.ID), 20)
        self.assertEqual(p8_ids_07a2.count(UnitInfo.HEAVY_CAVALRY_ARCHER.ID), 20)
        self.assertEqual(p8_ids_07a2.count(UnitInfo.SIEGE_RAM.ID), 4)

        self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 60 for c in t_07b.conditions))
        p8_creates_07b = [
            e for e in t_07b.effects
            if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.EIGHT.value
        ]
        p7_creates_07b = [
            e for e in t_07b.effects
            if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.SEVEN.value
        ]
        self.assertEqual((p8_creates_07b[0].location_x + 5, p8_creates_07b[0].location_y + 5), (116, 114))
        self.assertEqual((p7_creates_07b[0].location_x + 5, p7_creates_07b[0].location_y + 5), (118, 122))
        p8_ids_07b = [e.object_list_unit_id for e in p8_creates_07b]
        self.assertEqual(p8_ids_07b.count(FINAL_BOSS_HERO_ID), 1)
        self.assertEqual(p8_ids_07b.count(ELITE_BATTLE_ELEPHANT_ID), 6)
        self.assertEqual(p8_ids_07b.count(UnitInfo.PALADIN.ID), 16)
        self.assertEqual(p8_ids_07b.count(UnitInfo.SIEGE_RAM.ID), 4)
        self.assertEqual([e.object_list_unit_id for e in p7_creates_07b].count(IMAM_UNIT_ID), 2)
        self.assertEqual(
            {e.trigger_id for e in t_07b.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER},
            {t_07c.trigger_id, t_boss_heal.trigger_id, t_boss_heal_off.trigger_id, t_boss_beacon.trigger_id},
        )

        # Tarcza Gwardii Sloni Wielkiego Chana (+180 HP/3s dopoki zyje >=1 Zelazny Slon P8 w strefie bitwy 15..140, 85..185)
        self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 3 for c in t_boss_heal.conditions))
        self.assertTrue(any(
            c.condition_type == ConditionId.OBJECTS_IN_AREA
            and c.source_player == PlayerId.EIGHT.value
            and c.object_list == ELITE_BATTLE_ELEPHANT_ID
            and c.object_state == ObjectState.ALIVE.value
            and c.inverted in (0, None)
            and c.quantity == 1
            and (c.area_x1, c.area_y1, c.area_x2, c.area_y2) == (15, 85, 140, 185)
            for c in t_boss_heal.conditions
        ))
        self.assertTrue(any(
            e.effect_type == EffectId.HEAL_OBJECT
            and e.source_player == PlayerId.EIGHT.value
            and e.object_list_unit_id == FINAL_BOSS_HERO_ID
            and e.quantity == 180
            for e in t_boss_heal.effects
        ))
        self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 10 for c in t_boss_heal_off.conditions))
        self.assertTrue(any(
            c.condition_type == ConditionId.OBJECTS_IN_AREA
            and c.source_player == PlayerId.EIGHT.value
            and c.object_list == ELITE_BATTLE_ELEPHANT_ID
            and c.object_state == ObjectState.ALIVE.value
            and c.inverted == 1
            and c.quantity == 1
            and (c.area_x1, c.area_y1, c.area_x2, c.area_y2) == (15, 85, 140, 185)
            for c in t_boss_heal_off.conditions
        ))
        self.assertIn(t_boss_heal.trigger_id, {e.trigger_id for e in t_boss_heal_off.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER})
        self.assertTrue(any(e.effect_type == EffectId.SEND_CHAT for e in t_boss_heal_off.effects))

        self.assertTrue(any(
            c.condition_type == ConditionId.OBJECTS_IN_AREA
            and c.source_player == PlayerId.EIGHT.value
            and c.object_list == FINAL_BOSS_HERO_ID
            and c.object_state == ObjectState.ALIVE.value
            and c.inverted in (0, None)
            and (c.area_x1, c.area_y1, c.area_x2, c.area_y2) == (0, 0, MAP_SIZE - 1, MAP_SIZE - 1)
            for c in t_07c.conditions
        ))
        self.assertEqual(
            {e.trigger_id for e in t_07c.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER},
            {t_07d.trigger_id},
        )

        conds_07d = t_07d.conditions
        self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 5 for c in conds_07d))
        self.assertTrue(any(
            c.condition_type == ConditionId.OBJECTS_IN_AREA
            and c.source_player == PlayerId.EIGHT.value
            and c.object_list == FINAL_BOSS_HERO_ID
            and c.object_state == ObjectState.ALIVE.value
            and c.inverted == 1
            and (c.area_x1, c.area_y1, c.area_x2, c.area_y2) == (0, 0, MAP_SIZE - 1, MAP_SIZE - 1)
            for c in conds_07d
        ))
        win_players = {e.source_player for e in t_07d.effects if e.effect_type == EffectId.DECLARE_VICTORY and e.enabled == 1}
        self.assertEqual(win_players, {1, 2, 3, 4})

        # 3. Q2 Dwuetapowe: 2x Bombard Tower, 1x Onager w garnizonie, tarcza wlaczana przez garnizon i nagroda
        p6_bt = [u for u in self.scenario.unit_manager.units[PlayerId.SIX.value] if u.unit_const == BuildingInfo.BOMBARD_TOWER.ID]
        self.assertEqual({(int(u.x), int(u.y)) for u in p6_bt}, {(24, 34), (32, 34)})
        t_q2_garr = self.t_map["Garrison_Spawn_Quest2_SniperCliff"]
        q2_onagers = [e for e in t_q2_garr.effects if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == SIEGE_ONAGER_ID]
        self.assertEqual(len(q2_onagers), 1)
        q2_garr_chats = [e for e in t_q2_garr.effects if e.effect_type == EffectId.SEND_CHAT]
        self.assertEqual({e.source_player for e in q2_garr_chats}, {1, 2, 3, 4})
        self.assertTrue(all("24,34" in e.message and "32,34" in e.message for e in q2_garr_chats))

        t_q2_shield = self.t_map["06_Quest2_Shield_Loop"]
        self.assertEqual((t_q2_shield.enabled, t_q2_shield.looping), (0, 1))
        self.assertIn(
            t_q2_shield.trigger_id,
            {e.trigger_id for e in t_q2_garr.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER},
        )
        self.assertTrue(any(e.effect_type == EffectId.HEAL_OBJECT and e.quantity == 400 and e.object_list_unit_id == BuildingInfo.UNIVERSITY.ID for e in t_q2_shield.effects))

        t_q2_bat = self.t_map["06_Quest2_Batteries_Down"]
        self.assertEqual(len([c for c in t_q2_bat.conditions if c.condition_type == ConditionId.DESTROY_OBJECT]), 2)
        self.assertIn(t_q2_shield.trigger_id, {e.trigger_id for e in t_q2_bat.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER})

        t_q2 = self.t_map["06_Quest2_Sniper_Cliff_Buff"]
        self.assertEqual(
            t_q2.short_description,
            "Q2: Klif Artylerii (28,30) - zniszcz 2 Baszty Bombardowe, by zdjac tarcze Uniwersytetu",
        )
        deact_q2 = {e.trigger_id for e in t_q2.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER}
        self.assertIn(t_q2_shield.trigger_id, deact_q2)
        self.assertIn(t_q2_bat.trigger_id, deact_q2)
        p3_bc = [e for e in t_q2.effects if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.THREE.value and e.object_list_unit_id == UnitInfo.BOMBARD_CANNON.ID]
        self.assertEqual(len(p3_bc), 2)
        self.assertEqual({(e.location_x, e.location_y) for e in p3_bc}, {(27, 36), (29, 36)})

        # 4. Q4 Dwuetapowe: Stage 1 Relikt + Odwet (Elite Steppe Lancer), Stage 2 czyszczenie + Klasztor 3x3 + 2x Mnich
        t_q4_s1 = self.t_map["06_Quest4_Stage1_Altar_Broken"]
        t_q4_s2 = self.t_map["06_Quest4_Stage2_Ritual_Complete"]
        self.assertEqual(t_q4_s1.enabled, 1)
        self.assertEqual(t_q4_s2.enabled, 0)
        self.assertTrue(any(e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.GAIA.value and e.object_list_unit_id == RELIC_ID and (e.location_x, e.location_y) == (105, 20) for e in t_q4_s1.effects))
        q4_counter = [e.object_list_unit_id for e in t_q4_s1.effects if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.SEVEN.value]
        self.assertEqual(q4_counter.count(UnitInfo.HEAVY_CAMEL_RIDER.ID), 6)
        self.assertEqual(q4_counter.count(UnitInfo.ELITE_MAMELUKE.ID), 6)
        self.assertEqual(q4_counter.count(UnitInfo.ELITE_STEPPE_LANCER.ID), 4)
        self.assertEqual(q4_counter.count(HUSSAR_ID), 0)
        self.assertIn(t_q4_s2.trigger_id, {e.trigger_id for e in t_q4_s1.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER})

        self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 30 for c in t_q4_s2.conditions))
        q4_kills = [
            (i, e) for i, e in enumerate(t_q4_s2.effects)
            if e.effect_type == EffectId.KILL_OBJECT
            and e.object_type == ObjectType.BUILDING.value
            and (e.area_x1, e.area_y1, e.area_x2, e.area_y2) == (56, 150, 60, 154)
        ]
        self.assertEqual({e.source_player for _, e in q4_kills}, {1, 2, 3, 4})
        monastery_idx, monastery_eff = next(
            (i, e) for i, e in enumerate(t_q4_s2.effects)
            if e.effect_type == EffectId.CREATE_OBJECT
            and e.source_player == PlayerId.ONE.value
            and e.object_list_unit_id == BuildingInfo.MONASTERY.ID
            and (e.location_x, e.location_y) == (58, 152)
        )
        self.assertLess(max(i for i, _ in q4_kills), monastery_idx)
        self.assertIsNotNone(monastery_eff)

        q4_monks = [
            (e.location_x, e.location_y)
            for e in t_q4_s2.effects
            if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.ONE.value and e.object_list_unit_id == UnitInfo.MONK.ID
        ]
        self.assertEqual(set(q4_monks), {(57, 155), (59, 155)})
        self.assertEqual(len(q4_monks), 2)

        # Pelny footprint 3x3 Klasztoru Q4 (57..59, 151..153) wolny od wody i obiektow mapy + 2 pochodnie na naroznikach
        q4_footprint = {(x, y) for x in range(57, 60) for y in range(151, 154)}
        mm = self.scenario.map_manager
        for fx, fy in q4_footprint:
            self.assertNotEqual(mm.get_tile(fx, fy).terrain_id, TERRAIN_WATER)
        for p_idx in range(9):
            for u in self.scenario.unit_manager.units[p_idx]:
                self.assertNotIn(
                    (int(u.x), int(u.y)),
                    q4_footprint,
                    f"Obiekt unit={u.unit_const} gracza P{p_idx} koliduje z footprintem 3x3 Klasztoru Q4 na ({u.x}, {u.y})!",
                )
        gaia_units = self.scenario.unit_manager.units[PlayerId.GAIA.value]
        gaia_torches = {(int(u.x), int(u.y)) for u in gaia_units if u.unit_const == TORCH_ID}
        self.assertIn((56, 150), gaia_torches)
        self.assertIn((60, 154), gaia_torches)

        # 5. Kwatermistrz P2 w odizolowanej komnacie (4, 164) + 3-poziomowe skalowanie (10-20m, 20-30m, 30m+) + cooldown 240s
        self.assertTrue(any(u.unit_const == FLAG_A_ID and (int(u.x), int(u.y)) == (4, 161) for u in gaia_units))
        self.assertTrue(any(u.unit_const == FLAG_B_ID and (int(u.x), int(u.y)) == (4, 167) for u in gaia_units))

        p2_kings = [u for u in self.scenario.unit_manager.units[PlayerId.TWO.value] if u.unit_const == UnitInfo.KING.ID]
        self.assertEqual(len(p2_kings), 1)
        self.assertEqual((int(p2_kings[0].x), int(p2_kings[0].y)), (4, 164))

        t_qm_ready = self.t_map["State_P2_QM_Ready"]
        t_qm_banner = self.t_map["06d_P2_QM_Ready_Banner"]
        t_qm_unlock = self.t_map["06d_Unlock_Quartermaster_And_PoI1_10m"]
        t_qm_up2 = self.t_map["06d_Upgrade_Quartermaster_Tier2_20m"]
        t_qm_up3 = self.t_map["06d_Upgrade_Quartermaster_Tier3_30m"]

        self.assertEqual((t_qm_ready.enabled, t_qm_ready.looping), (1, 0))
        self.assertEqual((t_qm_banner.enabled, t_qm_banner.looping), (0, 0))
        self.assertEqual((t_qm_unlock.enabled, t_qm_unlock.looping), (1, 0))
        self.assertEqual((t_qm_up2.enabled, t_qm_up2.looping), (1, 0))
        self.assertEqual((t_qm_up3.enabled, t_qm_up3.looping), (1, 0))
        self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 600 for c in t_qm_unlock.conditions))
        self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 1200 for c in t_qm_up2.conditions))
        self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 1800 for c in t_qm_up3.conditions))

        tier_specs = {
            "T1": (
                {UnitInfo.CONQUISTADOR.ID: {(52, 149), (53, 149), (55, 149), (56, 149)}, UnitInfo.MANGONEL.ID: {(54, 150)}},
                5,
                (125, 125, 100),
                0,
            ),
            "T2": (
                {UnitInfo.CONQUISTADOR.ID: {(52, 149), (53, 149), (55, 149), (56, 149)}, UnitInfo.BOMBARD_CANNON.ID: {(53, 150), (55, 150)}},
                6,
                (200, 200, 200),
                250,
            ),
            "T3": (
                {
                    UnitInfo.ELITE_CONQUISTADOR.ID: {(51, 149), (52, 149), (53, 149), (55, 149), (56, 149), (57, 149)},
                    UnitInfo.BOMBARD_CANNON.ID: {(53, 150), (55, 150)},
                    UnitInfo.SIEGE_RAM.ID: {(52, 150), (56, 150)},
                },
                10,
                (300, 300, 300),
                500,
            ),
        }

        for tier_tag, (exp_units, exp_total_units, (exp_f, exp_w, exp_g), exp_heal) in tier_specs.items():
            t_cd = self.t_map[f"06d_P2_QM_Cooldown_{tier_tag}_240s"]
            t_mil = self.t_map[f"06d_P2_QM_Mil_{tier_tag}"]
            t_eco = self.t_map[f"06d_P2_QM_Eco_{tier_tag}"]
            t_auto = self.t_map[f"06d_P2_QM_Autopilot_{tier_tag}"]

            self.assertEqual((t_cd.enabled, t_mil.enabled, t_eco.enabled, t_auto.enabled), (0, 0, 0, 0))
            self.assertEqual((t_cd.looping, t_mil.looping, t_eco.looping, t_auto.looping), (1, 1, 1, 1))
            self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 240 for c in t_cd.conditions))
            self.assertEqual(
                {e.trigger_id for e in t_cd.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER},
                {t_qm_ready.trigger_id, t_qm_banner.trigger_id, t_mil.trigger_id, t_eco.trigger_id, t_auto.trigger_id},
            )
            self.assertEqual(
                {e.trigger_id for e in t_cd.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER},
                {t_cd.trigger_id},
            )

            for qm_tr, exp_box in ((t_mil, (2, 159, 6, 163)), (t_eco, (2, 165, 6, 169))):
                oia = [c for c in qm_tr.conditions if c.condition_type == ConditionId.OBJECTS_IN_AREA]
                self.assertEqual(len(oia), 1)
                self.assertEqual(oia[0].source_player, PlayerId.TWO.value)
                self.assertEqual(oia[0].object_list, UnitInfo.KING.ID)
                self.assertEqual((oia[0].area_x1, oia[0].area_y1, oia[0].area_x2, oia[0].area_y2), exp_box)

                teles = [e for e in qm_tr.effects if e.effect_type == EffectId.TELEPORT_OBJECT]
                self.assertEqual(len(teles), 1)
                self.assertEqual(teles[0].object_list_unit_id, UnitInfo.KING.ID)
                self.assertEqual((teles[0].location_x, teles[0].location_y), (4, 164))

                stops = [e for e in qm_tr.effects if e.effect_type == EffectId.STOP_OBJECT]
                self.assertEqual(len(stops), 1)
                self.assertEqual(stops[0].object_list_unit_id, UnitInfo.KING.ID)
                self.assertEqual((stops[0].area_x1, stops[0].area_y1, stops[0].area_x2, stops[0].area_y2), (2, 160, 6, 168))

                self.assertEqual(
                    {e.trigger_id for e in qm_tr.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER},
                    {t_qm_ready.trigger_id, t_qm_banner.trigger_id, t_mil.trigger_id, t_eco.trigger_id, t_auto.trigger_id},
                )
                self.assertEqual(
                    {e.trigger_id for e in qm_tr.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER},
                    {t_cd.trigger_id},
                )

            mil_creates = [
                e for e in t_mil.effects
                if e.effect_type == EffectId.CREATE_OBJECT
                and e.source_player == PlayerId.TWO.value
                and e.object_list_unit_id not in (FLARE_UNIT_ID, TEMP_MAP_REVEAL_ID)
            ]
            self.assertEqual(len(mil_creates), exp_total_units)
            for u_id, exp_coords in exp_units.items():
                actual_coords = {(e.location_x, e.location_y) for e in mil_creates if e.object_list_unit_id == u_id}
                self.assertEqual(actual_coords, exp_coords, f"{t_mil.name} zle wspolrzedne dla unit={u_id}!")

            eco_food = [e.quantity for e in t_eco.effects if e.effect_type == EffectId.MODIFY_RESOURCE and e.tribute_list == RES_FOOD]
            eco_wood = [e.quantity for e in t_eco.effects if e.effect_type == EffectId.MODIFY_RESOURCE and e.tribute_list == RES_WOOD]
            eco_gold = [e.quantity for e in t_eco.effects if e.effect_type == EffectId.MODIFY_RESOURCE and e.tribute_list == RES_GOLD]
            self.assertEqual(eco_food, [exp_f] * 4)
            self.assertEqual(eco_wood, [exp_w] * 4)
            self.assertEqual(eco_gold, [exp_g] * 4)

            heal_effs = [e for e in t_eco.effects if e.effect_type == EffectId.HEAL_OBJECT]
            if exp_heal == 0:
                self.assertEqual(len(heal_effs), 0, "Eco_T1 nie powinien naprawiac budynkow!")
            else:
                self.assertEqual(len(heal_effs), 5)
                self.assertTrue(all(e.quantity == exp_heal for e in heal_effs))
                self.assertEqual(
                    {(e.source_player, e.area_x1, e.area_y1, e.area_x2, e.area_y2) for e in heal_effs},
                    {
                        (1, 0, 95, 110, 199),
                        (2, 0, 95, 110, 199),
                        (3, 0, 95, 110, 199),
                        (4, 0, 95, 110, 199),
                        (4, 111, 183, 199, 187),
                    },
                )

        self.assertEqual(
            {e.trigger_id for e in t_qm_up2.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER},
            {
                self.t_map["06d_P2_QM_Mil_T1"].trigger_id,
                self.t_map["06d_P2_QM_Eco_T1"].trigger_id,
                self.t_map["06d_P2_QM_Autopilot_T1"].trigger_id,
                self.t_map["06d_P2_QM_Cooldown_T1_240s"].trigger_id,
            },
        )
        self.assertEqual(
            {e.trigger_id for e in t_qm_up2.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER},
            {
                t_qm_ready.trigger_id,
                t_qm_banner.trigger_id,
                self.t_map["06d_P2_QM_Mil_T2"].trigger_id,
                self.t_map["06d_P2_QM_Eco_T2"].trigger_id,
                self.t_map["06d_P2_QM_Autopilot_T2"].trigger_id,
            },
        )
        self.assertEqual(
            {e.trigger_id for e in t_qm_up3.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER},
            {
                self.t_map["06d_P2_QM_Mil_T2"].trigger_id,
                self.t_map["06d_P2_QM_Eco_T2"].trigger_id,
                self.t_map["06d_P2_QM_Autopilot_T2"].trigger_id,
                self.t_map["06d_P2_QM_Cooldown_T2_240s"].trigger_id,
            },
        )
        self.assertEqual(
            {e.trigger_id for e in t_qm_up3.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER},
            {
                t_qm_ready.trigger_id,
                t_qm_banner.trigger_id,
                self.t_map["06d_P2_QM_Mil_T3"].trigger_id,
                self.t_map["06d_P2_QM_Eco_T3"].trigger_id,
                self.t_map["06d_P2_QM_Autopilot_T3"].trigger_id,
            },
        )

        # 6. Map PoI 1 (30, 76), PoI 2 (124, 178) oraz PoI 3 (50, 90)
        self.assertTrue(any(u.unit_const == BuildingInfo.OUTPOST.ID and (int(u.x), int(u.y)) == (30, 75) for u in gaia_units))
        self.assertIn((28, 76), gaia_torches)
        self.assertIn((32, 76), gaia_torches)
        self.assertTrue(any(u.unit_const == OtherInfo.GOLD_MINE.ID and (int(u.x), int(u.y)) == (124, 178) for u in gaia_units))
        self.assertIn((122, 178), gaia_torches)
        self.assertIn((126, 178), gaia_torches)
        self.assertTrue(any(u.unit_const == BuildingInfo.OUTPOST.ID and (int(u.x), int(u.y)) == (50, 89) for u in gaia_units))
        self.assertIn((48, 90), gaia_torches)
        self.assertIn((52, 90), gaia_torches)

        poi1_ids = {self.t_map[f"06e_PoI1_Engineers_P{p}"].trigger_id for p in range(1, 5)}
        poi2_ids = {self.t_map[f"06e_PoI2_Caravan_P{p}"].trigger_id for p in range(1, 5)}
        poi3_ids = {self.t_map[f"06e_PoI3_Scout_P{p}"].trigger_id for p in range(1, 5)}
        self.assertEqual(
            {e.trigger_id for e in t_qm_unlock.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER},
            {
                t_qm_banner.trigger_id,
                self.t_map["06d_P2_QM_Mil_T1"].trigger_id,
                self.t_map["06d_P2_QM_Eco_T1"].trigger_id,
                self.t_map["06d_P2_QM_Autopilot_T1"].trigger_id,
                *poi1_ids,
            },
        )
        for p in range(1, 5):
            tp1 = self.t_map[f"06e_PoI1_Engineers_P{p}"]
            self.assertEqual(tp1.enabled, 0)
            self.assertEqual((tp1.conditions[0].area_x1, tp1.conditions[0].area_y1, tp1.conditions[0].area_x2, tp1.conditions[0].area_y2), (27, 73, 33, 79))
            self.assertEqual({e.trigger_id for e in tp1.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER}, poi1_ids)
            rams = {(e.location_x, e.location_y) for e in tp1.effects if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == p and e.object_list_unit_id == UnitInfo.CAPPED_RAM.ID}
            pets = {(e.location_x, e.location_y) for e in tp1.effects if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == p and e.object_list_unit_id == PETARD_ID}
            self.assertEqual(rams, {(29, 76), (31, 76)})
            self.assertEqual(pets, {(29, 77), (31, 77)})

            tp2 = self.t_map[f"06e_PoI2_Caravan_P{p}"]
            self.assertEqual(tp2.enabled, 1)
            self.assertEqual((tp2.conditions[0].area_x1, tp2.conditions[0].area_y1, tp2.conditions[0].area_x2, tp2.conditions[0].area_y2), (121, 175, 127, 181))
            self.assertEqual({e.trigger_id for e in tp2.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER}, poi2_ids)
            rev_q1 = [e for e in tp2.effects if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == MAP_REVEALER_ID and (e.location_x, e.location_y) == (154, 190)]
            self.assertEqual(len(rev_q1), 4)

            tp3 = self.t_map[f"06e_PoI3_Scout_P{p}"]
            self.assertEqual(tp3.enabled, 1)
            self.assertEqual((tp3.conditions[0].area_x1, tp3.conditions[0].area_y1, tp3.conditions[0].area_x2, tp3.conditions[0].area_y2), (47, 87, 53, 93))
            self.assertEqual({e.trigger_id for e in tp3.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER}, poi3_ids)
            scouts = {(e.location_x, e.location_y) for e in tp3.effects if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == p and e.object_list_unit_id == UnitInfo.LIGHT_CAVALRY.ID}
            self.assertEqual(scouts, {(49, 90), (51, 90)})
            p3_stone = [e.quantity for e in tp3.effects if e.effect_type == EffectId.MODIFY_RESOURCE and e.tribute_list == RES_STONE]
            p3_gold = [e.quantity for e in tp3.effects if e.effect_type == EffectId.MODIFY_RESOURCE and e.tribute_list == RES_GOLD]
            self.assertEqual(p3_stone, [150] * 4)
            self.assertEqual(p3_gold, [150] * 4)
            rev_ford = [e for e in tp3.effects if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == MAP_REVEALER_ID and (e.location_x, e.location_y) == (122, 62)]
            self.assertEqual(len(rev_ford), 4)

        # 7. Unikalnosc wspolrzednych CREATE_OBJECT w triggerach nagrodowych i Boss Fighcie
        unique_spawn_triggers = [
            "06d_P2_QM_Mil_T1",
            "06d_P2_QM_Mil_T2",
            "06d_P2_QM_Mil_T3",
            *[f"06e_PoI1_Engineers_P{p}" for p in range(1, 5)],
            *[f"06e_PoI3_Scout_P{p}" for p in range(1, 5)],
            "06_Quest2_Sniper_Cliff_Buff",
            "06_Quest4_Stage2_Ritual_Complete",
            "07a2_Boss_Vanguard_Flanks_30s",
            "07b_Spawn_Final_Boss_Wave",
            "08a_Last_Stand_Citadel_40pct",
        ]
        for trig_name in unique_spawn_triggers:
            tr = self.t_map[trig_name]
            coords = [
                (e.location_x, e.location_y)
                for e in tr.effects
                if e.effect_type == EffectId.CREATE_OBJECT
                and e.object_list_unit_id not in (FLARE_UNIT_ID, TEMP_MAP_REVEAL_ID, MAP_REVEALER_ID)
            ]
            self.assertEqual(len(coords), len(set(coords)), f"{trig_name} posiada zduplikowane wspolrzedne CREATE_OBJECT: {coords}")

        # 8. Opcjonalny output_path w build_horde_scenario + weryfikacja round-trip z TemporaryDirectory
        with tempfile.TemporaryDirectory() as tmp_dir:
            custom_path = Path(tmp_dir) / "test_custom_horda_v705.aoe2scenario"
            returned_path = build_horde_scenario(output_path=custom_path)
            self.assertEqual(returned_path, custom_path)
            self.assertTrue(custom_path.exists())
            self.assertGreater(custom_path.stat().st_size, 100_000)

            reloaded = AoE2DEScenario.from_file(str(custom_path))
            self.assertEqual(len(reloaded.trigger_manager.triggers), len(self.triggers))
            self.assertEqual(
                [len(u_list) for u_list in reloaded.unit_manager.units],
                [len(u_list) for u_list in self.scenario.unit_manager.units],
            )

    def test_v702_chamber_bfs_isolation_tldr_modal_and_r13_features(self):
        """Weryfikuje izolacje 8-kierunkowym BFS komnat (4, 138) i (4, 164), gesty las buforowy, Objectives TL;DR oraz komunikaty Sanktuarium."""
        um = self.scenario.unit_manager
        gaia_units = um.units[PlayerId.GAIA.value]

        # 1. Wspolrzedne Krola P1 (4, 138) i Krola P2 (4, 164) + stale MAP_REVEALER dla P1-P4
        p1_kings = [u for u in um.units[PlayerId.ONE.value] if u.unit_const == UnitInfo.KING.ID]
        self.assertEqual(len(p1_kings), 1)
        self.assertEqual((int(p1_kings[0].x), int(p1_kings[0].y)), (4, 138))

        for p_idx in range(1, 5):
            rev_coords = {
                (int(u.x), int(u.y))
                for u in um.units[p_idx]
                if u.unit_const == MAP_REVEALER_ID
            }
            self.assertIn((4, 138), rev_coords, f"Brak stalego MAP_REVEALER dla P{p_idx} nad Sanktuarium (4, 138)!")
            self.assertIn((4, 164), rev_coords, f"Brak stalego MAP_REVEALER dla P{p_idx} nad Kwatermistrzem (4, 164)!")

        # Pady Sanktuarium P1 i komunikaty czatu do P1-P4
        self.assertTrue(any(u.unit_const == FLAG_A_ID and (int(u.x), int(u.y)) == (4, 135) for u in gaia_units))
        self.assertTrue(any(u.unit_const == FLAG_B_ID and (int(u.x), int(u.y)) == (4, 141) for u in gaia_units))
        for diff_name in [
            "09_Diff_Up_0_to_P1", "09_Diff_Up_P1_to_P2", "09_Diff_Down_P2_to_P1", "09_Diff_Down_P1_to_0",
            "09_Diff_Down_0_to_M1", "09_Diff_Down_M1_to_M2", "09_Diff_Up_M2_to_M1", "09_Diff_Up_M1_to_0",
        ]:
            tr = self.t_map[diff_name]
            cond = tr.conditions[0]
            exp_box = (2, 134, 6, 136) if "_Up_" in diff_name else (2, 140, 6, 142)
            self.assertEqual((cond.area_x1, cond.area_y1, cond.area_x2, cond.area_y2), exp_box)
            tele = next(e for e in tr.effects if e.effect_type == EffectId.TELEPORT_OBJECT)
            self.assertEqual((tele.location_x, tele.location_y), (4, 138))
            chats = {e.source_player for e in tr.effects if e.effect_type == EffectId.SEND_CHAT}
            self.assertEqual(chats, {1, 2, 3, 4}, f"{diff_name} nie wysyla komunikatu czatu do wszystkich graczy P1-P4!")

        # 2. Obwody z klifow ROCK_CLIFF_ID oraz 8-kierunkowy BFS (flood-fill)
        blocking_single_ids = {
            ROCK_CLIFF_ID,
            TREE_OAK_ID,
            TREE_PINE_ID,
            BuildingInfo.FORTIFIED_WALL.ID,
            FORTIFIED_PALISADE_ID,
            BuildingInfo.OUTPOST.ID,
        }
        blocking_box_sizes = {
            FEITORIA_ID: 5,
            BuildingInfo.TOWN_CENTER.ID: 4,
            BuildingInfo.MARKET.ID: 4,
            BuildingInfo.CASTLE.ID: 4,
            BuildingInfo.UNIVERSITY.ID: 4,
            KREPOST_ID: 4,
            BuildingInfo.BARRACKS.ID: 3,
            BuildingInfo.STABLE.ID: 3,
            BuildingInfo.ARCHERY_RANGE.ID: 3,
            BuildingInfo.SIEGE_WORKSHOP.ID: 3,
            BuildingInfo.MONASTERY.ID: 3,
            BuildingInfo.HOUSE.ID: 2,
            BuildingInfo.GUARD_TOWER.ID: 2,
            BuildingInfo.KEEP.ID: 2,
            BuildingInfo.BOMBARD_TOWER.ID: 2,
        }
        blocked_tiles: set[tuple[int, int]] = set()
        for p_idx in range(9):
            for u in um.units[p_idx]:
                if u.unit_const in blocking_single_ids:
                    blocked_tiles.add((int(u.x), int(u.y)))
                elif u.unit_const in blocking_box_sizes:
                    sz = blocking_box_sizes[u.unit_const]
                    half = sz // 2
                    cx, cy = int(u.x), int(u.y)
                    if sz % 2 == 0:
                        for bx in range(cx - half, cx + half):
                            for by in range(cy - half, cy + half):
                                blocked_tiles.add((bx, by))
                    else:
                        for bx in range(cx - half, cx + half + 1):
                            for by in range(cy - half, cy + half + 1):
                                blocked_tiles.add((bx, by))

        cliff_tiles = {(int(u.x), int(u.y)) for u in gaia_units if u.unit_const == ROCK_CLIFF_ID}
        tree_tiles = {(int(u.x), int(u.y)) for u in gaia_units if u.unit_const in (TREE_OAK_ID, TREE_PINE_ID)}

        def bfs_8way(start: tuple[int, int]) -> set[tuple[int, int]]:
            self.assertNotIn(start, blocked_tiles)
            visited = {start}
            q = deque([start])
            while q:
                x, y = q.popleft()
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < MAP_SIZE and 0 <= ny < MAP_SIZE and (nx, ny) not in blocked_tiles and (nx, ny) not in visited:
                            visited.add((nx, ny))
                            q.append((nx, ny))
                            self.assertLessEqual(len(visited), 200, f"Przeciek BFS z komnaty {start} na ({nx}, {ny})!")
            return visited

        for center_pos, cy in (((4, 138), 138), ((4, 164), 164)):
            expected_interior = {(x, y) for x in range(2, 7) for y in range(cy - 4, cy + 5)}
            expected_perimeter = {
                (x, y)
                for x in range(1, 8)
                for y in range(cy - 5, cy + 6)
                if x in (1, 7) or y in (cy - 5, cy + 5)
            }
            self.assertTrue(expected_perimeter.issubset(cliff_tiles), f"Luka w obwodzie klifow dla komnaty {center_pos}!")
            reachable = bfs_8way(center_pos)
            self.assertEqual(reachable, expected_interior, f"Nieprawidlowy obszar osiagalny BFS z {center_pos}: {reachable ^ expected_interior}")

        # Gesty pas lesny izolujacy komnaty od bazy
        for x in range(8, 14):
            for y in range(128, 177):
                self.assertIn((x, y), tree_tiles, f"Brak drzewa w pasie buforowym na ({x}, {y})!")
        for x in range(1, 14):
            for y in range(144, 159):
                self.assertIn((x, y), tree_tiles, f"Brak drzewa miedzy komnatami na ({x}, {y})!")

        # 3. Cztery triggery TL;DR w zakladce Objectives (display_as_objective=1, display_on_screen=0, order >= 207) + Hints TL;DR
        tldr_names = [
            ("00_TLDR_Modal_1_Cel", 210, 1),
            ("00_TLDR_Modal_2_Role", 209, 0),
            ("00_TLDR_Modal_3_Wyprawy", 208, 0),
            ("00_TLDR_Modal_4_Wrogowie", 207, 0),
        ]
        for t_name, exp_order, exp_header in tldr_names:
            self.assertIn(t_name, self.t_map)
            tr = self.t_map[t_name]
            self.assertEqual(tr.enabled, 1)
            self.assertEqual(tr.looping, 0)
            self.assertEqual(tr.display_as_objective, 1)
            self.assertEqual(tr.display_on_screen, 0)
            self.assertEqual(tr.description_order, exp_order)
            self.assertGreaterEqual(tr.description_order, 207)
            self.assertEqual(tr.header, exp_header)
            self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 999999 for c in tr.conditions))

        mm_msg = self.scenario.message_manager
        self.assertTrue(mm_msg.hints.startswith("TL;DR (NAJWAZNIEJSZE ZASADY W 30 SEKUND):"))
        self.assertIn("TL;DR (NAJWAZNIEJSZE ZASADY W 30 SEKUND):", mm_msg.instructions)

    def test_v703_r14_detector_isolation_and_balance(self):
        """Weryfikuje poprawki v7.0.3 (Etap R14): rozlacznosc detektorow PoI vs garnizony, filtr MILITARY, tarcza Q2/mury P4, rebalans i Boss 3-bramowy."""
        # 1. Zero przeciec prostokatow 06e_PoI* z wszystkimi Garrison_Detect_*
        poi_triggers = [tr for tr in self.triggers if tr.name.startswith("06e_PoI")]
        garrison_detectors = [tr for tr in self.triggers if tr.name.startswith("Garrison_Detect_")]
        self.assertEqual(len(poi_triggers), 12)
        self.assertEqual(len(garrison_detectors), 40)

        for p_tr in poi_triggers:
            pc = p_tr.conditions[0]
            px1, py1, px2, py2 = pc.area_x1, pc.area_y1, pc.area_x2, pc.area_y2
            for g_tr in garrison_detectors:
                gc = g_tr.conditions[0]
                gx1, gy1, gx2, gy2 = gc.area_x1, gc.area_y1, gc.area_x2, gc.area_y2
                overlaps = not (px2 < gx1 or gx2 < px1 or py2 < gy1 or gy2 < py1)
                self.assertFalse(
                    overlaps,
                    f"Detektor {p_tr.name} ({px1},{py1}..{px2},{py2}) przecina sie z {g_tr.name} ({gx1},{gy1}..{gx2},{gy2})!",
                )

        # 2. Filtr ObjectType.MILITARY i quantity == 1 na wszystkich Garrison_Detect_*
        for g_tr in garrison_detectors:
            gc = g_tr.conditions[0]
            self.assertEqual(gc.object_type, ObjectType.MILITARY.value, f"{g_tr.name} brak filtra MILITARY!")
            self.assertEqual(gc.quantity, 1, f"{g_tr.name} ma zly prog quantity={gc.quantity}!")

        # 3. Filtr BuildingInfo.UNIVERSITY.ID + ObjectType.BUILDING w 06_Quest2_Shield_Loop oraz rozlacznosc heal_object w 06d_P2_QM_Eco_T2/T3
        t_q2_shield = self.t_map["06_Quest2_Shield_Loop"]
        q2_heals = [e for e in t_q2_shield.effects if e.effect_type == EffectId.HEAL_OBJECT]
        self.assertEqual(len(q2_heals), 1)
        self.assertEqual(q2_heals[0].object_list_unit_id, BuildingInfo.UNIVERSITY.ID)
        self.assertEqual(q2_heals[0].object_type, ObjectType.BUILDING.value)

        for tier_tag in ("T2", "T3"):
            t_eco = self.t_map[f"06d_P2_QM_Eco_{tier_tag}"]
            eco_heals = [e for e in t_eco.effects if e.effect_type == EffectId.HEAL_OBJECT]
            fort_rects = [e for e in eco_heals if e.area_x2 <= 110]
            wall_rects = [e for e in eco_heals if e.area_x1 >= 111]
            self.assertEqual(len(fort_rects), 4)
            self.assertEqual(len(wall_rects), 1)
            self.assertEqual((wall_rects[0].area_x1, wall_rects[0].area_y1, wall_rects[0].area_x2, wall_rects[0].area_y2), (111, 183, 199, 187))

        # 4. Zatrzymanie zegara fal i baner Bossa w 07a -> 07d
        t_07a = self.t_map["07a_All_Settlements_Destroyed_Boss_Warning"]
        t_07d = self.t_map["07d_Victory_Final_Boss_Defeated"]
        t_boss_banner = self.t_map["00_Wave_Timer_Boss_Banner"]
        deact_07a = {e.trigger_id for e in t_07a.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER}
        wave_timer_trs = [
            tr for tr in self.triggers
            if tr.name.startswith("00_Wave_Timer_UI_") or tr.name.startswith("00_Wave_Timer_Tick_")
        ]
        self.assertEqual(len(wave_timer_trs), 205 + 204)
        for wt_tr in wave_timer_trs:
            self.assertIn(wt_tr.trigger_id, deact_07a, f"07a nie dezaktywuje {wt_tr.name}!")
        self.assertIn(t_boss_banner.trigger_id, {e.trigger_id for e in t_07a.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER})
        self.assertIn(t_boss_banner.trigger_id, {e.trigger_id for e in t_07d.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER})

        # 5. Rebalans: Tarcza Arcymaga +8/+8, Q3 100/100/90/20, Elite Mameluke base_hp=100, Szakal atk=7, Slon bldg=+140, Palisady/Bramy +600 HP, Eskalacja +18 atk, Wylomy -45s
        self.assertEqual(BALANCE["mage_shield_armor"], 8)
        for trig_name, expected_op in (
            ("02a_Mage_Global_Horde_Shield_On", Operation.ADD.value),
            ("02d_Mage_Global_Horde_Shield_Off", Operation.SUBTRACT.value),
        ):
            tr = self.t_map[trig_name]
            armor_mods = [
                e for e in tr.effects
                if e.effect_type == EffectId.MODIFY_ATTRIBUTE and e.object_attributes == ATTR_ARMOR and e.operation == expected_op
            ]
            self.assertGreater(len(armor_mods), 0)
            for e in armor_mods:
                val = e.armour_attack_quantity if e.armour_attack_quantity is not None else (e.quantity % 65536)
                self.assertEqual(val, 8)

        t_q3_tr = self.t_map["06b_Quest3_Passive_Resource_Trickle"]
        self.assertEqual([e.quantity for e in t_q3_tr.effects if e.tribute_list == RES_FOOD], [100] * 4)
        self.assertEqual([e.quantity for e in t_q3_tr.effects if e.tribute_list == RES_WOOD], [100] * 4)
        self.assertEqual([e.quantity for e in t_q3_tr.effects if e.tribute_list == RES_GOLD], [90] * 4)
        self.assertEqual([e.quantity for e in t_q3_tr.effects if e.tribute_list == RES_STONE], [20] * 4)

        mameluke_spec = ENEMY_UNIT_REGISTRY[UnitInfo.ELITE_MAMELUKE.ID]
        self.assertEqual(mameluke_spec.base_hp, 100)
        self.assertEqual(mameluke_spec.hp_delta_down, 15)

        self.assertEqual(BALANCE["raider_atk"], 7)
        self.assertEqual(ENEMY_UNIT_REGISTRY[HUSSAR_ID].base_atk, 7)
        self.assertEqual(BALANCE["tank_bldg_bonus"], 140)
        t_01b = self.t_map["01b_Apply_Specialized_Unit_Archetypes"]
        ele_bldg_mods = [
            e for e in t_01b.effects
            if e.effect_type == EffectId.MODIFY_ATTRIBUTE
            and e.object_list_unit_id == ELITE_BATTLE_ELEPHANT_ID
            and e.object_attributes == ATTR_ATTACK
            and e.armour_attack_class in (11, 21)
        ]
        self.assertEqual(len(ele_bldg_mods), 8)
        for e in ele_bldg_mods:
            val = e.armour_attack_quantity if e.armour_attack_quantity is not None else (e.quantity % 65536)
            self.assertEqual(val, 140)

        t_01 = self.t_map["01_Init_Diplomacy_And_Cartography"]
        palisade_hp_adds = [
            e for e in t_01.effects
            if e.effect_type == EffectId.MODIFY_ATTRIBUTE
            and e.object_attributes == ATTR_HIT_POINTS
            and e.operation == Operation.ADD.value
            and e.object_list_unit_id in {FORTIFIED_PALISADE_ID, PALISADE_GATE_SW_NE_ID, PALISADE_GATE_NW_SE_ID}
        ]
        self.assertEqual(len(palisade_hp_adds), 12)
        self.assertTrue(all(e.quantity == 600 for e in palisade_hp_adds))

        # Eskalacja: kontrolery 04a/04c/04e/04g bez MODIFY_ATTRIBUTE, petle 04b/04d/04f z HP i Atk
        for esc_ctrl in (
            "04a_Enable_Escalation_At_20m",
            "04c_Enable_LateGame_Escalation_At_45m",
            "04e_Enable_Endgame_Escalation_At_55m",
            "04g_Cap_All_Time_Escalation_At_65m",
        ):
            mod_effs = [e for e in self.t_map[esc_ctrl].effects if e.effect_type == EffectId.MODIFY_ATTRIBUTE]
            self.assertEqual(len(mod_effs), 0, f"{esc_ctrl} powinien byc wylacznie kontrolerem bez MODIFY_ATTRIBUTE!")
        for esc_loop in (
            "04b_Global_Horde_Escalation_Every_5m",
            "04d_LateGame_Horde_Overdrive_Every_5m",
            "04f_Endgame_Horde_Escalation_Every_5m",
        ):
            hp_effs = [
                e for e in self.t_map[esc_loop].effects
                if e.effect_type == EffectId.MODIFY_ATTRIBUTE and e.object_attributes == ATTR_HIT_POINTS
            ]
            atk_effs = [
                e for e in self.t_map[esc_loop].effects
                if e.effect_type == EffectId.MODIFY_ATTRIBUTE and e.object_attributes == ATTR_ATTACK
            ]
            self.assertGreater(len(hp_effs), 0)
            self.assertGreater(len(atk_effs), 0)

        # Wylomy saperskie: ostrzezenia 120s przed (3120s i 4440s) oraz 30s przed (3210s i 4530s)
        t_wn_2m = self.t_map["03_W09_Forest_Breach_North_Warn_2m"]
        t_wn = self.t_map["03_W09_Forest_Breach_North_Warn"]
        t_we_2m = self.t_map["03_W12_Forest_Breach_East_Warn_2m"]
        t_we = self.t_map["03_W12_Forest_Breach_East_Warn"]
        self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 3120 for c in t_wn_2m.conditions))
        self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 3210 for c in t_wn.conditions))
        self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 4440 for c in t_we_2m.conditions))
        self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 4530 for c in t_we.conditions))

    def test_v704_r15_pacing_escalation_cap_mortar_and_local_imam(self):
        """Weryfikuje zmiany v7.0.4 (Etap R15): harmonogram F7-F14 i Endless 600s, alarmy wylomow 120s/30s, przesuniecie fazowe OOS, twardy limit eskalacji 65:30, Mozdzierz Glass Cannon i lokalna aura Imama P7."""
        # 1. Harmonogram Fal 1-14 oraz Trybu Endless (6120s, interwal 600s)
        wave_map = {w.wave_num: w for w in get_wave_definitions()}
        expected_times = {
            1: 510, 2: 780, 3: 1080, 4: 1410, 5: 1740, 6: 2070,
            7: 2430, 8: 2820, 9: 3240, 10: 3660, 11: 4110, 12: 4560, 13: 5040, 14: 5520,
        }
        for w_num, exp_sec in expected_times.items():
            self.assertEqual(wave_map[w_num].wave_sec, exp_sec)
            t_ann = self.t_map[f"03_W{w_num:02d}_Announce"]
            self.assertEqual(t_ann.conditions[0].timer, exp_sec)

        self.assertEqual(BALANCE["endless_start_sec"], 6120)
        self.assertEqual(BALANCE["endless_repeat_interval"], 600)
        t_end_gate_ann = self.t_map["03_Endless_Announce_Gate"]
        t_end_loop = self.t_map["03_Endless_Announce_Loop"]
        self.assertEqual(t_end_gate_ann.conditions[0].timer, 5520)
        self.assertEqual(t_end_loop.conditions[0].timer, 600)
        for s_key in ("G1_North", "G1_East", "G2_Snipers", "G2_Mages", "G3_North", "G3_East"):
            self.assertEqual(self.t_map[f"03_Endless_Gate_{s_key}"].conditions[0].timer, 600)

        # Zegar Fali konczy na 6120s (102:00)
        t_ui_last = self.t_map["00_Wave_Timer_UI_204_6120s"]
        self.assertIn("TRYB ENDLESS AKTYWNY (szturm co 10:00)", t_ui_last.short_description)

        # 2. Alarmy wylomow saperskich na 120s i 30s przed F9 (3240s) i F12 (4560s) + deaktywacja po upadku G2_Snipers
        t_wn_2m = self.t_map["03_W09_Forest_Breach_North_Warn_2m"]
        t_wn = self.t_map["03_W09_Forest_Breach_North_Warn"]
        t_bn = self.t_map["03_W09_Forest_Breach_North_Execute"]
        t_we_2m = self.t_map["03_W12_Forest_Breach_East_Warn_2m"]
        t_we = self.t_map["03_W12_Forest_Breach_East_Warn"]
        t_be = self.t_map["03_W12_Forest_Breach_East_Execute"]

        self.assertEqual(t_wn_2m.conditions[0].timer, 3120)
        self.assertEqual(t_wn.conditions[0].timer, 3210)
        self.assertEqual(t_bn.conditions[0].timer, 3240)
        self.assertEqual(t_we_2m.conditions[0].timer, 4440)
        self.assertEqual(t_we.conditions[0].timer, 4530)
        self.assertEqual(t_be.conditions[0].timer, 4560)

        self.assertTrue(any(e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == FLARE_UNIT_ID and (e.location_x, e.location_y) == (78, 95) for e in t_wn_2m.effects))
        self.assertTrue(any(e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == FLARE_UNIT_ID and (e.location_x, e.location_y) == (109, 140) for e in t_we_2m.effects))

        deact_g2_s = {e.trigger_id for e in self.t_map["05_Settlement_Destroyed_G2_Snipers"].effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER}
        self.assertIn(t_wn_2m.trigger_id, deact_g2_s)
        self.assertIn(t_we_2m.trigger_id, deact_g2_s)

        # 3. Przesuniecie fazowe OOS (02e = 17s; Biegi 1217, 2117, 3317) oraz rozlaczna eskalacja + limit 65:30 (+67 HP, +9 Atk)
        self.assertEqual(self.t_map["02e_Push_Gate_Units_Deep_Into_Base"].conditions[0].timer, 17)
        t_04a = self.t_map["04a_Enable_Escalation_At_20m"]
        t_04b = self.t_map["04b_Global_Horde_Escalation_Every_5m"]
        t_04c = self.t_map["04c_Enable_LateGame_Escalation_At_45m"]
        t_04d = self.t_map["04d_LateGame_Horde_Overdrive_Every_5m"]
        t_04e = self.t_map["04e_Enable_Endgame_Escalation_At_55m"]
        t_04f = self.t_map["04f_Endgame_Horde_Escalation_Every_5m"]
        t_04g = self.t_map["04g_Cap_All_Time_Escalation_At_65m"]

        self.assertEqual(t_04a.conditions[0].timer, 1217)
        self.assertEqual(t_04c.conditions[0].timer, 2118)
        self.assertEqual(t_04e.conditions[0].timer, 3318)
        self.assertIn(t_04b.trigger_id, {e.trigger_id for e in t_04c.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER})
        self.assertIn(t_04d.trigger_id, {e.trigger_id for e in t_04e.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER})
        self.assertEqual(
            {e.trigger_id for e in t_04g.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER},
            {t_04b.trigger_id, t_04d.trigger_id, t_04f.trigger_id},
        )
        self.assertLess(t_04b.trigger_id, t_04c.trigger_id)
        self.assertLess(t_04d.trigger_id, t_04e.trigger_id)
        self.assertEqual((t_04g.enabled, t_04g.looping, t_04g.conditions[0].timer), (1, 0, 3930))

        def _check_loop_buffs(tr, exp_hp: int, exp_atk: int):
            hp_mods = [e.quantity for e in tr.effects if e.effect_type == EffectId.MODIFY_ATTRIBUTE and e.object_attributes == ATTR_HIT_POINTS]
            atk_mods = [
                (e.armour_attack_quantity if e.armour_attack_quantity is not None else (e.quantity % 65536))
                for e in tr.effects if e.effect_type == EffectId.MODIFY_ATTRIBUTE and e.object_attributes == ATTR_ATTACK
            ]
            self.assertGreater(len(hp_mods), 0)
            self.assertGreater(len(atk_mods), 0)
            self.assertTrue(all(v == exp_hp for v in hp_mods))
            self.assertTrue(all(v == exp_atk for v in atk_mods))

        _check_loop_buffs(t_04b, 5, 1)
        _check_loop_buffs(t_04d, 8, 1)
        _check_loop_buffs(t_04f, 10, 1)

        # 4. Mozdzierz (Siege Onager): 70 HP, pancerz 0/3, brak skalowania HP/Atk, 8 szt. w F11, pociski 3.2
        mortar_spec = ENEMY_UNIT_REGISTRY[SIEGE_ONAGER_ID]
        self.assertEqual(mortar_spec.base_hp, 70)
        self.assertEqual(mortar_spec.hp_delta_up, 10)
        self.assertEqual(mortar_spec.hp_delta_down, 15)
        self.assertFalse(mortar_spec.scales_hp)
        self.assertFalse(mortar_spec.scales_atk)
        self.assertIsNone(mortar_spec.attack_class)

        self.assertEqual(dict(wave_map[11].g2_snipers)[SIEGE_ONAGER_ID], 4)
        self.assertEqual(dict(wave_map[11].g3_east)[SIEGE_ONAGER_ID], 4)

        def _armor_val(e):
            return e.armour_attack_quantity if e.armour_attack_quantity is not None else (e.quantity % 65536)

        t_01b = self.t_map["01b_Apply_Specialized_Unit_Archetypes"]
        mortar_hp_mods = [
            e for e in t_01b.effects
            if e.effect_type == EffectId.MODIFY_ATTRIBUTE
            and e.object_list_unit_id == SIEGE_ONAGER_ID
            and e.object_attributes == ATTR_HIT_POINTS
        ]
        self.assertEqual(len(mortar_hp_mods), 4)
        self.assertTrue(all(e.operation == Operation.SET.value and e.quantity == 70 for e in mortar_hp_mods))

        mortar_pierce = [
            e for e in t_01b.effects
            if e.effect_type == EffectId.MODIFY_ATTRIBUTE
            and e.object_list_unit_id == SIEGE_ONAGER_ID
            and e.object_attributes == ATTR_ARMOR
            and e.armour_attack_class == 3
        ]
        mortar_melee = [
            e for e in t_01b.effects
            if e.effect_type == EffectId.MODIFY_ATTRIBUTE
            and e.object_list_unit_id == SIEGE_ONAGER_ID
            and e.object_attributes == ATTR_ARMOR
            and e.armour_attack_class == 4
        ]
        self.assertEqual(len(mortar_pierce), 4)
        self.assertEqual(len(mortar_melee), 4)
        self.assertTrue(all(_armor_val(e) == 3 for e in mortar_pierce))
        self.assertTrue(all(_armor_val(e) == 0 for e in mortar_melee))

        for ai_p in (PlayerId.SIX.value, PlayerId.EIGHT.value):
            for proj_id in ONAGER_PROJECTILE_IDS:
                proj_mods = [
                    e for e in t_01b.effects
                    if e.effect_type == EffectId.MODIFY_ATTRIBUTE
                    and e.source_player == ai_p
                    and e.object_list_unit_id == proj_id
                    and e.object_attributes == ATTR_MOVEMENT_SPEED
                    and e.operation == Operation.SET.value
                ]
                self.assertEqual(len(proj_mods), 1, f"Brak spowolnienia pocisku {proj_id} dla P{ai_p} w 01b!")
                self.assertAlmostEqual(proj_mods[0].quantity, 3.2, places=2)

        # 5. Lokalna Aura Imama: +8/-8 pancerza wylacznie dla P7 oraz leczenie 25 HP/3s w strefie
        for trig_name in ("02a_Mage_Global_Horde_Shield_On", "02d_Mage_Global_Horde_Shield_Off"):
            tr = self.t_map[trig_name]
            armor_mods = [
                e for e in tr.effects
                if e.effect_type == EffectId.MODIFY_ATTRIBUTE and e.object_attributes == ATTR_ARMOR
            ]
            self.assertGreater(len(armor_mods), 0)
            self.assertEqual({e.source_player for e in armor_mods}, {PlayerId.SEVEN.value})

        t_heal = self.t_map["02b_Mage_AoE_Heal_Pulse_3s"]
        heal_effs = [e for e in t_heal.effects if e.effect_type == EffectId.HEAL_OBJECT]
        self.assertEqual(len(heal_effs), 4)
        self.assertTrue(all(e.quantity == 25 for e in heal_effs))

    def test_v705_r16_qm_flares_breach_scaling_f13_trade_timers_and_boss(self):
        """Weryfikuje zmiany v7.0.5 (Etap R16): flary i dzwiek Kwatermistrza P2, skalowanie wylomow F9/F12, 3. Rajd Handlowy w F13, separacja timerow 02e/01d-01f/04c/04e oraz Boss Fight."""
        # 1. Flara, dzwiek i wyrazny czat w cooldownach Kwatermistrza P2 (T1-T3)
        for tier_tag in ("T1", "T2", "T3"):
            t_cd = self.t_map[f"06d_P2_QM_Cooldown_{tier_tag}_240s"]
            flares = [
                e for e in t_cd.effects
                if e.effect_type == EffectId.CREATE_OBJECT
                and e.object_list_unit_id == FLARE_UNIT_ID
                and (e.location_x, e.location_y) == (4, 164)
            ]
            self.assertEqual({e.source_player for e in flares}, {1, 2, 3, 4})
            sounds = [
                e for e in t_cd.effects
                if e.effect_type == EffectId.PLAY_SOUND
                and e.source_player == PlayerId.TWO.value
                and e.sound_name == SOUND_TRIBUTE
            ]
            self.assertEqual(len(sounds), 1)
            chats = [e for e in t_cd.effects if e.effect_type == EffectId.SEND_CHAT]
            self.assertEqual({e.source_player for e in chats}, {1, 2, 3, 4})
            self.assertTrue(all("[KWATERMISTRZ P2 - GOTOWY!]" in e.message and "(4,164)" in e.message for e in chats))

        # 2. Skalowanie wylomow saperskich F9 i F12 (-2..+2) + deaktywacja po zburzeniu G2_Snipers
        breach_specs = [
            ("03_W09_Forest_Breach_North_Warn", [(SIEGE_ONAGER_ID, 2), (UnitInfo.HALBERDIER.ID, 8)]),
            ("03_W09_Forest_Breach_North_Execute", [(SIEGE_ONAGER_ID, 2), (UnitInfo.HALBERDIER.ID, 14), (UnitInfo.ELITE_JANISSARY.ID, 8)]),
            ("03_W12_Forest_Breach_East_Warn", [(SIEGE_ONAGER_ID, 2), (UnitInfo.HALBERDIER.ID, 10)]),
            ("03_W12_Forest_Breach_East_Execute", [(SIEGE_ONAGER_ID, 2), (UnitInfo.HALBERDIER.ID, 16), (UnitInfo.ARBALESTER.ID, 12)]),
        ]
        diff_tags = {-2: "M2", -1: "M1", 0: "0", 1: "P1", 2: "P2"}
        deact_g2_s = {e.trigger_id for e in self.t_map["05_Settlement_Destroyed_G2_Snipers"].effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER}

        for prefix, base_comp in breach_specs:
            t_parent = self.t_map[prefix]
            parent_unit_creates = [
                e for e in t_parent.effects
                if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id not in (FLARE_UNIT_ID, TEMP_MAP_REVEAL_ID)
            ]
            self.assertEqual(len(parent_unit_creates), 0, f"{prefix} powinien delegowac spawn do wariantow _Diff_*!")

            variant_ids = set()
            for lvl, tag in diff_tags.items():
                v_name = f"{prefix}_Diff_{tag}"
                self.assertIn(v_name, self.t_map)
                t_v = self.t_map[v_name]
                variant_ids.add(t_v.trigger_id)
                self.assertEqual((t_v.enabled, t_v.looping), (0, 0))
                self.assertEqual(t_v.conditions[0].condition_type, ConditionId.TRIGGER_ACTIVE)
                self.assertEqual(t_v.conditions[0].trigger_id, self.t_map[f"State_Diff_Lvl_{tag}"].trigger_id)
                self.assertIn(t_v.trigger_id, deact_g2_s)

                expected_counts: dict[int, int] = {}
                for u_id, cnt in scale_comp_for_level(base_comp, lvl):
                    expected_counts[u_id] = expected_counts.get(u_id, 0) + cnt
                actual_counts: dict[int, int] = {}
                for e in t_v.effects:
                    if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.SIX.value:
                        actual_counts[e.object_list_unit_id] = actual_counts.get(e.object_list_unit_id, 0) + 1
                self.assertEqual(actual_counts, expected_counts, f"Zle skalowanie w {v_name}!")

            self.assertEqual(
                {e.trigger_id for e in t_parent.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER},
                variant_ids,
            )
            for tag in diff_tags.values():
                t_v = self.t_map[f"{prefix}_Diff_{tag}"]
                self.assertEqual(
                    {e.trigger_id for e in t_v.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER},
                    variant_ids,
                )

        # 3. Przesuniecie 3. Rajdu Handlowego z F12 na F13
        wave_map = {w.wave_num: w for w in get_wave_definitions()}
        self.assertEqual(wave_map[12].wave_title, "Fala 12/14 (76:00 - Late Imperial + PRZEBICIE PRZEZ LAS!)")
        self.assertEqual(wave_map[13].wave_title, "Fala 13/14 (84:00 - STRAZ PRZEDNIA TYTANOW + ATAK NA TRADE LINE!)")
        t_w12_e = self.t_map["03_W12_G3_East_Diff_0"]
        t_w13_e = self.t_map["03_W13_G3_East_Diff_0"]
        self.assertEqual(len([e for e in t_w12_e.effects if e.effect_type == EffectId.ATTACK_MOVE]), 1)
        self.assertEqual(len([e for e in t_w13_e.effects if e.effect_type == EffectId.ATTACK_MOVE]), 2)
        w13_trade_creates = [
            e for e in t_w13_e.effects
            if e.effect_type == EffectId.CREATE_OBJECT
            and e.object_list_unit_id not in (FLARE_UNIT_ID, TEMP_MAP_REVEAL_ID)
            and e.location_x >= 157 and e.location_y >= 175
        ]
        self.assertEqual(len(w13_trade_creates), 39)
        self.assertEqual([e.object_list_unit_id for e in w13_trade_creates].count(UnitInfo.SIEGE_RAM.ID), 3)
        self.assertEqual([e.object_list_unit_id for e in w13_trade_creates].count(UnitInfo.PALADIN.ID), 18)
        self.assertEqual([e.object_list_unit_id for e in w13_trade_creates].count(UnitInfo.HEAVY_CAVALRY_ARCHER.ID), 18)

        # 4. Separacja timerow 02e (start w 11s -> 11+17k), 01d-01f (533, 1103, 2093) i 04c/04e (2118, 3318)
        t_02e = self.t_map["02e_Push_Gate_Units_Deep_Into_Base"]
        t_02e_start = self.t_map["02e_Start_Push_Loop_At_11s"]
        self.assertEqual((t_02e.enabled, t_02e.looping, t_02e.conditions[0].timer), (0, 1, 17))
        self.assertEqual((t_02e_start.enabled, t_02e_start.looping, t_02e_start.conditions[0].timer), (1, 0, 11))
        self.assertEqual(
            {e.trigger_id for e in t_02e_start.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER},
            {t_02e.trigger_id},
        )
        self.assertEqual(self.t_map["01d_AI_Techs_Feudal_8m30s"].conditions[0].timer, 533)
        self.assertEqual(self.t_map["01e_AI_Techs_Castle_18m"].conditions[0].timer, 1103)
        self.assertEqual(self.t_map["01f_AI_Techs_Imperial_34m30s"].conditions[0].timer, 2093)
        self.assertEqual(self.t_map["04c_Enable_LateGame_Escalation_At_45m"].conditions[0].timer, 2118)
        self.assertEqual(self.t_map["04e_Enable_Endgame_Escalation_At_55m"].conditions[0].timer, 3318)

        # 5. Boss Fight: czyszczenie aury Imama, oslabienie Furii P8 (-42 HP, -4 Atk) oraz strefa Sloni (15..140, 85..185)
        t_clear_shield = self.t_map["07a_Reset_Mage_Shield_If_Active"]
        t_07a = self.t_map["07a_All_Settlements_Destroyed_Boss_Warning"]
        t_02d = self.t_map["02d_Mage_Global_Horde_Shield_Off"]
        self.assertLess(t_clear_shield.trigger_id, t_07a.trigger_id)
        self.assertEqual((t_clear_shield.enabled, t_clear_shield.looping), (1, 0))
        self.assertEqual(len([c for c in t_clear_shield.conditions if c.condition_type == ConditionId.DESTROY_OBJECT]), 6)
        self.assertTrue(any(c.condition_type == ConditionId.TRIGGER_ACTIVE and c.trigger_id == t_02d.trigger_id for c in t_clear_shield.conditions))

        expected_shielded = {u_id for u_id, spec in ENEMY_UNIT_REGISTRY.items() if spec.receives_mage_shield}
        shield_clear_mods = [e for e in t_clear_shield.effects if e.effect_type == EffectId.MODIFY_ATTRIBUTE]
        self.assertEqual({e.source_player for e in shield_clear_mods}, {PlayerId.SEVEN.value})
        self.assertEqual({e.object_list_unit_id for e in shield_clear_mods}, expected_shielded)
        self.assertTrue(all(e.operation == Operation.SUBTRACT.value for e in shield_clear_mods))

        deact_07a = {e.trigger_id for e in t_07a.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER}
        for aura_name in (
            "07a_Reset_Mage_Shield_If_Active",
            "02a_Mage_Global_Horde_Shield_On",
            "02b_Mage_AoE_Heal_Pulse_3s",
            "02c_Mage_Visual_Flare_Beacon_8s",
            "02d_Mage_Global_Horde_Shield_Off",
        ):
            self.assertIn(self.t_map[aura_name].trigger_id, deact_07a, f"07a nie dezaktywuje {aura_name}!")

        p8_hp_subs = [
            e for e in t_07a.effects
            if e.effect_type == EffectId.MODIFY_ATTRIBUTE
            and e.source_player == PlayerId.EIGHT.value
            and e.object_attributes == ATTR_HIT_POINTS
            and e.operation == Operation.SUBTRACT.value
        ]
        p8_atk_subs = [
            e for e in t_07a.effects
            if e.effect_type == EffectId.MODIFY_ATTRIBUTE
            and e.source_player == PlayerId.EIGHT.value
            and e.object_attributes == ATTR_ATTACK
            and e.operation == Operation.SUBTRACT.value
        ]
        self.assertEqual({e.object_list_unit_id for e in p8_hp_subs}, {u for u, s in ENEMY_UNIT_REGISTRY.items() if s.scales_hp})
        self.assertEqual({e.object_list_unit_id for e in p8_atk_subs}, {u for u, s in ENEMY_UNIT_REGISTRY.items() if s.attack_class is not None})
        self.assertTrue(all(e.quantity == 42 for e in p8_hp_subs))
        for e in p8_atk_subs:
            val = e.armour_attack_quantity if e.armour_attack_quantity is not None else (e.quantity % 65536)
            self.assertEqual(val, 4)

        for boss_tr_name in ("07b_Boss_Elephant_Guard_Heal", "07b_Boss_Elephants_Slain_Disable_Heal"):
            cond_ele = next(
                c for c in self.t_map[boss_tr_name].conditions
                if c.condition_type == ConditionId.OBJECTS_IN_AREA and c.object_list == ELITE_BATTLE_ELEPHANT_ID
            )
            self.assertEqual((cond_ele.area_x1, cond_ele.area_y1, cond_ele.area_x2, cond_ele.area_y2), (15, 85, 140, 185))


class TestMultiPlayerVariants3PAnd2P(unittest.TestCase):
    """Testy wariantow 3P i 2P (v7.1.0 / Etap R17): konfiguracja, pasywne garnizony AI, skalowanie i bezpieczenstwo geometryczne."""

    @classmethod
    def setUpClass(cls):
        cls.scenarios = {
            3: get_compiled_variant_scenario(3),
            2: get_compiled_variant_scenario(2),
        }

    def test_variant_profiles_and_roundtrip_files(self):
        """Sprawdza definicje VARIANT_PROFILES, wygenerowane pliki _3P/_2P oraz opisy wariantowe w grze i TL;DR."""
        self.assertEqual(set(VARIANT_PROFILES.keys()), {4, 3, 2})
        self.assertEqual(OUTPUT_SCENARIOS[4], OUTPUT_SCENARIO)
        self.assertEqual(OUTPUT_SCENARIOS[3], OUTPUT_SCENARIO_3P)
        self.assertEqual(OUTPUT_SCENARIOS[2], OUTPUT_SCENARIO_2P)

        p4 = VARIANT_PROFILES[4]
        self.assertEqual((p4.horde_scale, p4.pop_cap, p4.extra_start_vills, p4.eco_reward_mult), (1.0, 250, 0, 1.0))
        self.assertEqual((p4.q2_shield_heal, p4.boss_regen_per_3s), (400, 180))

        p3 = VARIANT_PROFILES[3]
        self.assertEqual(p3.human_players, (PlayerId.ONE, PlayerId.TWO, PlayerId.THREE))
        self.assertEqual(p3.ally_players, (PlayerId.FOUR,))
        self.assertEqual((p3.citadel_owner, p3.qm_owner, p3.q1_owner), (PlayerId.FOUR, PlayerId.TWO, PlayerId.TWO))
        self.assertEqual((p3.horde_scale, p3.pop_cap, p3.extra_start_vills, p3.eco_reward_mult), (0.92, 260, 1, 1.10))
        self.assertEqual((p3.q2_shield_heal, p3.boss_regen_per_3s), (300, 135))

        p2 = VARIANT_PROFILES[2]
        self.assertEqual(p2.human_players, (PlayerId.ONE, PlayerId.TWO))
        self.assertEqual(p2.ally_players, (PlayerId.THREE, PlayerId.FOUR))
        self.assertEqual((p2.citadel_owner, p2.qm_owner, p2.q1_owner), (PlayerId.FOUR, PlayerId.TWO, PlayerId.TWO))
        self.assertEqual((p2.horde_scale, p2.pop_cap, p2.extra_start_vills, p2.eco_reward_mult), (0.68, 325, 2, 1.30))
        self.assertEqual((p2.q2_shield_heal, p2.boss_regen_per_3s), (220, 100))

        for p_cnt in (3, 2):
            out_path = OUTPUT_SCENARIOS[p_cnt]
            self.assertTrue(out_path.exists(), f"Brak wygenerowanego pliku dla {p_cnt}P: {out_path}")
            self.assertGreater(out_path.stat().st_size, 100_000)

            sc = self.scenarios[p_cnt]
            mm_msg = sc.message_manager
            self.assertTrue(mm_msg.instructions.startswith(f"KRONIKI RUBIEZY: HORDA I EKSPEDYCJE (v7.3.0 - {p_cnt}P Co-op)"))
            self.assertTrue(mm_msg.hints.startswith("TL;DR (NAJWAZNIEJSZE ZASADY W 30 SEKUND):"))

            t_map = {t.name: t for t in sc.trigger_manager.triggers}
            self.assertIn("Cytadeli Sojusznika P4", t_map["00_TLDR_Modal_1_Cel"].short_description)
            self.assertIn(f"ROLE GRACZY ({p_cnt}P):", t_map["00_TLDR_Modal_2_Role"].short_description)

            with tempfile.TemporaryDirectory() as tmp_dir:
                custom_path = Path(tmp_dir) / f"roundtrip_{p_cnt}p.aoe2scenario"
                ret_path = build_horde_scenario(player_count=p_cnt, output_path=custom_path)
                self.assertEqual(ret_path, custom_path)
                reloaded = AoE2DEScenario.from_file(str(custom_path))
                self.assertEqual(len(reloaded.trigger_manager.triggers), len(sc.trigger_manager.triggers))
                self.assertEqual(
                    [len(u_list) for u_list in reloaded.unit_manager.units],
                    [len(u_list) for u_list in sc.unit_manager.units],
                )

    def test_variant_players_passive_ai_pop_cap_and_buildings(self):
        """Weryfikuje role graczy, pasywne NoneAi dla wolnych slotow, brak TC u sojusznikow, Market P4, Zamek P3 (2P) i bonus pop_cap."""
        for p_cnt in (3, 2):
            sc = self.scenarios[p_cnt]
            profile = VARIANT_PROFILES[p_cnt]
            pm = sc.player_manager
            um = sc.unit_manager
            t_map = {t.name: t for t in sc.trigger_manager.triggers}

            self.assertEqual(pm.active_players, 8)
            for h_p in profile.human_players:
                p = pm.players[h_p]
                self.assertTrue(bool(p.human))
                self.assertFalse(bool(p.lock_civ))
                self.assertTrue(bool(p.allied_victory))

                p_units = um.units[h_p.value]
                tcs = [u for u in p_units if u.unit_const == BuildingInfo.TOWN_CENTER.ID]
                houses = [u for u in p_units if u.unit_const == BuildingInfo.HOUSE.ID]
                vills = [u for u in p_units if u.unit_const == UnitInfo.VILLAGER_MALE.ID]
                scouts = [u for u in p_units if u.unit_const == UnitInfo.SCOUT_CAVALRY.ID]
                self.assertEqual(len(tcs), 1)
                self.assertEqual(len(houses), BALANCE["human_start_houses"])
                self.assertEqual(len(vills), 6 + profile.extra_start_vills)
                self.assertEqual(len(scouts), 1)
                if h_p == PlayerId.TWO:
                    self.assertEqual((int(tcs[0].x), int(tcs[0].y)), (76, 166))

            for a_p in profile.ally_players:
                p = pm.players[a_p]
                self.assertFalse(bool(p.human))
                self.assertEqual(p.ai_type, 2, f"P{a_p.value} w {p_cnt}P musi miec AiType.NONE (2)!")
                self.assertTrue(bool(p.lock_personality))
                self.assertTrue(bool(p.lock_civ))
                self.assertEqual(p.starting_age, 4)
                self.assertTrue(bool(p.allied_victory))
                self.assertEqual((p.food, p.wood, p.gold, p.stone), (0, 0, 0, 0))

                a_units = um.units[a_p.value]
                self.assertEqual([u for u in a_units if u.unit_const == BuildingInfo.TOWN_CENTER.ID], [])
                self.assertEqual(
                    [u for u in a_units if u.unit_const in (UnitInfo.VILLAGER_MALE.ID, UnitInfo.VILLAGER_FEMALE.ID)],
                    [],
                )

            p4_units = um.units[PlayerId.FOUR.value]
            p4_feitorias = [u for u in p4_units if u.unit_const == FEITORIA_ID]
            p4_markets = [u for u in p4_units if u.unit_const == BuildingInfo.MARKET.ID]
            self.assertEqual(len(p4_feitorias), 1)
            self.assertEqual((int(p4_feitorias[0].x), int(p4_feitorias[0].y)), (54, 146))
            self.assertEqual(len(p4_markets), 1)
            self.assertEqual((int(p4_markets[0].x), int(p4_markets[0].y)), (46, 148))

            p2_gates = [u for u in um.units[PlayerId.TWO.value] if u.unit_const == PALISADE_GATE_NW_SE_ID]
            self.assertEqual({(int(u.x), int(u.y)) for u in p2_gates}, {(104, 162), (104, 193)})

            p3_units = um.units[PlayerId.THREE.value]
            p3_castles = [u for u in p3_units if u.unit_const == BuildingInfo.CASTLE.ID]
            p3_towers = [u for u in p3_units if u.unit_const == BuildingInfo.GUARD_TOWER.ID]
            self.assertEqual(len(p3_towers), 2)
            if p_cnt == 2:
                self.assertEqual(len(p3_castles), 1)
                self.assertEqual((int(p3_castles[0].x), int(p3_castles[0].y)), (48, 110))
            else:
                self.assertEqual(len(p3_castles), 0)

            t_01 = t_map["01_Init_Diplomacy_And_Cartography"]
            exp_start_bonus = profile.pop_cap - 250
            for h_p in profile.human_players:
                pop_adds = [
                    e.quantity for e in t_01.effects
                    if e.effect_type == EffectId.MODIFY_RESOURCE
                    and e.source_player == h_p.value
                    and e.tribute_list == RES_BONUS_POP_CAP
                ]
                self.assertEqual(pop_adds, [exp_start_bonus])

            p4_pop_adds = [
                e.quantity for e in t_01.effects
                if e.effect_type == EffectId.MODIFY_RESOURCE
                and e.source_player == PlayerId.FOUR.value
                and e.tribute_list == RES_BONUS_POP_CAP
            ]
            self.assertEqual(p4_pop_adds, [20])

            t_q1 = t_map["06_Quest1_Build_Trade_Wall_And_Pop"]
            q1_walls = [e for e in t_q1.effects if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == BuildingInfo.FORTIFIED_WALL.ID]
            q1_market = [e for e in t_q1.effects if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == BuildingInfo.MARKET.ID]
            self.assertEqual({e.source_player for e in q1_walls}, {PlayerId.TWO.value})
            self.assertEqual([e.source_player for e in q1_market], [PlayerId.FOUR.value])

            t_q2 = t_map["06_Quest2_Sniper_Cliff_Buff"]
            q2_bc = [e for e in t_q2.effects if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == UnitInfo.BOMBARD_CANNON.ID]
            expected_q2_owner = PlayerId.THREE.value if p_cnt == 3 else PlayerId.ONE.value
            self.assertEqual({e.source_player for e in q2_bc}, {expected_q2_owner})

            t_lose = t_map["08_Defeat_Citadel_Lost"]
            self.assertEqual(t_lose.conditions[0].unit_object, p4_feitorias[0].reference_id)
            t_win = t_map["07d_Victory_Final_Boss_Defeated"]
            win_players = {e.source_player for e in t_win.effects if e.effect_type == EffectId.DECLARE_VICTORY and e.enabled == 1}
            self.assertEqual(win_players, {1, 2, 3, 4})

    def test_allied_passive_garrison_triggers_3p_and_2p(self):
        """Weryfikuje pasywne garnizony sojusznicze P4 (3P/2P) i P3 (2P), ich timery, limity, awans w 35m oraz porzadek Sanktuarium."""
        expected_ally_techs = {
            "01d_AI_Techs_Feudal_8m30s": {TECH_FORGING, TECH_SCALE_MAIL, TECH_FLETCHING, TECH_PIKEMAN, TECH_CROSSBOWMAN},
            "01e_AI_Techs_Castle_18m": {TECH_IRON_CASTING, TECH_CHAIN_MAIL, TECH_SQUIRES, TECH_BODKIN_ARROW, TECH_BALLISTICS, TECH_FAITH},
            "01f_AI_Techs_Imperial_34m30s": {
                TECH_IMPERIAL_AGE, TECH_BLAST_FURNACE, TECH_PLATE_MAIL, TECH_BRACER,
                TECH_CHEMISTRY, TECH_ARCHITECTURE, TECH_HALBERDIER, TECH_ARBALESTER, TECH_KEEP,
            },
        }

        for p_cnt in (3, 2):
            sc = self.scenarios[p_cnt]
            profile = VARIANT_PROFILES[p_cnt]
            t_map = {t.name: t for t in sc.trigger_manager.triggers}

            # Topologia 09_Diff_* zachowana w obu wariantach
            self.assertLess(t_map["09_Diff_Up_P1_to_P2"].trigger_id, t_map["09_Diff_Up_0_to_P1"].trigger_id)
            self.assertLess(t_map["09_Diff_Up_0_to_P1"].trigger_id, t_map["09_Diff_Up_M1_to_0"].trigger_id)
            self.assertLess(t_map["09_Diff_Up_M1_to_0"].trigger_id, t_map["09_Diff_Up_M2_to_M1"].trigger_id)
            self.assertLess(t_map["09_Diff_Down_M1_to_M2"].trigger_id, t_map["09_Diff_Down_0_to_M1"].trigger_id)
            self.assertLess(t_map["09_Diff_Down_0_to_M1"].trigger_id, t_map["09_Diff_Down_P1_to_0"].trigger_id)
            self.assertLess(t_map["09_Diff_Down_P1_to_0"].trigger_id, t_map["09_Diff_Down_P2_to_P1"].trigger_id)

            # P4 Straz Cytadeli (w 3P i 2P)
            self.assertIn("06f_Ally_P4_Citadel_Start_853s", t_map)
            self.assertIn("06f_Ally_P4_Citadel_Guard_Early_360s", t_map)
            self.assertIn("06f_Ally_P4_Citadel_Upgrade_Imp_35m", t_map)
            self.assertIn("06f_Ally_P4_Citadel_Guard_Imp_360s", t_map)
            self.assertIn("06f_Ally_Contain_Inside_Fortress", t_map)

            t_p4_start = t_map["06f_Ally_P4_Citadel_Start_853s"]
            t_p4_early = t_map["06f_Ally_P4_Citadel_Guard_Early_360s"]
            t_p4_up = t_map["06f_Ally_P4_Citadel_Upgrade_Imp_35m"]
            t_p4_imp = t_map["06f_Ally_P4_Citadel_Guard_Imp_360s"]

            self.assertEqual(t_p4_start.conditions[0].timer, 853)
            self.assertEqual((t_p4_early.enabled, t_p4_early.looping), (0, 1))
            self.assertEqual(t_p4_up.conditions[0].timer, 2107)
            self.assertEqual((t_p4_imp.enabled, t_p4_imp.looping), (0, 1))
            self.assertIn(t_p4_early.trigger_id, {e.trigger_id for e in t_p4_up.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER})
            self.assertIn(t_p4_imp.trigger_id, {e.trigger_id for e in t_p4_up.effects if e.effect_type == EffectId.ACTIVATE_TRIGGER})

            for loop_tr, exp_units in (
                (t_p4_early, [UnitInfo.PIKEMAN.ID, UnitInfo.PIKEMAN.ID, UnitInfo.CROSSBOWMAN.ID, UnitInfo.CROSSBOWMAN.ID]),
                (t_p4_imp, [UnitInfo.HALBERDIER.ID, UnitInfo.HALBERDIER.ID, UnitInfo.ARBALESTER.ID, UnitInfo.ARBALESTER.ID]),
            ):
                oia = next(c for c in loop_tr.conditions if c.condition_type == ConditionId.OBJECTS_IN_AREA)
                self.assertEqual(oia.source_player, PlayerId.FOUR.value)
                self.assertEqual(oia.object_type, ObjectType.MILITARY.value)
                self.assertEqual(oia.inverted, 1)
                self.assertEqual(oia.quantity, profile.p4_citadel_guard_cap)
                self.assertEqual((oia.area_x1, oia.area_y1, oia.area_x2, oia.area_y2), (30, 125, 80, 170))
                creates = [e for e in loop_tr.effects if e.effect_type == EffectId.CREATE_OBJECT]
                self.assertEqual([e.object_list_unit_id for e in creates], exp_units)
                self.assertEqual({(e.location_x, e.location_y) for e in creates}, {(52, 152), (53, 152), (54, 152), (55, 152)})

            # P3 Garnizon Polnocny (tylko 2P)
            if p_cnt == 3:
                self.assertNotIn("06f_Ally_P3_North_Start_733s", t_map)
            else:
                self.assertIn("06f_Ally_P3_North_Start_733s", t_map)
                t_p3_start = t_map["06f_Ally_P3_North_Start_733s"]
                t_p3_early = t_map["06f_Ally_P3_North_Guard_Early_300s"]
                t_p3_up = t_map["06f_Ally_P3_North_Upgrade_Imp_35m"]
                t_p3_imp = t_map["06f_Ally_P3_North_Guard_Imp_300s"]

                self.assertEqual(t_p3_start.conditions[0].timer, 733)
                self.assertEqual(t_p3_up.conditions[0].timer, 2105)
                for loop_tr, exp_units in (
                    (t_p3_early, [UnitInfo.PIKEMAN.ID] * 3 + [UnitInfo.CROSSBOWMAN.ID] * 3),
                    (t_p3_imp, [UnitInfo.HALBERDIER.ID] * 3 + [UnitInfo.ARBALESTER.ID] * 3),
                ):
                    oia = next(c for c in loop_tr.conditions if c.condition_type == ConditionId.OBJECTS_IN_AREA)
                    self.assertEqual(oia.source_player, PlayerId.THREE.value)
                    self.assertEqual(oia.object_type, ObjectType.MILITARY.value)
                    self.assertEqual(oia.inverted, 1)
                    self.assertEqual(oia.quantity, profile.p3_north_guard_cap)
                    self.assertEqual((oia.area_x1, oia.area_y1, oia.area_x2, oia.area_y2), (15, 95, 75, 140))
                    creates = [e for e in loop_tr.effects if e.effect_type == EffectId.CREATE_OBJECT]
                    self.assertEqual([e.object_list_unit_id for e in creates], exp_units)
                    self.assertEqual(len({(e.location_x, e.location_y) for e in creates}), 6)

            # Technologie obronne dla ally_players w 01_Init oraz 01d-01f przed MODIFY_ATTRIBUTE
            t_01 = t_map["01_Init_Diplomacy_And_Cartography"]
            for a_p in profile.ally_players:
                researched_01 = {
                    e.technology for e in t_01.effects
                    if e.effect_type == EffectId.RESEARCH_TECHNOLOGY and e.source_player == a_p.value
                }
                self.assertTrue({TECH_MASONRY, TECH_MURDER_HOLES}.issubset(researched_01))
            for t_name, exp_techs in expected_ally_techs.items():
                tr = t_map[t_name]
                last_tech_idx = max(i for i, e in enumerate(tr.effects) if e.effect_type == EffectId.RESEARCH_TECHNOLOGY)
                first_mod_idx = min(i for i, e in enumerate(tr.effects) if e.effect_type == EffectId.MODIFY_ATTRIBUTE)
                self.assertGreater(first_mod_idx, last_tech_idx)
                for a_p in profile.ally_players:
                    researched = {
                        e.technology for e in tr.effects
                        if e.effect_type == EffectId.RESEARCH_TECHNOLOGY and e.source_player == a_p.value
                    }
                    self.assertEqual(researched, exp_techs)

    def test_variant_scaling_jackal_targets_bfs_and_collision_safety(self):
        """Weryfikuje skalowanie fal/nagrod/Bossa, cele Szakali wylacznie na ludzkich TC, rozlacznosc PoI, BFS komnat oraz 0 kolizji w 3P i 2P."""
        for p_cnt in (3, 2):
            sc = self.scenarios[p_cnt]
            profile = VARIANT_PROFILES[p_cnt]
            triggers = sc.trigger_manager.triggers
            t_map = {t.name: t for t in triggers}
            um = sc.unit_manager
            mm = sc.map_manager

            # 1. Skalowanie Q2, Bossa i nagrod eko
            q2_heal = next(e for e in t_map["06_Quest2_Shield_Loop"].effects if e.effect_type == EffectId.HEAL_OBJECT)
            self.assertEqual(q2_heal.quantity, profile.q2_shield_heal)

            boss_heal = next(e for e in t_map["07b_Boss_Elephant_Guard_Heal"].effects if e.effect_type == EffectId.HEAL_OBJECT)
            self.assertEqual(boss_heal.quantity, profile.boss_regen_per_3s)

            boss_p8 = [
                e.object_list_unit_id for e in t_map["07b_Spawn_Final_Boss_Wave"].effects
                if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.EIGHT.value
            ]
            self.assertEqual(boss_p8.count(FINAL_BOSS_HERO_ID), 1)

            t_q3_tr = t_map["06b_Quest3_Passive_Resource_Trickle"]
            self.assertEqual(
                [e.quantity for e in t_q3_tr.effects if e.tribute_list == RES_GOLD],
                [scale_eco_reward(BALANCE["quest3_trickle"]["gold"], profile.eco_reward_mult)] * p_cnt,
            )

            # Przykladowa fala W07 G3_North Diff_0 przeskalowana przez horde_scale
            w7_def = next(w for w in get_wave_definitions() if w.wave_num == 7)
            exp_w7_g3n = scale_comp_by_factor(w7_def.g3_north, profile.horde_scale)
            act_w7_g3n = [
                e for e in t_map["03_W07_G3_North_Diff_0"].effects
                if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.EIGHT.value
            ]
            self.assertEqual(len(act_w7_g3n), sum(cnt for _, cnt in exp_w7_g3n))

            # 2. Rotacja celow Szakali ograniczona do istniejacych TC ludzi
            allowed_jackal_targets = {(76, 120), (76, 170)}
            if p_cnt == 3:
                allowed_jackal_targets.add((32, 118))

            jackal_move_targets = set()
            for tr in triggers:
                if tr.name.startswith("03_W") or tr.name.startswith("03_Endless"):
                    for eff in tr.effects:
                        if (
                            eff.effect_type == EffectId.TASK_OBJECT
                            and eff.source_player == PlayerId.SEVEN.value
                            and eff.action_type == ActionType.MOVE.value
                        ):
                            jackal_move_targets.add((eff.location_x, eff.location_y))

            self.assertEqual(jackal_move_targets, allowed_jackal_targets)

            # 3. Rozlacznosc PoI (3 * p_cnt) vs detektory garnizonow (10 * p_cnt)
            poi_triggers = [tr for tr in triggers if tr.name.startswith("06e_PoI")]
            garrison_detectors = [tr for tr in triggers if tr.name.startswith("Garrison_Detect_")]
            self.assertEqual(len(poi_triggers), 3 * p_cnt)
            self.assertEqual(len(garrison_detectors), 10 * p_cnt)
            for p_tr in poi_triggers:
                pc = p_tr.conditions[0]
                px1, py1, px2, py2 = pc.area_x1, pc.area_y1, pc.area_x2, pc.area_y2
                for g_tr in garrison_detectors:
                    gc = g_tr.conditions[0]
                    gx1, gy1, gx2, gy2 = gc.area_x1, gc.area_y1, gc.area_x2, gc.area_y2
                    overlaps = not (px2 < gx1 or gx2 < px1 or py2 < gy1 or gy2 < py1)
                    self.assertFalse(overlaps)

            # 4. 8-kierunkowy BFS komnat (4, 138) i (4, 164)
            gaia_units = um.units[PlayerId.GAIA.value]
            blocking_single_ids = {
                ROCK_CLIFF_ID, TREE_OAK_ID, TREE_PINE_ID,
                BuildingInfo.FORTIFIED_WALL.ID, FORTIFIED_PALISADE_ID, BuildingInfo.OUTPOST.ID,
            }
            blocking_box_sizes = {
                FEITORIA_ID: 5, BuildingInfo.TOWN_CENTER.ID: 4, BuildingInfo.MARKET.ID: 4,
                BuildingInfo.CASTLE.ID: 4, BuildingInfo.UNIVERSITY.ID: 4, KREPOST_ID: 4,
                BuildingInfo.BARRACKS.ID: 3, BuildingInfo.STABLE.ID: 3, BuildingInfo.ARCHERY_RANGE.ID: 3,
                BuildingInfo.SIEGE_WORKSHOP.ID: 3, BuildingInfo.MONASTERY.ID: 3,
                BuildingInfo.HOUSE.ID: 2, BuildingInfo.GUARD_TOWER.ID: 2, BuildingInfo.KEEP.ID: 2,
                BuildingInfo.BOMBARD_TOWER.ID: 2,
            }
            blocked_tiles: set[tuple[int, int]] = set()
            water_tiles = {
                (x, y) for x in range(MAP_SIZE) for y in range(MAP_SIZE)
                if mm.get_tile(x, y).terrain_id == TERRAIN_WATER
            }
            building_tiles: set[tuple[int, int]] = set()
            gate_ids = {PALISADE_GATE_NW_SE_ID, PALISADE_GATE_SW_NE_ID}

            for p_idx in range(9):
                for u in um.units[p_idx]:
                    if u.unit_const in blocking_single_ids:
                        blocked_tiles.add((int(u.x), int(u.y)))
                    if u.unit_const in blocking_box_sizes:
                        sz = blocking_box_sizes[u.unit_const]
                        half = sz // 2
                        cx, cy = int(u.x), int(u.y)
                        tiles = (
                            [(x, y) for x in range(cx - half, cx + half) for y in range(cy - half, cy + half)]
                            if sz % 2 == 0
                            else [(x, y) for x in range(cx - half, cx + half + 1) for y in range(cy - half, cy + half + 1)]
                        )
                        for tx, ty in tiles:
                            blocked_tiles.add((tx, ty))
                            self.assertNotIn((tx, ty), water_tiles)
                            self.assertNotIn((tx, ty), building_tiles)
                            building_tiles.add((tx, ty))
                    elif u.unit_const in gate_ids:
                        cx, cy = int(u.x), int(u.y)
                        tiles = [(x, cy) for x in range(cx - 2, cx + 2)] if u.x % 1 == 0.0 else [(cx, y) for y in range(cy - 2, cy + 2)]
                        for tx, ty in tiles:
                            self.assertNotIn((tx, ty), water_tiles)
                            self.assertNotIn((tx, ty), building_tiles)
                            building_tiles.add((tx, ty))

            for center_pos, cy in (((4, 138), 138), ((4, 164), 164)):
                expected_interior = {(x, y) for x in range(2, 7) for y in range(cy - 4, cy + 5)}
                visited = {center_pos}
                q = deque([center_pos])
                while q:
                    x, y = q.popleft()
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            if dx == 0 and dy == 0:
                                continue
                            nx, ny = x + dx, y + dy
                            if 0 <= nx < MAP_SIZE and 0 <= ny < MAP_SIZE and (nx, ny) not in blocked_tiles and (nx, ny) not in visited:
                                visited.add((nx, ny))
                                q.append((nx, ny))
                                self.assertLessEqual(len(visited), 200)
                self.assertEqual(visited, expected_interior)

            # 5. Zero kolizji CREATE_OBJECT z woda, budynkami i trwalymi drzewami
            n_rem = {
                eff.selected_object_ids[0]
                for eff in t_map["03_W09_Forest_Breach_North_Execute"].effects
                if eff.effect_type == EffectId.REMOVE_OBJECT and eff.selected_object_ids
            }
            e_rem = {
                eff.selected_object_ids[0]
                for eff in t_map["03_W12_Forest_Breach_East_Execute"].effects
                if eff.effect_type == EffectId.REMOVE_OBJECT and eff.selected_object_ids
            }
            permanent_trees = {
                (int(u.x), int(u.y))
                for u in gaia_units
                if u.unit_const in (TREE_OAK_ID, TREE_PINE_ID) and u.reference_id not in (n_rem | e_rem)
            }
            q1_bldg_ids = {
                BuildingInfo.FORTIFIED_WALL.ID, BuildingInfo.KEEP.ID,
                BuildingInfo.MARKET.ID, BuildingInfo.MONASTERY.ID,
            }
            for tr in triggers:
                for eff in tr.effects:
                    if eff.effect_type == EffectId.CREATE_OBJECT:
                        ux, uy = eff.location_x, eff.location_y
                        self.assertNotIn((ux, uy), water_tiles)
                        if (
                            eff.object_list_unit_id not in q1_bldg_ids
                            and eff.object_list_unit_id not in (FLARE_UNIT_ID, TEMP_MAP_REVEAL_ID, MAP_REVEALER_ID)
                            and not (tr.name == "06_Quest4_Stage1_Altar_Broken" and eff.object_list_unit_id == RELIC_ID)
                        ):
                            self.assertNotIn((ux, uy), building_tiles, f"{p_cnt}P {tr.name} spawnuje na budynku ({ux}, {uy})!")
                            self.assertNotIn((ux, uy), permanent_trees, f"{p_cnt}P {tr.name} spawnuje na drzewie ({ux}, {uy})!")


class TestR18IntelligenceFrontAndRelief(unittest.TestCase):
    """Testy aktualizacji v7.2.1 (Etap R18 - Wywiad, Front i Odciążenie) we wszystkich 3 wariantach (4P, 3P, 2P)."""

    @classmethod
    def setUpClass(cls):
        cls.scenarios = {
            4: get_compiled_variant_scenario(4),
            3: get_compiled_variant_scenario(3),
            2: get_compiled_variant_scenario(2),
        }

    def test_r18_variables_and_main_thrust_system(self):
        """Weryfikuje zmienne scenariusza, kaskade Chance (T1 < T2 < T3), timery w_sec-83 i 3 koszyki bez Sloni/Mozdzierzy/Imamow w 4P/3P/2P."""
        wave_map = {w.wave_num: w for w in get_wave_definitions()}
        forbidden_units = {ELITE_BATTLE_ELEPHANT_ID, SIEGE_ONAGER_ID, IMAM_UNIT_ID}
        expected_vars = {
            "var_main_thrust",
            "var_thrust_cancelled",
            "var_courier_route",
            "var_gate_tmp",
            "var_gate_north",
            "var_gate_center",
            "var_gate_east",
            "var_settlements_cleared",
        }
        diff_tags = {-2: "M2", -1: "M1", 0: "0", 1: "P1", 2: "P2"}

        for p_cnt in (4, 3, 2):
            sc = self.scenarios[p_cnt]
            profile = VARIANT_PROFILES[p_cnt]
            tm = sc.trigger_manager
            t_map = {t.name: t for t in tm.triggers}

            vars_by_name = {v.name: v.variable_id for v in tm.variables}
            self.assertTrue(expected_vars.issubset(vars_by_name.keys()), f"{p_cnt}P brak zmiennych: {expected_vars - vars_by_name.keys()}")

            # 1-tickowa kaskada w kolejnosci ID: T_Canc < T_North < T_Center < T_East
            t_canc = t_map["03_MT_Roll_Cancelled"]
            t_rn = t_map["03_MT_Roll_North"]
            t_rc = t_map["03_MT_Roll_Center"]
            t_re = t_map["03_MT_Roll_East"]
            self.assertLess(t_canc.trigger_id, t_rn.trigger_id)
            self.assertLess(t_rn.trigger_id, t_rc.trigger_id)
            self.assertLess(t_rc.trigger_id, t_re.trigger_id)

            self.assertTrue(any(c.condition_type == ConditionId.CHANCE and c.quantity == 33 for c in t_rn.conditions))
            self.assertTrue(any(c.condition_type == ConditionId.CHANCE and c.quantity == 50 for c in t_rc.conditions))
            self.assertFalse(any(c.condition_type == ConditionId.CHANCE for c in t_re.conditions))

            # Banery Objectives order=108
            for g_key in ("North", "Center", "East"):
                t_ban = t_map[f"03_MT_Banner_{g_key}"]
                self.assertEqual((t_ban.enabled, t_ban.looping, t_ban.description_order, t_ban.header), (0, 0, 108, 1))
                self.assertIn("[WYWIAD] GLOWNE UDERZENIE", t_ban.short_description)

            # Zegary -83s dla F5-F14 (zero kolizji z :00/:30 i 11+17k)
            for w_num in range(5, 15):
                w_sec = wave_map[w_num].wave_sec
                lead_t = w_sec - 83
                self.assertNotEqual(lead_t % 30, 0)
                self.assertNotEqual((lead_t - 11) % 17, 0)
                tr_roll_clk = t_map[f"03_MT_W{w_num:02d}_Roll_Clock"]
                self.assertEqual((tr_roll_clk.enabled, tr_roll_clk.looping), (1, 0))
                self.assertEqual(tr_roll_clk.conditions[0].timer, lead_t)
                self.assertLess(tr_roll_clk.trigger_id, t_canc.trigger_id)

                tr_spawn_clk = t_map[f"03_MT_W{w_num:02d}_Spawn_Clock"]
                self.assertEqual((tr_spawn_clk.enabled, tr_spawn_clk.looping), (1, 0))
                self.assertEqual(tr_spawn_clk.conditions[0].timer, w_sec)

            # 3 koszyki x 3 bramy x 5 poziomow (wylacznie piechota/lucznicy/jazda)
            t_post = t_map["03_MT_PostSpawn_Reset"]
            for b_key, b_comp in MAIN_THRUST_BASKETS.items():
                self.assertTrue(forbidden_units.isdisjoint({u_id for u_id, _ in b_comp}))
                scaled_base = scale_comp_by_factor(b_comp, profile.horde_scale)
                for g_key in ("North", "Center", "East"):
                    for lvl, tag in diff_tags.items():
                        tr_d = t_map[f"03_MT_{b_key}_{g_key}_Diff_{tag}"]
                        self.assertLess(tr_d.trigger_id, t_post.trigger_id)
                        creates = [
                            e for e in tr_d.effects
                            if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id not in (FLARE_UNIT_ID, TEMP_MAP_REVEAL_ID)
                        ]
                        spawned_ids = {e.object_list_unit_id for e in creates}
                        self.assertTrue(forbidden_units.isdisjoint(spawned_ids), f"{tr_d.name} zawiera zakazana jednostke!")
                        exp_cnt = sum(cnt for _, cnt in scale_comp_for_level(scaled_base, lvl))
                        self.assertEqual(len(creates), exp_cnt)

    def test_r18_khan_courier_registry_routes_and_cancellation(self):
        """Weryfikuje rejestracje RELIC_CART (1304), 01b, 5 epizodow Kuriera i 0 kolizji na wszystkich 3 trasach."""
        c_spec = ENEMY_UNIT_REGISTRY[COURIER_UNIT_ID]
        self.assertEqual(COURIER_UNIT_ID, 1304)
        self.assertEqual(c_spec.base_hp, 250)
        self.assertFalse(c_spec.scales_hp)
        self.assertFalse(c_spec.scales_atk)
        self.assertFalse(c_spec.receives_mage_shield)
        self.assertIsNone(c_spec.attack_class)

        wave_map = {w.wave_num: w for w in get_wave_definitions()}
        p8_camps = [(142, 24), (176, 56), (142, 118)]
        z02e = [(40, 96, 56, 108), (96, 106, 108, 122), (96, 154, 108, 170), (74, 94, 82, 108), (98, 135, 112, 144)]
        imam_box = (92, 96, 128, 132)

        for p_cnt in (4, 3, 2):
            sc = self.scenarios[p_cnt]
            profile = VARIANT_PROFILES[p_cnt]
            t_map = {t.name: t for t in sc.trigger_manager.triggers}
            um = sc.unit_manager
            mm = sc.map_manager
            vars_by_name = {v.name: v.variable_id for v in sc.trigger_manager.variables}

            # Statystyki w 01b
            t_01b = t_map["01b_Apply_Specialized_Unit_Archetypes"]
            c_mods = [
                e for e in t_01b.effects
                if e.effect_type == EffectId.MODIFY_ATTRIBUTE
                and e.source_player == PlayerId.EIGHT.value
                and e.object_list_unit_id == COURIER_UNIT_ID
            ]
            self.assertTrue(any(e.object_attributes == ATTR_HIT_POINTS and e.quantity == 250 for e in c_mods))
            self.assertTrue(any(e.object_attributes == ATTR_HERO_STATUS and e.quantity == 1 for e in c_mods))
            self.assertTrue(any(e.object_attributes == ATTR_MOVEMENT_SPEED and abs(e.quantity - 0.48) < 1e-6 for e in c_mods))

            # Czystosc geometryczna 3 tras Kuriera (0 wody, 0 blokad, 0 smyczy P8, 0 stref 02e, 0 strefy Imama)
            blocked = {
                (x, y)
                for x in range(MAP_SIZE)
                for y in range(MAP_SIZE)
                if mm.get_tile(x, y).terrain_id == TERRAIN_WATER
            }
            for p_idx in range(9):
                for u in um.units[p_idx]:
                    if u.unit_const in (TREE_OAK_ID, TREE_PINE_ID, ROCK_CLIFF_ID):
                        blocked.add((int(u.x), int(u.y)))

            for r_id, pts in COURIER_ROUTES.items():
                for i in range(len(pts) - 1):
                    x1, y1 = pts[i]
                    x2, y2 = pts[i + 1]
                    steps = int(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 * 3) + 1
                    for k in range(steps + 1):
                        t = k / steps
                        rx, ry = round(x1 + (x2 - x1) * t), round(y1 + (y2 - y1) * t)
                        self.assertNotIn((rx, ry), blocked, f"{p_cnt}P Trasa {r_id} koliduje na ({rx}, {ry})!")
                        for cx, cy in p8_camps:
                            self.assertGreater(max(abs(rx - cx), abs(ry - cy)), 20, f"{p_cnt}P Trasa {r_id} wchodzi w smycz P8!")
                        for zx1, zy1, zx2, zy2 in z02e:
                            self.assertFalse(zx1 <= rx <= zx2 and zy1 <= ry <= zy2, f"{p_cnt}P Trasa {r_id} wchodzi w 02e!")
                        self.assertFalse(imam_box[0] <= rx <= imam_box[2] and imam_box[1] <= ry <= imam_box[3], f"{p_cnt}P Trasa {r_id} wchodzi w strefe Imama!")

            # 5 epizodow po F5, F7, F9, F11, F13
            exp_gold = scale_eco_reward(BALANCE["courier_reward_gold"], profile.eco_reward_mult)
            exp_food = scale_eco_reward(BALANCE["courier_reward_food"], profile.eco_reward_mult)
            for w_num in (5, 7, 9, 11, 13):
                prefix = f"06g_Courier_W{w_num:02d}"
                t_start = t_map[f"{prefix}_Start"]
                self.assertEqual(t_start.conditions[0].timer, wave_map[w_num].wave_sec + 47)

                t_r1 = t_map[f"{prefix}_Route_1"]
                t_r2 = t_map[f"{prefix}_Route_2"]
                t_r3 = t_map[f"{prefix}_Route_3"]
                self.assertLess(t_r1.trigger_id, t_r2.trigger_id)
                self.assertLess(t_r2.trigger_id, t_r3.trigger_id)

                for t_r in (t_r1, t_r2, t_r3):
                    move_cmds = [
                        e for e in t_r.effects
                        if e.effect_type == EffectId.TASK_OBJECT and e.action_type == ActionType.MOVE.value
                    ]
                    self.assertGreaterEqual(len(move_cmds), 4)
                    self.assertTrue(all(e.queue_action == 1 for e in move_cmds))

                t_to = t_map[f"{prefix}_Timeout_190s"]
                t_kill = t_map[f"{prefix}_Killed"]
                self.assertEqual(t_to.conditions[0].timer, 190)
                for r_id in (1, 2, 3):
                    t_reach = t_map[f"{prefix}_Reached_{r_id}"]
                    self.assertLess(t_reach.trigger_id, t_kill.trigger_id)
                    self.assertTrue(any(e.effect_type == EffectId.REMOVE_OBJECT for e in t_reach.effects))
                self.assertLess(t_to.trigger_id, t_kill.trigger_id)

                cancel_effs = [
                    e for e in t_kill.effects
                    if e.effect_type == EffectId.CHANGE_VARIABLE
                    and e.variable == vars_by_name["var_thrust_cancelled"]
                    and e.quantity == 1
                ]
                self.assertEqual(len(cancel_effs), 1)
                self.assertEqual(
                    [e.quantity for e in t_kill.effects if e.effect_type == EffectId.MODIFY_RESOURCE and e.tribute_list == RES_GOLD],
                    [exp_gold] * p_cnt,
                )
                self.assertEqual(
                    [e.quantity for e in t_kill.effects if e.effect_type == EffectId.MODIFY_RESOURCE and e.tribute_list == RES_FOOD],
                    [exp_food] * p_cnt,
                )

    def test_v721_qm_manual_before_autopilot_and_07a_courier_cleanup(self):
        """v7.2.1: reczny wybor flag QM ma nizsze trigger_id niz Autopilot; 07a usuwa Kuriera P8 z calej mapy."""
        for p_cnt in (4, 3, 2):
            t_map = {t.name: t for t in self.scenarios[p_cnt].trigger_manager.triggers}
            for tier_tag in ("T1", "T2", "T3"):
                t_auto = t_map[f"06d_P2_QM_Autopilot_{tier_tag}"]
                self.assertLess(t_map[f"06d_P2_QM_Mil_{tier_tag}"].trigger_id, t_auto.trigger_id)
                self.assertLess(t_map[f"06d_P2_QM_Eco_{tier_tag}"].trigger_id, t_auto.trigger_id)
            t_07a = t_map["07a_All_Settlements_Destroyed_Boss_Warning"]
            removes = [
                e for e in t_07a.effects
                if e.effect_type == EffectId.REMOVE_OBJECT
                and e.object_list_unit_id == COURIER_UNIT_ID
                and e.source_player == PlayerId.EIGHT.value
            ]
            self.assertEqual(len(removes), 1)
            self.assertEqual(BALANCE["courier_timeout_sec"], 190)

    def test_r18_relief_autopilot_gate_alerts_and_citadel_last_stand(self):
        """Weryfikuje Autopilot Kwatermistrza (107s, 60%), Alerty Bram (5/13/19s + 30s) oraz Ostatnia Redute Cytadeli (<40% & >0) w 4P/3P/2P."""
        for p_cnt in (4, 3, 2):
            sc = self.scenarios[p_cnt]
            profile = VARIANT_PROFILES[p_cnt]
            t_map = {t.name: t for t in sc.trigger_manager.triggers}
            um = sc.unit_manager
            vars_by_name = {v.name: v.variable_id for v in sc.trigger_manager.variables}

            # 1. Autopilot Kwatermistrza (T1, T2, T3)
            tier_base_eco = {
                "T1": (125, 125, 100),
                "T2": (200, 200, 200),
                "T3": (300, 300, 300),
            }
            for tier_tag, base_res in tier_base_eco.items():
                t_auto = t_map[f"06d_P2_QM_Autopilot_{tier_tag}"]
                self.assertEqual((t_auto.enabled, t_auto.looping), (0, 1))
                self.assertEqual(t_auto.conditions[0].timer, 107)
                exp_vals = [
                    scale_eco_reward(scale_eco_reward(v, profile.eco_reward_mult), 0.6)
                    for v in base_res
                ]
                for res_id, exp_v in zip((RES_FOOD, RES_WOOD, RES_GOLD), exp_vals):
                    actual_v = [
                        e.quantity for e in t_auto.effects
                        if e.effect_type == EffectId.MODIFY_RESOURCE and e.tribute_list == res_id
                    ]
                    self.assertEqual(actual_v, [exp_v] * p_cnt, f"{p_cnt}P {tier_tag} zla wyplata Autopilota dla res={res_id}")

            # 2. Alerty Przeciazenia Bramy (5s / 13s / 19s -> petla 30s -> cooldown 60s)
            for g_key, phase_s, var_key in (
                ("North", 5, "var_gate_north"),
                ("Center", 13, "var_gate_center"),
                ("East", 19, "var_gate_east"),
            ):
                t_start = t_map[f"06h_Gate_Alert_{g_key}_Start_{phase_s}s"]
                t_count = t_map[f"06h_Gate_Alert_{g_key}_Count_30s"]
                t_fire = t_map[f"06h_Gate_Alert_{g_key}_Fire"]
                t_cd = t_map[f"06h_Gate_Alert_{g_key}_Cooldown_60s"]

                self.assertEqual(t_start.conditions[0].timer, phase_s)
                self.assertEqual((t_count.enabled, t_count.looping, t_count.conditions[0].timer), (0, 1, 30))
                self.assertNotEqual(phase_s % 30, 0)

                count_effs = [e for e in t_count.effects if e.effect_type == EffectId.COUNT_UNITS_INTO_VARIABLE]
                self.assertEqual({e.source_player for e in count_effs}, {5, 6, 7, 8})
                self.assertTrue(all(e.variable2 == vars_by_name["var_gate_tmp"] for e in count_effs))

                var_cond = next(c for c in t_fire.conditions if c.condition_type == ConditionId.VARIABLE_VALUE)
                self.assertEqual(var_cond.variable, vars_by_name[var_key])
                self.assertEqual(var_cond.comparison, Comparison.LARGER_OR_EQUAL.value)
                self.assertEqual(var_cond.quantity, profile.gate_alert_threshold)
                self.assertEqual((t_cd.enabled, t_cd.looping, t_cd.conditions[0].timer), (0, 1, 60))

            # 3. Ostatnia Reduta Cytadeli: SET 6000 HP w 01_Init oraz podwojny warunek <2400 & >0 w 08a
            t_01 = t_map["01_Init_Diplomacy_And_Cartography"]
            feitoria_hp_mods = [
                e for e in t_01.effects
                if e.effect_type == EffectId.MODIFY_ATTRIBUTE
                and e.source_player == profile.citadel_owner.value
                and e.object_list_unit_id == FEITORIA_ID
                and e.object_attributes == ATTR_HIT_POINTS
            ]
            self.assertEqual(len(feitoria_hp_mods), 1)
            self.assertEqual(feitoria_hp_mods[0].operation, Operation.SET.value)
            self.assertEqual(feitoria_hp_mods[0].quantity, 6000)

            citadel_u = next(u for u in um.units[profile.citadel_owner.value] if u.unit_const == FEITORIA_ID)
            t_ls = t_map["08a_Last_Stand_Citadel_40pct"]
            self.assertEqual((t_ls.enabled, t_ls.looping), (1, 0))
            hp_conds = [c for c in t_ls.conditions if c.condition_type == ConditionId.OBJECT_HP]
            self.assertEqual(len(hp_conds), 2)
            self.assertTrue(all(c.unit_object == citadel_u.reference_id for c in hp_conds))
            self.assertEqual(
                {(c.comparison, c.quantity) for c in hp_conds},
                {(Comparison.LESS.value, 2400), (Comparison.LARGER.value, 0)},
            )
            ls_heal = next(e for e in t_ls.effects if e.effect_type == EffectId.HEAL_OBJECT)
            self.assertEqual(ls_heal.quantity, 1000)
            self.assertEqual(ls_heal.source_player, profile.citadel_owner.value)

            ls_creates = [
                e for e in t_ls.effects
                if e.effect_type == EffectId.CREATE_OBJECT
                and e.source_player == profile.citadel_owner.value
                and e.object_list_unit_id not in (FLARE_UNIT_ID, TEMP_MAP_REVEAL_ID)
            ]
            self.assertEqual(len(ls_creates), 12)
            self.assertEqual(len({(e.location_x, e.location_y) for e in ls_creates}), 12)
            self.assertEqual([e.object_list_unit_id for e in ls_creates].count(UnitInfo.HALBERDIER.ID), 6)
            self.assertEqual([e.object_list_unit_id for e in ls_creates].count(UnitInfo.ARBALESTER.ID), 6)


class TestR19FlaresCourierAntiSnipeBalanceAndBoss(unittest.TestCase):
    """Testy aktualizacji v7.3.0 (Etap R19) we wszystkich 3 wariantach (4P, 3P, 2P)."""

    @classmethod
    def setUpClass(cls):
        cls.scenarios = {
            4: get_compiled_variant_scenario(4),
            3: get_compiled_variant_scenario(3),
            2: get_compiled_variant_scenario(2),
        }

    def test_r19_flares_274_sounds_and_qm_ready_banner(self):
        """Weryfikuje FLARE_UNIT_ID=274, brak 112 jako samodzielnej flary, poprawne nazwy dzwiekow i baner gotowosci QM P2."""
        self.assertEqual(FLARE_UNIT_ID, 274)
        self.assertEqual(TEMP_MAP_REVEAL_ID, 112)
        self.assertEqual(SOUND_TRIBUTE, "Play_Tribute")
        self.assertEqual(SOUND_ALARM, "Play_Under_Attack")
        self.assertEqual(SOUND_BOSS_HORN, "Play_Wonder_Started")

        for p_cnt in (4, 3, 2):
            sc = self.scenarios[p_cnt]
            t_map = {t.name: t for t in sc.trigger_manager.triggers}

            for tr in sc.trigger_manager.triggers:
                has_274 = False
                has_112 = False
                for eff in tr.effects:
                    if eff.effect_type == EffectId.CREATE_OBJECT:
                        if eff.object_list_unit_id == FLARE_UNIT_ID:
                            has_274 = True
                            self.assertEqual(eff.disable_sound, 0, f"{p_cnt}P {tr.name} flara 274 bez disable_sound=0!")
                        elif eff.object_list_unit_id == TEMP_MAP_REVEAL_ID:
                            has_112 = True
                    elif eff.effect_type == EffectId.PLAY_SOUND:
                        self.assertNotEqual(eff.sound_name, "Play_Tribute_Received", f"{p_cnt}P {tr.name} uzywa przestarzalej nazwy dzwieku!")
                if has_112:
                    self.assertTrue(has_274, f"{p_cnt}P {tr.name} tworzy 112 bez towarzyszacej flary 274!")

            t_ban = t_map["06d_P2_QM_Ready_Banner"]
            self.assertEqual((t_ban.enabled, t_ban.looping, t_ban.display_as_objective, t_ban.display_on_screen, t_ban.description_order), (0, 0, 1, 1, 107))
            self.assertIn("[KWATERMISTRZ P2: GOTOWY!]", t_ban.short_description)
            for act_name in ("06d_Unlock_Quartermaster_And_PoI1_10m", "06d_Upgrade_Quartermaster_Tier2_20m", "06d_Upgrade_Quartermaster_Tier3_30m", "06d_P2_QM_Cooldown_T1_240s", "06d_P2_QM_Cooldown_T2_240s", "06d_P2_QM_Cooldown_T3_240s"):
                self.assertIn(t_ban.trigger_id, {e.trigger_id for e in t_map[act_name].effects if e.effect_type == EffectId.ACTIVATE_TRIGGER})
            for deact_name in ("06d_P2_QM_Mil_T1", "06d_P2_QM_Eco_T1", "06d_P2_QM_Autopilot_T1", "06d_P2_QM_Mil_T2", "06d_P2_QM_Eco_T2", "06d_P2_QM_Autopilot_T2", "06d_P2_QM_Mil_T3", "06d_P2_QM_Eco_T3", "06d_P2_QM_Autopilot_T3"):
                self.assertIn(t_ban.trigger_id, {e.trigger_id for e in t_map[deact_name].effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER})

    def test_r19_courier_speed_sectors_and_three_reveal_pings(self):
        """Weryfikuje predkosc Kuriera 0.48, nazwy sektorow oraz 3 pingi z odslona mgly (0s, 45s, 90s)."""
        self.assertAlmostEqual(BALANCE["courier_speed"], 0.48, places=2)
        self.assertEqual(COURIER_ROUTE_SECTORS, {1: "CENTRUM", 2: "WSCHÓD", 3: "PÓŁNOC"})

        for p_cnt in (4, 3, 2):
            t_map = {t.name: t for t in self.scenarios[p_cnt].trigger_manager.triggers}
            for w_num in (5, 7, 9, 11, 13):
                prefix = f"06g_Courier_W{w_num:02d}"
                for r_id, sector in COURIER_ROUTE_SECTORS.items():
                    pts = COURIER_ROUTES[r_id]
                    t_r = t_map[f"{prefix}_Route_{r_id}"]
                    t_f45 = t_map[f"{prefix}_Flare45_R{r_id}"]
                    t_f90 = t_map[f"{prefix}_Flare90_R{r_id}"]
                    self.assertNotIn(f"{prefix}_Flare60_R{r_id}", t_map)
                    self.assertNotIn(f"{prefix}_Flare120_R{r_id}", t_map)

                    self.assertEqual(t_f45.conditions[0].timer, 45)
                    self.assertEqual(t_f90.conditions[0].timer, 90)
                    for trig, exp_pt in ((t_r, pts[0]), (t_f45, pts[2]), (t_f90, pts[3])):
                        flares = [(e.location_x, e.location_y) for e in trig.effects if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == FLARE_UNIT_ID]
                        reveals = [(e.location_x, e.location_y) for e in trig.effects if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == TEMP_MAP_REVEAL_ID]
                        self.assertEqual(len(flares), p_cnt)
                        self.assertEqual(len(reveals), p_cnt)
                        self.assertEqual(set(flares), {exp_pt})
                        self.assertEqual(set(reveals), {exp_pt})
                        chats = [e.message for e in trig.effects if e.effect_type == EffectId.SEND_CHAT]
                        self.assertTrue(all(f"SEKTOR {sector}" in m for m in chats))

    def test_r19_anti_snipe_building_groups_relief_and_g3_shield(self):
        """Weryfikuje stopniowane zamkniecie exploitu samobojczego snipe'a (Q1/G1 bez zmian, Q3/G2 3 budynki + czyszczenie + odsiecz, G3 3 Zamki + tarcza + ciezka odsiecz)."""
        for p_cnt in (4, 3, 2):
            sc = self.scenarios[p_cnt]
            profile = VARIANT_PROFILES[p_cnt]
            t_map = {t.name: t for t in sc.trigger_manager.triggers}
            vars_by_name = {v.name: v.variable_id for v in sc.trigger_manager.variables}

            # Latwy: 1 cel glowny
            for easy_name in ("06_Quest1_Build_Trade_Wall_And_Pop", "05_Settlement_Destroyed_G1_North", "05_Settlement_Destroyed_G1_East"):
                dest_conds = [c for c in t_map[easy_name].conditions if c.condition_type == ConditionId.DESTROY_OBJECT]
                self.assertEqual(len(dest_conds), 1, f"{easy_name} powinien miec 1 warunek DESTROY_OBJECT!")

            # Sredni: Q3, G2_Snipers, G2_Mages (3 budynki + <=3 MILITARY w +-16 + odsiecz antykawalerii)
            medium_specs = [
                ("06a_Quest3_Siege_Vault_Unlock", "Quest3_SiegeVault", (142, 118), PlayerId.EIGHT.value, 1950),
                ("05_Settlement_Destroyed_G2_Snipers", "Settle_G2_Snipers", (68, 34), PlayerId.SIX.value, 3600),
                ("05_Settlement_Destroyed_G2_Mages", "Settle_G2_Mages", (148, 72), PlayerId.SEVEN.value, 3600),
            ]
            for trig_name, camp_tag, (cx, cy), owner_val, hp_thresh in medium_specs:
                tr = t_map[trig_name]
                self.assertEqual(len([c for c in tr.conditions if c.condition_type == ConditionId.DESTROY_OBJECT]), 3)
                oia = next(c for c in tr.conditions if c.condition_type == ConditionId.OBJECTS_IN_AREA)
                self.assertEqual((oia.source_player, oia.object_type, oia.object_state, oia.quantity, oia.inverted), (owner_val, ObjectType.MILITARY.value, ObjectState.ALIVE.value, 4, 1))
                self.assertEqual((oia.area_x1, oia.area_y1, oia.area_x2, oia.area_y2), (cx - 16, cy - 16, cx + 16, cy + 16))

                t_rel = t_map[f"06c_Relief_{camp_tag}_Spawn"]
                t_hp = t_map[f"06c_Relief_{camp_tag}_Trig_CoreHP"]
                self.assertEqual({(c.comparison, c.quantity) for c in t_hp.conditions}, {(Comparison.LESS.value, hp_thresh), (Comparison.LARGER.value, 0)})
                exp_rel = scale_comp_by_factor([(UnitInfo.HALBERDIER.ID, 8), (UnitInfo.HEAVY_CAMEL_RIDER.ID, 6)], profile.horde_scale)
                rel_creates = [e for e in t_rel.effects if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id not in (FLARE_UNIT_ID, TEMP_MAP_REVEAL_ID)]
                self.assertEqual(len(rel_creates), sum(cnt for _, cnt in exp_rel))
                deact_ids = {e.trigger_id for e in tr.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER}
                self.assertIn(t_rel.trigger_id, deact_ids)

            # Trudny: G3_North, G3_East (3 Zamki + <=3 MILITARY w +-18 + tarcza +250 HP/2s + ciezka odsiecz)
            for s_key, (cx, cy) in (("G3_North", (142, 24)), ("G3_East", (176, 56))):
                tr = t_map[f"05_Settlement_Destroyed_{s_key}"]
                self.assertEqual(len([c for c in tr.conditions if c.condition_type == ConditionId.DESTROY_OBJECT]), 3)
                oia = next(c for c in tr.conditions if c.condition_type == ConditionId.OBJECTS_IN_AREA)
                self.assertEqual((oia.source_player, oia.object_type, oia.object_state, oia.quantity, oia.inverted), (PlayerId.EIGHT.value, ObjectType.MILITARY.value, ObjectState.ALIVE.value, 4, 1))
                self.assertEqual((oia.area_x1, oia.area_y1, oia.area_x2, oia.area_y2), (cx - 18, cy - 18, cx + 18, cy + 18))

                t_sh_loop = t_map[f"05_{s_key}_Center_Shield_Loop"]
                t_sh_warn = t_map[f"05_{s_key}_Center_Shield_Warn"]
                t_sh_down = t_map[f"05_{s_key}_Flank_Castles_Down"]
                self.assertEqual((t_sh_loop.enabled, t_sh_loop.looping, t_sh_loop.conditions[0].timer), (0, 1, 2))
                heal_e = next(e for e in t_sh_loop.effects if e.effect_type == EffectId.HEAL_OBJECT)
                self.assertEqual((heal_e.quantity, heal_e.object_list_unit_id), (250, BuildingInfo.CASTLE.ID))
                self.assertEqual(len([c for c in t_sh_down.conditions if c.condition_type == ConditionId.DESTROY_OBJECT]), 2)
                self.assertEqual({(c.comparison, c.quantity) for c in t_sh_warn.conditions}, {(Comparison.LESS.value, 4750), (Comparison.LARGER.value, 0)})

                t_rel = t_map[f"06c_Relief_Settle_{s_key}_Spawn"]
                exp_rel = scale_comp_by_factor([(UnitInfo.HALBERDIER.ID, 10), (UnitInfo.HEAVY_CAMEL_RIDER.ID, 8), (ELITE_BATTLE_ELEPHANT_ID, 2)], profile.horde_scale)
                rel_creates = [e for e in t_rel.effects if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id not in (FLARE_UNIT_ID, TEMP_MAP_REVEAL_ID)]
                self.assertEqual(len(rel_creates), sum(cnt for _, cnt in exp_rel))
                self.assertIn(ELITE_BATTLE_ELEPHANT_ID, {e.object_list_unit_id for e in rel_creates})

                # var_settlements_cleared += 1
                self.assertTrue(any(
                    e.effect_type == EffectId.CHANGE_VARIABLE
                    and e.variable == vars_by_name["var_settlements_cleared"]
                    and e.operation == Operation.ADD.value
                    and e.quantity == 1
                    for e in tr.effects
                ))

    def test_r19_balance_baskets_khan_guard_and_registry(self):
        """Weryfikuje wzmocnione koszyki B2/B3, Gwardie Chana W06-W14 (niezalezna od obozow) oraz pelny rejestr jednostek w 4P/3P/2P."""
        self.assertEqual(sum(cnt for _, cnt in MAIN_THRUST_BASKETS["B2"]), 46)
        self.assertEqual(sum(cnt for _, cnt in MAIN_THRUST_BASKETS["B3"]), 62)

        ai_players = {PlayerId.FIVE.value, PlayerId.SIX.value, PlayerId.SEVEN.value, PlayerId.EIGHT.value}
        wave_map = {w.wave_num: w for w in get_wave_definitions()}

        for p_cnt in (4, 3, 2):
            sc = self.scenarios[p_cnt]
            profile = VARIANT_PROFILES[p_cnt]
            t_map = {t.name: t for t in sc.trigger_manager.triggers}

            for tr in sc.trigger_manager.triggers:
                for eff in tr.effects:
                    if eff.effect_type == EffectId.CREATE_OBJECT and eff.source_player in ai_players:
                        self.assertIn(eff.object_list_unit_id, ENEMY_UNIT_REGISTRY, f"{p_cnt}P {tr.name} nieznane ID {eff.object_list_unit_id}!")

            kg_ids = set()
            for w_num in range(6, 15):
                t_clk = t_map[f"03_KG_W{w_num:02d}_Clock"]
                self.assertEqual((t_clk.enabled, t_clk.looping, t_clk.conditions[0].timer), (1, 0, wave_map[w_num].wave_sec))
                kg_ids.add(t_clk.trigger_id)

            for tier_key, tier_label in (("early", "Early"), ("late", "Late")):
                scaled_base = scale_comp_by_factor(KHAN_GUARD_COMPS[tier_key], profile.horde_scale)
                for lvl, tag in ((-2, "M2"), (-1, "M1"), (0, "0"), (1, "P1"), (2, "P2")):
                    tr_d = t_map[f"03_KG_{tier_label}_Diff_{tag}"]
                    kg_ids.add(tr_d.trigger_id)
                    exp_cnt = sum(cnt for _, cnt in scale_comp_for_level(scaled_base, lvl))
                    creates = [e for e in tr_d.effects if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.EIGHT.value]
                    self.assertEqual(len(creates), exp_cnt)

            for s_key in ("G1_North", "G1_East", "G2_Snipers", "G2_Mages", "G3_North", "G3_East"):
                deact_s = {e.trigger_id for e in t_map[f"05_Settlement_Destroyed_{s_key}"].effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER}
                self.assertTrue(kg_ids.isdisjoint(deact_s), f"{s_key} nie moze wylaczac Gwardii Chana!")

            deact_07a = {e.trigger_id for e in t_map["07a_All_Settlements_Destroyed_Boss_Warning"].effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER}
            self.assertTrue(kg_ids.issubset(deact_07a), "07a musi wylaczac Gwardie Chana!")

    def test_r19_final_boss_vanguard_triple_flare_and_beacon(self):
        """Weryfikuje wzmocnienie Subotaia (6500 HP, 10/12), podloge skali bossa, Przednia Straz 30s, ostrzezenie 45s, potrojna flare 07b i petle 07b_Boss_Beacon_15s."""
        for p_cnt in (4, 3, 2):
            sc = self.scenarios[p_cnt]
            profile = VARIANT_PROFILES[p_cnt]
            t_map = {t.name: t for t in sc.trigger_manager.triggers}
            boss_scale = max(profile.horde_scale, profile.boss_scale_floor)

            t_07a = t_map["07a_All_Settlements_Destroyed_Boss_Warning"]
            t_07a2 = t_map["07a2_Boss_Vanguard_Flanks_30s"]
            t_07a3 = t_map["07a3_Boss_Warning_15s"]
            t_07b = t_map["07b_Spawn_Final_Boss_Wave"]
            t_beacon = t_map["07b_Boss_Beacon_15s"]
            t_07d = t_map["07d_Victory_Final_Boss_Defeated"]

            self.assertTrue(any(e.effect_type == EffectId.PLAY_SOUND and e.sound_name == SOUND_BOSS_HORN for e in t_07a.effects))
            self.assertEqual(t_07a2.conditions[0].timer, 30)
            self.assertEqual(t_07a3.conditions[0].timer, 45)
            self.assertTrue(any(e.effect_type == EffectId.PLAY_SOUND and e.sound_name == SOUND_ALARM for e in t_07a2.effects))

            flank_unit_cnt = sum(cnt for _, cnt in scale_comp_by_factor([(UnitInfo.PALADIN.ID, 10), (UnitInfo.HEAVY_CAVALRY_ARCHER.ID, 10), (UnitInfo.SIEGE_RAM.ID, 2)], boss_scale))
            p8_07a2 = [e for e in t_07a2.effects if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.EIGHT.value]
            self.assertEqual(len(p8_07a2), 2 * flank_unit_cnt)

            exp_boss_col = scale_comp_by_factor([(FINAL_BOSS_HERO_ID, 1), (ELITE_BATTLE_ELEPHANT_ID, 6), (UnitInfo.PALADIN.ID, 16), (UnitInfo.SIEGE_RAM.ID, 4)], boss_scale)
            p8_07b = [e for e in t_07b.effects if e.effect_type == EffectId.CREATE_OBJECT and e.source_player == PlayerId.EIGHT.value]
            self.assertEqual(len(p8_07b), sum(cnt for _, cnt in exp_boss_col))
            self.assertTrue(any(e.effect_type == EffectId.PLAY_SOUND and e.sound_name == SOUND_BOSS_HORN for e in t_07b.effects))
            flares_07b = [e for e in t_07b.effects if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == FLARE_UNIT_ID and (e.location_x, e.location_y) == (116, 114)]
            self.assertEqual(len(flares_07b), 3 * p_cnt)
            reveals_07b = [e for e in t_07b.effects if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == TEMP_MAP_REVEAL_ID and (e.location_x, e.location_y) == (116, 114)]
            self.assertEqual(len(reveals_07b), p_cnt)

            self.assertEqual((t_beacon.enabled, t_beacon.looping), (0, 1))
            self.assertTrue(any(c.condition_type == ConditionId.TIMER and c.timer == 15 for c in t_beacon.conditions))
            self.assertTrue(any(c.condition_type == ConditionId.OBJECTS_IN_AREA and c.object_list == FINAL_BOSS_HERO_ID and c.object_state == ObjectState.ALIVE.value for c in t_beacon.conditions))
            self.assertEqual(len([e for e in t_beacon.effects if e.effect_type == EffectId.CREATE_OBJECT and e.object_list_unit_id == FLARE_UNIT_ID]), p_cnt)
            self.assertIn(t_beacon.trigger_id, {e.trigger_id for e in t_07d.effects if e.effect_type == EffectId.DEACTIVATE_TRIGGER})


if __name__ == "__main__":
    unittest.main()
