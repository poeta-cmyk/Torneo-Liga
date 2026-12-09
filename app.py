elif st.session_state.vista == "config_relampago":
    st.title("Configurar Torneo Relámpago")
    if st.button("← Volver a Modalidad"):
        st.session_state.vista = "modalidad"
        st.rerun()

    nombre_torneo = st.text_input("Nombre del torneo", value="Torneo Relámpago")
    c1, c2 = st.columns(2)
    with c1:
        rondas_totales = st.selectbox("Número de rondas", options=[5, 6, 7, 8, 9], index=0)
    with c2:
        meta = st.selectbox("Meta del encuentro", options=[100, 200], index=0)

    st.subheader("Nombres de los integrantes (uno por línea o separados por coma)")
    texto_atletas = st.text_area(
        "Integrantes",
        height=180,
        placeholder="Escriba los nombres de los integrantes...",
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
            st.error("Ingrese al menos 4 integrantes para iniciar el torneo.")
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
            ronda_1 = generar_ronda(nuevo_torneo, num_ronda=1, es_ronda_1=True)
            nuevo_torneo["rondas"].append(ronda_1)

            st.session_state.torneos.append(nuevo_torneo)
            st.session_state.torneo_activo_id = nuevo_torneo["id"]
            persistir_ahora()
            st.session_state.vista = "gestion"
            st.rerun()
