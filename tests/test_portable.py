"""
Versión portable (nucleo/portable.py): dónde guarda los datos, qué archivo de la Release
elige el actualizador, la extracción segura del ZIP, el ZIP de compilar.py y el script
de sustitución REAL (.bat) sobre una instalación falsa: actualización correcta, vuelta
atrás si la versión nueva no arranca y cancelación si la calculadora no se cierra.
En todos los casos, la carpeta «datos» del usuario queda intacta byte a byte.
"""
import hashlib
import importlib.util
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import pytest

from nucleo import actualizador, configuracion, historial, portable
from test_dialogos_constructores import aplicacion_wx  # noqa: F401 (fixture)

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent


@pytest.fixture
def instalada_portable(tmp_path, monkeypatch):
    """Simula el ejecutable compilado en tmp_path/app con portable.txt al lado."""
    app = tmp_path / "app"
    app.mkdir()
    (app / portable.EJECUTABLE).write_bytes(b"MZ")
    (app / portable.MARCA).write_text("portable", encoding="utf-8")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(app / portable.EJECUTABLE))
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    return app


# ---------------- Dónde guarda los datos ----------------

def test_codigo_fuente_no_es_portable():
    assert not portable.es_portable()


def test_sin_portable_txt_usa_appdata(instalada_portable, tmp_path):
    (instalada_portable / portable.MARCA).unlink()
    assert not portable.es_portable()
    assert portable.carpeta_datos() == tmp_path / "appdata" / "CalculadoraAccesible"


def test_portable_guarda_opciones_e_historial_junto_al_exe(instalada_portable, tmp_path):
    assert portable.es_portable()
    datos = instalada_portable / "datos"
    assert portable.carpeta_datos() == datos
    assert Path(configuracion.ruta_configuracion()) == datos / "config.json"
    assert Path(historial.ruta_historial()) == datos / "historial.json"
    configuracion.guardar(configuracion.MODO_RESPUESTA, configuracion.MODO_RESULTADO)
    assert (datos / "config.json").is_file()
    assert configuracion.leer(configuracion.MODO_RESPUESTA) == configuracion.MODO_RESULTADO
    assert not (tmp_path / "appdata").exists()


# ---------------- Qué archivo de la Release se elige ----------------

def _release(digest=True):
    def activo(nombre, contenido):
        return {"name": nombre, "size": len(contenido),
                "browser_download_url": f"https://github.com/x/y/releases/download/v9.0.0/{nombre}",
                "digest": "sha256:" + hashlib.sha256(contenido).hexdigest() if digest else None}
    return {"tag_name": "v9.0.0", "body": "", "html_url": "https://github.com/x/y/releases/tag/v9.0.0",
            "assets": [activo("setup-calculadora-accesible-v9.0.0.exe", b"instalador"),
                       activo("calculadora-accesible-portable-v9.0.0.zip", b"zip portable")]}


def test_la_instalada_elige_el_instalador():
    act = actualizador.interpretar(_release(), portable=False)
    assert act.nombre_instalador == "setup-calculadora-accesible-v9.0.0.exe"


def test_la_portable_elige_el_zip():
    act = actualizador.interpretar(_release(), portable=True)
    assert act.nombre_instalador == "calculadora-accesible-portable-v9.0.0.zip"
    assert act.sha256 == hashlib.sha256(b"zip portable").hexdigest()


def test_interpretar_detecta_la_portable(instalada_portable):
    assert actualizador.interpretar(_release()).nombre_instalador.endswith(".zip")


def test_zip_portable_sin_sha256_no_se_descarga(tmp_path):
    act = actualizador.interpretar(_release(digest=False), portable=True)
    with pytest.raises(actualizador.ErrorActualizacion, match="SHA-256"):
        actualizador.descargar(act, carpeta=str(tmp_path))


# ---------------- Extracción segura ----------------

def crear_zip(ruta, archivos, raiz="CalculadoraAccesible"):
    with zipfile.ZipFile(ruta, "w") as z:
        for nombre, contenido in archivos.items():
            z.writestr(f"{raiz}/{nombre}" if raiz else nombre, contenido)
    return ruta


BUENO = {portable.EJECUTABLE: b"MZ nuevo", portable.MARCA: b"portable", "lib/library.zip": b"lib",
         "locales/es.json": b"{}"}


def test_extrae_quitando_la_carpeta_raiz_y_descartando_datos(tmp_path):
    zip_ = crear_zip(tmp_path / "p.zip", {**BUENO, "datos/config.json": b'{"pisar": 1}'})
    destino = portable.extraer_seguro(zip_, tmp_path / "nueva")
    assert (destino / portable.EJECUTABLE).read_bytes() == b"MZ nuevo"
    assert (destino / "lib" / "library.zip").is_file()
    assert not (destino / "datos").exists()


@pytest.mark.parametrize("malo", ["../fuera.txt", "lib/../../fuera.txt", "C:/Windows/x.dll", "/abs.txt",
                                  "lib/con.txt", "lib/punto.", "lib/flujo.txt:ads"])
def test_rechaza_rutas_peligrosas_sin_escribir_nada(tmp_path, malo):
    zip_ = crear_zip(tmp_path / "p.zip", {**{f"CalculadoraAccesible/{k}": v for k, v in BUENO.items()},
                                          malo: b"x"}, raiz=None)
    with pytest.raises(portable.ErrorPortable):
        portable.extraer_seguro(zip_, tmp_path / "nueva")
    assert not (tmp_path / "nueva").exists()
    assert not (tmp_path / "fuera.txt").exists()


def test_rechaza_archivos_repetidos(tmp_path):
    ruta = tmp_path / "p.zip"
    with zipfile.ZipFile(ruta, "w") as z:
        for k, v in BUENO.items():
            z.writestr(f"R/{k}", v)
        z.writestr("R/LIB/library.zip", b"otra")  # el mismo archivo en Windows (sin distinguir mayúsculas)
    with pytest.raises(portable.ErrorPortable, match="repite"):
        portable.extraer_seguro(ruta, tmp_path / "nueva")


@pytest.mark.parametrize("falta", [portable.EJECUTABLE, portable.MARCA])
def test_rechaza_un_zip_que_no_es_la_portable(tmp_path, falta):
    archivos = {k: v for k, v in BUENO.items() if k != falta}
    with pytest.raises(portable.ErrorPortable, match="no es una versión portable"):
        portable.extraer_seguro(crear_zip(tmp_path / "p.zip", archivos), tmp_path / "nueva")


def test_rechaza_un_zip_danado(tmp_path):
    (tmp_path / "p.zip").write_bytes(b"no es un zip")
    with pytest.raises(portable.ErrorPortable, match="dañado"):
        portable.extraer_seguro(tmp_path / "p.zip", tmp_path / "nueva")


# ---------------- ZIP de compilar.py ----------------

def _compilar():
    spec = importlib.util.spec_from_file_location("compilar", RAIZ_PROYECTO / "compilar.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_compilar_crea_un_zip_portable_que_el_actualizador_acepta(tmp_path):
    compilar = _compilar()
    build = tmp_path / "build" / "CalculadoraAccesible"
    (build / "lib").mkdir(parents=True)
    (build / portable.EJECUTABLE).write_bytes(b"MZ")
    (build / "lib" / "library.zip").write_bytes(b"lib")
    ruta = compilar.crear_zip_portable(str(tmp_path / "Output"), str(build))
    assert Path(ruta).name == f"calculadora-accesible-portable-v{compilar.__version__}.zip"
    assert actualizador.PATRON_PORTABLE.match(Path(ruta).name)
    with zipfile.ZipFile(ruta) as z:
        nombres = set(z.namelist())
    assert nombres == {"CalculadoraAccesible/CalculadoraAccesible.exe", "CalculadoraAccesible/lib/library.zip",
                       "CalculadoraAccesible/portable.txt"}
    assert not (build / portable.MARCA).exists()  # el instalador sale de esta carpeta: sin portable.txt
    destino = portable.extraer_seguro(ruta, tmp_path / "nueva")
    assert portable.es_portable(destino)


# ---------------- Arranque y resultado ----------------

def test_confirmar_arranque_solo_tras_actualizar(tmp_path):
    marcador = portable.carpeta_trabajo(tmp_path) / "salud.txt"
    portable.confirmar_arranque("9.0.0", argv=["calc.exe"], app=tmp_path)
    assert not marcador.exists()
    portable.confirmar_arranque("9.0.0", argv=["calc.exe", portable.ARGUMENTO_TRAS_ACTUALIZAR], app=tmp_path)
    assert marcador.read_text(encoding="utf-8").strip() == "ok 9.0.0"


@pytest.mark.parametrize("estado, motivo, esperado", [
    ("correcta", "ninguno", None),
    ("revertida", "se_cerro_sin_confirmar", "se ha vuelto a la versión 1.0.0"),
    ("no_aplicada", "la_aplicacion_no_se_cerro", "no llegó a cerrarse"),
    ("no_aplicada", "fallo_copia_de_seguridad", "no se ha tocado"),
    ("rota", "x", "actualizacion.log"),
])
def test_resultado_anterior(tmp_path, monkeypatch, estado, motivo, esperado):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    ruta = portable.carpeta_trabajo(tmp_path) / "resultado.txt"
    ruta.parent.mkdir(parents=True)
    ruta.write_text(f"estado={estado}\nmotivo={motivo}\nversion=1.1.0\nanterior=1.0.0\n", encoding="utf-8")
    mensaje = portable.leer_resultado_anterior(tmp_path)
    assert (mensaje is None) if esperado is None else (esperado in mensaje)
    assert not ruta.exists()
    if estado == "revertida":  # no se vuelve a ofrecer al abrir
        assert configuracion.leer(configuracion.VERSION_OMITIDA) == "1.1.0"


def test_sin_resultado_no_hay_mensaje(tmp_path):
    assert portable.leer_resultado_anterior(tmp_path) is None


def test_no_prepara_fuera_de_una_portable(tmp_path):
    (tmp_path / portable.EJECUTABLE).write_bytes(b"MZ")  # sin portable.txt
    with pytest.raises(portable.ErrorPortable):
        portable.preparar_sustitucion(tmp_path, "1.1.0", "1.0.0")


def test_el_script_es_crlf_y_escapa_porcentajes(tmp_path):
    app = tmp_path / "100% calc"
    app.mkdir()
    for nombre, contenido in BUENO.items():
        (app / nombre).parent.mkdir(parents=True, exist_ok=True)
        (app / nombre).write_bytes(contenido)
    portable.extraer_seguro(crear_zip(tmp_path / "p.zip", BUENO), portable.carpeta_trabajo(app) / "nueva")
    bat = portable.preparar_sustitucion(app, "1.1.0", "1.0.0", pid=1234).read_bytes()
    assert b"\r\n" in bat and b"\n" not in bat.replace(b"\r\n", b"")
    assert b"100%% calc" in bat and b"{app}" not in bat and b'set "PID_APP=1234"' in bat


# ---------------- Script real sobre una instalación falsa ----------------

PYTHONW = Path(sys.executable).with_name("pythonw.exe")
PYTHONW = str(PYTHONW if PYTHONW.is_file() else sys.executable)

APP_FALSA = '''import sys, time
from pathlib import Path
RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, {proyecto!r})
VERSION, COMPORTAMIENTO = {version!r}, {comportamiento!r}
with open(RAIZ / "datos" / "arranques.txt", "a", encoding="utf-8") as f:
    f.write(VERSION + " " + " ".join(sys.argv[1:]) + "\\n")
if "--tras-actualizar" in sys.argv:
    if COMPORTAMIENTO == "falla":
        sys.exit(3)
    if COMPORTAMIENTO == "cuelga":
        time.sleep(600)
    from nucleo import portable
    portable.confirmar_arranque(VERSION, app=RAIZ)
    time.sleep(2)
'''


def _version(version, comportamiento="sana"):
    return {portable.EJECUTABLE: f"EXE {version}".encode(), portable.MARCA: b"portable",
            "lib/library.zip": f"lib {version}".encode(), f"lib/solo_{version}.txt": b"solo",
            "app_falsa.py": APP_FALSA.format(proyecto=str(RAIZ_PROYECTO), version=version,
                                             comportamiento=comportamiento).encode("utf-8")}


DATOS_USUARIO = {"config.json": '{"idioma": "es"}'.encode(), "historial.json": os.urandom(2048),
                 "notas/nota ñ.txt": "mías".encode()}


def _datos(app):
    return {p.relative_to(app / "datos").as_posix(): p.read_bytes()
            for p in (app / "datos").rglob("*")
            if p.is_file() and p.relative_to(app / "datos").parts[0] not in ("actualizacion", "arranques.txt")}


def _terminar_restos(carpeta):
    filtro = str(carpeta).replace("'", "''")
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                    "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and $_.CommandLine.Contains('"
                    + filtro + "') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force "
                    "-ErrorAction SilentlyContinue }"], capture_output=True, timeout=60, check=False)


@pytest.fixture
def instalacion(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    app = tmp_path / "Programas d'prueba ñ & 100%" / "Calculadora"
    for nombre, contenido in {**_version("1.0.0"), **{f"datos/{k}": v for k, v in DATOS_USUARIO.items()}}.items():
        (app / nombre).parent.mkdir(parents=True, exist_ok=True)
        (app / nombre).write_bytes(contenido)
    procesos = []
    yield app, procesos
    for p in procesos:
        if p.poll() is None:
            p.kill()
    _terminar_restos(app)


def _actualizar(instalacion, comportamiento="sana", vida_app=2, espera_cierre=30, espera_salud=20):
    app, procesos = instalacion
    zip_ = crear_zip(app.parent / "nueva.zip", {**_version("1.1.0", comportamiento),
                                                "datos/config.json": b'{"pisado": true}'})
    en_marcha = subprocess.Popen([PYTHONW, "-c", f"import time; time.sleep({vida_app})"])
    procesos.append(en_marcha)
    portable.extraer_seguro(zip_, portable.carpeta_trabajo(app) / "nueva")
    bat = portable.preparar_sustitucion(app, "1.1.0", "1.0.0", pid=en_marcha.pid, espera_cierre=espera_cierre,
                                        espera_salud=espera_salud, comando=[PYTHONW, app / "app_falsa.py"])
    script = portable.lanzar_sustitucion(bat)
    procesos.append(script)
    script.wait(timeout=espera_cierre + espera_salud + 90)
    resultado = {}
    ruta = portable.carpeta_trabajo(app) / "resultado.txt"
    if ruta.is_file():
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            clave, _, valor = linea.partition("=")
            resultado[clave] = valor
    return app, bat, resultado


def _arranques(app, cantidad, segundos=20):
    ruta = app / "datos" / "arranques.txt"
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        if ruta.is_file() and len(ruta.read_text(encoding="utf-8").splitlines()) >= cantidad:
            break
        time.sleep(0.25)
    return ruta.read_text(encoding="utf-8").splitlines() if ruta.is_file() else []


windows = pytest.mark.skipif(sys.platform != "win32", reason="El script de sustitución es un .bat de Windows")


@windows
def test_actualizacion_correcta(instalacion):
    app, bat, resultado = _actualizar(instalacion)
    assert resultado.get("estado") == "correcta", resultado
    assert (app / portable.EJECUTABLE).read_bytes() == b"EXE 1.1.0"
    assert (app / "lib" / "solo_1.1.0.txt").is_file()
    assert _datos(app) == DATOS_USUARIO  # «datos» intacta; el config.json del ZIP no llegó
    assert _arranques(app, 1) == ["1.1.0 --tras-actualizar"]
    assert not bat.exists()  # el script se borra solo
    assert not (portable.carpeta_trabajo(app) / "version_anterior").exists()
    assert portable.leer_resultado_anterior(app) is None


@windows
@pytest.mark.parametrize("comportamiento, motivo, espera_salud", [
    ("falla", "se_cerro_sin_confirmar", 20),
    ("cuelga", "sin_marcador_de_salud", 6),
])
def test_vuelve_atras_si_la_nueva_no_arranca(instalacion, comportamiento, motivo, espera_salud):
    app, _bat, resultado = _actualizar(instalacion, comportamiento, espera_salud=espera_salud)
    assert resultado.get("estado") == "revertida" and resultado.get("motivo") == motivo, resultado
    assert (app / portable.EJECUTABLE).read_bytes() == b"EXE 1.0.0"
    assert not (app / "lib" / "solo_1.1.0.txt").exists()  # sin restos de la versión nueva
    assert (app / "lib" / "solo_1.0.0.txt").is_file()
    assert _datos(app) == DATOS_USUARIO
    # Se abrió la nueva (que falló o se colgó) y después la anterior, sin --tras-actualizar
    assert _arranques(app, 2) == ["1.1.0 --tras-actualizar", "1.0.0 "]
    assert "se ha vuelto a la versión 1.0.0" in portable.leer_resultado_anterior(app)


@windows
def test_si_la_calculadora_no_se_cierra_no_se_toca_nada(instalacion):
    app, _bat, resultado = _actualizar(instalacion, vida_app=30, espera_cierre=3)
    assert resultado.get("estado") == "no_aplicada", resultado
    assert resultado.get("motivo") == "la_aplicacion_no_se_cerro"
    assert (app / portable.EJECUTABLE).read_bytes() == b"EXE 1.0.0"
    assert _datos(app) == DATOS_USUARIO
    assert not (app / "datos" / "arranques.txt").exists()


# ---------------- Ventana principal ----------------

@pytest.fixture
def ventana_portable(tmp_path, monkeypatch, aplicacion_wx):  # noqa: F811
    """Ventana real que se cree portable (main.es_portable) con wx.MessageBox simulado."""
    import wx
    import main
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    avisos = []
    monkeypatch.setattr(wx, "MessageBox", lambda texto, *a, **k: avisos.append(texto) or wx.OK)
    frame = main.CalculadoraAccesible()
    monkeypatch.setattr(main, "es_portable", lambda: True)
    cerrada = []
    monkeypatch.setattr(frame, "Close", lambda *a, **k: cerrada.append(True))
    yield frame, avisos, cerrada
    frame.Destroy()
    wx.Yield()


def _esperar_wx(condicion, segundos=10):
    import wx
    limite = time.monotonic() + segundos
    while not condicion() and time.monotonic() < limite:
        wx.Yield()
        time.sleep(0.05)
    return condicion()


def test_ventana_portable_prepara_lanza_y_se_cierra(ventana_portable, monkeypatch):
    frame, avisos, cerrada = ventana_portable
    llamadas = []
    monkeypatch.setattr(portable, "preparar_actualizacion",
                        lambda zip_, nueva, actual: llamadas.append((zip_, nueva, actual)) or Path("x.bat"))
    monkeypatch.setattr(portable, "lanzar_sustitucion", lambda bat: llamadas.append(bat))
    act = actualizador.Actualizacion(version="9.0.0", notas="", pagina="https://x")
    frame._descarga_terminada(act, "descargado", "paquete.zip")
    assert _esperar_wx(lambda: cerrada)
    assert llamadas[0][:2] == ("paquete.zip", "9.0.0") and llamadas[1] == Path("x.bat")
    assert "versión 9.0.0" in avisos[0] and "opciones e historial" in avisos[0]


def test_ventana_portable_avisa_si_no_puede_preparar(ventana_portable, monkeypatch):
    import wx
    frame, avisos, cerrada = ventana_portable

    def falla(*a):
        raise portable.ErrorPortable("paquete roto")

    monkeypatch.setattr(portable, "preparar_actualizacion", falla)
    act = actualizador.Actualizacion(version="9.0.0", notas="", pagina="https://x")
    frame._descarga_terminada(act, "descargado", "paquete.zip")
    assert _esperar_wx(lambda: avisos)
    assert "paquete roto" in avisos[0] and not cerrada
    assert wx.Window.FindFocus() is frame.input_text or not frame.IsShown()
