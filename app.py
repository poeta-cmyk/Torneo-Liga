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
# 2. GENERACION DE PRIMERA RONDA (AL AZAR)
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
            if not n_t:
                st.warning("Debe escribir un nombre para el torneo.")
            elif n_t.lower() in [k.lower() for k in st.session_state.torneos.keys()]:
                st.error("Ya existe un torneo con ese nombre.")
            else:
                st.session_state.torneos[n_t] = {
                    "nombre": n_t,
                    "meta": meta_puntos,
                    "rondas": cant_rondas,
                    "atletas": [],
                    "ronda_actual": 1,
                    "resultados_rondas": {},
                }
                guardar_base_torneos(st.session_state.torneos)
                st.session_state.torneo_actual = n_t
                st.session_state.vista = "inscribir_atletas"
                st.rerun()


# -----------------------------------------------------------------------------
# 7. INSCRIPCION DE ATLETAS (ORDEN ALFABETICO)
# -----------------------------------------------------------------------------
elif st.session_state.vista == "inscribir_atletas":
    t_actual = st.session_state.torneo_actual
    datos_t = st.session_state.torneos[t_actual]

    st.title(t_actual)
    st.caption(f"Meta: {datos_t['meta']} pts | Rondas: {datos_t['rondas']}")

    if st.button("⬅ Volver al Inicio"):
        st.session_state.vista = "puerta"
        st.rerun()

    st.markdown("### Inscripción de Atletas")

    with st.form("form_agregar_atleta", clear_on_submit=True):
        nuevo_atleta = st.text_input("Nombre del Atleta:")
        if st.form_submit_button("Agregar Atleta"):
            n_a = nuevo_atleta.strip()
            lista_actual = datos_t["atletas"]
            if not n_a:
                st.warning("Ingrese un nombre válido.")
            elif n_a.lower() in [x.lower() for x in lista_actual]:
                st.error("El atleta ya está inscrito.")
            else:
                lista_actual.append(n_a)
                lista_actual.sort(key=lambda x: x.lower())
                guardar_base_torneos(st.session_state.torneos)
                st.success("Atleta agregado.")
                st.rerun()

    atletas = datos_t["atletas"]
    st.markdown(f"**Atletas Inscritos ({len(atletas)}):**")
    for idx, atleta in enumerate(atletas):
        st.write(f"**{idx + 1}.** {atleta}")

    if len(atletas) >= 4:
        st.markdown("---")
        if st.button("GENERAR PRIMERA RONDA", type="primary", use_container_width=True):
            mesas, byes = crear_primera_ronda_azar(atletas)
            datos_t["ronda_actual"] = 1
            datos_t["resultados_rondas"]["1"] = {
                "mesas": mesas,
                "byes": byes,
            }
            guardar_base_torneos(st.session_state.torneos)
            st.session_state.vista = "ronda_1"
            st.rerun()


# -----------------------------------------------------------------------------
# 8. PRIMERA RONDA CON ANOTADORES
# -----------------------------------------------------------------------------
elif st.session_state.vista == "ronda_1":
    t_actual = st.session_state.torneo_actual
    datos_t = st.session_state.torneos[t_actual]
    meta = datos_t["meta"]
    ronda_1 = datos_t.get
