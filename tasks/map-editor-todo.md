# Tareas: pestaña "Edición de mapa" (panel C)

Spec: `docs/superpowers/specs/2026-11-11-map-editor-tab-design.md` · Plan: `tasks/map-editor-plan.md`

Comandos de verificación:
- Tests: `.venv/bin/python -m pytest -q`
- Panel local: `.venv/bin/python server.py --port 8765`
- Regenerar: `.venv/bin/python build_notebook.py && .venv/bin/python build_site.py`

---

## Fase 1 · Pestañas y peligros

- [ ] **T1 · Pestañas Principal / Edición de mapa**
  - Qué: botones de pestaña en el panel C (mismo estilo `seg` que D/E/G); el selector "Editar terreno real" pasa a la pestaña Edición; la pestaña elegida se recuerda en `localStorage` con try/catch; volver a Principal apaga la herramienta. Destinos quedan en Principal.
  - Aceptación: con Principal abierta, un clic en el mapa no edita; en Edición, con herramienta elegida, sí; recargar la página conserva la pestaña.
  - Verificar: suite en verde; revisar en Chrome ambos casos.
  - Depende de: nada · Archivos: `web/index.html` · Tamaño: S

- [ ] **T2 · `MapEditor`, peligros y pincel**
  - Qué: `src/ares/editor.py` con herramientas obstáculo, barranco y limpiar; pincel 1×1 / 3×3 / 5×5 (recorte en bordes); reglas de protección (celda del rover o de un fantasma, refugios); celdas inválidas en cualquier misión se saltean en todas; una entrada en `event_log` por pincelada. `cmd_edit(tool, position, size)` en `api.py`; `cmd_place` pasa a ser alias con tamaño 1. UI: grupo "Peligros" y control de tamaño, según el boceto A. `editor` se suma a `MODULES` en `build_site.py`.
  - Aceptación: un 3×3 de obstáculos coloca hasta 9 celdas ocultas al rover y el mensaje dice cuántas se aplicaron y cuántas no; con fantasmas activos, los cuatro mapas quedan iguales; las pruebas existentes de `place` siguen pasando.
  - Verificar: `tests/test_map_editor.py` (nuevo) + suite completa.
  - Depende de: T1 · Archivos: `src/ares/editor.py`, `src/ares/api.py`, `web/index.html`, `build_site.py`, `tests/test_map_editor.py` · Tamaño: M

### Checkpoint 1
- [ ] Suite en verde
- [ ] Edición de peligros revisada en Chrome desde la pestaña nueva
- [ ] Commits locales de T1 y T2

## Fase 2 · Objetivos

- [ ] **T3 · Ciencia, recurso y refugio con aviso inmediato**
  - Qué: herramientas de interruptor (la celda clickeada decide agregar o quitar en todo el pincel); capas excluyentes (peligro vs. objetivo se rechaza con mensaje); la base (0,0) no se quita y siempre queda un refugio; actualización inmediata de `belief.science_sites`/`resources`/`refuges` y `_replan_now`; quitar un recurso recuperado no quita el bono ni lo saca de `recovered`/`done`; agregar o quitar un recurso no recuperado ajusta el total de instrumentos. Dibujo en el mapa de los objetivos nuevos. UI: grupo "Objetivos".
  - Aceptación: agregar un sitio con la misión en curso cambia la ruta en el mismo comando; quitar el último refugio se rechaza; colocar un obstáculo sobre un sitio se rechaza sin borrar el sitio.
  - Verificar: casos nuevos en `tests/test_map_editor.py` + suite.
  - Depende de: T2 · Archivos: `src/ares/editor.py`, `src/ares/mission.py` (si hace falta un método público para objetivos), `web/index.html`, tests · Tamaño: M

- [ ] **T4 · Reabrir una misión terminada**
  - Qué: agregar un objetivo a una misión terminada revierte el fin (`finished`, `outcome`, estado) y replanifica; si terminó por una falla irrecuperable (batería agotada o rover perdido), el objetivo se agrega pero no se reabre y el mensaje lo explica; cada fantasma decide por su estado; quitar objetivos no reabre.
  - Aceptación: una misión cumplida + sitio nuevo vuelve a moverse en el paso siguiente; una misión con "recursos agotados" + sitio nuevo sigue terminada.
  - Verificar: pruebas por cada estado final + suite.
  - Depende de: T3 · Archivos: `src/ares/mission.py`, `src/ares/editor.py`, tests · Tamaño: S

### Checkpoint 2
- [ ] Suite en verde
- [ ] Agregar sitio con misión en curso y terminada, revisado en Chrome
- [ ] Commits locales de T3 y T4

## Fase 3 · Relieve, deshacer y regenerar

- [ ] **T5 · Subir, bajar y suavizar**
  - Qué: ±0,5 m por clic dentro de 0–3 m; suavizar promedia con las 4 vecinas; no actúa sobre barrancos; solo cambia `world.elevation`. UI: grupo "Relieve".
  - Aceptación: subir 7 veces una celda queda en 3 m; la pendiente y el gasto de energía del paso cambian; la ruta planificada no cambia.
  - Verificar: pruebas + suite.
  - Depende de: T2 · Archivos: `src/ares/editor.py`, `web/index.html`, tests · Tamaño: S

- [ ] **T6 · Deshacer**
  - Qué: historial de 20 pinceladas en el servidor; restaura capas de `world` y `belief`, nunca el progreso; saltea celdas con un rover o fantasma encima; replanifica si toca objetivos; se vacía al reiniciar o aplicar configuración. `cmd_undo` + botón.
  - Aceptación: pintar y deshacer deja `world` y `belief` iguales a antes en todas las misiones; deshacer sin historial informa "nada que deshacer".
  - Verificar: prueba de igualdad antes/después con fantasmas activos + suite.
  - Depende de: T3, T5 · Archivos: `src/ares/editor.py`, `src/ares/api.py`, `web/index.html`, tests · Tamaño: M

- [ ] **T7 · Regenerar**
  - Qué: semilla aleatoria nueva, actualiza el campo Semilla, reinicia la misión y vacía el historial. Botón en la pestaña Edición.
  - Aceptación: tras regenerar, la semilla cambió, el paso es 0 y deshacer no tiene nada.
  - Verificar: prueba + suite.
  - Depende de: T6 · Archivos: `src/ares/api.py`, `web/index.html`, tests · Tamaño: XS

### Checkpoint 3
- [ ] Suite en verde
- [ ] Pintar, deshacer y regenerar con fantasmas en Chrome
- [ ] Commits locales de T5 a T7

## Fase 4 · Cierre

- [ ] **T8 · Prueba de navegador, `site/` y documentación**
  - Qué: `tests/panel_c_map_editor_browser.mjs` (cambiar de pestaña y una pincelada); regenerar notebook y `site/`; README con la pestaña nueva.
  - Aceptación: la prueba de navegador pasa contra el panel local; `site/py/ares/editor.py` existe y la versión web carga el editor.
  - Verificar: prueba de navegador + suite + abrir `site/` local.
  - Depende de: T1–T7 · Archivos: `tests/`, `site/`, `README.md`, notebook · Tamaño: S

### Checkpoint final
- [ ] Criterios del spec cumplidos
- [ ] Preguntar antes de `git push` (publica en producción)
