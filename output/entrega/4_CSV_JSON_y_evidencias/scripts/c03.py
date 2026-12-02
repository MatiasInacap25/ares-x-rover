import sys, json
sys.path.insert(0, 'src')
from ares.mission import HybridMission
out = {}
a = HybridMission(seed=42); a.prepare()
b = HybridMission(seed=42)
orig = b.supervisor.filter_routes
def forced(cands, cliffs, obs):
    acc, rej = orig(cands, cliffs, obs)
    if len(acc) >= 3 and not getattr(b, '_forced', False):
        b._forced = True
        return [acc[2]] + [i for i in acc if i != acc[2]], rej
    return acc, rej
b.supervisor.filter_routes = forced; b.prepare()
ca, cb = a.ga['candidates'][a.ga['chosen']], b.ga['candidates'][b.ga['chosen']]
ra = [a.step() for _ in range(3)]; rb = [b.step() for _ in range(3)]
out['forced'] = dict(chosen_a=a.ga_runs[0]['ga']['chosen'], chosen_b=b.ga_runs[0]['ga']['chosen'],
    A=dict(fitness=ca['fitness'], dist=ca['distance'], order=ca['science_order'], first=ca['route'][:6]),
    B=dict(fitness=cb['fitness'], dist=cb['distance'], order=cb['science_order'], first=cb['route'][:6]),
    pos_a=[r['position'] for r in ra], pos_b=[r['position'] for r in rb])
sa, sb = a.run(), b.run()
keys = ('success','steps','battery_left','science','distance','collisions','replans')
out['forced']['sum_a'] = {k: sa[k] for k in keys}; out['forced']['sum_b'] = {k: sb[k] for k in keys}
for w in (dict(science=0.), dict(distance=6.), dict(predicted_risk=10.), dict(energy=5.)):
    m = HybridMission(seed=42, weights={**dict(science=3., distance=1., energy=1., predicted_risk=2., time=1.), **w}); m.prepare()
    c = m.ga['candidates'][m.ga['chosen']]
    out[json.dumps(w)] = dict(dist=c['distance'], fitness=c['fitness'], order=c['science_order'], comps=c['components'])
m = HybridMission(seed=42, battery=12); s = m.run(); out['bat12'] = {k: s[k] for k in ('science','samples','instruments','steps','battery_left','distance')}
out['bat12_first_plan'] = None
json.dump(out, open(sys.argv[1], 'w'), ensure_ascii=False, indent=1, default=str)
print(json.dumps(out, ensure_ascii=False, default=str)[:3500])
