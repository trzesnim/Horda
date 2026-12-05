from AoE2ScenarioParser.datasets.buildings import BuildingInfo
from AoE2ScenarioParser.datasets.players import PlayerId
from AoE2ScenarioParser.datasets.trigger_lists import (
    ActionType,
    Comparison,
    ObjectState,
    ObjectType,
    Operation,
)
from AoE2ScenarioParser.datasets.units import UnitInfo

from horde_config import (
    ATTR_ARMOR,
    ATTR_ATTACK,
    ATTR_HIT_POINTS,
    ATTR_MAXIMUM_RANGE,
    ATTR_MOVEMENT_SPEED,
    ATTR_SEARCH_RADIUS,
    ATTR_WORK_RATE,
    BALANCE,
    COURIER_UNIT_ID,
    ELITE_BATTLE_ELEPHANT_ID,
    ENEMY_UNIT_REGISTRY,
    FEITORIA_ID,
    FINAL_BOSS_HERO_ID,
    FLARE_UNIT_ID,
    IMAM_UNIT_ID,
    MAP_REVEALER_ID,
    MAP_SIZE,
    PLAYER_CAVALRY_UNITS,
    PLAYER_INFANTRY_UNITS,
    PLAYER_MOUNTED_RANGED_UNITS,
    PLAYER_PROD_BUILDINGS,
    PLAYER_RANGED_UNITS,
    RELIC_ID,
    RES_BONUS_POP_CAP,
    RES_FOOD,
    RES_GOLD,
    RES_STONE,
    RES_WOOD,
    SOUND_ALARM,
    SOUND_BOSS_HORN,
    SOUND_TRIBUTE,
    TECH_BALLISTICS,
    TECH_CHEMISTRY,
    TECH_SIEGE_ENGINEERS,
    TECH_THUMB_RING,
    get_wave_definitions,
    scale_eco_reward,
)
from horde_waves import (
    add_enemy_combat_buff,
    add_garrison_spawn_effect,
    add_player_resource,
    add_spawn_and_attack_effect,
    research_techs,
    safe_call,
    safe_modify_attribute,
    scale_comp_by_factor,
    send_highlight_chat,
    set_as_objective,
    setup_gate_overload_alerts,
    setup_khan_courier_system,
    setup_khan_guard_system,
    setup_main_thrust_system,
)


def format_mm_ss(sec: int) -> str:
    return f"{sec // 60}:{sec % 60:02d}"


def setup_wave_countdown_timer(tm, ctx: dict | None = None) -> tuple[list, object]:
    """
    Stabilny, odporny na crashe licznik czasu do następnej fali w panelu Celów (Objectives).
    Używa statycznych banerów UI z `timer=999999` (nigdy nie ulegają przekreśleniu ani wykonaniu)
    przełączanych co 30s przez triggery zegarowe za pomocą `activate_trigger` / `deactivate_trigger`.
    Zero użycia niebezpiecznego efektu `display_timer`.
    """
    wave_defs = get_wave_definitions()
    milestones = [(w.wave_num, w.wave_sec) for w in wave_defs]

    endless_start = BALANCE["endless_start_sec"]
    endless_interval_str = format_mm_ss(BALANCE["endless_repeat_interval"])
    endless_start_str = format_mm_ss(endless_start)

    ui_steps: list[tuple[int, str, str | None]] = [
        (0, "Zegar Fali: Fala 1/14 za 8:30 (uderzenie 8:30)", None),
    ]

    for t in range(30, endless_start + 1, 30):
        next_w = None
        for w_num, w_sec in milestones:
            if w_sec > t:
                next_w = (w_num, w_sec)
                break
        if next_w is not None:
            w_num, w_sec = next_w
            rem = w_sec - t
            label = f"Zegar Fali: Fala {w_num}/14 za {format_mm_ss(rem)} (uderzenie {format_mm_ss(w_sec)})"
            chat_warn = None
            if rem == 60:
                chat_warn = f"[ZEGAR FALI]: Pozostala 1 minuta do uderzenia Fali {w_num}/14 ({format_mm_ss(w_sec)})!"
            elif w_num == 1 and rem == 30:
                chat_warn = "[ZEGAR FALI]: Pozostalo 30 sekund do Pierwszej Fali Hordy (8:30)!"
            ui_steps.append((t, label, chat_warn))
        elif t < endless_start:
            rem = endless_start - t
            label = f"Zegar Fali: Tryb Endless za {format_mm_ss(rem)} (od {endless_start_str} co {endless_interval_str})"
            chat_warn = None
            if rem == 60:
                chat_warn = f"[ZEGAR FALI]: Pozostala 1 minuta do pierwszego szturmu TRYBU ENDLESS ({endless_start_str})!"
            ui_steps.append((t, label, chat_warn))
        else:
            label = f"Zegar Fali: TRYB ENDLESS AKTYWNY (szturm co {endless_interval_str})"
            ui_steps.append((t, label, None))

    human_players = ctx.get("human_players") if ctx is not None else None
    variant = ctx.get("variant") if ctx is not None else None
    p_count = variant.player_count if variant is not None else 4

    if p_count == 4:
        tldr_cel = "[TL;DR - ZASADY W 30 SEKUND] Bron Cytadeli P2 (54,146; 6000 HP, ponizej 40% Ostatnia Reduta +1000 HP i 12 obroncow!) - jej utrata to porazka! Wyjdz za mury, zniszcz 6 Twierdz Hordy (G1-G3), a po Przedniej Strazy (30s) zgladz Wielkiego Chana Subotaia (6500 HP) przed Brama Centralna."
        tldr_role = "ROLE GRACZY: P1 (Niebieski) = Brama Centralna + Krol w Sanktuarium (4,138) (-2..+2). P2 (Czerwony) = Cytadela, handel, obrona chlopow przed Szakalami + Kwatermistrz (4,164) od 10:00 co 4 min (Autopilot po 107s daje 60% Eko). P3 (Zielony) = Brama Polnocna (52:00 alarm, 54:00 wylom!). P4 (Zolty) = Brama Wschodnia (74:00 alarm, 76:00 wylom!) + szlak handlowy."
    elif p_count == 3:
        tldr_cel = "[TL;DR - ZASADY W 30 SEKUND] Bron Cytadeli Sojusznika P4 (54,146; 6000 HP, ponizej 40% Ostatnia Reduta +1000 HP i 12 obroncow!) - jej utrata to porazka! Wyjdz za mury, zniszcz 6 Twierdz Hordy (G1-G3), a po Przedniej Strazy (30s) zgladz Wielkiego Chana Subotaia (6500 HP) przed Brama Centralna."
        tldr_role = "ROLE GRACZY (3P): P1 (Niebieski) = Centrum (76,124), Brama Centralna + Sanktuarium (4,138) (-2..+2). P2 (Czerwony) = Wschod (76,166), Brama Wschodnia, Mur Q1, handel + Kwatermistrz (4,164) od 10:00 co 4 min (Autopilot 107s = 60% Eko). P3 (Zielony) = Polnoc (32,122), Brama Polnocna (52:00 alarm, 54:00 wylom!) + Q2. P4 (Zolty - Pasywne AI) = Straz Cytadeli (limit 12) + Market (46,148)."
    else:
        tldr_cel = "[TL;DR - ZASADY W 30 SEKUND] Bron Cytadeli Sojusznika P4 (54,146; 6000 HP, ponizej 40% Ostatnia Reduta +1000 HP i 12 obroncow!) - jej utrata to porazka! Wyjdz za mury, zniszcz 6 Twierdz Hordy (G1-G3), a po Przedniej Strazy (30s) zgladz Wielkiego Chana Subotaia (6500 HP) przed Brama Centralna."
        tldr_role = "ROLE GRACZY (2P): P1 (Niebieski) = Centrum (76,124), Brama Centralna + wsparcie Polnocy + Sanktuarium (4,138). P2 (Czerwony) = Wschod (76,166), Brama Wschodnia, Mur Q1, handel + Kwatermistrz (4,164) od 10:00 co 4 min (Autopilot 107s = 60% Eko). P3 (Zielony - Pasywne AI) = Garnizon Polnocny (Zamek 48,110 + 2 Wieze, limit 14). P4 (Zolty - Pasywne AI) = Straz Cytadeli (limit 10) + Market (46,148)."

    tldr_modal_defs = [
        ("00_TLDR_Modal_1_Cel", 210, True, tldr_cel),
        ("00_TLDR_Modal_2_Role", 209, False, tldr_role),
        (
            "00_TLDR_Modal_3_Wyprawy",
            208,
            False,
            "WYPRAWY I WYWIAD: Od F5-F14 na -83s przed fala losuje sie GLOWNE UDERZENIE (flara + baner), w F6-F14 naciera GWARDIA CHANA P8, a po F5/F7/F9/F11/F13 jedzie KURIER CHANA (0.48, 3 pingi z odslona 0/45/90s; zabicie anuluje Glowne Uderzenie!). Q3 i G2 wymagaja 3 kluczowych budynkow + oczyszczenia obozu; G3 wymaga 3 Zamkow (boczne daja Centralnemu tarcze +250 HP/2s!) + oczyszczenia obozu!",
        ),
        (
            "00_TLDR_Modal_4_Wrogowie",
            207,
            False,
            "PRIORYTETY W WALCE: (1) Zabijaj najpierw Arcymaga/Imama przed Brama Centralna (+8/+8 pancerza P7 i leczenie +25 HP/3s)! (2) Chron wiesniakow pod TC przed Szakalami (7 ataku)! (3) Reaguj na alerty SOS bram i nie buduj na polanach spawnu Hordy przed bramami.",
        ),
    ]
    for m_name, m_order, m_header, m_text in tldr_modal_defs:
        t_modal = tm.add_trigger(m_name, enabled=True, looping=False)
        safe_call(t_modal.new_condition.timer, timer=999999)
        t_modal.description = m_text
        t_modal.short_description = m_text
        t_modal.description_order = m_order
        t_modal.display_as_objective = 1
        t_modal.display_on_screen = 0
        if m_header and hasattr(t_modal, "header"):
            t_modal.header = 1

    ui_banners = []
    for idx, (t, label, _) in enumerate(ui_steps):
        t_ui = tm.add_trigger(f"00_Wave_Timer_UI_{idx:03d}_{t:04d}s", enabled=(idx == 0), looping=False)
        safe_call(t_ui.new_condition.timer, timer=999999)
        set_as_objective(t_ui, label, order=110, is_header=True)
        ui_banners.append(t_ui)

    tick_triggers = []
    for idx in range(1, len(ui_steps)):
        t, _, chat_warn = ui_steps[idx]
        t_tick = tm.add_trigger(f"00_Wave_Timer_Tick_{idx:03d}_{t:04d}s", enabled=True, looping=False)
        safe_call(t_tick.new_condition.timer, timer=t)
        safe_call(t_tick.new_effect.deactivate_trigger, trigger_id=ui_banners[idx - 1].trigger_id)
        safe_call(t_tick.new_effect.activate_trigger, trigger_id=ui_banners[idx].trigger_id)
        if chat_warn is not None:
            send_highlight_chat(t_tick, "<YELLOW>", chat_warn, recipients=human_players)
        tick_triggers.append(t_tick)

    t_boss_banner = tm.add_trigger("00_Wave_Timer_Boss_Banner", enabled=False, looping=False)
    safe_call(t_boss_banner.new_condition.timer, timer=999999)
    set_as_objective(t_boss_banner, "Zegar Fali: OSTATNI SZTURM WIELKIEGO CHANA!", order=110, is_header=True)

    wave_timer_triggers = [*ui_banners, *tick_triggers]
    if ctx is not None:
        ctx["wave_timer_triggers"] = wave_timer_triggers
        ctx["wave_timer_boss_banner"] = t_boss_banner
    return wave_timer_triggers, t_boss_banner


def setup_allied_passive_garrisons(tm, variant, human_players: list[PlayerId]) -> None:
    ally_players = list(variant.ally_players)
    if not ally_players:
        return

    def add_allied_squad_spawn(
        trig,
        player_id: PlayerId,
        units_spec: list[tuple[int, int]],
        spawn_coords: list[tuple[int, int]],
        area_box: tuple[int, int, int, int],
        order_x: int,
        order_y: int,
    ):
        idx = 0
        for u_id, cnt in units_spec:
            for _ in range(cnt):
                ux, uy = spawn_coords[idx]
                safe_call(
                    trig.new_effect.create_object,
                    source_player=player_id,
                    object_list_unit_id=u_id,
                    location_x=ux,
                    location_y=uy,
                )
                idx += 1
        ax1, ay1, ax2, ay2 = area_box
        safe_call(
            trig.new_effect.attack_move,
            source_player=player_id,
            area_x1=ax1,
            area_y1=ay1,
            area_x2=ax2,
            area_y2=ay2,
            location_x=order_x,
            location_y=order_y,
        )

    if PlayerId.FOUR in ally_players:
        p4_cap = variant.p4_citadel_guard_cap
        p4_coords = [(52, 152), (53, 152), (54, 152), (55, 152)]
        p4_area = (51, 151, 56, 153)
        p4_early_spec = [(UnitInfo.PIKEMAN.ID, 2), (UnitInfo.CROSSBOWMAN.ID, 2)]
        p4_imp_spec = [(UnitInfo.HALBERDIER.ID, 2), (UnitInfo.ARBALESTER.ID, 2)]

        t_p4_start = tm.add_trigger("06f_Ally_P4_Citadel_Start_853s", enabled=True, looping=False)
        t_p4_early = tm.add_trigger("06f_Ally_P4_Citadel_Guard_Early_360s", enabled=False, looping=True)
        t_p4_up = tm.add_trigger("06f_Ally_P4_Citadel_Upgrade_Imp_35m", enabled=True, looping=False)
        t_p4_imp = tm.add_trigger("06f_Ally_P4_Citadel_Guard_Imp_360s", enabled=False, looping=True)

        safe_call(t_p4_start.new_condition.timer, timer=853)
        add_allied_squad_spawn(t_p4_start, PlayerId.FOUR, p4_early_spec, p4_coords, p4_area, 54, 148)
        safe_call(t_p4_start.new_effect.activate_trigger, trigger_id=t_p4_early.trigger_id)
        send_highlight_chat(
            t_p4_start,
            "<AQUA>",
            f"[SOJUSZNIK P4 - STRAZ CYTADELI] Pierwsza gwardia P4 (2x Pikeman + 2x Crossbowman) objela warte wokol Cytadeli (54, 146) — uzupelniana co 6 min do {p4_cap} jedn.!",
            recipients=human_players,
        )

        safe_call(t_p4_early.new_condition.timer, timer=360)
        safe_call(
            t_p4_early.new_condition.objects_in_area,
            source_player=PlayerId.FOUR,
            object_type=ObjectType.MILITARY,
            object_state=ObjectState.ALIVE,
            area_x1=30,
            area_y1=125,
            area_x2=80,
            area_y2=170,
            quantity=p4_cap,
            inverted=1,
        )
        add_allied_squad_spawn(t_p4_early, PlayerId.FOUR, p4_early_spec, p4_coords, p4_area, 54, 148)

        safe_call(t_p4_up.new_condition.timer, timer=2107)
        safe_call(t_p4_up.new_effect.deactivate_trigger, trigger_id=t_p4_early.trigger_id)
        safe_call(t_p4_up.new_effect.activate_trigger, trigger_id=t_p4_imp.trigger_id)

        safe_call(t_p4_imp.new_condition.timer, timer=360)
        safe_call(
            t_p4_imp.new_condition.objects_in_area,
            source_player=PlayerId.FOUR,
            object_type=ObjectType.MILITARY,
            object_state=ObjectState.ALIVE,
            area_x1=30,
            area_y1=125,
            area_x2=80,
            area_y2=170,
            quantity=p4_cap,
            inverted=1,
        )
        add_allied_squad_spawn(t_p4_imp, PlayerId.FOUR, p4_imp_spec, p4_coords, p4_area, 54, 148)

    if PlayerId.THREE in ally_players:
        p3_cap = variant.p3_north_guard_cap
        p3_coords = [(46, 105), (47, 105), (48, 105), (49, 105), (47, 106), (49, 106)]
        p3_area = (45, 104, 50, 107)
        p3_early_spec = [(UnitInfo.PIKEMAN.ID, 3), (UnitInfo.CROSSBOWMAN.ID, 3)]
        p3_imp_spec = [(UnitInfo.HALBERDIER.ID, 3), (UnitInfo.ARBALESTER.ID, 3)]

        t_p3_start = tm.add_trigger("06f_Ally_P3_North_Start_733s", enabled=True, looping=False)
        t_p3_early = tm.add_trigger("06f_Ally_P3_North_Guard_Early_300s", enabled=False, looping=True)
        t_p3_up = tm.add_trigger("06f_Ally_P3_North_Upgrade_Imp_35m", enabled=True, looping=False)
        t_p3_imp = tm.add_trigger("06f_Ally_P3_North_Guard_Imp_300s", enabled=False, looping=True)

        safe_call(t_p3_start.new_condition.timer, timer=733)
        add_allied_squad_spawn(t_p3_start, PlayerId.THREE, p3_early_spec, p3_coords, p3_area, 48, 104)
        safe_call(t_p3_start.new_effect.activate_trigger, trigger_id=t_p3_early.trigger_id)
        send_highlight_chat(
            t_p3_start,
            "<GREEN>",
            f"[SOJUSZNIK P3 - GARNIZON POLNOCNY] Posilki P3 (3x Pikeman + 3x Crossbowman) obsadzily Brame Polnocna (48, 100) — uzupelniane co 5 min do {p3_cap} jedn.!",
            recipients=human_players,
        )

        safe_call(t_p3_early.new_condition.timer, timer=300)
        safe_call(
            t_p3_early.new_condition.objects_in_area,
            source_player=PlayerId.THREE,
            object_type=ObjectType.MILITARY,
            object_state=ObjectState.ALIVE,
            area_x1=15,
            area_y1=95,
            area_x2=75,
            area_y2=140,
            quantity=p3_cap,
            inverted=1,
        )
        add_allied_squad_spawn(t_p3_early, PlayerId.THREE, p3_early_spec, p3_coords, p3_area, 48, 104)

        safe_call(t_p3_up.new_condition.timer, timer=2105)
        safe_call(t_p3_up.new_effect.deactivate_trigger, trigger_id=t_p3_early.trigger_id)
        safe_call(t_p3_up.new_effect.activate_trigger, trigger_id=t_p3_imp.trigger_id)

        safe_call(t_p3_imp.new_condition.timer, timer=300)
        safe_call(
            t_p3_imp.new_condition.objects_in_area,
            source_player=PlayerId.THREE,
            object_type=ObjectType.MILITARY,
            object_state=ObjectState.ALIVE,
            area_x1=15,
            area_y1=95,
            area_x2=75,
            area_y2=140,
            quantity=p3_cap,
            inverted=1,
        )
        add_allied_squad_spawn(t_p3_imp, PlayerId.THREE, p3_imp_spec, p3_coords, p3_area, 48, 104)

    t_contain = tm.add_trigger("06f_Ally_Contain_Inside_Fortress", enabled=True, looping=True)
    safe_call(t_contain.new_condition.timer, timer=5)
    if PlayerId.FOUR in ally_players:
        for bx1, by1, bx2, by2 in [(0, 70, 120, 103), (98, 100, 135, 199)]:
            safe_call(
                t_contain.new_effect.task_object,
                source_player=PlayerId.FOUR,
                object_type=ObjectType.MILITARY,
                area_x1=bx1,
                area_y1=by1,
                area_x2=bx2,
                area_y2=by2,
                location_x=54,
                location_y=148,
                action_type=ActionType.MOVE,
            )
    if PlayerId.THREE in ally_players:
        safe_call(
            t_contain.new_effect.task_object,
            source_player=PlayerId.THREE,
            object_type=ObjectType.MILITARY,
            area_x1=15,
            area_y1=70,
            area_x2=95,
            area_y2=99,
            location_x=48,
            location_y=105,
            action_type=ActionType.MOVE,
        )


def setup_sanctuary_quests_and_victory(scenario, ctx: dict) -> None:
    ai_players = ctx["ai_players"]
    all_settlement_wave_triggers = ctx["all_settlement_wave_triggers"]
    allied_citadel = ctx["allied_citadel"]
    ally_players = ctx["ally_players"]
    deep_target_center = ctx["deep_target_center"]
    deep_target_east = ctx["deep_target_east"]
    deep_target_north = ctx["deep_target_north"]
    endless_triggers = ctx["endless_triggers"]
    escalation_triggers = ctx["escalation_triggers"]
    g2_mages_key_bldgs = ctx["g2_mages_key_bldgs"]
    g2_snipers_key_bldgs = ctx["g2_snipers_key_bldgs"]
    g3_east_flank_castles = ctx["g3_east_flank_castles"]
    g3_north_flank_castles = ctx["g3_north_flank_castles"]
    global_shielded_units = ctx["global_shielded_units"]
    human_players = ctx["human_players"]
    mage_aura_triggers = ctx["mage_aura_triggers"]
    occupied_tiles = ctx["occupied_tiles"]
    p2_qm_pads = ctx["p2_qm_pads"]
    p_coords = ctx["p_coords"]
    q1_bldg = ctx["q1_bldg"]
    q1_pos = ctx["q1_pos"]
    q2_bldg = ctx["q2_bldg"]
    q2_bombard_towers = ctx["q2_bombard_towers"]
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
    sanctuary_cx = ctx["sanctuary_cx"]
    sanctuary_cy = ctx["sanctuary_cy"]
    sanctuary_pads = ctx["sanctuary_pads"]
    state_markers = ctx["state_markers"]
    camp_leash_handles = ctx["camp_leash_handles"]
    tm = ctx["tm"]
    variant = ctx["variant"]

    team1_players = human_players + ally_players
    eco_mult = variant.eco_reward_mult
    horde_scale = variant.horde_scale

    up_x, up_y = sanctuary_pads["up_pad"]
    down_x, down_y = sanctuary_pads["down_pad"]
    center_x, center_y = sanctuary_pads["center"]
    pad_up_box = (up_x - 2, up_y - 1, up_x + 2, up_y + 1)
    pad_down_box = (down_x - 2, down_y - 1, down_x + 2, down_y + 1)
    full_chamber_box = (center_x - 2, center_y - 4, center_x + 2, center_y + 4)

    def deactivate_camp_handles(trig, handle_tuple):
        t_spawn, t_leash, detect_list = handle_tuple
        safe_call(trig.new_effect.deactivate_trigger, trigger_id=t_spawn.trigger_id)
        safe_call(trig.new_effect.deactivate_trigger, trigger_id=t_leash.trigger_id)
        for d_tr in detect_list:
            safe_call(trig.new_effect.deactivate_trigger, trigger_id=d_tr.trigger_id)

    camp_building_ids = [
        BuildingInfo.CASTLE.ID,
        BuildingInfo.KEEP.ID,
        BuildingInfo.BOMBARD_TOWER.ID,
        BuildingInfo.GUARD_TOWER.ID,
        BuildingInfo.BARRACKS.ID,
        BuildingInfo.STABLE.ID,
        BuildingInfo.ARCHERY_RANGE.ID,
        BuildingInfo.SIEGE_WORKSHOP.ID,
        BuildingInfo.MONASTERY.ID,
        BuildingInfo.FORTIFIED_WALL.ID,
    ]

    def collapse_camp_buildings(trig, owner: PlayerId, cx: int, cy: int, radius: int = 14):
        ax1 = max(0, cx - radius)
        ay1 = max(0, cy - radius)
        ax2 = min(MAP_SIZE - 1, cx + radius)
        ay2 = min(MAP_SIZE - 1, cy + radius)
        for b_id in camp_building_ids:
            safe_call(
                trig.new_effect.kill_object,
                source_player=owner,
                object_list_unit_id=b_id,
                area_x1=ax1,
                area_y1=ay1,
                area_x2=ax2,
                area_y2=ay2,
            )

    def apply_king_reset_and_safe_stat_shift(trig, mode: str):
        cx1, cy1, cx2, cy2 = full_chamber_box
        safe_call(
            trig.new_effect.teleport_object,
            source_player=PlayerId.ONE,
            object_list_unit_id=UnitInfo.KING.ID,
            area_x1=cx1,
            area_y1=cy1,
            area_x2=cx2,
            area_y2=cy2,
            location_x=sanctuary_cx,
            location_y=sanctuary_cy,
        )
        safe_call(
            trig.new_effect.stop_object,
            source_player=PlayerId.ONE,
            object_list_unit_id=UnitInfo.KING.ID,
            area_x1=cx1,
            area_y1=cy1,
            area_x2=cx2,
            area_y2=cy2,
        )

        if mode in ("pos_up", "pos_down"):
            op = Operation.ADD if mode == "pos_up" else Operation.SUBTRACT
            hp_val = BALANCE["diff_step_up_hp"]
            atk_val = BALANCE["diff_step_up_atk"]
            for ai_p in ai_players:
                for spec in ENEMY_UNIT_REGISTRY.values():
                    if spec.scales_hp:
                        safe_modify_attribute(trig, ai_p, spec.unit_id, ATTR_HIT_POINTS, op, hp_val)
                    if spec.attack_class is not None:
                        safe_modify_attribute(trig, ai_p, spec.unit_id, ATTR_ATTACK, op, atk_val, armor_class=spec.attack_class)
        elif mode in ("neg_down", "neg_up"):
            op = Operation.SUBTRACT if mode == "neg_down" else Operation.ADD
            for ai_p in ai_players:
                for spec in ENEMY_UNIT_REGISTRY.values():
                    if spec.scales_hp:
                        safe_modify_attribute(trig, ai_p, spec.unit_id, ATTR_HIT_POINTS, op, spec.hp_delta_down)

    # Pad GÓRNY (pad_up_box): P1->P2 (id+0) < 0->P1 (id+1) < M1->0 (id+2) < M2->M1 (id+3)
    t_up_p1_to_p2 = tm.add_trigger("09_Diff_Up_P1_to_P2", enabled=False, looping=False)
    t_up_0_to_p1 = tm.add_trigger("09_Diff_Up_0_to_P1", enabled=True, looping=False)
    t_up_m1_to_0 = tm.add_trigger("09_Diff_Up_M1_to_0", enabled=False, looping=False)
    t_up_m2_to_m1 = tm.add_trigger("09_Diff_Up_M2_to_M1", enabled=False, looping=False)

    # Pad DOLNY (pad_down_box): M1->M2 (id+4) < 0->M1 (id+5) < P1->0 (id+6) < P2->P1 (id+7)
    t_down_m1_to_m2 = tm.add_trigger("09_Diff_Down_M1_to_M2", enabled=False, looping=False)
    t_down_0_to_m1 = tm.add_trigger("09_Diff_Down_0_to_M1", enabled=True, looping=False)
    t_down_p1_to_0 = tm.add_trigger("09_Diff_Down_P1_to_0", enabled=False, looping=False)
    t_down_p2_to_p1 = tm.add_trigger("09_Diff_Down_P2_to_P1", enabled=False, looping=False)

    def wire_difficulty_transition(
        trig,
        is_up: bool,
        stat_mode: str,
        from_lvl: int,
        to_lvl: int,
        to_disable: list,
        to_enable: list,
        log_msg: str,
    ):
        bx1, by1, bx2, by2 = pad_up_box if is_up else pad_down_box
        safe_call(
            trig.new_condition.objects_in_area,
            source_player=PlayerId.ONE,
            object_list=UnitInfo.KING.ID,
            area_x1=bx1,
            area_y1=by1,
            area_x2=bx2,
            area_y2=by2,
            quantity=1,
        )
        for d_tr in to_disable:
            safe_call(trig.new_effect.deactivate_trigger, trigger_id=d_tr.trigger_id)

        safe_call(trig.new_effect.deactivate_trigger, trigger_id=state_markers[from_lvl].trigger_id)
        safe_call(trig.new_effect.activate_trigger, trigger_id=state_markers[to_lvl].trigger_id)

        apply_king_reset_and_safe_stat_shift(trig, mode=stat_mode)
        send_highlight_chat(
            trig,
            "<RED>" if is_up else "<AQUA>",
            log_msg,
            flare_x=sanctuary_cx,
            flare_y=sanctuary_cy,
            recipients=human_players,
        )

        for e_tr in to_enable:
            safe_call(trig.new_effect.activate_trigger, trigger_id=e_tr.trigger_id)

    wire_difficulty_transition(
        t_up_0_to_p1,
        is_up=True,
        stat_mode="pos_up",
        from_lvl=0,
        to_lvl=1,
        to_disable=[t_up_0_to_p1, t_down_0_to_m1],
        to_enable=[t_up_p1_to_p2, t_down_p1_to_0],
        log_msg="[LOG BALANSU]: Trudnosc ZWIEKSZONA do POZIOMU +1 (TRUDNY: +25% wielkosci fal, +15 HP, +2 Ataku)!",
    )
    wire_difficulty_transition(
        t_up_p1_to_p2,
        is_up=True,
        stat_mode="pos_up",
        from_lvl=1,
        to_lvl=2,
        to_disable=[t_up_p1_to_p2, t_down_p1_to_0],
        to_enable=[t_down_p2_to_p1],
        log_msg="[LOG BALANSU]: Trudnosc ZWIEKSZONA do POZIOMU +2 (EKSTREMALNY: +50% wielkosci fal, +30 HP, +4 Ataku)!",
    )
    wire_difficulty_transition(
        t_down_p2_to_p1,
        is_up=False,
        stat_mode="pos_down",
        from_lvl=2,
        to_lvl=1,
        to_disable=[t_down_p2_to_p1],
        to_enable=[t_up_p1_to_p2, t_down_p1_to_0],
        log_msg="[LOG BALANSU]: Trudnosc ZMNIEJSZONA z +2 do POZIOMU +1 (TRUDNY: +25% wielkosci fal)!",
    )
    wire_difficulty_transition(
        t_down_p1_to_0,
        is_up=False,
        stat_mode="pos_down",
        from_lvl=1,
        to_lvl=0,
        to_disable=[t_up_p1_to_p2, t_down_p1_to_0],
        to_enable=[t_up_0_to_p1, t_down_0_to_m1],
        log_msg="[LOG BALANSU]: Trudnosc ZMNIEJSZONA z +1 do POZIOMU 0 (DOMYSLNY: 100% wielkosci fal)!",
    )
    wire_difficulty_transition(
        t_down_0_to_m1,
        is_up=False,
        stat_mode="neg_down",
        from_lvl=0,
        to_lvl=-1,
        to_disable=[t_up_0_to_p1, t_down_0_to_m1],
        to_enable=[t_up_m1_to_0, t_down_m1_to_m2],
        log_msg="[LOG BALANSU]: Trudnosc ZMNIEJSZONA do POZIOMU -1 (LATWY: -20% wielkosci fal, -15% HP wroga)!",
    )
    wire_difficulty_transition(
        t_down_m1_to_m2,
        is_up=False,
        stat_mode="neg_down",
        from_lvl=-1,
        to_lvl=-2,
        to_disable=[t_up_m1_to_0, t_down_m1_to_m2],
        to_enable=[t_up_m2_to_m1],
        log_msg="[LOG BALANSU]: Trudnosc ZMNIEJSZONA do POZIOMU -2 (BARDZO LATWY: -40% wielkosci fal, -30% HP wroga)!",
    )
    wire_difficulty_transition(
        t_up_m2_to_m1,
        is_up=True,
        stat_mode="neg_up",
        from_lvl=-2,
        to_lvl=-1,
        to_disable=[t_up_m2_to_m1],
        to_enable=[t_up_m1_to_0, t_down_m1_to_m2],
        log_msg="[LOG BALANSU]: Trudnosc ZWIEKSZONA z -2 do POZIOMU -1 (LATWY: -20% wielkosci fal)!",
    )
    wire_difficulty_transition(
        t_up_m1_to_0,
        is_up=True,
        stat_mode="neg_up",
        from_lvl=-1,
        to_lvl=0,
        to_disable=[t_up_m1_to_0, t_down_m1_to_m2],
        to_enable=[t_up_0_to_p1, t_down_0_to_m1],
        log_msg="[LOG BALANSU]: Trudnosc ZWIEKSZONA z -1 do POZIOMU 0 (DOMYSLNY: 100% wielkosci fal)!",
    )

    setup_allied_passive_garrisons(tm, variant, human_players)
    setup_main_thrust_system(tm, ctx)
    setup_khan_courier_system(tm, ctx)
    setup_gate_overload_alerts(tm, ctx)
    setup_khan_guard_system(tm, ctx)

    def add_camp_local_relief(
        camp_tag: str,
        owner: PlayerId,
        cx: int,
        cy: int,
        core_unit,
        escort_units: list,
        core_hp_thresh: int,
        base_comp: list[tuple[int, int]],
        warn_msg: str,
    ) -> list:
        t_rel_spawn = tm.add_trigger(f"06c_Relief_{camp_tag}_Spawn", enabled=False, looping=False)
        t_det_hp = tm.add_trigger(f"06c_Relief_{camp_tag}_Trig_CoreHP", enabled=True, looping=False)
        t_det_e1 = tm.add_trigger(f"06c_Relief_{camp_tag}_Trig_Esc1", enabled=True, looping=False)
        t_det_e2 = tm.add_trigger(f"06c_Relief_{camp_tag}_Trig_Esc2", enabled=True, looping=False)
        detectors = [t_det_hp, t_det_e1, t_det_e2]

        safe_call(
            t_det_hp.new_condition.object_hp,
            unit_object=core_unit.reference_id,
            comparison=Comparison.LESS,
            quantity=core_hp_thresh,
        )
        safe_call(
            t_det_hp.new_condition.object_hp,
            unit_object=core_unit.reference_id,
            comparison=Comparison.LARGER,
            quantity=0,
        )
        safe_call(t_det_e1.new_condition.destroy_object, unit_object=escort_units[0].reference_id)
        safe_call(t_det_e2.new_condition.destroy_object, unit_object=escort_units[1].reference_id)

        for d_tr in detectors:
            safe_call(d_tr.new_effect.activate_trigger, trigger_id=t_rel_spawn.trigger_id)
            for other_d in detectors:
                safe_call(d_tr.new_effect.deactivate_trigger, trigger_id=other_d.trigger_id)

        add_garrison_spawn_effect(
            t_rel_spawn,
            owner,
            scale_comp_by_factor(base_comp, horde_scale),
            cx=cx,
            cy=cy,
            occupied_tiles=occupied_tiles,
        )
        send_highlight_chat(
            t_rel_spawn,
            "<ORANGE>",
            warn_msg,
            flare_x=cx,
            flare_y=cy,
            recipients=human_players,
            sound_name=SOUND_ALARM,
        )
        return [t_rel_spawn, *detectors]

    # ==============================================================================
    # 10. LOGIKA 4 QUESTÓW (POJEDYNCZE TARGOWISKO W PRAWYM ROGU + 10-KRATKOWY SZLAK)
    # ==============================================================================
    t_obj_header_q = tm.add_trigger("00_Obj_Header_Quests", enabled=True, looping=False)
    safe_call(t_obj_header_q.new_condition.timer, timer=99999)
    set_as_objective(t_obj_header_q, "-- QUESTY POBOCZNE (STALE PERKI) --", order=100, is_header=True)

    t_q1 = tm.add_trigger("06_Quest1_Build_Trade_Wall_And_Pop", enabled=True, looping=False)
    set_as_objective(t_q1, "Q1 - Karawanseraj (Mur Handlowy, +30 Pop, +20% Eko)", order=99)
    safe_call(t_q1.new_condition.destroy_object, unit_object=q1_bldg.reference_id)

    # Usunięcie wież strażniczych wroga P5 wokół zniszczonego Karawanseraju
    safe_call(
        t_q1.new_effect.remove_object,
        source_player=PlayerId.FIVE,
        object_list_unit_id=BuildingInfo.GUARD_TOWER.ID,
        area_x1=145,
        area_y1=182,
        area_x2=165,
        area_y2=195,
    )

    for p_clear in team1_players + [PlayerId.FIVE]:
        safe_call(
            t_q1.new_effect.teleport_object,
            source_player=p_clear,
            area_x1=105,
            area_y1=183,
            area_x2=199,
            area_y2=187,
            location_x=154,
            location_y=192,
        )

    # Kamienny Mur Obronny z Basztami i 2-kratkowymi otworami wypadowymi (x=122..123 oraz x=170..171)
    keep_x_positions = {115, 122, 145, 160, 170, 190}
    sally_gap_x = {122, 123, 170, 171}
    for wx in range(105, MAP_SIZE):
        if wx in keep_x_positions:
            safe_call(
                t_q1.new_effect.create_object,
                object_list_unit_id=BuildingInfo.KEEP.ID,
                source_player=variant.q1_owner,
                location_x=wx,
                location_y=184,
            )
        if wx not in sally_gap_x:
            safe_call(
                t_q1.new_effect.create_object,
                object_list_unit_id=BuildingInfo.FORTIFIED_WALL.ID,
                source_player=variant.q1_owner,
                location_x=wx,
                location_y=186,
            )

    # POJEDYNCZE sojusznicze Targowisko w prawym rogu mapy na (195, 194)
    safe_call(
        t_q1.new_effect.create_object,
        object_list_unit_id=BuildingInfo.MARKET.ID,
        source_player=variant.citadel_owner,
        location_x=195,
        location_y=194,
    )

    q1_gold = scale_eco_reward(500, eco_mult)
    for h_p in human_players:
        add_player_resource(t_q1, h_p, RES_BONUS_POP_CAP, BALANCE["q1_bonus_pop"])
        add_player_resource(t_q1, h_p, RES_GOLD, q1_gold)
        for vil_id in [UnitInfo.VILLAGER_MALE.ID, UnitInfo.VILLAGER_FEMALE.ID]:
            safe_modify_attribute(t_q1, h_p, vil_id, ATTR_WORK_RATE, Operation.MULTIPLY, 1.20)
        safe_modify_attribute(t_q1, h_p, UnitInfo.TRADE_CART_EMPTY.ID, ATTR_MOVEMENT_SPEED, Operation.MULTIPLY, 1.25)
        safe_modify_attribute(t_q1, h_p, UnitInfo.TRADE_CART_FULL.ID, ATTR_MOVEMENT_SPEED, Operation.MULTIPLY, 1.25)
        for i in range(4):
            px, py = p_coords[h_p]
            safe_call(
                t_q1.new_effect.create_object,
                object_list_unit_id=UnitInfo.TRADE_CART_EMPTY.ID,
                source_player=h_p,
                location_x=px + i,
                location_y=py + 5,
            )

    add_enemy_combat_buff(t_q1, ai_players, hp_add=8, atk_add=1)
    deactivate_camp_handles(t_q1, camp_leash_handles["Quest1_Caravan"])

    send_highlight_chat(
        t_q1, "<GREEN>",
        f"=== [Q1 UKONCZONY!] === Wybudowano MUR HANDLOWY i postawiono Market P{variant.citadel_owner.value} na (195, 194)! Wszyscy zyskuja +30 POPU, +{q1_gold} Zlota, +20% Eko i 4 Wozy! [Adaptacja Hordy: +8 HP, +1 Atak]",
        flare_x=195, flare_y=194,
        recipients=human_players,
    )

    # QUEST 2: Klif Artylerii (Dwuetapowy: Baszty Artyleryjskie -> Uniwersytet)
    t_q2_shield = tm.add_trigger("06_Quest2_Shield_Loop", enabled=False, looping=True)
    safe_call(t_q2_shield.new_condition.timer, timer=2)
    safe_call(
        t_q2_shield.new_effect.heal_object,
        source_player=PlayerId.SIX,
        object_list_unit_id=BuildingInfo.UNIVERSITY.ID,
        object_type=ObjectType.BUILDING,
        area_x1=26,
        area_y1=28,
        area_x2=30,
        area_y2=34,
        quantity=variant.q2_shield_heal,
    )
    t_q2_garr_spawn = camp_leash_handles["Quest2_SniperCliff"][0]
    safe_call(t_q2_garr_spawn.new_effect.activate_trigger, trigger_id=t_q2_shield.trigger_id)
    send_highlight_chat(
        t_q2_garr_spawn,
        "<ORANGE>",
        f"[QUEST 2] Dwie Baszty Bombardowe (24,34) i (32,34) zasilają tarczę Uniwersytetu (+{variant.q2_shield_heal} HP/2s)! Zniszcz najpierw obie baszty!",
        flare_x=28,
        flare_y=30,
        recipients=human_players,
    )

    t_q2_batteries = tm.add_trigger("06_Quest2_Batteries_Down", enabled=True, looping=False)
    for bt in q2_bombard_towers:
        safe_call(t_q2_batteries.new_condition.destroy_object, unit_object=bt.reference_id)
    safe_call(t_q2_batteries.new_effect.deactivate_trigger, trigger_id=t_q2_shield.trigger_id)
    send_highlight_chat(
        t_q2_batteries,
        "<YELLOW>",
        "[QUEST 2 - ETAP 1/2] Baszty Artyleryjskie zniszczone! Osłona Uniwersytetu opadła!",
        flare_x=q2_pos[0],
        flare_y=q2_pos[1],
        recipients=human_players,
    )

    t_q2 = tm.add_trigger("06_Quest2_Sniper_Cliff_Buff", enabled=True, looping=False)
    set_as_objective(t_q2, "Q2: Klif Artylerii (28,30) - zniszcz 2 Baszty Bombardowe, by zdjac tarcze Uniwersytetu", order=98)
    safe_call(t_q2.new_condition.destroy_object, unit_object=q2_bldg.reference_id)
    safe_call(t_q2.new_effect.deactivate_trigger, trigger_id=t_q2_shield.trigger_id)
    safe_call(t_q2.new_effect.deactivate_trigger, trigger_id=t_q2_batteries.trigger_id)
    collapse_camp_buildings(t_q2, PlayerId.SIX, *q2_pos)
    research_techs(t_q2, human_players, [TECH_BALLISTICS, TECH_CHEMISTRY, TECH_SIEGE_ENGINEERS, TECH_THUMB_RING])

    for h_p in human_players:
        for r_id in PLAYER_RANGED_UNITS:
            safe_modify_attribute(t_q2, h_p, r_id, ATTR_MAXIMUM_RANGE, Operation.ADD, 2)
            safe_modify_attribute(t_q2, h_p, r_id, ATTR_SEARCH_RADIUS, Operation.ADD, 2)
            safe_modify_attribute(t_q2, h_p, r_id, ATTR_ATTACK, Operation.ADD, 4, armor_class=3)
        for mr_id in PLAYER_MOUNTED_RANGED_UNITS:
            safe_modify_attribute(t_q2, h_p, mr_id, ATTR_MOVEMENT_SPEED, Operation.MULTIPLY, 1.12)
        for c_id in PLAYER_CAVALRY_UNITS:
            safe_modify_attribute(t_q2, h_p, c_id, ATTR_MOVEMENT_SPEED, Operation.MULTIPLY, 1.12)
            safe_modify_attribute(t_q2, h_p, c_id, ATTR_ATTACK, Operation.ADD, 4, armor_class=4)
        safe_call(
            t_q2.new_effect.create_object,
            source_player=h_p,
            object_list_unit_id=MAP_REVEALER_ID,
            location_x=s_coords["G2_Snipers"][0],
            location_y=s_coords["G2_Snipers"][1],
        )

    q2_cannon_owner = PlayerId.THREE if PlayerId.THREE in human_players else PlayerId.ONE
    for bc_x in (27, 29):
        safe_call(
            t_q2.new_effect.create_object,
            source_player=q2_cannon_owner,
            object_list_unit_id=UnitInfo.BOMBARD_CANNON.ID,
            location_x=bc_x,
            location_y=36,
        )

    add_enemy_combat_buff(t_q2, ai_players, hp_add=8, atk_add=1)
    deactivate_camp_handles(t_q2, camp_leash_handles["Quest2_SniperCliff"])

    q2_cannon_label = "Zielonego" if q2_cannon_owner == PlayerId.THREE else "Niebieskiego (P1)"
    send_highlight_chat(
        t_q2, "<GREEN>",
        f"=== [Q2 UKONCZONY!] === Wszyscy otrzymuja Balistyke, Chemie, Siege Engineers, +2 Zasiegu i +4 Ataku strzelcow, +12% szybkosci i +4 Ataku jazdy, 2x Kolubryne dla {q2_cannon_label} na (27, 36) i (29, 36) oraz wywiad nad Obozem Snajperow! [Adaptacja Hordy: +8 HP, +1 Atak]",
        flare_x=q2_pos[0], flare_y=q2_pos[1],
        recipients=human_players,
    )

    # QUEST 3: Skarbiec Krasnoludów (Wielobudynkowy + Oczyszczenie Strefy + Lokalna Odsiecz)
    t_q3_unlock = tm.add_trigger("06a_Quest3_Siege_Vault_Unlock", enabled=True, looping=False)
    set_as_objective(t_q3_unlock, "Q3 - Skarbiec (Krepost + 2 Baszty Zach. i oczysc oboz)", order=97)
    t_q3_trickle = tm.add_trigger("06b_Quest3_Passive_Resource_Trickle", enabled=False, looping=True)
    safe_call(t_q3_unlock.new_condition.destroy_object, unit_object=q3_bldg.reference_id)
    for k_bldg in q3_key_keeps:
        safe_call(t_q3_unlock.new_condition.destroy_object, unit_object=k_bldg.reference_id)
    safe_call(
        t_q3_unlock.new_condition.objects_in_area,
        source_player=PlayerId.EIGHT,
        object_type=ObjectType.MILITARY,
        object_state=ObjectState.ALIVE,
        area_x1=q3_pos[0] - 16,
        area_y1=q3_pos[1] - 16,
        area_x2=q3_pos[0] + 16,
        area_y2=q3_pos[1] + 16,
        quantity=4,
        inverted=1,
    )
    q3_relief_triggers = add_camp_local_relief(
        camp_tag="Quest3_SiegeVault",
        owner=PlayerId.EIGHT,
        cx=q3_pos[0],
        cy=q3_pos[1],
        core_unit=q3_bldg,
        escort_units=q3_key_keeps,
        core_hp_thresh=BALANCE["q3_relief_hp_threshold"],
        base_comp=[(UnitInfo.HALBERDIER.ID, 8), (UnitInfo.HEAVY_CAMEL_RIDER.ID, 6)],
        warn_msg="[ODSIEZ Q3 - SKARBIEC!] Zaalarmowany garnizon wzywa wsparcie antykawalerii do Skarbca (142, 118)!",
    )
    for rel_tr in q3_relief_triggers:
        safe_call(t_q3_unlock.new_effect.deactivate_trigger, trigger_id=rel_tr.trigger_id)
    collapse_camp_buildings(t_q3_unlock, PlayerId.EIGHT, *q3_pos)
    safe_call(t_q3_unlock.new_effect.activate_trigger, trigger_id=t_q3_trickle.trigger_id)
    q3_gold = scale_eco_reward(600, eco_mult)
    q3_stone = scale_eco_reward(300, eco_mult)
    for h_p in human_players:
        add_player_resource(t_q3_unlock, h_p, RES_BONUS_POP_CAP, BALANCE["q3_bonus_pop"])
        add_player_resource(t_q3_unlock, h_p, RES_GOLD, q3_gold)
        add_player_resource(t_q3_unlock, h_p, RES_STONE, q3_stone)

    add_enemy_combat_buff(t_q3_unlock, ai_players, hp_add=10, atk_add=1)
    deactivate_camp_handles(t_q3_unlock, camp_leash_handles["Quest3_SiegeVault"])

    tr_res = {k: scale_eco_reward(v, eco_mult) for k, v in BALANCE["quest3_trickle"].items()}
    send_highlight_chat(
        t_q3_unlock, "<GREEN>",
        f"=== [Q3 UKONCZONY!] === Kazdy gracz zyskuje +20 POPU oraz staly dochod (+{tr_res['food']}F, +{tr_res['wood']}W, +{tr_res['gold']}G i +{tr_res['stone']}S co minute)! [Adaptacja Hordy: +10 HP, +1 Atak]",
        flare_x=q3_pos[0], flare_y=q3_pos[1],
        recipients=human_players,
    )

    safe_call(t_q3_trickle.new_condition.timer, timer=60)
    for h_p in human_players:
        add_player_resource(t_q3_trickle, h_p, RES_FOOD, tr_res["food"])
        add_player_resource(t_q3_trickle, h_p, RES_WOOD, tr_res["wood"])
        add_player_resource(t_q3_trickle, h_p, RES_GOLD, tr_res["gold"])
        add_player_resource(t_q3_trickle, h_p, RES_STONE, tr_res["stone"])

    # QUEST 4: Krwawy Ołtarz (Dwuetapowy: Zburzenie Ołtarza -> 30s Krwawy Odwet Zakonu -> Klasztor w Twierdzy)
    t_q4_s1 = tm.add_trigger("06_Quest4_Stage1_Altar_Broken", enabled=True, looping=False)
    t_q4_s2 = tm.add_trigger("06_Quest4_Stage2_Ritual_Complete", enabled=False, looping=False)

    set_as_objective(t_q4_s1, "Q4 (1/2) - Zburz Krwawy Oltarz i przetrwaj Odwet Zakonu", order=96)
    safe_call(t_q4_s1.new_condition.destroy_object, unit_object=q4_bldg.reference_id)
    collapse_camp_buildings(t_q4_s1, PlayerId.SEVEN, *q4_pos)
    deactivate_camp_handles(t_q4_s1, camp_leash_handles["Quest4_BloodAltar"])
    safe_call(
        t_q4_s1.new_effect.create_object,
        source_player=PlayerId.GAIA,
        object_list_unit_id=RELIC_ID,
        location_x=105,
        location_y=20,
    )
    send_highlight_chat(
        t_q4_s1,
        "<ORANGE>",
        "[QUEST 4 - ETAP 1/2] Krwawy Ołtarz zburzony! Utrzymajcie wzgórze przez 30 sekund przed Krwawym Odwetem Zakonu!",
        flare_x=105,
        flare_y=20,
        recipients=human_players,
    )
    q4_counter = scale_comp_by_factor(
        [
            (UnitInfo.HEAVY_CAMEL_RIDER.ID, 6),
            (UnitInfo.ELITE_MAMELUKE.ID, 6),
            (UnitInfo.ELITE_STEPPE_LANCER.ID, 4),
        ],
        horde_scale,
    )
    add_spawn_and_attack_effect(
        t_q4_s1,
        PlayerId.SEVEN,
        q4_counter,
        spawn_x=105,
        spawn_y=34,
        target_x=105,
        target_y=20,
    )
    safe_call(t_q4_s1.new_effect.activate_trigger, trigger_id=t_q4_s2.trigger_id)

    set_as_objective(t_q4_s2, "Q4 (2/2) - Utrzymaj wzgorze (105, 20) przez 30s!", order=96)
    safe_call(t_q4_s2.new_condition.timer, timer=30)
    safe_modify_attribute(t_q4_s2, PlayerId.SEVEN, IMAM_UNIT_ID, ATTR_HIT_POINTS, Operation.SET, 120)

    all_player_combat_units = PLAYER_RANGED_UNITS + PLAYER_CAVALRY_UNITS + PLAYER_INFANTRY_UNITS
    for h_p in human_players:
        for u_id in all_player_combat_units:
            safe_modify_attribute(t_q4_s2, h_p, u_id, ATTR_HIT_POINTS, Operation.MULTIPLY, 1.30)
            safe_modify_attribute(t_q4_s2, h_p, u_id, ATTR_ARMOR, Operation.ADD, 2, armor_class=4)
            safe_modify_attribute(t_q4_s2, h_p, u_id, ATTR_ARMOR, Operation.ADD, 2, armor_class=3)
        for b_id in PLAYER_PROD_BUILDINGS:
            safe_modify_attribute(t_q4_s2, h_p, b_id, ATTR_WORK_RATE, Operation.MULTIPLY, 1.40)

    add_enemy_combat_buff(t_q4_s2, ai_players, hp_add=10, atk_add=1)
    for h_p in team1_players:
        safe_call(
            t_q4_s2.new_effect.kill_object,
            source_player=h_p,
            object_type=ObjectType.BUILDING,
            area_x1=56,
            area_y1=150,
            area_x2=60,
            area_y2=154,
        )
    safe_call(
        t_q4_s2.new_effect.create_object,
        source_player=PlayerId.ONE,
        object_list_unit_id=BuildingInfo.MONASTERY.ID,
        location_x=58,
        location_y=152,
    )
    for monk_x in (57, 59):
        safe_call(
            t_q4_s2.new_effect.create_object,
            source_player=PlayerId.ONE,
            object_list_unit_id=UnitInfo.MONK.ID,
            location_x=monk_x,
            location_y=155,
        )

    send_highlight_chat(
        t_q4_s2, "<GREEN>",
        "=== [Q4 UKONCZONY!] === Armie graczy otrzymuja +30% Max HP, +2/+2 Pancerza i +40% szybsza produkcje, HP Arcymaga spada do 120, a na placu Twierdzy (58, 152) powstaje Klasztor P1 z 2 Mnichami na (57, 155) i (59, 155)! [Adaptacja Hordy: +10 HP, +1 Atak]",
        flare_x=58, flare_y=152,
        recipients=human_players,
    )

    # ==============================================================================
    # 10b. AKTYWNA ROLA GRACZA 2: POSTERUNEK KWATERMISTRZA TWIERDZY (4, 164)
    #      TRZY PROGI CZASOWE (10-20m, 20-30m, 30m+) ZE WSPOLNYM COOLDOWNEM 240s
    # ==============================================================================
    qm_owner = variant.qm_owner
    qm_cx, qm_cy = p2_qm_pads["center"]
    mil_x, mil_y = p2_qm_pads["mil_pad"]
    eco_x, eco_y = p2_qm_pads["eco_pad"]

    t_qm_ready = tm.add_trigger("State_P2_QM_Ready", enabled=True, looping=False)
    safe_call(t_qm_ready.new_condition.timer, timer=999999)
    t_qm_ready_banner = tm.add_trigger("06d_P2_QM_Ready_Banner", enabled=False, looping=False)
    safe_call(t_qm_ready_banner.new_condition.timer, timer=999999)
    set_as_objective(
        t_qm_ready_banner,
        "[KWATERMISTRZ P2: GOTOWY!] Wejdź Królem (4,164) na flagę Wojska lub Surowców",
        order=107,
        is_header=False,
    )

    def build_quartermaster_tier(
        tier_tag: str,
        mil_units: list[tuple[int, int, int]],
        mil_msg: str,
        eco_res: tuple[int, int, int],
        eco_heal: int,
        eco_msg: str,
    ):
        t_cd = tm.add_trigger(f"06d_P2_QM_Cooldown_{tier_tag}_240s", enabled=False, looping=True)
        t_mil = tm.add_trigger(f"06d_P2_QM_Mil_{tier_tag}", enabled=False, looping=True)
        t_eco = tm.add_trigger(f"06d_P2_QM_Eco_{tier_tag}", enabled=False, looping=True)
        t_auto = tm.add_trigger(f"06d_P2_QM_Autopilot_{tier_tag}", enabled=False, looping=True)

        safe_call(t_cd.new_condition.timer, timer=240)
        safe_call(t_cd.new_effect.activate_trigger, trigger_id=t_qm_ready.trigger_id)
        safe_call(t_cd.new_effect.activate_trigger, trigger_id=t_qm_ready_banner.trigger_id)
        safe_call(t_cd.new_effect.activate_trigger, trigger_id=t_mil.trigger_id)
        safe_call(t_cd.new_effect.activate_trigger, trigger_id=t_eco.trigger_id)
        safe_call(t_cd.new_effect.activate_trigger, trigger_id=t_auto.trigger_id)
        safe_call(
            t_cd.new_effect.play_sound,
            source_player=qm_owner,
            location_x=qm_cx,
            location_y=qm_cy,
            global_sound=1,
            sound_name=SOUND_TRIBUTE,
        )
        send_highlight_chat(
            t_cd,
            "<AQUA>",
            "[KWATERMISTRZ P2 - GOTOWY!] Flagi wsparcia w komnacie Czerwonego (4,164) odnowiły się — wejdź Królem P2 na Północną (Wojsko) lub Południową (Surowce)!",
            flare_x=qm_cx,
            flare_y=qm_cy,
            recipients=human_players,
        )
        safe_call(t_cd.new_effect.deactivate_trigger, trigger_id=t_cd.trigger_id)

        def wire_king_reset_and_lock(trig, pad_x: int, pad_y: int):
            safe_call(
                trig.new_condition.objects_in_area,
                source_player=qm_owner,
                object_list=UnitInfo.KING.ID,
                area_x1=pad_x - 2,
                area_y1=pad_y - 2,
                area_x2=pad_x + 2,
                area_y2=pad_y + 2,
                quantity=1,
            )
            safe_call(
                trig.new_effect.teleport_object,
                source_player=qm_owner,
                object_list_unit_id=UnitInfo.KING.ID,
                area_x1=pad_x - 2,
                area_y1=pad_y - 2,
                area_x2=pad_x + 2,
                area_y2=pad_y + 2,
                location_x=qm_cx,
                location_y=qm_cy,
            )
            safe_call(
                trig.new_effect.stop_object,
                source_player=qm_owner,
                object_list_unit_id=UnitInfo.KING.ID,
                area_x1=qm_cx - 2,
                area_y1=qm_cy - 4,
                area_x2=qm_cx + 2,
                area_y2=qm_cy + 4,
            )

        def lock_to_cooldown(trig):
            safe_call(trig.new_effect.deactivate_trigger, trigger_id=t_qm_ready.trigger_id)
            safe_call(trig.new_effect.deactivate_trigger, trigger_id=t_qm_ready_banner.trigger_id)
            safe_call(trig.new_effect.deactivate_trigger, trigger_id=t_mil.trigger_id)
            safe_call(trig.new_effect.deactivate_trigger, trigger_id=t_eco.trigger_id)
            safe_call(trig.new_effect.deactivate_trigger, trigger_id=t_auto.trigger_id)
            safe_call(trig.new_effect.activate_trigger, trigger_id=t_cd.trigger_id)

        wire_king_reset_and_lock(t_mil, mil_x, mil_y)
        for u_id, ux, uy in mil_units:
            safe_call(
                t_mil.new_effect.create_object,
                source_player=qm_owner,
                object_list_unit_id=u_id,
                location_x=ux,
                location_y=uy,
            )
        send_highlight_chat(t_mil, "<RED>", mil_msg, flare_x=54, flare_y=149, recipients=human_players)
        lock_to_cooldown(t_mil)

        wire_king_reset_and_lock(t_eco, eco_x, eco_y)
        f_amt, w_amt, g_amt = (scale_eco_reward(v, eco_mult) for v in eco_res)
        for h_p in human_players:
            add_player_resource(t_eco, h_p, RES_FOOD, f_amt)
            add_player_resource(t_eco, h_p, RES_WOOD, w_amt)
            add_player_resource(t_eco, h_p, RES_GOLD, g_amt)
        if eco_heal > 0:
            for t1_p in team1_players:
                safe_call(
                    t_eco.new_effect.heal_object,
                    source_player=t1_p,
                    object_type=ObjectType.BUILDING,
                    area_x1=0,
                    area_y1=95,
                    area_x2=110,
                    area_y2=199,
                    quantity=eco_heal,
                )
            safe_call(
                t_eco.new_effect.heal_object,
                source_player=variant.q1_owner,
                object_type=ObjectType.BUILDING,
                area_x1=111,
                area_y1=183,
                area_x2=199,
                area_y2=187,
                quantity=eco_heal,
            )
        send_highlight_chat(t_eco, "<YELLOW>", eco_msg, flare_x=54, flare_y=149, recipients=human_players)
        lock_to_cooldown(t_eco)

        safe_call(t_auto.new_condition.timer, timer=BALANCE["qm_autopilot_sec"])
        auto_mult = BALANCE["qm_autopilot_pct"] / 100.0
        auto_f = scale_eco_reward(f_amt, auto_mult)
        auto_w = scale_eco_reward(w_amt, auto_mult)
        auto_g = scale_eco_reward(g_amt, auto_mult)
        for h_p in human_players:
            add_player_resource(t_auto, h_p, RES_FOOD, auto_f)
            add_player_resource(t_auto, h_p, RES_WOOD, auto_w)
            add_player_resource(t_auto, h_p, RES_GOLD, auto_g)
        send_highlight_chat(
            t_auto,
            "<YELLOW>",
            f"[KWATERMISTRZ - AUTOPILOT] Wysłano awaryjne 60% konwoju surowców (+{auto_f}F/+{auto_w}W/+{auto_g}G; ręczny wybór daje 100% lub wojsko!).",
            flare_x=qm_cx,
            flare_y=qm_cy,
            recipients=human_players,
        )
        lock_to_cooldown(t_auto)

        return t_cd, t_mil, t_eco, t_auto

    t1_f, t1_w, t1_g = scale_eco_reward(125, eco_mult), scale_eco_reward(125, eco_mult), scale_eco_reward(100, eco_mult)
    t2_res = scale_eco_reward(200, eco_mult)
    t3_res = scale_eco_reward(300, eco_mult)

    t_qm_cd_t1, t_qm_mil_t1, t_qm_eco_t1, t_qm_auto_t1 = build_quartermaster_tier(
        tier_tag="T1",
        mil_units=[
            (UnitInfo.CONQUISTADOR.ID, 52, 149),
            (UnitInfo.CONQUISTADOR.ID, 53, 149),
            (UnitInfo.CONQUISTADOR.ID, 55, 149),
            (UnitInfo.CONQUISTADOR.ID, 56, 149),
            (UnitInfo.MANGONEL.ID, 54, 150),
        ],
        mil_msg="[KWATERMISTRZ P2 - MAŁY BONUS] Czerwony wezwał wsparcie (4x Konkwistador + 1x Mangonel) na dziedziniec wokół (54, 149)! Odnowienie: 4 min.",
        eco_res=(125, 125, 100),
        eco_heal=0,
        eco_msg=f"[KWATERMISTRZ P2 - MAŁY BONUS] Czerwony wysłał mały konwój (+{t1_f} Żywności, +{t1_w} Drewna, +{t1_g} Złota dla każdego)! Odnowienie: 4 min.",
    )

    t_qm_cd_t2, t_qm_mil_t2, t_qm_eco_t2, t_qm_auto_t2 = build_quartermaster_tier(
        tier_tag="T2",
        mil_units=[
            (UnitInfo.CONQUISTADOR.ID, 52, 149),
            (UnitInfo.CONQUISTADOR.ID, 53, 149),
            (UnitInfo.CONQUISTADOR.ID, 55, 149),
            (UnitInfo.CONQUISTADOR.ID, 56, 149),
            (UnitInfo.BOMBARD_CANNON.ID, 53, 150),
            (UnitInfo.BOMBARD_CANNON.ID, 55, 150),
        ],
        mil_msg="[KWATERMISTRZ P2 - ŚREDNI BONUS] Czerwony wezwał wsparcie (4x Konkwistador + 2x Kolubryna) na dziedziniec wokół (54, 149)! Odnowienie: 4 min.",
        eco_res=(200, 200, 200),
        eco_heal=250,
        eco_msg=f"[KWATERMISTRZ P2 - ŚREDNI BONUS] Czerwony wysłał średni konwój (+{t2_res} Żywności/Drewna/Złota dla każdego i naprawa murów +250 HP)! Odnowienie: 4 min.",
    )

    _t_qm_cd_t3, t_qm_mil_t3, t_qm_eco_t3, t_qm_auto_t3 = build_quartermaster_tier(
        tier_tag="T3",
        mil_units=[
            (UnitInfo.ELITE_CONQUISTADOR.ID, 51, 149),
            (UnitInfo.ELITE_CONQUISTADOR.ID, 52, 149),
            (UnitInfo.ELITE_CONQUISTADOR.ID, 53, 149),
            (UnitInfo.ELITE_CONQUISTADOR.ID, 55, 149),
            (UnitInfo.ELITE_CONQUISTADOR.ID, 56, 149),
            (UnitInfo.ELITE_CONQUISTADOR.ID, 57, 149),
            (UnitInfo.BOMBARD_CANNON.ID, 53, 150),
            (UnitInfo.BOMBARD_CANNON.ID, 55, 150),
            (UnitInfo.SIEGE_RAM.ID, 52, 150),
            (UnitInfo.SIEGE_RAM.ID, 56, 150),
        ],
        mil_msg="[KWATERMISTRZ P2 - DUŻY BONUS] Czerwony wezwał Gwardię Najemną (6x Elitarny Konkwistador + 2x Kolubryna + 2x Taran Oblężniczy) na dziedziniec wokół (54, 149)! Odnowienie: 4 min.",
        eco_res=(300, 300, 300),
        eco_heal=500,
        eco_msg=f"[KWATERMISTRZ P2 - DUŻY BONUS] Czerwony wysłał duży konwój (+{t3_res} Żywności/Drewna/Złota dla każdego i naprawa murów +500 HP)! Odnowienie: 4 min.",
    )

    t_qm_tier2_20m = tm.add_trigger("06d_Upgrade_Quartermaster_Tier2_20m", enabled=True, looping=False)
    safe_call(t_qm_tier2_20m.new_condition.timer, timer=1200)
    safe_call(t_qm_tier2_20m.new_effect.deactivate_trigger, trigger_id=t_qm_mil_t1.trigger_id)
    safe_call(t_qm_tier2_20m.new_effect.deactivate_trigger, trigger_id=t_qm_eco_t1.trigger_id)
    safe_call(t_qm_tier2_20m.new_effect.deactivate_trigger, trigger_id=t_qm_auto_t1.trigger_id)
    safe_call(t_qm_tier2_20m.new_effect.deactivate_trigger, trigger_id=t_qm_cd_t1.trigger_id)
    safe_call(t_qm_tier2_20m.new_effect.activate_trigger, trigger_id=t_qm_ready.trigger_id)
    safe_call(t_qm_tier2_20m.new_effect.activate_trigger, trigger_id=t_qm_ready_banner.trigger_id)
    safe_call(t_qm_tier2_20m.new_effect.activate_trigger, trigger_id=t_qm_mil_t2.trigger_id)
    safe_call(t_qm_tier2_20m.new_effect.activate_trigger, trigger_id=t_qm_eco_t2.trigger_id)
    safe_call(t_qm_tier2_20m.new_effect.activate_trigger, trigger_id=t_qm_auto_t2.trigger_id)
    safe_call(
        t_qm_tier2_20m.new_effect.play_sound,
        source_player=qm_owner,
        location_x=qm_cx,
        location_y=qm_cy,
        global_sound=1,
        sound_name=SOUND_TRIBUTE,
    )
    send_highlight_chat(
        t_qm_tier2_20m,
        "<AQUA>",
        f"[KWATERMISTRZ P2 - AWANS] Od 20:00 Kwatermistrz (4,164) zapewnia Średni Bonus: 4x Konkwistador + 2x Kolubryna LUB +{t2_res * 3} surowców na gracza i naprawa murów!",
        flare_x=qm_cx,
        flare_y=qm_cy,
        recipients=human_players,
    )

    t_qm_tier3_30m = tm.add_trigger("06d_Upgrade_Quartermaster_Tier3_30m", enabled=True, looping=False)
    safe_call(t_qm_tier3_30m.new_condition.timer, timer=1800)
    safe_call(t_qm_tier3_30m.new_effect.deactivate_trigger, trigger_id=t_qm_mil_t2.trigger_id)
    safe_call(t_qm_tier3_30m.new_effect.deactivate_trigger, trigger_id=t_qm_eco_t2.trigger_id)
    safe_call(t_qm_tier3_30m.new_effect.deactivate_trigger, trigger_id=t_qm_auto_t2.trigger_id)
    safe_call(t_qm_tier3_30m.new_effect.deactivate_trigger, trigger_id=t_qm_cd_t2.trigger_id)
    safe_call(t_qm_tier3_30m.new_effect.activate_trigger, trigger_id=t_qm_ready.trigger_id)
    safe_call(t_qm_tier3_30m.new_effect.activate_trigger, trigger_id=t_qm_ready_banner.trigger_id)
    safe_call(t_qm_tier3_30m.new_effect.activate_trigger, trigger_id=t_qm_mil_t3.trigger_id)
    safe_call(t_qm_tier3_30m.new_effect.activate_trigger, trigger_id=t_qm_eco_t3.trigger_id)
    safe_call(t_qm_tier3_30m.new_effect.activate_trigger, trigger_id=t_qm_auto_t3.trigger_id)
    safe_call(
        t_qm_tier3_30m.new_effect.play_sound,
        source_player=qm_owner,
        location_x=qm_cx,
        location_y=qm_cy,
        global_sound=1,
        sound_name=SOUND_TRIBUTE,
    )
    send_highlight_chat(
        t_qm_tier3_30m,
        "<AQUA>",
        f"[KWATERMISTRZ P2 - MAKSYMALNY POZIOM] Od 30:00 Kwatermistrz (4,164) zapewnia Duży Bonus: 6x Elitarny Konkwistador + 2x Kolubryna + 2x Taran Oblężniczy LUB +{t3_res * 3} surowców na gracza i naprawa murów +500 HP!",
        flare_x=qm_cx,
        flare_y=qm_cy,
        recipients=human_players,
    )

    # ==============================================================================
    # 10c. ZDARZENIA EKSPLORACYJNE NA MAPIE (MAP PoI 1-3) I BRAMKA 10:00
    # ==============================================================================
    poi1_res = scale_eco_reward(200, eco_mult)
    poi1_triggers = [
        tm.add_trigger(f"06e_PoI1_Engineers_P{h_p.value}", enabled=False, looping=False)
        for h_p in human_players
    ]
    for h_p, t_poi in zip(human_players, poi1_triggers):
        safe_call(
            t_poi.new_condition.objects_in_area,
            source_player=h_p,
            area_x1=27,
            area_y1=73,
            area_x2=33,
            area_y2=79,
            quantity=1,
        )
        for other_t in poi1_triggers:
            safe_call(t_poi.new_effect.deactivate_trigger, trigger_id=other_t.trigger_id)
        for ram_x, ram_y in [(29, 76), (31, 76)]:
            safe_call(
                t_poi.new_effect.create_object,
                source_player=h_p,
                object_list_unit_id=UnitInfo.CAPPED_RAM.ID,
                location_x=ram_x,
                location_y=ram_y,
            )
        for pet_x, pet_y in [(29, 77), (31, 77)]:
            safe_call(
                t_poi.new_effect.create_object,
                source_player=h_p,
                object_list_unit_id=UnitInfo.PETARD.ID,
                location_x=pet_x,
                location_y=pet_y,
            )
        for ally_p in human_players:
            add_player_resource(t_poi, ally_p, RES_WOOD, poi1_res)
            add_player_resource(t_poi, ally_p, RES_GOLD, poi1_res)
        send_highlight_chat(
            t_poi,
            "<GREEN>",
            f"[EKSPLORACJA - OBÓZ INŻYNIERÓW (30, 76)] Gracz P{h_p.value} przejął sprzęt oblężniczy (2x Taran + 2x Petarda) oraz +{poi1_res} Drewna i +{poi1_res} Złota dla całego Sojuszu!",
            flare_x=30,
            flare_y=76,
            recipients=human_players,
        )

    t_unlock_qm_poi1 = tm.add_trigger("06d_Unlock_Quartermaster_And_PoI1_10m", enabled=True, looping=False)
    safe_call(t_unlock_qm_poi1.new_condition.timer, timer=600)
    safe_call(t_unlock_qm_poi1.new_effect.activate_trigger, trigger_id=t_qm_ready_banner.trigger_id)
    safe_call(t_unlock_qm_poi1.new_effect.activate_trigger, trigger_id=t_qm_mil_t1.trigger_id)
    safe_call(t_unlock_qm_poi1.new_effect.activate_trigger, trigger_id=t_qm_eco_t1.trigger_id)
    safe_call(t_unlock_qm_poi1.new_effect.activate_trigger, trigger_id=t_qm_auto_t1.trigger_id)
    for t_poi1 in poi1_triggers:
        safe_call(t_unlock_qm_poi1.new_effect.activate_trigger, trigger_id=t_poi1.trigger_id)
    safe_call(
        t_unlock_qm_poi1.new_effect.play_sound,
        source_player=qm_owner,
        location_x=qm_cx,
        location_y=qm_cy,
        global_sound=1,
        sound_name=SOUND_TRIBUTE,
    )
    send_highlight_chat(
        t_unlock_qm_poi1,
        "<AQUA>",
        f"[KWATERMISTRZ P2] Posterunek Kwatermistrza ({qm_cx}, {qm_cy}) oraz Obóz Inżynierów (30, 76) są już dostępne!",
        flare_x=qm_cx,
        flare_y=qm_cy,
        recipients=human_players,
    )

    poi2_res = scale_eco_reward(350, eco_mult)
    poi2_triggers = [
        tm.add_trigger(f"06e_PoI2_Caravan_P{h_p.value}", enabled=True, looping=False)
        for h_p in human_players
    ]
    for h_p, t_poi in zip(human_players, poi2_triggers):
        safe_call(
            t_poi.new_condition.objects_in_area,
            source_player=h_p,
            area_x1=121,
            area_y1=175,
            area_x2=127,
            area_y2=181,
            quantity=1,
        )
        for other_t in poi2_triggers:
            safe_call(t_poi.new_effect.deactivate_trigger, trigger_id=other_t.trigger_id)
        for ally_p in human_players:
            add_player_resource(t_poi, ally_p, RES_FOOD, poi2_res)
            add_player_resource(t_poi, ally_p, RES_GOLD, poi2_res)
            safe_call(
                t_poi.new_effect.create_object,
                source_player=ally_p,
                object_list_unit_id=MAP_REVEALER_ID,
                location_x=q1_pos[0],
                location_y=q1_pos[1],
            )
        send_highlight_chat(
            t_poi,
            "<YELLOW>",
            f"[EKSPLORACJA - ZAGINIONA KARAWANA (124, 178)] Gracz P{h_p.value} odnalazł wozy z łupem (+{poi2_res} Żywności i +{poi2_res} Złota dla każdego) oraz mapy ujawniające Obóz Karawany Q1 (154, 190)!",
            flare_x=124,
            flare_y=178,
            recipients=human_players,
        )

    poi3_res = scale_eco_reward(150, eco_mult)
    poi3_triggers = [
        tm.add_trigger(f"06e_PoI3_Scout_P{h_p.value}", enabled=True, looping=False)
        for h_p in human_players
    ]
    for h_p, t_poi in zip(human_players, poi3_triggers):
        safe_call(
            t_poi.new_condition.objects_in_area,
            source_player=h_p,
            area_x1=47,
            area_y1=87,
            area_x2=53,
            area_y2=93,
            quantity=1,
        )
        for other_t in poi3_triggers:
            safe_call(t_poi.new_effect.deactivate_trigger, trigger_id=other_t.trigger_id)
        for lc_x, lc_y in [(49, 90), (51, 90)]:
            safe_call(
                t_poi.new_effect.create_object,
                source_player=h_p,
                object_list_unit_id=UnitInfo.LIGHT_CAVALRY.ID,
                location_x=lc_x,
                location_y=lc_y,
            )
        for ally_p in human_players:
            add_player_resource(t_poi, ally_p, RES_STONE, poi3_res)
            add_player_resource(t_poi, ally_p, RES_GOLD, poi3_res)
            safe_call(
                t_poi.new_effect.create_object,
                source_player=ally_p,
                object_list_unit_id=MAP_REVEALER_ID,
                location_x=122,
                location_y=62,
            )
        send_highlight_chat(
            t_poi,
            "<GREEN>",
            f"[EKSPLORACJA - KAMIEŃ WĘDROWCA (50, 90)] Gracz P{h_p.value} zwerbował Zwiadowców (2x Lekka Kawaleria), zdobył +{poi3_res} Kamienia i +{poi3_res} Złota dla każdego oraz odsłonił bród rzeczny (122, 62)!",
            flare_x=50,
            flare_y=90,
            recipients=human_players,
        )

    # ==============================================================================
    # 11. ZNISZCZENIE 6 SETTLEMENTÓW (GRADACJA FURII GRADE 1-3 + KIERUNKOWE ODWETY)
    # ==============================================================================
    t_obj_header_s = tm.add_trigger("00_Obj_Header_Settlements", enabled=True, looping=False)
    safe_call(t_obj_header_s.new_condition.timer, timer=99999)
    set_as_objective(t_obj_header_s, "-- SETTLEMENTY HORDY --", order=90, is_header=True)

    settlement_defs = [
        ("G1_North", PlayerId.FIVE, s_g1_north, "G1 - Polnocny (usuwa Berserkerow i Petardy)", 89, 1, 700, BALANCE["fury_g1_hp"], BALANCE["fury_g1_atk"],
         [(UnitInfo.CAVALIER.ID, 8), (UnitInfo.PIKEMAN.ID, 10)], *s_coords["G1_North"],
         48, 86, *deep_target_north),
        ("G1_East",  PlayerId.FIVE, s_g1_east,  "G1 - Wschodni (usuwa Huskarlow i Wielblady)", 88, 1, 700, BALANCE["fury_g1_hp"], BALANCE["fury_g1_atk"],
         [(UnitInfo.CAVALIER.ID, 8), (UnitInfo.PIKEMAN.ID, 10)], *s_coords["G1_East"],
         117, 178, *deep_target_east),
        ("G2_Snipers", PlayerId.SIX, s_g2_snipers, "G2 - Akademia (usuwa Snajperow, Mozdzierze i Saperow)", 87, 2, 1000, BALANCE["fury_g2_hp"], BALANCE["fury_g2_atk"],
         [(UnitInfo.CAVALIER.ID, 10), (UnitInfo.HALBERDIER.ID, 12)], *s_coords["G2_Snipers"],
         48, 86, *deep_target_north),
        ("G2_Mages",   PlayerId.SEVEN, s_g2_mages,   "G2 - Klasztor (usuwa Magow i Szakale)", 86, 2, 1000, BALANCE["fury_g2_hp"], BALANCE["fury_g2_atk"],
         [(UnitInfo.CAVALIER.ID, 10), (UnitInfo.HALBERDIER.ID, 12)], *s_coords["G2_Mages"],
         116, 114, *deep_target_center),
        ("G3_North", PlayerId.EIGHT, s_g3_north, "G3 - Cytadela Pln. (usuwa Slonie-Tanki Pln.)", 85, 3, 1500, BALANCE["fury_g3_hp"], BALANCE["fury_g3_atk"],
         [(ELITE_BATTLE_ELEPHANT_ID, 1), (UnitInfo.PALADIN.ID, 12), (UnitInfo.HALBERDIER.ID, 14)], *s_coords["G3_North"],
         116, 114, *deep_target_center),
        ("G3_East",  PlayerId.EIGHT, s_g3_east,  "G3 - Cytadela Wsch. (usuwa Slonie Wsch. i Rajdy Handlowe)", 84, 3, 1500, BALANCE["fury_g3_hp"], BALANCE["fury_g3_atk"],
         [(ELITE_BATTLE_ELEPHANT_ID, 1), (UnitInfo.PALADIN.ID, 12), (UnitInfo.HALBERDIER.ID, 14)], *s_coords["G3_East"],
         117, 178, *deep_target_east),
    ]

    var_settlements_cleared = ctx["variables"]["var_settlements_cleared"]
    g2_key_map = {
        "G2_Snipers": g2_snipers_key_bldgs,
        "G2_Mages": g2_mages_key_bldgs,
    }
    g3_flank_map = {
        "G3_North": g3_north_flank_castles,
        "G3_East": g3_east_flank_castles,
    }

    for s_key, s_owner, core_unit, obj_label, obj_order, grade, reward_res, g_hp, g_atk, counter_comp, sx, sy, ret_sx, ret_sy, ret_tx, ret_ty in settlement_defs:
        t_destroy = tm.add_trigger(f"05_Settlement_Destroyed_{s_key}", enabled=True, looping=False)
        set_as_objective(t_destroy, obj_label, order=obj_order)
        safe_call(t_destroy.new_condition.destroy_object, unit_object=core_unit.reference_id)

        if grade == 2:
            key_bldgs = g2_key_map[s_key]
            for kb in key_bldgs:
                safe_call(t_destroy.new_condition.destroy_object, unit_object=kb.reference_id)
            safe_call(
                t_destroy.new_condition.objects_in_area,
                source_player=s_owner,
                object_type=ObjectType.MILITARY,
                object_state=ObjectState.ALIVE,
                area_x1=max(0, sx - 16),
                area_y1=max(0, sy - 16),
                area_x2=min(MAP_SIZE - 1, sx + 16),
                area_y2=min(MAP_SIZE - 1, sy + 16),
                quantity=4,
                inverted=1,
            )
            g2_rel = add_camp_local_relief(
                camp_tag=f"Settle_{s_key}",
                owner=s_owner,
                cx=sx,
                cy=sy,
                core_unit=core_unit,
                escort_units=key_bldgs,
                core_hp_thresh=BALANCE["g2_relief_hp_threshold"],
                base_comp=[(UnitInfo.HALBERDIER.ID, 8), (UnitInfo.HEAVY_CAMEL_RIDER.ID, 6)],
                warn_msg=f"[ODSIEZ {s_key}!] Zaatakowany obóz wzywa lokalną odsiecz antykawalerii!",
            )
            for rel_tr in g2_rel:
                safe_call(t_destroy.new_effect.deactivate_trigger, trigger_id=rel_tr.trigger_id)
        elif grade == 3:
            flank_castles = g3_flank_map[s_key]
            for fc in flank_castles:
                safe_call(t_destroy.new_condition.destroy_object, unit_object=fc.reference_id)
            safe_call(
                t_destroy.new_condition.objects_in_area,
                source_player=PlayerId.EIGHT,
                object_type=ObjectType.MILITARY,
                object_state=ObjectState.ALIVE,
                area_x1=max(0, sx - 18),
                area_y1=max(0, sy - 18),
                area_x2=min(MAP_SIZE - 1, sx + 18),
                area_y2=min(MAP_SIZE - 1, sy + 18),
                quantity=4,
                inverted=1,
            )

            t_g3_shield_loop = tm.add_trigger(f"05_{s_key}_Center_Shield_Loop", enabled=False, looping=True)
            t_g3_shield_warn = tm.add_trigger(f"05_{s_key}_Center_Shield_Warn", enabled=True, looping=False)
            t_g3_flanks_down = tm.add_trigger(f"05_{s_key}_Flank_Castles_Down", enabled=True, looping=False)

            safe_call(t_g3_shield_loop.new_condition.timer, timer=2)
            safe_call(
                t_g3_shield_loop.new_effect.heal_object,
                source_player=PlayerId.EIGHT,
                object_list_unit_id=BuildingInfo.CASTLE.ID,
                object_type=ObjectType.BUILDING,
                area_x1=max(0, sx - 3),
                area_y1=max(0, sy - 3),
                area_x2=min(MAP_SIZE - 1, sx + 3),
                area_y2=min(MAP_SIZE - 1, sy + 3),
                quantity=BALANCE["g3_shield_heal"],
            )

            safe_call(
                t_g3_shield_warn.new_condition.object_hp,
                unit_object=core_unit.reference_id,
                comparison=Comparison.LESS,
                quantity=BALANCE["g3_shield_warn_hp"],
            )
            safe_call(
                t_g3_shield_warn.new_condition.object_hp,
                unit_object=core_unit.reference_id,
                comparison=Comparison.LARGER,
                quantity=0,
            )
            safe_call(t_g3_shield_warn.new_effect.activate_trigger, trigger_id=t_g3_shield_loop.trigger_id)
            send_highlight_chat(
                t_g3_shield_warn,
                "<ORANGE>",
                f"[{s_key} - TARCZA ZAMKU!] Zamek Centralny regeneruje +{BALANCE['g3_shield_heal']} HP/2s dopóki stoją oba Zamki boczne — zniszcz najpierw Zamki boczne!",
                flare_x=sx,
                flare_y=sy,
                recipients=human_players,
            )

            for fc in flank_castles:
                safe_call(t_g3_flanks_down.new_condition.destroy_object, unit_object=fc.reference_id)
            safe_call(t_g3_flanks_down.new_effect.deactivate_trigger, trigger_id=t_g3_shield_loop.trigger_id)
            safe_call(t_g3_flanks_down.new_effect.deactivate_trigger, trigger_id=t_g3_shield_warn.trigger_id)
            send_highlight_chat(
                t_g3_flanks_down,
                "<YELLOW>",
                f"[{s_key}] Oba Zamki boczne zburzone! Tarcza Zamku Centralnego opadła!",
                flare_x=sx,
                flare_y=sy,
                recipients=human_players,
            )

            for sh_tr in (t_g3_shield_loop, t_g3_shield_warn, t_g3_flanks_down):
                safe_call(t_destroy.new_effect.deactivate_trigger, trigger_id=sh_tr.trigger_id)

            g3_rel = add_camp_local_relief(
                camp_tag=f"Settle_{s_key}",
                owner=PlayerId.EIGHT,
                cx=sx,
                cy=sy,
                core_unit=core_unit,
                escort_units=flank_castles,
                core_hp_thresh=BALANCE["g3_relief_hp_threshold"],
                base_comp=[(UnitInfo.HALBERDIER.ID, 10), (UnitInfo.HEAVY_CAMEL_RIDER.ID, 8), (ELITE_BATTLE_ELEPHANT_ID, 2)],
                warn_msg=f"[CIĘŻKA ODSIECZ {s_key}!] Zewnętrzna Cytadela wzywa do środka ciężką odsiecz antykawalerii!",
            )
            for rel_tr in g3_rel:
                safe_call(t_destroy.new_effect.deactivate_trigger, trigger_id=rel_tr.trigger_id)

        collapse_camp_buildings(t_destroy, s_owner, sx, sy, radius=16 if grade == 3 else 14)

        for tr_w in all_settlement_wave_triggers[s_key]:
            safe_call(t_destroy.new_effect.deactivate_trigger, trigger_id=tr_w.trigger_id)

        deactivate_camp_handles(t_destroy, camp_leash_handles[s_key])
        safe_call(
            t_destroy.new_effect.change_variable,
            variable=var_settlements_cleared,
            operation=Operation.ADD,
            quantity=1,
        )

        scaled_reward = scale_eco_reward(reward_res, eco_mult)
        for h_p in human_players:
            add_player_resource(t_destroy, h_p, RES_GOLD, scaled_reward)
            add_player_resource(t_destroy, h_p, RES_FOOD, scaled_reward)

        add_enemy_combat_buff(t_destroy, ai_players, hp_add=g_hp, atk_add=g_atk)

        scaled_counter = scale_comp_by_factor(counter_comp, horde_scale)
        add_spawn_and_attack_effect(
            t_destroy, PlayerId.EIGHT,
            scaled_counter,
            spawn_x=ret_sx, spawn_y=ret_sy, target_x=ret_tx, target_y=ret_ty,
        )

        send_highlight_chat(
            t_destroy, "<AQUA>",
            f"=== [SETTLEMENT ZNISZCZONY: {s_key} (Stopien {grade})] === Jego oddzialy znikaja z fal (+{scaled_reward} Zlota/Zywnosci), a pozostale obozy zyskuja +{g_hp} HP i +{g_atk} Ataku!",
            flare_x=sx, flare_y=sy,
            recipients=human_players,
        )

    # 12. Warunki Zwycięstwa (Wielofazowy Finał + Przednia Straż + Tarcza Gwardii Słoni + Beacon) i Porażki
    boss_scale = max(horde_scale, variant.boss_scale_floor)
    t_shield_on, t_mage_heal_pulse, t_mage_beacon, t_shield_off = mage_aura_triggers
    t_clear_mage_shield = tm.add_trigger("07a_Reset_Mage_Shield_If_Active", enabled=True, looping=False)
    for s_def in settlement_defs:
        core_unit = s_def[2]
        safe_call(t_clear_mage_shield.new_condition.destroy_object, unit_object=core_unit.reference_id)
    safe_call(
        t_clear_mage_shield.new_condition.variable_value,
        variable=var_settlements_cleared,
        comparison=Comparison.EQUAL,
        quantity=len(settlement_defs),
    )
    safe_call(t_clear_mage_shield.new_condition.trigger_active, trigger_id=t_shield_off.trigger_id)
    for u_id in global_shielded_units:
        safe_modify_attribute(
            t_clear_mage_shield,
            PlayerId.SEVEN,
            u_id,
            ATTR_ARMOR,
            Operation.SUBTRACT,
            BALANCE["mage_shield_armor"],
            armor_class=3,
        )
        safe_modify_attribute(
            t_clear_mage_shield,
            PlayerId.SEVEN,
            u_id,
            ATTR_ARMOR,
            Operation.SUBTRACT,
            BALANCE["mage_shield_armor"],
            armor_class=4,
        )
    safe_call(t_clear_mage_shield.new_effect.deactivate_trigger, trigger_id=t_clear_mage_shield.trigger_id)

    t_boss_warn = tm.add_trigger("07a_All_Settlements_Destroyed_Boss_Warning", enabled=True, looping=False)
    t_boss_vanguard = tm.add_trigger("07a2_Boss_Vanguard_Flanks_30s", enabled=False, looping=False)
    t_boss_warn_15s = tm.add_trigger("07a3_Boss_Warning_15s", enabled=False, looping=False)
    t_boss_spawn = tm.add_trigger("07b_Spawn_Final_Boss_Wave", enabled=False, looping=False)
    t_boss_beacon = tm.add_trigger("07b_Boss_Beacon_15s", enabled=False, looping=True)
    t_boss_guard_heal = tm.add_trigger("07b_Boss_Elephant_Guard_Heal", enabled=False, looping=True)
    t_boss_guard_down = tm.add_trigger("07b_Boss_Elephants_Slain_Disable_Heal", enabled=False, looping=False)
    t_boss_confirm = tm.add_trigger("07c_Confirm_Boss_Spawned", enabled=False, looping=False)
    t_win = tm.add_trigger("07d_Victory_Final_Boss_Defeated", enabled=False, looping=False)

    for s_def in settlement_defs:
        core_unit = s_def[2]
        safe_call(t_boss_warn.new_condition.destroy_object, unit_object=core_unit.reference_id)
    safe_call(
        t_boss_warn.new_condition.variable_value,
        variable=var_settlements_cleared,
        comparison=Comparison.EQUAL,
        quantity=len(settlement_defs),
    )

    for esc_t in escalation_triggers:
        safe_call(t_boss_warn.new_effect.deactivate_trigger, trigger_id=esc_t.trigger_id)
    for end_t in endless_triggers:
        safe_call(t_boss_warn.new_effect.deactivate_trigger, trigger_id=end_t.trigger_id)
    for mt_t in ctx.get("main_thrust_triggers", []):
        safe_call(t_boss_warn.new_effect.deactivate_trigger, trigger_id=mt_t.trigger_id)
    for cur_t in ctx.get("courier_triggers", []):
        safe_call(t_boss_warn.new_effect.deactivate_trigger, trigger_id=cur_t.trigger_id)
    for kg_t in ctx.get("khan_guard_triggers", []):
        safe_call(t_boss_warn.new_effect.deactivate_trigger, trigger_id=kg_t.trigger_id)

    safe_call(
        t_boss_warn.new_effect.remove_object,
        source_player=PlayerId.EIGHT,
        object_list_unit_id=COURIER_UNIT_ID,
        area_x1=0,
        area_y1=0,
        area_x2=MAP_SIZE - 1,
        area_y2=MAP_SIZE - 1,
    )

    safe_call(t_boss_warn.new_effect.deactivate_trigger, trigger_id=t_clear_mage_shield.trigger_id)
    for aura_t in (t_shield_on, t_mage_heal_pulse, t_mage_beacon, t_shield_off):
        safe_call(t_boss_warn.new_effect.deactivate_trigger, trigger_id=aura_t.trigger_id)

    relief_hp = BALANCE["final_boss_fury_relief_hp"]
    relief_atk = BALANCE["final_boss_fury_relief_atk"]
    for spec in ENEMY_UNIT_REGISTRY.values():
        if spec.scales_hp and relief_hp > 0:
            safe_modify_attribute(
                t_boss_warn, PlayerId.EIGHT, spec.unit_id, ATTR_HIT_POINTS, Operation.SUBTRACT, relief_hp
            )
        if spec.attack_class is not None and relief_atk > 0:
            safe_modify_attribute(
                t_boss_warn,
                PlayerId.EIGHT,
                spec.unit_id,
                ATTR_ATTACK,
                Operation.SUBTRACT,
                relief_atk,
                armor_class=spec.attack_class,
            )

    for h_p in team1_players:
        safe_call(
            t_boss_warn.new_effect.kill_object,
            source_player=h_p,
            object_type=ObjectType.BUILDING,
            area_x1=110,
            area_y1=108,
            area_x2=124,
            area_y2=128,
        )

    for rx, ry in [(104, 114), (116, 114)]:
        for h_p in human_players:
            safe_call(
                t_boss_warn.new_effect.create_object,
                source_player=h_p,
                object_list_unit_id=MAP_REVEALER_ID,
                location_x=rx,
                location_y=ry,
            )

    send_highlight_chat(
        t_boss_warn,
        "<RED>",
        "[FINAŁOWY ALARM] Wszystkie 6 Twierdz Hordy runęło! Morale Hordy słabnie (-42 HP, -4 Ataku dla P8, aura Imama wyłączona). Macie 60 sekund na wycofanie armii pod Bramę Centralną (104, 114) — nadciąga Wielki Chan Subotai (6500 HP)!",
        flare_x=116,
        flare_y=114,
        recipients=human_players,
        sound_name=SOUND_BOSS_HORN,
    )
    safe_call(t_boss_warn.new_effect.activate_trigger, trigger_id=t_boss_vanguard.trigger_id)
    safe_call(t_boss_warn.new_effect.activate_trigger, trigger_id=t_boss_warn_15s.trigger_id)
    safe_call(t_boss_warn.new_effect.activate_trigger, trigger_id=t_boss_spawn.trigger_id)

    # 30s: Przednia Straz na skrzydla Polnocne i Wschodnie
    safe_call(t_boss_vanguard.new_condition.timer, timer=30)
    flank_comp = scale_comp_by_factor(
        [
            (UnitInfo.PALADIN.ID, 10),
            (UnitInfo.HEAVY_CAVALRY_ARCHER.ID, 10),
            (UnitInfo.SIEGE_RAM.ID, 2),
        ],
        boss_scale,
    )
    add_spawn_and_attack_effect(
        t_boss_vanguard,
        PlayerId.EIGHT,
        flank_comp,
        spawn_x=68,
        spawn_y=60,
        target_x=48,
        target_y=136,
    )
    add_spawn_and_attack_effect(
        t_boss_vanguard,
        PlayerId.EIGHT,
        flank_comp,
        spawn_x=116,
        spawn_y=162,
        target_x=68,
        target_y=152,
    )
    send_highlight_chat(
        t_boss_vanguard,
        "<RED>",
        "[FINAŁ - PRZEDNIA STRAŻ] Przednia Straż Chana uderza na skrzydła — za 30 s Wielki Chan zaatakuje Bramę Centralną!",
        flare_x=48,
        flare_y=100,
        recipients=human_players,
        sound_name=SOUND_ALARM,
    )
    for h_p in human_players:
        safe_call(
            t_boss_vanguard.new_effect.create_object,
            object_list_unit_id=FLARE_UNIT_ID,
            source_player=h_p,
            location_x=104,
            location_y=162,
            disable_sound=0,
        )

    # 45s: Ostrzezenie -15s przed Wielkim Chanem
    safe_call(t_boss_warn_15s.new_condition.timer, timer=45)
    send_highlight_chat(
        t_boss_warn_15s,
        "<RED>",
        "[FINAŁ - 15 SEKUND!] Wielki Chan Subotai (6500 HP) uderzy za 15 sekund na Bramę Centralną (116, 114)!",
        flare_x=116,
        flare_y=114,
        recipients=human_players,
        reveal=True,
    )

    # 60s: Glowny szturm Wielkiego Chana na Brame Centralna
    safe_call(t_boss_spawn.new_condition.timer, timer=BALANCE["final_boss_wait_sec"])
    add_spawn_and_attack_effect(
        t_boss_spawn,
        PlayerId.EIGHT,
        scale_comp_by_factor(
            [
                (FINAL_BOSS_HERO_ID, 1),
                (ELITE_BATTLE_ELEPHANT_ID, 6),
                (UnitInfo.PALADIN.ID, 16),
                (UnitInfo.SIEGE_RAM.ID, 4),
            ],
            boss_scale,
        ),
        spawn_x=116,
        spawn_y=114,
        target_x=54,
        target_y=146,
    )
    add_spawn_and_attack_effect(
        t_boss_spawn,
        PlayerId.SEVEN,
        scale_comp_by_factor([(IMAM_UNIT_ID, 2)], boss_scale),
        spawn_x=118,
        spawn_y=122,
        target_x=54,
        target_y=146,
    )
    send_highlight_chat(
        t_boss_spawn,
        "<RED>",
        f"[OSTATNI SZTURM] Wielki Chan Subotai (6500 HP, regeneruje +{variant.boss_regen_per_3s} HP/3s dopóki w strefie bitwy (15..140, 85..185) żyje Żelazny Słoń!) uderza na Bramę Centralną (116, 114)!",
        flare_x=116,
        flare_y=114,
        recipients=human_players,
        reveal=True,
        sound_name=SOUND_BOSS_HORN,
    )
    for _ in range(2):
        for h_p in human_players:
            safe_call(
                t_boss_spawn.new_effect.create_object,
                object_list_unit_id=FLARE_UNIT_ID,
                source_player=h_p,
                location_x=116,
                location_y=114,
                disable_sound=0,
            )
    safe_call(t_boss_spawn.new_effect.activate_trigger, trigger_id=t_boss_confirm.trigger_id)
    safe_call(t_boss_spawn.new_effect.activate_trigger, trigger_id=t_boss_guard_heal.trigger_id)
    safe_call(t_boss_spawn.new_effect.activate_trigger, trigger_id=t_boss_guard_down.trigger_id)
    safe_call(t_boss_spawn.new_effect.activate_trigger, trigger_id=t_boss_beacon.trigger_id)

    safe_call(t_boss_beacon.new_condition.timer, timer=15)
    safe_call(
        t_boss_beacon.new_condition.objects_in_area,
        area_x1=0,
        area_y1=0,
        area_x2=MAP_SIZE - 1,
        area_y2=MAP_SIZE - 1,
        source_player=PlayerId.EIGHT,
        object_list=FINAL_BOSS_HERO_ID,
        object_state=ObjectState.ALIVE,
        quantity=1,
    )
    send_highlight_chat(
        t_boss_beacon,
        "<RED>",
        f"[WIELKI CHAN SUBOTAI - 116,114] Zabij Żelazne Słonie gwardii, aby wyłączyć regenerację Bossa (+{variant.boss_regen_per_3s} HP/3s)!",
        flare_x=116,
        flare_y=114,
        recipients=human_players,
    )

    safe_call(t_boss_guard_heal.new_condition.timer, timer=3)
    safe_call(
        t_boss_guard_heal.new_condition.objects_in_area,
        area_x1=15,
        area_y1=85,
        area_x2=140,
        area_y2=185,
        source_player=PlayerId.EIGHT,
        object_list=ELITE_BATTLE_ELEPHANT_ID,
        object_state=ObjectState.ALIVE,
        quantity=1,
    )
    safe_call(
        t_boss_guard_heal.new_effect.heal_object,
        source_player=PlayerId.EIGHT,
        object_list_unit_id=FINAL_BOSS_HERO_ID,
        area_x1=0,
        area_y1=0,
        area_x2=MAP_SIZE - 1,
        area_y2=MAP_SIZE - 1,
        quantity=variant.boss_regen_per_3s,
    )

    safe_call(t_boss_guard_down.new_condition.timer, timer=10)
    safe_call(
        t_boss_guard_down.new_condition.objects_in_area,
        area_x1=15,
        area_y1=85,
        area_x2=140,
        area_y2=185,
        source_player=PlayerId.EIGHT,
        object_list=ELITE_BATTLE_ELEPHANT_ID,
        object_state=ObjectState.ALIVE,
        quantity=1,
        inverted=True,
    )
    safe_call(t_boss_guard_down.new_effect.deactivate_trigger, trigger_id=t_boss_guard_heal.trigger_id)
    send_highlight_chat(
        t_boss_guard_down,
        "<GREEN>",
        "[FINAŁ] Gwardia Żelaznych Słoni padła — Wielki Chan Subotai stracił regenerację!",
        flare_x=104,
        flare_y=114,
        recipients=human_players,
    )

    safe_call(
        t_boss_confirm.new_condition.objects_in_area,
        area_x1=0,
        area_y1=0,
        area_x2=MAP_SIZE - 1,
        area_y2=MAP_SIZE - 1,
        source_player=PlayerId.EIGHT,
        object_list=FINAL_BOSS_HERO_ID,
        object_state=ObjectState.ALIVE,
        quantity=1,
    )
    safe_call(t_boss_confirm.new_effect.activate_trigger, trigger_id=t_win.trigger_id)

    set_as_objective(t_win, "FINAL: Zgladz Wielkiego Chana Subotaia (6500 HP) przed Brama Centralna!", order=99)
    safe_call(t_win.new_condition.timer, timer=5)
    safe_call(
        t_win.new_condition.objects_in_area,
        area_x1=0,
        area_y1=0,
        area_x2=MAP_SIZE - 1,
        area_y2=MAP_SIZE - 1,
        source_player=PlayerId.EIGHT,
        object_list=FINAL_BOSS_HERO_ID,
        object_state=ObjectState.ALIVE,
        quantity=1,
        inverted=True,
    )
    send_highlight_chat(
        t_win,
        "<GREEN>",
        "=== [ZWYCIĘSTWO!] === Wielki Chan Subotai padł przed Bramą Centralną! Ostatni Szturm Hordy został złamany!",
        flare_x=104,
        flare_y=114,
        recipients=human_players,
    )
    safe_call(t_win.new_effect.deactivate_trigger, trigger_id=t_boss_guard_heal.trigger_id)
    safe_call(t_win.new_effect.deactivate_trigger, trigger_id=t_boss_guard_down.trigger_id)
    safe_call(t_win.new_effect.deactivate_trigger, trigger_id=t_boss_beacon.trigger_id)
    for h_p in human_players:
        safe_call(
            t_win.new_effect.create_object,
            source_player=h_p,
            object_list_unit_id=FLARE_UNIT_ID,
            location_x=54,
            location_y=146,
            disable_sound=0,
        )
    for t1_p in team1_players:
        safe_call(t_win.new_effect.declare_victory, source_player=t1_p, enabled=1)

    t_last_stand = tm.add_trigger("08a_Last_Stand_Citadel_40pct", enabled=True, looping=False)
    safe_call(
        t_last_stand.new_condition.object_hp,
        unit_object=allied_citadel.reference_id,
        comparison=Comparison.LESS,
        quantity=BALANCE["citadel_last_stand_hp"],
    )
    safe_call(
        t_last_stand.new_condition.object_hp,
        unit_object=allied_citadel.reference_id,
        comparison=Comparison.LARGER,
        quantity=0,
    )
    send_highlight_chat(
        t_last_stand,
        "<RED>",
        "[OSTATNIA REDUTA CYTADELI!] Cytadela spadła poniżej 40% HP! Awaryjna naprawa (+1000 HP) i mobilizacja Gwardii Cytadeli (6x Halabardnik + 6x Arbalester)!",
        flare_x=54,
        flare_y=146,
        recipients=human_players,
        sound_name=SOUND_ALARM,
    )
    safe_call(
        t_last_stand.new_effect.heal_object,
        source_player=variant.citadel_owner,
        object_list_unit_id=FEITORIA_ID,
        object_type=ObjectType.BUILDING,
        area_x1=50,
        area_y1=142,
        area_x2=58,
        area_y2=150,
        quantity=BALANCE["citadel_last_stand_heal"],
    )
    for guard_x in range(50, 56):
        safe_call(
            t_last_stand.new_effect.create_object,
            source_player=variant.citadel_owner,
            object_list_unit_id=UnitInfo.HALBERDIER.ID,
            location_x=guard_x,
            location_y=151,
        )
        safe_call(
            t_last_stand.new_effect.create_object,
            source_player=variant.citadel_owner,
            object_list_unit_id=UnitInfo.ARBALESTER.ID,
            location_x=guard_x,
            location_y=152,
        )
    safe_call(
        t_last_stand.new_effect.attack_move,
        source_player=variant.citadel_owner,
        area_x1=49,
        area_y1=150,
        area_x2=56,
        area_y2=153,
        location_x=54,
        location_y=146,
    )

    t_lose = tm.add_trigger("08_Defeat_Citadel_Lost", enabled=True, looping=False)
    safe_call(t_lose.new_condition.destroy_object, unit_object=allied_citadel.reference_id)
    for ai_p in ai_players:
        safe_call(t_lose.new_effect.declare_victory, source_player=ai_p, enabled=1)

    # 13. Licznik Czasu do Następnej Fali (Crash-Safe w panelu Objectives)
    wave_timer_triggers, t_boss_banner = setup_wave_countdown_timer(tm, ctx)
    for wt_tr in wave_timer_triggers:
        safe_call(t_boss_warn.new_effect.deactivate_trigger, trigger_id=wt_tr.trigger_id)
    safe_call(t_boss_warn.new_effect.activate_trigger, trigger_id=t_boss_banner.trigger_id)
    safe_call(t_win.new_effect.deactivate_trigger, trigger_id=t_boss_banner.trigger_id)
