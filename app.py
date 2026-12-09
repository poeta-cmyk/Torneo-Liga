import base64
import json
import os
import urllib.error
import urllib.request
import streamlit as st

ARCHIVO_ESTADO = "torneos_estado.json"
CLAVE_ACCESO = "POETA1479"
CLAVE_ELIMINAR = "POETA1479"


def _sincronizar_github(contenido_texto: str) -> None:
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
