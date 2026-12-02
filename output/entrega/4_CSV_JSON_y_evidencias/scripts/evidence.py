import sys, json, copy, io, math, time
sys.path.insert(0, 'src')
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from ares.mission import HybridMission, shared_perception, POLICIES, validate_config
from ares.neural import generate_training_data, FEATURES, LABELS
from ares.fuzzy import FuzzyController
from ares.genetic import GeneticPlanner
from ares.api import Session
from ares.sensors import SensorSuite
OUT = sys.argv[1]
E = {}
def fig(name):
    plt.tight_layout(); plt.savefig(f'{OUT}/{name}.png', dpi=150); plt.close('all')

# ---------------- RNA
t = time.perf_counter(); p = shared_perception(0); E['nn_train_s'] = round(p.train_seconds_, 2)
r = p.report_
data = generate_training_data(0)
y, g = data['y'], data['groups']
split = r['split_maps']
dist = {}
for k, maps in split.items():
    sel = np.isin(g, maps)
    dist[k] = {lab: int(np.sum(y[sel] == lab)) for lab in LABELS}
E['nn'] = dict(split_maps=split, class_distribution=dist, total=int(len(y)), training_samples=r['training_samples'],
               converged=r['converged'], iterations=r['iterations'], majority=r['majority_label'],
               validation={k: v for k, v in r['validation'].items()}, test={k: v for k, v in r['test'].items()},
               final_loss=r['loss_curve'][-1],
               hist_last=r['history'][-1])
h = pd.DataFrame(r['history'])
fig_, ax = plt.subplots(1, 2, figsize=(10, 3.6))
ax[0].plot(h.iteration, h.loss, color='#1f4e79'); ax[0].set_title('Pérdida (log-loss) por época'); ax[0].set_xlabel('Época')
ax[1].plot(h.iteration, h.train_accuracy, label='Entrenamiento'); ax[1].plot(h.iteration, h.validation_accuracy, label='Validación')
ax[1].set_title('Exactitud por época'); ax[1].set_xlabel('Época'); ax[1].legend()
fig('fig_nn_curves')
fig_, ax = plt.subplots(1, 2, figsize=(9, 3.8))
for a, name in zip(ax, ('validation', 'test')):
    cm = np.array(r[name]['confusion_matrix'])
    a.imshow(cm, cmap='Blues')
    for i in range(3):
        for j in range(3):
            a.text(j, i, cm[i, j], ha='center', va='center', color='white' if cm[i, j] > cm.max()/2 else 'black')
    a.set_xticks(range(3)); a.set_xticklabels(LABELS); a.set_yticks(range(3)); a.set_yticklabels(LABELS)
    a.set_xlabel('Predicha'); a.set_ylabel('Real'); a.set_title({'validation': 'Validación', 'test': 'Prueba'}[name])
fig('fig_nn_confusion')

# ---------------- Demo mission (seed 42) with demo-script events
m = HybridMission(seed=42)
m.prepare()
first_ga = copy.deepcopy(m.ga)
recs = [m.step()]
inj = m.inject('barranco'); recs.append(m.step())
E['demo_cliff'] = dict(injected=inj, record={k: recs[-1][k] for k in ('step', 'reason', 'action', 'position', 'rna', 'fuzzy', 'crisp_speed', 'vetoes', 'state', 'explanation')},
                       ga=recs[-1]['ga'])
for _ in range(3): recs.append(m.step())
m.inject('tormenta_polvo'); recs.append(m.step()); E['demo_storm'] = {k: recs[-1][k] for k in ('step', 'reason', 'crisp_speed', 'sensors', 'fuzzy')}
for _ in range(3): recs.append(m.step())
m.inject('falla_sensor', sensor='distance'); recs.append(m.step()); E['demo_sensor'] = {k: recs[-1][k] for k in ('step', 'reason', 'nav_valid', 'crisp_speed', 'explanation', 'sensors')}
summary = m.run()
E['demo_summary'] = summary
E['demo_reasons'] = pd.Series([x['reason'] for x in m.logger.trace]).value_counts().to_dict()
E['demo_states'] = pd.Series([x['state'] for x in m.logger.trace]).value_counts().to_dict()
E['demo_steps'] = len(m.logger.trace)
# export + reimport
csv_text = m.export_csv(); open(f'{OUT}/ares_x_traza_semilla42.csv', 'w', encoding='utf-8').write(csv_text)
js = m.export_json(); json.dump(js, open(f'{OUT}/ares_x_mision_semilla42.json', 'w', encoding='utf-8'), ensure_ascii=False)
back_csv = pd.read_csv(f'{OUT}/ares_x_traza_semilla42.csv'); back_js = json.load(open(f'{OUT}/ares_x_mision_semilla42.json', encoding='utf-8'))
E['export'] = dict(csv_rows=len(back_csv), csv_cols=list(back_csv.columns), json_keys=list(back_js), json_trace=len(back_js['trace']),
                   json_config=back_js['config'], sample_row=back_csv.iloc[1].to_dict())
# map figure
w = m.world
fig_, a = plt.subplots(figsize=(7, 5.4))
a.imshow(w.elevation, cmap='Greys', alpha=.55, origin='upper')
def sc(cells, **kw):
    cells = list(cells)
    if cells: a.scatter([c[1] for c in cells], [c[0] for c in cells], **kw)
sc(w.obstacles - m.hidden_obstacles, marker='s', s=120, c='#555', label='Obstáculo conocido')
sc(m.hidden_obstacles, marker='s', s=120, facecolors='none', edgecolors='#555', label='Obstáculo oculto')
sc(w.cliffs, marker='v', s=110, c='#c0392b', label='Barranco (real)')
sc(w.science_sites, marker='*', s=200, c='#f1c40f', edgecolors='k', label='Sitio científico')
sc(w.resources, marker='D', s=70, c='#8e44ad', label='Instrumentación')
sc(w.refuges, marker='P', s=170, c='#27ae60', label='Refugio')
pr = first_ga['candidates'][first_ga['chosen']]['route']
a.plot([c[1] for c in pr], [c[0] for c in pr], '--', c='#2980b9', lw=1.6, label='Ruta AG inicial (planificada)')
a.plot([c[1] for c in m.path], [c[0] for c in m.path], '-', c='#e67e22', lw=2.4, alpha=.85, label='Ruta ejecutada')
a.set_xticks(range(16)); a.set_yticks(range(12)); a.grid(alpha=.2); a.set_xlabel('columna'); a.set_ylabel('fila')
a.set_title('Marte · semilla 42 · ruta planificada vs ejecutada'); a.legend(fontsize=7, loc='upper left', bbox_to_anchor=(1.01, 1))
fig('fig_map_demo')

# ---------------- traceable RNA example (first step with RNA in a clean seed-42 run)
m2 = HybridMission(seed=42)
rec = m2.step()
rna = m2.last['rna']
E['rna_example'] = dict(step=rec['step'], cell=rna['cell'], features=rna['features'], raw=rna['raw_input'], normalized=rna['normalized_input'],
                        probabilities=rna['probabilities'], confidence=rna['confidence'], low_confidence=rna['low_confidence'], risk=rna['risk'],
                        activations=rna['activation_summaries'], reason=rec['reason'], action=rec['action'], fuzzy=rec['fuzzy'], crisp=rec['crisp_speed'],
                        decision=m2.last['decision'], moved=rec['moved'], battery=rec['battery'], route=rec['route'][:6])
# CA-06 style edit
s = Session()
base = dict(distance=10, slope=2, elevation_delta=0, texture=.25, visibility=1, vibration=0)
E['ca06'] = dict(free=s.dispatch('rna_eval', base), drop=s.dispatch('rna_eval', dict(base, distance=.05, elevation_delta=-10, slope=30, vibration=1.5)))

# ---------------- Fuzzy
fz = FuzzyController()
far = fz.infer(10, 60, 5, 20); near = fz.infer(1, 60, 5, 20)
def slim(res):
    return dict(speed=res['speed'], reason=res['reason'], degrees=res['membership_degrees'],
                rules=[(x['id'], x['description'], round(x['strength'], 3), x['consequent']) for x in res['activated_rules']])
E['fuzzy_far'], E['fuzzy_near'] = slim(far), slim(near)
multi = fz.infer(12, 45, 22, 20); E['fuzzy_multi'] = slim(multi)
E['fuzzy_empty_rules'] = slim(FuzzyController(rules=[]).infer(10, 60, 5, 20))
E['fuzzy_nan'] = dict(speed=fz.infer(float('nan'), 60, 5)['speed'], reason=fz.infer(float('nan'), 60, 5)['reason'])
# natural no-activation search
found = None
for d in np.linspace(0, 20, 41):
    for b in np.linspace(0, 100, 21):
        for sl in np.linspace(0, 45, 19):
            if not fz.infer(float(d), float(b), float(sl), 20)['activated_rules']:
                found = (float(d), float(b), float(sl)); break
        if found: break
    if found: break
E['fuzzy_natural_zero'] = found
fig_, axs = plt.subplots(2, 3, figsize=(12, 6))
names = [('distance', 'Distancia a riesgo (m)', (0, 20), 1), ('battery', 'Batería (%)', (0, 100), 60), ('slope', 'Pendiente (°)', (0, 45), 5), ('temperature', 'Temperatura interna (°C)', (-100, 120), 20)]
for a, (var, title, (lo, hi), x0) in zip(axs.flat, names):
    xs = np.linspace(lo, hi, 400)
    for lab, spec in fz.membership_sets[var].items():
        a.plot(xs, [fz.membership(x, spec) for x in xs], label=lab)
    a.axvline(x0, color='k', ls=':', lw=1); a.set_title(title); a.legend(fontsize=7); a.set_ylim(-.02, 1.05)
a = axs.flat[4]; u = np.linspace(0, 1, 201)
for lab, spec in fz.output_sets.items():
    a.plot(u, [fz.membership(x, spec) for x in u], label=lab)
a.set_title('Salida: velocidad [0–1]'); a.legend(fontsize=7)
a = axs.flat[5]
a.fill_between(fz.universe, far['aggregated_curve'], alpha=.35, label=f'd=10 m → {far["speed"]:.3f}')
a.fill_between(fz.universe, near['aggregated_curve'], alpha=.35, label=f'd=1 m → {near["speed"]:.3f}')
a.axvline(far['speed'], color='C0', ls='--'); a.axvline(near['speed'], color='C1', ls='--')
a.set_title('Agregación max y centroide (bat. 60 %, pend. 5°)'); a.legend(fontsize=7)
fig('fig_fuzzy')

# ---------------- GA (first run of clean seed-42 mission)
m3 = HybridMission(seed=42); m3.prepare()
g0 = m3.ga; ctx = m3.ga_runs[0]['ctx']; raw = m3.ga_runs[0]['raw']
E['ga_weights'] = g0['weights']
E['ga_candidates'] = g0['candidates']; E['ga_chosen'] = g0['chosen']; E['ga_rejected'] = g0['rejected']
E['ga_meta'] = dict(generations_run=g0['generations_run'], stopped_early=g0['stopped_early'], start=list(ctx['start']), goal=list(ctx['goal']),
                    battery=ctx['battery'], energy_per_step=ctx['kwargs']['energy_per_step'], thermal_limit=ctx['kwargs']['thermal_limit'],
                    temperature=ctx['kwargs']['temperature'], pop=30)
E['ga_gen5'] = m3.ga_generation(5, 0)
E['ga_history'] = g0['history']
# verify fitness of chosen
c = g0['candidates'][g0['chosen']]; wts = g0['weights']; comp = c['components']
E['ga_verify'] = dict(components=comp, penalty=c['penalty'],
                      recomputed=wts['science']*comp['science'] - sum(wts[k]*comp[k] for k in comp if k != 'science') - c['penalty'],
                      reported=c['fitness'])
# mean fitness per generation
planner = ctx['planner']
means, bests, feas = [], [], []
for h in raw:
    vals = [planner.evaluate(ch, m3.belief, ctx['start'], ctx['goal'], ctx['battery'], ctx['risk'], **ctx['kwargs']) for ch in h['chromosomes']]
    f = [v['fitness'] for v in vals]
    means.append(float(np.mean(f))); bests.append(float(np.max(f))); feas.append(float(np.mean([v['feasible'] for v in vals])))
E['ga_curve'] = dict(mean=means, best=bests, feasible_frac=feas)
fig_, ax = plt.subplots(figsize=(7, 3.6))
ax.plot(bests, label='Mejor fitness', lw=2); ax.plot(means, label='Fitness medio', lw=1.5)
ax.set_xlabel('Generación'); ax.set_ylabel('Fitness'); ax.set_title('AG · Marte semilla 42 · ejecución inicial'); ax.legend(); ax.grid(alpha=.3)
fig('fig_ga_curve')

# ---------------- Causal tests (two identical missions, intervene one technique's output)
def twin(n=4, **kw):
    a, b = HybridMission(seed=42, **kw), HybridMission(seed=42, **kw)
    for _ in range(n): a.step(); b.step()
    return a, b
# C-01 RNA
a, b = twin()
orig_predict = b.perception.predict
class Forced:
    def __init__(s, base): s.base = base; s.calls = 0
    def predict(s, feats):
        out = s.base.predict(feats); s.calls += 1
        if s.calls == 1:
            out = dict(out, label='barranco', confidence=.9, probabilities={'libre': .05, 'obstaculo': .05, 'barranco': .9}, risk=.935, low_confidence=False)
        return out
b.perception = Forced(b.perception)
ra, rb = a.step(), b.step()
E['C01'] = dict(step=ra['step'], before=dict(reason=ra['reason'], action=ra['action'], rna=ra['rna'], moved=ra['moved'], route=ra['route'][:5]),
                after=dict(reason=rb['reason'], action=rb['action'], rna=rb['rna'], moved=rb['moved'], route=rb['route'][:5], vetoes=rb['vetoes']))
# C-02 fuzzy
a, b = twin()
orig = b.fuzzy.infer
def low(*args, **kw):
    res = orig(*args, **kw); res = dict(res); res['speed'] = 0.05; return res
b.fuzzy.infer = low
ra, rb = a.step(), b.step()
E['C02'] = dict(step=ra['step'], before=dict(reason=ra['reason'], speed=ra['crisp_speed'], moved=ra['moved'], battery=ra['battery']),
                after=dict(reason=rb['reason'], speed=rb['crisp_speed'], moved=rb['moved'], battery=rb['battery']))
a2, b2 = twin()
def mid(*args, **kw):
    res = orig2(*args, **kw); res = dict(res); res['speed'] = 0.4; return res
orig2 = b2.fuzzy.infer; b2.fuzzy.infer = mid
ra2, rb2 = a2.step(), b2.step()
E['C02b'] = dict(before=dict(reason=ra2['reason'], speed=ra2['crisp_speed'], moved=ra2['moved'], battery=ra2['battery']),
                 after=dict(reason=rb2['reason'], speed=rb2['crisp_speed'], moved=rb2['moved'], battery=rb2['battery']))
# C-03 GA: same seed, change only the risk weight
a = HybridMission(seed=42); a.prepare()
b = HybridMission(seed=42, weights=dict(science=3., distance=1., energy=1., predicted_risk=0., time=1.)); b.prepare()
ca, cb = a.ga['candidates'][a.ga['chosen']], b.ga['candidates'][b.ga['chosen']]
sa, sb = a.run(), b.run()
E['C03'] = dict(before=dict(route_len=ca['distance'], fitness=ca['fitness'], components=ca['components'], science_order=ca['science_order'], first=ca['route'][:6]),
                after=dict(route_len=cb['distance'], fitness=cb['fitness'], components=cb['components'], science_order=cb['science_order'], first=cb['route'][:6]),
                summary_before={k: sa[k] for k in ('success', 'steps', 'battery_left', 'science', 'collisions', 'replans', 'hazards_avoided', 'cliffs_avoided')},
                summary_after={k: sb[k] for k in ('success', 'steps', 'battery_left', 'science', 'collisions', 'replans', 'hazards_avoided', 'cliffs_avoided')},
                differs=ca['route'] != cb['route'])
# C-03b: GA off (sin_ag) same seed
c = HybridMission(seed=42, policy='sin_ag'); c.prepare()
E['C03b'] = dict(mode=c.ga['mode'], route_len=len(c.route) - 1, first=[list(x) for x in c.route[:6]])

# ---------------- Edge cases
edge = {}
mm = HybridMission(seed=3, battery=0); r0 = mm.step(); edge['bat0'] = dict(moved=r0['moved'], battery=r0['battery'], state=mm.state, reason=r0['reason'])
mm = HybridMission(seed=42)
for _ in range(12): mm.step()
mm.battery = 1.; r1 = mm.step(); edge['bat1'] = dict(reason=r1['reason'], state=mm.state, finished=mm.finished, position=r1['position'])
mm = HybridMission(seed=42, battery=12); s12 = mm.run(); edge['bat12'] = dict(outcome=s12['outcome'], state=s12['state'], reasons=sorted({x['reason'] for x in mm.logger.trace}), min_bat=min(x['battery'] for x in mm.logger.trace))
edge['lidar'] = {}
for label, val in (('0', 0.), ('NaN', float('nan')), ('inf', float('inf'))):
    edge['lidar'][label] = dict(valid=SensorSuite.validate({'distance': val}))
    try: p.predict(dict(distance=val, slope=2, elevation_delta=0, texture=.2, visibility=1, vibration=0)); edge['lidar'][label]['rna'] = 'predice'
    except ValueError as e: edge['lidar'][label]['rna'] = str(e)
mm = HybridMission(seed=42); mm.step(); mm.inject('falla_sensor', sensor='distance'); mm.inject('falla_sensor', sensor='elevation_delta')
r2 = mm.step(); edge['all_sensors'] = dict(reason=r2['reason'], moved=r2['moved'], nav_valid=r2['nav_valid'])
mm = HybridMission(seed=42); mm.step(); e3 = mm.inject('barranco'); r3 = mm.step(); edge['cliff'] = dict(reason=r3['reason'], cliff=e3['position'], pos=r3['position'])
# no route: surround the rover with obstacles in a fresh mission
mm = HybridMission(seed=42); mm.step()
pos = mm.position
for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
    cell = (pos[0]+dr, pos[1]+dc)
    if mm.world.in_bounds(cell) and cell not in mm.world.refuges:
        mm.world.obstacles.add(cell); mm.belief.obstacles.add(cell)
mm.replan_reason = 'PRUEBA_SIN_RUTA'
rr = [mm.step() for _ in range(12)]
edge['no_route'] = dict(reasons=[x['reason'] for x in rr[:3]], last=rr[-1]['reason'], outcome=mm.outcome, state=mm.state, finished=mm.finished)
gp = GeneticPlanner(seed=1)
from ares.world import World
ww = World(seed=1)
edge['repair'] = dict(input=[(99, -5), (float('nan'), 3), ('x', 'y'), (2.6, 3.2)], output=[list(x) for x in gp.repair([(99, -5), (float('nan'), 3), ('x', 'y'), (2.6, 3.2)], ww)])
s = Session(); edge['jupiter'] = s.dispatch('configure', {'planet': 'Júpiter', 'mode': 'rover'})
try: validate_config(dict(battery=float('nan'))); edge['nan_slider'] = 'aceptado'
except ValueError as e: edge['nan_slider'] = str(e)
try: validate_config(dict(battery=150)); edge['impossible'] = 'aceptado'
except ValueError as e: edge['impossible'] = str(e)
t1, t2 = HybridMission(seed=7), HybridMission(seed=7); t1.run(); t2.run()
edge['same_seed'] = json.dumps(t1.logger.trace, sort_keys=True) == json.dumps(t2.logger.trace, sort_keys=True)
outs = []
for _ in range(2):
    mm = HybridMission(seed=42); mm.step(); mm.step()
    mm.inject('meteorito'); mm.inject('bateria_baja'); x = mm.step(); outs.append((x['reason'], x['battery'], x['position']))
edge['simultaneous'] = dict(runs=outs, identical=outs[0] == outs[1])
mm = HybridMission(seed=42, science_count=0); se = mm.run(); edge['no_science'] = dict(outcome=se['outcome'], science=se['science'], steps=se['steps'], state=se['state'])
E['edge'] = edge
E['probe'] = HybridMission(planet='Júpiter', mode='sonda', seed=42).run()
json.dump(E, open(f'{OUT}/evidence.json', 'w'), ensure_ascii=False, indent=1, default=str)
print('ok')
