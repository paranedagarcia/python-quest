# Python Quest Multiusuario (Node.js + SQLite + SSE + PyScript)

Versión multiusuario en red local de **Python Quest** para aprender el lenguaje y la programación en **Python 3** jugando, con evaluación real de código Python en el navegador de cada jugador (**PyScript 2026.7.3** / Pyodide) y **ranking compartido en tiempo real** mediante **Node.js + `node:sqlite` + Server-Sent Events (SSE)**.

## Estructura y reglas del juego

- **3 niveles progresivos** (**20 retos por nivel**, **60 retos en total**):
  1. **Principiante:** Tipos numéricos, división entera y módulo, cadenas (`strip`, `title`, slicing, `split`, `join`), *f-strings*, *truthiness*, listas, tuplas, `range`, diccionarios (`.get()`), conjuntos (`set`) y condicionales (`if/elif/else`).
  2. **Intermedio:** Comprensiones de listas y diccionarios, `zip`, `enumerate`, conjuntos, `sorted(key=lambda)`, desempaquetado extendido, fusión de diccionarios (`|`), `*args`, `all`/`any`, manejo de excepciones (`try/except`), ámbito LEGB (`nonlocal`) y expresiones regulares (`re`).
  3. **Avanzado:** Generadores (`yield`), *closures*, decoradores y `functools.wraps`, POO (`@property`, *dunder methods*, `super()`, `@dataclass(frozen=True)`, MRO), gestores de contexto (`__enter__`/`__exit__`), memoización (`@lru_cache`), `functools.reduce`, `itertools.combinations`, complejidad algorítmica y estructuras con pila.
- **Reglas de puntuación:**
  - Opción múltiple (6 retos por nivel): **+50 pts**
  - Código Python real (14 retos por nivel): **+100 pts**
  - Respuesta incorrecta: **−25 pts** (mínimo `0` en el nivel)
  - Pista opcional: **−35 pts** (mínimo `0`, 1 vez por reto)
- **Meta por nivel:** **1000 puntos** (máximo total **3000 puntos**). Si un jugador agota los 20 retos sin alcanzar los 1000 puntos debido a penalizaciones, se activa automáticamente el modo de recuperación hasta lograr la meta.
- **Temporizador de partida:** duración configurable basada en `DEFAULT_GAME_DURATION_MINUTES` (**30 minutos** por defecto; modificable con `$env:GAME_DURATION_MINUTES=45; node server.mjs`). Al llegar a `00:00`, se guardan automáticamente el puntaje y la nota obtenida en SQLite y se cierra la sesión del usuario.
- **Nota equivalente (escala chilena):** el ranking calcula y destaca bajo cada puntaje la nota equivalente (`1.0` a `7.0` mediante `calcular_nota_chile` al `60%` de exigencia con redondeo `ROUND_HALF_UP`). El puntaje máximo nominal (`MAX_TOTAL_SCORE`) es independiente del máximo del juego (`3000` pts) y toma por defecto **`2000` pts** (`4.0` en `1200` pts y `7.0` desde `2000` pts). Puedes ajustarlo al iniciar el servidor con `$env:GRADE_MAX_SCORE=2500; node server.mjs`.

## Modo examen / restricciones activas

- **Editor de código protegido:** Bloqueo total de copiar, cortar, pegar, arrastrar/soltar y menú contextual en el área de código.
- **Pantalla completa obligatoria:** Al iniciar partida se exige el modo pantalla completa; si el jugador sale de pantalla completa, se bloquea y difumina el contenido hasta que vuelva a activarla.
- **Control de pestañas y ventanas:** Se bloquean `window.open`, enlaces en nueva pestaña y atajos de navegación mientras la partida está activa. Además, cualquier cambio de pestaña o pérdida de foco bloquea la partida e incrementa el contador `salidas_foco` persistido en SQLite (`Historial SQLite`).
- **Recomendación para evaluaciones presenciales:** Para impedir atajos del sistema operativo (como `Alt+Tab` o abrir nuevas ventanas desde la barra del navegador), inicia el navegador en modo quiosco (`msedge --kiosk http://localhost:3001` o `chrome --kiosk http://localhost:3001`).

## Cómo ejecutarlo

```bash
cd c:\Users\PATRICIO\Documents\proyectos\desarrollos\python-quest-multiplayer
node server.mjs
```

Por defecto escucha en `http://localhost:3001` (y en todas las interfaces de red local `0.0.0.0:3001`). Puedes cambiar el puerto con la variable de entorno `PORT`:

```powershell
$env:PORT=3020; node server.mjs
```

## Endpoints del backend

| Método y ruta | Descripción |
| :--- | :--- |
| `GET /` | Sirve la aplicación web (`public/index.html`) |
| `GET /engine.py` | Sirve el motor Python y banco de 60 retos para PyScript |
| `GET /assets/*` | Sirve ilustraciones estáticas (`public/assets/`) |
| `GET /api/health` | Estado del servidor, versión de Node/SQLite y usuarios en línea |
| `GET /api/events` | Stream SSE con actualizaciones de ranking en tiempo real |
| `GET /api/ranking` | Top 30 jugadores por mejor puntaje histórico |
| `GET /api/history` | Últimas 100 sesiones registradas en SQLite |
| `POST /api/sessions` | Crea una nueva sesión de jugador |
| `PATCH /api/sessions/:id` | Actualiza puntaje (hasta 1000 por nivel / 3000 total), nivel y métricas |
| `GET /api/export.sqlite` | Descarga el archivo SQLite real (`python_quest_compartido.sqlite`) |
| `DELETE /api/sessions` | Deshabilitado (`403`): los jugadores no pueden reiniciar la base de datos (para reiniciar manualmente, detén el servidor y elimina `data/python_quest.sqlite`) |
