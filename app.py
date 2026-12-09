import json
import os
import random
from itertools import combinations
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Torneo Dominó - Sistema Suizo (v1.0)", layout="wide")

DATA_FILE = "torneos_suizo.json"


def load_data() -> dict:
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"torneos": {}}


def save_data(data: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def new_player_record(name: str, seed_order: int) -> dict:
    return {
        "nombre": name,
        "jg": 0,
        "jp": 0,
        "jj": 0,
        "p_mas": 0,
        "p_menos": 0,
        "bye_count": 0,
        "ronda1_sorteo": seed_order,
        "pos_entrada_ronda": seed_order,
        "parejas_previas": [],
    }


def apply_bye_bonus(player: dict, meta: int) -> None:
    player["jg"] += 1
    player["jj"] += 1
    player["p_mas"] += meta
    player["p_menos"] += meta // 2
    player["bye_count"] += 1


def sort_ranking(players: list[dict], ronda: int) -> list[dict]:
    def key_fn(p: dict):
        jj = p["jj"]
        ave = (p["jg"] / jj) * 1000 if jj > 0 else 0.0
        dif = p["p_mas"] - p["p_menos"]
        desempate = p["ronda1_sorteo"] if ronda <= 1 else p["pos_entrada_ronda"]
        # Mayor JG, mayor AVE, mayor DIF, mayor P+, menor posición de desempate
        return (-p["jg"], -ave, -dif, -p["p_mas"], desempate)

    return sorted(players, key=key_fn)


def ranking_dataframe(ordered_players: list[dict]) -> pd.DataFrame:
    rows = []
    for idx, p in enumerate(ordered_players, start=1):
        jj = p["jj"]
        ave = round((p["jg"] / jj) * 1000, 2) if jj > 0 else 0.0
        dif = p["p_mas"] - p["p_menos"]
        rows.append(
            {
                "Pos.": idx,
                "Atleta": p["nombre"],
                "JG": p["jg"],
                "JP": p["jp"],
                "AVE": ave,
                "P+": p["p_mas"],
                "P-": p["p_menos"],
                "DIF": dif,
            }
        )
    return pd.DataFrame(rows)


def pick_bye_player(ordered_players: list[dict]) -> str | None:
    """Viaja desde el final de la tabla hacia arriba entre quienes no hayan descansado."""
    if len(ordered_players) % 2 == 0:
        return None
    for p in reversed(ordered_players):
        if p["bye_count"] == 0:
            return p["nombre"]
    # Si todos ya descansaron al menos una vez, toma el último de la tabla
    return ordered_players[-1]["nombre"]


def generate_pairings(ordered_players: list[dict], bye_name: str | None) -> list[dict]:
    """Mesas de 4 con patrón P1 & P3 vs P2 & P4, procurando no repetir pareja."""
    active = [p for p in ordered_players if p["nombre"] != bye_name]
    prev_pairs = {
        frozenset(pair)
        for p in ordered_players
        for pair in p.get("parejas_previas", [])
    }

    mesas = []
    num_mesas = len(active) // 4
    pool = list(active)

    for m_idx in range(1, num_mesas + 1):
        if len(pool) < 4:
            break
        p1 = pool.pop(0)
        best_group = None
        best_repeats = 999

        # Busca entre los primeros candidatos una terna para completar mesa de 4
        candidates = pool[: min(len(pool), 8)]
        for comb in combinations(candidates, 3):
            p2, p3, p4 = comb
            # Parejas según patrón P1 y P3 vs P2 y P4
            par_a = frozenset([p1["nombre"], p3["nombre"]])
            par_b = frozenset([p2["nombre"], p4["nombre"]])
            repeats = (1 if par_a in prev_pairs else 0) + (1 if par_b in prev_pairs else 0)
            if repeats < best_repeats:
                best_repeats = repeats
                best_group = (p2, p3, p4)
                if repeats == 0:
                    break

        if best_group is None:
            p2, p3, p4 = pool.pop(0), pool.pop(0), pool.pop(0)
        else:
            p2, p3, p4 = best_group
            for chosen in (p2, p3, p4):
                pool.remove(chosen)

        mesas.append(
            {
                "mesa": m_idx,
                "p1": p1["nombre"],
                "p2": p2["nombre"],
                "p3": p3["nombre"],
                "p4": p4["nombre"],
                "pts_a": 0,
                "pts_b": 0,
                "registrada": False,
            }
        )

    return mesas


def start_next_round(torneo: dict) -> None:
    """Aplica Bye de la nueva ronda y arma mesas; 0 vs 0 no suma partidas jugadas."""
    nueva_ronda = torneo["ronda_actual"] + 1
    ordered_prev = sort_ranking(torneo["jugadores"], torneo["ronda_actual"])

    # Fija posición de entrada de la ronda inmediata anterior para desempates
    pos_map = {p["nombre"]: idx for idx, p in enumerate(ordered_prev, start=1)}
    for p in torneo["jugadores"]:
        p["pos_entrada_ronda"] = pos_map[p["nombre"]]

    ordered_entry = sort_ranking(torneo["jugadores"], nueva_ronda)
    bye_name = pick_bye_player(ordered_entry)

    if bye_name is not None:
        for p in torneo["jugadores"]:
            if p["nombre"] == bye_name:
                apply_bye_bonus(p, torneo["meta"])
                break

    # Reordena tras aplicar bonificación de Bye antes de armar mesas
    ordered_for_tables = sort_ranking(torneo["jugadores"], nueva_ronda)
    mesas = generate_pairings(ordered_for_tables, bye_name)

    torneo["ronda_actual"] = nueva_ronda
    torneo["bye_actual"] = bye_name
    torneo["mesas_actuales"] = mesas


# ---------------- INTERFAZ STREAMLIT ----------------
st.title("Gestión de Torneo de Dominó - Sistema Suizo")

data = load_data()

with st.sidebar:
    st.header("Acceso y Torneos")
    clave = st.text_input("Clave de acceso", type="password")
    if not clave:
        st.info("Ingresa una clave para gestionar torneos.")
        st.stop()

    torneos_clave = {
        k: v for k, v in data["torneos"].items() if v.get("clave") == clave
    }

    st.subheader("Crear torneo")
    nombre_t = st.text_input("Nombre del torneo")
    meta_t = st.number_input("Meta (puntos)", min_value=50, max_value=500, value=200, step=10)
    if st.button("Crear torneo"):
        if nombre_t.strip():
            tid = nombre_t.strip()
            if tid in data["torneos"]:
                st.error("Ya existe un torneo con ese nombre.")
            else:
                data["torneos"][tid] = {
                    "nombre": tid,
                    "clave": clave,
                    "meta": int(meta_t),
                    "estado": "inscripcion",
                    "ronda_actual": 0,
                    "bye_actual": None,
                    "jugadores": [],
                    "mesas_actuales": [],
                }
                save_data(data)
                st.rerun()
        else:
            st.warning("Escribe un nombre de torneo.")

    nombres_disponibles = list(torneos_clave.keys())
    if not nombres_disponibles:
        st.warning("No hay torneos asociados a esta clave.")
        st.stop()

    sel_torneo = st.selectbox("Seleccionar torneo", nombres_disponibles)

torneo = data["torneos"][sel_torneo]
st.subheader(f"Torneo: {torneo['nombre']} | Meta: {torneo['meta']} | Ronda: {torneo['ronda_actual']}")

tab1, tab2, tab3 = st.tabs(["Inscripción y Ronda 1", "Mesas", "Ranking"])

with tab1:
    st.markdown("### Inscripción alfabética")
    nuevo_atleta = st.text_input("Nombre del atleta")
    if st.button("Inscribir atleta"):
        if torneo["estado"] != "inscripcion":
            st.error("El torneo ya inició.")
        elif nuevo_atleta.strip():
            nombres_actuales = [j["nombre"].lower() for j in torneo["jugadores"]]
            if nuevo_atleta.strip().lower() in nombres_actuales:
                st.warning("Ese atleta ya está inscrito.")
            else:
                torneo["jugadores"].append(new_player_record(nuevo_atleta.strip(), 0))
                torneo["jugadores"].sort(key=lambda x: x["nombre"].lower())
                save_data(data)
