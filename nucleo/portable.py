"""
Versión portable: dónde guarda sus datos y cómo se actualiza sola.

La versión portable es la misma compilación que la instalada, en un ZIP
(calculadora-accesible-portable-vX.Y.Z.zip, lo genera compilar.py) con un archivo
portable.txt junto al ejecutable. Ese archivo es lo que la distingue:

- Opciones e historial van en la carpeta «datos» junto al ejecutable, en lugar de
  %APPDATA%\\CalculadoraAccesible, para llevarla en una memoria USB con todo.
- La actualización automática no ejecuta el instalador: descarga el ZIP de la
  Release (actualizador.py comprueba tamaño y SHA-256), lo extrae aquí con
  validación de cada entrada y prepara un script (.bat) que, cuando la calculadora
  se cierra, hace una copia de seguridad, copia la versión nueva encima (sin tocar
  «datos»), la abre y, si no confirma que arrancó bien, vuelve a la anterior.

Este módulo no usa wx: la interfaz está en main.py y aquí todo se puede probar.
"""
import os
import re
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Optional

from nucleo.i18n import tr

EJECUTABLE = "CalculadoraAccesible.exe"
MARCA = "portable.txt"
CARPETA_DATOS = "datos"
# Argumento con el que el script abre la versión nueva: al verlo, la calculadora
# escribe el marcador de salud (confirmar_arranque) unos segundos después de abrirse
ARGUMENTO_TRAS_ACTUALIZAR = "--tras-actualizar"
ESPERA_CIERRE = 90      # segundos que el script espera a que la calculadora se cierre
ESPERA_SALUD = 90       # segundos que espera el marcador de salud de la versión nueva
MAX_MIEMBROS = 20_000
MAX_EXPANDIDO = 2 * 1024 ** 3
_NOMBRES_RESERVADOS = {"con", "prn", "aux", "nul",
                       *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


class ErrorPortable(Exception):
    """No se pudo preparar la actualización de la versión portable."""


# ---------------- Dónde está y dónde guarda los datos ----------------

def carpeta_programa() -> Path:
    """Carpeta del ejecutable (o del código fuente, al ejecutar main.py)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def es_portable(carpeta: Optional[Path] = None) -> bool:
    """True en la versión portable compilada: el ejecutable tiene portable.txt al lado."""
    if carpeta is None:
        if not getattr(sys, "frozen", False):
            return False
        carpeta = carpeta_programa()
    return (Path(carpeta) / MARCA).is_file()


def carpeta_datos() -> Path:
    """Carpeta de config.json e historial.json."""
    if es_portable():
        return carpeta_programa() / CARPETA_DATOS
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return Path(base) / "CalculadoraAccesible"


def carpeta_trabajo(app: Optional[Path] = None) -> Path:
    """Donde se extrae la versión nueva y vive el script: dentro de «datos», que el script no toca."""
    return Path(app or carpeta_programa()) / CARPETA_DATOS / "actualizacion"


# ---------------- Extracción segura del ZIP ----------------

def _partes_seguras(nombre: str) -> list:
    """Partes de una ruta del ZIP, o ErrorPortable si es peligrosa."""
    if "\x00" in nombre:
        raise ErrorPortable(tr("El paquete contiene un nombre de archivo no válido."))
    normal = nombre.replace("\\", "/")
    if normal.startswith("/") or ":" in normal:
        raise ErrorPortable(tr("El paquete contiene una ruta no permitida ({nombre}).", nombre=nombre))
    partes = [p for p in normal.split("/") if p not in ("", ".")]
    for parte in partes:
        if parte == ".." or parte != parte.rstrip(" .") or parte.split(".")[0].lower() in _NOMBRES_RESERVADOS:
            raise ErrorPortable(tr("El paquete contiene una ruta no permitida ({nombre}).", nombre=nombre))
    return partes


def extraer_seguro(ruta_zip, destino) -> Path:
    """
    Extrae el ZIP portable en destino. Valida TODAS las entradas antes de escribir
    ninguna (rutas absolutas, «..», unidades, nombres reservados, enlaces, cifrado,
    duplicados, tamaño): una sola entrada peligrosa rechaza el paquete entero. Quita
    la carpeta raíz común que pone compilar.py y descarta lo que traiga para «datos»
    (los datos del usuario nunca se sustituyen). Exige el ejecutable y portable.txt.
    """
    destino = Path(destino)
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    raiz = destino.resolve()
    try:
        with zipfile.ZipFile(ruta_zip) as paquete:
            infos = paquete.infolist()
            if len(infos) > MAX_MIEMBROS:
                raise ErrorPortable(tr("El paquete contiene demasiados archivos."))
            entradas, vistos, declarado = [], set(), 0
            for info in infos:
                partes = _partes_seguras(info.filename)
                if stat.S_ISLNK(info.external_attr >> 16) or info.flag_bits & 0x1:
                    raise ErrorPortable(tr("El paquete contiene una ruta no permitida ({nombre}).",
                                           nombre=info.filename))
                if info.is_dir() or not partes:
                    continue
                clave = "/".join(partes).lower()
                if clave in vistos:
                    raise ErrorPortable(tr("El paquete repite el archivo {nombre}.", nombre=info.filename))
                vistos.add(clave)
                declarado += info.file_size
                entradas.append((info, partes))
            if declarado > MAX_EXPANDIDO:
                raise ErrorPortable(tr("El paquete ocupa demasiado al descomprimirse."))
            prefijo = 1 if (len({p[0].lower() for _, p in entradas}) == 1
                            and all(len(p) > 1 for _, p in entradas)) else 0
            escrito = 0
            for info, partes in entradas:
                relativas = partes[prefijo:]
                if relativas[0].lower() == CARPETA_DATOS:
                    continue
                archivo = destino.joinpath(*relativas)
                if not archivo.resolve().is_relative_to(raiz):
                    raise ErrorPortable(tr("El paquete contiene una ruta no permitida ({nombre}).",
                                           nombre=info.filename))
                archivo.parent.mkdir(parents=True, exist_ok=True)
                with paquete.open(info) as origen, open(archivo, "wb") as salida:
                    for bloque in iter(lambda: origen.read(1024 * 1024), b""):
                        escrito += len(bloque)
                        if escrito > MAX_EXPANDIDO:
                            raise ErrorPortable(tr("El paquete ocupa demasiado al descomprimirse."))
                        salida.write(bloque)
    except zipfile.BadZipFile as e:
        shutil.rmtree(destino, ignore_errors=True)
        raise ErrorPortable(tr("El paquete descargado está dañado.")) from e
    except BaseException:
        shutil.rmtree(destino, ignore_errors=True)
        raise
    if not (destino / EJECUTABLE).is_file() or not (destino / MARCA).is_file():
        shutil.rmtree(destino, ignore_errors=True)
        raise ErrorPortable(tr("El paquete no es una versión portable de la calculadora."))
    return destino


# ---------------- Script de sustitución ----------------
# Reglas que lo hacen robusto:
# - Todo el flujo con goto: dentro de bloques ( ) las %variables% se expanden al leer
#   el bloque entero y darían valores viejos.
# - Esperas con «ping -n 2 127.0.0.1» (≈1 s): «timeout» falla sin consola.
# - find/findstr/robocopy/tasklist con la ruta de System32: Git trae otro «find».
# - robocopy devuelve 0-7 si fue bien y 8 o más si falló; la copia nueva NUNCA usa /MIR.
# - «datos» se salta por nombre SOLO en el primer nivel de la carpeta del programa.
# - Mensajes del registro sin tildes ni rutas (un & en una ruta partiría el echo).
# - Nunca mata la calculadora del usuario: si no se cierra, cancela sin tocar nada.
# - La orden que vuelve a abrir la calculadora va escrita en la línea de start, no en
#   una variable: en set "VAR="a" "b"" las comillas interiores dejan fuera un & de la
#   ruta y cmd cortaría la orden.
_PLANTILLA_BAT = r"""@echo off
chcp 65001 >nul
setlocal EnableExtensions DisableDelayedExpansion
rem Script de sustitucion generado por nucleo/portable.py. No lo edite.
set "APP={app}"
set "TRABAJO={trabajo}"
set "NUEVA=%TRABAJO%\nueva"
set "RESPALDO=%TRABAJO%\version_anterior"
set "MARCADOR=%TRABAJO%\salud.txt"
set "RESULTADO=%TRABAJO%\resultado.txt"
set "ARCHIVO_PID=%TRABAJO%\pid_nueva.txt"
set "REGISTRO=%TRABAJO%\actualizacion.log"
set "EJECUTABLE={ejecutable}"
set "DATOS={datos}"
set "VERSION_NUEVA={version_nueva}"
set "VERSION_ACTUAL={version_actual}"
set "PID_APP={pid}"
set "ESPERA_CIERRE={espera_cierre}"
set "ESPERA_SALUD={espera_salud}"
set "SISTEMA=%SystemRoot%\System32"
set "ROBO=/R:3 /W:1 /NP /NFL /NDL /NJH /NJS"
set "MOTIVO=desconocido"

call :anotar "Inicio: de %VERSION_ACTUAL% a %VERSION_NUEVA%"
if not exist "%APP%\%EJECUTABLE%" goto instalacion_no_valida
if not exist "%NUEVA%\%EJECUTABLE%" goto instalacion_no_valida

rem 1. Esperar a que la calculadora se cierre (sin matarla nunca).
set /a INTENTOS=0
:esperar_cierre
"%SISTEMA%\tasklist.exe" /FI "PID eq %PID_APP%" /NH 2>nul | "%SISTEMA%\find.exe" " %PID_APP% " >nul
if errorlevel 1 goto cerrada
set /a INTENTOS+=1
if %INTENTOS% geq %ESPERA_CIERRE% goto no_se_cierra
ping -n 2 127.0.0.1 >nul
goto esperar_cierre

:cerrada
rem El proceso de calculo (otra copia del .exe) tarda un instante en terminar
ping -n 3 127.0.0.1 >nul
call :anotar "Calculadora cerrada"
rem 2. Copia de seguridad de la version actual, sin datos.
if exist "%RESPALDO%" rmdir /s /q "%RESPALDO%"
if exist "%RESPALDO%" goto fallo_respaldo
"%SISTEMA%\robocopy.exe" "%APP%" "%RESPALDO%" %ROBO% >nul
if errorlevel 8 goto fallo_respaldo
for /f "delims=" %%D in ('dir /b /a:d "%APP%" 2^>nul') do if /I not "%%D"=="%DATOS%" (
	"%SISTEMA%\robocopy.exe" "%APP%\%%D" "%RESPALDO%\%%D" /E %ROBO% >nul
	if errorlevel 8 goto fallo_respaldo
)
if not exist "%RESPALDO%\%EJECUTABLE%" goto fallo_respaldo
call :anotar "Copia de seguridad hecha"

rem 3. Copiar la version nueva encima (sin borrar nada).
del /f /q "%MARCADOR%" "%ARCHIVO_PID%" >nul 2>&1
"%SISTEMA%\robocopy.exe" "%NUEVA%" "%APP%" /E /IS /IT %ROBO% >nul
if errorlevel 8 goto fallo_copia
call :anotar "Version nueva copiada; se abre con {argumento}"

rem 4. Abrir la version nueva guardando su PID (start no lo da; PowerShell si).
{linea_lanzar}
set "NUEVO_PID="
if exist "%ARCHIVO_PID%" set /p NUEVO_PID=<"%ARCHIVO_PID%"
echo(%NUEVO_PID%| "%SISTEMA%\findstr.exe" /r /x "[0-9][0-9]*" >nul || set "NUEVO_PID="
if not defined NUEVO_PID goto sin_pid
call :anotar "Version nueva en marcha con PID %NUEVO_PID%"

rem 5. Esperar el marcador de salud.
set /a SEGUNDOS=0
:esperar_salud
if exist "%MARCADOR%" goto comprobar_marcador
"%SISTEMA%\tasklist.exe" /FI "PID eq %NUEVO_PID%" /NH 2>nul | "%SISTEMA%\find.exe" " %NUEVO_PID% " >nul
if errorlevel 1 goto nueva_cerrada
set /a SEGUNDOS+=1
if %SEGUNDOS% geq %ESPERA_SALUD% goto sin_salud
ping -n 2 127.0.0.1 >nul
goto esperar_salud

:comprobar_marcador
ping -n 2 127.0.0.1 >nul
"%SISTEMA%\findstr.exe" /l /c:"ok %VERSION_NUEVA%" "%MARCADOR%" >nul && goto sana
set "MOTIVO=marcador_incorrecto"
goto matar_y_volver

:nueva_cerrada
ping -n 2 127.0.0.1 >nul
if exist "%MARCADOR%" goto comprobar_marcador
set "MOTIVO=se_cerro_sin_confirmar"
goto volver_atras

:sin_salud
set "MOTIVO=sin_marcador_de_salud"
:matar_y_volver
"%SISTEMA%\taskkill.exe" /F /T /PID %NUEVO_PID% >nul 2>&1
ping -n 3 127.0.0.1 >nul
goto volver_atras

:sin_pid
set "MOTIVO=no_se_pudo_lanzar"
goto volver_atras

:fallo_copia
set "MOTIVO=fallo_copia"
goto volver_atras

rem 6. Vuelta atras: se borra el programa (NUNCA datos) y se restaura la copia.
:volver_atras
call :anotar "Vuelta atras (%MOTIVO%): se restaura %VERSION_ACTUAL%"
if not exist "%RESPALDO%\%EJECUTABLE%" goto fallo_restaurar
for /f "delims=" %%F in ('dir /b /a:-d "%APP%" 2^>nul') do del /f /q /a "%APP%\%%F" >nul 2>&1
for /f "delims=" %%D in ('dir /b /a:d "%APP%" 2^>nul') do if /I not "%%D"=="%DATOS%" rmdir /s /q "%APP%\%%D"
"%SISTEMA%\robocopy.exe" "%RESPALDO%" "%APP%" /E /IS /IT %ROBO% >nul
if errorlevel 8 goto fallo_restaurar
call :anotar "Version %VERSION_ACTUAL% restaurada; se vuelve a abrir"
call :limpiar
call :resultado revertida
start "" /D "%APP%" {comando}
goto fin

:fallo_restaurar
call :anotar "ERROR GRAVE: no se pudo restaurar; la copia sigue en datos\actualizacion\version_anterior"
call :resultado rota
goto fin

:fallo_respaldo
set "MOTIVO=fallo_copia_de_seguridad"
call :anotar "ERROR: fallo la copia de seguridad; el programa NO se ha tocado"
call :limpiar
call :resultado no_aplicada
start "" /D "%APP%" {comando}
goto fin

:no_se_cierra
set "MOTIVO=la_aplicacion_no_se_cerro"
call :anotar "La calculadora no se cerro a tiempo; se cancela sin tocar nada"
call :limpiar
call :resultado no_aplicada
goto fin

:instalacion_no_valida
set "MOTIVO=instalacion_no_valida"
call :anotar "ERROR: falta el ejecutable en el programa o en la version nueva; no se toca nada"
call :resultado no_aplicada
goto fin

:sana
call :anotar "Arranque confirmado: actualizacion a %VERSION_NUEVA% completada"
set "MOTIVO=ninguno"
rmdir /s /q "%RESPALDO%" >nul 2>&1
call :limpiar
call :resultado correcta
goto fin

:fin
call :anotar "Fin del script"
endlocal
(goto) 2>nul & del /f /q "%~f0"

:anotar
>>"%REGISTRO%" echo [%date% %time%] %~1
exit /b 0

:limpiar
rmdir /s /q "%NUEVA%" >nul 2>&1
del /f /q "%ARCHIVO_PID%" "%MARCADOR%" >nul 2>&1
exit /b 0

:resultado
>"%RESULTADO%" echo estado=%~1
>>"%RESULTADO%" echo motivo=%MOTIVO%
>>"%RESULTADO%" echo version=%VERSION_NUEVA%
>>"%RESULTADO%" echo anterior=%VERSION_ACTUAL%
exit /b 0
"""


def _bat(texto) -> str:
    """Escapa % para un .bat (%% es un % literal)."""
    return str(texto).replace("%", "%%")


def _ps(texto) -> str:
    """Cadena de PowerShell entre comillas simples (la comilla se duplica)."""
    return "'" + str(texto).replace("'", "''") + "'"


def _linea_lanzar(app: Path, comando: list, archivo_pid: Path) -> str:
    """
    Abre la versión nueva con PowerShell (Start-Process -PassThru da su PID) y lo guarda.
    Las comillas dobles de los argumentos se construyen con [char]34 para no romper las
    de la línea de cmd.
    """
    programa, *argumentos = comando
    piezas = [f"[char]34 + {_ps(a)} + [char]34" for a in argumentos] + [_ps(ARGUMENTO_TRAS_ACTUALIZAR)]
    lista = " + ' ' + ".join(piezas)
    guion = ("$ErrorActionPreference = 'Stop'; "
             f"$p = Start-Process -FilePath {_ps(programa)} -ArgumentList ({lista}) "
             f"-WorkingDirectory {_ps(app)} -PassThru; "
             f"[IO.File]::WriteAllText({_ps(archivo_pid)}, [string]$p.Id)")
    return ('"%SISTEMA%\\WindowsPowerShell\\v1.0\\powershell.exe" -NoProfile -NonInteractive '
            f'-ExecutionPolicy Bypass -Command "{_bat(guion)}" >nul 2>&1')


def comprobar_carpeta(app: Path) -> None:
    """Defensa antes de generar un script que borra y copia archivos."""
    app = Path(app)
    if app.parent == app:
        raise ErrorPortable(tr("La calculadora está en la raíz de una unidad; no se actualiza automáticamente."))
    if not (app / EJECUTABLE).is_file() or not (app / MARCA).is_file():
        raise ErrorPortable(tr("Esta carpeta no contiene la versión portable de la calculadora."))


def preparar_sustitucion(app, version_nueva: str, version_actual: str, pid: Optional[int] = None,
                         espera_cierre: int = ESPERA_CIERRE, espera_salud: int = ESPERA_SALUD,
                         comando: Optional[list] = None) -> Path:
    """
    Genera datos/actualizacion/actualizar.bat (CRLF, UTF-8 sin BOM) y devuelve su ruta.
    comando: con qué se abre la calculadora (por defecto, su ejecutable; las pruebas
    abren un programa falso).
    """
    app = Path(app).resolve()
    comando = [str(c) for c in (comando or [app / EJECUTABLE])]
    comprobar_carpeta(app)
    trabajo = carpeta_trabajo(app)
    if not (trabajo / "nueva" / EJECUTABLE).is_file():
        raise ErrorPortable(tr("No se encontró la versión nueva extraída."))
    for viejo in ("salud.txt", "resultado.txt", "pid_nueva.txt"):
        (trabajo / viejo).unlink(missing_ok=True)
    for valor in (version_nueva, version_actual):
        if not re.fullmatch(r"[0-9A-Za-z.\-]+", valor):
            raise ErrorPortable(tr("La versión publicada tiene una etiqueta no válida: {etiqueta}", etiqueta=valor))
    valores = {
        "app": _bat(app), "trabajo": _bat(trabajo), "ejecutable": EJECUTABLE, "datos": CARPETA_DATOS,
        "version_nueva": version_nueva, "version_actual": version_actual,
        "pid": str(int(pid or os.getpid())), "espera_cierre": str(int(espera_cierre)),
        "espera_salud": str(int(espera_salud)), "argumento": ARGUMENTO_TRAS_ACTUALIZAR,
        "comando": _bat(" ".join(f'"{parte}"' for parte in comando)),
        "linea_lanzar": _linea_lanzar(app, comando, trabajo / "pid_nueva.txt"),
    }
    contenido = _PLANTILLA_BAT
    for clave, valor in valores.items():
        contenido = contenido.replace("{" + clave + "}", valor)
    ruta = trabajo / "actualizar.bat"
    ruta.write_bytes(contenido.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))
    return ruta


def lanzar_sustitucion(ruta_bat) -> subprocess.Popen:
    """
    Lanza el .bat oculto y desacoplado, para que sobreviva al cierre de la calculadora.
    Se ejecuta como .\\actualizar.bat desde su carpeta: así cmd no interpreta comillas de
    una ruta con & y funciona aunque NoDefaultCurrentDirectoryInExePath esté definida.
    """
    ruta_bat = Path(ruta_bat)
    sin_ventana, nuevo_grupo, fuera_del_job = 0x08000000, 0x00000200, 0x01000000
    cmd = str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "cmd.exe")
    argumentos = dict(cwd=str(ruta_bat.parent), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL, close_fds=True)
    orden = [cmd, "/d", "/c", ".\\" + ruta_bat.name]
    try:
        return subprocess.Popen(orden, creationflags=sin_ventana | nuevo_grupo | fuera_del_job, **argumentos)
    except OSError:
        return subprocess.Popen(orden, creationflags=sin_ventana | nuevo_grupo, **argumentos)


def preparar_actualizacion(ruta_zip, version_nueva: str, version_actual: str, app: Optional[Path] = None) -> Path:
    """Extrae el ZIP descargado (ya verificado) y genera el script. Para un hilo de fondo."""
    app = Path(app or carpeta_programa())
    comprobar_carpeta(app)
    trabajo = carpeta_trabajo(app)
    trabajo.mkdir(parents=True, exist_ok=True)
    tamano = os.path.getsize(ruta_zip)
    if shutil.disk_usage(trabajo).free < tamano * 6:
        raise ErrorPortable(tr("No hay espacio libre suficiente en el disco para actualizar."))
    try:
        extraer_seguro(ruta_zip, trabajo / "nueva")
    finally:
        try:
            os.remove(ruta_zip)
        except OSError:
            pass
    return preparar_sustitucion(app, version_nueva, version_actual)


# ---------------- Al arrancar ----------------

def confirmar_arranque(version: str, argv=None, app: Optional[Path] = None) -> None:
    """
    Si la calculadora se abrió con --tras-actualizar, escribe el marcador de salud
    que espera el script. main.py lo llama unos segundos después de mostrar la
    ventana: así demuestra que la ventana se abrió, no solo que el programa empezó.
    """
    if ARGUMENTO_TRAS_ACTUALIZAR not in (sys.argv if argv is None else argv):
        return
    marcador = carpeta_trabajo(app) / "salud.txt"
    try:
        marcador.parent.mkdir(parents=True, exist_ok=True)
        temporal = marcador.with_name("salud.tmp")
        temporal.write_text(f"ok {version}\n", encoding="utf-8")
        os.replace(temporal, marcador)
    except OSError:
        pass  # sin marcador, el script vuelve a la versión anterior


def leer_resultado_anterior(app: Optional[Path] = None) -> Optional[str]:
    """
    Lee lo que dejó el script de la última actualización y lo borra. Devuelve un
    mensaje para el usuario si algo salió mal, o None (sin actualización o correcta).
    """
    ruta = carpeta_trabajo(app) / "resultado.txt"
    if not ruta.is_file():
        return None
    datos = {}
    try:
        for linea in ruta.read_text(encoding="utf-8", errors="replace").splitlines():
            clave, _sep, valor = linea.partition("=")
            datos[clave.strip()] = valor.strip()
        ruta.unlink()
    except OSError:
        return None
    estado, version = datos.get("estado", ""), datos.get("version", "?")
    if estado == "correcta":
        return None
    if estado == "revertida":
        # No volver a ofrecerla al abrir (sí desde el menú Ayuda): evita un bucle de intentos
        from nucleo import configuracion
        configuracion.guardar(configuracion.VERSION_OMITIDA, version)
        return tr("La versión {nueva} no se abrió correctamente y se ha vuelto a la versión {actual}. "
                  "Sus opciones e historial no se han tocado.",
                  nueva=version, actual=datos.get("anterior", "?"))
    if estado == "no_aplicada":
        if datos.get("motivo") == "la_aplicacion_no_se_cerro":
            return tr("La actualización a la versión {version} no se aplicó porque la calculadora no llegó "
                      "a cerrarse. Puede intentarlo de nuevo desde Ayuda > Buscar actualizaciones.", version=version)
        return tr("La actualización a la versión {version} no se aplicó y la calculadora no se ha tocado.",
                  version=version)
    return tr("La actualización a la versión {version} tuvo un problema. Los detalles están en "
              "datos\\actualizacion\\actualizacion.log.", version=version)
