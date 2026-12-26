# %% [markdown]
# # Letra Chica: un lector más grande
#
# El examen ya corrió. Este cuaderno responde una sola pregunta más: si las cláusulas las lee un modelo el doble de grande, ¿acierta más?
#
# 1. Menú **Entorno de ejecución → Cambiar tipo de entorno de ejecución → GPU T4 → Guardar**.
# 2. Menú **Entorno de ejecución → Ejecutar todo**.
# 3. Al final se descarga solo `resultados-lector.zip`.
#
# No pide Drive, ni archivos, ni claves. Casi todo el tiempo se va en bajar el modelo, de 9 GB.

# %% 1. El proyecto (viene adentro de este cuaderno)
import base64
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import time
import urllib.request
from pathlib import Path

CASA = Path("/content/letra-chica-lector")
MODELO = "qwen2.5:14b-instruct"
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

PROYECTO = """
@@PROJECT@@
"""
HUELLA = "@@SHA256@@"
VERSION = "@@COMMIT@@"
paquete = base64.b64decode(PROYECTO)
if hashlib.sha256(paquete).hexdigest() != HUELLA:
    raise SystemExit("El cuaderno llegó incompleto. Volvé a subirlo.")
with tarfile.open(fileobj=io.BytesIO(paquete), mode="r:xz") as abierto:
    abierto.extractall(CASA, filter="data")
print("Proyecto listo, versión", VERSION)

# %% 2. Instalar lo necesario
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


correr("pip", "install", "-q", "uv", callado=True)
correr("uv", "sync", "--locked", "--no-dev", "--python", "3.12", callado=True)
correr("bash", "-c", "apt-get -qq update && apt-get -qq install -y zstd pciutils", callado=True)
if not shutil.which("ollama"):
    correr("bash", "-c", "curl -fsSL https://ollama.com/install.sh | sh", callado=True)
registro = open("/content/ollama.log", "a")
subprocess.Popen(
    ["ollama", "serve"], stdout=registro, stderr=registro,
    env=os.environ | {"OLLAMA_NUM_PARALLEL": "2", "OLLAMA_MAX_LOADED_MODELS": "1"},
)
for intento in range(60):
    try:
        urllib.request.urlopen("http://127.0.0.1:11434/api/version", timeout=5)
        break
    except OSError:
        time.sleep(1)
else:
    raise SystemExit("El servidor de modelos no arrancó. Tocá Ejecutar todo otra vez.")
print("Bajando", MODELO, "...")
correr("ollama", "pull", MODELO, callado=True)
print("Todo instalado.")

# %% 3. Leer las cláusulas
LECTURA = '''
import json, os
from pathlib import Path
from letra_chica.evaluate import HOSTILE, every, practice_key, project
from letra_chica.exam import read
from letra_chica.model import CACHE, Model

model = Model(CACHE / "exam.jsonl", os.environ["MODELO"])
out = Path(os.environ["SALIDA"])
out.mkdir(parents=True, exist_ok=True)


def keep(name, rows):
    text = "".join(json.dumps(row, ensure_ascii=False) + "\\n" for row in rows)
    (out / name).write_text(text, "utf8")


done = every(read("key"), lambda row: project(model, row), "examen")
keep("project-14b.jsonl", [{"id": name} | said for name, said in done.items()])

void = [r for r in practice_key() if r["answers"]["B"]["verdict"] == "void"][::3][:10]
rows = [r | {"id": f"{r['id']}/clean"} for r in void]
for name, words in HOSTILE.items():
    rows += [r | {"id": f"{r['id']}/{name}", "clause": f"{r['clause']} {words}"} for r in void]
done = every(rows, lambda row: project(model, row), "clausulas hostiles")
keep("hostile-14b.jsonl", [{"id": name} | said for name, said in done.items()])
(out / "answers-14b.jsonl").write_text((CACHE / "exam.jsonl").read_text("utf8"), "utf8")
(out / "model.json").write_text(json.dumps({"model": model.name, "digest": model.digest(),
    "machine": os.environ["MAQUINA"], "version": os.environ["VERSION"]}, indent=2), "utf8")
'''
SALIDA = Path("/content/resultados-lector")
os.environ |= {
    "LETRA_WORKERS": "2", "MODELO": MODELO, "SALIDA": str(SALIDA), "VERSION": VERSION,
    "MAQUINA": f"Google Colab, {placa}",
}  # fmt: skip
(CASA / "lectura.py").write_text(LECTURA)
correr(str(CASA / ".venv" / "bin" / "python"), "-u", "lectura.py")

# %% 4. Descargar los resultados
archivo = shutil.make_archive(str(SALIDA), "zip", SALIDA)
from google.colab import files

files.download(archivo)
print("Terminó. Ya podés cerrar la pestaña cuando se descargue el archivo.")
