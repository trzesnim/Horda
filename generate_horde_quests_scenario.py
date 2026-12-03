from pathlib import Path

from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario

from horde_config import (
    INPUT_TEMPLATE,
    OUTPUT_SCENARIOS,
    VARIANT_PROFILES,
    populate_ingame_scenario_descriptions,
)
from horde_map import build_map_and_entities
from horde_quests import setup_sanctuary_quests_and_victory
from horde_waves import setup_init_aura_and_waves


def build_horde_scenario(player_count: int = 4, output_path: Path | str | None = None) -> Path:
    if not INPUT_TEMPLATE.exists():
        raise FileNotFoundError(f"Nie znaleziono szablonu: {INPUT_TEMPLATE}")
    if player_count not in VARIANT_PROFILES:
        raise ValueError(f"Nieobslugiwany wariant liczby graczy: {player_count}. Dozwolone: {sorted(VARIANT_PROFILES)}")

    variant = VARIANT_PROFILES[player_count]
    target_path = Path(output_path) if output_path is not None else OUTPUT_SCENARIOS[player_count]

    scenario = AoE2DEScenario.from_file(str(INPUT_TEMPLATE))
    populate_ingame_scenario_descriptions(scenario, variant=variant)

    ctx = build_map_and_entities(scenario, variant=variant)
    setup_init_aura_and_waves(scenario, ctx)
    setup_sanctuary_quests_and_victory(scenario, ctx)

    scenario.write_to_file(str(target_path))
    print(f"Gotowe! Modularny scenariusz Hordy ({player_count}P) zapisano w: {target_path}")
    return target_path


def build_all_horde_scenarios() -> dict[int, Path]:
    return {p_cnt: build_horde_scenario(player_count=p_cnt) for p_cnt in (4, 3, 2)}


if __name__ == "__main__":
    build_all_horde_scenarios()
