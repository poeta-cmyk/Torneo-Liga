import streamlit as st

st.set_page_config(page_title="Sistema creado por Franz Lameda", layout="centered")

CLAVE_CORRECTA = "POETA1479"

if "autenticado" not in st.session_state:
    st.session_state.autenticado = False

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

st.title("Programa")
st.write("Acceso concedido.")
