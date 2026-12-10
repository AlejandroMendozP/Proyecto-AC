# Mouse con gestos PRO

Controla el ratón y el teclado de tu PC con las manos, usando solo la cámara web.
El programa reconoce gestos con **MediaPipe** y los convierte en movimientos del cursor, clics, scroll y atajos de teclado.

Detecta qué programa tienes abierto y cambia los gestos solo. Trae perfiles para:

- **General** (cualquier programa: navegador, escritorio, etc.)
- **Tinkercad**
- **Google Earth**
- **PowerPoint**

---

## Índice

1. [Requisitos](#requisitos)
2. [Instalación](#instalación)
3. [Cómo usarlo](#cómo-usarlo)
4. [Gestos](#gestos)
5. [Acciones de cada perfil](#acciones-de-cada-perfil)
6. [Teclas de la ventana](#teclas-de-la-ventana)
7. [La ventana de video](#la-ventana-de-video)
8. [Configuración](#configuración)
9. [Cómo funciona por dentro](#cómo-funciona-por-dentro)
10. [Crear o cambiar un perfil](#crear-o-cambiar-un-perfil)
11. [Problemas frecuentes](#problemas-frecuentes)

---

## Requisitos

- **Windows 10/11** (recomendado). En macOS y Linux también funciona, pero el cambio automático de perfil no: ahí se cambia con las teclas `1` a `4`.
- **Python 3.9 a 3.12** (las versiones que soporta MediaPipe).
- Una **cámara web**.
- Buena luz y un fondo sin demasiadas cosas ayudan mucho a la detección.

## Instalación

```bash
git clone https://github.com/AlejandroMendozP/Proyecto-AC
cd mouse

# crear y activar un entorno virtual
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# instalar dependencias
pip install -r requirements.txt
```

`requirements.txt` instala `mediapipe`, `pyautogui`, `pygetwindow` y `pillow`.
OpenCV (`cv2`) y NumPy llegan como dependencias de MediaPipe. Si te sale un error de que falta `cv2`, instálalo con `pip install opencv-python`.

### El modelo de la mano

Las versiones nuevas de MediaPipe necesitan el archivo `hand_landmarker.task` (unos 8 MB).
**No hace falta descargarlo a mano**: la primera vez que ejecutas el programa lo descarga solo y lo guarda junto al script.
Si no hay internet, el programa te dice desde qué enlace bajarlo y dónde guardarlo.

Con versiones antiguas de MediaPipe (las que tienen `mp.solutions`) el modelo viene incluido y no se descarga nada.

## Cómo usarlo

```bash
python mouse_gestos_pro.py
```

1. Se abre una ventana pequeña con el video de la cámara, en la esquina inferior derecha y siempre encima de las demás.
2. Pon la **mano derecha** frente a la cámara, con la palma hacia ella.
3. Levanta **solo el índice** para mover el cursor.
4. Junta **pulgar e índice** para hacer clic.
5. Abre el programa que quieras usar (Tinkercad, Google Earth, PowerPoint…) y el perfil cambia solo.

Para salir, selecciona la ventana del video y pulsa `Q`.

> **Consejo:** al principio deja abierto el panel de ayuda (tecla `H`). Muestra qué hace cada gesto en el perfil que estás usando.

---

## Gestos

La mano **principal** (derecha por defecto) controla el cursor. La **secundaria** (izquierda) sirve para atajos y modificadores.
Si eres zurdo, cambia `MANO_PRINCIPAL = "izquierda"` en la configuración.

### Mano derecha (cursor)

| Gesto | Cómo hacerlo | Qué pasa |
|---|---|---|
| **Índice arriba** | Solo el índice estirado | Mueve el cursor. Sigue el centro de la palma, no la punta del dedo, para que tiemble menos. |
| **Pinza índice** | Juntar pulgar + índice | Toque rápido = **clic**. Mantener o mover la mano = **arrastrar**. |
| **Pinza medio** | Juntar pulgar + medio | Toque y mantener: depende del perfil. |
| **Pinza anular** | Juntar pulgar + anular | Toque y mantener: depende del perfil. |
| **Dos dedos** | Índice + medio arriba | Subir o bajar la mano hace **scroll / zoom**. Cuanto más te alejas del punto donde empezaste, más rápido va. |
| **Tres dedos** | Índice + medio + anular, **0,8 s** | Acción del perfil. |
| **Puño** | Todos los dedos cerrados, **0,8 s** | Acción del perfil. |
| **Palma abierta quieta** | Los 5 dedos abiertos sin moverse, **1 s** | Acción del perfil. |
| **Shaka** 🤙 | Pulgar + meñique | Subir o bajar la mano = **volumen** (u otra acción, según el perfil). |
| **Pulgar arriba / abajo** 👍👎 | Puño con el pulgar hacia arriba o hacia abajo | Acción que se repite mientras mantienes el gesto. |
| **Deslizar** | Mano abierta, movimiento rápido a la izquierda o a la derecha | Acción del perfil (atrás/adelante, deshacer/rehacer, etc.). |

Los gestos que se mantienen (tres dedos, puño, palma) muestran una **barra de progreso** en el video. La acción se hace cuando la barra se llena, y solo una vez por gesto.

### Mano izquierda (modificador)

| Gesto | Tiempo | Qué pasa |
|---|---|---|
| 1 dedo (índice) | 0,5 s | Atajo 1 del perfil |
| 2 dedos | 0,5 s | Atajo 2 del perfil |
| 3 dedos | 0,5 s | Atajo 3 del perfil |
| **Puño** | mientras dure | Mantiene pulsada una tecla (Shift o Ctrl) mientras la derecha trabaja. Por ejemplo: puño izquierdo + clic derecho = Ctrl+clic. |
| 4 dedos | 1 s | Cambia al siguiente perfil (y pasa a modo manual) |

### Dos manos

| Gesto | Qué pasa |
|---|---|
| **Pinza índice con las dos manos** | Separar o juntar las manos = **zoom**. Girarlas como un volante = **rotar** (en los perfiles que lo usan). Se dibuja una línea amarilla entre las dos pinzas. |
| **Aplauso** (juntar las manos) | Acción del perfil. Hay que separarlas otra vez antes de repetirlo. |
| **Ambas palmas abiertas y separadas, 1,2 s** | **Pausa / reanuda** todo. En pausa el programa no mueve nada (salvo para reanudar). |

---

## Acciones de cada perfil

### General

| Gesto | Acción |
|---|---|
| Pinza índice | Clic / mantener: arrastrar |
| Pinza medio | Clic derecho |
| Pinza anular | Doble clic |
| 2 dedos | Scroll |
| 3 dedos | `Alt+Tab` (cambiar ventana) |
| Puño | — |
| Palma quieta | Captura de pantalla (se guarda en `capturas/`) |
| Shaka | Volumen |
| Pulgar arriba / abajo | `RePág` / `AvPág` |
| Deslizar izq / der | Atrás / Adelante (`Alt+←` / `Alt+→`) |
| Izq 1 / 2 / 3 dedos | Copiar / Pegar / Deshacer |
| Puño izquierdo | Mantener `Ctrl` |
| Pinza con dos manos | Zoom (`Ctrl +` / `Ctrl -`) |
| Aplauso | Mostrar escritorio (`Win+D`) |

### Tinkercad

| Gesto | Acción |
|---|---|
| Pinza índice | Seleccionar / mantener: mover pieza |
| Pinza medio | Clic derecho / mantener: **orbitar la vista** |
| Pinza anular | Doble clic / mantener: **desplazar la vista** |
| 2 dedos | Zoom |
| 3 dedos | Duplicar (`Ctrl+D`) |
| Puño | Borrar pieza (`Supr`) |
| Palma quieta | Ajustar vista (`F`) |
| Shaka | Bajar al plano de trabajo (`D`) |
| Pulgar arriba / abajo | Subir / bajar pieza (`Ctrl+↑` / `Ctrl+↓`) |
| Deslizar izq / der | Deshacer / Rehacer |
| Izq 1 / 2 / 3 dedos | Agrupar / Desagrupar / Convertir en hueco (`H`) |
| Puño izquierdo | `Shift` (selección múltiple) |
| Pinza con dos manos | Zoom y orbitar |
| Aplauso | Seleccionar todo |

### Google Earth

| Gesto | Acción |
|---|---|
| Pinza índice | Clic / mantener: desplazar el mapa |
| Pinza medio | Doble clic derecho (alejar) / mantener: girar e inclinar |
| Pinza anular | Doble clic (acercar al punto) |
| 2 dedos | Zoom |
| 3 dedos | Buscar lugar (`/`) |
| Puño | Vista desde arriba (`U`) |
| Palma quieta | Restablecer vista (`R`) |
| Shaka | Volumen |
| Pulgar arriba / abajo | Inclinar la cámara (mientras mantienes el gesto) |
| Deslizar izq / der | Girar a la izquierda / derecha |
| Izq 1 / 2 / 3 dedos | Norte arriba (`N`) / Cambiar 2D-3D (`O`) / Detener movimiento |
| Puño izquierdo | `Shift` (arrastrar = girar) |
| Pinza con dos manos | Zoom y girar |
| Aplauso | Vista desde el espacio |

### PowerPoint (modo presentación)

| Gesto | Acción |
|---|---|
| Pinza índice | Siguiente / clic. Mantener: dibujar (con el lápiz activo) |
| Pinza medio | Diapositiva anterior |
| Pinza anular | Puntero láser (`Ctrl+L`) |
| 2 dedos | Avanzar / retroceder |
| 3 dedos | Lápiz (`Ctrl+P`) |
| Puño | Borrar dibujos (`E`) |
| Palma quieta | Pantalla negra (`B`) |
| Shaka | Volumen |
| Pulgar arriba / abajo | Zoom + / − |
| Deslizar izq / der | Siguiente / anterior |
| Izq 1 / 2 / 3 dedos | Flecha normal / Pantalla blanca / Terminar presentación |
| Pinza con dos manos | Zoom |
| Aplauso | Iniciar presentación (`F5`) |

### Cambio automático de perfil

Cada 0,7 s el programa lee el **título de la ventana activa** (con `pygetwindow`, solo en Windows):

- Si contiene `tinkercad` → perfil Tinkercad
- Si contiene `google earth` o `earth.google` → perfil Google Earth
- Si contiene `powerpoint` → perfil PowerPoint
- Si no → perfil General

Si eliges un perfil a mano (teclas `1`–`4` o 4 dedos con la izquierda), el modo automático se apaga. Pulsa `A` para encenderlo otra vez.

---

## Teclas de la ventana

Funcionan con la ventana del video seleccionada.

| Tecla | Acción |
|---|---|
| `1` | Perfil General |
| `2` | Perfil Tinkercad |
| `3` | Perfil Google Earth |
| `4` | Perfil PowerPoint |
| `A` | Activar / desactivar el perfil automático |
| `P` | Pausa / reanudar |
| `H` | Mostrar / ocultar el panel de ayuda |
| `T` | Ventana siempre encima sí / no |
| `Q` | Salir |

## La ventana de video

- **Barra superior:** perfil activo (en rojo si está en pausa), modo `AUTO` / `MANUAL` y FPS.
- **Rectángulo morado:** la zona de la imagen que equivale a toda la pantalla. No hace falta llevar la mano hasta los bordes del video.
- **Esqueleto verde:** mano principal. **Esqueleto azul:** mano secundaria. Debajo de cada mano se ve el gesto detectado.
- **Barra amarilla:** progreso de los gestos que hay que mantener.
- **Barra inferior:** la última acción que se hizo.
- **Panel derecho:** ayuda con los gestos del perfil actual (tecla `H`).

---

## Configuración

Todo se ajusta al principio de [mouse_gestos_pro.py](mouse_gestos_pro.py), en el bloque `CONFIGURACION`:

| Variable | Valor por defecto | Para qué sirve |
|---|---|---|
| `CAMARA` | `0` | Número de la cámara. Pon `1` si usas una cámara externa. |
| `CAM_ANCHO`, `CAM_ALTO` | `640`, `480` | Resolución de captura. Más baja = más rápido. |
| `MANO_PRINCIPAL` | `"derecha"` | `"izquierda"` si eres zurdo. |
| `COMPLEJIDAD_MODELO` | `1` | `0` = más rápido, `1` = más preciso (solo MediaPipe antiguo). |
| `CONF_DETECCION` / `CONF_SEGUIMIENTO` | `0.70` / `0.60` | Confianza mínima para aceptar una mano. |
| `ZONA_X`, `ZONA_Y` | `(0.20, 0.80)`, `(0.15, 0.65)` | Parte del video que se convierte en toda la pantalla. Más pequeña = mueves menos la mano. |
| `FILTRO_MIN_CUTOFF` | `1.0` | Más bajo = cursor más estable pero más lento. |
| `FILTRO_BETA` | `0.007` | Más alto = responde más rápido a movimientos rápidos. |
| `PINZA_ON` / `PINZA_OFF` | `0.25` / `0.38` | Distancia para detectar o soltar la pinza. Sube `PINZA_ON` a `0.30` si no te detecta las pinzas. |
| `FRAMES_ESTABLE` | `3` | Frames iguales seguidos para aceptar un gesto nuevo. |
| `T_MANTENER_PINZA` | `0.35` s | Una pinza más larga que esto empieza a arrastrar. |
| `RETRASO_CLIC` | `0.10` s | El clic se hace donde estaba el cursor hace 0,1 s, para que no se mueva al cerrar los dedos. |
| `T_GESTO` / `T_PALMA` / `T_IZQ` / `T_PAUSA` | `0.8` / `1.0` / `0.5` / `1.2` s | Tiempo que hay que mantener cada gesto. |
| `SWIPE_DIST` / `SWIPE_TIEMPO` | `0.20` / `0.30` s | Cuánto y en cuánto tiempo hay que mover la mano para que cuente como deslizar. |
| `SCROLL_VEL` | `6` | Velocidad máxima de scroll (muescas por segundo). |
| `T_PERDIDA` | `0.35` s | Si la mano desaparece más que esto, se suelta todo (botones y teclas). |

---

## Cómo funciona por dentro

En cada frame de la cámara pasa esto:

```
Cámara → espejo → MediaPipe (21 puntos por mano)
       → Mano (geometría) → clasificar() → Estabilizador
       → asignar roles (principal / secundaria)
       → gestos de dos manos  |  mano principal  |  mano secundaria
       → pyautogui (ratón y teclado)
       → dibujar la interfaz
```

### 1. Detección (`DetectorManos`)

Usa MediaPipe para encontrar hasta **2 manos** y sus **21 puntos** (muñeca, nudillos y puntas de los dedos).
Funciona con las dos versiones de MediaPipe:

- **Antigua** (`mp.solutions.hands`): no necesita archivos extra.
- **Nueva** (API `tasks`, `HandLandmarker`): usa `hand_landmarker.task` y lo descarga si falta.

### 2. Geometría (`Mano`)

Con los 21 puntos calcula:

- **Tamaño de la mano**, para que los gestos funcionen igual estés cerca o lejos de la cámara.
- **Centro de la palma**: el promedio de la muñeca y los 4 nudillos. Es el punto que mueve el cursor.
- **Dedo estirado**: el ángulo del dedo es mayor de 140° y la punta está más lejos de la muñeca que la articulación del medio.
- **Dedo plegado**: la punta está cerca del nudillo.
- **Distancia de pinza**: la distancia del pulgar a cada dedo, dividida por el tamaño de la mano.

### 3. Clasificación (`clasificar`)

Decide el gesto en este orden:

1. Si ya había una pinza, sigue activa hasta que los dedos se separen bastante (**histéresis**: `PINZA_OFF` es mayor que `PINZA_ON`). Así no hace clics dobles sin querer.
2. Si los 4 dedos están plegados: **puño**, **pulgar arriba** o **pulgar abajo**, según la altura del pulgar.
3. **Pinzas**: gana el dedo más cerca del pulgar, siempre que no esté metido en la palma.
4. **Dedos levantados**: palma, cuatro, shaka, tres, dos o índice.

### 4. Estabilizador

Un gesto nuevo solo se acepta si aparece **3 frames seguidos** (2 para las pinzas, que tienen que ser rápidas). Así se evita que un frame mal detectado dispare una acción.

### 5. Asignar roles

- **Con dos manos**: la que está más a la derecha en la imagen es la principal. También aprende la etiqueta que MediaPipe le pone a cada mano.
- **Con una mano**: sigue a la mano que estaba en ese sitio hace un momento. Si no hay ninguna cerca, usa la etiqueta izquierda/derecha de MediaPipe.

### 6. Cursor

- La posición de la palma dentro del **rectángulo morado** se convierte a coordenadas de la pantalla.
- Pasa por un **filtro One Euro** (`FiltroUnEuro`): suaviza mucho cuando la mano está casi quieta (quita el temblor) y suaviza poco cuando te mueves rápido (sin retraso).
- Guarda las posiciones del último segundo. Al hacer clic usa la posición de hace 0,1 s, porque al juntar los dedos la mano se mueve un poco.

### 7. Pinzas: clic o arrastrar

- Si sueltas la pinza **antes de 0,35 s** y sin mover la mano → **toque** (clic, clic derecho, etc.).
- Si la mantienes más tiempo **o** mueves la mano → **mantener**: pulsa el botón (con Shift u otra tecla si el perfil lo pide) y arrastra hasta que sueltes.

### 8. Seguridad

- Si la mano sale de la cámara más de 0,35 s, **se sueltan** todos los botones y teclas pulsados.
- Al cambiar de perfil, pausar o cerrar el programa también se suelta todo.
- `pyautogui.FAILSAFE` está desactivado, así que llevar el ratón a una esquina **no** detiene el programa. Para parar usa la pausa (las dos palmas o `P`) o `Q`.

---

## Crear o cambiar un perfil

Los perfiles están en el diccionario `PERFILES`. Para añadir uno nuevo, copia uno existente, cámbiale la clave y agrégalo a `ORDEN_PERFILES`:

```python
"miapp": {
    "nombre": "MI APP",
    "ventana": ["texto del título de la ventana"],   # para el cambio automático
    "pinza_indice": {"tap": ("@clic", "Clic"), "mantener": (("left", None), "Arrastrar")},
    "pinza_medio":  {"tap": ("@clic_der", "Clic derecho"), "mantener": None},
    "pinza_anular": {"tap": ("@doble_clic", "Doble clic"), "mantener": None},
    "dos": ("@scroll", "Scroll"),
    "tres": ("ctrl+s", "Guardar"),
    "puno": None,                                   # None = sin acción
    # ... resto de claves
},
```

Cada acción es una tupla `(acción, "descripción")`. La descripción aparece en el panel de ayuda y en los avisos.

### Formatos de acción

| Formato | Ejemplo | Qué hace |
|---|---|---|
| Atajo de teclado | `"ctrl+shift+g"` | Pulsa la combinación |
| Tecla sola | `"delete"`, `"f5"`, `"+"` | Pulsa la tecla (nombres de `pyautogui`) |
| `@clic`, `@clic_der` | | Clic izquierdo / derecho |
| `@doble_clic`, `@doble_clic_der` | | Doble clic izquierdo / derecho |
| `@scroll` | | Usa el gesto de 2 dedos como rueda del ratón |
| `@scroll_arriba`, `@scroll_abajo` | | Un paso de rueda |
| `@volumen` | | Shaka: subir o bajar la mano cambia el volumen |
| `@captura` | | Guarda una captura en `capturas/` |
| `@pulso:teclas:segundos` | `"@pulso:shift+left:0.7"` | Mantiene las teclas durante ese tiempo |
| `@sostener:teclas` | `"@sostener:shift+up"` | Mantiene las teclas mientras dure el gesto (solo pulgar arriba/abajo) |
| `@arrastre:botón:mod:dx:dy` | `"@arrastre:right::-60:0"` | Arrastre corto con un botón (y una tecla opcional) |

Para las pinzas, `mantener` es `((botón, tecla_modificadora), "descripción")`. El botón puede ser `"left"`, `"right"` o `"middle"`, y la tecla `None`, `"shift"`, `"ctrl"`, etc.

Para zoom y rotación con dos manos, la acción es un par: `(("acción +", "acción -"), "descripción")`.

---

## Problemas frecuentes

**"No se pudo abrir la cámara"**
Cierra otros programas que la usen (Zoom, Teams, la app Cámara) o cambia `CAMARA` a `1`.

**El cursor tiembla**
Baja `FILTRO_MIN_CUTOFF` (por ejemplo a `0.5`). Mejora la luz.

**El cursor va lento o con retraso**
Sube `FILTRO_BETA`. Baja la resolución o usa `COMPLEJIDAD_MODELO = 0`.

**Tengo que mover mucho la mano**
Haz más pequeñas `ZONA_X` y `ZONA_Y`.

**No me detecta las pinzas**
Sube `PINZA_ON` a `0.30`. Pon la palma mirando a la cámara, sin girarla de lado.

**Hace clics sin querer**
Baja `PINZA_ON` (por ejemplo a `0.20`) o sube `FRAMES_ESTABLE`.

**El perfil no cambia solo**
Solo funciona en Windows y con `pygetwindow` instalado. Comprueba que el título de la ventana contenga el texto de `"ventana"` del perfil. Si el modo está en `MANUAL`, pulsa `A`.

**Confunde la mano izquierda con la derecha**
Pon las dos manos frente a la cámara un momento: el programa se recalibra solo.

**Error al descargar el modelo**
Descarga el archivo desde el enlace que aparece en la consola y guárdalo como `hand_landmarker.task` en la misma carpeta que el script.

---

## Archivos

```
mouse/
├── mouse_gestos_pro.py   # el programa
├── requirements.txt      # dependencias
├── .gitignore
├── README.md
├── hand_landmarker.task  # modelo (se descarga solo, no se sube a git)
├── capturas/             # capturas de pantalla (no se suben a git)
└── venv/                 # entorno virtual (no se sube a git)
```
