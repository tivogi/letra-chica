# %% [markdown]
# # Letra Chica: el examen
#
# Este cuaderno corre el examen del proyecto en una placa de video de Google, no en tu computadora.
#
# 1. Menú **Entorno de ejecución → Cambiar tipo de entorno de ejecución → GPU T4 → Guardar**.
# 2. Menú **Entorno de ejecución → Ejecutar todo**.
# 3. Cuando pida permiso para Google Drive, aceptalo. Guarda el avance en la carpeta `letra-chica`: si se corta, volvés a tocar **Ejecutar todo** y sigue desde donde estaba.
# 4. Dejá la pestaña abierta. Cada etapa dice cuánto le falta.
# 5. Al final se descarga solo `resultados-letra-chica.zip`.
#
# No hay que subir otro archivo ni pegar ninguna clave.

# %% 1. Placa de video y Google Drive
GUARDAR_EN_DRIVE = True  # @param {type:"boolean"}

import base64
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import threading
import time
import urllib.request
from pathlib import Path

CASA = Path(os.environ.get("LETRA_CASA", "/content/letra-chica"))
DE_PRUEBA = "OLLAMA_URL" in os.environ  # solo para ensayar este cuaderno sin placa

if not DE_PRUEBA:
    placa = shutil.which("nvidia-smi") and subprocess.run(
        ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
        capture_output=True, text=True,
    ).stdout.strip()
    if not placa:
        raise SystemExit(
            "No hay placa de video. Menú Entorno de ejecución → Cambiar tipo de entorno de "
            "ejecución → GPU T4 → Guardar, y después Ejecutar todo."
        )
    print("Placa:", placa)
    os.environ["LETRA_MACHINE"] = f"Google Colab, {placa}"

DRIVE = None
if GUARDAR_EN_DRIVE:
    try:
        from google.colab import drive

        drive.mount("/content/drive")
        DRIVE = Path("/content/drive/MyDrive/letra-chica")
        DRIVE.mkdir(parents=True, exist_ok=True)
        print("El avance se guarda en tu Drive, carpeta letra-chica.")
    except Exception as motivo:
        print("Sigo sin Drive:", motivo)
        print("Si se corta, habrá que empezar de nuevo.")

# %% 2. El proyecto (viene adentro de este cuaderno)
PROYECTO = """
@@PROJECT@@
"""
HUELLA = "@@SHA256@@"
VERSION = "@@COMMIT@@"

paquete = base64.b64decode(PROYECTO)
if hashlib.sha256(paquete).hexdigest() != HUELLA:
    raise SystemExit("El cuaderno llegó incompleto. Volvé a subirlo.")
with tarfile.open(fileobj=io.BytesIO(paquete), mode="r:xz") as paquete_abierto:
    paquete_abierto.extractall(CASA, filter="data")

GUARDADO = ["data/cache", "exam/results", "exam/choices.json", "trials"]


def copiar(desde: Path, hasta: Path) -> None:
    for nombre in GUARDADO:
        origen = desde / nombre
        archivos = [origen] if origen.is_file() else sorted(origen.rglob("*"))
        for archivo in archivos:
            if archivo.is_file() and archivo.name != "contracts.json":
                destino = hasta / archivo.relative_to(desde)
                if destino.exists() and destino.stat().st_size == archivo.stat().st_size:
                    continue
                destino.parent.mkdir(parents=True, exist_ok=True)
                a_medias = destino.with_name(destino.name + ".tmp")
                shutil.copyfile(archivo, a_medias)
                a_medias.replace(destino)


# El avance de otra versión del examen no se mezcla con esta.
AVANCE = DRIVE / f"avance-{VERSION}" if DRIVE else None
if AVANCE and AVANCE.exists():
    copiar(AVANCE, CASA)
    print("Encontré un avance anterior y sigo desde ahí.")


def guardar_cada_minuto() -> None:
    while True:
        time.sleep(60)
        try:
            copiar(CASA, AVANCE)
        except Exception as motivo:
            print("No pude guardar en Drive, reintento en un minuto:", motivo)


if AVANCE:
    threading.Thread(target=guardar_cada_minuto, daemon=True).start()
print("Proyecto listo, versión", VERSION)

# %% 3. Instalar lo necesario (unos minutos)
def correr(*orden: str, callado: bool = False) -> None:
    """Muestra lo que pasa y se detiene si algo falla."""
    proceso = subprocess.Popen(
        orden, cwd=CASA, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1
    )
    ultimas = []
    for linea in proceso.stdout:
        ultimas = [*ultimas[-30:], linea]
        if not callado:
            print(linea, end="", flush=True)
    if proceso.wait():
        print("".join(ultimas) if callado else "")
        raise SystemExit(f"Falló: {' '.join(orden)[:200]}")


def servidor(camino: str, **datos):
    pedido = urllib.request.Request(
        f"{SERVIDOR}{camino}", json.dumps(datos).encode() if datos else None,
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(pedido, timeout=900) as respuesta:
        return json.load(respuesta)


correr("pip", "install", "-q", "uv", callado=True)
correr("uv", "sync", "--locked", "--no-dev", "--python", "3.12", callado=True)

SERVIDOR = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
os.environ["LETRA_WORKERS"] = "3"
MODELOS = {"qwen2.5:7b-instruct": "@@DIGEST@@", "bge-m3": "", "qwen2.5:14b-instruct": ""}
if not DE_PRUEBA:
    correr("bash", "-c", "apt-get -qq update && apt-get -qq install -y zstd pciutils", callado=True)
    if not shutil.which("ollama"):
        correr("bash", "-c", "curl -fsSL https://ollama.com/install.sh | sh", callado=True)
    registro = open("/content/ollama.log", "a")
    subprocess.Popen(
        ["ollama", "serve"], stdout=registro, stderr=registro,
        env=os.environ | {"OLLAMA_NUM_PARALLEL": "3", "OLLAMA_MAX_LOADED_MODELS": "1"},
    )
for intento in range(60):
    try:
        servidor("/api/version")
        break
    except OSError:
        time.sleep(1)
else:
    raise SystemExit("El servidor de modelos no arrancó. Tocá Ejecutar todo otra vez.")
if not DE_PRUEBA:
    for modelo in MODELOS:
        print("Bajando", modelo, "...")
        correr("ollama", "pull", modelo, callado=True)
    huellas = {m["name"]: m["digest"] for m in servidor("/api/tags")["models"]}
    mismo = huellas["qwen2.5:7b-instruct"].startswith(MODELOS["qwen2.5:7b-instruct"])
    print("Es el mismo modelo con el que se armó el proyecto." if mismo else
          "Ojo: el modelo cambió desde que se armó el proyecto. Queda anotado en los resultados.")
print("Todo instalado.")

# %% 4. El examen
def etapa(titulo: str, *orden: str) -> None:
    print(f"\n=== {titulo} ===", flush=True)
    empezo = time.time()
    correr(str(PYTHON), "-u", "-m", "letra_chica.evaluate", *orden)
    if AVANCE:
        copiar(CASA, AVANCE)
    print(f"Listo en {(time.time() - empezo) / 60:.0f} min.")


def en_la_placa(modelo: str) -> None:
    """Si el modelo no entra entero en la placa, tarda muchas veces más: conviene saberlo ya."""
    if DE_PRUEBA:
        return
    servidor("/api/chat", model=modelo, messages=[{"role": "user", "content": "Hola"}],
             stream=False, options={"num_ctx": 6144, "num_predict": 1})
    cargado = servidor("/api/ps")["models"][0]
    parte = cargado["size_vram"] / cargado["size"]
    print(f"{modelo}: {parte:.0%} en la placa." + ("" if parte > 0.99 else " Va a ir más lento."))


PYTHON = CASA / ".venv" / "bin" / "python"
GRANDE = ("--model", "qwen2.5:14b-instruct")

en_la_placa("qwen2.5:7b-instruct")
if not (CASA / "exam" / "choices.json").exists():
    etapa("1 de 6. Elegir cómo buscar y cómo preguntar, con cláusulas de práctica", "choose")
etapa("2 de 6. El examen", "exam")
etapa("3 de 6. Cláusulas que intentan dar órdenes", "hostile")
etapa("4 de 6. Los contratos de la página", "trials")
en_la_placa("qwen2.5:14b-instruct")
etapa("5 de 6. El examen, con un modelo el doble de grande", "exam", *GRANDE)
etapa("6 de 6. Los contratos de la página, con el modelo grande", "trials", *GRANDE)

# %% 5. Descargar los resultados
SALIDA = CASA.parent / "resultados-letra-chica"
shutil.rmtree(SALIDA, ignore_errors=True)
copiar(CASA, SALIDA)
(SALIDA / "version.txt").write_text(VERSION + "\n")
archivo = shutil.make_archive(str(SALIDA), "zip", SALIDA)
if DRIVE:
    shutil.copy(archivo, DRIVE)
    print("También quedó en tu Drive: letra-chica/resultados-letra-chica.zip")
try:
    from google.colab import files

    files.download(archivo)
except ImportError:
    print("Archivo:", archivo)
print("Terminó. Ya podés cerrar la pestaña cuando se descargue el archivo.")
