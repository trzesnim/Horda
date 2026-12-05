import inspect

from AoE2ScenarioParser.datasets.buildings import BuildingInfo
from AoE2ScenarioParser.datasets.players import PlayerId
from AoE2ScenarioParser.datasets.trigger_lists import (
    ActionType,
    Comparison,
    DiplomacyState,
    ObjectState,
    ObjectType,
    Operation,
)
from AoE2ScenarioParser.datasets.units import UnitInfo

from horde_config import (
    ATTR_ARMOR,
    ATTR_ATTACK,
    ATTR_ATTACK_RELOAD_TIME,
    ATTR_BLAST_ATTACK_LEVEL,
    ATTR_BLAST_WIDTH,
    ATTR_HERO_STATUS,
    ATTR_HIT_POINTS,
    ATTR_LINE_OF_SIGHT,
    ATTR_MAXIMUM_RANGE,
    ATTR_MINIMUM_RANGE,
    ATTR_MOVEMENT_SPEED,
    ATTR_REGENERATION_RATE,
    ATTR_SEARCH_RADIUS,
    ATTR_WORK_RATE,
    BALANCE,
    COURIER_ROUTE_SECTORS,
    COURIER_ROUTES,
    COURIER_UNIT_ID,
    ELITE_BATTLE_ELEPHANT_ID,
    ELITE_BERSERK_ID,
    ENEMY_UNIT_REGISTRY,
    FEITORIA_ID,
    FINAL_BOSS_HERO_ID,
    FLAMING_CAMEL_ID,
    FLARE_UNIT_ID,
    FORTIFIED_PALISADE_ID,
    HUSSAR_ID,
    IMAM_UNIT_ID,
    KHAN_GUARD_COMPS,
    MAIN_THRUST_BASKETS,
    MAP_REVEALER_ID,
    MAP_SIZE,
    ONAGER_PROJECTILE_IDS,
    PALISADE_GATE_NW_SE_ID,
    PALISADE_GATE_SW_NE_ID,
    PETARD_ID,
    RES_BONUS_POP_CAP,
    RES_FOOD,
    RES_GOLD,
    SIEGE_ONAGER_ID,
    SOUND_ALARM,
    TECH_ARBALESTER,
    TECH_ARCHITECTURE,
    TECH_BALLISTICS,
    TECH_BLAST_FURNACE,
    TECH_BLOODLINES,
    TECH_BODKIN_ARROW,
    TECH_BRACER,
    TECH_CARTOGRAPHY,
    TECH_CASTLE_AGE,
    TECH_CHAIN_BARDING,
    TECH_CHAIN_MAIL,
    TECH_CHEMISTRY,
    TECH_CROSSBOWMAN,
    TECH_FAITH,
    TECH_FEUDAL_AGE,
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
    get_wave_definitions,
    scale_eco_reward,
)


def safe_call(func, **kwargs):
    sig = inspect.signature(func)
    invalid_keys = [k for k in kwargs if k not in sig.parameters]
    if invalid_keys:
        raise TypeError(f"Nieprawidlowe argumenty {invalid_keys} dla funkcji {func.__qualname__}")
    return func(**kwargs)


def safe_modify_attribute(trigger, source_player, unit_id, attr_id, operation, val, armor_class=None):
    fn = trigger.new_effect.modify_attribute
    base_kwargs = {
        "source_player": source_player,
        "object_list_unit_id": unit_id,
        "object_attributes": attr_id,
        "operation": operation,
    }
    if armor_class is not None:
        sig_params = inspect.signature(fn).parameters
        if "armour_attack_quantity" in sig_params:
            return safe_call(
                fn,
                **base_kwargs,
                armour_attack_class=armor_class,
                armour_attack_quantity=int(val),
            )
        return safe_call(
            fn,
            **base_kwargs,
            armour_attack_class=armor_class,
            quantity=val,
        )
    return safe_call(fn, **base_kwargs, quantity=val)


def add_enemy_combat_buff(trigger, ai_players: list[PlayerId], hp_add: int, atk_add: int):
    for ai_p in ai_players:
        for spec in ENEMY_UNIT_REGISTRY.values():
            if spec.scales_hp and hp_add > 0:
                safe_modify_attribute(trigger, ai_p, spec.unit_id, ATTR_HIT_POINTS, Operation.ADD, hp_add)
            if spec.attack_class is not None and atk_add > 0:
                safe_modify_attribute(
                    trigger, ai_p, spec.unit_id, ATTR_ATTACK, Operation.ADD, atk_add, armor_class=spec.attack_class
                )


def set_as_objective(trigger, text: str, order: int, is_header: bool = False):
    if hasattr(trigger, "description"):
        trigger.description = text
    if hasattr(trigger, "short_description"):
        trigger.short_description = text
    if hasattr(trigger, "display_on_screen"):
        trigger.display_on_screen = 1
    if hasattr(trigger, "description_order"):
        trigger.description_order = order
    if is_header:
        if hasattr(trigger, "header"):
            trigger.header = 1
    elif hasattr(trigger, "display_as_objective"):
        trigger.display_as_objective = 1


def send_highlight_chat(
    trigger,
    color_tag: str,
    message: str,
    flare_x: int | None = None,
    flare_y: int | None = None,
    recipients: list[PlayerId] | None = None,
    reveal: bool = False,
    sound_name: str | None = None,
):
    if recipients is None:
        recipients = [PlayerId.ONE, PlayerId.TWO, PlayerId.THREE, PlayerId.FOUR]
    for h_p in recipients:
        safe_call(
            trigger.new_effect.send_chat,
            source_player=h_p,
            message=f"{color_tag}{message}",
        )
        if flare_x is not None and flare_y is not None:
            safe_call(
                trigger.new_effect.create_object,
                object_list_unit_id=FLARE_UNIT_ID,
                source_player=h_p,
                location_x=flare_x,
                location_y=flare_y,
                disable_sound=0,
            )
            if reveal:
                safe_call(
                    trigger.new_effect.create_object,
                    object_list_unit_id=TEMP_MAP_REVEAL_ID,
                    source_player=h_p,
                    location_x=flare_x,
                    location_y=flare_y,
                )
        if sound_name is not None:
            safe_call(
                trigger.new_effect.play_sound,
                source_player=h_p,
                location_x=(flare_x if flare_x is not None else 54),
                location_y=(flare_y if flare_y is not None else 146),
                global_sound=1,
                sound_name=sound_name,
            )


def add_player_resource(trigger, player: PlayerId, resource_id: int, amount: int):
    safe_call(
        trigger.new_effect.modify_resource,
        source_player=player,
        tribute_list=resource_id,
        operation=Operation.ADD,
        quantity=amount,
    )


def research_techs(trigger, players: list[PlayerId], tech_ids: list[int]):
    for p in players:
        for t_id in tech_ids:
            safe_call(
                trigger.new_effect.research_technology,
                source_player=p,
                technology=t_id,
                force_research_technology=1,
            )


def add_garrison_spawn_effect(
    trigger,
    ai_player: PlayerId,
    units_spec: list[tuple[int, int]],
    cx: int,
    cy: int,
    occupied_tiles: set[tuple[int, int]],
):
    free_coords: list[tuple[int, int]] = []
    used_local: set[tuple[int, int]] = set()
    total_needed = sum(cnt for _, cnt in units_spec)
    anchor_x, anchor_y = cx, cy + 2
    for r in range(3, 13):
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if abs(dx) != r and abs(dy) != r:
                    continue
                nx, ny = anchor_x + dx, anchor_y + dy
                if not (1 <= nx < MAP_SIZE - 1 and 1 <= ny < MAP_SIZE - 1):
                    continue
                if max(abs(nx - cx), abs(ny - cy)) >= 13:
                    continue
                if (nx, ny) in occupied_tiles or (nx, ny) in used_local:
                    continue
                used_local.add((nx, ny))
                free_coords.append((nx, ny))
                if len(free_coords) >= total_needed:
                    break
            if len(free_coords) >= total_needed:
                break
        if len(free_coords) >= total_needed:
            break

    if len(free_coords) < total_needed:
        raise RuntimeError(
            f"Brak wystarczajacej liczby wolnych kafelkow dla garnizonu na ({cx}, {cy}): "
            f"potrzeba {total_needed}, znaleziono {len(free_coords)}"
        )

    idx = 0
    for unit_id, count in units_spec:
        for _ in range(count):
            ux, uy = free_coords[idx]
            safe_call(
                trigger.new_effect.create_object,
                object_list_unit_id=unit_id,
                source_player=ai_player,
                location_x=ux,
                location_y=uy,
            )
            idx += 1

    safe_call(
        trigger.new_effect.attack_move,
        source_player=ai_player,
        area_x1=max(0, cx - 13),
        area_y1=max(0, cy - 13),
        area_x2=min(MAP_SIZE - 1, cx + 13),
        area_y2=min(MAP_SIZE - 1, cy + 13),
        location_x=cx,
        location_y=cy,
    )


def add_guarded_camp_with_leash(
    tm,
    enable_parent_trigger,
    name: str,
    ai_player: PlayerId,
    cx: int,
    cy: int,
    units_spec: list[tuple[int, int]],
    occupied_tiles: set[tuple[int, int]],
    detect_radius: int = 20,
    detect_y2_max: int | None = None,
    detect_players: list[PlayerId] | None = None,
):
    if detect_players is None:
        detect_players = [PlayerId.ONE, PlayerId.TWO, PlayerId.THREE, PlayerId.FOUR]
    x1, y1 = max(0, cx - detect_radius), max(0, cy - detect_radius)
    x2, dy2 = min(MAP_SIZE - 1, cx + detect_radius), min(MAP_SIZE - 1, cy + detect_radius)
    if detect_y2_max is not None:
        dy2 = min(dy2, detect_y2_max)
    y2 = dy2

    t_spawn = tm.add_trigger(f"Garrison_Spawn_{name}", enabled=False, looping=False)
    add_garrison_spawn_effect(t_spawn, ai_player, units_spec, cx=cx, cy=cy, occupied_tiles=occupied_tiles)

    t_leash = tm.add_trigger(f"Garrison_Leash_{name}", enabled=False, looping=True)
    safe_call(t_leash.new_condition.timer, timer=2)
    ring_inner = 14
    ring_outer = 20
    leash_strips = [
        (cx - ring_outer, cy - ring_outer, cx + ring_outer, cy - ring_inner),
        (cx - ring_outer, cy + ring_inner, cx + ring_outer, cy + ring_outer),
        (cx - ring_outer, cy - ring_inner, cx - ring_inner, cy + ring_inner),
        (cx + ring_inner, cy - ring_inner, cx + ring_outer, cy + ring_inner),
    ]
    for sx1, sy1, sx2, sy2 in leash_strips:
        ax1 = max(0, min(MAP_SIZE - 1, sx1))
        ay1 = max(0, min(MAP_SIZE - 1, sy1))
        ax2 = max(0, min(MAP_SIZE - 1, sx2))
        ay2 = max(0, min(MAP_SIZE - 1, sy2))
        if ax1 >= ax2 or ay1 >= ay2:
            continue
        safe_call(
            t_leash.new_effect.attack_move,
            source_player=ai_player,
            area_x1=ax1,
            area_y1=ay1,
            area_x2=ax2,
            area_y2=ay2,
            location_x=cx,
            location_y=cy,
        )
    safe_call(t_spawn.new_effect.activate_trigger, trigger_id=t_leash.trigger_id)

    detect_triggers = []
    for h_p in detect_players:
        t_detect = tm.add_trigger(f"Garrison_Detect_{name}_P{h_p.value}", enabled=False, looping=False)
        safe_call(
            t_detect.new_condition.objects_in_area,
            source_player=h_p,
            object_type=ObjectType.MILITARY,
            area_x1=x1, area_y1=y1, area_x2=x2, area_y2=y2,
            quantity=1,
        )
        safe_call(t_detect.new_effect.activate_trigger, trigger_id=t_spawn.trigger_id)
        safe_call(enable_parent_trigger.new_effect.activate_trigger, trigger_id=t_detect.trigger_id)
        detect_triggers.append(t_detect)

    return (t_spawn, t_leash, detect_triggers)


def add_spawn_and_attack_effect(trigger, ai_player: PlayerId, units_spec: list[tuple[int, int]],
                                spawn_x: int, spawn_y: int, target_x: int, target_y: int,
                                ignore_frontline_move_only: bool = False):
    if spawn_x > 105 or spawn_y < 96:
        kx1 = max(0, spawn_x - 6)
        ky1 = max(0, spawn_y - 6)
        kx2 = min(MAP_SIZE - 1, spawn_x + 6)
        ky2 = min(MAP_SIZE - 1, spawn_y + 6)
        # Spawny na południu po wschodniej stronie nie mogą naruszać baszt (y=183..184) i muru (y=186) z Q1
        if spawn_x > 105 and spawn_y >= 172:
            ky2 = min(ky2, 182)
        for h_p in [PlayerId.ONE, PlayerId.TWO, PlayerId.THREE, PlayerId.FOUR]:
            safe_call(
                trigger.new_effect.kill_object,
                source_player=h_p,
                object_type=ObjectType.BUILDING,
                area_x1=kx1,
                area_y1=ky1,
                area_x2=kx2,
                area_y2=ky2,
            )

    idx = 0
    for unit_id, count in units_spec:
        for _ in range(count):
            dx = (idx % 11) - 5
            dy = (idx // 11) - 5
            safe_call(
                trigger.new_effect.create_object,
                object_list_unit_id=unit_id,
                source_player=ai_player,
                location_x=spawn_x + dx,
                location_y=spawn_y + dy,
            )
            idx += 1

    if ignore_frontline_move_only:
        safe_call(
            trigger.new_effect.task_object,
            source_player=ai_player,
            area_x1=max(0, spawn_x - 8),
            area_y1=max(0, spawn_y - 8),
            area_x2=min(MAP_SIZE - 1, spawn_x + 8),
            area_y2=min(MAP_SIZE - 1, spawn_y + 8),
            location_x=target_x,
            location_y=target_y,
            action_type=ActionType.MOVE,
        )
    else:
        safe_call(
            trigger.new_effect.attack_move,
            source_player=ai_player,
            area_x1=max(0, spawn_x - 8),
            area_y1=max(0, spawn_y - 8),
            area_x2=min(MAP_SIZE - 1, spawn_x + 8),
            area_y2=min(MAP_SIZE - 1, spawn_y + 8),
            location_x=target_x,
            location_y=target_y,
        )


def scale_comp_by_factor(comp: list[tuple[int, int]], factor: float) -> list[tuple[int, int]]:
    if any(cnt < 0 for _, cnt in comp):
        raise ValueError(f"Ujemna liczebnosc w kompozycji: {comp}")
    if factor <= 0:
        raise ValueError(f"Nieprawidlowy mnoznik skalowania: {factor}")
    active_comp = [(u_id, cnt) for u_id, cnt in comp if cnt > 0]
    if not active_comp or factor == 1.0:
        return list(active_comp)

    pct = round(factor * 100)
    total_orig = sum(cnt for _, cnt in active_comp)
    raw_target = max(1, (total_orig * pct + 50) // 100)

    min_reqs = []
    max_caps = []
    allocations = []
    remainders = []
    for idx, (u_id, cnt) in enumerate(active_comp):
        if u_id == FINAL_BOSS_HERO_ID:
            min_req = 1
            max_cap = 1
            base_alloc = 1
            rem = -1
        else:
            spec = ENEMY_UNIT_REGISTRY.get(u_id)
            min_req = 1 if (spec is not None and spec.mandatory_min_one) else 0
            max_cap = None
            base_alloc = max(min_req, (cnt * pct) // 100)
            rem = (cnt * pct) - base_alloc * 100
        min_reqs.append(min_req)
        max_caps.append(max_cap)
        allocations.append(base_alloc)
        remainders.append((rem, idx))

    effective_target = max(raw_target, sum(min_reqs))
    diff = effective_target - sum(allocations)

    if diff > 0:
        order = [
            i for i in sorted(range(len(active_comp)), key=lambda i: (remainders[i][0], -i), reverse=True)
            if max_caps[i] is None or allocations[i] < max_caps[i]
        ]
        if order:
            for step in range(diff):
                allocations[order[step % len(order)]] += 1
    elif diff < 0:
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

    return [(u_id, cnt) for (u_id, _), cnt in zip(active_comp, allocations) if cnt > 0]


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


def enforce_specialized_unit_caps(trig, ai_players: list[PlayerId]) -> None:
    for ai_p in ai_players:
        # ELITE_BATTLE_ELEPHANT_ID:
        safe_modify_attribute(trig, ai_p, ELITE_BATTLE_ELEPHANT_ID, ATTR_ATTACK, Operation.SET, BALANCE["tank_unit_atk"], armor_class=4)
        safe_modify_attribute(trig, ai_p, ELITE_BATTLE_ELEPHANT_ID, ATTR_ARMOR, Operation.SET, BALANCE["tank_melee_armor"], armor_class=4)
        safe_modify_attribute(trig, ai_p, ELITE_BATTLE_ELEPHANT_ID, ATTR_ARMOR, Operation.SET, BALANCE["tank_pierce_armor"], armor_class=3)
        safe_modify_attribute(trig, ai_p, ELITE_BATTLE_ELEPHANT_ID, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["tank_speed"])

        # HUSSAR_ID:
        safe_modify_attribute(trig, ai_p, HUSSAR_ID, ATTR_ATTACK, Operation.SET, BALANCE["raider_atk"], armor_class=4)
        safe_modify_attribute(trig, ai_p, HUSSAR_ID, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["raider_speed"])
        safe_modify_attribute(trig, ai_p, HUSSAR_ID, ATTR_ARMOR, Operation.SET, BALANCE["raider_pierce_armor"], armor_class=3)
        safe_modify_attribute(trig, ai_p, HUSSAR_ID, ATTR_ARMOR, Operation.SET, 0, armor_class=4)

        # ELITE_BERSERK_ID:
        safe_modify_attribute(trig, ai_p, ELITE_BERSERK_ID, ATTR_ARMOR, Operation.SET, 0, armor_class=3)
        safe_modify_attribute(trig, ai_p, ELITE_BERSERK_ID, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["berserk_speed"])

        # PETARD_ID oraz FLAMING_CAMEL_ID:
        for kamikaze_id in [PETARD_ID, FLAMING_CAMEL_ID]:
            safe_modify_attribute(trig, ai_p, kamikaze_id, ATTR_ARMOR, Operation.SET, 0, armor_class=3)
            safe_modify_attribute(trig, ai_p, kamikaze_id, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["kamikaze_speed"])

        # SIEGE_ONAGER_ID:
        safe_modify_attribute(trig, ai_p, SIEGE_ONAGER_ID, ATTR_MAXIMUM_RANGE, Operation.SET, BALANCE["mortar_range"])
        safe_modify_attribute(trig, ai_p, SIEGE_ONAGER_ID, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["mortar_speed"])

        # ELITE_JANISSARY (Snajper Imperialny) oraz IMAM_UNIT_ID (Arcymag Tarczy):
        safe_modify_attribute(trig, ai_p, UnitInfo.ELITE_JANISSARY.ID, ATTR_MAXIMUM_RANGE, Operation.SET, BALANCE["sniper_range"])
        safe_modify_attribute(trig, ai_p, IMAM_UNIT_ID, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["mage_speed"])


def setup_init_aura_and_waves(scenario, ctx: dict) -> None:
    ai_players = ctx["ai_players"]
    allied_citadel = ctx["allied_citadel"]
    ally_players = ctx["ally_players"]
    balance_king = ctx["balance_king"]
    east_breach_trees = ctx["east_breach_trees"]
    g2_mages_key_bldgs = ctx["g2_mages_key_bldgs"]
    g2_snipers_key_bldgs = ctx["g2_snipers_key_bldgs"]
    g3_east_flank_castles = ctx["g3_east_flank_castles"]
    g3_north_flank_castles = ctx["g3_north_flank_castles"]
    gate_center = ctx["gate_center"]
    gate_east = ctx["gate_east"]
    gate_north = ctx["gate_north"]
    human_players = ctx["human_players"]
    north_breach_trees = ctx["north_breach_trees"]
    occupied_tiles = ctx["occupied_tiles"]
    p2_qm_king = ctx["p2_qm_king"]
    q1_bldg = ctx["q1_bldg"]
    q1_pos = ctx["q1_pos"]
    q2_bldg = ctx["q2_bldg"]
    q2_pos = ctx["q2_pos"]
    q3_bldg = ctx["q3_bldg"]
    q3_key_keeps = ctx["q3_key_keeps"]
    q3_pos = ctx["q3_pos"]
    q4_bldg = ctx["q4_bldg"]
    q4_pos = ctx["q4_pos"]
    s_coords = ctx["s_coords"]
    s_g1_east = ctx["s_g1_east"]
    s_g1_north = ctx["s_g1_north"]
    s_g2_mages = ctx["s_g2_mages"]
    s_g2_snipers = ctx["s_g2_snipers"]
    s_g3_east = ctx["s_g3_east"]
    s_g3_north = ctx["s_g3_north"]
    tm = ctx["tm"]
    variant = ctx["variant"]

    team1_players = human_players + ally_players
    horde_scale = variant.horde_scale

    var_names = (
        "var_main_thrust",
        "var_thrust_cancelled",
        "var_courier_route",
        "var_gate_tmp",
        "var_gate_north",
        "var_gate_center",
        "var_gate_east",
        "var_settlements_cleared",
    )
    ctx["variables"] = {
        v_name: tm.add_variable(v_name).variable_id
        for v_name in var_names
    }

    t_init = tm.add_trigger("01_Init_Diplomacy_And_Cartography", enabled=True, looping=False)

    research_techs(t_init, team1_players, [TECH_CARTOGRAPHY])
    safe_modify_attribute(t_init, PlayerId.ONE, MAP_REVEALER_ID, ATTR_LINE_OF_SIGHT, Operation.SET, 4)

    safe_modify_attribute(t_init, PlayerId.ONE, UnitInfo.KING.ID, ATTR_HIT_POINTS, Operation.SET, 9999)
    safe_modify_attribute(t_init, PlayerId.ONE, UnitInfo.KING.ID, ATTR_REGENERATION_RATE, Operation.SET, 5000)
    safe_modify_attribute(t_init, variant.qm_owner, UnitInfo.KING.ID, ATTR_HIT_POINTS, Operation.SET, 9999)
    safe_modify_attribute(t_init, variant.qm_owner, UnitInfo.KING.ID, ATTR_REGENERATION_RATE, Operation.SET, 5000)

    safe_modify_attribute(t_init, variant.citadel_owner, FEITORIA_ID, ATTR_HIT_POINTS, Operation.SET, BALANCE["citadel_hp"])
    add_player_resource(t_init, variant.citadel_owner, RES_BONUS_POP_CAP, 20)
    start_bonus_pop = variant.pop_cap - 250
    if start_bonus_pop > 0:
        for h_p in human_players:
            add_player_resource(t_init, h_p, RES_BONUS_POP_CAP, start_bonus_pop)

    palisade_gate_ids = sorted({
        PALISADE_GATE_SW_NE_ID,
        PALISADE_GATE_NW_SE_ID,
        *(b.ID for k, b in BuildingInfo.__members__.items() if "PALISADE_GATE" in k),
    })
    for h1 in team1_players:
        safe_modify_attribute(t_init, h1, FORTIFIED_PALISADE_ID, ATTR_HIT_POINTS, Operation.ADD, 600)
        for pg_id in palisade_gate_ids:
            safe_modify_attribute(t_init, h1, pg_id, ATTR_HIT_POINTS, Operation.ADD, 600)
        for h2 in team1_players:
            if h1 != h2:
                safe_call(t_init.new_effect.change_diplomacy, source_player=h1, target_player=h2, diplomacy=DiplomacyState.ALLY)
        for ai in ai_players:
            safe_call(t_init.new_effect.change_diplomacy, source_player=h1, target_player=ai, diplomacy=DiplomacyState.ENEMY)
            safe_call(t_init.new_effect.change_diplomacy, source_player=ai, target_player=h1, diplomacy=DiplomacyState.ENEMY)

    for ai1 in ai_players:
        for ai2 in ai_players:
            if ai1 != ai2:
                safe_call(t_init.new_effect.change_diplomacy, source_player=ai1, target_player=ai2, diplomacy=DiplomacyState.ALLY)

    if ally_players:
        research_techs(t_init, ally_players, [TECH_FEUDAL_AGE, TECH_CASTLE_AGE, TECH_MURDER_HOLES, TECH_MASONRY])
        if PlayerId.THREE in ally_players:
            safe_modify_attribute(t_init, PlayerId.THREE, BuildingInfo.CASTLE.ID, ATTR_HIT_POINTS, Operation.ADD, 2000)
            safe_modify_attribute(t_init, PlayerId.THREE, BuildingInfo.GUARD_TOWER.ID, ATTR_HIT_POINTS, Operation.ADD, 500)

    research_techs(t_init, ai_players, [TECH_FEUDAL_AGE, TECH_CASTLE_AGE, TECH_IMPERIAL_AGE])
    research_techs(t_init, [PlayerId.EIGHT], [TECH_FAITH])

    t_ai_smith_feudal = tm.add_trigger("01d_AI_Techs_Feudal_8m30s", enabled=True, looping=False)
    safe_call(t_ai_smith_feudal.new_condition.timer, timer=BALANCE["ai_tech_feudal_sec"])
    research_techs(
        t_ai_smith_feudal,
        ai_players,
        [TECH_FORGING, TECH_SCALE_MAIL, TECH_SCALE_BARDING, TECH_FLETCHING, TECH_BLOODLINES],
    )
    if ally_players:
        research_techs(
            t_ai_smith_feudal,
            ally_players,
            [TECH_FORGING, TECH_SCALE_MAIL, TECH_FLETCHING, TECH_PIKEMAN, TECH_CROSSBOWMAN],
        )
    for ai_p in ai_players:
        safe_modify_attribute(t_ai_smith_feudal, ai_p, HUSSAR_ID, ATTR_HIT_POINTS, Operation.SUBTRACT, 20)
        safe_modify_attribute(t_ai_smith_feudal, ai_p, ELITE_BATTLE_ELEPHANT_ID, ATTR_HIT_POINTS, Operation.SUBTRACT, 20)
    enforce_specialized_unit_caps(t_ai_smith_feudal, ai_players)

    t_ai_smith_castle = tm.add_trigger("01e_AI_Techs_Castle_18m", enabled=True, looping=False)
    safe_call(t_ai_smith_castle.new_condition.timer, timer=BALANCE["ai_tech_castle_sec"])
    research_techs(
        t_ai_smith_castle,
        ai_players,
        [
            TECH_IRON_CASTING,
            TECH_CHAIN_MAIL,
            TECH_SQUIRES,
            TECH_CHAIN_BARDING,
            TECH_BODKIN_ARROW,
            TECH_BALLISTICS,
            TECH_HUSBANDRY,
            TECH_FAITH,
        ],
    )
    if ally_players:
        research_techs(
            t_ai_smith_castle,
            ally_players,
            [TECH_IRON_CASTING, TECH_CHAIN_MAIL, TECH_SQUIRES, TECH_BODKIN_ARROW, TECH_BALLISTICS, TECH_FAITH],
        )
    enforce_specialized_unit_caps(t_ai_smith_castle, ai_players)

    t_ai_smith_imp = tm.add_trigger("01f_AI_Techs_Imperial_34m30s", enabled=True, looping=False)
    safe_call(t_ai_smith_imp.new_condition.timer, timer=BALANCE["ai_tech_imperial_sec"])
    research_techs(
        t_ai_smith_imp,
        ai_players,
        [
            TECH_BLAST_FURNACE,
            TECH_PLATE_MAIL,
            TECH_PLATE_BARDING,
            TECH_BRACER,
            TECH_CHEMISTRY,
            TECH_SIEGE_ENGINEERS,
        ],
    )
    if ally_players:
        research_techs(
            t_ai_smith_imp,
            ally_players,
            [
                TECH_IMPERIAL_AGE,
                TECH_BLAST_FURNACE,
                TECH_PLATE_MAIL,
                TECH_BRACER,
                TECH_CHEMISTRY,
                TECH_ARCHITECTURE,
                TECH_HALBERDIER,
                TECH_ARBALESTER,
                TECH_KEEP,
            ],
        )
    enforce_specialized_unit_caps(t_ai_smith_imp, ai_players)

    building_labels = [
        (balance_king, "Inzynier Balansu (Gora = Trudniej, Dol = Latwiej)"),
        (p2_qm_king, f"Kwatermistrz Twierdzy P{variant.qm_owner.value} (Gora = Wsparcie Militarne, Dol = Konwoj Eko)"),
        (allied_citadel, f"Cytadela Sojuszu P{variant.citadel_owner.value} (Serce Twierdzy - Broncie jej!)"),
        (q1_bldg, "Q1: Karawanseraj (Buduje Mur Handlowy, +30 Pop, +20% Eko)"),
        (q2_bldg, "Q2: Klif Artylerii (+2 Zasiegu, +4 Ataku, Szybkosc)"),
        (q3_bldg, "Q3: Skarbiec (+20 Pop i Duzy Staly Dochod)"),
        (q3_key_keeps[0], "Q3: Baszta Oslonowa Pln. (Cel Kluczowy)"),
        (q3_key_keeps[1], "Q3: Baszta Oslonowa Pld. (Cel Kluczowy)"),
        (q4_bldg, "Q4: Krwawy Oltarz (+30% HP Armii i +40% Produkcji)"),
        (s_g1_north, "G1 Polnocny (Berserkerzy i Petardy)"),
        (s_g1_east,  "G1 Wschodni (Huskarlowie i Wielblady)"),
        (s_g2_snipers, "G2 Akademia (Snajperzy, Mozdzierze i Saperzy)"),
        (g2_snipers_key_bldgs[0], "G2 Akademia - Strzelnica (Cel Kluczowy)"),
        (g2_snipers_key_bldgs[1], "G2 Akademia - Skryptorium (Cel Kluczowy)"),
        (s_g2_mages,   "G2 Klasztor (Arcymagowie i Szakale)"),
        (g2_mages_key_bldgs[0], "G2 Klasztor - Strzelnica Zakonu (Cel Kluczowy)"),
        (g2_mages_key_bldgs[1], "G2 Klasztor - Kaplica Magow (Cel Kluczowy)"),
        (s_g3_north, "G3 Cytadela Pln. (Zelazne Slonie-Tanki)"),
        (g3_north_flank_castles[0], "G3 Pln. - Zamek Boczny Zach. (Zniszcz przed Centralnym!)"),
        (g3_north_flank_castles[1], "G3 Pln. - Zamek Boczny Wsch. (Zniszcz przed Centralnym!)"),
        (s_g3_east,  "G3 Cytadela Wsch. (Slonie Wsch. i Rajdy Handlowe)"),
        (g3_east_flank_castles[0], "G3 Wsch. - Zamek Boczny Zach. (Zniszcz przed Centralnym!)"),
        (g3_east_flank_castles[1], "G3 Wsch. - Zamek Boczny Wsch. (Zniszcz przed Centralnym!)"),
    ]
    for b_unit, label_text in building_labels:
        safe_call(
            t_init.new_effect.change_object_name,
            selected_object_ids=[b_unit.reference_id],
            message=label_text,
        )

    send_highlight_chat(
        t_init, "<YELLOW>",
        f"=== KRONIKI RUBIEZY v7.3.0 ({variant.player_count}P) === Inzynier Balansu P1 czeka w Sanktuarium (4, 138), a Kwatermistrz P2 w komnacie (4, 164) [od 10:00]! W panelu Celow (Objectives) dziala ZEGAR FALI, wywiad Glownego Uderzenia oraz skrot zasad TL;DR!",
        recipients=human_players,
    )

    t_mutate = tm.add_trigger("01b_Apply_Specialized_Unit_Archetypes", enabled=True, looping=False)
    safe_call(t_mutate.new_condition.timer, timer=3)

    for ai_p in ai_players:
        for monk_id in [IMAM_UNIT_ID, UnitInfo.MISSIONARY.ID, UnitInfo.MONK.ID]:
            safe_modify_attribute(t_mutate, ai_p, monk_id, ATTR_MAXIMUM_RANGE, Operation.SET, 0)
            safe_modify_attribute(t_mutate, ai_p, monk_id, ATTR_WORK_RATE, Operation.SET, 0)

        # 1. TARAN-ŻÓŁW / ŻELAZNY SŁOŃ
        safe_modify_attribute(t_mutate, ai_p, ELITE_BATTLE_ELEPHANT_ID, ATTR_HIT_POINTS, Operation.SET, BALANCE["tank_hp"])
        safe_modify_attribute(t_mutate, ai_p, ELITE_BATTLE_ELEPHANT_ID, ATTR_HERO_STATUS, Operation.SET, 1)
        safe_modify_attribute(t_mutate, ai_p, ELITE_BATTLE_ELEPHANT_ID, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["tank_speed"])
        safe_modify_attribute(t_mutate, ai_p, ELITE_BATTLE_ELEPHANT_ID, ATTR_ATTACK, Operation.SET, BALANCE["tank_unit_atk"], armor_class=4)
        safe_modify_attribute(t_mutate, ai_p, ELITE_BATTLE_ELEPHANT_ID, ATTR_ATTACK, Operation.ADD, BALANCE["tank_bldg_bonus"], armor_class=11)
        safe_modify_attribute(t_mutate, ai_p, ELITE_BATTLE_ELEPHANT_ID, ATTR_ATTACK, Operation.ADD, BALANCE["tank_bldg_bonus"], armor_class=21)
        safe_modify_attribute(t_mutate, ai_p, ELITE_BATTLE_ELEPHANT_ID, ATTR_ARMOR, Operation.SET, BALANCE["tank_melee_armor"], armor_class=4)
        safe_modify_attribute(t_mutate, ai_p, ELITE_BATTLE_ELEPHANT_ID, ATTR_ARMOR, Operation.SET, BALANCE["tank_pierce_armor"], armor_class=3)

        # 2. SZAKAL DYWERSYJNY (Eco-Raider Huzar)
        safe_modify_attribute(t_mutate, ai_p, HUSSAR_ID, ATTR_HIT_POINTS, Operation.SET, BALANCE["raider_hp"])
        safe_modify_attribute(t_mutate, ai_p, HUSSAR_ID, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["raider_speed"])
        safe_modify_attribute(t_mutate, ai_p, HUSSAR_ID, ATTR_ATTACK, Operation.SET, BALANCE["raider_atk"], armor_class=4)
        safe_modify_attribute(t_mutate, ai_p, HUSSAR_ID, ATTR_ARMOR, Operation.SET, BALANCE["raider_pierce_armor"], armor_class=3)
        safe_modify_attribute(t_mutate, ai_p, HUSSAR_ID, ATTR_ARMOR, Operation.SET, 0, armor_class=4)

        # 3. ARCYMAG TARCZY (Imam)
        safe_modify_attribute(t_mutate, ai_p, IMAM_UNIT_ID, ATTR_HIT_POINTS, Operation.SET, BALANCE["mage_hp"])
        safe_modify_attribute(t_mutate, ai_p, IMAM_UNIT_ID, ATTR_HERO_STATUS, Operation.SET, 1)
        safe_modify_attribute(t_mutate, ai_p, IMAM_UNIT_ID, ATTR_REGENERATION_RATE, Operation.SET, BALANCE["mage_regen_per_min"])
        safe_modify_attribute(t_mutate, ai_p, IMAM_UNIT_ID, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["mage_speed"])
        safe_modify_attribute(t_mutate, ai_p, IMAM_UNIT_ID, ATTR_ARMOR, Operation.SET, BALANCE["mage_pierce_armor"], armor_class=3)
        safe_modify_attribute(t_mutate, ai_p, IMAM_UNIT_ID, ATTR_ARMOR, Operation.SET, BALANCE["mage_melee_armor"], armor_class=4)

        # 4. MOŹDZIERZ OBLĘŻNICZY (Siege Onager)
        safe_modify_attribute(t_mutate, ai_p, SIEGE_ONAGER_ID, ATTR_HIT_POINTS, Operation.SET, BALANCE["mortar_hp"])
        safe_modify_attribute(t_mutate, ai_p, SIEGE_ONAGER_ID, ATTR_HERO_STATUS, Operation.SET, 1)
        safe_modify_attribute(t_mutate, ai_p, SIEGE_ONAGER_ID, ATTR_ARMOR, Operation.SET, BALANCE["mortar_pierce_armor"], armor_class=3)
        safe_modify_attribute(t_mutate, ai_p, SIEGE_ONAGER_ID, ATTR_ARMOR, Operation.SET, BALANCE["mortar_melee_armor"], armor_class=4)
        safe_modify_attribute(t_mutate, ai_p, SIEGE_ONAGER_ID, ATTR_MAXIMUM_RANGE, Operation.SET, BALANCE["mortar_range"])
        safe_modify_attribute(t_mutate, ai_p, SIEGE_ONAGER_ID, ATTR_MINIMUM_RANGE, Operation.SET, BALANCE["mortar_min_range"])
        safe_modify_attribute(t_mutate, ai_p, SIEGE_ONAGER_ID, ATTR_SEARCH_RADIUS, Operation.SET, 23)
        safe_modify_attribute(t_mutate, ai_p, SIEGE_ONAGER_ID, ATTR_LINE_OF_SIGHT, Operation.SET, 23)
        safe_modify_attribute(t_mutate, ai_p, SIEGE_ONAGER_ID, ATTR_ATTACK_RELOAD_TIME, Operation.SET, BALANCE["mortar_reload"])
        safe_modify_attribute(t_mutate, ai_p, SIEGE_ONAGER_ID, ATTR_BLAST_WIDTH, Operation.SET, BALANCE["mortar_blast_width"])
        safe_modify_attribute(t_mutate, ai_p, SIEGE_ONAGER_ID, ATTR_BLAST_ATTACK_LEVEL, Operation.SET, 2)
        safe_modify_attribute(t_mutate, ai_p, SIEGE_ONAGER_ID, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["mortar_speed"])
        safe_modify_attribute(t_mutate, ai_p, SIEGE_ONAGER_ID, ATTR_ATTACK, Operation.ADD, BALANCE["mortar_bonus_atk"], armor_class=4)
        if ai_p in (PlayerId.SIX, PlayerId.EIGHT):
            for proj_id in ONAGER_PROJECTILE_IDS:
                safe_modify_attribute(
                    t_mutate, ai_p, proj_id, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["mortar_projectile_speed"]
                )

        # 5. SNAJPER IMPERIALNY (Elitarny Janczar)
        safe_modify_attribute(t_mutate, ai_p, UnitInfo.ELITE_JANISSARY.ID, ATTR_HIT_POINTS, Operation.SET, BALANCE["sniper_hp"])
        safe_modify_attribute(t_mutate, ai_p, UnitInfo.ELITE_JANISSARY.ID, ATTR_HERO_STATUS, Operation.SET, 1)
        safe_modify_attribute(t_mutate, ai_p, UnitInfo.ELITE_JANISSARY.ID, ATTR_MAXIMUM_RANGE, Operation.SET, BALANCE["sniper_range"])
        safe_modify_attribute(t_mutate, ai_p, UnitInfo.ELITE_JANISSARY.ID, ATTR_SEARCH_RADIUS, Operation.SET, 21)
        safe_modify_attribute(t_mutate, ai_p, UnitInfo.ELITE_JANISSARY.ID, ATTR_LINE_OF_SIGHT, Operation.SET, 21)
        safe_modify_attribute(t_mutate, ai_p, UnitInfo.ELITE_JANISSARY.ID, ATTR_ATTACK_RELOAD_TIME, Operation.SET, BALANCE["sniper_reload"])
        safe_modify_attribute(t_mutate, ai_p, UnitInfo.ELITE_JANISSARY.ID, ATTR_ATTACK, Operation.ADD, BALANCE["sniper_bonus_atk"], armor_class=3)

        # 6. BERSERKERZY I KAMIKAZE
        for kamikaze_id in [PETARD_ID, FLAMING_CAMEL_ID]:
            safe_modify_attribute(t_mutate, ai_p, kamikaze_id, ATTR_HIT_POINTS, Operation.SET, BALANCE["kamikaze_hp"])
            safe_modify_attribute(t_mutate, ai_p, kamikaze_id, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["kamikaze_speed"])
            safe_modify_attribute(t_mutate, ai_p, kamikaze_id, ATTR_BLAST_WIDTH, Operation.SET, BALANCE["kamikaze_blast_width"])
            safe_modify_attribute(t_mutate, ai_p, kamikaze_id, ATTR_ATTACK, Operation.ADD, BALANCE["kamikaze_bonus_atk"], armor_class=4)
            safe_modify_attribute(t_mutate, ai_p, kamikaze_id, ATTR_ARMOR, Operation.SET, 0, armor_class=3)

        safe_modify_attribute(t_mutate, ai_p, ELITE_BERSERK_ID, ATTR_HIT_POINTS, Operation.SET, BALANCE["berserk_hp"])
        safe_modify_attribute(t_mutate, ai_p, ELITE_BERSERK_ID, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["berserk_speed"])
        safe_modify_attribute(t_mutate, ai_p, ELITE_BERSERK_ID, ATTR_ATTACK, Operation.ADD, BALANCE["berserk_bonus_atk"], armor_class=4)
        safe_modify_attribute(t_mutate, ai_p, ELITE_BERSERK_ID, ATTR_ARMOR, Operation.SET, 0, armor_class=3)

    # 7. WIELKI CHAN SUBOTAI (P8 - Finałowy Boss Ostatniego Szturmu)
    safe_modify_attribute(t_mutate, PlayerId.EIGHT, FINAL_BOSS_HERO_ID, ATTR_HIT_POINTS, Operation.SET, BALANCE["final_boss_hp"])
    safe_modify_attribute(t_mutate, PlayerId.EIGHT, FINAL_BOSS_HERO_ID, ATTR_HERO_STATUS, Operation.SET, 1)
    safe_modify_attribute(t_mutate, PlayerId.EIGHT, FINAL_BOSS_HERO_ID, ATTR_ARMOR, Operation.SET, BALANCE["final_boss_melee_armor"], armor_class=4)
    safe_modify_attribute(t_mutate, PlayerId.EIGHT, FINAL_BOSS_HERO_ID, ATTR_ARMOR, Operation.SET, BALANCE["final_boss_pierce_armor"], armor_class=3)
    safe_modify_attribute(t_mutate, PlayerId.EIGHT, FINAL_BOSS_HERO_ID, ATTR_ATTACK, Operation.SET, BALANCE["final_boss_atk"], armor_class=3)
    safe_modify_attribute(t_mutate, PlayerId.EIGHT, FINAL_BOSS_HERO_ID, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["final_boss_speed"])

    # 8. KURIER CHANA (P8 - Relic Cart 1304, wóz z rozkazami między falami)
    safe_modify_attribute(t_mutate, PlayerId.EIGHT, COURIER_UNIT_ID, ATTR_HIT_POINTS, Operation.SET, BALANCE["courier_hp"])
    safe_modify_attribute(t_mutate, PlayerId.EIGHT, COURIER_UNIT_ID, ATTR_HERO_STATUS, Operation.SET, 1)
    safe_modify_attribute(t_mutate, PlayerId.EIGHT, COURIER_UNIT_ID, ATTR_MOVEMENT_SPEED, Operation.SET, BALANCE["courier_speed"])
    safe_modify_attribute(t_mutate, PlayerId.EIGHT, COURIER_UNIT_ID, ATTR_ARMOR, Operation.SET, BALANCE["courier_melee_armor"], armor_class=4)
    safe_modify_attribute(t_mutate, PlayerId.EIGHT, COURIER_UNIT_ID, ATTR_ARMOR, Operation.SET, BALANCE["courier_pierce_armor"], armor_class=3)

    t_arm_garrisons = tm.add_trigger("01c_Arm_Garrison_Detectors_At_4s", enabled=True, looping=False)
    safe_call(t_arm_garrisons.new_condition.timer, timer=4)

    camp_leash_handles = {
        "Quest1_Caravan": add_guarded_camp_with_leash(
            tm, t_arm_garrisons, "Quest1_Caravan", PlayerId.FIVE, *q1_pos,
            units_spec=scale_comp_by_factor([(UnitInfo.STEPPE_LANCER.ID, 12), (UnitInfo.CROSSBOWMAN.ID, 10), (ELITE_BERSERK_ID, 4)], horde_scale),
            occupied_tiles=occupied_tiles,
            detect_radius=14,
            detect_y2_max=191,
            detect_players=human_players,
        ),
        "Quest2_SniperCliff": add_guarded_camp_with_leash(
            tm, t_arm_garrisons, "Quest2_SniperCliff", PlayerId.SIX, *q2_pos,
            units_spec=scale_comp_by_factor([(UnitInfo.ELITE_JANISSARY.ID, 6), (SIEGE_ONAGER_ID, 1), (UnitInfo.HALBERDIER.ID, 14)], horde_scale),
            occupied_tiles=occupied_tiles,
            detect_players=human_players,
        ),
        "Quest3_SiegeVault": add_guarded_camp_with_leash(
            tm, t_arm_garrisons, "Quest3_SiegeVault", PlayerId.EIGHT, *q3_pos,
            units_spec=scale_comp_by_factor([(UnitInfo.HALBERDIER.ID, 18), (ELITE_BATTLE_ELEPHANT_ID, 2), (UnitInfo.ARBALESTER.ID, 14)], horde_scale),
            occupied_tiles=occupied_tiles,
            detect_players=human_players,
        ),
        "Quest4_BloodAltar": add_guarded_camp_with_leash(
            tm, t_arm_garrisons, "Quest4_BloodAltar", PlayerId.SEVEN, *q4_pos,
            units_spec=scale_comp_by_factor([(UnitInfo.PALADIN.ID, 14), (ELITE_BATTLE_ELEPHANT_ID, 2), (UnitInfo.HALBERDIER.ID, 12)], horde_scale),
            occupied_tiles=occupied_tiles,
            detect_players=human_players,
        ),
        "G1_North": add_guarded_camp_with_leash(
            tm, t_arm_garrisons, "Settle_G1_North", PlayerId.FIVE, *s_coords["G1_North"],
            units_spec=scale_comp_by_factor([(UnitInfo.PIKEMAN.ID, 14), (ELITE_BERSERK_ID, 6), (UnitInfo.CROSSBOWMAN.ID, 8)], horde_scale),
            occupied_tiles=occupied_tiles,
            detect_players=human_players,
        ),
        "G1_East": add_guarded_camp_with_leash(
            tm, t_arm_garrisons, "Settle_G1_East", PlayerId.FIVE, *s_coords["G1_East"],
            units_spec=scale_comp_by_factor([(UnitInfo.HUSKARL.ID, 12), (UnitInfo.PIKEMAN.ID, 10), (FLAMING_CAMEL_ID, 3)], horde_scale),
            occupied_tiles=occupied_tiles,
            detect_players=human_players,
        ),
        "G2_Snipers": add_guarded_camp_with_leash(
            tm, t_arm_garrisons, "Settle_G2_Snipers", PlayerId.SIX, *s_coords["G2_Snipers"],
            units_spec=scale_comp_by_factor([(UnitInfo.ELITE_JANISSARY.ID, 7), (SIEGE_ONAGER_ID, 2), (UnitInfo.HALBERDIER.ID, 16)], horde_scale),
            occupied_tiles=occupied_tiles,
            detect_players=human_players,
        ),
        "G2_Mages": add_guarded_camp_with_leash(
            tm, t_arm_garrisons, "Settle_G2_Mages", PlayerId.SEVEN, *s_coords["G2_Mages"],
            units_spec=scale_comp_by_factor([(UnitInfo.CAVALIER.ID, 14), (HUSSAR_ID, 8), (IMAM_UNIT_ID, 1)], horde_scale),
            occupied_tiles=occupied_tiles,
            detect_players=human_players,
        ),
        "G3_North": add_guarded_camp_with_leash(
            tm, t_arm_garrisons, "Settle_G3_North", PlayerId.EIGHT, *s_coords["G3_North"],
            units_spec=scale_comp_by_factor([(ELITE_BATTLE_ELEPHANT_ID, 3), (UnitInfo.HALBERDIER.ID, 20), (UnitInfo.PALADIN.ID, 12)], horde_scale),
            occupied_tiles=occupied_tiles,
            detect_players=human_players,
        ),
        "G3_East": add_guarded_camp_with_leash(
            tm, t_arm_garrisons, "Settle_G3_East", PlayerId.EIGHT, *s_coords["G3_East"],
            units_spec=scale_comp_by_factor([(ELITE_BATTLE_ELEPHANT_ID, 3), (UnitInfo.ARBALESTER.ID, 20), (SIEGE_ONAGER_ID, 2)], horde_scale),
            occupied_tiles=occupied_tiles,
            detect_players=human_players,
        ),
    }

    # ==============================================================================
    # 6. LOKALNA AURA MAGÓW (AUTOMAT DWUSTANOWY NA REJESTRZE - P7 + LECZENIE 25 HP/3s)
    # ==============================================================================
    r_local = BALANCE["mage_local_radius"]
    mage_aura_center = (110, 114)
    mx1, my1 = max(0, mage_aura_center[0] - r_local), max(0, mage_aura_center[1] - r_local)
    mx2, my2 = min(MAP_SIZE - 1, mage_aura_center[0] + r_local), min(MAP_SIZE - 1, mage_aura_center[1] + r_local)

    global_shielded_units = [spec.unit_id for spec in ENEMY_UNIT_REGISTRY.values() if spec.receives_mage_shield]

    t_shield_on = tm.add_trigger("02a_Mage_Global_Horde_Shield_On", enabled=True, looping=False)
    t_mage_heal_pulse = tm.add_trigger("02b_Mage_AoE_Heal_Pulse_3s", enabled=False, looping=True)
    t_mage_beacon = tm.add_trigger("02c_Mage_Visual_Flare_Beacon_8s", enabled=False, looping=True)
    t_shield_off = tm.add_trigger("02d_Mage_Global_Horde_Shield_Off", enabled=False, looping=False)

    safe_call(
        t_shield_on.new_condition.objects_in_area,
        source_player=PlayerId.SEVEN,
        object_list=IMAM_UNIT_ID,
        area_x1=mx1, area_y1=my1, area_x2=mx2, area_y2=my2,
        quantity=1,
    )
    for u_id in global_shielded_units:
        safe_modify_attribute(t_shield_on, PlayerId.SEVEN, u_id, ATTR_ARMOR, Operation.ADD, BALANCE["mage_shield_armor"], armor_class=3)
        safe_modify_attribute(t_shield_on, PlayerId.SEVEN, u_id, ATTR_ARMOR, Operation.ADD, BALANCE["mage_shield_armor"], armor_class=4)
    safe_call(t_shield_on.new_effect.deactivate_trigger, trigger_id=t_shield_on.trigger_id)
    safe_call(t_shield_on.new_effect.activate_trigger, trigger_id=t_mage_heal_pulse.trigger_id)
    safe_call(t_shield_on.new_effect.activate_trigger, trigger_id=t_mage_beacon.trigger_id)
    safe_call(t_shield_on.new_effect.activate_trigger, trigger_id=t_shield_off.trigger_id)
    send_highlight_chat(
        t_shield_on, "<PURPLE>",
        "[LOKALNA AURA MAGA]: Arcymag na przedpolu Bramy Centralnej dal kolumnie P7 +8/+8 Pancerza oraz leczy (+25 HP/3s) jednostki Hordy w tej strefie! Skupcie na nim ogien!",
        flare_x=114, flare_y=114,
        recipients=human_players,
    )

    safe_call(t_mage_heal_pulse.new_condition.timer, timer=3)
    safe_call(
        t_mage_heal_pulse.new_condition.objects_in_area,
        source_player=PlayerId.SEVEN,
        object_list=IMAM_UNIT_ID,
        area_x1=mx1, area_y1=my1, area_x2=mx2, area_y2=my2,
        quantity=1,
    )
    for ai_p in ai_players:
        safe_call(
            t_mage_heal_pulse.new_effect.heal_object,
            source_player=ai_p,
            area_x1=mx1, area_y1=my1, area_x2=mx2, area_y2=my2,
            quantity=BALANCE["mage_aoe_heal_3s"],
        )

    safe_call(t_mage_beacon.new_condition.timer, timer=20)
    safe_call(
        t_mage_beacon.new_condition.objects_in_area,
        source_player=PlayerId.SEVEN,
        object_list=IMAM_UNIT_ID,
        area_x1=mx1, area_y1=my1, area_x2=mx2, area_y2=my2,
        quantity=1,
    )
    send_highlight_chat(
        t_mage_beacon, "<PURPLE>",
        "[FLARA - ARCYMAG TARCZY]: Arcymag (P7 - 240 HP, regen 5 HP/s) w kregu pochodni przed Brama Centralna leczy (+25 HP/3s) i utrzymuje +8/+8 Pancerza na kolumnie P7!",
        flare_x=114, flare_y=114,
        recipients=human_players,
    )

    safe_call(
        t_shield_off.new_condition.objects_in_area,
        source_player=PlayerId.SEVEN,
        object_list=IMAM_UNIT_ID,
        area_x1=mx1, area_y1=my1, area_x2=mx2, area_y2=my2,
        quantity=1,
        inverted=1,
    )
    for u_id in global_shielded_units:
        safe_modify_attribute(t_shield_off, PlayerId.SEVEN, u_id, ATTR_ARMOR, Operation.SUBTRACT, BALANCE["mage_shield_armor"], armor_class=3)
        safe_modify_attribute(t_shield_off, PlayerId.SEVEN, u_id, ATTR_ARMOR, Operation.SUBTRACT, BALANCE["mage_shield_armor"], armor_class=4)
    safe_call(t_shield_off.new_effect.deactivate_trigger, trigger_id=t_mage_heal_pulse.trigger_id)
    safe_call(t_shield_off.new_effect.deactivate_trigger, trigger_id=t_mage_beacon.trigger_id)
    safe_call(t_shield_off.new_effect.deactivate_trigger, trigger_id=t_shield_off.trigger_id)
    safe_call(t_shield_off.new_effect.activate_trigger, trigger_id=t_shield_on.trigger_id)
    send_highlight_chat(
        t_shield_off, "<GREEN>",
        "[BARIERA PRZELAMANA]: Arcymag zabity! Kolumna P7 traci +8/+8 Pancerza, a leczenie w strefie Bramy Centralnej wygasa!",
        recipients=human_players,
    )

    t_push_inside = tm.add_trigger("02e_Push_Gate_Units_Deep_Into_Base", enabled=False, looping=True)
    safe_call(t_push_inside.new_condition.timer, timer=17)
    # P7 (Saracens / G2_Mages) wystawia Szakale Dywersyjne (HUSSAR_ID) przez Bramę Północną (52, 86)
    # oraz Wschodnią (116, 162) z rozkazem ActionType.MOVE. Wykluczamy P7 z tych stref, aby 02e
    # nie nadpisywał ich rozkazu MOVE rozkazem ATTACK_MOVE. P7 główną armią idzie wyłącznie przez Bramę Centralną.
    non_raider_ai = [PlayerId.FIVE, PlayerId.SIX, PlayerId.EIGHT]
    gate_push_zones = [
        (gate_north[0] - 8, gate_north[1] - 4, gate_north[0] + 8, gate_north[1] + 8, 48, 138, non_raider_ai),
        (gate_center[0] - 8, gate_center[1] - 8, gate_center[0] + 4, gate_center[1] + 8, 54, 146, ai_players),
        (gate_east[0] - 8, gate_east[1] - 8, gate_east[0] + 4, gate_east[1] + 8, 68, 162, non_raider_ai),
        (74, 94, 82, 108, 68, 130, non_raider_ai),
        (98, 135, 112, 144, 68, 146, non_raider_ai),
    ]
    for gx1, gy1, gx2, gy2, p_tx, p_ty, zone_players in gate_push_zones:
        for ai_p in zone_players:
            safe_call(
                t_push_inside.new_effect.attack_move,
                source_player=ai_p,
                area_x1=gx1, area_y1=gy1, area_x2=gx2, area_y2=gy2,
                location_x=p_tx, location_y=p_ty,
            )

    t_start_push = tm.add_trigger("02e_Start_Push_Loop_At_11s", enabled=True, looping=False)
    safe_call(t_start_push.new_condition.timer, timer=11)
    safe_call(t_start_push.new_effect.activate_trigger, trigger_id=t_push_inside.trigger_id)

    # ==============================================================================
    # 7. ROZLACZNA 3-STOPNIOWA ESKALACJA CZASOWA (+17s) + TWARDY LIMIT 65:30
    # ==============================================================================

    t_enable_esc1 = tm.add_trigger("04a_Enable_Escalation_At_20m", enabled=True, looping=False)
    safe_call(t_enable_esc1.new_condition.timer, timer=BALANCE["escalation_start_sec"])
    send_highlight_chat(
        t_enable_esc1, "<ORANGE>",
        f"[WZROST SILY HORDY - BIEG 1]: Rozpoczyna sie mobilizacja Hordy (+{BALANCE['escalation_hp_add']} HP i +{BALANCE['escalation_atk_add']} Ataku co 5 min do 35:18)!",
        recipients=human_players,
    )

    t_escalate1 = tm.add_trigger("04b_Global_Horde_Escalation_Every_5m", enabled=False, looping=True)
    safe_call(t_enable_esc1.new_effect.activate_trigger, trigger_id=t_escalate1.trigger_id)
    safe_call(t_escalate1.new_condition.timer, timer=BALANCE["escalation_interval_sec"])
    add_enemy_combat_buff(
        t_escalate1, ai_players,
        hp_add=BALANCE["escalation_hp_add"], atk_add=BALANCE["escalation_atk_add"],
    )
    send_highlight_chat(
        t_escalate1, "<ORANGE>",
        f"[WZROST SILY HORDY]: Jednostki Hordy otrzymuja +{BALANCE['escalation_hp_add']} HP oraz +{BALANCE['escalation_atk_add']} Ataku!",
        recipients=human_players,
    )

    t_enable_esc2 = tm.add_trigger("04c_Enable_LateGame_Escalation_At_45m", enabled=True, looping=False)
    safe_call(t_enable_esc2.new_condition.timer, timer=BALANCE["late_escalation_start_sec"])
    safe_call(t_enable_esc2.new_effect.deactivate_trigger, trigger_id=t_escalate1.trigger_id)
    send_highlight_chat(
        t_enable_esc2, "<RED>",
        f"[FURIA LATE-GAME - BIEG 2]: Horda przechodzi na drugi bieg mobilizacji (+{BALANCE['late_escalation_hp_add']} HP i +{BALANCE['late_escalation_atk_add']} Ataku co 5 min do 55:18)!",
        recipients=human_players,
    )

    t_escalate2 = tm.add_trigger("04d_LateGame_Horde_Overdrive_Every_5m", enabled=False, looping=True)
    safe_call(t_enable_esc2.new_effect.activate_trigger, trigger_id=t_escalate2.trigger_id)
    safe_call(t_escalate2.new_condition.timer, timer=BALANCE["escalation_interval_sec"])
    add_enemy_combat_buff(
        t_escalate2, ai_players,
        hp_add=BALANCE["late_escalation_hp_add"], atk_add=BALANCE["late_escalation_atk_add"],
    )
    send_highlight_chat(
        t_escalate2, "<RED>",
        f"[FURIA LATE-GAME]: Horda wchodzi w faze pelnej mobilizacji (+{BALANCE['late_escalation_hp_add']} HP, +{BALANCE['late_escalation_atk_add']} Ataku)!",
        recipients=human_players,
    )

    t_enable_esc3 = tm.add_trigger("04e_Enable_Endgame_Escalation_At_55m", enabled=True, looping=False)
    safe_call(t_enable_esc3.new_condition.timer, timer=BALANCE["endgame_escalation_start_sec"])
    safe_call(t_enable_esc3.new_effect.deactivate_trigger, trigger_id=t_escalate2.trigger_id)
    send_highlight_chat(
        t_enable_esc3, "<RED>",
        f"[ESKALACJA ENDGAME - BIEG 3]: Elitarne dywizje Hordy wchodza w trzecia faze (+{BALANCE['endgame_escalation_hp_add']} HP i +{BALANCE['endgame_escalation_atk_add']} Ataku co 5 min do 65:30)!",
        recipients=human_players,
    )

    t_escalate3 = tm.add_trigger("04f_Endgame_Horde_Escalation_Every_5m", enabled=False, looping=True)
    safe_call(t_enable_esc3.new_effect.activate_trigger, trigger_id=t_escalate3.trigger_id)
    safe_call(t_escalate3.new_condition.timer, timer=BALANCE["escalation_interval_sec"])
    add_enemy_combat_buff(
        t_escalate3, ai_players,
        hp_add=BALANCE["endgame_escalation_hp_add"], atk_add=BALANCE["endgame_escalation_atk_add"],
    )
    send_highlight_chat(
        t_escalate3, "<RED>",
        f"[ESKALACJA ENDGAME]: Elitarne dywizje Hordy zyskuja kolejne +{BALANCE['endgame_escalation_hp_add']} HP i +{BALANCE['endgame_escalation_atk_add']} Ataku!",
        recipients=human_players,
    )

    t_cap_esc = tm.add_trigger("04g_Cap_All_Time_Escalation_At_65m", enabled=True, looping=False)
    safe_call(t_cap_esc.new_condition.timer, timer=BALANCE["escalation_cap_sec"])
    safe_call(t_cap_esc.new_effect.deactivate_trigger, trigger_id=t_escalate1.trigger_id)
    safe_call(t_cap_esc.new_effect.deactivate_trigger, trigger_id=t_escalate2.trigger_id)
    safe_call(t_cap_esc.new_effect.deactivate_trigger, trigger_id=t_escalate3.trigger_id)
    send_highlight_chat(
        t_cap_esc, "<AQUA>",
        "[ESKALACJA HORDY] Horda osiągnęła maksymalny pułap furii czasowej (+67 HP, +9 Ataku) — statystyki wrogów nie rosną już z czasem!",
        recipients=human_players,
    )

    # ==============================================================================
    # 8. ZNACZNIKI STANU TRUDNOŚCI, BLOKADA SANKTUARIUM I FAL (ETAP 3A + 3B + 3C)
    # ==============================================================================
    all_settlement_wave_triggers = {
        "G1_North": [], "G1_East": [], "G2_Snipers": [], "G2_Mages": [], "G3_North": [], "G3_East": [],
    }

    if variant.player_count == 4:
        eco_raid_targets = [(32, 118), (76, 120), (32, 168), (76, 172)]
    elif variant.player_count == 3:
        eco_raid_targets = [(32, 118), (76, 120), (76, 170)]
    else:
        eco_raid_targets = [(76, 170), (76, 120)]
    endless_north_eco_target = (32, 118) if PlayerId.THREE in human_players else (76, 120)
    endless_east_eco_target = (76, 172) if PlayerId.FOUR in human_players else (76, 170)
    deep_target_north = (48, 138)
    deep_target_center = (54, 146)
    deep_target_east = (68, 162)

    diff_tags = {-2: "M2", -1: "M1", 0: "0", 1: "P1", 2: "P2"}
    diff_obj_labels = {
        -2: "Poziom Trudnosci (4,138): -2 BARDZO LATWY (-40% fal, -30% HP)",
        -1: "Poziom Trudnosci (4,138): -1 LATWY (-20% fal, -15% HP)",
        0: "Poziom Trudnosci (4,138): 0 DOMYSLNY (100% fal i statystyk)",
        1: "Poziom Trudnosci (4,138): +1 TRUDNY (+25% fal, +15 HP, +2 Atk)",
        2: "Poziom Trudnosci (4,138): +2 EKSTREMALNY (+50% fal, +30 HP, +4 Atk)",
    }
    state_markers = {}
    for lvl, tag in diff_tags.items():
        trig = tm.add_trigger(f"State_Diff_Lvl_{tag}", enabled=(lvl == 0), looping=False)
        safe_call(trig.new_condition.timer, timer=999999)
        set_as_objective(trig, diff_obj_labels[lvl], order=109, is_header=True)
        state_markers[lvl] = trig

    settlement_spawn_configs = {
        "G1_North":   (PlayerId.FIVE,  48, 86,   *deep_target_north),
        "G1_East":    (PlayerId.FIVE,  117, 178, *deep_target_east),
        "G2_Snipers": (PlayerId.SIX,   68, 60,   *deep_target_north),
        "G2_Mages":   (PlayerId.SEVEN, 116, 114, *deep_target_center),
        "G3_North":   (PlayerId.EIGHT, 106, 72,  *deep_target_center),
        "G3_East":    (PlayerId.EIGHT, 156, 152, *deep_target_east),
    }

    wave_definitions = get_wave_definitions()
    w14_def = wave_definitions[-1]
    endless_settlement_comps = {
        "G1_North":   w14_def.g1_north,
        "G1_East":    w14_def.g1_east,
        "G2_Snipers": w14_def.g2_snipers,
        "G2_Mages":   w14_def.g2_mages,
        "G3_North":   w14_def.g3_north,
        "G3_East":    w14_def.g3_east,
    }

    endless_trade_base_comp = [
        (UnitInfo.SIEGE_RAM.ID, 3),
        (UnitInfo.PALADIN.ID, 10 + (14 - 8) * 2),
        (UnitInfo.HEAVY_CAVALRY_ARCHER.ID, 10 + (14 - 8) * 2),
    ]

    t_endless_sapper = tm.add_trigger("03_Endless_Forest_Breach_Assault", enabled=False, looping=False)
    add_spawn_and_attack_effect(
        t_endless_sapper, PlayerId.SIX,
        scale_comp_by_factor([(SIEGE_ONAGER_ID, 2), (UnitInfo.HALBERDIER.ID, 14), (UnitInfo.ELITE_JANISSARY.ID, 8)], horde_scale),
        spawn_x=78, spawn_y=94, target_x=68, target_y=130,
    )
    add_spawn_and_attack_effect(
        t_endless_sapper, PlayerId.SIX,
        scale_comp_by_factor([(SIEGE_ONAGER_ID, 2), (UnitInfo.HALBERDIER.ID, 14), (UnitInfo.ARBALESTER.ID, 10)], horde_scale),
        spawn_x=115, spawn_y=140, target_x=68, target_y=146,
    )
    safe_call(t_endless_sapper.new_effect.deactivate_trigger, trigger_id=t_endless_sapper.trigger_id)
    all_settlement_wave_triggers["G2_Snipers"].append(t_endless_sapper)

    # Ogłoszenie cykliczne Endless (co 10 minut / 600s, start w 102:00 / 6120s)
    t_end_ann = tm.add_trigger("03_Endless_Announce_Loop", enabled=False, looping=True)
    safe_call(t_end_ann.new_condition.timer, timer=BALANCE["endless_repeat_interval"])
    send_highlight_chat(
        t_end_ann, "<RED>",
        "=== [TRYB ENDLESS - NIESKONCZONA HORDA] === Horda rzuca do walki wszystkie rezerwy! Zniszczcie pozostale Settlementy, aby wygrac!",
        flare_x=gate_center[0], flare_y=gate_center[1],
        recipients=human_players,
    )

    t_end_gate_ann = tm.add_trigger("03_Endless_Announce_Gate", enabled=True, looping=False)
    safe_call(t_end_gate_ann.new_condition.timer, timer=w14_def.wave_sec)
    safe_call(t_end_gate_ann.new_effect.activate_trigger, trigger_id=t_end_ann.trigger_id)

    # Indywidualne Bramki Endless dla każdego Settlementu (bez blokowania Sanktuarium)
    endless_gates = {}
    all_endless_variants = []
    for s_key, (ai_p, sx, sy, tx, ty) in settlement_spawn_configs.items():
        end_gate = tm.add_trigger(f"03_Endless_Gate_{s_key}", enabled=False, looping=True)
        safe_call(end_gate.new_condition.timer, timer=BALANCE["endless_repeat_interval"])
        all_settlement_wave_triggers[s_key].append(end_gate)
        endless_gates[s_key] = end_gate

        end_variants = []
        for lvl, tag in diff_tags.items():
            t_end_var = tm.add_trigger(f"03_Endless_{s_key}_Diff_{tag}", enabled=False, looping=False)
            safe_call(t_end_var.new_condition.trigger_active, trigger_id=state_markers[lvl].trigger_id)
            end_army = scale_comp_for_level(scale_comp_by_factor(endless_settlement_comps[s_key], horde_scale), lvl)
            add_spawn_and_attack_effect(t_end_var, ai_p, end_army, spawn_x=sx, spawn_y=sy, target_x=tx, target_y=ty)

            if s_key == "G3_East":
                scaled_trade = scale_comp_for_level(scale_comp_by_factor(endless_trade_base_comp, horde_scale), lvl)
                add_spawn_and_attack_effect(
                    t_end_var, PlayerId.EIGHT, scaled_trade,
                    spawn_x=162, spawn_y=180, target_x=96, target_y=194,
                )
                send_highlight_chat(
                    t_end_var, "<ORANGE>",
                    "[ATAK NA SZLAK HANDLOWY!]: Wydzielony korpus Hordy z taranami uderza na Mur Handlowy na poludniu (162, 184)!",
                    flare_x=162, flare_y=184,
                    recipients=human_players,
                )
            elif s_key == "G2_Mages":
                scaled_raiders = scale_comp_for_level(
                    scale_comp_by_factor([(HUSSAR_ID, w14_def.raider_count)], horde_scale), lvl
                )
                total_r = sum(cnt for _, cnt in scaled_raiders)
                n_north = (total_r + 1) // 2
                n_east = total_r // 2
                if n_north > 0:
                    add_spawn_and_attack_effect(
                        t_end_var, PlayerId.SEVEN, [(HUSSAR_ID, n_north)],
                        spawn_x=52, spawn_y=86,
                        target_x=endless_north_eco_target[0], target_y=endless_north_eco_target[1],
                        ignore_frontline_move_only=True,
                    )
                if n_east > 0:
                    add_spawn_and_attack_effect(
                        t_end_var, PlayerId.SEVEN, [(HUSSAR_ID, n_east)],
                        spawn_x=116, spawn_y=162,
                        target_x=endless_east_eco_target[0], target_y=endless_east_eco_target[1],
                        ignore_frontline_move_only=True,
                    )

            all_settlement_wave_triggers[s_key].append(t_end_var)
            end_variants.append(t_end_var)
            all_endless_variants.append(t_end_var)

        for ev in end_variants:
            safe_call(end_gate.new_effect.activate_trigger, trigger_id=ev.trigger_id)
        if s_key == "G2_Snipers":
            safe_call(end_gate.new_effect.activate_trigger, trigger_id=t_endless_sapper.trigger_id)

        for ev in end_variants:
            for brother in end_variants:
                safe_call(ev.new_effect.deactivate_trigger, trigger_id=brother.trigger_id)

    def add_scaled_breach_variants(
        parent_trig,
        prefix_name: str,
        base_comp: list[tuple[int, int]],
        spawn_x: int,
        spawn_y: int,
        target_x: int,
        target_y: int,
    ):
        breach_variants = []
        variant_base_comp = scale_comp_by_factor(base_comp, horde_scale)
        for lvl, tag in diff_tags.items():
            t_bvar = tm.add_trigger(f"{prefix_name}_Diff_{tag}", enabled=False, looping=False)
            safe_call(t_bvar.new_condition.trigger_active, trigger_id=state_markers[lvl].trigger_id)
            add_spawn_and_attack_effect(
                t_bvar,
                PlayerId.SIX,
                scale_comp_for_level(variant_base_comp, lvl),
                spawn_x=spawn_x,
                spawn_y=spawn_y,
                target_x=target_x,
                target_y=target_y,
            )
            all_settlement_wave_triggers["G2_Snipers"].append(t_bvar)
            breach_variants.append(t_bvar)

        for bv in breach_variants:
            safe_call(parent_trig.new_effect.activate_trigger, trigger_id=bv.trigger_id)
        for bv in breach_variants:
            for brother in breach_variants:
                safe_call(bv.new_effect.deactivate_trigger, trigger_id=brother.trigger_id)

    trade_raid_counts = {8: 10, 10: 14, 13: 18, 14: 22}

    # Harmonogram Fal 1–14 (bez blokowania Sanktuarium i bez Close_Window)
    for w_def in wave_definitions:
        w_num = w_def.wave_num
        w_time = w_def.wave_sec
        w_title = w_def.wave_title

        t_ann = tm.add_trigger(f"03_W{w_num:02d}_Announce", enabled=True, looping=False)
        safe_call(t_ann.new_condition.timer, timer=w_time)
        send_highlight_chat(
            t_ann, "<RED>",
            f"=== [{w_title}] === Po odparciu fali wyjdzcie w pole po Questy i Settlementy!",
            flare_x=gate_center[0], flare_y=gate_center[1],
            recipients=human_players,
        )

        per_settlement_wave = [
            ("G1_North",   PlayerId.FIVE,  w_def.g1_north,   48, 86,   *deep_target_north),
            ("G1_East",    PlayerId.FIVE,  w_def.g1_east,    117, 178, *deep_target_east),
            ("G2_Snipers", PlayerId.SIX,   w_def.g2_snipers, 68, 60,   *deep_target_north),
            ("G2_Mages",   PlayerId.SEVEN, w_def.g2_mages,   116, 114, *deep_target_center),
            ("G3_North",   PlayerId.EIGHT, w_def.g3_north,   106, 72,  *deep_target_center),
            ("G3_East",    PlayerId.EIGHT, w_def.g3_east,    156, 152, *deep_target_east),
        ]

        for s_key, ai_p, comp, sx, sy, tx, ty in per_settlement_wave:
            has_raiders = (s_key == "G2_Mages" and w_def.raider_count > 0)
            has_trade_raid = (s_key == "G3_East" and w_num in trade_raid_counts)
            if not comp and not has_raiders and not has_trade_raid:
                continue

            t_clock = tm.add_trigger(f"03_W{w_num:02d}_{s_key}_Clock", enabled=True, looping=False)
            safe_call(t_clock.new_condition.timer, timer=w_time)
            all_settlement_wave_triggers[s_key].append(t_clock)

            settlement_variants = []
            for lvl, tag in diff_tags.items():
                t_var = tm.add_trigger(f"03_W{w_num:02d}_{s_key}_Diff_{tag}", enabled=False, looping=False)
                safe_call(t_var.new_condition.trigger_active, trigger_id=state_markers[lvl].trigger_id)
                if comp:
                    scaled_comp = scale_comp_for_level(scale_comp_by_factor(comp, horde_scale), lvl)
                    add_spawn_and_attack_effect(t_var, ai_p, scaled_comp, spawn_x=sx, spawn_y=sy, target_x=tx, target_y=ty)

                if has_raiders:
                    eco_tx, eco_ty = eco_raid_targets[w_num % len(eco_raid_targets)]
                    scaled_raiders = scale_comp_for_level(
                        scale_comp_by_factor([(HUSSAR_ID, w_def.raider_count)], horde_scale), lvl
                    )
                    add_spawn_and_attack_effect(
                        t_var, PlayerId.SEVEN, scaled_raiders,
                        spawn_x=116 if w_num % 2 == 0 else 52,
                        spawn_y=162 if w_num % 2 == 0 else 86,
                        target_x=eco_tx, target_y=eco_ty,
                        ignore_frontline_move_only=True,
                    )

                if has_trade_raid:
                    pal_hca_cnt = trade_raid_counts[w_num]
                    trade_raid_comp = [
                        (UnitInfo.SIEGE_RAM.ID, 3),
                        (UnitInfo.PALADIN.ID, pal_hca_cnt),
                        (UnitInfo.HEAVY_CAVALRY_ARCHER.ID, pal_hca_cnt),
                    ]
                    scaled_trade = scale_comp_for_level(scale_comp_by_factor(trade_raid_comp, horde_scale), lvl)
                    add_spawn_and_attack_effect(
                        t_var, PlayerId.EIGHT, scaled_trade,
                        spawn_x=162, spawn_y=180, target_x=96, target_y=194,
                    )
                    send_highlight_chat(
                        t_var, "<ORANGE>",
                        "[ATAK NA SZLAK HANDLOWY!]: Wydzielony korpus Hordy z taranami uderza na Mur Handlowy na poludniu (162, 184)!",
                        flare_x=162, flare_y=184,
                        recipients=human_players,
                    )

                all_settlement_wave_triggers[s_key].append(t_var)
                settlement_variants.append(t_var)

            for v in settlement_variants:
                safe_call(t_clock.new_effect.activate_trigger, trigger_id=v.trigger_id)
            if w_num == 14:
                safe_call(t_clock.new_effect.activate_trigger, trigger_id=endless_gates[s_key].trigger_id)

            for v in settlement_variants:
                for brother in settlement_variants:
                    safe_call(v.new_effect.deactivate_trigger, trigger_id=brother.trigger_id)

        if w_num == 9:
            t_warn_forest_n_2m = tm.add_trigger("03_W09_Forest_Breach_North_Warn_2m", enabled=True, looping=False)
            safe_call(t_warn_forest_n_2m.new_condition.timer, timer=w_time - 120)
            send_highlight_chat(
                t_warn_forest_n_2m, "<ORANGE>",
                "[ALARM SAPERSKI - 2 MINUTY!] Saperzy Hordy szykują wyłom w północnym lesie (78, 95)! Macie 2 minuty na przygotowanie obrony za lasem!",
                flare_x=78, flare_y=95,
                recipients=human_players,
            )
            all_settlement_wave_triggers["G2_Snipers"].append(t_warn_forest_n_2m)

            t_warn_forest_n = tm.add_trigger("03_W09_Forest_Breach_North_Warn", enabled=True, looping=False)
            safe_call(t_warn_forest_n.new_condition.timer, timer=w_time - 30)
            add_scaled_breach_variants(
                t_warn_forest_n,
                "03_W09_Forest_Breach_North_Warn",
                [(SIEGE_ONAGER_ID, 2), (UnitInfo.HALBERDIER.ID, 8)],
                spawn_x=78, spawn_y=90, target_x=78, target_y=95,
            )
            send_highlight_chat(
                t_warn_forest_n, "<ORANGE>",
                "[ALARM SAPERSKI] Za 30 sekund Saperzy Hordy wyrąbią wyłom w północnym lesie (78, 95)!",
                flare_x=78, flare_y=98,
                recipients=human_players,
            )
            all_settlement_wave_triggers["G2_Snipers"].append(t_warn_forest_n)

            t_breach_n = tm.add_trigger("03_W09_Forest_Breach_North_Execute", enabled=True, looping=False)
            safe_call(t_breach_n.new_condition.timer, timer=w_time)
            for tr_u in north_breach_trees:
                safe_call(t_breach_n.new_effect.remove_object, selected_object_ids=[tr_u.reference_id])
            add_scaled_breach_variants(
                t_breach_n,
                "03_W09_Forest_Breach_North_Execute",
                [(SIEGE_ONAGER_ID, 2), (UnitInfo.HALBERDIER.ID, 14), (UnitInfo.ELITE_JANISSARY.ID, 8)],
                spawn_x=78, spawn_y=94, target_x=68, target_y=130,
            )
            send_highlight_chat(
                t_breach_n, "<RED>",
                "[PRZESIEKA WYRABANA!]: Onagery Hordy przebily przejscie przez polnocny las na (78, 100) i wlewaja sie na tyly bazy!",
                flare_x=78, flare_y=102,
                recipients=human_players,
            )
            all_settlement_wave_triggers["G2_Snipers"].append(t_breach_n)

        if w_num == 12:
            t_warn_forest_e_2m = tm.add_trigger("03_W12_Forest_Breach_East_Warn_2m", enabled=True, looping=False)
            safe_call(t_warn_forest_e_2m.new_condition.timer, timer=w_time - 120)
            send_highlight_chat(
                t_warn_forest_e_2m, "<ORANGE>",
                "[ALARM SAPERSKI - 2 MINUTY!] Saperzy Hordy szykują wyłom we wschodnim lesie (109, 140)! Macie 2 minuty na przygotowanie obrony!",
                flare_x=109, flare_y=140,
                recipients=human_players,
            )
            all_settlement_wave_triggers["G2_Snipers"].append(t_warn_forest_e_2m)

            t_warn_forest_e = tm.add_trigger("03_W12_Forest_Breach_East_Warn", enabled=True, looping=False)
            safe_call(t_warn_forest_e.new_condition.timer, timer=w_time - 30)
            add_scaled_breach_variants(
                t_warn_forest_e,
                "03_W12_Forest_Breach_East_Warn",
                [(SIEGE_ONAGER_ID, 2), (UnitInfo.HALBERDIER.ID, 10)],
                spawn_x=115, spawn_y=140, target_x=109, target_y=140,
            )
            send_highlight_chat(
                t_warn_forest_e, "<ORANGE>",
                "[ALARM SAPERSKI] Za 30 sekund Saperzy Hordy wyrąbią wyłom we wschodnim lesie (109, 140)!",
                flare_x=106, flare_y=140,
                recipients=human_players,
            )
            all_settlement_wave_triggers["G2_Snipers"].append(t_warn_forest_e)

            t_breach_e = tm.add_trigger("03_W12_Forest_Breach_East_Execute", enabled=True, looping=False)
            safe_call(t_breach_e.new_condition.timer, timer=w_time)
            for tr_u in east_breach_trees:
                safe_call(t_breach_e.new_effect.remove_object, selected_object_ids=[tr_u.reference_id])
            add_scaled_breach_variants(
                t_breach_e,
                "03_W12_Forest_Breach_East_Execute",
                [(SIEGE_ONAGER_ID, 2), (UnitInfo.HALBERDIER.ID, 16), (UnitInfo.ARBALESTER.ID, 12)],
                spawn_x=115, spawn_y=140, target_x=68, target_y=146,
            )
            send_highlight_chat(
                t_breach_e, "<RED>",
                "[DRUGA PRZESIEKA WYRABANA!]: Onagery Hordy przebily wschodni las na (104, 140)!",
                flare_x=104, flare_y=140,
                recipients=human_players,
            )
            all_settlement_wave_triggers["G2_Snipers"].append(t_breach_e)

    ctx["all_settlement_wave_triggers"] = all_settlement_wave_triggers
    ctx["camp_leash_handles"] = camp_leash_handles
    ctx["deep_target_center"] = deep_target_center
    ctx["deep_target_east"] = deep_target_east
    ctx["deep_target_north"] = deep_target_north
    ctx["endless_triggers"] = [
        t_end_gate_ann,
        t_end_ann,
        t_endless_sapper,
        *endless_gates.values(),
        *all_endless_variants,
    ]
    ctx["escalation_triggers"] = [
        t_enable_esc1,
        t_escalate1,
        t_enable_esc2,
        t_escalate2,
        t_enable_esc3,
        t_escalate3,
        t_cap_esc,
    ]
    ctx["global_shielded_units"] = global_shielded_units
    ctx["mage_aura_triggers"] = (t_shield_on, t_mage_heal_pulse, t_mage_beacon, t_shield_off)
    ctx["state_markers"] = state_markers


def setup_main_thrust_system(tm, ctx: dict) -> dict:
    """
    Główne Uderzenie (v7.2.1 / R18):
    - Od Fali 5 do Fali 14 na `-83s` przed falą 1-tickowa kaskada `Chance` (`33% / 50% / fallback`)
      losuje jedną z 3 bram (`1=Północ`, `2=Centralna`, `3=Wschodnia`), wysyła flarę, czat
      oraz aktywuje baner w Objectives (`order=108`).
    - W chwili spawnu fali odpowiedni z 3 koszyków erowych (`B1: F5-6`, `B2: F7-10`, `B3: F11-14`)
      wystawia posiłki piechoty/łuczników/jazdy (BEZ Słoni, Moździerzy i Imamów), po czym
      `03_MT_PostSpawn_Reset` zeruje `var_main_thrust` i `var_thrust_cancelled`.
    """
    var_main_thrust = ctx["variables"]["var_main_thrust"]
    var_thrust_cancelled = ctx["variables"]["var_thrust_cancelled"]
    state_markers = ctx["state_markers"]
    human_players = ctx["human_players"]
    horde_scale = ctx["variant"].horde_scale

    diff_tags = {-2: "M2", -1: "M1", 0: "0", 1: "P1", 2: "P2"}
    gate_configs = [
        (1, "North", "BRAMA PÓŁNOCNA", "BRAMA POLNOCNA", 48, 100, 48, 86, 48, 138),
        (2, "Center", "BRAMA CENTRALNA", "BRAMA CENTRALNA", 104, 114, 116, 114, 54, 146),
        (3, "East", "BRAMA WSCHODNIA", "BRAMA WSCHODNIA", 104, 162, 117, 178, 68, 162),
    ]

    mt_banners = []
    for g_id, g_key, _, g_obj_label, _, _, _, _, _, _ in gate_configs:
        t_ban = tm.add_trigger(f"03_MT_Banner_{g_key}", enabled=False, looping=False)
        safe_call(t_ban.new_condition.timer, timer=999999)
        set_as_objective(
            t_ban,
            f"[WYWIAD] GLOWNE UDERZENIE kolejnej fali: {g_obj_label}!",
            order=108,
            is_header=True,
        )
        mt_banners.append(t_ban)

    wave_map = {w.wave_num: w for w in get_wave_definitions()}
    roll_clocks = []
    for w_num in range(5, 15):
        w_sec = wave_map[w_num].wave_sec
        t_rc = tm.add_trigger(f"03_MT_W{w_num:02d}_Roll_Clock", enabled=True, looping=False)
        safe_call(t_rc.new_condition.timer, timer=w_sec - BALANCE["main_thrust_lead_sec"])
        roll_clocks.append(t_rc)

    # 1-tickowa kaskada losowania w ścisłej kolejności ID: T_Canc < T1 < T2 < T3
    t_roll_cancelled = tm.add_trigger("03_MT_Roll_Cancelled", enabled=False, looping=False)
    t_roll_north = tm.add_trigger("03_MT_Roll_North", enabled=False, looping=False)
    t_roll_center = tm.add_trigger("03_MT_Roll_Center", enabled=False, looping=False)
    t_roll_east = tm.add_trigger("03_MT_Roll_East", enabled=False, looping=False)
    roll_cascade = [t_roll_cancelled, t_roll_north, t_roll_center, t_roll_east]

    safe_call(
        t_roll_cancelled.new_condition.variable_value,
        variable=var_thrust_cancelled,
        comparison=Comparison.EQUAL,
        quantity=1,
    )
    for r_tr in roll_cascade:
        safe_call(t_roll_cancelled.new_effect.deactivate_trigger, trigger_id=r_tr.trigger_id)
    send_highlight_chat(
        t_roll_cancelled,
        "<GREEN>",
        "[WYWIAD] Przechwycenie Kuriera Chana udaremniło nadchodzące Główne Uderzenie!",
        recipients=human_players,
    )

    roll_specs = [
        (t_roll_north, 1, 33, mt_banners[0], 48, 100, "BRAMA PÓŁNOCNA (48, 100)"),
        (t_roll_center, 2, 50, mt_banners[1], 104, 114, "BRAMA CENTRALNA (104, 114)"),
        (t_roll_east, 3, None, mt_banners[2], 104, 162, "BRAMA WSCHODNIA (104, 162)"),
    ]
    for r_tr, g_id, chance_pct, banner_tr, fx, fy, g_msg in roll_specs:
        safe_call(
            r_tr.new_condition.variable_value,
            variable=var_thrust_cancelled,
            comparison=Comparison.EQUAL,
            quantity=0,
        )
        safe_call(
            r_tr.new_condition.variable_value,
            variable=var_main_thrust,
            comparison=Comparison.EQUAL,
            quantity=0,
        )
        if chance_pct is not None:
            safe_call(r_tr.new_condition.chance, quantity=chance_pct)

        safe_call(
            r_tr.new_effect.change_variable,
            variable=var_main_thrust,
            operation=Operation.SET,
            quantity=g_id,
        )
        for brother in roll_cascade:
            safe_call(r_tr.new_effect.deactivate_trigger, trigger_id=brother.trigger_id)
        safe_call(r_tr.new_effect.activate_trigger, trigger_id=banner_tr.trigger_id)
        send_highlight_chat(
            r_tr,
            "<ORANGE>",
            f"[WYWIAD] GŁÓWNE UDERZENIE kolejnej fali za 1:23: {g_msg}!",
            flare_x=fx,
            flare_y=fy,
            recipients=human_players,
        )

    for t_rc in roll_clocks:
        safe_call(
            t_rc.new_effect.change_variable,
            variable=var_main_thrust,
            operation=Operation.SET,
            quantity=0,
        )
        for r_tr in roll_cascade:
            safe_call(t_rc.new_effect.activate_trigger, trigger_id=r_tr.trigger_id)

    # Zegary spawnu F5-F14 tworzone PRZED dispatcherami i resetem
    spawn_clocks: list[tuple[int, object]] = []
    for w_num in range(5, 15):
        t_sc = tm.add_trigger(f"03_MT_W{w_num:02d}_Spawn_Clock", enabled=True, looping=False)
        safe_call(t_sc.new_condition.timer, timer=wave_map[w_num].wave_sec)
        spawn_clocks.append((w_num, t_sc))

    basket_dispatchers: dict[str, list] = {"B1": [], "B2": [], "B3": []}
    all_dispatchers = []
    for b_key, b_comp in MAIN_THRUST_BASKETS.items():
        scaled_base = scale_comp_by_factor(b_comp, horde_scale)
        for g_id, g_key, g_chat_label, _, fx, fy, sx, sy, tx, ty in gate_configs:
            for lvl, tag in diff_tags.items():
                t_disp = tm.add_trigger(f"03_MT_{b_key}_{g_key}_Diff_{tag}", enabled=False, looping=False)
                safe_call(
                    t_disp.new_condition.variable_value,
                    variable=var_main_thrust,
                    comparison=Comparison.EQUAL,
                    quantity=g_id,
                )
                safe_call(
                    t_disp.new_condition.variable_value,
                    variable=var_thrust_cancelled,
                    comparison=Comparison.EQUAL,
                    quantity=0,
                )
                safe_call(
                    t_disp.new_condition.trigger_active,
                    trigger_id=state_markers[lvl].trigger_id,
                )
                scaled_lvl = scale_comp_for_level(scaled_base, lvl)
                add_spawn_and_attack_effect(
                    t_disp,
                    PlayerId.FIVE,
                    scaled_lvl,
                    spawn_x=sx,
                    spawn_y=sy,
                    target_x=tx,
                    target_y=ty,
                )
                send_highlight_chat(
                    t_disp,
                    "<RED>",
                    f"[GŁÓWNE UDERZENIE!] Elitarny korpus szturmowy Hordy naciera na {g_chat_label}!",
                    flare_x=fx,
                    flare_y=fy,
                    recipients=human_players,
                )
                basket_dispatchers[b_key].append(t_disp)
                all_dispatchers.append(t_disp)

    t_post_reset = tm.add_trigger("03_MT_PostSpawn_Reset", enabled=False, looping=False)
    for d_tr in all_dispatchers:
        safe_call(t_post_reset.new_effect.deactivate_trigger, trigger_id=d_tr.trigger_id)
    for b_tr in mt_banners:
        safe_call(t_post_reset.new_effect.deactivate_trigger, trigger_id=b_tr.trigger_id)
    safe_call(
        t_post_reset.new_effect.change_variable,
        variable=var_main_thrust,
        operation=Operation.SET,
        quantity=0,
    )
    safe_call(
        t_post_reset.new_effect.change_variable,
        variable=var_thrust_cancelled,
        operation=Operation.SET,
        quantity=0,
    )

    for w_num, t_sc in spawn_clocks:
        if w_num <= 6:
            b_key = "B1"
        elif w_num <= 10:
            b_key = "B2"
        else:
            b_key = "B3"
        for d_tr in basket_dispatchers[b_key]:
            safe_call(t_sc.new_effect.activate_trigger, trigger_id=d_tr.trigger_id)
        safe_call(t_sc.new_effect.activate_trigger, trigger_id=t_post_reset.trigger_id)

    all_mt_triggers = [
        *mt_banners,
        *roll_clocks,
        *roll_cascade,
        *(tr for _, tr in spawn_clocks),
        *all_dispatchers,
        t_post_reset,
    ]
    ctx["main_thrust_banners"] = mt_banners
    ctx["main_thrust_triggers"] = all_mt_triggers
    return {
        "banners": mt_banners,
        "triggers": all_mt_triggers,
    }


def setup_khan_courier_system(tm, ctx: dict) -> list:
    """
    Kurier Chana (v7.3.0 / R19):
    - Wyrusza 47s po falach F5, F7, F9, F11, F13 jedną z 3 czystych tras (`RELIC_CART` P8, prędkość 0.48).
    - Sygnalizowany 3 pingami z odsłonięciem mgły (`0s`, `45s`, `90s`) oraz nazwą sektora.
    - Przechwycenie w 190s ustawia `var_thrust_cancelled = 1` (anulując najbliższe Główne Uderzenie)
      oraz przyznaje graczom ludzkim po +200 Złota i +200 Żywności (× `eco_reward_mult`).
    """
    var_courier_route = ctx["variables"]["var_courier_route"]
    var_thrust_cancelled = ctx["variables"]["var_thrust_cancelled"]
    human_players = ctx["human_players"]
    eco_mult = ctx["variant"].eco_reward_mult
    mt_banners = ctx["main_thrust_banners"]

    c_gold = scale_eco_reward(BALANCE["courier_reward_gold"], eco_mult)
    c_food = scale_eco_reward(BALANCE["courier_reward_food"], eco_mult)

    wave_map = {w.wave_num: w for w in get_wave_definitions()}
    courier_waves = (5, 7, 9, 11, 13)
    all_courier_triggers = []

    for w_num in courier_waves:
        start_sec = wave_map[w_num].wave_sec + BALANCE["courier_delay_sec"]
        prefix = f"06g_Courier_W{w_num:02d}"

        t_start = tm.add_trigger(f"{prefix}_Start", enabled=True, looping=False)
        safe_call(t_start.new_condition.timer, timer=start_sec)

        t_routes = [
            tm.add_trigger(f"{prefix}_Route_{r_id}", enabled=False, looping=False)
            for r_id in (1, 2, 3)
        ]
        t_flares_45 = [
            tm.add_trigger(f"{prefix}_Flare45_R{r_id}", enabled=False, looping=False)
            for r_id in (1, 2, 3)
        ]
        t_flares_90 = [
            tm.add_trigger(f"{prefix}_Flare90_R{r_id}", enabled=False, looping=False)
            for r_id in (1, 2, 3)
        ]
        t_confirm = tm.add_trigger(f"{prefix}_Confirm", enabled=False, looping=False)
        t_reached = [
            tm.add_trigger(f"{prefix}_Reached_{r_id}", enabled=False, looping=False)
            for r_id in (1, 2, 3)
        ]
        t_timeout = tm.add_trigger(f"{prefix}_Timeout_190s", enabled=False, looping=False)
        t_killed = tm.add_trigger(f"{prefix}_Killed", enabled=False, looping=False)

        episode_triggers = [
            t_start,
            *t_routes,
            *t_flares_45,
            *t_flares_90,
            t_confirm,
            *t_reached,
            t_timeout,
            t_killed,
        ]
        all_courier_triggers.extend(episode_triggers)

        safe_call(
            t_start.new_effect.change_variable,
            variable=var_courier_route,
            operation=Operation.SET,
            quantity=0,
        )
        for tr_act in [*t_routes, t_confirm, t_timeout]:
            safe_call(t_start.new_effect.activate_trigger, trigger_id=tr_act.trigger_id)

        chance_map = {1: 33, 2: 50, 3: None}
        for idx, r_id in enumerate((1, 2, 3)):
            pts = COURIER_ROUTES[r_id]
            sx, sy = pts[0]
            mid_x, mid_y = pts[2]
            q3_x, q3_y = pts[3]
            ex, ey = pts[-1]
            sector = COURIER_ROUTE_SECTORS[r_id]

            t_r = t_routes[idx]
            safe_call(
                t_r.new_condition.variable_value,
                variable=var_courier_route,
                comparison=Comparison.EQUAL,
                quantity=0,
            )
            if chance_map[r_id] is not None:
                safe_call(t_r.new_condition.chance, quantity=chance_map[r_id])

            safe_call(
                t_r.new_effect.change_variable,
                variable=var_courier_route,
                operation=Operation.SET,
                quantity=r_id,
            )
            for brother in t_routes:
                safe_call(t_r.new_effect.deactivate_trigger, trigger_id=brother.trigger_id)

            safe_call(
                t_r.new_effect.create_object,
                source_player=PlayerId.EIGHT,
                object_list_unit_id=COURIER_UNIT_ID,
                location_x=sx,
                location_y=sy,
            )
            for wx, wy in pts[1:]:
                safe_call(
                    t_r.new_effect.task_object,
                    source_player=PlayerId.EIGHT,
                    object_list_unit_id=COURIER_UNIT_ID,
                    area_x1=max(0, sx - 2),
                    area_y1=max(0, sy - 2),
                    area_x2=min(MAP_SIZE - 1, sx + 2),
                    area_y2=min(MAP_SIZE - 1, sy + 2),
                    location_x=wx,
                    location_y=wy,
                    action_type=ActionType.MOVE,
                    queue_action=1,
                )

            safe_call(t_r.new_effect.activate_trigger, trigger_id=t_reached[idx].trigger_id)
            safe_call(t_r.new_effect.activate_trigger, trigger_id=t_flares_45[idx].trigger_id)
            safe_call(t_r.new_effect.activate_trigger, trigger_id=t_flares_90[idx].trigger_id)
            send_highlight_chat(
                t_r,
                "<YELLOW>",
                f"[KURIER CHANA - SEKTOR {sector}] Zwiadowcy wykryli wóz z rozkazami Hordy! Przechwyć go w 190 s, by anulować następne Główne Uderzenie!",
                flare_x=sx,
                flare_y=sy,
                recipients=human_players,
                reveal=True,
            )

            for t_fl, delay_s, fx, fy in (
                (t_flares_45[idx], 45, mid_x, mid_y),
                (t_flares_90[idx], 90, q3_x, q3_y),
            ):
                safe_call(t_fl.new_condition.timer, timer=delay_s)
                safe_call(
                    t_fl.new_condition.objects_in_area,
                    source_player=PlayerId.EIGHT,
                    object_list=COURIER_UNIT_ID,
                    object_state=ObjectState.ALIVE,
                    area_x1=0,
                    area_y1=0,
                    area_x2=MAP_SIZE - 1,
                    area_y2=MAP_SIZE - 1,
                    quantity=1,
                )
                send_highlight_chat(
                    t_fl,
                    "<YELLOW>",
                    f"[KURIER CHANA - SEKTOR {sector}] Wóz z rozkazami Hordy wciąż w drodze ({delay_s}s) — przechwyć go!",
                    flare_x=fx,
                    flare_y=fy,
                    recipients=human_players,
                    reveal=True,
                )

            t_re = t_reached[idx]
            safe_call(
                t_re.new_condition.objects_in_area,
                source_player=PlayerId.EIGHT,
                object_list=COURIER_UNIT_ID,
                object_state=ObjectState.ALIVE,
                area_x1=max(0, ex - 4),
                area_y1=max(0, ey - 4),
                area_x2=min(MAP_SIZE - 1, ex + 4),
                area_y2=min(MAP_SIZE - 1, ey + 4),
                quantity=1,
            )
            for deact_tr in [t_killed, t_confirm, t_timeout, *t_reached, *t_flares_45, *t_flares_90]:
                safe_call(t_re.new_effect.deactivate_trigger, trigger_id=deact_tr.trigger_id)
            safe_call(
                t_re.new_effect.remove_object,
                source_player=PlayerId.EIGHT,
                object_list_unit_id=COURIER_UNIT_ID,
                area_x1=max(0, ex - 5),
                area_y1=max(0, ey - 5),
                area_x2=min(MAP_SIZE - 1, ex + 5),
                area_y2=min(MAP_SIZE - 1, ey + 5),
            )
            send_highlight_chat(
                t_re,
                "<ORANGE>",
                f"[KURIER CHANA - SEKTOR {sector}] Wóz z rozkazami dotarł do obozu Hordy — następne Główne Uderzenie pozostaje aktywne!",
                flare_x=ex,
                flare_y=ey,
                recipients=human_players,
            )

        safe_call(
            t_confirm.new_condition.objects_in_area,
            source_player=PlayerId.EIGHT,
            object_list=COURIER_UNIT_ID,
            object_state=ObjectState.ALIVE,
            area_x1=0,
            area_y1=0,
            area_x2=MAP_SIZE - 1,
            area_y2=MAP_SIZE - 1,
            quantity=1,
        )
        safe_call(t_confirm.new_effect.activate_trigger, trigger_id=t_killed.trigger_id)

        safe_call(t_timeout.new_condition.timer, timer=BALANCE["courier_timeout_sec"])
        for deact_tr in [t_killed, t_confirm, *t_reached, *t_flares_45, *t_flares_90]:
            safe_call(t_timeout.new_effect.deactivate_trigger, trigger_id=deact_tr.trigger_id)
        safe_call(
            t_timeout.new_effect.remove_object,
            source_player=PlayerId.EIGHT,
            object_list_unit_id=COURIER_UNIT_ID,
            area_x1=0,
            area_y1=0,
            area_x2=MAP_SIZE - 1,
            area_y2=MAP_SIZE - 1,
        )

        safe_call(
            t_killed.new_condition.objects_in_area,
            source_player=PlayerId.EIGHT,
            object_list=COURIER_UNIT_ID,
            object_state=ObjectState.ALIVE,
            area_x1=0,
            area_y1=0,
            area_x2=MAP_SIZE - 1,
            area_y2=MAP_SIZE - 1,
            quantity=1,
            inverted=1,
        )
        for deact_tr in [t_timeout, *t_reached, *t_flares_45, *t_flares_90]:
            safe_call(t_killed.new_effect.deactivate_trigger, trigger_id=deact_tr.trigger_id)
        safe_call(
            t_killed.new_effect.change_variable,
            variable=var_thrust_cancelled,
            operation=Operation.SET,
            quantity=1,
        )
        for ban_tr in mt_banners:
            safe_call(t_killed.new_effect.deactivate_trigger, trigger_id=ban_tr.trigger_id)
        for h_p in human_players:
            add_player_resource(t_killed, h_p, RES_GOLD, c_gold)
            add_player_resource(t_killed, h_p, RES_FOOD, c_food)
        send_highlight_chat(
            t_killed,
            "<GREEN>",
            f"[KURIER PRZECHWYCONY!] Wóz z rozkazami Chana zniszczony! Następne Główne Uderzenie ANULOWANE (+{c_gold} Złota, +{c_food} Żywności dla każdego)!",
            recipients=human_players,
        )

    ctx["courier_triggers"] = all_courier_triggers
    return all_courier_triggers


def setup_gate_overload_alerts(tm, ctx: dict) -> list:
    """
    Alerty Przeciążenia Bramy (v7.3.0 / R19):
    - Startery `5s / 13s / 19s` uruchamiają pętle `timer=30` (zawsze w `:05/:35`, `:13/:43`, `:19/:49`,
      zero kolizji z `:00/:30` fal) zliczające `P5-P8` w strefie bramy przez `count_units_into_variable`.
    - Przekroczenie progu (`4P: >=35`, `3P: >=28`, `2P: >=22`) uruchamia alarm SOS, flarę 274,
      dźwięk `SOUND_ALARM` i cooldown `60s`.
    """
    ai_players = ctx["ai_players"]
    human_players = ctx["human_players"]
    threshold = ctx["variant"].gate_alert_threshold
    var_tmp = ctx["variables"]["var_gate_tmp"]

    gate_specs = [
        ("North", 5, (36, 86, 60, 110), 48, 100, "BRAMA PÓŁNOCNA", ctx["variables"]["var_gate_north"]),
        ("Center", 13, (92, 102, 118, 126), 104, 114, "BRAMA CENTRALNA", ctx["variables"]["var_gate_center"]),
        ("East", 19, (92, 150, 118, 174), 104, 162, "BRAMA WSCHODNIA", ctx["variables"]["var_gate_east"]),
    ]

    all_alert_triggers = []
    for g_key, phase_s, (ax1, ay1, ax2, ay2), gx, gy, g_label, var_gate in gate_specs:
        t_start = tm.add_trigger(f"06h_Gate_Alert_{g_key}_Start_{phase_s}s", enabled=True, looping=False)
        t_count = tm.add_trigger(f"06h_Gate_Alert_{g_key}_Count_30s", enabled=False, looping=True)
        t_fire = tm.add_trigger(f"06h_Gate_Alert_{g_key}_Fire", enabled=True, looping=False)
        t_cd = tm.add_trigger(f"06h_Gate_Alert_{g_key}_Cooldown_60s", enabled=False, looping=True)
        all_alert_triggers.extend([t_start, t_count, t_fire, t_cd])

        safe_call(t_start.new_condition.timer, timer=phase_s)
        safe_call(t_start.new_effect.activate_trigger, trigger_id=t_count.trigger_id)

        safe_call(t_count.new_condition.timer, timer=BALANCE["gate_alert_interval_sec"])
        safe_call(
            t_count.new_effect.change_variable,
            variable=var_gate,
            operation=Operation.SET,
            quantity=0,
        )
        for ai_p in ai_players:
            safe_call(
                t_count.new_effect.count_units_into_variable,
                source_player=ai_p,
                area_x1=ax1,
                area_y1=ay1,
                area_x2=ax2,
                area_y2=ay2,
                variable2=var_tmp,
            )
            safe_call(
                t_count.new_effect.modify_variable_by_variable,
                variable=var_gate,
                operation=Operation.ADD,
                variable2=var_tmp,
            )

        safe_call(
            t_fire.new_condition.variable_value,
            variable=var_gate,
            comparison=Comparison.LARGER_OR_EQUAL,
            quantity=threshold,
        )
        safe_call(
            t_fire.new_effect.change_variable,
            variable=var_gate,
            operation=Operation.SET,
            quantity=0,
        )
        safe_call(t_fire.new_effect.deactivate_trigger, trigger_id=t_count.trigger_id)
        safe_call(t_fire.new_effect.activate_trigger, trigger_id=t_cd.trigger_id)
        send_highlight_chat(
            t_fire,
            "<RED>",
            f"[SOS - {g_label}] Krytyczne przeciążenie sektora — wymagane natychmiastowe wsparcie!",
            flare_x=gx,
            flare_y=gy,
            recipients=human_players,
            sound_name=SOUND_ALARM,
        )

        safe_call(t_cd.new_condition.timer, timer=BALANCE["gate_alert_cooldown_sec"])
        safe_call(t_cd.new_effect.activate_trigger, trigger_id=t_count.trigger_id)
        safe_call(t_cd.new_effect.activate_trigger, trigger_id=t_fire.trigger_id)
        safe_call(t_cd.new_effect.deactivate_trigger, trigger_id=t_cd.trigger_id)

    ctx["gate_alert_triggers"] = all_alert_triggers
    return all_alert_triggers


def setup_khan_guard_system(tm, ctx: dict) -> list:
    """
    Stała Gwardia Chana (v7.3.0 / R19):
    - Towarzyszy falom W06–W14 na Bramie Centralnej `(116, 114) -> (54, 146)` jako oddział `PlayerId.EIGHT`.
    - NIE jest wyłączana przez pojedyncze Settlementy — wygasza ją dopiero finał `07a_All_Settlements_Destroyed_Boss_Warning`.
    """
    state_markers = ctx["state_markers"]
    horde_scale = ctx["variant"].horde_scale
    diff_tags = {-2: "M2", -1: "M1", 0: "0", 1: "P1", 2: "P2"}
    wave_map = {w.wave_num: w for w in get_wave_definitions()}

    kg_clocks: list[tuple[int, object]] = []
    for w_num in range(6, 15):
        t_clk = tm.add_trigger(f"03_KG_W{w_num:02d}_Clock", enabled=True, looping=False)
        safe_call(t_clk.new_condition.timer, timer=wave_map[w_num].wave_sec)
        kg_clocks.append((w_num, t_clk))

    dispatchers_by_tier: dict[str, list] = {"early": [], "late": []}
    for tier_key, tier_label in (("early", "Early"), ("late", "Late")):
        scaled_base = scale_comp_by_factor(KHAN_GUARD_COMPS[tier_key], horde_scale)
        tier_triggers = []
        for lvl, tag in diff_tags.items():
            t_disp = tm.add_trigger(f"03_KG_{tier_label}_Diff_{tag}", enabled=False, looping=False)
            safe_call(
                t_disp.new_condition.trigger_active,
                trigger_id=state_markers[lvl].trigger_id,
            )
            add_spawn_and_attack_effect(
                t_disp,
                PlayerId.EIGHT,
                scale_comp_for_level(scaled_base, lvl),
                spawn_x=116,
                spawn_y=114,
                target_x=54,
                target_y=146,
            )
            tier_triggers.append(t_disp)
        for t_disp in tier_triggers:
            for brother in tier_triggers:
                safe_call(t_disp.new_effect.deactivate_trigger, trigger_id=brother.trigger_id)
        dispatchers_by_tier[tier_key] = tier_triggers

    for w_num, t_clk in kg_clocks:
        tier_key = "early" if w_num <= 8 else "late"
        for t_disp in dispatchers_by_tier[tier_key]:
            safe_call(t_clk.new_effect.activate_trigger, trigger_id=t_disp.trigger_id)

    all_kg_triggers = [
        *(tr for _, tr in kg_clocks),
        *dispatchers_by_tier["early"],
        *dispatchers_by_tier["late"],
    ]
    ctx["khan_guard_triggers"] = all_kg_triggers
    return all_kg_triggers
