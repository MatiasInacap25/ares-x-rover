"""Fill the ARES-X documentation template with evidence produced by real runs."""
import copy
import json
import sys

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.shared import Cm, Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph

TEMPLATE, EV, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
E = json.load(open(f'{EV}/evidence.json', encoding='utf-8'))
X = json.load(open(f'{EV}/experiments.json', encoding='utf-8'))
C3 = json.load(open(f'{EV}/c03.json', encoding='utf-8'))
EX = json.load(open(f'{EV}/extra.json', encoding='utf-8'))

d = docx.Document(TEMPLATE)
P = list(d.paragraphs)
T = list(d.tables)
CELL_PT = Pt(7.5)


# ------------------------------------------------------------------ helpers
def clear(p):
    for r in list(p.runs):
        r._r.getparent().remove(r._r)


def write(p, text, bold_prefix=None, italic=False, size=None):
    clear(p)
    if bold_prefix:
        r = p.add_run(bold_prefix)
        r.bold = True
        if size:
            r.font.size = size
    for i, line in enumerate(text.split('\n')):
        r = p.add_run(line)
        r.italic = italic
        if size:
            r.font.size = size
        if i < len(text.split('\n')) - 1:
            r.add_break()
    return p


def after(element_owner, text='', bold_prefix=None, template_p=None, italic=False, size=None, center=False):
    """Insert a new paragraph right after a paragraph or table."""
    anchor = element_owner._p if isinstance(element_owner, Paragraph) else element_owner._tbl
    new = OxmlElement('w:p')
    anchor.addnext(new)
    para = Paragraph(new, element_owner._parent)
    if template_p is not None and template_p._p.pPr is not None:
        new.insert(0, copy.deepcopy(template_p._p.pPr))
    if text or bold_prefix:
        write(para, text, bold_prefix, italic, size)
    if center:
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return para


def picture(anchor, path, caption, width=16.5):
    p = after(anchor, center=True)
    p.add_run().add_picture(f'{EV}/{path}', width=Cm(width))
    cap = after(p, caption, italic=True, size=Pt(8.5), center=True)
    return cap


def cell(c, text, bold=False):
    para = c.paragraphs[0]
    size = next((r.font.size for r in para.runs if r.font.size), CELL_PT)
    for extra in c.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    clear(para)
    lines = str(text).split('\n')
    for i, line in enumerate(lines):
        r = para.add_run(line)
        r.font.size = size
        r.bold = bold
        if i < len(lines) - 1:
            r.add_break()


def fill(table, rows, start=1):
    """Write rows starting at `start`, adding rows (copied format) when needed."""
    for i, values in enumerate(rows):
        index = start + i
        if index >= len(table.rows):
            table._tbl.append(copy.deepcopy(table.rows[-1]._tr))
        for c, v in zip(table.rows[index].cells, values):
            if v is not None:
                cell(c, v)


def header(table, values):
    for c, v in zip(table.rows[0].cells, values):
        cell(c, v, bold=True)


def clone_table(src, anchor_paragraph, keep_rows=2):
    new = copy.deepcopy(src._tbl)
    anchor_paragraph._p.addnext(new)
    table = Table(new, anchor_paragraph._parent)
    while len(table.rows) > keep_rows:
        table._tbl.remove(table.rows[-1]._tr)
    return table


def f(x, n=2):
    return f'{x:.{n}f}'.replace('.', ',')


def pm(rec, m, n=1, scale=1):
    return f"{f(rec[m]['media'] * scale, n)} ± {f(rec[m]['desv'] * scale, n)}"


BODY = P[12]  # a placeholder paragraph whose spacing is reused for new body text

# ------------------------------------------------------------------ cover
write(P[1], 'Documentación de proyecto de IA híbrida')
write(P[3], 'Documento completado con resultados de ejecuciones efectivas del repositorio ARES-X (motor Python en '
            'src/ares/). Cada cifra indica su semilla y su evidencia E-XX; los scripts que las regeneran están en '
            'output/informe/evidencias/scripts/. Los campos que solo el equipo puede completar quedan marcados como '
            '[Completar].')
fill(T[0], [
    ('Asignatura / sección', '[Completar]'),
    ('Docente', '[Completar]'),
    ('Equipo / integrantes / roles', '[Completar]'),
    ('Fecha de entrega / versión', '23-11-2026 / v1.0'),
    ('Enlace al notebook .ipynb / repositorio',
     'https://github.com/MatiasInacap25/ares-x-rover (ARES_X_Rover.ipynb en la raíz)\n'
     'Versión web (Pyodide): https://ares-x-rover.vercel.app'),
    ('Planeta, modo y escenario de referencia',
     'Marte · rover (ruedas) · semilla 42 · dificultad media · batería 100 % · política «Híbrido completo» · '
     'mapa 16×12 con 4 barrancos ocultos (6 en los experimentos) y 30 % de obstáculos ocultos'),
])

# ------------------------------------------------------------------ 1
nn_t = E['nn']['test']
std = {r['policy']: r for r in X['estandar']['records']}
write(P[12],
      'ARES-X es un rover autónomo simulado que explora una cuadrícula planetaria de 16×12 celdas con peligros '
      'ocultos: barrancos y alrededor de un 30 % de obstáculos que el rover no conoce al partir. Su objetivo es '
      'visitar 5 sitios científicos y recuperar 3 cajas de instrumentación, y volver a un refugio sin caer en un '
      'barranco ni agotar la batería. El sistema combina tres técnicas conectadas en cada paso: una red neuronal '
      'MLP (6-32-16-3) clasifica la celda siguiente y las dos de adelante como libre, obstáculo o barranco; un '
      'controlador difuso Mamdani de 12 reglas fija la velocidad; y un algoritmo genético de 3 puntos de paso '
      'planifica la ruta sobre el mapa creído y el riesgo estimado por la RNA. Un supervisor con prioridades fijas '
      '(códigos R00–R16) tiene la última palabra y veta toda acción insegura.\n'
      f'Resultados medidos: la RNA obtiene macro-F1 {f(nn_t["macro_f1"], 3)} y recall de barrancos '
      f'{f(nn_t["barranco_recall"], 2)} en mapas de prueba no vistos (semilla 0). En 20 semillas del escenario '
      f'estándar, el híbrido completa el {f(std["hibrido"]["success"]["media"] * 100, 0)} % de las misiones, con 0 colisiones '
      f'y 0 violaciones de seguridad; sin RNA, el éxito cae al {f(std["sin_rna"]["success"]["media"] * 100, 0)} %, y la ruta '
      f'más corta sin riesgos llega al {f(std["control"]["success"]["media"] * 100, 0)} %. Sin difuso, la misión '
      'tarda casi el doble de pasos. Limitaciones: los datos son sintéticos y salen del mismo simulador, la física es '
      'discreta, y en este mapa pequeño el AG no supera a un planificador voraz en distancia ni en energía.')

# ------------------------------------------------------------------ 2.1
write(P[15],
      'Objetivo general: demostrar, con trazas reproducibles por semilla, que un rover simulado que integra '
      'percepción neuronal, control difuso y planificación genética bajo un supervisor de seguridad completa '
      'misiones de exploración con 0 violaciones de seguridad y mejor tasa de éxito que una ruta de mínima '
      'distancia sin modelo de riesgo.\n'
      'OE1 (RF-04, CA-06): entrenar y evaluar una RNA con partición por mapas, macro-F1 ≥ 0,9 y recall de '
      'barrancos ≥ 0,9 en prueba.\n'
      'OE2 (RF-05, RF-06, CA-05): diseñar un controlador difuso con ≥ 3 conjuntos por entrada y ≥ 8 reglas, cuya '
      'salida cambie la velocidad y el consumo del rover.\n'
      'OE3 (RF-07, CA-04): planificar rutas con un AG (población y generaciones ≥ 30) con restricciones duras y '
      'al menos 3 candidatas inspeccionables.\n'
      'OE4 (RF-13, CA-02, CA-03, CA-07): garantizar respuestas seguras y deterministas ante barrancos, fallos de '
      'sensores, energía crítica y configuraciones imposibles.\n'
      'OE5 (RF-14, RF-15, CA-08): comparar el híbrido con 2 baselines y 3 ablaciones en ≥ 20 semillas por '
      'escenario e informar la dispersión.')

# ------------------------------------------------------------------ 2.2
fill(T[1], [
    (None, 'Marte en modo rover como escenario de referencia; también Mercurio, Venus y Tierra con ruedas. En '
           'Júpiter, Saturno, Urano y Neptuno solo se admite la «sonda atmosférica virtual»: el modo ruedas se '
           'rechaza con una explicación (PlanetProfile.validate).'),
    (None, 'Visitar los sitios científicos (5 por mapa) y recuperar las cajas de instrumentación (3; cada una suma '
           '+5 % de batería), y luego volver a un refugio. Hay éxito (estado EXITO, código R15) cuando se completan '
           'los objetivos alcanzables y el rover vuelve a un refugio sin violaciones.'),
    (None, 'Cuadrícula 16×12 con 4 vecinos y física discreta. La elevación es uniforme entre 0 y 3 m, y los '
           'barrancos están 10 m más abajo. Un desnivel < −5 m es un borde infranqueable. Se usa un ciclo día/noche '
           'de 30 pasos (visibilidad 0,6 de noche) y recarga solar de +0,12·visibilidad por paso de día. El tope es '
           'de 400 pasos.'),
    (None, 'Todo valor operacional es un supuesto de simulación (etiqueta operational_label). Consumo por celda: '
           '0,45·(0,7+0,6·v)·(1+0,5·(1−visibilidad)) + 0,01·pendiente [% batería]. Temperatura interna = '
           '20 °C + 0,1·(T_ext − 20 °C), con límite de 70 °C. Colisión: −25 % de integridad. Caída en barranco: '
           'pérdida del rover. Referencias de gravedad, temperatura y presión: NASA Planetary Fact Sheet.'),
    (None, 'Exclusiones: dinámica continua, odometría, mapas reales y sensores físicos. La señal biológica nunca '
           'confirma vida y los alienígenas son un evento ficticio. Riesgos de validez: la RNA se entrena con datos '
           'del mismo simulador, así que su exactitud no se transfiere a sensores reales; además, el mapa pequeño '
           'favorece a los planificadores simples.'),
])

# ------------------------------------------------------------------ 2.3
fill(T[2], [
    ('RF-01 a RF-04',
     'RF-01: validate_config valida planeta, modo, dificultad, semilla y rangos, y PlanetProfile.validate '
     'bloquea las ruedas en los gigantes gaseosos. RF-02: World genera la elevación, los obstáculos (12 % en '
     'dificultad media), los sitios, los recursos y los refugios; el operador agrega obstáculos o barrancos con '
     'cmd_place. RF-03: HybridMission.step() implementa el ciclo observar → validar → RNA → difuso → AG → '
     'supervisor → actuar → registrar, con una duración de paso de 0,5 a 3 s y sensores con ruido gaussiano. '
     'RF-04: MLPClassifier de scikit-learn con partición train/validación/prueba por mapas.',
     'E-01, E-02, E-04, E-05', 'Sí'),
    ('RF-05 a RF-08',
     'RF-05: 4 entradas con 3 conjuntos cada una, salida con 4 conjuntos y 12 reglas documentadas. RF-06: '
     'centroide numérico y reglas activas con su fuerza (panel E). RF-07: GeneticPlanner con torneo, cruce de '
     'un punto, mutación, elitismo, reparación y restricciones duras; devuelve 3 candidatas con el fitness '
     'desglosado (panel F). RF-08: cada paso registra los sensores, las probabilidades de la RNA, las reglas y su '
     'fuerza, la velocidad crisp, el fitness, la ruta, la acción, el código de motivo y la explicación.',
     'E-07, E-08, E-12', 'Sí'),
    ('RF-09 a RF-12',
     'RF-09: botones iniciar/pausa, paso, reiniciar, selector de velocidad (×0,5 a ×4) y 14 eventos '
     'inyectables en caliente. RF-10: mapa 3D/2D con la ruta ejecutada frente a la planificada, el estado y las '
     'alertas. RF-11: curva del fitness por generación, selector de ejecución y generación del AG, y curvas de '
     'pérdida y exactitud de la RNA por época. RF-12: export_csv (traza) y export_json (configuración, resumen, '
     'eventos, traza, semilla y versión).',
     'E-02, E-03, E-05, E-08, E-12', 'Sí'),
    ('RF-13 a RF-16',
     'RF-13: fallas de sensor (NaN, saturación o ausencia), pérdida de enlace y modo seguro sin excepciones '
     '(pruebas automáticas). RF-14: políticas hibrido, sin_rna, sin_difuso y sin_ag, más 2 baselines (control y '
     'ag_puro). RF-15: run_experiments con 20 semillas × 3 escenarios, que reporta media, mediana y DE. RF-16: '
     'solo usa numpy, pandas, matplotlib y scikit-learn, sin claves ni GPU; el cuaderno es autocontenido.',
     'E-10, E-11', 'Sí (RF-16: falta registrar la ejecución en Colab)'),
    ('CA-01 a CA-04',
     'Pruebas automáticas test_ca01 a test_ca04 (tests/test_h3_hybrid.py) más su ejecución manual en el panel con '
     'la semilla 42. Detalle en §10.', 'E-02, E-08, E-10', 'Sí'),
    ('CA-05 a CA-08',
     'Pruebas automáticas test_ca05 a test_ca08, comparación de políticas con 20 semillas y exportación '
     'CSV/JSON. Detalle en §10.', 'E-07, E-10, E-11, E-12', 'Sí'),
])

# ------------------------------------------------------------------ 3.1
write(P[24],
      'La Figura 1 resume el flujo implementado en HybridMission.step() (src/ares/mission.py). (1) El mundo real '
      '(World) contiene peligros que el rover no conoce; el rover planifica sobre un «mapa creído» (belief) que '
      'no incluye los barrancos ni el 30 % de los obstáculos ocultos. (2) SensorSuite entrega lecturas con ruido '
      'gaussiano, y nav_valid marca la proximidad y el LIDAR como válidos o no. (3) Para la celda siguiente y la '
      'subsiguiente se arman 6 rasgos (distancia, pendiente, Δelevación, textura, visibilidad, vibración), que '
      'StandardScaler normaliza con estadísticas solo de entrenamiento. (4) La RNA entrega p(libre/obstáculo/'
      'barranco) y un riesgo = 0,7·p(obstáculo) + p(barranco), que alimenta el mapa de riesgo del AG. Si detecta '
      'peligro a dos celdas con confianza ≥ 0,65, marca esa celda y pide replanificar; si lo detecta en la celda '
      'siguiente, el supervisor veta el avance (R05). (5) El difuso recibe la distancia al primer peligro de la '
      'ruta, la batería, la pendiente y la temperatura interna, y entrega una velocidad crisp en [0, 1]. (6) El AG '
      'produce 3 rutas candidatas; el supervisor descarta las que cruzan un peligro confirmado '
      '(filter_routes). (7) El supervisor aplica primero las prohibiciones físicas (R00–R04, R06) y después las '
      'propuestas de IA, y decide avanzar 0, 1 o 2 celdas, replanificar, volver o recargar. (8) La física '
      'actualiza la energía, la integridad y la ciencia, y la bitácora guarda la traza completa del paso.')
picture(P[24], 'fig_arch.png',
        'Figura 1. Arquitectura y flujo causal por paso. Fuente: src/ares/mission.py, HybridMission.step(). (E-01)')

# ------------------------------------------------------------------ 3.2
fill(T[3], [
    ('RNA', 'Vector de 6 rasgos de la celda objetivo: distancia [m], pendiente [°], Δelevación [m], textura '
            '[0–1], visibilidad [0–1], vibración [m/s²], normalizados con z-score (StandardScaler).',
     'Probabilidades de 3 clases (softmax), etiqueta, confianza, low_confidence (< 0,65) y riesgo ∈ [0, 1].',
     'Escribe self.risk[celda], que entra al mapa de riesgo del AG. Una marca a 2 celdas dispara la '
     'replanificación (RNA_ANTICIPA_PELIGRO). Una predicción de peligro en la celda siguiente con p ≥ 0,65 '
     'produce el veto R05; si la confianza es baja, se avanza con R13. El riesgo de la celda +2 (< 0,3) habilita '
     'el avance doble.'),
    ('Controlador difuso', 'distancia al primer peligro de la ruta [0–20 m], batería [0–100 %], pendiente '
                           '[0–45°] y temperatura interna [°C], todos escalares.',
     'Velocidad crisp [0–1] (centroide), cautela = 1 − v, grados de membresía y reglas activas con su fuerza.',
     'Con v < 0,08, el supervisor detiene el rover (R12). Con v ≥ 0,65, avanza 2 celdas; si no, 1. Además, v '
     'entra en el consumo por celda: 0,45·(0,7+0,6·v)·…'),
    ('AG', 'Mapa creído (obstáculos y barrancos conocidos), objetivos pendientes, inicio, meta (refugio base o '
           'destino), batería, riesgo por celda, costo energético por celda y límite térmico.',
     'Ruta (lista de celdas), 3 candidatas con fitness desglosado (ciencia, distancia, energía, riesgo, tiempo y '
     'penalización), violaciones e historial por generación.',
     'La candidata aceptada de mayor fitness se convierte en self.route, que el rover ejecuta celda a celda.'),
    ('Supervisor', 'Contexto del paso: batería, integridad, temperatura interna y límite, validez de los '
                   'sensores, borde de barranco, salida de la RNA, velocidad difusa, ruta, energía al refugio, '
                   'sismo/viento y estado de la misión.',
     'Decisión: acción, código de motivo R00–R16, estado, tope de velocidad, vetos y permisos.',
     'Ejecuta la acción y la registra en la bitácora; el código de motivo es el «porqué» reproducible del paso.'),
])

# ------------------------------------------------------------------ 3.3
c1, c2, c2b, c3 = E['C01'], E['C02'], E['C02b'], C3['forced']
fill(T[4], [
    ('C-01 RNA', 'Salida de la RNA en el paso 5: se reemplaza la predicción real (libre, p=1,00) por barranco '
                 'p=0,90.',
     'Dos misiones idénticas, Marte, semilla 42, 4 pasos previos iguales. Solo cambia la salida de la RNA.',
     f'Sin intervención: {c1["before"]["reason"]}, avanza a {c1["before"]["moved"]}. Con intervención: '
     f'{c1["after"]["reason"]}, no avanza, veto «{c1["after"]["vetoes"][0]}» y nueva ruta '
     f'{c1["after"]["route"][:3]}…',
     'La salida de la RNA cambia la acción (avanzar → replanificar) y la ruta: no es decorativa.'),
    ('C-02 difuso', 'Velocidad crisp del paso 5: el valor real 0,853 se fuerza a 0,05 y, en una segunda prueba, '
                    'a 0,40.',
     'Mismas misiones (semilla 42, 4 pasos previos). Solo cambia la salida del difuso.',
     f'0,853 → {c2["before"]["reason"]}, 2 celdas {c2["before"]["moved"]}. Con 0,05 → '
     f'{c2["after"]["reason"]}, 0 celdas. Con 0,40 → {c2b["after"]["reason"]}, 1 celda '
     f'{c2b["after"]["moved"]}.',
     'La velocidad difusa decide si el rover se detiene y cuántas celdas avanza por paso.'),
    ('C-03 AG', 'Ruta elegida por el AG en la planificación inicial: se fuerza la candidata C (índice 2) en lugar '
                'de la A.',
     'Misma semilla 42, mismo mapa y mismo instante (paso 0). Solo cambia la candidata elegida.',
     f'Ruta A (fitness {f(c3["A"]["fitness"], 3)}, {c3["A"]["dist"]} celdas) → posiciones {c3["pos_a"]}. '
     f'Ruta C (fitness {f(c3["B"]["fitness"], 3)}, {c3["B"]["dist"]} celdas) → posiciones {c3["pos_b"]}. Misión '
     f'completa: {c3["sum_a"]["steps"]} → {c3["sum_b"]["steps"]} pasos y batería final '
     f'{f(c3["sum_a"]["battery_left"], 1)} → {f(c3["sum_b"]["battery_left"], 1)} %.',
     'El movimiento del rover sigue la salida del AG. Además, el peso de energía 1 → 5 cambia la ruta inicial '
     '(42 → 34 celdas, 6 → 5 objetivos).'),
])
after(T[4], 'Evidencia E-09: script evidencias/scripts/evidence.py (funciones twin, C01, C02) y c03.py. Las tres '
            'pruebas comparan dos misiones con la misma semilla y el mismo estado, y cambian solo la salida de una '
            'técnica.', template_p=BODY, size=Pt(9))

# ------------------------------------------------------------------ 4.1
fill(T[5], [
    ('Proximidad/LIDAR', '0–20 m (proximidad); Δelevación en m (LIDAR/altimetría).',
     'Ruido gaussiano σ=0,05 en la lectura, más σ=0,8·(1+2·(1−vis)) en el rasgo de la RNA. La falla de sensor '
     'inyecta NaN, ∞ o ausencia durante 8 pasos.',
     'nav_valid exige un valor finito en [0, 20]. Si es inválido: distancia difusa = 2 m (conservadora), la RNA '
     'no predice (rna_error) y se avanza en modo degradado o se detiene; si fallan los dos, R02.',
     'RNA (rasgos), difuso (distancia), supervisor (borde de barranco: Δ < −5 m confirma el barranco).'),
    ('Inclinación/vibración', 'Pendiente 0–45° (= 3·|Δelev|, saturada); vibración 0–20 m/s².',
     'Pendiente con ruido σ=2° en el rasgo. Vibración = 0,15·|Δ| + ruido, +1,5 con un sismo o meteorito (2,5 en '
     'telemetría).',
     'Recorte a [0, 45]; si la pendiente no es finita, el difuso usa 20° (conservador).',
     'RNA (rasgos), difuso (pendiente), costo energético (+0,01·pendiente).'),
    ('Temperatura/radiación', '°C (exterior, por planeta: Marte −63 °C); índice de radiación 0,1 (constante '
                              'simulada).',
     'Ruido σ=0,05 °C. Una ola de calor suma +40 °C exterior y +35 °C interna durante 12 pasos.',
     'T interna = 20 + 0,1·(T_ext − 20); validación de finitud.',
     'Difuso (regla de temperatura) y supervisor (R01 si T interna > 70 °C).'),
    ('Batería, visibilidad, posición', '% [0–100]; visibilidad [0–1] (1 de día, 0,6 de noche, 0,2 con '
                                       'tormenta); (fila, columna) en la cuadrícula.',
     'La batería no es negativa (recorte en 0). La visibilidad baja aumenta el ruido de los rasgos y el consumo. '
     'Sin ruido en la posición (supuesto).',
     'La visibilidad se recorta a [0,35; 1] para la RNA.',
     'Difuso (batería), supervisor (R00, R06, R07, R09), AG (presupuesto de ida y vuelta), consumo.'),
])

# ------------------------------------------------------------------ 4.2
nn = E['nn']
dist = nn['class_distribution']
write(P[34],
      'Generador: neural.generate_training_data(seed=0, map_count=18, samples_per_map=120), con 2160 muestras. '
      'Cada mapa es un World de 12×10 con dificultad rotativa (baja/media/alta) y 12 barrancos sintéticos (de '
      '−7 a −12 m). La verdad del terreno es una propiedad del simulador: «barranco» si la celda destino es un '
      'barranco o Δelevación < −5 m; «obstáculo» si es un obstáculo; si no, «libre». La red nunca recibe la '
      'pertenencia ni el indicador determinista de borde: solo rasgos con ruido de observación (σ distancia = '
      '0,8 m, σ Δelev = 1,3 m, σ pendiente = 2°, σ textura = 0,22) y un sesgo por mapa en la distancia.\n'
      'Prevención de fuga: los 18 mapas se permutan con la semilla y se dividen 60/20/20 por mapa: '
      f'entrenamiento {nn["split_maps"]["train"]}, validación {nn["split_maps"]["validation"]}, prueba '
      f'{nn["split_maps"]["test"]}. Ningún mapa aparece en dos particiones, y el escalador se ajusta solo con '
      'entrenamiento.\n'
      f'Distribución de clases (libre/obstáculo/barranco): entrenamiento {dist["train"]["libre"]}/'
      f'{dist["train"]["obstaculo"]}/{dist["train"]["barranco"]} (1200), validación '
      f'{dist["validation"]["libre"]}/{dist["validation"]["obstaculo"]}/{dist["validation"]["barranco"]} (480), '
      f'prueba {dist["test"]["libre"]}/{dist["test"]["obstaculo"]}/{dist["test"]["barranco"]} (480). Las clases '
      'están desbalanceadas (≈ 80 % libre), por eso se informan el macro-F1 y el recall de barrancos, y no solo la '
      'exactitud. (E-04)')

# ------------------------------------------------------------------ 5.1
fill(T[6], [
    (None, 'Clasificar la celda objetivo (siguiente y la de dos pasos adelante) en libre, obstáculo o barranco.'),
    (None, '6 rasgos: distancia, pendiente, Δelevación, textura, visibilidad, vibración. Normalización z-score '
           '(StandardScaler) ajustada solo con los mapas de entrenamiento.'),
    (None, 'MLP 6 → 32 → 16 → 3; ReLU en las capas ocultas; salida softmax de 3 clases (MLPClassifier, '
           'scikit-learn).'),
    (None, f'Optimizador Adam, tasa inicial 0,003, máx. 200 épocas (convergió en {nn["iterations"]}), L2 '
           'α = 0,0001 (valor por defecto), sin early stopping, random_state = 0. Umbral de confianza para el '
           f'veto: 0,65. Tiempo offline de entrenamiento: {f(E["nn_train_s"], 2)} s en CPU.'),
    (None, 'Partición 10/4/4 mapas (1200/480/480 muestras). Baseline: clase mayoritaria «libre» '
           f'(exactitud {f(nn["validation"]["majority_baseline"], 3)} en validación y '
           f'{f(nn["test"]["majority_baseline"], 3)} en prueba).'),
])

# ------------------------------------------------------------------ 5.2
v, t = nn['validation'], nn['test']
fill(T[7], [
    ('Accuracy', f(v['accuracy'], 4), f(t['accuracy'], 4),
     f'Supera al baseline mayoritario ({f(v["majority_baseline"], 3)} / {f(t["majority_baseline"], 3)}).'),
    ('Macro-F1', f(v['macro_f1'], 4), f(t['macro_f1'], 4),
     'Todos los errores ocurren entre obstáculo y barranco; «libre» no tiene errores.'),
    ('Recall de barrancos', f(v['barranco_recall'], 4), f(t['barranco_recall'], 4),
     f'Barrancos no detectados: 3 de 47 (val.) y 2 de 50 (prueba), confundidos con obstáculo. Ninguno se predice '
     'como libre, así que la celda igual queda vetada.'),
    ('Matriz de confusión', f'{v["confusion_matrix"]} (Figura 3)', f'{t["confusion_matrix"]} (Figura 3)',
     'Filas = clase real (libre, obstáculo, barranco); columnas = clase predicha.'),
    ('Calibración de confianza (si aplica)', f'ECE = {f(v["calibration_error"], 4)}',
     f'ECE = {f(t["calibration_error"], 4)}',
     'Error de calibración esperado con 10 bins: la confianza se usa como umbral (0,65) y está bien calibrada '
     'en datos sintéticos.'),
])
cap = picture(T[7], 'fig_nn_curves.png',
              'Figura 2. Pérdida y exactitud por época (repetición de partial_fit con la misma semilla y los mismos '
              'datos). Fuente: NeuralPerception.train, report["history"]. (E-05)', 15.5)
picture(cap, 'fig_nn_confusion.png',
        'Figura 3. Matrices de confusión en validación y prueba (mapas no vistos). Semilla 0. (E-05)', 13)

# ------------------------------------------------------------------ 5.3
ex = E['rna_example']
feat = ex['features']
write(P[42],
      f'Observación real: misión Marte, semilla 42, paso {ex["step"]}, celda objetivo {ex["cell"]}.\n'
      f'Lecturas → rasgos: distancia {f(feat["distance"], 2)} m, pendiente {f(feat["slope"], 2)}°, Δelevación '
      f'{f(feat["elevation_delta"], 2)} m, textura {f(feat["texture"], 3)}, visibilidad {f(feat["visibility"], 2)}, '
      f'vibración {f(feat["vibration"], 3)} m/s².\n'
      'Normalización (z-score): [' + '; '.join(f(x, 3) for x in ex['normalized']) + '].\n'
      f'Capas ocultas: capa 1 con 32 neuronas ({f(ex["activations"][0]["active_fraction"] * 100, 1)} % activas, '
      f'máx. {f(ex["activations"][0]["max"], 2)}); capa 2 con 16 neuronas '
      f'({f(ex["activations"][1]["active_fraction"] * 100, 1)} % activas, máx. {f(ex["activations"][1]["max"], 2)}).\n'
      f'Probabilidades: libre {ex["probabilities"]["libre"]:.5f}; obstáculo {ex["probabilities"]["obstaculo"]:.6f}; '
      f'barranco {ex["probabilities"]["barranco"]:.6f} → riesgo {ex["risk"]:.6f}.\n'
      f'Efecto: el supervisor registra «RNA: libre p=1,00» como permiso; el difuso (regla 5, fuerza 0,876) da '
      f'v = {f(ex["crisp"], 3)}; la decisión es {ex["reason"]}, y como v ≥ 0,65 y el riesgo de la celda +2 es '
      f'< 0,3, el rover avanza 2 celdas {ex["moved"]}. La batería queda en {f(ex["battery"], 3)} %.\n'
      'Contraste (CA-06): cuando, en la vista de prueba, la distancia pasa a 0,05 m, Δelev a −10 m, la pendiente a '
      '30° y la vibración a 1,5, la RNA pasa de libre (p=1,00) a barranco (p=1,00), riesgo 1,0. En la misión '
      'real (paso 2 con un barranco inyectado en [3, 0]), la RNA predijo barranco con p=0,9997 y el supervisor '
      'vetó con R04 (sensor de borde). (E-06)')

# ------------------------------------------------------------------ 6.1
fill(T[8], [
    ('Distancia', '0–20 m (distancia al primer peligro conocido o predicho en las 4 celdas siguientes de la '
                  'ruta: (k−1)·5+1 m; 20 si no hay peligro).',
     'cerca / media / lejos', 'cerca trap(0,0,2,6); media tri(2,9,15); lejos trap(10,15,20,20)'),
    ('Batería', '0–100 %', 'crítica / baja / alta', 'crítica trap(0,0,8,18); baja tri(10,30,55); alta '
                                                     'trap(40,65,100,100)'),
    ('Pendiente', '0–45°', 'plana / media / fuerte', 'plana trap(0,0,4,12); media tri(5,20,32); fuerte '
                                                      'trap(25,35,45,45)'),
    ('Velocidad', '0–1 (salida; universo discretizado en 201 puntos)', 'parar / lenta / moderada / rápida',
     'parar trap(0,0,0,01,0,06); lenta tri(0,03,0,18,0,35); moderada tri(0,25,0,5,0,75); rápida '
     'trap(0,6,0,85,1,1)'),
    ('Temperatura interna', '−273,15 a 1000 °C', 'fría / templada / caliente',
     'fría trap(−273,15,−273,15,−60,0); templada tri(−30,20,70); caliente trap(40,90,1000,1000)'),
])

# ------------------------------------------------------------------ 6.2
rules = [
    ('R-01', 'distancia es cerca', 'velocidad parar', 'Un peligro a ≤ 6 m exige detenerse: es la regla de '
                                                     'mayor prioridad física.'),
    ('R-02', 'batería es crítica', 'velocidad lenta', 'A menor velocidad, menor consumo por celda '
                                                      '(0,7+0,6·v); así se estira la autonomía.'),
    ('R-03', 'pendiente es fuerte Y batería es alta', 'velocidad lenta', 'Una pendiente fuerte aumenta el '
                                                                        'riesgo de vuelco y el consumo, aunque '
                                                                        'sobre energía.'),
    ('R-04', 'pendiente es media Y distancia es media', 'velocidad lenta', 'Dos factores de riesgo moderado '
                                                                          'combinados justifican la cautela.'),
    ('R-05', 'batería es alta Y pendiente es plana Y distancia es lejos', 'velocidad rápida',
     'En condiciones ideales conviene ganar tiempo (avance de 2 celdas).'),
    ('R-06', 'batería es baja Y distancia es media', 'velocidad lenta', 'Con poca energía y un peligro en '
                                                                       'rango medio se prioriza la '
                                                                       'conservación.'),
    ('R-07', 'distancia es media Y pendiente es plana', 'velocidad moderada', 'Hay un peligro a la vista, pero el '
                                                                             'terreno es fácil: se avanza con '
                                                                             'margen.'),
    ('R-08', 'temperatura es caliente', 'velocidad parar', 'Protege la electrónica (ola de calor). El '
                                                          'supervisor aplica R01 si se supera el límite.'),
    ('R-09', 'temperatura es fría', 'velocidad lenta', 'El frío extremo reduce el rendimiento mecánico y de las '
                                                      'baterías.'),
    ('R-10', 'batería es alta Y distancia es media Y temperatura es templada', 'velocidad moderada',
     'Hay buenas condiciones, pero el peligro ya está en el horizonte de la ruta.'),
    ('R-11', 'batería es baja Y distancia es lejos', 'velocidad moderada', 'Sin peligro cercano, una velocidad '
                                                                          'moderada equilibra el tiempo y la '
                                                                          'energía.'),
    ('R-12', 'distancia es lejos Y pendiente es media', 'velocidad moderada', 'Una pendiente media sin peligro '
                                                                             'cercano permite un avance '
                                                                             'moderado.'),
]
fill(T[9], rules)

# ------------------------------------------------------------------ 6.3
far, near, multi = E['fuzzy_far'], E['fuzzy_near'], E['fuzzy_multi']
write(P[49],
      'Inferencia (FuzzyController.infer, src/ares/fuzzy.py): el AND de cada antecedente es el mínimo de los '
      'grados; cada regla recorta su conjunto de salida con min(fuerza, μ). La agregación es el máximo punto a '
      'punto sobre 201 puntos, y la desdifusificación es el centroide ∫v·μ(v)dv / ∫μ(v)dv (regla del trapecio).\n'
      'Caso CA-05 (batería 60 %, pendiente 5°, temperatura 20 °C): con distancia 10 m, los grados son media 0,833; '
      'alta 0,800; plana 0,875; templada 1,0. Se activan R-07 (min = 0,833) y R-10 (min = 0,800), ambas hacia '
      f'«moderada», y el centroide da v = {f(far["speed"], 3)}. Con distancia 1 m, el grado «cerca» es 1,0 y se '
      f'activa solo R-01 (1,0) hacia «parar», con centroide v = {f(near["speed"], 4)}. En la misión, v < 0,08 '
      'provoca R12_DIFUSO_PARAR.\n'
      'Caso con varias reglas (distancia 12 m, batería 45 %, pendiente 22°): se activan R-04 (0,5), R-06 (0,4), '
      f'R-10 (0,2), R-11 (0,4) y R-12 (0,4), que combinan las salidas «lenta» y «moderada» → v = '
      f'{f(multi["speed"], 3)}.\n'
      'Paso real (semilla 42, paso 2, barranco inyectado): el sensor de borde fija la distancia en 1 m y se activan '
      'R-01 (1,0) y R-03 (0,179) → v = 0,123; el supervisor aplica el veto R04, que tiene prioridad.\n'
      'Fallback: si ninguna regla se activa (área agregada = 0), la salida es v = 0 con motivo SIN_REGLAS_ACTIVAS '
      '(verificado con una base vacía); una entrada NaN o fuera de rango devuelve v = 0 con ENTRADA_INVALIDA. En la '
      'práctica, la base de 12 reglas cubre el dominio: un barrido de 41×21×19 combinaciones (distancia × batería '
      '× pendiente, T = 20 °C) no encontró ninguna sin reglas activas. (E-07)')
picture(P[49], 'fig_fuzzy.png',
        'Figura 4. Funciones de membresía con el punto de entrada (línea punteada), conjuntos de salida y curva '
        'agregada con centroide para d = 10 m y d = 1 m. (E-07)')

# ------------------------------------------------------------------ 7.1
fill(T[10], [
    (None, 'K = 3 puntos de paso (fila, columna). Decodificación: inicio → p1 → p2 → p3 → meta, uniendo cada tramo '
           'con BFS de 4 vecinos sobre el mapa creído y sin bajar bordes de más de 5 m. Un punto de paso '
           'inalcanzable se omite. Los ciclos se permiten (la ruta puede repetir celdas), pero el costo los '
           'penaliza por distancia, energía y tiempo.'),
    (None, 'Población 30 y generaciones 30, configurables en el panel (30–120 y 30–150). Parada temprana tras 10 '
           'generaciones sin mejora; se conserva el mejor factible global. En la ejecución inicial (semilla 42) se '
           'detuvo en la generación 14.'),
    (None, 'Torneo de tamaño 3, que ordena primero por factibilidad y después por fitness.'),
    (None, 'Cruce de un punto con probabilidad 0,85. Mutación por gen con p = 0,25 (lo reemplaza por una celda '
           'libre al azar) más el intercambio de dos genes con p = 0,25 (cambia el orden de visita). Elitismo: '
           'los 2 mejores pasan sin cambios.'),
    (None, 'repair(): redondea y recorta las coordenadas al mapa, reemplaza NaN y valores no numéricos, y lleva '
           'cada gen bloqueado a la celda libre más cercana. Las restricciones duras (fuera del mapa, colisión o '
           'barranco, inalcanzable, límite térmico, batería insuficiente para la ruta más el retorno) suman una '
           'penalización P = (1+Σw)·n_violaciones = 9 por violación, mayor que cualquier recompensa posible.'),
    (None, 'Laberinto: factibilidad con BFS y bordes de barranco dirigidos. Viajero: el orden de visita de los '
           'sitios surge de los puntos de paso, y con varios destinos del operador un AG de permutaciones '
           '(optimize_visit_order: cruce OX, mutación por intercambio e inversión 2-opt) minimiza el recorrido. '
           'Mochila binaria: no implementada como subproblema propio.'),
])

# ------------------------------------------------------------------ 7.2
vf = E['ga_verify']
cp = vf['components']
write(P[55],
      'F(x) = 3·S − 1·D − 1·E − 2·R − 1·T − P (pesos por defecto, configurables en el panel F).\n'
      'S (ciencia) = objetivos pendientes que cruza la ruta / objetivos pendientes (5 sitios + 3 instrumentos), '
      'en [0, 1]. Es positivo porque es lo único que se busca maximizar.\n'
      'D (distancia) = celdas / ((16·12 − 1)·(K+1)) = celdas / 764. E (energía) = min(1, celdas·e / 100), con e = '
      '% de batería por celda. R (riesgo) = promedio del riesgo estimado en las celdas de la ruta (RNA; 0,1 en '
      'celdas nunca observadas y 1,0 en peligros conocidos). T (tiempo) = celdas·t_paso / 764. P = 9 por cada '
      'restricción dura violada.\n'
      'Justificación: la ciencia pesa 3 porque es el objetivo de la misión; el riesgo pesa 2 porque un error de '
      'percepción cuesta el rover; la distancia, la energía y el tiempo pesan 1 cada uno, ya normalizados a [0, 1]. '
      'La batería no es un término blando: se exige como restricción dura (ruta + retorno ≤ batería).\n'
      f'Cálculo verificable (candidata A, semilla 42, paso 0; e = 0,5445 %/celda, 42 celdas): S = 6/8 = 0,75; '
      f'D = 42/764 = {f(cp["distance"], 4)}; E = 42·0,5445/100 = {f(cp["energy"], 4)}; R = {f(cp["predicted_risk"], 2)}; '
      f'T = {f(cp["time"], 4)}; P = 0.\n'
      f'F = 3·0,75 − 0,0550 − 0,2287 − 2·0,10 − 0,0550 − 0 = {f(vf["recomputed"], 4)} (el motor informa '
      f'{f(vf["reported"], 4)}; la diferencia es de redondeo). (E-08)')

# ------------------------------------------------------------------ 7.3
cands = E['ga_candidates']
inf = EX['infeasible']
rows = []
for name, c in zip('ABC', cands):
    k = c['components']
    rows.append((f'{name} (#{c["index"]}{", elegida" if c["index"] == E["ga_chosen"] else ""})',
                 f'{f(k["science"], 2)} ({len(c["science_order"])}/8 objetivos)',
                 f'{c["distance"]} celdas / E={f(k["energy"], 3)} / R={f(k["predicted_risk"], 2)}',
                 f(c['fitness'], 4), 'Sí · sin violaciones'))
rows.append(('D (A con batería 20 %)', f(inf['components']['science'], 2),
             f'{inf["distance"]} celdas / requiere {f(inf["energy_required"], 1)} % (ruta + retorno)',
             f(inf['fitness'], 4), 'No · violación «battery», P = 9'))
fill(T[11], rows)
g5 = E['ga_gen5']
cap = after(T[11],
            f'Ejecución inicial (Marte, semilla 42): población 30, {E["ga_meta"]["generations_run"] + 1} generaciones '
            f'(0–{E["ga_meta"]["generations_run"]}, parada temprana). El mejor fitness sube de '
            f'{f(E["ga_curve"]["best"][0], 3)} (gen. 0) a {f(E["ga_curve"]["best"][4], 3)} (gen. 4) y se estabiliza; el '
            f'fitness medio sube de {f(E["ga_curve"]["mean"][0], 3)} a ≈ 1,0. Generación 5: {g5["tournaments"]} '
            f'torneos, {g5["crossovers"]} cruces y {g5["mutations"]} genes mutados (CA-04). Las candidatas A y B '
            'comparten el orden científico y difieren en el último punto de paso; C visita en otro orden y es 8 '
            'celdas más larga.', template_p=BODY, size=Pt(9))
cap = picture(cap, 'fig_ga_curve.png', 'Figura 5. Mejor fitness y fitness medio por generación (E-08).', 13)
t5 = clone_table(T[11], cap, keep_rows=1)
header(t5, ['Gen. 5 · #', 'Cromosoma (puntos de paso)', 'Componentes S / D / E / R', 'Fitness', 'Factible'])
fill(t5, [(str(i), ' → '.join(str(tuple(p)) for p in r['chromosome']),
           f'{f(r["components"]["science"], 2)} / {f(r["components"]["distance"], 3)} / '
           f'{f(r["components"]["energy"], 3)} / {f(r["components"]["predicted_risk"], 2)}',
           f(r['fitness'], 4), 'Sí' if r['feasible'] else 'No: ' + ', '.join(r['violations']))
          for i, r in enumerate(g5['rows'][:6])])

# ------------------------------------------------------------------ 8.1
write(P[61],
      'Cuadrícula de 16×12 (fila, columna) con elevación uniforme entre 0 y 3 m. Hay 12 % de obstáculos en '
      'dificultad media (5 % baja, 22 % alta), 5 sitios científicos, 3 cajas de instrumentación, el refugio base '
      '(0,0) y un segundo refugio lejano (fila + columna ≥ 18). Se ocultan 4 barrancos (−10 m; 6 en los '
      'experimentos) y el 30 % de los obstáculos; el mapa orbital (belief) no resuelve esos desniveles. Energía: '
      'el consumo por celda depende de la velocidad difusa, la visibilidad y la pendiente; hay recarga solar de '
      'día, +6 %/paso en un refugio hasta el 90 % y +5 % por instrumento. El movimiento es discreto: 0, 1 o 2 '
      'celdas por paso según la velocidad y el riesgo. Una colisión con un obstáculo oculto resta 25 % de '
      'integridad, y entrar a un barranco destruye el rover (se cuenta como violación de seguridad).\n'
      'Eventos (14, inyectables o aleatorios con p = 0–10 % por paso, ponderados por planeta): barranco, batería '
      'baja, día, noche, sismo, meteorito, tormenta de polvo (visibilidad 0,2 durante 15 pasos), corrosión, señal '
      'biológica (anomalía, no confirma vida), alienígena (ficción), falla de sensor (8 pasos), pérdida de enlace '
      '(10 pasos), viento y ola de calor (12 pasos).\n'
      'Rover y sonda: la sonda (gigantes gaseosos) no tiene barrancos, ni recarga solar, ni dron, y espera ante '
      'el viento (R16). Ejemplo real: Júpiter en modo sonda, semilla 42, termina con éxito en 43 pasos con 61,7 % '
      'de batería. (E-03)')
picture(P[61], 'fig_map_demo.png',
        'Figura 6. Marte, semilla 42, guion de demostración (barranco en el paso 1, tormenta en el paso 5, falla de '
        'sensor en el paso 9). Ruta inicial del AG (discontinua) frente a la ruta ejecutada; resultado: éxito en 41 '
        'pasos, 56 celdas, 5/5 sitios, 3/3 instrumentos, 78,9 % de batería, 0 colisiones. (E-03)', 14)

# ------------------------------------------------------------------ 8.2
edge = E['edge']
fill(T[12], [
    ('Barranco o colisión confirmada',
     'Sensor de borde: Δelevación < −5 m en la celda siguiente. Obstáculo: contacto físico o mapa creído.',
     'Veto: no entra, marca el barranco en el mapa creído y replanifica con el AG; filter_routes descarta las '
     'candidatas que cruzan peligros confirmados.',
     'R04_VETO_BARRANCO_CONFIRMADO (paso 2, semilla 42); colisión → R11 en el paso siguiente.'),
    ('Batería 0 o refugio inalcanzable',
     'batería ≤ 0; energy_to_refuge (BFS sobre el mapa creído × costo a v = 0,85) > batería o ∞.',
     'No se mueve: FRACASO (R00) o MODO_SEGURO declarado inalcanzable (R06), sin prometer un rescate; con '
     'margen ×1,25, retorno anticipado (R07).',
     f'R00 (batería 0: {edge["bat0"]["state"]}); R06 (batería 1 %: {edge["bat1"]["state"]}); R07.'),
    ('Límite térmico/presión',
     'Temperatura interna > límite configurable (70 °C por defecto).',
     'Aísla y detiene: MODO_SEGURO y la misión termina. La presión solo se informa (supuesto).',
     'R01_LIMITE_TERMICO (p. ej., una ola de calor en Venus).'),
    ('Sensor crítico inválido',
     'nav_valid: proximidad finita en [0, 20] y LIDAR finito.',
     'Si falla uno, avance degradado (tope 0,3) o detención difusa (distancia conservadora de 2 m); si fallan '
     'los dos, no avanza a ciegas.',
     f'R13 / R12 (falla en el paso 9: {E["demo_sensor"]["reason"]}); R02 si fallan todos '
     f'({edge["all_sensors"]["reason"]}).'),
    ('Evento simultáneo',
     'Varios eventos en el mismo paso (p. ej., meteorito + batería baja).',
     'Orden fijo de evaluación R00 → R16: primero las prohibiciones físicas, después las propuestas de IA.',
     f'Dos ejecuciones idénticas → {edge["simultaneous"]["runs"][0][0]}, batería '
     f'{edge["simultaneous"]["runs"][0][1]} %, misma posición (determinista: {edge["simultaneous"]["identical"]}).'),
])

# ------------------------------------------------------------------ 8.3
write(P[65],
      'MissionState: CONFIGURACION (validación y generación del mapa); EXPLORACION (R14: sensores válidos y ruta '
      'segura); ALERTA (R05 peligro RNA, R08 sismo, R12 parada difusa, R13 avance degradado, R16 viento); '
      'REPLANIFICACION (R04 barranco confirmado, R11 ruta bloqueada o evento); REFUGIO (R07 retorno por energía, '
      'R09 recarga); MODO_SEGURO (R01 térmico, R02 sensores, R03 daño, R06 refugio inalcanzable); EXITO (R15); '
      'FRACASO (R00 recursos agotados, caída en barranco, 10 pasos sin ruta o 400 pasos). El estado de cada paso '
      'es el que fija la decisión del supervisor. Estados observados en la misión de demostración (41 pasos): '
      + ', '.join(f'{k} {v_}' for k, v_ in E['demo_states'].items()) + '; motivos: '
      + ', '.join(f'{k} ×{v_}' for k, v_ in E['demo_reasons'].items()) + '.')
picture(P[65], 'fig_states.png', 'Figura 7. Máquina de estados y códigos de motivo que la disparan.', 15)

# ------------------------------------------------------------------ 9.1
write(P[69],
      'El panel es un centro de control de una sola pantalla (web/index.html) que llama al motor Python: en Colab '
      'mediante google.colab.kernel.invokeFunction, en local con server.py y en la versión web con Pyodide. '
      'Controles disponibles: planeta (8 cuerpos) y modo, política (híbrido, 3 ablaciones, 2 baselines), semilla, '
      'dificultad, batería inicial, duración de paso, eventos aleatorios (0–10 %), iniciar/pausa, paso, reiniciar, '
      'velocidad ×0,5–×4, 14 eventos (incluidos noche y barranco), edición del terreno real, destinos del '
      'operador (hasta 8), pesos del fitness (prioridades científicas), selector de ejecución y generación del AG, '
      'modo prueba del difuso (clic en las curvas) y de la RNA (valores editables), línea de tiempo para repetir '
      'la misión y comparación de políticas con n semillas.\n'
      'La Figura 8 es una captura real (Chromium sin interfaz, 1920×1080) de Marte, semilla 42, paso 2, tras '
      'inyectar un barranco delante del rover. Panel A: telemetría con unidades y estado (proximidad 0,00 m, '
      'LIDAR −8,9 m → «BARRANCO»). Mapa: ruta del AG y estado REPLANIFICACION con R04. Panel D: la RNA predice '
      'barranco con 1,000 en la celda (3, 0) y muestra «veto del supervisor (p ≥ 0,65)», con métricas de prueba '
      '(exactitud 0,994, macro-F1 0,979, recall de barrancos 0,960). Panel E: 2 de 12 reglas activas, centroide '
      '0,123. Panel F: ejecución #1 del AG en el paso 2, cromosomas y desglose del fitness. Panel G: bitácora con '
      'los pasos 001 (R14) y 002 (R04). (E-02)')
picture(P[69], 'ui_main.png',
        'Figura 8. Panel de control real (servidor local, Marte, semilla 42, paso 2, veto R04). (E-02)', 17)

# ------------------------------------------------------------------ 9.2
row = E['export']['sample_row']
fill(T[13], [
    ('Paso/semilla/escenario', 'step (entero), t [s], seed (entero), policy (texto); la configuración completa '
                               'va en el JSON.', 'HybridMission.step / export_json',
     f'step={row["step"]}, t={row["t"]}, seed={row["seed"]}, policy={row["policy"]}'),
    ('Sensores y validez', 'sensors (JSON: m, °, °C, Pa, %), nav_valid (bool por sensor), edge_cliff (bool)',
     'SensorSuite.observe + validación', 'distance 0,0; elevation_delta −8,93; slope 26,8; nav_valid '
                                         '{lidar: true, proximidad: true}; edge_cliff true'),
    ('Probabilidades RNA', 'rna (JSON: label, confidence, probabilities, low_confidence), rna_error',
     'NeuralPerception.predict', 'barranco, confianza 0,9997; {libre 0,0, obstáculo 0,0003, barranco 0,9997}'),
    ('Membresías, reglas, crisp', 'fuzzy (JSON: speed, caution, rules=[[id, fuerza]]), crisp_speed [0–1]',
     'FuzzyController.infer', 'rules [[1, 1,0], [3, 0,179]]; crisp_speed 0,1232'),
    ('Ruta, componentes fitness', 'route (12 primeras celdas), ga (JSON: mode, reason, chosen, best_fitness, '
                                  'rejected); componentes completos en el JSON de la misión',
     'GeneticPlanner.plan + filter_routes', 'ga {mode: ag, reason: R04…, chosen: 0, best_fitness: 2,0258}'),
    ('Acción, veto, código de motivo', 'action, reason, explanation, vetoes, permitted_by, state, battery [%], '
                                       'health [%]', 'SafetySupervisor.decide',
     'replanificar; R04_VETO_BARRANCO_CONFIRMADO; vetoes [«Barranco confirmado por sensor de borde»]; '
     'REPLANIFICACION; batería 98,882'),
])
after(T[13], f'Verificación (E-12): la misión de demostración se exportó a ares_x_traza_semilla42.csv '
             f'({E["export"]["csv_rows"]} filas × {len(E["export"]["csv_cols"])} columnas) y '
             f'ares_x_mision_semilla42.json (claves {", ".join(E["export"]["json_keys"])}; '
             f'{E["export"]["json_trace"]} pasos). Ambos se reimportaron sin errores con pandas.read_csv y '
             'json.load, y las filas coinciden con la traza en memoria.', template_p=BODY, size=Pt(9))

# ------------------------------------------------------------------ 10
dc = E['demo_cliff']['record']
b12 = C3['bat12']
fill(T[14], [
    ('CA-01', 'Marte, semilla 42, 12 pasos (test_ca01) y misión completa en el panel.',
     '≥ 10 pasos visibles; telemetría e historial consistentes.',
     'Pasos 1–12 consecutivos, movimientos contiguos (distancia de Manhattan 1), batería en [0, 100] y más de 10 '
     'celdas recorridas. La misión de demostración completa 41 pasos con éxito. (E-02, E-03)', 'Pasa'),
    ('CA-02', 'Semilla 42; paso 1; inyectar «Barranco» delante (celda [3, 0]); paso.',
     'Se detiene antes; se muestran la RNA, las reglas difusas y el supervisor; replanifica.',
     f'Paso 2: {dc["reason"]}, el rover queda en {dc["position"]}; RNA barranco p={dc["rna"]["confidence"]}; '
     f'reglas {dc["fuzzy"]["rules"]}, v={dc["crisp_speed"]}; AG re-ejecutado (fitness '
     f'{E["demo_cliff"]["ga"]["best_fitness"]}); nunca entra al barranco; 0 violaciones. (E-02)', 'Pasa'),
    ('CA-03', 'Semilla 42, batería inicial 12 %; además, batería forzada a 1 % en el paso 13.',
     'Prioriza un refugio alcanzable o explica que no existe alternativa segura.',
     f'Con 12 %, el AG restringe el plan a los objetivos alcanzables con retorno: {b12["samples"]}/5 sitios y '
     f'{b12["instruments"]}/3 instrumentos; termina en EXITO con {f(b12["battery_left"], 1)} % (mínimo 3,5 %). '
     f'Con 1 % lejos del refugio (posición [7, 7]): {edge["bat1"]["reason"]} → {edge["bat1"]["state"]}, con explicación. '
     '(E-10)', 'Pasa'),
    ('CA-04', 'Semilla 42, paso 1, panel F: ejecución 1, generación 5.',
     '≥ 3 cromosomas con fitness y una operación efectiva de cruce o mutación.',
     f'Se muestran 8 cromosomas con fitness y componentes; {g5["crossovers"]} cruces y {g5["mutations"]} genes '
     'mutados en esa generación. (E-08)', 'Pasa'),
    ('CA-05', 'Laboratorio difuso, modo prueba: distancia 10 → 1 m (batería 60 %, pendiente 5°).',
     'Cambian las curvas, las reglas disparadas y la velocidad.',
     f'10 m: R-07 y R-10 → v={f(far["speed"], 3)}; 1 m: R-01 → v={f(near["speed"], 3)}. (E-07)', 'Pasa'),
    ('CA-06', 'Laboratorio RNA, modo prueba: cambiar distancia, Δelevación, pendiente y vibración.',
     'Las probabilidades se actualizan; se puede consultar el conjunto de prueba y el recall de barrancos.',
     f'libre p=1,00 → barranco p=1,00. Prueba: n=480, recall de barrancos {f(t["barranco_recall"], 2)}, matriz '
     'de confusión visible. (E-05, E-06)', 'Pasa'),
    ('CA-07', 'Configurar Júpiter + ruedas.',
     'Bloquea el inicio con una explicación científica y propone el modo sonda.',
     f'Error: «{edge["jupiter"]["error"]}». En modo sonda, la misión con semilla 42 termina con éxito en 43 '
     'pasos. (E-10)', 'Pasa'),
    ('CA-08', 'Misma semilla: híbrido frente a ablaciones; exportar.',
     'Comparación controlada con métricas y trazas exportadas.',
     '6 políticas × 20 semillas (0–19) × 3 escenarios con las mismas semillas por política; exportación de '
     'exp_*.csv, experiments.json y la traza CSV/JSON. (E-11, E-12)', 'Pasa'),
])
after(T[14], 'Pruebas automáticas: 131 pruebas de los módulos núcleo y de aceptación (tests/test_h1_physics.py, '
             'test_h2_*.py, test_h3_hybrid.py) pasan en 33,1 s (pytest, 23-11-2026). La suite completa del '
             'repositorio declara 458 pruebas, incluidas las de navegador; esa suite completa no se volvió a '
             'ejecutar para este informe. (E-10)', template_p=BODY, size=Pt(9))

lid = edge['lidar']
fill(T[15], [
    ('Batería 0%, 1%, y refugio distante',
     f'0 %: no se mueve, batería 0, {edge["bat0"]["reason"]} → FRACASO, nunca negativa. 1 % en la posición [7, 7]: '
     f'{edge["bat1"]["reason"]} → MODO_SEGURO, se declara inalcanzable.'),
    ('LIDAR 0, NaN o infinito; fallo de todos los sensores',
     f'0, NaN e ∞ son lecturas inválidas para validate(). La RNA rechaza 0 («{lid["0"]["rna"]}») y NaN/∞ («'
     f'{lid["NaN"]["rna"]}»), y la misión frena. Si fallan la proximidad y el LIDAR: {edge["all_sensors"]["reason"]}, '
     '0 celdas movidas.'),
    ('Barranco súbito y ausencia de ruta',
     f'Barranco en [3, 0]: {edge["cliff"]["reason"]}, el rover queda en {edge["cliff"]["pos"]}. Rover encerrado '
     f'por obstáculos: gana la prioridad física {edge["no_route"]["last"]} (no hay refugio alcanzable), '
     'MODO_SEGURO. Sin ruta pero con refugio alcanzable: R10_SIN_RUTA y fracaso tras 10 pasos '
     '(test_no_route_reports_no_solution).'),
    ('Mutación inválida; reglas difusas sin activación',
     f'repair({edge["repair"]["input"]}) → {edge["repair"]["output"]}, sin excepción. Una base de reglas vacía '
     'da v = 0 con SIN_REGLAS_ACTIVAS; una entrada NaN da v = 0 con ENTRADA_INVALIDA.'),
    ('Júpiter en modo ruedas; configuración imposible',
     f'Júpiter + ruedas: rechazado con explicación. Batería NaN: «{edge["nan_slider"]}». Batería 150: '
     f'«{edge["impossible"]}».'),
    ('Misma semilla/configuración; eventos simultáneos',
     f'Dos misiones con semilla 7: trazas JSON idénticas ({edge["same_seed"]}). Meteorito + batería baja en el '
     f'mismo paso: mismo resultado en dos ejecuciones ({edge["simultaneous"]["identical"]}). Mapa sin sitios '
     f'científicos: no hay división por cero y la misión recupera los instrumentos y termina en '
     f'{edge["no_science"]["state"]}.'),
])

# ------------------------------------------------------------------ 11.1
def exp_row(label, rec):
    return (label, str(rec['n']), f(rec['success']['media'] * 100, 0) + ' %', pm(rec, 'collisions', 2),
            pm(rec, 'battery_left') + ' %', pm(rec, 'distance') + ' celdas', pm(rec, 'steps') + ' pasos',
            f'Mediana batería {f(rec["battery_left"]["mediana"], 1)}; IQR batería {f(rec["iqr"]["battery_left"], 1)}; '
            f'IQR pasos {f(rec["iqr"]["steps"], 1)}')


order = [('Baseline distancia', 'control'), ('AG puro', 'ag_puro'), ('Híbrido completo', 'hibrido'),
         ('Ablación 1: sin RNA', 'sin_rna'), ('Ablación 2: sin difuso', 'sin_difuso'),
         ('Ablación 3: sin AG', 'sin_ag')]
fill(T[16], [exp_row(lbl, std[p]) for lbl, p in order])
note = after(T[16], 'Escenario estándar: Marte, dificultad media, 6 barrancos ocultos, semillas 0–19 idénticas para '
                    'todas las políticas, batería 100 %. Valores: media ± DE (ddof = 1). Energía final = batería '
                    'restante (%). Tiempo = pasos de simulación. Baseline distancia = ruta más corta (BFS voraz) sin '
                    'RNA, sin difuso (v = 0,5 fija) y sin modelo de riesgo; AG puro = AG con riesgo estimado fijo de '
                    '0,15 y sin RNA ni difuso. El entrenamiento de la RNA (offline, 0,55 s) se hace una vez y se '
                    'reutiliza; el tiempo de decisión online se informa abajo. (E-11)', template_p=BODY, size=Pt(9))
extra = clone_table(T[16], note, keep_rows=1)
header(extra, ['Condición (estándar)', 'Violaciones seg.', 'Barrancos evitados (R04)', 'Peligros evitados (RNA)',
               'Ciencia [0–1]', 'Replanif.', 'Decisión online', 'Tiempo total'])
fill(extra, [(lbl, pm(std[p], 'safety_violations', 2), pm(std[p], 'cliffs_avoided', 2),
              pm(std[p], 'hazards_avoided', 2), pm(std[p], 'science', 2), pm(std[p], 'replans', 2),
              f(std[p]['decision_ms']['media'], 1) + ' ms/paso', f(std[p]['wall_s_mean'], 2) + ' s/misión')
             for lbl, p in order])
last = after(extra,'Robustez en otros escenarios (20 semillas cada uno): «Con eventos» inyecta '
                                   'barranco (paso 3), tormenta (8), sismo (14), falla de sensor (20) y alienígena '
                                   '(26); «Batería baja» parte con 25 %.', template_p=BODY, size=Pt(9))
for sc in ('eventos', 'bateria_baja'):
    recs = {r['policy']: r for r in X[sc]['records']}
    tb = clone_table(T[16], last, keep_rows=1)
    header(tb, [X[sc]['label'], 'Semillas (n)', 'Éxito %', 'Colisiones', 'Energía final', 'Distancia', 'Tiempo',
                'Violaciones seg.'])
    fill(tb, [(lbl, str(recs[p]['n']), f(recs[p]['success']['media'] * 100, 0) + ' %', pm(recs[p], 'collisions', 2),
               pm(recs[p], 'battery_left') + ' %', pm(recs[p], 'distance'), pm(recs[p], 'steps'),
               pm(recs[p], 'safety_violations', 2)) for lbl, p in order])
    last = after(tb, '', template_p=BODY)
picture(last, 'fig_experiments.png',
        'Figura 9. Éxito, colisiones y pasos por política y escenario (20 semillas; barras de error = DE). (E-11)')

# ------------------------------------------------------------------ 11.2
ev = {r['policy']: r for r in X['eventos']['records']}
lb = {r['policy']: r for r in X['bateria_baja']['records']}
write(P[83],
      'Seguridad: el híbrido es la única configuración con 100 % de éxito, 0 colisiones y 0 violaciones en el '
      'escenario estándar, y mantiene 0 colisiones y 0 violaciones con eventos (95 % de éxito: 1 de 20 misiones '
      'no terminó con éxito). Las políticas sin modelo de riesgo (control y AG puro) chocan entre 1,25 y 1,95 '
      'veces por misión con obstáculos ocultos y fallan entre el 20 y el 35 % de las misiones.\n'
      'RNA: quitarla es lo más costoso: el éxito baja de 100 % a 40 % (30 % con eventos) y aparecen caídas en '
      f'barrancos (violaciones {f(std["sin_rna"]["safety_violations"]["media"], 2)} por misión). El mecanismo '
      'se ve en el código: con el difuso activo, el rover avanza 2 celdas cuando v ≥ 0,65 y el riesgo de la celda '
      '+2 es < 0,3, pero el sensor de borde solo verifica la celda siguiente. Con RNA, la celda +2 tiene un riesgo '
      'predicho; sin RNA, queda con el valor previo de 0,1 y el segundo avance cae en barrancos no detectados. Es '
      'una interacción entre técnicas, no un efecto aislado de la percepción.\n'
      'Difuso: sin él, el éxito se mantiene (100 %), pero el tiempo casi se duplica (74,0 frente a 38,3 pasos) '
      'porque la velocidad fija 0,5 nunca habilita el avance doble; a cambio, consume menos (80,5 % frente a '
      '73,9 % de batería final). Es un trade-off tiempo/energía, no una mejora pura.\n'
      'AG: en este mapa pequeño, el planificador voraz (sin AG) iguala el éxito (100 %) y es más eficiente '
      '(54,8 frente a 68,4 celdas; 82,2 frente a 73,9 % de batería) y mucho más rápido en decisión (0,8 frente a '
      '20,9 ms/paso). Con batería baja, el voraz incluso obtiene más ciencia (0,89 frente a 0,79). La evidencia no '
      'respalda que el AG mejore la eficiencia aquí; su aporte demostrado es la planificación multiobjetivo con '
      'restricciones duras inspeccionables y configurables (C-03), además del orden óptimo de varios destinos. Una '
      'hipótesis por probar: el AG debería destacar en mapas más grandes o con pesos de riesgo diferenciados (en '
      'el paso 0 todas las celdas no observadas tienen riesgo 0,1, así que el término de riesgo no discrimina; '
      'cambiar su peso de 2 a 10 no alteró la ruta inicial).\n'
      'Dispersión: la DE de la distancia (≈ 20–30 celdas) y la de la ciencia (0,3) son altas porque cada semilla '
      'genera un mapa distinto: hay mapas donde algunos sitios son inalcanzables (ciencia media 0,90 aun en el '
      'híbrido). Con n = 20 no se hicieron pruebas de significancia; las diferencias grandes (100 % frente a 40 %) '
      'son consistentes entre escenarios, mientras que las pequeñas (p. ej., la batería entre ablaciones) pueden '
      'deberse a la variación entre mapas. La causalidad solo se afirma donde hay comparación controlada (misma '
      'semilla y mismo mapa).')

# ------------------------------------------------------------------ 12.1
vers = EX['versions']
fill(T[17], [
    (None, f'Python {vers["python"]} (entorno local de verificación); numpy {vers["numpy"]}, pandas '
           f'{vers["pandas"]}, scikit-learn {vers["sklearn"]}, matplotlib {vers["matplotlib"]}. En Colab se usan '
           'las versiones preinstaladas, sin pip adicional ni claves.'),
    (None, 'Diseñado para Colab gratuito con CPU (sin GPU). Duraciones medidas en local (CPU): entrenamiento de '
           'la RNA 0,55 s; 120 misiones del escenario estándar 46 s; 360 misiones en total 186 s; 131 pruebas '
           f'núcleo 33 s. [Completar: duración observada de «Ejecutar todas» en Colab].'),
    (None, 'Demostración: Marte · rover · semilla 42 · dificultad media · batería 100 % · Híbrido completo · '
           'eventos aleatorios 0 % (el panel parte con 3 %; para reproducir la traza exacta hay que fijarlo en '
           '0 %). Experimentos: semillas 0–19, 6 barrancos ocultos. RNA: semilla 0.'),
    (None, 'Colab: Entorno de ejecución → Ejecutar todas (el cuaderno escribe sus módulos con %%writefile, '
           'genera el dataset, entrena la RNA y abre el panel en la sección 5). Local: server.py, pytest, '
           'build_notebook.py, build_site.py. Evidencias: python evidencias/scripts/evidence.py <salida> (y '
           'exp.py, c03.py, figs2.py) desde la raíz del repositorio.'),
    (None, 'README.md en la raíz (instalación, guion de demostración, supuestos). Salidas de este informe: '
           'output/informe/ (DOCX) y output/informe/evidencias/ (figuras, CSV/JSON, scripts).'),
])

# ------------------------------------------------------------------ 12.2
fill(T[18], [
    ('H1 Simulador', 'Mundo, sensores, eventos, máquina de estados y bitácora. Commit 616dfdf (09-11-2026). '
                     'Completado.', '[Completar]', 'Física poco realista → supuestos explícitos con '
                                                   'operational_label.'),
    ('H2 IA por separado', 'RNA, difuso y AG con pruebas unitarias. Commit 0f4e2c4 (09-11-2026). Completado.',
     '[Completar]', 'Fuga de datos → partición por mapas; AG sin solución → reparación y penalización.'),
    ('H3 Integración', 'Supervisor, ciclo híbrido, experimentos y casos CA. Commit 9b2eac4 (09-11-2026). '
                       'Completado.', '[Completar]', 'Controlador oculto → pruebas causales y ablaciones.'),
    ('H4 Interfaz/auditoría', 'Panel de una pantalla, puente con Colab y versión web Pyodide. Commits 60b3110, '
                              'ad4e681 y a7ac95b (10-11-2026); v1.1 (eventos, alertas, destinos, dron) hasta el '
                              '12-11-2026. Completado.', '[Completar]',
     'Lentitud en Pyodide → BFS memorizado (CachedPlanner); scroll → diseño de una sola pantalla.'),
    ('H5 Pruebas/defensa', 'Suite de pruebas (131 núcleo; 458 en total declaradas), guías de defensa en PDF '
                           '(output/pdf) y este informe (23-11-2026). Video/demo: [Completar].', '[Completar]',
     'Regresiones → suite completa antes de cada commit; reproducibilidad por semilla.'),
])

# ------------------------------------------------------------------ 12.3: team only
# ------------------------------------------------------------------ 13.1
fill(T[20], [
    ('Claude Code (Anthropic) · 09-11 a 12-11-2026',
     'Generar y depurar los módulos src/ares/, las pruebas, el panel web/index.html y los constructores del '
     'cuaderno y del sitio, a partir del descriptor ARES-X (prompts: [Completar con los más relevantes]).',
     'Código del repositorio (historial de commits; configuración del proyecto en el commit 82db98d).',
     'Pruebas automáticas (131 núcleo, pasando) y revisión en el panel. [Completar: revisión y cambios propios '
     'del equipo, y errores detectados].'),
    ('Claude Code · 11-11 a 15-11-2026',
     'Guías de estudio para la defensa oral (output/pdf/) con datos verificados en la aplicación.',
     'PDF de apoyo para el estudio; no forma parte del sistema evaluado.',
     '[Completar: verificación del equipo].'),
    ('Claude Code · 23-11-2026',
     'Completar esta plantilla con los datos reales del proyecto (prompt: «completalo con los datos reales del '
     'proyecto»).',
     'Texto de este informe, figuras y cifras generadas por los scripts de evidencias/scripts/ al ejecutar el '
     'motor real.',
     'Cada cifra sale de una ejecución reproducible con la semilla indicada; se informan los resultados '
     'desfavorables (AG frente a voraz). [Completar: revisión final del equipo].'),
])

# ------------------------------------------------------------------ 13.2
write(P[96],
      'Datos sintéticos: la RNA aprende de rasgos generados por el mismo simulador que la evalúa; su exactitud '
      '(0,994) mide la separabilidad del generador, no el desempeño con sensores reales. Sesgo: las clases están '
      'desbalanceadas (≈ 80 % libre) y los barrancos sintéticos tienen una forma fija (−7 a −12 m). Error '
      'sensorial: se modela como ruido gaussiano independiente; no hay oclusiones, deriva ni fallas correlacionadas. '
      'Fidelidad física: la cuadrícula es discreta con 4 vecinos, sin dinámica, tracción ni modelo térmico '
      'detallado; la radiación es constante. Generalización: el mapa es de 16×12, por lo que los planificadores '
      'simples compiten bien. Los valores operacionales (consumos, umbrales, daños) son supuestos didácticos; los '
      'datos planetarios (gravedad, temperatura y presión medias) son referencias aproximadas.\n'
      'Referencias: NASA Planetary Fact Sheet (nssdc.gsfc.nasa.gov/planetary/factsheet); NASA Science, Solar '
      'System Temperatures; Pedregosa et al. (2011), Scikit-learn: Machine Learning in Python, JMLR 12; Mamdani y '
      'Assilian (1975), An experiment in linguistic synthesis with a fuzzy logic controller; Goldberg (1989), '
      'Genetic Algorithms in Search, Optimization and Machine Learning; Guo, Pleiss, Sun y Weinberger (2017), On '
      'Calibration of Modern Neural Networks (ECE); documento rector «ARES-X: Rover autónomo de exploración '
      'planetaria», v1.0, 30-10-2026.')

# ------------------------------------------------------------------ 14
write(P[101],
      'RNA: es la técnica con mayor efecto medido, porque permite anticipar peligros ocultos y es la condición '
      'para que el avance rápido sea seguro (sin ella, el éxito pasa de 100 % a 40 %). Difuso: regula la '
      'velocidad de forma interpretable y reduce el tiempo de misión a la mitad respecto de la velocidad fija, a '
      'costa de energía. AG: entrega rutas multiobjetivo con restricciones duras e inspeccionables y gobierna el '
      'movimiento (C-03), pero en este mapa no supera a un voraz en eficiencia. Las ablaciones muestran que el '
      'valor está en la integración (RNA + difuso) y que el supervisor garantiza 0 violaciones mientras la RNA '
      'esté activa. Fallas pendientes: el AG se detiene temprano (generación 14 de 30) y su término de riesgo no '
      'discrimina en el paso 0; la mochila binaria no está implementada; falta medir la duración en Colab. '
      'Primera mejora propuesta: verificar con el sensor de borde (o la RNA) cada celda del avance doble, para que '
      'la seguridad no dependa de la RNA. Después, evaluar el AG en mapas más grandes y con riesgo observado antes '
      'de planificar.')
fill(T[21], [
    (None, 'ARES_X_Rover.ipynb (raíz del repositorio); https://github.com/MatiasInacap25/ares-x-rover',
     'Motor verificado en local; [Completar: Sí/No tras «Ejecutar todas» en Colab]'),
    (None, 'README.md (instalación, semilla 42, guion, supuestos); configuración en el JSON exportado', 'Sí'),
    (None, 'Generado por neural.generate_training_data (semilla 0); métricas en §5.2 y en '
           'evidencias/evidence.json', 'Sí'),
    (None, 'evidencias/ares_x_traza_semilla42.csv, ares_x_mision_semilla42.json, exp_estandar.csv, '
           'exp_eventos.csv, exp_bateria_baja.csv, experiments.json', 'Sí (reimportados)'),
    (None, 'output/informe/Informe_ARES-X_IA_Hibrida.docx', 'Sí'),
    (None, '[Completar]', '[Completar]'),
])

# ------------------------------------------------------------------ Annex D
fill(T[34], [
    ('E-01', 'Figura 1 (fig_arch.png); src/ares/mission.py HybridMission.step', 'RF-03, RF-08 · A.1', '—'),
    ('E-02', 'Figura 8 (ui_main.png), captura del panel en el paso 2 con veto R04', 'RF-09, RF-10, CA-01, CA-02 · '
                                                                                     'A.6', 'Marte, semilla 42'),
    ('E-03', 'Figura 6 (fig_map_demo.png), ruta planificada frente a ejecutada', 'RF-02, RF-10 · A.5',
     'Semilla 42, guion de eventos'),
    ('E-04', 'neural.generate_training_data; partición y distribución de clases (evidence.json → nn)',
     'RF-04 · A.2', 'Semilla 0, 18 mapas × 120'),
    ('E-05', 'Figuras 2 y 3 (fig_nn_curves.png, fig_nn_confusion.png); tabla §5.2', 'RF-04, RF-11, CA-06 · A.2',
     'Semilla 0'),
    ('E-06', 'Ejemplo trazable de la RNA (evidence.json → rna_example, ca06)', 'CA-06, RF-08 · A.2', 'Semilla 42, '
                                                                                                  'paso 1'),
    ('E-07', 'Figura 4 (fig_fuzzy.png); evidence.json → fuzzy_*', 'RF-05, RF-06, CA-05 · A.3', 'Bat. 60 %, '
                                                                                               'pend. 5°'),
    ('E-08', 'Figura 5 (fig_ga_curve.png); candidatas y generación 5 (evidence.json → ga_*)',
     'RF-07, RF-11, CA-04 · A.4', 'Semilla 42, ejecución 1'),
    ('E-09', 'Pruebas causales C-01–C-03 (evidence.json → C01, C02; c03.json)', 'A.1', 'Semilla 42'),
    ('E-10', 'tests/test_h3_hybrid.py y casos borde (evidence.json → edge); 131 pruebas pasando',
     'RF-13, CA-01–CA-07 · A.5', 'Semillas 3, 7, 42'),
    ('E-11', 'exp_estandar.csv, exp_eventos.csv, exp_bateria_baja.csv, experiments.json; Figura 9',
     'RF-14, RF-15, CA-08 · A.7', 'Semillas 0–19, 6 barrancos'),
    ('E-12', 'ares_x_traza_semilla42.csv y ares_x_mision_semilla42.json, reimportados', 'RF-12, CA-08 · A.6',
     'Semilla 42'),
    ('E-13', 'Scripts de reproducción: evidencias/scripts/evidence.py, exp.py, c03.py, figs2.py', 'A.7, A.8',
     'Ver cada script'),
])

for section in d.sections:
    for part in (section.header, section.footer, section.first_page_header, section.first_page_footer):
        for para in part.paragraphs:
            for r in para.runs:
                r.text = (r.text.replace('PLANTILLA DE DOCUMENTACIÓN TÉCNICA', 'INFORME DE DOCUMENTACIÓN TÉCNICA')
                          .replace('Documento académico editable · Completar con evidencias verificables',
                                   'Documento académico · Evidencias reproducibles por semilla'))
d.core_properties.title ='ARES-X · Documentación de proyecto de IA híbrida'
d.save(OUT)
print('saved', OUT)
