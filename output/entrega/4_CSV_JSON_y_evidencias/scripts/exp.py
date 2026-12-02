import sys, json, time
sys.path.insert(0, 'src')
from ares.experiments import run_experiments, summary_records, SCENARIOS
from ares.mission import POLICIES
out = sys.argv[1]
res = {}
for sc in SCENARIOS:
    t = time.time()
    df = run_experiments(list(POLICIES), seeds=20, scenario=sc, first_seed=0)
    df.to_csv(f'{out}/exp_{sc}.csv', index=False)
    rec = summary_records(df)
    # extra: IQR of key metrics
    for r in rec:
        sub = df[df.policy == r['policy']]
        r['iqr'] = {m: float(sub[m].astype(float).quantile(.75) - sub[m].astype(float).quantile(.25)) for m in ['battery_left','distance','steps','science']}
        r['wall_s_mean'] = float(sub['wall_s'].mean())
    res[sc] = dict(label=SCENARIOS[sc]['label'], records=rec, elapsed_s=round(time.time()-t,1))
    print(sc, res[sc]['elapsed_s'], flush=True)
json.dump(res, open(f'{out}/experiments.json','w'), ensure_ascii=False, indent=1)
