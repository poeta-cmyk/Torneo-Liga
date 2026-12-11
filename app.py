import streamlit as st

st.set_page_config(page_title="Sistema creado por Franz Lameda", layout="centered")

CLAVE_CORRECTA = "POETA1479"

if "autenticado" not in st.session_state:
    st.session_state.autenticado = False

if "vista" not in st.session_state:
    st.session_state.vista = "inicio"

if "atletas" not in st.session_state:
    st.session_state.atletas = []

if "alerta_duplicado" not in st.session_state:
    st.session_state.alerta_duplicado = ""

def agregar_atleta():
    nombre = " ".join(st.session_state.nuevo_atleta.strip().split())
    st.session_state.nuevo_atleta = ""
    if not nombre:
        return
    ya_existe = any(
        " ".join(a.strip().split()).lower() == nombre.lower()
        for a in st.session_state.atletas
    )
    if ya_existe:
        st.session_state.alerta_duplicado = f"Ya existe: {nombre}"
    else:
        st.session_state.atletas.append(nombre)
        st.session_state.atletas.sort(key=lambda x: x.lower())
        st.session_state.alerta_duplicado = ""

if not st.session_state.autenticado:
    st.title("Sistema creado por Franz Lameda")
    clave_ingresada = st.text_input("Ingrese la clave de acceso", type="password")

    if st.button("Entrar"):
        if clave_ingresada == CLAVE_CORRECTA:
            st.session_state.autenticado = True
            st.rerun()
        else:
            st.error("Clave incorrecta.")
    st.stop()

st.title("Sistema creado por Franz Lameda")

if st.session_state.vista == "inicio":
    col1, col2 = st.columns(2)
    with col1:
        st.button("TORNEOS", use_container_width=True)
    with col2:
        if st.button("NUEVO TORNEO", use_container_width=True):
            st.session_state.vista = "nuevo_torneo"
            st.rerun()

elif st.session_state.vista == "nuevo_torneo":
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Torneo Relámpago", use_container_width=True):
            st.session_state.vista = "torneo_relampago"
            st.rerun()
    with col2:
        st.button("Torneo Liga", use_container_width=True)

elif st.session_state.vista == "torneo_relampago":
    nombre_torneo = st.text_input("NOMBRE DEL TORNEO:")
    meta_encuentro = st.selectbox("Meta del encuentro", [100, 200])
    numero_rondas = st.selectbox("Número de rondas", [5, 6, 7, 8, 9])

    st.subheader(f"Atletas: {len(st.session_state.atletas)}")
    st.text_input(
        "Nombre del atleta",
        key="nuevo_atleta",
        on_change=agregar_atleta,
        label_visibility="collapsed"
    )

    if st.session_state.alerta_duplicado:
        st.markdown(
            f"<p style='color: #d92d20; font-weight: 700; font-size: 16px; margin: 4px 0 8px 0;'>{st.session_state.alerta_duplicado}</p>",
            unsafe_allow_html=True
        )

    for i, atleta in enumerate(st.session_state.atletas, start=1):
        st.write(f"{i}. {atleta}")

    st.button("GENERAR PRIMERA RONDA", use_container_width=True)
