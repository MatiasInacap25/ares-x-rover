# Plan de implementación: pestaña "Edición de mapa" (panel C)

Spec: `docs/superpowers/specs/2026-11-11-map-editor-tab-design.md` (aprobado el 2026-11-12). Lista de tareas: `tasks/map-editor-todo.md`. Rama: `feat/map-editor-tab`.

## Resumen

El panel C se divide en dos pestañas. La edición de mapa pasa a un módulo de dominio nuevo, `src/ares/editor.py` (`MapEditor`), que aplica cada pincelada a la misión principal y a los fantasmas con las mismas reglas. `api.py` solo delega. Cada tarea es un corte vertical: motor + comando + UI + pruebas de una capacidad completa.

## Grafo de dependencias

```
T1 pestañas (UI, reusa cmd_place)
 └─ T2 MapEditor + peligros + pincel (motor, cmd_edit, UI)
     ├─ T3 objetivos (aviso inmediato, replanificación, reglas)
     │   └─ T4 reabrir misión terminada
     ├─ T5 relieve (subir / bajar / suavizar)
     └─ T6 deshacer (necesita las capas de T2, T3 y T5)
         └─ T7 regenerar (vacía el historial)
T8 prueba de navegador + site/ + docs (al final)
```

## Decisiones de arquitectura

- `MapEditor` recibe la sesión (misión + fantasmas) y expone `apply(tool, center, size)`, `undo()` y `clear_history()`. Valida la pincelada contra **todas** las misiones antes de aplicar: una celda inválida en cualquiera se saltea en todas.
- El historial guarda, por pincelada, el estado previo de las capas de cada celda tocada (`world` y `belief`) por misión. Nunca guarda progreso (`done`, `recovered`, batería).
- `cmd_place` se mantiene como alias de `cmd_edit` con tamaño 1, para no romper pruebas ni la exportación existentes.
- `editor` se agrega a `MODULES` en `build_site.py`.

## Fase 1 · Pestañas y peligros

- [ ] T1: pestañas Principal / Edición de mapa
- [ ] T2: `MapEditor`, peligros y pincel

### Checkpoint 1
- [ ] Suite completa en verde; la edición actual funciona igual desde la pestaña nueva, revisada en Chrome

## Fase 2 · Objetivos

- [ ] T3: ciencia, recurso y refugio con aviso inmediato
- [ ] T4: reabrir una misión terminada

### Checkpoint 2
- [ ] Agregar un sitio con la misión en curso y con la misión terminada: el rover replanifica y sale, revisado en Chrome

## Fase 3 · Relieve, deshacer y regenerar

- [ ] T5: subir, bajar y suavizar
- [ ] T6: deshacer
- [ ] T7: regenerar

### Checkpoint 3
- [ ] Pintar, deshacer y regenerar con la carrera de fantasmas activa: los mapas quedan iguales

## Fase 4 · Cierre

- [ ] T8: prueba de navegador, `site/` regenerado y documentación

### Checkpoint final
- [ ] Criterios del spec cumplidos; preguntar antes de `git push` (publica en producción)

## Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Reabrir una misión terminada deja estados inconsistentes (máquina de estados, `outcome`) | Alto | T4 aislada, con pruebas de cada estado final |
| Deshacer desincroniza la creencia del rover | Alto | Instantánea de `world` y `belief` por celda; prueba de igualdad antes/después |
| Fantasmas con mapas distintos | Medio | Validar en todas las misiones antes de aplicar; prueba con fantasmas activos |
| `site/` (Vercel) sin el módulo nuevo | Medio | T8 agrega `editor` a `MODULES` y prueba la carga |
