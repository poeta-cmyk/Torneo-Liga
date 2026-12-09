import json
import os
import random
import streamlit as st

st.set_page_config(page_title="Torneo Relámpago", layout="wide")

ARCHIVO_ESTADO = "torneos_estado.json"
CLAVE_ACCESO = "POETA1479"
CLAVE_ELIMINAR = "POETA1479"


def cargar_torneos() -> list[dict]:
    if not os.path.exists(ARCHIVO_ESTADO):
        return []
    try:
        with open(ARCHIVO_ESTADO, "r", encoding="utf-8") as f:
            datos = json.load(f)
            return datos if isinstance(datos, list) else []
    except Exception:
        return []


def guardar_torneos(torneos: list[dict]) -> None:
    texto = json.dumps(torneos, ensure_ascii=False, indent=2)
    tmp_path = f"{ARCHIVO_ESTADO}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(texto)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, ARCHIVO_ESTADO)


def persistir_ahora() -> None:
    guardar_torneos(st.session_state.torneos)


def obtener_torneo_activo() -> dict | None:
    tid = st.session_state.get("torneo_activo_id")
    if not tid:
        return None
    for t in st.session_state.torneos:
        if t["id"] == tid:
            return t
    return None


def crear_atleta_base(nombre: str, idx_sorteo: int) -> dict:
    return {
        "nombre": nombre.strip(),
        "sorteo_inicial": idx_sorteo,
        "pos_ronda_anterior": idx_sorteo,
        "jg": 0,
        "jp": 0,
        "jj": 0,
        "p_mas": 0,
        "p_menos": 0,
        "byes": 0,
        "companeros": [],
    }


def calcular_ave(atleta: dict) -> float:
    if atleta["jj"] <= 0:
        return 0.0
    return round((atleta["jg"] / atleta["jj"]) * 1000, 2)


def ordenar_ranking(atletas: list[dict], ronda_actual: int) -> list[dict]:
    def clave(a: dict):
        ave = calcular_ave(a)
        dif = a["p_mas"] - a["p_menos"]
        p_mas = a["p_mas"]
        desempate_pos = a["sorteo_inicial"] if ronda_actual == 1 else a["pos_ronda_anterior"]
        return (-a["jg"], -ave, -dif, -p_mas, desempate_pos)

    return sorted(atletas, key=clave)


def aplicar_bono_bye(atleta: dict, meta: int) -> None:
    atleta["jg"] += 1
    atleta["jj"] += 1
    atleta["p_mas"] += meta
    atleta["p_menos"] += meta // 2
    atleta["byes"] += 1


def generar_ronda(torneo: dict, num_ronda: int, es_ronda_1: bool) -> dict:
    atletas = torneo["atletas"]
    meta = torneo["meta"]

    if es_ronda_1:
        orden = atletas[:]
        random.shuffle(orden)
        for idx, a in enumerate(orden, start=1):
            a["sorteo_inicial"] = idx
            a["pos_ronda_anterior"] = idx
    else:
        ranking_previo = ordenar_ranking(atletas, ronda_actual=num_ronda)
        for pos, a in enumerate(ranking_previo, start=1):
            a["pos_ronda_anterior"] = pos
        orden = ranking_previo[:]

    bye_atleta = None
    if len(orden) % 2 == 1:
        candidato_idx = None
        for i in range(len(orden) - 1, -1, -1):
            if orden[i]["byes"] == 0:
                candidato_idx = i
                break
        if candidato_idx is None:
            candidato_idx = len(orden) - 1
        bye_atleta = orden.pop(candidato_idx)
        aplicar_bono_bye(bye_atleta, meta)

    mesas = []
    pool = orden[:]
    mesa_num = 1
    while len(pool) >= 4:
        p1 = pool.pop(0)
        idx_p2 = 0
        for i, cand in enumerate(pool):
            if cand["nombre"] not in p1["companeros"]:
                idx_p2 = i
                break
        p2 = pool.pop(idx_p2)

        idx_p3 = 0
        for i, cand in enumerate(pool):
            if cand["nombre"] not in p1["companeros"]:
                idx_p3 = i
                break
        p3 = pool.pop(idx_p3)

        idx_p4 = 0
        for i, cand in enumerate(pool):
            if cand["nombre"] not in p2["companeros"]:
                idx_p4 = i
                break
        p4 = pool.pop(idx_p4)

        p1["companeros"].append(p3["nombre"])
        p3["companeros"].append(p1["nombre"])
        p2["companeros"].append(p4["nombre"])
        p4["companeros"].append(p2["nombre"])

        mesas.append(
            {
                "mesa": mesa_num,
                "p1": p1["nombre"],
                "p3": p3["nombre"],
                "p2": p2["nombre"],
                "p4": p4["nombre"],
                "pts_13": 0,
                "pts_24": 0,
                "aplicada": False,
            }
        )
        mesa_num += 1

    if len(pool) == 2:
        a_left, a_right = pool[0], pool[1]
        mesas.append(
            {
                "mesa": mesa_num,
                "p1": a_left["nombre"],
                "p3": None,
                "p2": a_right["nombre"],
                "p4": None,
                "pts_13": 0,
                "pts_24": 0,
                "aplicada": False,
            }
        )

    return {
        "numero": num_ronda,
        "bye": bye_atleta["nombre"] if bye_atleta else None,
        "mesas": mesas,
    }


def aplicar_resultado_mesa(torneo: dict, mesa: dict, pts_13: int, pts_24: int) -> None:
    if pts_13 == 0 and pts_24 == 0:
        return

    mapa = {a["nombre"]: a for a in torneo["atletas"]}
    lado_13 = [n for n in [mesa["p1"], mesa["p3"]] if n]
    lado_24 = [n for n in [mesa["p2"], mesa["p4"]] if n]

    if mesa.get("aplicada"):
        prev_13 = mesa["pts_13"]
        prev_24 = mesa["pts_24"]
        gano
