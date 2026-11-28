import json
import os
import random
import streamlit as st

st.set_page_config(
    page_title="Torneo Liga - Franz Lameda", page_icon="🀁", layout="wide"
)

CLAVE_ACCESO = "POETA1479"
ARCHIVO_ESTADO = "torneos_estado.json"


# -----------------------------------------------------------------------------
# 1. BASE DE DATOS PERSISTENTE
# -----------------------------------------------------------------------------
def cargar_base_torneos():
    if os.path.exists(ARCHIVO_ESTADO):
        try:
            with open(ARCHIVO_ESTADO, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return {}


def guardar_base_torneos(torneos):
    with open(ARCHIVO_ESTADO, "w", encoding="utf-8") as f:
        json.dump(torneos, f, ensure_ascii=False, indent=4)


# -----------------------------------------------------------------------------
# 2. GENERACION DE RONDAS Y RANKING
# -----------------------------------------------------------------------------
def crear_primera_ronda_azar(atletas):
    mezclados = list(atletas)
    random.shuffle(mezclados)

    residuo = len(mezclados) % 4
    byes = mezclados[:residuo] if residuo > 0 else []
    en_juego = mezclados[residuo:]

    mesas = {}
    num_mesas = len(en_juego) // 4
    for m_idx in range(num_mesas):
        base = 4 * m_idx
        mesas[f"mesa_{m_idx + 1}"] = {
            "pareja_A": [en_juego[base], en_juego[base + 2]],
            "pareja_B": [en_juego[base + 1], en_juego[base + 3]],
            "pts_A": 0,
            "pts_B": 0,
        }

    return mesas, byes


def calcular_ranking(datos_t):
    meta = datos_t["meta"]
    retirados = set(datos_t.get("retirados", []))
    amonestaciones = datos_t.get("amonestaciones", {})
    stats = {
        j: {
            "nombre": j,
            "JG": 0,
            "PF": 0,
            "PC": 0,
            "DIF": 0,
            "amonestaciones": amonestaciones.get(j, 0),
            "activo": j not in retirados,
        }
        for j in datos_t.get("atletas", [])
    }

    for r_data in datos_t.get("resultados_rondas", {}).values():
        for jb in r_data.get("byes", []):
            if jb in stats:
                stats[jb]["JG"] += 1
                stats[jb]["PF"] += meta
                stats[jb]["PC"] += meta // 2

        for m_data in r_data.get("mesas", {}).values():
            pa = m_data.get("pareja_A", [])
            pb = m_data.get("pareja_B", [])
            pts_a = int(m_data.get("pts_A", 0))
            pts_b = int(m_data.get("pts_B", 0))

            if pts_a > pts_b:
                for j in pa:
                    if j in stats:
                        stats[j]["JG"] += 1
            elif pts_b > pts_a:
                for j in pb:
                    if j in stats:
                        stats[j]["JG"] += 1

            for j in pa:
                if j in stats:
                    stats[j]["PF"] += pts_a
                    stats[j]["PC"] += pts_b
            for j in pb:
                if j in stats:
                    stats[j]["PF"] += pts_b
                    stats[j]["PC"] += pts_a

    lista = []
    for d in stats.values():
        penal = d["amonestaciones"]
        if penal > 0:
            d["PF"] = max(0, d["PF"] - penal)
        d["DIF"] = d["PF"] - d["PC"]
        lista.append(d)

    lista.sort(key=lambda x: (x["JG"], x["DIF"], x["PF"]), reverse=True)
    return lista


def crear_ronda_por_orden(datos_t):
    ordenados = [d["nombre"] for d in calcular_ranking(datos_t) if d["activo"]]
    residuo = len(ordenados) % 4
    byes = ordenados[:residuo] if residuo > 0 else []
    en_juego = ordenados[residuo:]

    mesas = {}
    num_mesas = len(en_juego) // 4
    for m_idx in range(num_mesas):
        base = 4 * m_idx
        mesas[f"mesa_{m_idx + 1}"] = {
            "pareja_A": [en_juego[base], en_juego[base + 2]],
            "pareja_B": [en_juego[base + 1], en_juego[base + 3]],
            "pts_A": 0,
            "pts_B": 0,
        }

    return mesas, byes


def render_botones_gestion(datos_t, r_str, sufijo):
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("Ver Ranking", key=f"btn_rank_{sufijo}", use_container_width=True):
            st.session_state.ver_ranking = not st.session_state.get("ver_ranking", False)
    with c2:
        if st.button("Retirados", key=f"btn_ret_{sufijo}", use_container_width=True):
            st.session_state.ver_ret = not st.session_state.get("ver_ret", False)
    with c3:
        if st.button("Amonestaciones", key=f"btn_amon_{sufijo}", use_container_width=True):
            st.session_state.ver_amon = not st.session_state.get("ver_amon", False)

    if st.session_state.get("ver_ranking", False):
        st.markdown("### Tabla de Posiciones Acumulada")
        st.dataframe(calcular_ranking(datos_t), use_container_width=True)

    if st.session_state.get("ver_ret", False):
        st.markdown("### Gestión de Atletas Retirados")
        datos_t.setdefault("retirados", [])
        j_ret_sel = st.selectbox(
            "Seleccione Atleta:", datos_t["atletas"], key=f"sel_ret_{sufijo}"
        )
        col_n, col_e = st.columns(2)
        with col_n:
            if st.button(
                "Retiro Normal (Fin de Ronda)",
                key=f"ret_norm_{sufijo}",
                use_container_width=True,
            ):
                if j_ret_sel not in datos_t["retirados"]:
                    datos_t["retirados"].append(j_ret_sel)
                    guardar_base_torneos(st.session_state.torneos)
                    st.success(f"{j_ret_sel} retirado.")
                    st.rerun()
        with col_e:
            if st.button(
                "Expulsión (Forfeit 0-Meta)",
                key=f"ret_exp_{sufijo}",
                use_container_width=True,
            ):
                if j_ret_sel not in datos_t["retirados"]:
                    datos_t["retirados"].append(j_ret_sel)
                    meta = datos_t["meta"]
                    for d_m in (
                        datos_t.get("resultados_rondas", {})
                        .get(r_str, {})
                        .get("mesas", {})
                        .values()
                    ):
                        if j_ret_sel in d_m["pareja_A"]:
                            d_m["pts_A"] = 0
                            d_m["pts_B"] = meta
                        elif j_ret_sel in d_m["pareja_B"]:
                            d_m["pts_A"] = meta
                            d_m["pts_B"] = 0
                    guardar_base_torneos(st.session_state.torneos)
                    st.error(f"{j_ret_sel} expulsado con marcador 0-{meta}.")
                    st.rerun()

    if st.session_state.get("ver_amon", False):
        st.markdown("### Registro de Amonestaciones")
        datos_t.setdefault("amonestaciones", {})
        col_j, col_p = st.columns(2)
        with col_j:
            j_sel = st.selectbox(
                "Seleccione Atleta:", datos_t["atletas"], key=f"sel_amon_{sufijo}"
            )
        with col_p:
            pts_penal = st.number_input(
                "Puntos de Penalización:",
                min_value=0,
                value=int(datos_t["amonestaciones"].get(j_sel, 0)),
                step=10,
                key=f"num_amon_{sufijo}",
            )
        if st.button(
            "Aplicar Penalización",
            key=f"apli_amon_{sufijo}",
            use_container_width=True,
        ):
            datos_t["amonestaciones"][j_sel] = pts_penal
            guardar_base_torneos(st.session_state.torneos)
            st.success(f"Penalización de {j_sel}: {pts_penal} pts.")
            st.rerun()


# -----------------------------------------------------------------------------
# 3. ESTADO DE SESION
# -----------------------------------------------------------------------------
if "autenticado" not in st.session_state:
    st.session_state.autenticado = False
if "vista" not in st.session_state:
    st.session_state.vista = "puerta"
if "torneos" not in st.session_state:
    st.session_state.torneos = cargar_base_torneos()
if "torneo_actual" not in st.session_state:
    st.session_state.torneo_actual = None
if "torneo_a_eliminar" not in st.session_state:
    st.session_state.torneo_a_eliminar = None


# -----------------------------------------------------------------------------
# 4. ACCESO POR CLAVE
# -----------------------------------------------------------------------------
if not st.session_state.autenticado:
    st.title("Torneo Liga")
    st.markdown("*Sistema creado por Franz Lameda*")
    st.markdown("### Acceso Autorizado")
    clave = st.text_input("Ingrese la clave de acceso:", type="password")
    if st.button("Iniciar Sesión"):
        if clave == CLAVE_ACCESO:
            st.session_state.autenticado = True
            st.rerun()
        else:
            st.error("Clave incorrecta. Intente nuevamente.")
    st.stop()


# -----------------------------------------------------------------------------
# 5. MENU PRINCIPAL
# -----------------------------------------------------------------------------
if st.session_state.vista == "puerta":
    st.title("Torneo Liga")
    st.markdown("*Sistema creado por Franz Lameda*")
    st.markdown("### Seleccione una opción")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("TORNEOS", use_container_width=True):
            st.session_state.torneo_a_eliminar = None
            st.session_state.vista = "lista_torneos"
            st.rerun()
    with col2:
        if st.button("NUEVO TORNEO", type="primary", use_container_width=True):
            st.session_state.vista = "nuevo_torneo"
            st.rerun()


# -----------------------------------------------------------------------------
# 6. CREAR NUEVO TORNEO
# -----------------------------------------------------------------------------
elif st.session_state.vista == "nuevo_torneo":
    st.title("Nuevo Torneo")
    if st.button("⬅ Volver al Inicio"):
        st.session_state.vista = "puerta"
        st.rerun()

    with st.form("form_nuevo_torneo"):
        nombre_torneo = st.text_input("Nombre del Torneo:")
        col_m, col_r = st.columns(2)
        with col_m:
            meta_puntos = st.selectbox("Marcador de Meta:", [100, 200], index=1)
        with col_r:
            cant_rondas = st.selectbox("Cantidad de Rondas:", [6, 7, 8, 9], index=1)

        if st.form_submit_button("INICIAR TORNEO", type="primary"):
            n_t = nombre_torneo.strip()
