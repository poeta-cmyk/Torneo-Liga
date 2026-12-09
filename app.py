import json
import os
import random
import base64
import urllib.request
import urllib.error
import streamlit as st

st.set_page_config(page_title="Torneo Relámpago - Dominó", layout="wide")

ARCHIVO_ESTADO = "torneos_estado.json"
CLAVE_ACCESO = os.getenv("DOMINO_CLAVE_ACCESO", "POETA1479")
CLAVE_ELIMINAR = os.getenv("DOMINO_CLAVE_ELIMINAR", "POETA1479")


def _sincronizar_github(contenido_texto: str) -> None:
    """Sincroniza torneos_estado.json con GitHub si existen credenciales en st.secrets."""
    try:
        token = st.secrets.get("GITHUB_TOKEN", "")
        repo = st.secrets.get("GITHUB_REPO", "")
        branch = st.secrets.get("GITHUB_BRANCH", "main")
        ruta = st.secrets.get("GITHUB_FILE_PATH", ARCHIVO_ESTADO)
        if not token or not repo:
            return

        url = f"https://api.github.com/repos/{repo}/contents/{ruta}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "domino-relampago-app",
        }

        sha = None
        try:
            req_get = urllib.request.Request(f"{url}?ref={branch}", headers=headers, method="GET")
            with urllib.request.urlopen(req_get, timeout=8) as resp:
                data_get = json.loads(resp.read().decode("utf-8"))
                sha = data_get.get("sha")
        except urllib.error.HTTPError as e:
            if e.code != 404:
                return

        payload = {
            "message": f"Persistir estado: {ruta}",
            "content": base64.b64encode(contenido_texto.encode("utf-8")).decode("utf-8"),
            "branch": branch,
        }
        if sha:
            payload["sha"] = sha

        req_put = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={**headers, "Content-Type": "application/json"},
            method="PUT",
        )
        with urllib.request.urlopen(req_put, timeout=8):
            pass
    except Exception:
        pass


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
    _sincronizar_github(texto)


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
        gano_13_prev = prev_13 > prev_24
        for n in lado_13:
            a = mapa[n]
            a["jj"] -= 1
            a["p_mas"] -= prev_13
            a["p_menos"] -= prev_24
            if gano_13_prev:
                a["jg"] -= 1
            else:
                a["jp"] -= 1
        for n in lado_24:
            a = mapa[n]
            a["jj"] -= 1
            a["p_mas"] -= prev_24
            a["p_menos"] -= prev_13
            if not gano_13_prev:
                a["jg"] -= 1
            else:
                a["jp"] -= 1

    gano_13 = pts_13 > pts_24
    for n in lado_13:
        a = mapa[n]
        a["jj"] += 1
        a["p_mas"] += pts_13
        a["p_menos"] += pts_24
        if gano_13:
            a["jg"] += 1
        else:
            a["jp"] += 1

    for n in lado_24:
        a = mapa[n]
        a["jj"] += 1
        a["p_mas"] += pts_24
        a["p_menos"] += pts_13
        if not gano_13:
            a["jg"] += 1
        else:
            a["jp"] += 1

    mesa["pts_13"] = pts_13
    mesa["pts_24"] = pts_24
    mesa["aplicada"] = True


if "autenticado" not in st.session_state:
    st.session_state.autenticado = False
if "vista" not in st.session_state:
    st.session_state.vista = "inicio"
if "torneos" not in st.session_state:
    st.session_state.torneos = cargar_torneos()
if "torneo_activo_id" not in st.session_state:
    st.session_state.torneo_activo_id = None
if "modalidad_borrador" not in st.session_state:
    st.session_state.modalidad_borrador = "RELÁMPAGO"
if "confirmar_borrar_id" not in st.session_state:
    st.session_state.confirmar_borrar_id = None


if not st.session_state.autenticado:
    st.title("Acceso al Sistema de Torneos")
    st.caption("Sistema creado por Franz Lameda")
    clave = st.text_input("Ingrese la contraseña", type="password")
    if st.button("Entrar", type="primary"):
        if clave == CLAVE_ACCESO:
            st.session_state.autenticado = True
            st.session_state.vista = "inicio"
            st.rerun()
        else:
            st.error("Contraseña incorrecta.")
    st.stop()


if st.session_state.vista == "inicio":
    st.title("Torneo Relámpago")
    st.caption("Sistema creado por Franz Lameda")
    st.subheader("Seleccione una opción")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("TORNEOS", use_container_width=True):
            st.session_state.confirmar_borrar_id = None
            st.session_state.vista = "torneos"
            st.rerun()
    with col2:
        if st.button("NUEVO TORNEO", type="primary", use_container_width=True):
            st.session_state.vista = "modalidad"
            st.rerun()


elif st.session_state.vista == "torneos":
    st.title("TORNEOS GUARDADOS")
    if st.button("← Volver al Inicio"):
        st.session_state.confirmar_borrar_id = None
        st.session_state.vista = "inicio"
        st.rerun()

    if not st.session_state.torneos:
        st.info("No hay torneos guardados todavía.")
    else:
        for t in st.session_state.torneos:
            with st.container(border=True):
                c_info, c_abrir, c_elim = st.columns([6, 2, 2])
                estado_txt = "CULMINADO" if t.get("culminado") else f"RONDA {t.get('ronda_actual', 1)}/{t.get('rondas_totales', 1)}"
                with c_info:
                    st.markdown(f"**{t['nombre']}** — *{t['modalidad']}*")
                    st.caption(f"Rondas: {t['rondas_totales']} | Meta: {t['meta']} | Atletas: {len(t['atletas'])} | Estado: {estado_txt}")
                with c_abrir:
                    if st.button("ABRIR", key=f"abrir_{t['id']}", type="primary", use_container_width=True):
                        st.session_state.torneo_activo_id = t["id"]
                        st.session_state.confirmar_borrar_id = None
                        st.session_state.vista = "gestion"
                        st.rerun()
                with c_elim:
                    if st.button("ELIMINAR", key=f"elim_{t['id']}", use_container_width=True):
                        st.session_state.confirmar_borrar_id = t["id"]
                        st.rerun()

                if st.session_state.confirmar_borrar_id == t["id"]:
                    st.warning(f"Confirme eliminar **{t['nombre']}**")
                    clave_del = st.text_input("Clave de eliminación", type="password", key=f"clave_del_{t['id']}")
                    c_conf, c_canc = st.columns(2)
                    with c_conf:
                        if st.button("Confirmar eliminación", key=f"conf_del_{t['id']}"):
                            if clave_del == CLAVE_ELIMINAR:
                                st.session_state.torneos = [
                                    item for item in st.session_state.torneos if item["id"] != t["id"]
                                ]
                                if st.session_state.torneo_activo_id == t["id"]:
                                    st.session_state.torneo_activo_id = None
                                st.session_state.confirmar_borrar_id = None
                                persistir_ahora()
                                st.rerun()
                            else:
                                st.error("Clave de eliminación incorrecta.")
                    with c_canc:
                        if st.button("Cancelar", key=f"canc_del_{t['id']}"):
                            st.session_state.confirmar_borrar_id = None
                            st.rerun()


elif st.session_state.vista == "modalidad":
    st.title("NUEVO TORNEO — Modalidad")
    if st.button("← Volver al Inicio"):
        st.session_state.vista = "inicio"
        st.rerun()

    col1, col2 = st.columns(2)
    with col1:
        if st.button("RELÁMPAGO", type="primary", use_container_width=True):
            st.session_state.modalidad_borrador = "RELÁMPAGO"
            st.session_state.vista = "config_relampago"
            st.rerun()
    with col2:
        if st.button("LIGA", use_container_width=True):
            st.info("La modalidad LIGA queda reservada para su etapa posterior. Seleccione RELÁMPAGO para continuar.")


elif st.session_state.vista == "config_relampago":
    st.title("Configurar Torneo Relámpago")
    if st.button("← Volver a Modalidad"):
        st.session_state.vista = "modalidad"
        st.rerun()

    nombre_torneo = st.text_input("Nombre del torneo", value="Torneo Relámpago")
    c1, c2 = st.columns(2)
    with c1:
        rondas_totales = st.number_input("Número de rondas", min_value=1, max_value=20, value=5, step=1)
    with c2:
        meta = st.number_input("Meta del encuentro (puntos)", min_value=50, max_value=500, value=100, step=10)

    st.subheader("Atletas inscritos (uno por línea o separados por coma)")
    texto_atletas = st.text_area(
        "Lista de atletas",
        height=180,
        placeholder="Ejemplo:\nCarlos Pérez\nAna Gómez\nLuis Rivas...",
    )

    if st.button("Iniciar Torneo y Guardar", type="primary"):
        brutos = [
            x.strip()
            for linea in texto_atletas.splitlines()
            for x in linea.split(",")
            if x.strip()
        ]
        nombres = sorted(list(dict.fromkeys(brutos)), key=str.lower)
        if len(nombres) < 4:
            st.error("Ingrese al menos 4 atletas para iniciar el torneo.")
        elif not nombre_torneo.strip():
            st.error("Ingrese un nombre para el torneo.")
        else:
            atletas_obj = [crear_atleta_base(n, idx + 1) for idx, n in enumerate(nombres)]
            nuevo_torneo = {
                "id": f"tr_{len(st.session_state.torneos) + 1}_{random.randint(1000, 9999)}",
                "nombre": nombre_torneo.strip(),
                "modalidad": "RELÁMPAGO",
                "rondas_totales": int(rondas_totales),
                "meta": int(meta),
                "ronda_actual": 1,
                "culminado": False,
                "atletas": atletas_obj,
                "rondas": [],
            }
