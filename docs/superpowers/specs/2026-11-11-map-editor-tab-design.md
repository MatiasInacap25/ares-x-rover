# Diseño: pestaña "Edición de mapa" en el panel C

Fecha: 2026-11-11 · Estado: **borrador pendiente de aprobación**

## Intención

Hoy el panel C (Control de misión) mezcla el manejo de la misión con una edición de terreno mínima: un selector con tres herramientas (obstáculo, barranco, limpiar) al final del panel. El operador quiere una edición de mapa **más avanzada y compleja**: poder hacer cualquier cambio en el mapa y tener más opciones que las actuales. Para eso, el panel C se divide en dos pestañas: **Principal** (todo lo que hay hoy) y **Edición de mapa** (el editor nuevo).

La edición sigue funcionando **en vivo, durante la misión**, como hoy: es una herramienta para poner a prueba al rover mientras anda.

## Objetivos

- Dos pestañas en el panel C: "Principal" y "Edición de mapa".
- Editar todas las capas del mapa: obstáculos, barrancos, elevación, sitios científicos, recursos y refugios.
- Herramientas nuevas: pincel con tamaño, subir/bajar/suavizar el relieve, deshacer y regenerar el mapa.
- Reglas claras de qué ve el rover:
  - **Peligros** (obstáculos, barrancos): quedan ocultos al rover hasta que sus sensores los detectan, igual que hoy.
  - **Relieve** (elevación): solo efecto físico; el rover lo sufre al pasar, pero no lo planifica.
  - **Objetivos** (sitios científicos, recursos, refugios): llegan al rover al instante, como una orden del centro de control, y lo obligan a replanificar en ese momento.
- Las ediciones se aplican también a los fantasmas cuando la carrera de fantasmas está activa (como hoy hace `cmd_place`).

## No-objetivos

- Cambiar el tamaño del mapa (hoy 16×12 fijo; afecta a todo el motor).
- Tipos de terreno nuevos (arena, hielo, etc.).
- Diseñar escenarios antes de la misión, ni guardar/cargar mapas a archivo.
- Mover la base de inicio (0,0).

## Anti-objetivos (sería un fracaso aunque funcione)

- Que un peligro editado se le revele al rover sin pasar por sus sensores: rompe el sentido de la prueba en vivo.
- Que se agregue un objetivo y el rover no se entere o no replanifique hasta el paso siguiente.
- Que "deshacer" deje una celda distinta a como estaba antes (capas perdidas, creencia del rover desincronizada).
- Que el rover principal y los fantasmas terminen con mapas distintos después de una edición.
- Que la versión de Vercel (`site/`, Pyodide) quede sin el editor o desincronizada de `src/`.

## Restricciones

- El motor es Python (`src/ares/`); la UI es un único `web/index.html`. `site/` se genera con `build_site.py`, que copia una lista fija de módulos (`MODULES`); un módulo nuevo debe agregarse ahí.
- El mapa es una grilla con capas en `World` (`src/ares/world.py`): `elevation` (0–3 m por celda), `obstacles`, `cliffs`, `science_sites`, `resources`, `refuges`. El rover planifica sobre una creencia (`Mission.belief`, `mission.py:250-265`) que arranca como "mapa orbital": conoce la elevación, casi todos los obstáculos, los objetivos y los refugios; no conoce los peligros ocultos.
- `belief.refuges` es el mismo objeto que `world.refuges`; `belief.science_sites` es `world.science_sites | world.resources` (una copia). El editor debe mantener esto coherente.
- Los barrancos se modelan como una caída de elevación (`inject('barranco')`), y "limpiar" restaura la elevación desde la creencia (`api.py:308-310`).
- El planificador usa `belief.elevation` solo para detectar caídas de barranco (< -5 m: `mission.py:307`, `state_machine.py:64`, `genetic.py:104`). La pendiente, la energía por paso (`mission.py:950`) y las entradas difusas salen de `world`. Los barrancos se guardan unos -10 m bajo su altura base (`mission.py:245`, `events.py:28`).
- La replanificación inmediata ya existe: `Mission._replan_now(reason)` (`mission.py:578`).
- Las pruebas existentes siguen el patrón `tests/test_panel_c_*.py` (pytest sobre la API pública) y `tests/panel_c_*_browser.mjs` (navegador).

## Enfoques considerados

1. **Extender `cmd_place`**: más tipos; el pincel es un bucle en el frontend (una llamada por celda); deshacer manda la operación inversa. Menos código, pero muchas llamadas por pincelada y un deshacer frágil (la inversa no sabe qué capas tenía la celda).
2. **Comando nuevo `cmd_edit(celdas, herramienta)` en `api.py`** con historial en el servidor. Una llamada por pincelada y deshacer exacto, pero `api.py` sigue creciendo y mezcla API con lógica de edición.
3. **Módulo de dominio `src/ares/editor.py` (`MapEditor`)** con herramientas, reglas de visibilidad, pincel e historial; `api.py` solo delega. Se testea aislado y aguanta que el editor siga creciendo.

**Elegido: 3.** El operador quiere un editor que crezca; aislar la lógica en un módulo de dominio evita sobrecargar `api.py` y permite probar las reglas sin la UI.

## Lo que decidió el operador

- Dos pestañas en el panel C: Principal (la actual) y Edición de mapa.
- Edición en vivo durante la misión, como hoy.
- Peligros ocultos hasta que los sensores los detecten; objetivos avisados al instante con replanificación.
- Diseño visual **A · Paleta por grupos**: botones agrupados en Peligros / Relieve / Objetivos, control de tamaño de pincel, y acciones Deshacer / Regenerar.
- Implementación con un módulo de dominio `MapEditor` (enfoque 3).

### Boceto aprobado (A)

```
[C] Control de misión
[ Principal ][ Edición de mapa* ]
PELIGROS (ocultos al rover)
 [▲ Obstáculo] [⌄ Barranco] [✕ Limpiar]
RELIEVE
 [⬆ Subir] [⬇ Bajar] [≈ Suavizar]
OBJETIVOS (avisan al rover)
 [★ Ciencia] [◆ Recurso] [⌂ Refugio]
PINCEL  Tamaño 1×1 / 3×3 / 5×5
MAPA    [↶ Deshacer] [⟳ Regenerar]
```

## Decisiones propuestas por Claude (revisables)

- **Pestañas**: mismo patrón visual que los selectores de modo de los paneles D, E y G (`data-nn`, `data-fz`, `data-log`). La pestaña elegida se recuerda en `localStorage` (con try/catch).
- **Qué se mueve**: el selector "Editar terreno real" sale de Principal y su función pasa a la pestaña nueva. "Destinos del rover" se queda en Principal: es una orden de misión, no una edición del mapa.
- **Clic en el mapa**: la herramienta de edición solo actúa con la pestaña Edición abierta y una herramienta elegida. Al volver a Principal se desactiva la herramienta. El modo destinos y el modo edición siguen siendo excluyentes, como hoy.
- **Objetivos como interruptor**: Ciencia, Recurso y Refugio agregan el objetivo si la celda no lo tiene y lo quitan si lo tiene.
- **Capas excluyentes**: una celda no puede ser a la vez peligro (obstáculo/barranco) y objetivo/refugio. Colocar uno sobre otro se rechaza para esa celda con un mensaje; no se borra nada en silencio.
- **Reglas que protegen la misión**: no se edita la celda del rover; la base (0,0) no se puede quitar como refugio; siempre queda al menos un refugio; un sitio científico ya visitado se puede quitar (no cambia el progreso ya contado, que el builder debe preservar o documentar).
- **Pincel**: cuadrado de 1×1, 3×3 o 5×5 centrado en la celda clickeada; las celdas fuera del mapa se recortan; las celdas que violan una regla se saltean y el mensaje informa cuántas se aplicaron y cuántas no. Una pincelada (un clic) es una sola operación del servidor y una sola entrada de historial.
- **Relieve**: Subir/Bajar cambian ±0,5 m por clic, limitado al rango 0–3 m; Suavizar promedia cada celda con sus 4 vecinas. No se aplican sobre celdas con barranco (su elevación la maneja el barranco).
- **Efecto del relieve (decidido por el operador: solo efecto físico)**: el cambio va solo a `world.elevation`. El rover lo "siente" al pasar: cambia la pendiente, el gasto de energía y las entradas de la lógica difusa. La ruta **no** esquiva colinas ni pozos y `belief.elevation` no se modifica (así "Limpiar" y los barrancos ocultos siguen funcionando igual).
- **Avisos en la bitácora**: cada pincelada genera una entrada en `event_log` (como hoy `obstaculo_manual`), y los objetivos registran además el motivo de replanificación.
- **Deshacer**: historial en el servidor de las últimas 20 pinceladas; cada entrada guarda el estado previo de todas las capas de las celdas tocadas (mundo y creencia) del rover principal y de cada fantasma. Deshacer un objetivo también replanifica. No hay "rehacer". El historial se vacía al reiniciar, aplicar configuración o regenerar.
  - Deshacer restaura **capas del mapa**, nunca rebobina la misión: no toca `done`, `recovered`, `visited_science`, el progreso ni la batería ganada.
  - Las celdas donde hoy está parado el rover o un fantasma se saltean al deshacer (regla de protección); el mensaje lo informa.
  - Si el rover ya detectó un peligro y se deshace su colocación, la celda vuelve a como estaba y la detección se borra de la creencia (el peligro ya no existe).
- **Recursos (cachés de instrumentos)**: quitar un recurso ya recuperado no quita el bono de batería ni lo saca de `recovered`/`done`; quitar uno no recuperado lo saca del total de instrumentos y de los objetivos. Agregar uno suma al total y a los objetivos.
- **Objetivos con la misión terminada (decidido por el operador: reabrir)**: agregar un objetivo a una misión terminada la reabre: se revierte el estado de fin, el rover replanifica y sale de nuevo. Decisión de Claude sobre los bordes: si la misión terminó por una falla de la que el rover no puede recuperarse (por ejemplo, batería agotada), el objetivo se agrega igual pero la misión no se reabre, y el mensaje lo explica. Cada fantasma aplica la misma regla por su cuenta, según su propio estado final. Quitar objetivos de una misión terminada no la reabre.
- **Pincel sobre objetivos**: con 3×3 o 5×5, la celda clickeada decide la acción (si tenía el objetivo, se quita en todas; si no, se agrega en todas las válidas), en lugar de alternar celda por celda.
- **Regenerar**: genera un terreno nuevo con una semilla aleatoria, actualiza el campo Semilla y reinicia la misión (equivale a "Aplicar configuración" con semilla nueva). Lo avisa en el mensaje.
- **Fantasmas**: `MapEditor` aplica cada pincelada a la misión principal y a cada fantasma con las mismas reglas; si una celda es inválida en cualquiera de ellos (por ejemplo, un fantasma está parado ahí), se saltea en todos para no desincronizar los mapas.
- **Vercel**: `editor` se agrega a `MODULES` en `build_site.py` y se regenera `site/`.

## Lo que queda para el builder

- La forma exacta de la API de `MapEditor` y el nombre del comando en `api.py` (`cmd_edit`, `cmd_undo`, `cmd_regenerate` o equivalentes), y si `cmd_place` se mantiene como alias por compatibilidad.
- Cómo dibuja el mapa 3D/2D los nuevos objetivos y los cambios de relieve ocultos (siguiendo el criterio actual: las ediciones del operador se ven en el acto, marcadas, aunque el rover no las conozca).
- Las pruebas: pytest para `MapEditor` y la API (cada regla de arriba, deshacer exacto, fantasmas sincronizados) y una prueba de navegador para las pestañas y una pincelada, siguiendo el patrón de `tests/panel_c_*_browser.mjs`.
