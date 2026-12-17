"""
Compila la Calculadora Accesible y genera el instalador de Windows y la versión portable.

    python compilar.py                   # todo: pruebas, ejecutable, autoprueba, instalador
    python compilar.py --sin-pruebas     # omite la suite de pytest
    python compilar.py --sin-instalador  # sin el instalador (Inno Setup)
    python compilar.py --sin-portable    # sin el ZIP de la versión portable
    python compilar.py --salida DIR      # carpeta del instalador (por defecto: Output)

Pasos (se detiene en el primer fallo):
  1. Ejecuta la suite de pruebas (pytest).
  2. Compila el ejecutable con cx_Freeze (setup.py) en build/CalculadoraAccesible.
  3. Ejecuta el .exe compilado con --autoprueba para comprobar que el empaquetado
     incluyó todo lo necesario (SymPy carga módulos de forma dinámica).
  4. Genera el instalador con Inno Setup, pasándole la versión de _version.py.
  5. Genera la versión portable: un ZIP con la misma carpeta y un portable.txt junto al
     ejecutable (nucleo/portable.py), que hace que guarde sus datos en «datos» a su lado
     y se actualice con el ZIP. El instalador no lleva portable.txt.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

from _version import __version__
from nucleo.portable import MARCA

# Contenido de portable.txt (solo su existencia importa; el texto es para quien lo abra)
TEXTO_PORTABLE = """Calculadora Accesible - version portable / portable version

Este archivo indica que la calculadora es portable: guarda sus opciones y su historial
en la carpeta "datos" de esta misma carpeta y se actualiza sola con el ZIP portable.
No lo borre.

This file marks the calculator as portable: it keeps its options and history in the
"datos" folder next to it and updates itself with the portable ZIP. Do not delete it.
"""

RAIZ = os.path.dirname(os.path.abspath(__file__))
CARPETA_BUILD = os.path.join(RAIZ, "build", "CalculadoraAccesible")
EXE = os.path.join(CARPETA_BUILD, "CalculadoraAccesible.exe")
RUTAS_ISCC = [
    r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    r"C:\Program Files\Inno Setup 6\ISCC.exe",
]


def paso(n: int, texto: str) -> None:
    print(f"\n=== {n}. {texto} ===", flush=True)


def ejecutar(cmd, **kwargs) -> None:
    resultado = subprocess.run(cmd, cwd=RAIZ, **kwargs)
    if resultado.returncode != 0:
        sys.exit(f"\nERROR: el comando terminó con código {resultado.returncode}: {' '.join(cmd)}")


def tamano_mb(carpeta: str) -> float:
    total = 0
    for base, _, archivos in os.walk(carpeta):
        total += sum(os.path.getsize(os.path.join(base, a)) for a in archivos)
    return total / 1024 / 1024


def buscar_iscc():
    return shutil.which("ISCC") or next((r for r in RUTAS_ISCC if os.path.exists(r)), None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sin-pruebas", action="store_true", help="no ejecutar pytest")
    parser.add_argument("--sin-instalador", action="store_true", help="no generar el instalador")
    parser.add_argument("--sin-portable", action="store_true", help="no generar el ZIP portable")
    parser.add_argument("--salida", default=os.path.join(RAIZ, "Output"), help="carpeta del instalador y del ZIP")
    args = parser.parse_args()

    print(f"Calculadora Accesible v{__version__}")

    if not args.sin_pruebas:
        paso(1, "Pruebas (pytest)")
        ejecutar([sys.executable, "-X", "utf8", "-m", "pytest", "tests", "-q"])

    paso(2, "Ejecutable (cx_Freeze)")
    if os.path.isdir(CARPETA_BUILD):
        shutil.rmtree(CARPETA_BUILD)  # evita restos de compilaciones anteriores
    ejecutar([sys.executable, "setup.py", "build_exe"], stdout=subprocess.DEVNULL)
    print(f"Ejecutable: {EXE} ({tamano_mb(CARPETA_BUILD):.0f} MB)")

    paso(3, "Autoprueba del ejecutable compilado")
    with tempfile.TemporaryDirectory() as tmp:
        informe = os.path.join(tmp, "autoprueba.txt")
        codigo = subprocess.run([EXE, "--autoprueba", informe], timeout=300).returncode
        if os.path.exists(informe):
            with open(informe, encoding="utf-8") as f:
                print(f.read().rstrip())
        if codigo != 0:
            sys.exit("\nERROR: el ejecutable compilado no pasó la autoprueba. "
                     "Probablemente falta un módulo: revise 'excludes' en setup.py.")

    salida = os.path.abspath(args.salida)
    if not args.sin_instalador:
        paso(4, "Instalador (Inno Setup)")
        iscc = buscar_iscc()
        if not iscc:
            sys.exit("ERROR: no se encontró ISCC.exe (Inno Setup 6). Instálelo o use --sin-instalador.")
        instalador = os.path.join(salida, f"setup-calculadora-accesible-v{__version__}.exe")
        if os.path.exists(instalador):
            print(f"Aviso: se reemplaza el instalador existente {instalador}")
        ejecutar([iscc, "/Q", f"/DMyAppVersion={__version__}", f"/O{salida}", "setup_script.iss"])
        print(f"Instalador: {instalador} ({os.path.getsize(instalador) / 1024 / 1024:.0f} MB)")

    if not args.sin_portable:
        paso(5, "Versión portable (ZIP)")
        zip_portable = crear_zip_portable(salida)
        print(f"Portable: {zip_portable} ({os.path.getsize(zip_portable) / 1024 / 1024:.0f} MB)")
    print("\nListo.")


def crear_zip_portable(salida: str, carpeta: str = CARPETA_BUILD) -> str:
    """
    calculadora-accesible-portable-vX.Y.Z.zip: la carpeta compilada dentro de una carpeta
    CalculadoraAccesible/, más portable.txt. Se escribe a un temporal y se renombra al
    final, para no dejar nunca un ZIP a medias con el nombre bueno.
    """
    os.makedirs(salida, exist_ok=True)
    destino = os.path.join(salida, f"calculadora-accesible-portable-v{__version__}.zip")
    raiz = os.path.basename(os.path.normpath(carpeta))
    temporal = destino + ".tmp"
    with zipfile.ZipFile(temporal, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as paquete:
        for base, carpetas, archivos in os.walk(carpeta):
            carpetas.sort()
            for nombre in sorted(archivos):
                ruta = os.path.join(base, nombre)
                relativa = os.path.relpath(ruta, carpeta).replace(os.sep, "/")
                if relativa.lower() == MARCA:
                    continue  # se escribe abajo
                paquete.write(ruta, f"{raiz}/{relativa}")
        paquete.writestr(f"{raiz}/{MARCA}", TEXTO_PORTABLE.replace("\n", "\r\n"))
    os.replace(temporal, destino)
    return destino


if __name__ == "__main__":
    main()
