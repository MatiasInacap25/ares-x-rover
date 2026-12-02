import sys, json, platform
sys.path.insert(0, 'src')
import numpy as np, matplotlib, sklearn, pandas
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from ares.mission import HybridMission
OUT = sys.argv[1]
extra = {}
# infeasible candidate: chosen chromosome evaluated with 20 % battery
m = HybridMission(seed=42); m.prepare(); ctx = m.ga_runs[0]['ctx']; c = m.ga['candidates'][0]
r = ctx['planner'].evaluate([tuple(x) for x in c['chromosome']], m.belief, ctx['start'], ctx['goal'], 20., ctx['risk'], **ctx['kwargs'])
extra['infeasible'] = dict(fitness=r['fitness'], violations=r['violations'], penalty=r['penalty'], energy_required=r['energy_required'], components=r['components'], distance=r['distance'])
extra['versions'] = dict(python=platform.python_version(), numpy=np.__version__, pandas=pandas.__version__, sklearn=sklearn.__version__, matplotlib=matplotlib.__version__)
json.dump(extra, open(f'{OUT}/extra.json', 'w'), ensure_ascii=False, indent=1, default=str)

def box(ax, x, y, w, h, text, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.08', fc=color, ec='#333', lw=1))
    ax.text(x + w/2, y + h/2, text, ha='center', va='center', fontsize=8)
def arrow(ax, a, b, label=None):
    ax.annotate('', xy=b, xytext=a, arrowprops=dict(arrowstyle='->', color='#333', lw=1.1))
    if label:
        ax.text((a[0]+b[0])/2, (a[1]+b[1])/2 + .1, label, ha='center', fontsize=6, rotation=0, color='#444')
fig, ax = plt.subplots(figsize=(12, 5.2)); ax.set_xlim(0, 12); ax.set_ylim(0, 5.4); ax.axis('off')
B = {}
spec = [('mundo', .2, 3.9, 'Mundo 16×12\n(World: elevación,\nobstáculos, barrancos\nocultos, refugios)', '#e8e2d0'),
        ('sens', 2.35, 3.9, 'Sensores + ruido\n(SensorSuite)\nproximidad, LIDAR,\ntemperatura, ...', '#dfe9f3'),
        ('pre', 4.5, 3.9, 'Validación y\npreprocesamiento\n(nav_valid, rasgos,\nStandardScaler)', '#dfe9f3'),
        ('rna', 6.6, 3.9, 'RNA MLP 6-32-16-3\np(libre/obst./barr.)\nriesgo = 0,7·p_o + p_b', '#f6dede'),
        ('fz', 6.6, 2.1, 'Difuso Mamdani\n4 entradas, 12 reglas\n→ velocidad crisp', '#fdebd0'),
        ('ag', 8.9, 3.9, 'AG (3 puntos de paso)\nmapa creído + riesgo\n→ 3 rutas candidatas', '#e3f1dc'),
        ('sup', 8.9, 2.1, 'Supervisor R00–R16\nprohibiciones físicas\n→ acción + código', '#e6def3'),
        ('act', 8.9, .3, 'Acción: avanzar 0/1/2\nceldas, replanificar,\nvolver, recargar', '#eeeeee'),
        ('fis', 4.5, .3, 'Física: energía,\nintegridad, día/noche,\neventos, ciencia', '#e8e2d0'),
        ('log', .2, .3, 'Bitácora (traza por paso)\npaneles A–G\nCSV / JSON', '#f0f0f0')]
for k, x, y, t, c in spec:
    box(ax, x, y, 1.6, 1.25, t, c); B[k] = (x, y)
def mid(k, side):
    x, y = B[k]; return {'r': (x+1.6, y+.62), 'l': (x, y+.62), 't': (x+.8, y+1.25), 'b': (x+.8, y)}[side]
arrow(ax, mid('mundo', 'r'), mid('sens', 'l'), 'estado real')
arrow(ax, mid('sens', 'r'), mid('pre', 'l'), 'lecturas')
arrow(ax, mid('pre', 'r'), mid('rna', 'l'), '6 rasgos')
arrow(ax, mid('rna', 'r'), mid('ag', 'l'), 'mapa de riesgo')
arrow(ax, mid('rna', 'b'), mid('fz', 't'))
ax.text(7.15, 3.5, 'distancia a peligro', fontsize=6.5, color='#444')
arrow(ax, (mid('rna','r')[0], 4.0), (B['sup'][0]+.3, 3.35))
ax.text(8.25, 3.3, 'veto R05', fontsize=6.5, color='#444')
arrow(ax, mid('fz', 'r'), mid('sup', 'l'), 'velocidad')
arrow(ax, mid('ag', 'b'), mid('sup', 't'), 'candidatas')
arrow(ax, mid('pre', 'b'), (B['fz'][0], B['fz'][1]+.62), 'borde, pendiente,\nbatería, T interna')
arrow(ax, mid('sup', 'b'), mid('act', 't'), 'decisión')
arrow(ax, mid('act', 'l'), mid('fis', 'r'), 'movimiento')
arrow(ax, mid('fis', 'l'), mid('log', 'r'), 'registro')
arrow(ax, mid('fis', 't'), (B['mundo'][0]+1.3, B['mundo'][1]), 'nuevo estado')
ax.set_title('Figura 1 · Arquitectura y flujo causal por paso (HybridMission.step)', fontsize=10)
plt.tight_layout(); plt.savefig(f'{OUT}/fig_arch.png', dpi=160); plt.close()

# state machine
fig, ax = plt.subplots(figsize=(11, 4.6)); ax.set_xlim(0, 11); ax.set_ylim(0, 4.8); ax.axis('off')
pos = {'CONFIGURACION': (.1, 2), 'EXPLORACION': (2.4, 2), 'ALERTA': (4.9, 3.6), 'REPLANIFICACION': (4.9, 2), 'REFUGIO': (4.9, .4),
       'MODO_SEGURO': (7.6, 3.6), 'EXITO': (7.6, 2), 'FRACASO': (7.6, .4)}
col = {'EXITO': '#d4efdf', 'FRACASO': '#f5b7b1', 'MODO_SEGURO': '#fadbd8'}
for k, (x, y) in pos.items():
    box(ax, x, y, 1.9, .8, k, col.get(k, '#eaf2f8'))
def e(a, b, t, dy=0):
    (x1, y1), (x2, y2) = pos[a], pos[b]
    ax.annotate('', xy=(x2 + (0 if x2 > x1 else 1.9) if x2 != x1 else x2+.95, y2+.4 if x2 != x1 else (y2+.8 if y2 < y1 else y2)),
                xytext=(x1 + (1.9 if x2 > x1 else 0) if x2 != x1 else x1+.95, y1+.4+dy if x2 != x1 else (y1 if y2 < y1 else y1+.8)),
                arrowprops=dict(arrowstyle='->', lw=1, color='#333', connectionstyle='arc3,rad=0.08'))
    ax.text(((x1+x2)/2)+.95, (y1+y2)/2+.5+dy, t, fontsize=6.3, ha='center', color='#333')
e('CONFIGURACION', 'EXPLORACION', 'config. válida')
e('EXPLORACION', 'ALERTA', 'R05/R08/R12/R13/R16')
e('EXPLORACION', 'REPLANIFICACION', 'R04/R11', -.15)
e('REPLANIFICACION', 'EXPLORACION', 'R14 ruta nueva', .15)
e('EXPLORACION', 'REFUGIO', 'R07 retorno por energía')
e('ALERTA', 'MODO_SEGURO', 'R01/R02/R03/R06')
e('REFUGIO', 'EXITO', 'R15 objetivos + retorno')
e('REFUGIO', 'FRACASO', 'R00 batería 0 / caída')
plt.text(5.5, 4.65, 'El estado de cada paso lo fija la decisión del supervisor (código de motivo). Desde cualquier estado, R00–R03 y R06 llevan a MODO_SEGURO o FRACASO; R14 devuelve a EXPLORACION.', fontsize=7, ha='center')
plt.tight_layout(); plt.savefig(f'{OUT}/fig_states.png', dpi=160); plt.close()

# experiments chart
R = json.load(open(f'{OUT}/experiments.json'))
pol = ['control', 'ag_puro', 'hibrido', 'sin_rna', 'sin_difuso', 'sin_ag']
lab = ['Control\n(distancia)', 'AG puro', 'Híbrido', 'Sin RNA', 'Sin difuso', 'Sin AG']
fig, axs = plt.subplots(1, 3, figsize=(12, 3.6))
for ai, (metric, title, scale) in enumerate([('success', 'Éxito de misión (%)', 100), ('collisions', 'Colisiones por misión', 1), ('steps', 'Pasos (tiempo) por misión', 1)]):
    a = axs[ai]; w = .27
    for si, sc in enumerate(['estandar', 'eventos', 'bateria_baja']):
        rec = {r['policy']: r for r in R[sc]['records']}
        mu = [rec[p][metric]['media'] * scale for p in pol]; sd = [rec[p][metric]['desv'] * (1 if metric != 'success' else 0) for p in pol]
        a.bar(np.arange(6) + (si-1)*w, mu, w, yerr=sd if metric != 'success' else None, capsize=2, label=R[sc]['label'].split(' (')[0])
    a.set_xticks(range(6)); a.set_xticklabels(lab, fontsize=7); a.set_title(title, fontsize=9); a.grid(axis='y', alpha=.3)
axs[0].legend(fontsize=7)
plt.tight_layout(); plt.savefig(f'{OUT}/fig_experiments.png', dpi=150); plt.close()
print(json.dumps(extra))
