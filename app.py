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
    num_en_juego = len(mezclados) - residuo
    en_juego = mezclados[:num_en_juego]
    byes = mezclados[num_en_juego:] if residuo > 0 else []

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

    return mesas, byes, mezclados


# -----------------------------------------------------------------------------
# 2B. CALCULO DE RANKING POR RONDA
# -----------------------------------------------------------------------------
def obtener_orden_sorteo_r1(datos_t):
    r1 = datos_t.get("resultados_rondas", {}).get("1", {})
    if "orden_sorteo" in r1 and r1["orden_sorteo"]:
        return list(r1["orden_sorteo"])

    orden = []
    mesas = r1.get("mesas", {})
    for m_key in sorted(mesas.keys(), key=lambda k: int(k.split("_")[1])):
        pa = mesas[m_key].get("pareja_A", [])
        pb = mesas[m_key].get("pareja_B", [])
        if len(pa) == 2 and len(pb) == 2:
            orden.extend([pa[0], pb[0], pa[1], pb[1]])
    for jb in r1.get("byes", []):
        if jb not in orden:
            orden.append(jb)
    for a in datos_t.get("atletas", []):
        if a not in orden:
            orden.append(a)
    return orden


def calcular_ranking(datos_t):
    meta = int(datos_t.get("meta", 200))
    pts_bye_contra = meta // 2
    ronda_actual = int(datos_t.get("ronda_actual", 1))
    resultados = datos_t.get("resultados_rondas", {})

    orden_previo = obtener_orden_sorteo_r1(datos_t)
    stats = {
        a: {"jg": 0, "jp": 0, "p_favor": 0, "p_contra": 0}
        for a in orden_previo
    }

    ranking_lista = []

    for r_num in range(1, ronda_actual + 1):
        r_data = resultados.get(str(r_num), {})
        if not r_data:
            continue

        orden_entrada = r_data.get("orden_entrada")
        if orden_entrada:
            orden_previo = list(orden_entrada)

        pos_entrada = {a: idx for idx, a in enumerate(orden_previo)}

        # Sumar resultados de mesas iniciadas (distintas de 0 vs 0)
        for m_data in r_data.get("mesas", {}).values():
            pts_a = int(m_data.get("pts_A", 0))
            pts_b = int(m_data.get("pts_B", 0))
            if pts_a == 0 and pts_b == 0:
                continue

            pa = m_data.get("pareja_A", [])
            pb = m_data.get("pareja_B", [])
            gano_a = pts_a > pts_b
            gano_b = pts_b > pts_a

            for j in pa:
                if j in stats:
                    stats[j]["p_favor"] += pts_a
                    stats[j]["p_contra"] += pts_b
                    if gano_a:
                        stats[j]["jg"] += 1
                    elif gano_b:
                        stats[j]["jp"] += 1

            for j in pb:
                if j in stats:
                    stats[j]["p_favor"] += pts_b
                    stats[j]["p_contra"] += pts_a
                    if gano_b:
                        stats[j]["jg"] += 1
                    elif gano_a:
                        stats[j]["jp"] += 1

        # Sumar Bye de la ronda (1 JG, Meta a favor, Meta/2 en contra)
        for jb in r_data.get("byes", []):
            if jb in stats:
                stats[jb]["jg"] += 1
                stats[jb]["p_favor"] += meta
                stats[jb]["p_contra"] += pts_bye_contra

        filas = []
        for a in orden_previo:
            st_a = stats[a]
            jg = st_a["jg"]
            jp = st_a["jp"]
            jj = jg + jp
            ave = int(round((jg / jj) * 1000)) if jj > 0 else 0
            p_fav = st_a["p_favor"]
            p_con = st_a["p_contra"]
            dif = p_fav - p_con

            filas.append(
                {
                    "atleta": a,
                    "jg": jg,
                    "jp": jp,
                    "jj": jj,
                    "ave": ave,
                    "p_favor": p_fav,
                    "p_contra": p_con,
                    "dif": dif,
                    "pos_entrada": pos_entrada.get(a, 9999),
                }
            )

        # Baremo: 1) JG -> 2) DIF -> 3) P+ -> 4) Posicion de entrada de la ronda
        filas.sort(
            key=lambda x: (-x["jg"], -x["dif"], -x["p_favor"], x["pos_entrada"])
        )
        ranking_lista = filas
        orden_previo = [f["atleta"] for f in ranking_lista]

    for idx, f in enumerate(ranking_lista):
        f["pos"] = idx + 1

    return ranking_lista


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
if "modalidad_nuevo_torneo" not in st.session_state:
    st.session_state.modalidad_nuevo_torneo = "Torneo Liga"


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
            st.session_state.vista = "tipo_nuevo_torneo"
            st.rerun()


# -----------------------------------------------------------------------------
# 5B. SELECCION DE MODALIDAD DE NUEVO TORNEO
# -----------------------------------------------------------------------------
elif st.session_state.vista == "tipo_nuevo_torneo":
    st.title("Torneo Liga")
    st.markdown("*Sistema creado por Franz Lameda*")
    st.markdown("### Seleccione una opción")

    col_rel, col_lig = st.columns(2)
    with col_rel:
        if st.button("TORNEO RELÁMPAGO", use_container_width=True):
            st.session_state.modalidad_nuevo_torneo = "Torneo Relámpago"
            st.session_state.vista = "nuevo_torneo"
            st.rerun()
    with col_lig:
        if st.button("TORNEO LIGA", type="primary", use_container_width=True):
            st.session_state.modalidad_nuevo_torneo = "Torneo Liga"
            st.session_state.vista = "nuevo_torneo"
            st.rerun()


# -----------------------------------------------------------------------------
# 6. CREAR NUEVO TORNEO
# -----------------------------------------------------------------------------
elif st.session_state.vista == "nuevo_torneo":
    modalidad = st.session_state.get("modalidad_nuevo_torneo", "Torneo Liga")
    st.title(f"Nuevo Torneo — {modalidad}")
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
                    "modalidad": modalidad,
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
    mod_txt = f" | {datos_t['modalidad']}" if datos_t.get("modalidad") else ""

    st.title(t_actual)
    st.caption(f"Meta: {datos_t['meta']} pts | Rondas: {datos_t['rondas']}{mod_txt}")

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
            mesas, byes, orden_sorteo = crear_primera_ronda_azar(atletas)
            datos_t["ronda_actual"] = 1
            datos_t["resultados_rondas"]["1"] = {
                "mesas": mesas,
                "byes": byes,
                "orden_sorteo": orden_sorteo,
                "orden_entrada": orden_sorteo,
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
    ronda_1 = datos_t.get("resultados_rondas", {}).get("1", {})
    mesas = ronda_1.get("mesas", {})
    byes = ronda_1.get("byes", [])
    mod_txt = f" | {datos_t['modalidad']}" if datos_t.get("modalidad") else ""

    st.title(f"{t_actual} — Ronda 1")
    st.caption(f"Meta: {meta} pts | Rondas: {datos_t['rondas']}{mod_txt}")

    col_top_1, col_top_2, col_top_3 = st.columns(3)
    with col_top_1:
        if st.button("RANKING", use_container_width=True, key="btn_r1_ranking"):
            st.session_state.vista = "ranking"
            st.rerun()
    with col_top_2:
        st.button("AMONESTACIONES", use_container_width=True, key="btn_r1_amonestaciones")
    with col_top_3:
        if st.button("⬅ Volver al Inicio", use_container_width=True, key="btn_r1_inicio"):
            st.session_state.vista = "puerta"
            st.rerun()

    st.markdown("### Mesas de Juego - Ronda 1")
    for m_key, m_data in mesas.items():
        num_mesa = m_key.split("_")[1]
        p_a = m_data["pareja_A"]
        p_b = m_data["pareja_B"]

        with st.container(border=True):
            st.markdown(
                f"**Mesa {num_mesa}:** {p_a[0]} y {p_a[1]}  vs  {p_b[0]} y {p_b[1]}"
            )
            col_a, col_b = st.columns(2)
            with col_a:
                pts_a = st.number_input(
                    f"Puntos Pareja A (Mesa {num_mesa})",
                    min_value=0,
                    max_value=meta,
                    value=int(m_data.get("pts_A", 0)),
                    key=f"r1_pts_A_{t_actual}_{m_key}",
                )
            with col_b:
                pts_b = st.number_input(
                    f"Puntos Pareja B (Mesa {num_mesa})",
                    min_value=0,
                    max_value=meta,
                    value=int(m_data.get("pts_B", 0)),
                    key=f"r1_pts_B_{t_actual}_{m_key}",
                )

            if m_data.get("pts_A") != pts_a or m_data.get("pts_B") != pts_b:
                m_data["pts_A"] = pts_a
                m_data["pts_B"] = pts_b
                guardar_base_torneos(st.session_state.torneos)

    if byes:
        st.markdown("### Descansos (Bye)")
        for jb in byes:
            st.info(f"Jugador libre (Bye): {jb}")

    st.markdown("---")
    col_bot_1, col_bot_2 = st.columns(2)
    with col_bot_1:
        st.button("VOLVER ATRÁS", use_container_width=True, key="btn_r1_volver_atras")
    with col_bot_2:
        st.button("SIGUIENTE RONDA", type="primary", use_container_width=True, key="btn_r1_siguiente_ronda")


# -----------------------------------------------------------------------------
# 8B. TABLA DE POSICIONES (RANKING)
# -----------------------------------------------------------------------------
elif st.session_state.vista == "ranking":
    t_actual = st.session_state.torneo_actual
    datos_t = st.session_state.torneos[t_actual]
    meta = datos_t["meta"]
    ronda_actual = int(datos_t.get("ronda_actual", 1))
    mod_txt = f" | {datos_t['modalidad']}" if datos_t.get("modalidad") else ""

    st.title(f"{t_actual} — Ranking (Ronda {ronda_actual})")
    st.caption(f"Meta: {meta} pts | Rondas: {datos_t['rondas']}{mod_txt}")

    if st.button("⬅ Volver a la Ronda", type="primary"):
        st.session_state.vista = "ronda_1"
        st.rerun()

    ranking = calcular_ranking(datos_t)
    tabla_mostrar = [
        {
            "Pos.": f"P{fila['pos']}",
            "Atleta": fila["atleta"],
            "JG": fila["jg"],
            "JP": fila["jp"],
            "AVE": fila["ave"],
            "P+": fila["p_favor"],
            "P-": fila["p_contra"],
            "DIF": fila["dif"],
        }
        for fila in ranking
    ]

    st.dataframe(tabla_mostrar, use_container_width=True, hide_index=True)


# -----------------------------------------------------------------------------
# 9. BASE DE DATOS DE TORNEOS GUARDADOS
# -----------------------------------------------------------------------------
elif st.session_state.vista == "lista_torneos":
    st.title("Torneos Guardados")
    if st.button("⬅ Volver al Inicio"):
        st.session_state.torneo_a_eliminar = None
        st.session_state.vista = "puerta"
        st.rerun()

    if not st.session_state.torneos:
        st.info("Aún no hay torneos registrados en la base de datos.")
    else:
        for nombre, info in list(st.session_state.torneos.items()):
            col_abrir, col_borrar = st.columns([4, 1])
            mod_label = f" [{info['modalidad']}]" if info.get("modalidad") else ""
            etiqueta = (
                f"📂 {nombre}{mod_label} — Meta: {info['meta']} pts | Rondas: {info['rondas']} | "
                f"Atletas: {len(info.get('atletas', []))}"
            )
            with col_abrir:
                if st.button(etiqueta, key=f"abrir_{nombre}", use_container_width=True):
                    st.session_state.torneo_actual = nombre
                    if "1" in info.get("resultados_rondas", {}):
                        st.session_state.vista = "ronda_1"
                    else:
                        st.session_state.vista = "inscribir_atletas"
                    st.rerun()
            with col_borrar:
                if st.button(
                    "🗑️ Eliminar",
                    key=f"req_del_{nombre}",
                    use_container_width=True,
                ):
                    st.session_state.torneo_a_eliminar = nombre
                    st.rerun()

        if st.session_state.torneo_a_eliminar:
            t_del = st.session_state.torneo_a_eliminar
            st.markdown("---")
            st.warning("Está a punto de eliminar permanentemente este torneo.")
            clave_confirm = st.text_input(
                "Clave de autorización:", type="password", key="clave_borrar_torneo"
            )
            c_conf, c_canc = st.columns(2)
            with c_conf:
                if st.button(
                    "Confirmar Eliminación",
                    type="primary",
                    use_container_width=True,
                ):
                    if clave_confirm == CLAVE_ACCESO:
                        del st.session_state.torneos[t_del]
                        guardar_base_torneos(st.session_state.torneos)
                        if st.session_state.torneo_actual == t_del:
                            st.session_state.torneo_actual = None
                        st.session_state.torneo_a_eliminar = None
                        st.success("Torneo eliminado.")
                        st.rerun()
                    else:
                        st.error("Clave incorrecta.")
            with c_canc:
                if st.button("Cancelar", use_container_width=True):
                    st.session_state.torneo_a_eliminar = None
                    st.rerun()
