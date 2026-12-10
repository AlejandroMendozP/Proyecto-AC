"""
MOUSE CON GESTOS PRO
Un solo script para controlar Tinkercad, Google Earth y PowerPoint con la camara.
Detecta en que app estas (ventana activa, solo Windows) y cambia los gestos solo.

=========================  MANO DERECHA (cursor)  =========================
 Indice arriba ............ mover el cursor (sigue el centro de la palma)
 Pulgar + indice .......... toque = clic | mantener = arrastrar
 Pulgar + medio ........... toque y mantener: depende de la app
 Pulgar + anular .......... toque y mantener: depende de la app
 Indice + medio arriba .... subir/bajar la mano = scroll / zoom
 3 dedos (0.8 s) .......... accion de la app
 Puno (0.8 s) ............. accion de la app
 Palma abierta quieta (1 s) accion de la app
 Shaka (pulgar + menique) . volumen (subir/bajar la mano) u otra accion
 Pulgar arriba / abajo .... accion repetida de la app
 Deslizar la palma rapido a la izquierda / derecha .. accion de la app

=========================  MANO IZQUIERDA (modificador)  ==================
 1, 2 o 3 dedos (0.5 s) ... atajos de la app
 Puno ..................... mantiene Shift/Ctrl mientras la derecha trabaja
 4 dedos (1 s) ............ cambiar de perfil manualmente

=========================  DOS MANOS  =====================================
 Pinza (pulgar+indice) con ambas manos: separar/juntar = zoom | girar = rotar
 Juntar las manos (aplauso) .... accion de la app
 Ambas palmas abiertas 1.2 s ... pausar / reanudar todo

=========================  PERFIL JUEGO (tecla 5)  ========================
 Mano derecha = mouse relativo (mueve la camara del juego como un mouse real)
   Indice arriba = mirar | puno = "levantar el mouse" para recolocar la mano
   Pinza indice = clic / mantener: disparar | Pinza medio = clic der. / mantener: apuntar
 Mano izquierda = TECLADO
   Mover la mano desde donde aparece (joystick) .. W / A / S / D (y diagonales)
   Puno = Shift (correr) | Pinza indice = Espacio (saltar) | 2 dedos = Ctrl (agacharse)
   Pinza medio = E | Pinza anular = R | Indice = F | 3 dedos = Q | Shaka = Esc
   Pulgar arriba / abajo = 1 / 2 | 4 dedos = caminar (igual que la palma)
 Cambiar de perfil en el juego: PULGAR ARRIBA con la mano DERECHA durante 1 s
   Para recentrar el joystick: saca la mano izquierda de la camara y vuelve a ponerla.

Teclas (con la ventana del video seleccionada):
 [1] General [2] Tinkercad [3] Google Earth [4] PowerPoint [5] Juego  [A] perfil automatico
 [P] pausa  [H] panel de ayuda  [T] ventana siempre encima  [Q] salir
"""
import math
import os
import platform
import time
import urllib.request
from collections import deque

import cv2
import mediapipe as mp
import numpy as np
import pyautogui

try:
    import pygetwindow as gw
except Exception:
    gw = None

# ============================ CONFIGURACION ============================
CAMARA = 0                    # cambia a 1 si usas una camara externa
CAM_ANCHO, CAM_ALTO = 640, 480
MANO_PRINCIPAL = "derecha"    # "izquierda" si eres zurdo
COMPLEJIDAD_MODELO = 1        # 1 = mas preciso, 0 = mas rapido (solo MediaPipe antiguo)
CONF_DETECCION = 0.70
CONF_SEGUIMIENTO = 0.60

# Parte del video que equivale a TODA la pantalla (mas chico = mueves menos la mano)
ZONA_X = (0.20, 0.80)
ZONA_Y = (0.15, 0.65)

# Filtro anti-temblor del cursor (One Euro)
FILTRO_MIN_CUTOFF = 1.0       # mas bajo = mas estable pero mas lento
FILTRO_BETA = 0.007           # mas alto = responde mas rapido al moverte rapido

PINZA_ON = 0.25               # sube a 0.30 si no detecta tus pinzas
PINZA_OFF = 0.38              # al soltar (debe ser mayor que PINZA_ON)
# Pinzas rapidas (perfiles con "pinza_rapida": True, como JUEGO)
PINZA_OFF_RAPIDA = 0.31       # se suelta abriendo menos los dedos = puedes repetir mas rapido
FRAMES_PINZA_RAPIDA = 1       # frames para confirmar la pinza (1 = sin espera; 2 si dispara solo)
RAFAGA_CPS = 12               # clics por segundo del modo rafaga (pinza mantenida)
FRAMES_ESTABLE = 3            # frames iguales para aceptar un gesto (evita falsos)
T_MANTENER_PINZA = 0.35       # s: pinza mas larga que esto = arrastrar
MOV_INICIO_ARRASTRE = 0.035   # si mueves la mano esto durante la pinza, empieza a arrastrar
RETRASO_CLIC = 0.10           # el clic se hace donde estaba el cursor hace 0.1 s
T_GESTO = 0.8                 # s para 3 dedos / puno / shaka
T_PALMA = 1.0                 # s de palma quieta
T_IZQ = 0.5                   # s para atajos de la mano izquierda
T_IZQ_PERFIL = 1.0
T_REPETIR = 0.35              # repeticion de pulgar arriba/abajo
T_PAUSA = 1.2
SWIPE_DIST = 0.20             # fraccion del ancho del video
SWIPE_TIEMPO = 0.30
SWIPE_ESPERA = 0.8
SCROLL_ZONA_MUERTA = 0.04
SCROLL_VEL = 6                # "muescas" de la rueda por segundo (maximo)
VOLUMEN_PASO = 0.05
ZOOM_2M_PASO = 0.10           # 10 % de cambio de distancia entre manos = 1 paso de zoom
ROT_2M_PASO = 12              # grados de giro entre manos = 1 paso de rotacion
APLAUSO_DIST = 1.0            # distancia entre palmas (en tamanos de mano)
T_PERDIDA = 0.35              # s sin ver la mano antes de soltar todo

# Perfil JUEGO
SENS_JUEGO = 1.0              # sensibilidad de la camara del juego (mouse relativo)
JOY_ON = 0.45                 # cuanto mover la mano izquierda (en tamanos de mano) para pulsar W/A/S/D
JOY_OFF = 0.30                # al volver al centro se suelta aqui (menor que JOY_ON)
JOY_T_CENTRAR = 0.3           # s que espera al ver la mano izquierda antes de fijar el centro
T_PERFIL_JUEGO = 1.0          # s de pulgar arriba con la mano DERECHA para cambiar de perfil en el juego
TECLAS_DIRECTAS = True        # en Windows, enviar teclas por codigo fisico (los juegos las detectan mejor)
VENTANA = "Mouse con gestos"
PANEL_ANCHO = 430
# =======================================================================

# Formato de acciones:
#   "ctrl+d"   atajo | "delete" tecla | "@clic" "@clic_der" "@doble_clic" "@doble_clic_der"
#   "@scroll" (gesto de 2 dedos) | "@volumen" (shaka) | "@captura"
#   "@pulso:shift+left:0.7"        mantiene las teclas 0.7 s
#   "@sostener:shift+up"           mantiene las teclas mientras dure el gesto
#   "@arrastre:right::-60:0"       arrastre corto con un boton (y modificador opcional)
# Pinzas: "tap" = toque rapido, "mantener" = ((boton, modificador), descripcion)
# Opciones extra de un perfil:
#   "directo": True          envia las teclas por codigo fisico (para juegos)
#   "mouse_relativo": True   la mano derecha mueve el mouse por desplazamiento (camara de juegos 3D)
#   "teclado_izq": {...}     la mano izquierda es teclado: joystick W/A/S/D + gestos con teclas
#                            cada gesto: (teclas, descripcion, "tap" o "mantener")
PERFILES = {
    "general": {
        "nombre": "GENERAL",
        "ventana": [],
        "pinza_indice": {"tap": ("@clic", "Clic"), "mantener": (("left", None), "Arrastrar")},
        "pinza_medio": {"tap": ("@clic_der", "Clic derecho"), "mantener": None},
        "pinza_anular": {"tap": ("@doble_clic", "Doble clic"), "mantener": None},
        "dos": ("@scroll", "Scroll"),
        "tres": ("alt+tab", "Cambiar ventana"),
        "puno": None,
        "palma": ("@captura", "Captura de pantalla"),
        "shaka": ("@volumen", "Volumen"),
        "pulgar_arriba": ("pageup", "Pagina arriba"),
        "pulgar_abajo": ("pagedown", "Pagina abajo"),
        "deslizar_izq": ("alt+left", "Atras"),
        "deslizar_der": ("alt+right", "Adelante"),
        "izq_1": ("ctrl+c", "Copiar"),
        "izq_2": ("ctrl+v", "Pegar"),
        "izq_3": ("ctrl+z", "Deshacer"),
        "izq_puno": ("ctrl", "Mantener Ctrl"),
        "zoom_2m": (("ctrl+add", "ctrl+subtract"), "Zoom"),
        "rotar_2m": None,
        "aplauso": ("win+d", "Mostrar escritorio"),
    },
    "tinkercad": {
        "nombre": "TINKERCAD",
        "ventana": ["tinkercad"],
        "pinza_indice": {"tap": ("@clic", "Seleccionar"), "mantener": (("left", None), "Mover pieza")},
        "pinza_medio": {"tap": ("@clic_der", "Clic derecho"), "mantener": (("right", None), "Orbitar vista")},
        "pinza_anular": {"tap": ("@doble_clic", "Doble clic"), "mantener": (("middle", None), "Desplazar vista")},
        "dos": ("@scroll", "Zoom"),
        "tres": ("ctrl+d", "Duplicar"),
        "puno": ("delete", "Borrar pieza"),
        "palma": ("f", "Ajustar vista"),
        "shaka": ("d", "Bajar al plano"),
        "pulgar_arriba": ("ctrl+up", "Subir pieza"),
        "pulgar_abajo": ("ctrl+down", "Bajar pieza"),
        "deslizar_izq": ("ctrl+z", "Deshacer"),
        "deslizar_der": ("ctrl+y", "Rehacer"),
        "izq_1": ("ctrl+g", "Agrupar"),
        "izq_2": ("ctrl+shift+g", "Desagrupar"),
        "izq_3": ("h", "Convertir en hueco"),
        "izq_puno": ("shift", "Shift: seleccion multiple"),
        "zoom_2m": (("@scroll_arriba", "@scroll_abajo"), "Zoom"),
        "rotar_2m": (("@arrastre:right::-60:0", "@arrastre:right::60:0"), "Orbitar"),
        "aplauso": ("ctrl+a", "Seleccionar todo"),
    },
    "earth": {
        "nombre": "GOOGLE EARTH",
        "ventana": ["google earth", "earth.google"],
        "pinza_indice": {"tap": ("@clic", "Clic"), "mantener": (("left", None), "Desplazar mapa")},
        "pinza_medio": {"tap": ("@doble_clic_der", "Alejar"), "mantener": (("left", "shift"), "Girar / inclinar")},
        "pinza_anular": {"tap": ("@doble_clic", "Acercar al punto"), "mantener": None},
        "dos": ("@scroll", "Zoom"),
        "tres": ("/", "Buscar lugar"),
        "puno": ("u", "Vista desde arriba"),
        "palma": ("r", "Restablecer vista"),
        "shaka": ("@volumen", "Volumen"),
        "pulgar_arriba": ("@sostener:shift+up", "Inclinar"),
        "pulgar_abajo": ("@sostener:shift+down", "Inclinar (otro lado)"),
        "deslizar_izq": ("@pulso:shift+left:0.7", "Girar izquierda"),
        "deslizar_der": ("@pulso:shift+right:0.7", "Girar derecha"),
        "izq_1": ("n", "Norte arriba"),
        "izq_2": ("o", "Cambiar 2D / 3D"),
        "izq_3": ("space", "Detener movimiento"),
        "izq_puno": ("shift", "Shift: arrastrar = girar"),
        "zoom_2m": (("@scroll_arriba", "@scroll_abajo"), "Zoom"),
        "rotar_2m": (("@pulso:shift+left:0.2", "@pulso:shift+right:0.2"), "Girar"),
        "aplauso": ("ctrl+x", "Vista desde el espacio"),
    },
    "powerpoint": {
        "nombre": "POWERPOINT",
        "ventana": ["powerpoint"],
        "pinza_indice": {"tap": ("@clic", "Siguiente / clic"), "mantener": (("left", None), "Dibujar (con lapiz)")},
        "pinza_medio": {"tap": ("left", "Diapositiva anterior"), "mantener": None},
        "pinza_anular": {"tap": ("ctrl+l", "Puntero laser"), "mantener": None},
        "dos": ("@scroll", "Avanzar / retroceder"),
        "tres": ("ctrl+p", "Lapiz"),
        "puno": ("e", "Borrar dibujos"),
        "palma": ("b", "Pantalla negra"),
        "shaka": ("@volumen", "Volumen"),
        "pulgar_arriba": ("+", "Zoom +"),
        "pulgar_abajo": ("-", "Zoom -"),
        "deslizar_izq": ("right", "Siguiente"),
        "deslizar_der": ("left", "Anterior"),
        "izq_1": ("ctrl+a", "Flecha normal"),
        "izq_2": ("w", "Pantalla blanca"),
        "izq_3": ("escape", "Terminar presentacion"),
        "izq_puno": None,
        "zoom_2m": (("+", "-"), "Zoom"),
        "rotar_2m": None,
        "aplauso": ("f5", "Iniciar presentacion"),
    },
    "juego": {
        "nombre": "JUEGO",
        # textos del titulo de la ventana que activan este perfil solo (agrega tus juegos)
        "ventana": ["minecraft", "roblox"],
        "directo": True,
        "mouse_relativo": True,
        "pinza_rapida": True,
        # "gatillo": el boton se pulsa AL CERRAR la pinza y se suelta al abrirla (como un mouse real)
        # "rafaga":  mientras la pinza este cerrada hace RAFAGA_CPS clics por segundo (armas semiautomaticas)
        # Mano derecha = SOLO mouse: mover, clic izquierdo y clic derecho
        "pinza_indice": {"gatillo": ("left", "Clic izquierdo")},
        "pinza_medio": {"gatillo": ("right", "Clic derecho")},
        "pinza_anular": None,
        "dos": None,
        "tres": None,
        "puno": None,                       # puno = levantar el mouse (sin accion)
        "palma": None,
        "shaka": None,
        "pulgar_arriba": ("@siguiente_perfil", "Cambiar perfil"),  # pulgar arriba DERECHO 1 s
        "pulgar_abajo": None,
        "deslizar_izq": None,
        "deslizar_der": None,
        "zoom_2m": None,
        "rotar_2m": None,
        "aplauso": None,
        "teclado_izq": {
            "joystick": {"arriba": "w", "abajo": "s", "izquierda": "a", "derecha": "d"},
            "gestos": {
                "PUNO": ("shift", "Correr (Shift)", "mantener"),
                "PINZA_INDICE": ("space", "Saltar (Espacio)", "mantener"),
                "DOS": ("ctrl", "Agacharse (Ctrl)", "mantener"),
                "PINZA_MEDIO": ("e", "Usar (E)", "tap"),
                "PINZA_ANULAR": ("r", "Recargar (R)", "tap"),
                "INDICE": ("f", "Linterna (F)", "tap"),
                "TRES": ("q", "Habilidad (Q)", "tap"),
                "SHAKA": ("escape", "Menu (Esc)", "tap"),
                "PULGAR_ARRIBA": ("1", "Arma 1", "tap"),
                "PULGAR_ABAJO": ("2", "Arma 2", "tap"),
                # "CUATRO" sin asignar = caminar, igual que la palma abierta
            },
        },
    },
}
ORDEN_PERFILES = ["general", "tinkercad", "earth", "powerpoint", "juego"]

NOMBRES = {
    "NINGUNO": "-", "INDICE": "Cursor", "PINZA_INDICE": "Pinza indice", "PINZA_MEDIO": "Pinza medio",
    "PINZA_ANULAR": "Pinza anular", "DOS": "2 dedos", "TRES": "3 dedos", "CUATRO": "4 dedos",
    "PALMA": "Palma", "PUNO": "Puno", "SHAKA": "Shaka", "PULGAR_ARRIBA": "Pulgar arriba",
    "PULGAR_ABAJO": "Pulgar abajo",
}

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0
UNIDAD_SCROLL = 120 if platform.system() == "Windows" else 1

DEDOS = {"indice": (5, 6, 7, 8), "medio": (9, 10, 11, 12), "anular": (13, 14, 15, 16), "menique": (17, 18, 19, 20)}
CONEXIONES = [
    (0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11),
    (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17),
]
URL_MODELO = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
              "hand_landmarker/float16/latest/hand_landmarker.task")
RUTA_MODELO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand_landmarker.task")


# ============================ ENTRADA A BAJO NIVEL ============================
# Muchos juegos ignoran las teclas "virtuales" de pyautogui y el cursor movido con SetCursorPos.
# En Windows se usa SendInput con codigos fisicos de tecla (scancodes) y movimiento relativo del mouse.
_WIN = platform.system() == "Windows"

# Solo letras, numeros y teclas especiales: los signos cambian de lugar segun el idioma del teclado.
SCANCODES = {
    "escape": 0x01, "esc": 0x01, "backspace": 0x0E, "tab": 0x0F, "enter": 0x1C, "return": 0x1C,
    "ctrl": 0x1D, "ctrlleft": 0x1D, "shift": 0x2A, "shiftleft": 0x2A, "shiftright": 0x36,
    "alt": 0x38, "altleft": 0x38, "space": 0x39, "capslock": 0x3A,
    "f1": 0x3B, "f2": 0x3C, "f3": 0x3D, "f4": 0x3E, "f5": 0x3F, "f6": 0x40, "f7": 0x41, "f8": 0x42,
    "f9": 0x43, "f10": 0x44, "f11": 0x57, "f12": 0x58,
    # (codigo, extendida)
    "up": (0x48, True), "down": (0x50, True), "left": (0x4B, True), "right": (0x4D, True),
    "insert": (0x52, True), "delete": (0x53, True), "del": (0x53, True), "home": (0x47, True),
    "end": (0x4F, True), "pageup": (0x49, True), "pagedown": (0x51, True),
    "ctrlright": (0x1D, True), "altright": (0x38, True),
}
for _i, _c in enumerate("1234567890"):
    SCANCODES[_c] = 0x02 + _i
for _fila, _inicio in (("qwertyuiop", 0x10), ("asdfghjkl", 0x1E), ("zxcvbnm", 0x2C)):
    for _i, _c in enumerate(_fila):
        SCANCODES[_c] = _inicio + _i

if _WIN:
    import ctypes

    class _KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort), ("dwFlags", ctypes.c_ulong),
                    ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.c_size_t)]

    class _MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                    ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong), ("dwExtraInfo", ctypes.c_size_t)]

    class _HARDWAREINPUT(ctypes.Structure):
        _fields_ = [("uMsg", ctypes.c_ulong), ("wParamL", ctypes.c_ushort), ("wParamH", ctypes.c_ushort)]

    class _UNION(ctypes.Union):
        _fields_ = [("ki", _KEYBDINPUT), ("mi", _MOUSEINPUT), ("hi", _HARDWAREINPUT)]

    class _INPUT(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("u", _UNION)]

    def _enviar(inp):
        ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(_INPUT))

_metodo_tecla = {}  # tecla -> "scan" | "vk", para soltarla igual que se pulso


def es_directa(k):
    return _WIN and TECLAS_DIRECTAS and k in SCANCODES


def tecla_abajo(k, directo=False):
    if directo and es_directa(k):
        codigo = SCANCODES[k]
        cod, ext = codigo if isinstance(codigo, tuple) else (codigo, False)
        _enviar(_INPUT(type=1, u=_UNION(ki=_KEYBDINPUT(0, cod, 0x0008 | (0x0001 if ext else 0), 0, 0))))
        _metodo_tecla[k] = "scan"
    else:
        pyautogui.keyDown(k)
        _metodo_tecla[k] = "vk"


def tecla_arriba(k):
    if _metodo_tecla.pop(k, "vk") == "scan":
        codigo = SCANCODES[k]
        cod, ext = codigo if isinstance(codigo, tuple) else (codigo, False)
        _enviar(_INPUT(type=1, u=_UNION(ki=_KEYBDINPUT(0, cod, 0x0008 | 0x0002 | (0x0001 if ext else 0), 0, 0))))
    else:
        pyautogui.keyUp(k)


_BOTONES = {"left": (0x0002, 0x0004), "right": (0x0008, 0x0010), "middle": (0x0020, 0x0040)}


def boton_abajo(boton, directo=False):
    if directo and _WIN:
        _enviar(_INPUT(type=0, u=_UNION(mi=_MOUSEINPUT(0, 0, 0, _BOTONES[boton][0], 0, 0))))
    else:
        pyautogui.mouseDown(button=boton)


def boton_arriba(boton, directo=False):
    if directo and _WIN:
        _enviar(_INPUT(type=0, u=_UNION(mi=_MOUSEINPUT(0, 0, 0, _BOTONES[boton][1], 0, 0))))
    else:
        pyautogui.mouseUp(button=boton)


def mover_relativo(dx, dy):
    """Mueve el mouse por desplazamiento (lo que leen los juegos 3D con el cursor bloqueado)."""
    if not (dx or dy):
        return
    if _WIN:
        _enviar(_INPUT(type=0, u=_UNION(mi=_MOUSEINPUT(int(dx), int(dy), 0, 0x0001, 0, 0))))
    else:
        pyautogui.moveRel(int(dx), int(dy))


# ============================ UTILIDADES ============================
def _d(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _ang(a, b, c):
    """Angulo en b (grados). 180 = recto."""
    v1, v2 = (a[0] - b[0], a[1] - b[1]), (c[0] - b[0], c[1] - b[1])
    n = math.hypot(*v1) * math.hypot(*v2)
    if n == 0:
        return 180.0
    return math.degrees(math.acos(max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / n))))


def partir(teclas):
    return ["+"] if teclas == "+" else teclas.split("+")


class FiltroUnEuro:
    """Filtro anti-temblor: suave cuando la mano esta quieta, rapido cuando se mueve."""

    def __init__(self, min_cutoff, beta, d_cutoff=1.0):
        self.min_cutoff, self.beta, self.d_cutoff = min_cutoff, beta, d_cutoff
        self.x = None
        self.dx = 0.0
        self.t = None

    @staticmethod
    def _alpha(cutoff, dt):
        tau = 1.0 / (2 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def __call__(self, x, t):
        if self.x is None:
            self.x, self.t = x, t
            return x
        dt = max(t - self.t, 1e-3)
        a_d = self._alpha(self.d_cutoff, dt)
        self.dx = a_d * (x - self.x) / dt + (1 - a_d) * self.dx
        a = self._alpha(self.min_cutoff + self.beta * abs(self.dx), dt)
        self.x = a * x + (1 - a) * self.x
        self.t = t
        return self.x


# ============================ DETECCION ============================
class DetectorManos:
    """Funciona con MediaPipe antiguo (mp.solutions) y nuevo (API tasks)."""

    def __init__(self):
        self.ts = 0
        if hasattr(mp, "solutions"):
            self.modo = "solutions"
            self.det = mp.solutions.hands.Hands(
                static_image_mode=False, max_num_hands=2, model_complexity=COMPLEJIDAD_MODELO,
                min_detection_confidence=CONF_DETECCION, min_tracking_confidence=CONF_SEGUIMIENTO)
        else:
            from mediapipe.tasks import python as mp_python
            from mediapipe.tasks.python import vision

            if not os.path.exists(RUTA_MODELO):
                print("Descargando el modelo de mano (solo la primera vez)...")
                try:
                    urllib.request.urlretrieve(URL_MODELO, RUTA_MODELO)
                except Exception as e:
                    raise SystemExit(
                        f"No se pudo descargar el modelo ({e}).\nDescargalo a mano desde:\n{URL_MODELO}\n"
                        f"y guardalo como: {RUTA_MODELO}")
            self.modo = "tasks"
            opciones = vision.HandLandmarkerOptions(
                base_options=mp_python.BaseOptions(model_asset_path=RUTA_MODELO),
                running_mode=vision.RunningMode.VIDEO, num_hands=2,
                min_hand_detection_confidence=CONF_DETECCION,
                min_hand_presence_confidence=CONF_DETECCION,
                min_tracking_confidence=CONF_SEGUIMIENTO)
            self.det = vision.HandLandmarker.create_from_options(opciones)

    def detectar(self, frame_bgr):
        """Devuelve lista de (21 puntos en pixeles, etiqueta 'Left'/'Right')."""
        h, w = frame_bgr.shape[:2]
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        salida = []
        if self.modo == "solutions":
            res = self.det.process(rgb)
            if res.multi_hand_landmarks:
                for marcas, lado in zip(res.multi_hand_landmarks, res.multi_handedness):
                    salida.append(([(p.x * w, p.y * h) for p in marcas.landmark], lado.classification[0].label))
        else:
            self.ts = max(int(time.time() * 1000), self.ts + 1)
            res = self.det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), self.ts)
            for marcas, lado in zip(res.hand_landmarks or [], res.handedness or []):
                salida.append(([(p.x * w, p.y * h) for p in marcas], lado[0].category_name))
        return salida


class Mano:
    """Geometria de una mano: tamano, palma, dedos estirados/doblados, pinzas."""

    def __init__(self, pts, etiqueta=""):
        p = self.p = pts
        self.etiqueta = etiqueta
        # tamano robusto a la inclinacion: el mayor entre largo y ancho de la palma
        self.tam = max(_d(p[0], p[9]), _d(p[5], p[17]) / 0.8, 1.0)
        ids = (0, 5, 9, 13, 17)
        self.palma = (sum(p[i][0] for i in ids) / 5, sum(p[i][1] for i in ids) / 5)
        self.ext, self.plegado = {}, {}
        for n, (mcp, pip, _dip, tip) in DEDOS.items():
            recto = _ang(p[mcp], p[pip], p[tip]) > 140
            self.ext[n] = recto and _d(p[tip], p[0]) > _d(p[pip], p[0]) * 1.1
            self.plegado[n] = _d(p[tip], p[mcp]) / self.tam < 0.5
        self.pulgar = _d(p[4], p[5]) / self.tam > 0.5 and _ang(p[2], p[3], p[4]) > 140
        self.ratio = {n: _d(p[4], p[DEDOS[n][3]]) / self.tam for n in ("indice", "medio", "anular")}
        self.punto_pinza = ((p[4][0] + p[8][0]) / 2, (p[4][1] + p[8][1]) / 2)

    def n_estirados(self):
        return sum(self.ext.values())


def clasificar(m, pinza_actual=None, pinza_off=PINZA_OFF):
    """Devuelve el gesto 'crudo' de la mano en este frame."""
    # 1) si ya habia una pinza, se mantiene hasta que se abra bastante (histeresis)
    if pinza_actual and m.ratio[pinza_actual] < pinza_off:
        return "PINZA_" + pinza_actual.upper()
    # 2) puno y pulgares (los 4 dedos doblados)
    if all(m.plegado.values()):
        y4 = m.p[4][1]
        otros = [m.p[i][1] for i in range(21) if i not in (2, 3, 4)]
        if y4 < min(otros) - 0.1 * m.tam:
            return "PULGAR_ARRIBA"
        if y4 > max(otros) + 0.1 * m.tam:
            return "PULGAR_ABAJO"
        return "PUNO"
    # 3) pinzas: solo cuentan dedos que no esten metidos en la palma
    cand = [(m.ratio[n], n) for n in ("indice", "medio", "anular") if not m.plegado[n] and m.ratio[n] < PINZA_ON]
    if cand:
        return "PINZA_" + min(cand)[1].upper()
    # 4) dedos levantados
    e = m.ext
    if all(e.values()):
        return "PALMA" if m.pulgar else "CUATRO"
    if m.pulgar and e["menique"] and not (e["indice"] or e["medio"] or e["anular"]):
        return "SHAKA"
    if e["indice"] and e["medio"] and e["anular"] and not e["menique"]:
        return "TRES"
    if e["indice"] and e["medio"] and not e["anular"] and not e["menique"]:
        return "DOS"
    if e["indice"] and not e["medio"] and not e["anular"] and not e["menique"]:
        return "INDICE"
    return "NINGUNO"


class Estabilizador:
    """Solo acepta un gesto nuevo si se repite varios frames seguidos."""

    def __init__(self):
        self.estable, self.cand, self.n = "NINGUNO", None, 0

    def actualizar(self, g, frames_pinza=2):
        if g == self.estable:
            self.cand, self.n = None, 0
            return g
        if g == self.cand:
            self.n += 1
        else:
            self.cand, self.n = g, 1
        necesarios = frames_pinza if ("PINZA" in g or "PINZA" in self.estable) else FRAMES_ESTABLE
        if self.n >= necesarios:
            self.estable, self.cand, self.n = g, None, 0
        return self.estable

    def reiniciar(self):
        self.estable, self.cand, self.n = "NINGUNO", None, 0


# ============================ APLICACION ============================
class App:
    def __init__(self):
        self.sw, self.sh = pyautogui.size()
        self.det = DetectorManos()
        self.fx = FiltroUnEuro(FILTRO_MIN_CUTOFF, FILTRO_BETA)
        self.fy = FiltroUnEuro(FILTRO_MIN_CUTOFF, FILTRO_BETA)
        self.est_p, self.est_s = Estabilizador(), Estabilizador()
        self.perfil, self.auto, self.t_ventana = "general", True, 0.0
        self.pausado = False
        self.hist_cursor = deque(maxlen=40)
        self.ultimo_mov = (-1, -1)
        # mano principal
        self.g, self.g_t0, self.g_disparado, self.t_rep = "NINGUNO", 0.0, False, 0.0
        self.pinza = None
        self.scroll_ref, self.scroll_acum, self.vol_ref = None, 0.0, None
        self.hist_palma = deque()
        self.t_swipe = 0.0
        self.teclas_gesto = []
        # mano secundaria
        self.gs, self.gs_t0, self.gs_disparado, self.teclas_mod = "NINGUNO", 0.0, False, []
        # perfil juego: joystick de la mano izquierda y mouse relativo
        self.teclas_joy = set()
        self.joy_centro, self.joy_t0 = None, None
        self.rel_prev, self.rel_acum = None, [0.0, 0.0]
        # dos manos y seguimiento de roles
        self.dm = None
        self.t_aplauso, self.aplauso_listo = 0.0, True
        self.t_pausa0, self.pausa_hecha = None, False
        self.t_vista_p = self.t_vista_s = 0.0
        self.ult_palma_p = self.ult_palma_s = None
        self.etiqueta_principal = "Right" if MANO_PRINCIPAL == "derecha" else "Left"
        self.pendientes = []
        self.msg, self.t_msg = "", 0.0
        self.progreso = None
        self.ayuda, self.encima = True, True

    # ---------- utilidades ----------
    def P(self, clave):
        return PERFILES[self.perfil].get(clave)

    def avisar(self, texto):
        self.msg, self.t_msg = texto, time.time()
        print(f"[{PERFILES[self.perfil]['nombre']}] {texto}")

    def kd(self, k):
        tecla_abajo(k, bool(self.P("directo")))

    def ku(self, k):
        tecla_arriba(k)

    def bd(self, boton):
        boton_abajo(boton, bool(self.P("directo")))

    def bu(self, boton):
        boton_arriba(boton, bool(self.P("directo")))

    def presionar(self, ks):
        """Pulsa una tecla o combinacion (ctrl+c)."""
        if self.P("directo") and all(es_directa(k) for k in ks):
            for k in ks:
                self.kd(k)
            for k in reversed(ks):
                self.ku(k)
        elif len(ks) > 1:
            pyautogui.hotkey(*ks)
        else:
            pyautogui.press(ks[0])

    def mapear(self, palma, w, h):
        """Posicion en pantalla SIN limitar a los bordes (el mouse relativo la necesita asi)."""
        nx = (palma[0] / w - ZONA_X[0]) / (ZONA_X[1] - ZONA_X[0])
        ny = (palma[1] / h - ZONA_Y[0]) / (ZONA_Y[1] - ZONA_Y[0])
        return nx * (self.sw - 1), ny * (self.sh - 1)

    def limitar(self, x, y):
        return min(max(x, 0), self.sw - 1), min(max(y, 0), self.sh - 1)

    def pos_hace(self, segundos):
        if not self.hist_cursor:
            return pyautogui.position()
        limite = time.time() - segundos
        for t, x, y in reversed(self.hist_cursor):
            if t <= limite:
                return int(x), int(y)
        _, x, y = self.hist_cursor[0]
        return int(x), int(y)

    def mover(self, x, y):
        x, y = int(x), int(y)
        if abs(x - self.ultimo_mov[0]) >= 1 or abs(y - self.ultimo_mov[1]) >= 1:
            pyautogui.moveTo(x, y)
            self.ultimo_mov = (x, y)

    def ejecutar(self, accion, desc=""):
        if not accion:
            return
        if accion == "@clic":
            pyautogui.click()
        elif accion == "@clic_der":
            pyautogui.rightClick()
        elif accion == "@doble_clic":
            pyautogui.doubleClick()
        elif accion == "@doble_clic_der":
            pyautogui.doubleClick(button="right")
        elif accion == "@scroll_arriba":
            pyautogui.scroll(2 * UNIDAD_SCROLL)
        elif accion == "@scroll_abajo":
            pyautogui.scroll(-2 * UNIDAD_SCROLL)
        elif accion == "@captura":
            os.makedirs("capturas", exist_ok=True)
            ruta = os.path.join("capturas", time.strftime("captura_%Y%m%d_%H%M%S.png"))
            pyautogui.screenshot().save(ruta)
            desc = f"Captura guardada: {ruta}"
        elif accion.startswith("@pulso:"):
            _, teclas, seg = accion.split(":")
            ks = partir(teclas)
            for k in ks:
                self.kd(k)
            self.pendientes.append((time.time() + float(seg), ks))
        elif accion.startswith("@arrastre:"):
            _, boton, mod, dx, dy = accion.split(":")
            x, y = pyautogui.position()
            if mod:
                self.kd(mod)
            pyautogui.mouseDown(button=boton)
            pyautogui.moveRel(int(dx), int(dy), duration=0.15)
            pyautogui.mouseUp(button=boton)
            if mod:
                self.ku(mod)
            pyautogui.moveTo(x, y)
        elif accion == "@siguiente_perfil":
            i = (ORDEN_PERFILES.index(self.perfil) + 1) % len(ORDEN_PERFILES)
            self.cambiar_perfil(ORDEN_PERFILES[i], manual=True)
            return
        elif accion.startswith("@"):
            return
        else:
            self.presionar(partir(accion))
        if desc:
            self.avisar(desc)

    def accion_perfil(self, clave):
        a = self.P(clave)
        if a:
            self.ejecutar(a[0], a[1])

    # ---------- soltar todo (seguridad) ----------
    def soltar_principal(self):
        if self.pinza and self.pinza["arrastrando"]:
            self.bu(self.pinza["boton"])
            if self.pinza["mod"]:
                self.ku(self.pinza["mod"])
        self.pinza = None
        for k in reversed(self.teclas_gesto):
            self.ku(k)
        self.teclas_gesto = []
        self.g, self.g_disparado = "NINGUNO", False
        self.scroll_ref = self.vol_ref = None
        self.hist_palma.clear()
        self.est_p.reiniciar()

    def soltar_secundaria(self):
        for k in reversed(self.teclas_mod):
            self.ku(k)
        self.teclas_mod = []
        for k in self.teclas_joy:
            self.ku(k)
        self.teclas_joy = set()
        self.joy_centro = self.joy_t0 = None  # al volver, el joystick se centra de nuevo
        self.gs, self.gs_disparado = "NINGUNO", False
        self.est_s.reiniciar()

    def soltar_todo(self):
        self.soltar_principal()
        self.soltar_secundaria()
        for _, ks in self.pendientes:
            for k in reversed(ks):
                self.ku(k)
        self.pendientes = []
        self.dm = None

    def soltar_pendientes(self, ahora):
        quedan = []
        for t, ks in self.pendientes:
            if ahora >= t:
                for k in reversed(ks):
                    self.ku(k)
            else:
                quedan.append((t, ks))
        self.pendientes = quedan

    # ---------- perfiles ----------
    def cambiar_perfil(self, nuevo, manual=False):
        self.soltar_todo()
        self.perfil = nuevo
        if manual:
            self.auto = False
        self.avisar(f"Perfil: {PERFILES[nuevo]['nombre']}" + (" (manual, [A] = automatico)" if manual else ""))

    def actualizar_perfil(self, ahora):
        if not self.auto or gw is None or ahora - self.t_ventana < 0.7:
            return
        self.t_ventana = ahora
        try:
            v = gw.getActiveWindow()
            titulo = (v.title if v else "").lower()
        except Exception:
            return
        if not titulo or VENTANA.lower() in titulo:
            return
        nuevo = "general"
        for clave, perf in PERFILES.items():
            if any(s in titulo for s in perf["ventana"]):
                nuevo = clave
                break
        if nuevo != self.perfil:
            self.cambiar_perfil(nuevo)

    # ---------- mano principal ----------
    def entrar_gesto(self, g, m, ahora):
        if g.startswith("PINZA"):
            dedo = g.split("_")[1].lower()
            self.pinza = {"dedo": dedo, "cfg": self.P("pinza_" + dedo) or {}, "t0": ahora,
                          "pos": self.pos_hace(RETRASO_CLIC), "palma0": m.palma,
                          "arrastrando": False, "largo": False, "boton": None, "mod": None}
            cfg = self.pinza["cfg"]
            if cfg.get("gatillo"):
                # pulsa el boton YA (sin esperar a soltar la pinza): disparo inmediato
                boton, desc = cfg["gatillo"]
                self.bd(boton)
                self.pinza.update(arrastrando=True, boton=boton)
                self.avisar(desc)
            elif cfg.get("rafaga"):
                boton, desc = cfg["rafaga"]
                self.bd(boton)
                self.bu(boton)
                self.pinza.update(largo=True, rafaga=boton, t_clic=ahora)
                self.avisar(desc)
        elif g == "DOS" and self.P("dos"):
            self.scroll_ref, self.scroll_acum = m.palma[1], 0.0
        elif g == "SHAKA":
            self.vol_ref = m.palma[1]
        elif g in ("PULGAR_ARRIBA", "PULGAR_ABAJO"):
            a = self.P(g.lower())
            if a and a[0].startswith("@sostener:"):
                self.teclas_gesto = partir(a[0].split(":", 1)[1])
                for k in self.teclas_gesto:
                    self.kd(k)
                self.avisar(a[1])
            elif a and a[0] != "@siguiente_perfil":
                self.ejecutar(a[0], a[1])
                self.t_rep = ahora

    def salir_gesto(self, g):
        if g.startswith("PINZA") and self.pinza:
            p = self.pinza
            if p["arrastrando"]:
                self.bu(p["boton"])
                if p["mod"]:
                    self.ku(p["mod"])
            elif not p["largo"]:
                tap = p["cfg"].get("tap")
                if tap:
                    relativo = self.P("mouse_relativo")
                    if not relativo and (tap[0].startswith("@clic") or tap[0].startswith("@doble")):
                        self.mover(*p["pos"])
                    self.ejecutar(*tap)
            self.pinza = None
        for k in reversed(self.teclas_gesto):
            self.ku(k)
        self.teclas_gesto = []
        self.scroll_ref = self.vol_ref = None

    def accion_mantenida(self, clave, tiempo, sostenido, texto):
        if self.g_disparado:
            return
        a = self.P(clave)
        if not a:
            return
        self.progreso = (sostenido / tiempo, f"{texto}: {a[1]}")
        if sostenido >= tiempo:
            self.ejecutar(a[0], a[1])
            self.g_disparado = True

    def paso_principal(self, m, g, ahora, dt, w, h):
        tx, ty = self.mapear(m.palma, w, h)
        rx, ry = self.fx(tx, ahora), self.fy(ty, ahora)  # sin limitar (para el mouse relativo)
        sx, sy = self.limitar(rx, ry)
        self.hist_cursor.append((ahora, sx, sy))
        relativo = self.P("mouse_relativo")

        # deslizar (swipe) con la mano abierta
        if m.n_estirados() >= 3:
            self.hist_palma.append((ahora, m.palma[0] / w, m.palma[1] / h))
            while self.hist_palma and ahora - self.hist_palma[0][0] > SWIPE_TIEMPO:
                self.hist_palma.popleft()
        else:
            self.hist_palma.clear()
        if len(self.hist_palma) >= 3 and ahora - self.t_swipe > SWIPE_ESPERA:
            _, x0, y0 = self.hist_palma[0]
            _, x1, y1 = self.hist_palma[-1]
            dx, dy = x1 - x0, y1 - y0
            if abs(dx) > SWIPE_DIST and abs(dy) < 0.6 * abs(dx):
                self.accion_perfil("deslizar_izq" if dx < 0 else "deslizar_der")
                self.t_swipe = ahora
                self.hist_palma.clear()
                self.g_disparado = True  # no confundir con "palma quieta"

        if g != self.g:
            self.salir_gesto(self.g)
            self.g, self.g_t0, self.g_disparado = g, ahora, False
            self.entrar_gesto(g, m, ahora)
        sostenido = ahora - self.g_t0
        mover = False

        if g == "INDICE":
            mover = True
        elif g.startswith("PINZA") and self.pinza and self.pinza.get("rafaga"):
            p = self.pinza
            # la camara va a ~30 fps: si toca mas de un clic en este frame, se hacen todos (maximo 3)
            pendientes = min(int((ahora - p["t_clic"]) * RAFAGA_CPS), 3)
            for _ in range(pendientes):
                self.bd(p["rafaga"])
                self.bu(p["rafaga"])
            if pendientes:
                p["t_clic"] = max(p["t_clic"] + pendientes / RAFAGA_CPS, ahora - 1.0 / RAFAGA_CPS)
            mover = True  # se puede apuntar mientras dispara
        elif g.startswith("PINZA") and self.pinza:
            p = self.pinza
            mant = p["cfg"].get("mantener")
            if not p["arrastrando"]:
                movido = _d(m.palma, p["palma0"]) / w > MOV_INICIO_ARRASTRE
                if mant and (sostenido > T_MANTENER_PINZA or movido):
                    (boton, mod), desc = mant
                    if not relativo:
                        self.mover(*p["pos"])
                    if mod:
                        self.kd(mod)
                    self.bd(boton)
                    p.update(arrastrando=True, boton=boton, mod=mod)
                    self.avisar(desc)
                elif not mant and sostenido > T_MANTENER_PINZA:
                    p["largo"] = True
            mover = p["arrastrando"]
        elif g == "DOS" and self.scroll_ref is not None:
            dy = (self.scroll_ref - m.palma[1]) / h
            if abs(dy) > SCROLL_ZONA_MUERTA:
                fuerza = min(1.0, (abs(dy) - SCROLL_ZONA_MUERTA) / 0.15)
                self.scroll_acum += math.copysign(fuerza * SCROLL_VEL * dt, dy)
                n = int(self.scroll_acum)
                if n:
                    pyautogui.scroll(n * UNIDAD_SCROLL)
                    self.scroll_acum -= n
        elif g == "SHAKA":
            a = self.P("shaka")
            if a and a[0] == "@volumen" and self.vol_ref is not None:
                paso = VOLUMEN_PASO * h
                if m.palma[1] < self.vol_ref - paso:
                    pyautogui.press("volumeup", presses=2)
                    self.vol_ref = m.palma[1]
                    self.avisar("Volumen +")
                elif m.palma[1] > self.vol_ref + paso:
                    pyautogui.press("volumedown", presses=2)
                    self.vol_ref = m.palma[1]
                    self.avisar("Volumen -")
            else:
                cambia = a and a[0] == "@siguiente_perfil"
                self.accion_mantenida("shaka", T_PERFIL_JUEGO if cambia else T_GESTO, sostenido, "Shaka")
        elif g == "TRES":
            self.accion_mantenida("tres", T_GESTO, sostenido, "3 dedos")
        elif g == "PUNO":
            self.accion_mantenida("puno", T_GESTO, sostenido, "Puno")
        elif g in ("PULGAR_ARRIBA", "PULGAR_ABAJO"):
            a = self.P(g.lower())
            if a and a[0] == "@siguiente_perfil":
                self.accion_mantenida(g.lower(), T_PERFIL_JUEGO, sostenido, "Pulgar")
            elif a and not a[0].startswith("@sostener:") and ahora - self.t_rep > T_REPETIR:
                self.ejecutar(a[0], a[1])
                self.t_rep = ahora
        elif g in ("PALMA", "CUATRO"):
            if len(self.hist_palma) >= 2:
                xs = [x for _, x, _ in self.hist_palma]
                if max(xs) - min(xs) > 0.03:  # se esta moviendo: reinicia la cuenta
                    self.g_t0 = ahora
                    sostenido = 0.0
            self.accion_mantenida("palma", T_PALMA, sostenido, "Palma")

        if not mover:
            self.rel_prev = None  # como levantar el mouse: la mano se puede recolocar
        elif relativo:
            # mueve el mouse lo mismo que se movio la mano (lo que necesitan los juegos 3D)
            if self.rel_prev is not None:
                self.rel_acum[0] += (rx - self.rel_prev[0]) * SENS_JUEGO
                self.rel_acum[1] += (ry - self.rel_prev[1]) * SENS_JUEGO
                ix, iy = int(self.rel_acum[0]), int(self.rel_acum[1])
                mover_relativo(ix, iy)
                self.rel_acum[0] -= ix
                self.rel_acum[1] -= iy
            self.rel_prev = (rx, ry)
        else:
            self.mover(sx, sy)

    # ---------- mano secundaria ----------
    def siguiente_perfil(self, ahora):
        i = (ORDEN_PERFILES.index(self.perfil) + 1) % len(ORDEN_PERFILES)
        self.cambiar_perfil(ORDEN_PERFILES[i], manual=True)
        self.gs = "CUATRO"  # para que no vuelva a cambiar mientras sigan los 4 dedos
        self.gs_t0, self.gs_disparado = ahora, True

    def paso_teclado_izq(self, m, g, ahora):
        """Perfil juego: la mano izquierda es teclado (joystick W/A/S/D + gestos con teclas)."""
        cfg = self.P("teclado_izq")

        # --- joystick: la posicion de la mano respecto al centro pulsa W/A/S/D ---
        if self.joy_centro is None:
            if self.joy_t0 is None:
                self.joy_t0 = ahora
            self.progreso = ((ahora - self.joy_t0) / JOY_T_CENTRAR, "Centrando joystick")
            if ahora - self.joy_t0 >= JOY_T_CENTRAR:
                self.joy_centro = m.palma
                self.avisar("Joystick centrado")
        objetivo = set()
        if self.joy_centro is not None:
            dx = (m.palma[0] - self.joy_centro[0]) / m.tam
            dy = (m.palma[1] - self.joy_centro[1]) / m.tam
            j = cfg["joystick"]
            for tecla, valor in ((j.get("arriba"), -dy), (j.get("abajo"), dy),
                                 (j.get("izquierda"), -dx), (j.get("derecha"), dx)):
                # histeresis: cuesta mas pulsar que mantener, asi no "parpadea" en el borde
                if tecla and valor > (JOY_OFF if tecla in self.teclas_joy else JOY_ON):
                    objetivo.add(tecla)
        for k in self.teclas_joy - objetivo:
            self.ku(k)
        for k in objetivo - self.teclas_joy:
            self.kd(k)
        self.teclas_joy = objetivo

        # --- gestos de la mano: teclas extra ---
        gestos = cfg.get("gestos", {})
        if g != self.gs:
            for k in reversed(self.teclas_mod):
                self.ku(k)
            self.teclas_mod = []
            self.gs, self.gs_t0, self.gs_disparado = g, ahora, False
            a = gestos.get(g)
            if a:
                teclas, desc, modo = a
                if modo == "mantener":
                    self.teclas_mod = partir(teclas)
                    for k in self.teclas_mod:
                        self.kd(k)
                    self.avisar(desc)
                else:
                    self.ejecutar(teclas, desc)

    def paso_secundaria(self, m, g, ahora):
        if self.P("teclado_izq"):
            self.paso_teclado_izq(m, g, ahora)
            return
        if g != self.gs:
            for k in reversed(self.teclas_mod):
                self.ku(k)
            self.teclas_mod = []
            self.gs, self.gs_t0, self.gs_disparado = g, ahora, False
            if g == "PUNO":
                a = self.P("izq_puno")
                if a:
                    self.teclas_mod = partir(a[0])
                    for k in self.teclas_mod:
                        self.kd(k)
                    self.avisar(a[1])
        t = ahora - self.gs_t0
        mapa = {"INDICE": ("izq_1", "Izq 1 dedo"), "DOS": ("izq_2", "Izq 2 dedos"), "TRES": ("izq_3", "Izq 3 dedos")}
        if self.gs_disparado:
            return
        if g in mapa:
            clave, texto = mapa[g]
            a = self.P(clave)
            if a:
                self.progreso = (t / T_IZQ, f"{texto}: {a[1]}")
                if t >= T_IZQ:
                    self.ejecutar(a[0], a[1])
                    self.gs_disparado = True
        elif g == "CUATRO":
            self.progreso = (t / T_IZQ_PERFIL, "Cambiar perfil")
            if t >= T_IZQ_PERFIL:
                self.siguiente_perfil(ahora)

    # ---------- dos manos ----------
    def paso_dos_manos(self, mp_, ms, gp, gs, ahora, crudos=("", "")):
        """Devuelve True si las dos manos estan haciendo un gesto conjunto."""
        sep = _d(mp_.palma, ms.palma) / ((mp_.tam + ms.tam) / 2)

        # zoom / rotar con pinza en ambas manos (solo si el perfil lo usa: en juegos cada mano va por su lado)
        usa_2m = self.P("zoom_2m") or self.P("rotar_2m")
        if usa_2m and gp == "PINZA_INDICE" and gs == "PINZA_INDICE":
            a, b = mp_.punto_pinza, ms.punto_pinza
            d = _d(a, b)
            ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            if self.dm is None:
                if self.pinza and self.pinza["arrastrando"]:
                    self.bu(self.pinza["boton"])
                    if self.pinza["mod"]:
                        self.ku(self.pinza["mod"])
                self.pinza = None  # cancela el clic de la pinza
                self.salir_gesto(self.g)
                self.g, self.g_t0 = "PINZA_INDICE", ahora
                for k in reversed(self.teclas_mod):
                    self.ku(k)
                self.teclas_mod = []
                self.gs = "PINZA_INDICE"
                self.dm = {"d": d, "ang": ang}
                self.avisar("Modo dos manos")
            elif crudos[0] != "PINZA_INDICE" or crudos[1] != "PINZA_INDICE":
                pass  # una mano esta soltando: no medir (evita un zoom falso)
            else:
                zoom, rot = self.P("zoom_2m"), self.P("rotar_2m")
                r = d / max(self.dm["d"], 1)
                if zoom and r > 1 + ZOOM_2M_PASO:
                    self.ejecutar(zoom[0][0], zoom[1] + " +")
                    self.dm["d"] = d
                elif zoom and r < 1 - ZOOM_2M_PASO:
                    self.ejecutar(zoom[0][1], zoom[1] + " -")
                    self.dm["d"] = d
                da = (ang - self.dm["ang"] + 180) % 360 - 180
                if rot and abs(da) > ROT_2M_PASO:
                    self.ejecutar(rot[0][1] if da > 0 else rot[0][0], rot[1])
                    self.dm["ang"] = ang
                elif not rot:
                    self.dm["ang"] = ang
            return True
        self.dm = None

        # pausa: ambas palmas abiertas y separadas
        if gp in ("PALMA", "CUATRO") and gs in ("PALMA", "CUATRO") and sep > 2.0:
            if self.t_pausa0 is None:
                self.t_pausa0 = ahora
            if not self.pausa_hecha:
                self.progreso = ((ahora - self.t_pausa0) / T_PAUSA, "Pausa / reanudar")
                if ahora - self.t_pausa0 >= T_PAUSA:
                    self.alternar_pausa()
                    self.pausa_hecha = True
            return True
        self.t_pausa0, self.pausa_hecha = None, False

        # aplauso: juntar las manos
        if sep > 2.0:
            self.aplauso_listo = True
        if (self.P("aplauso") and not self.pausado and self.aplauso_listo and sep < APLAUSO_DIST
                and "PINZA" not in gp and "PINZA" not in gs and ahora - self.t_aplauso > 1.5):
            self.accion_perfil("aplauso")
            self.t_aplauso, self.aplauso_listo = ahora, False
            return True
        return False

    def alternar_pausa(self):
        self.pausado = not self.pausado
        self.soltar_todo()
        self.avisar("PAUSADO" if self.pausado else "Reanudado")

    # ---------- asignar roles ----------
    def asignar(self, manos, ahora):
        if len(manos) >= 2:
            manos = sorted(manos[:2], key=lambda m: m.palma[0])  # izquierda -> derecha (imagen espejo)
            principal, secundaria = (manos[1], manos[0]) if MANO_PRINCIPAL == "derecha" else (manos[0], manos[1])
            if principal.etiqueta and principal.etiqueta != secundaria.etiqueta:
                self.etiqueta_principal = principal.etiqueta  # auto-calibracion de la etiqueta
            return principal, secundaria
        if len(manos) == 1:
            m = manos[0]
            if self.ult_palma_p and ahora - self.t_vista_p < 0.5 and _d(m.palma, self.ult_palma_p) < 1.5 * m.tam:
                return m, None
            if self.ult_palma_s and ahora - self.t_vista_s < 0.5 and _d(m.palma, self.ult_palma_s) < 1.5 * m.tam:
                return None, m
            return (m, None) if m.etiqueta in ("", self.etiqueta_principal) else (None, m)
        return None, None

    # ---------- un frame ----------
    def procesar(self, frame, ahora, dt):
        h, w = frame.shape[:2]
        self.progreso = None
        self.soltar_pendientes(ahora)
        self.actualizar_perfil(ahora)
        manos = [Mano(p, e) for p, e in self.det.detectar(frame)]
        principal, secundaria = self.asignar(manos, ahora)
        if principal:
            self.t_vista_p, self.ult_palma_p = ahora, principal.palma
        if secundaria:
            self.t_vista_s, self.ult_palma_s = ahora, secundaria.palma

        dedo = self.g.split("_")[1].lower() if self.g.startswith("PINZA") else None
        rapida = bool(self.P("pinza_rapida"))
        off = PINZA_OFF_RAPIDA if rapida else PINZA_OFF
        fp = FRAMES_PINZA_RAPIDA if rapida else 2
        crudo_p = clasificar(principal, dedo, off) if principal else ""
        dedo_s = self.gs.split("_")[1].lower() if self.gs.startswith("PINZA") else None
        crudo_s = clasificar(secundaria, dedo_s, off) if secundaria else ""
        gp = self.est_p.actualizar(crudo_p, fp) if principal else None
        gs = self.est_s.actualizar(crudo_s, fp) if secundaria else None

        conjunto = False
        if principal and secundaria:
            conjunto = self.paso_dos_manos(principal, secundaria, gp, gs, ahora, (crudo_p, crudo_s))
        else:
            self.dm, self.t_pausa0, self.pausa_hecha = None, None, False

        if not self.pausado and not conjunto:
            if principal:
                self.paso_principal(principal, gp, ahora, dt, w, h)
            elif ahora - self.t_vista_p > T_PERDIDA and (self.g != "NINGUNO" or self.pinza):
                self.soltar_principal()
            if secundaria:
                self.paso_secundaria(secundaria, gs, ahora)
            elif ahora - self.t_vista_s > T_PERDIDA and (self.gs != "NINGUNO" or self.teclas_mod
                                                          or self.teclas_joy or self.joy_t0 is not None):
                self.soltar_secundaria()

        self.dibujar_manos(frame, principal, secundaria, gp, gs)

    # ---------- interfaz ----------
    def dibujar_manos(self, frame, principal, secundaria, gp, gs):
        h, w = frame.shape[:2]
        cv2.rectangle(frame, (int(ZONA_X[0] * w), int(ZONA_Y[0] * h)),
                      (int(ZONA_X[1] * w), int(ZONA_Y[1] * h)), (255, 0, 255), 1)
        for m, g, color, rol in ((principal, gp, (0, 255, 0), "DER"), (secundaria, gs, (255, 180, 0), "IZQ")):
            if not m:
                continue
            pts = [(int(x), int(y)) for x, y in m.p]
            for a, b in CONEXIONES:
                cv2.line(frame, pts[a], pts[b], color, 2)
            for p in pts:
                cv2.circle(frame, p, 3, (255, 255, 255), -1)
            cv2.circle(frame, (int(m.palma[0]), int(m.palma[1])), 7, color, -1)
            cv2.putText(frame, f"{rol}: {NOMBRES.get(g, g)}", (pts[0][0] - 50, pts[0][1] + 25),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA)
        if self.dm and principal and secundaria:
            a = tuple(int(v) for v in principal.punto_pinza)
            b = tuple(int(v) for v in secundaria.punto_pinza)
            cv2.line(frame, a, b, (0, 255, 255), 3)
        # joystick de la mano izquierda (perfil juego)
        if self.P("teclado_izq") and self.joy_centro and secundaria:
            c = (int(self.joy_centro[0]), int(self.joy_centro[1]))
            pal = (int(secundaria.palma[0]), int(secundaria.palma[1]))
            cv2.circle(frame, c, int(JOY_ON * secundaria.tam), (255, 180, 0), 2)
            cv2.circle(frame, c, 4, (255, 180, 0), -1)
            cv2.line(frame, c, pal, (0, 255, 255) if self.teclas_joy else (255, 180, 0), 2)
        if self.P("teclado_izq"):
            orden = ["w", "a", "s", "d"]
            activas = sorted(self.teclas_joy, key=lambda k: orden.index(k) if k in orden else 9) + self.teclas_mod
            if activas:
                cv2.putText(frame, " ".join(k.upper() for k in activas), (10, h - 45),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2, cv2.LINE_AA)

    def componer(self, frame, fps):
        h, w = frame.shape[:2]
        perf = PERFILES[self.perfil]
        estado = "PAUSADO" if self.pausado else perf["nombre"]
        cv2.rectangle(frame, (0, 0), (w, 34), (0, 0, 0), -1)
        cv2.putText(frame, estado, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                    (0, 0, 255) if self.pausado else (0, 255, 0), 2, cv2.LINE_AA)
        cv2.putText(frame, f"{'AUTO' if self.auto else 'MANUAL'}  FPS {int(fps)}", (w - 170, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
        if self.progreso:
            frac, texto = self.progreso
            cv2.rectangle(frame, (10, 44), (260, 58), (70, 70, 70), -1)
            cv2.rectangle(frame, (10, 44), (10 + int(250 * min(frac, 1)), 58), (0, 220, 255), -1)
            cv2.putText(frame, texto, (10, 76), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 220, 255), 1, cv2.LINE_AA)
        if self.msg and time.time() - self.t_msg < 2.5:
            cv2.rectangle(frame, (0, h - 34), (w, h), (0, 0, 0), -1)
            cv2.putText(frame, self.msg, (10, h - 11), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2, cv2.LINE_AA)
        if not self.ayuda:
            return frame

        panel = np.full((h, PANEL_ANCHO, 3), (32, 32, 32), np.uint8)

        def d(k):
            v = perf.get(k)
            if v and v[0] == "@siguiente_perfil":
                return f"{v[1]} {T_PERFIL_JUEGO:g}s"
            return v[1] if v else "-"

        def pz(k):
            v = perf.get(k) or {}
            if v.get("gatillo"):
                return f"{v['gatillo'][1]} (al instante)"
            if v.get("rafaga"):
                return f"{v['rafaga'][1]} {RAFAGA_CPS}/s"
            t = v["tap"][1] if v.get("tap") else "-"
            return t + (f" | mant: {v['mantener'][1]}" if v.get("mantener") else "")

        ti = perf.get("teclado_izq")
        if ti:
            j = ti["joystick"]
            seccion_izq = [("#", "MANO IZQUIERDA = TECLADO"),
                           ("Mover la mano", "/".join(j[k].upper() for k in ("arriba", "izquierda", "abajo", "derecha")
                                                      if j.get(k)))]
            for g_, (_t, desc, modo) in ti.get("gestos", {}).items():
                seccion_izq.append((NOMBRES.get(g_, g_), desc + (" (mantener)" if modo == "mantener" else "")))
            seccion_dos = [("Ambas palmas 1.2s", "Pausa / reanudar")]
        else:
            seccion_izq = [("#", "MANO IZQUIERDA"),
                           ("1 / 2 / 3 dedos", f"{d('izq_1')} / {d('izq_2')} / {d('izq_3')}"),
                           ("Puno", d("izq_puno")),
                           ("4 dedos 1s", "Cambiar perfil")]
            seccion_dos = [("Pinza ambas: abrir", d("zoom_2m")),
                           ("Pinza ambas: girar", d("rotar_2m")),
                           ("Juntar manos", d("aplauso")),
                           ("Ambas palmas 1.2s", "Pausa / reanudar")]

        lineas = [
            ("#", f"PERFIL {perf['nombre']}"),
            ("Indice arriba", "Mover camara (relativo)" if perf.get("mouse_relativo") else "Mover cursor"),
            ("Pulgar+indice", pz("pinza_indice")),
            ("Pulgar+medio", pz("pinza_medio")),
            ("Pulgar+anular", pz("pinza_anular")),
            ("2 dedos sube/baja", d("dos")),
            ("3 dedos 0.8s", d("tres")),
            ("Puno 0.8s", d("puno")),
            ("Palma quieta 1s", d("palma")),
            ("Shaka", d("shaka")),
            ("Pulgar arr / abj", f"{d('pulgar_arriba')} / {d('pulgar_abajo')}"),
            ("Deslizar izq / der", f"{d('deslizar_izq')} / {d('deslizar_der')}"),
            *seccion_izq,
            ("#", "DOS MANOS"),
            *seccion_dos,
            ("#", f"[1-{len(ORDEN_PERFILES)}] perfil [A] auto [P] pausa [H] ayuda [Q] salir"),
        ]
        paso = min(20, (h - 26) // len(lineas))  # se aprieta si hay muchas lineas
        y = 20
        for izq, der in lineas:
            if izq == "#":
                y += 3
                cv2.putText(panel, der, (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 220, 255), 1, cv2.LINE_AA)
            else:
                cv2.putText(panel, izq, (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1, cv2.LINE_AA)
                cv2.putText(panel, der[:38], (150, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1, cv2.LINE_AA)
            y += paso
        return np.hstack([frame, panel])

    # ---------- bucle principal ----------
    def correr(self):
        if os.name == "nt":
            cap = cv2.VideoCapture(CAMARA, cv2.CAP_DSHOW)
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        else:
            cap = cv2.VideoCapture(CAMARA)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_ANCHO)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_ALTO)
        cap.set(cv2.CAP_PROP_FPS, 30)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not cap.isOpened():
            raise SystemExit("No se pudo abrir la camara. Cierra otros programas que la usen o cambia CAMARA.")

        cv2.namedWindow(VENTANA, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(VENTANA, 800, 360)
        cv2.moveWindow(VENTANA, max(0, self.sw - 820), max(0, self.sh - 440))
        try:
            cv2.setWindowProperty(VENTANA, cv2.WND_PROP_TOPMOST, 1)
        except Exception:
            pass
        if gw is None or platform.system() != "Windows":
            print("Aviso: el cambio automatico de perfil solo funciona en Windows. Usa las teclas 1-4.")
        print(__doc__)

        t_prev = time.time()
        fps = 0.0
        try:
            while True:
                ok, frame = cap.read()
                if not ok:
                    print("No se pudo leer la camara.")
                    break
                frame = cv2.flip(frame, 1)
                ahora = time.time()
                dt = min(max(ahora - t_prev, 1e-3), 0.1)
                t_prev = ahora
                fps = 0.9 * fps + 0.1 / dt if fps else 1 / dt

                self.procesar(frame, ahora, dt)
                cv2.imshow(VENTANA, self.componer(frame, fps))

                tecla = cv2.waitKey(1) & 0xFF
                if tecla == ord("q"):
                    break
                elif tecla == ord("p"):
                    self.alternar_pausa()
                elif tecla == ord("a"):
                    self.auto = not self.auto
                    self.t_ventana = 0
                    self.avisar("Perfil automatico " + ("ON" if self.auto else "OFF"))
                elif tecla == ord("h"):
                    self.ayuda = not self.ayuda
                elif tecla == ord("t"):
                    self.encima = not self.encima
                    try:
                        cv2.setWindowProperty(VENTANA, cv2.WND_PROP_TOPMOST, 1 if self.encima else 0)
                    except Exception:
                        pass
                elif ord("1") <= tecla < ord("1") + len(ORDEN_PERFILES):
                    self.cambiar_perfil(ORDEN_PERFILES[tecla - ord("1")], manual=True)
        finally:
            self.soltar_todo()
            cap.release()
            cv2.destroyAllWindows()


if __name__ == "__main__":
    App().correr()
