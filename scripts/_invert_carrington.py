#!/usr/bin/env python3
"""Dual CME Carrington inversion - file output"""
import csv, datetime, statistics, sys, math
sys.path.insert(0, 'modules')
sys.path.insert(0, '.')
from geomagnetic_storm.dst_model_v2 import DstEvolutionModelV2 as DstV2
from earth_environ import DipoleTilt, PressureCorrection

root = r'C:\Users\13918\.qclaw\skills\轨道计算器\data\bgs_1859'
outfile = r'C:\Users\13918\.qclaw\skills\轨道计算器\scripts\inversion_output.txt'
outf = open(outfile, 'w', encoding='utf-8')

def log(s):
    print(s)
    outf.write(s + '\n')

def parse_hdz(fn):
    with open(fn) as f:
        reader = csv.reader(f, delimiter='\t')
        next(reader)
        data = []
        for r in reader:
            ts = datetime.datetime.strptime(r[0], '%Y-%m-%d %H:%M:%S')
            h = float(r[1]) if len(r)>1 and r[1] else None
            data.append((ts, h))
        return data

kew = parse_hdz(root + r'\hdz\182995\hdz\KEW_1859.hdz')
h0_k = statistics.mean([h for _,h in kew if h and _.month==8 and _.day==27])
log(f"KEW H0={h0_k:.0f}")

def bins(data,h0,start,end):
    obs={}
    for ts,h in data:
        if not h or ts<start or ts>=end: continue
        rm=(ts.minute//30)*30
        t=ts.replace(minute=rm,second=0)
        obs.setdefault(t,[]).append(h-h0)
    ts_s=[]; vs=[]
    for t in sorted(obs):
        ts_s.append((t-start).total_seconds()/3600)
        vs.append(statistics.mean(obs[t]))
    return ts_s,vs

st=datetime.datetime(1859,8,28)
et=datetime.datetime(1859,9,4)
kt,kv=bins(kew,h0_k,st,et)
log(f"Obs points: {len(kt)}")

def compute_bz(t, p):
    bz = 0.0
    if 22 <= t < 23:
        bz = 25 * (t - 22)
    elif 23 <= t < 24:
        bz = 25 - 50 * (t - 23)
    elif 24 <= t < 24 + p['main1']:
        frac = (t - 24) / p['main1']
        bz = -abs(p['bz1']) * (1.0 - 0.3 * math.sin(2 * math.pi * frac))
    elif 24 + p['main1'] <= t < 24 + p['main1'] + p['rec1']:
        rec = math.exp(-(t - 24 - p['main1']) / p['rec1'])
        bz = -abs(p['bz1']) * 0.2 * rec
    elif 101 <= t < 102:
        bz = 30 * (t - 101)
    elif 102 <= t < 102.5:
        bz = 30 - 60 * (t - 102)
    elif 102.5 <= t < 102.5 + p['main2']:
        frac = (t - 102.5) / p['main2']
        bz = -abs(p['bz2']) * (0.8 + 0.2 * math.sin(math.pi * frac))
    elif 102.5 + p['main2'] <= t < 102.5 + p['main2'] + p['rec2']:
        rec = math.exp(-(t - 102.5 - p['main2']) / p['rec2'])
        bz = -abs(p['bz2']) * 0.15 * rec
    elif t < 22 or (24+p['main1']+p['rec1'] <= t < 101):
        bz = -3
    return bz

def get_doy(t): return min(248, max(240, 240+int(t/24)))

results = []
count = 0
for factor in [0.35, 0.55, 0.8]:
 for bz2 in [-80, -120, -180]:
  for main2 in [2.0, 4.0, 6.0]:
   for bz1 in [-30, -50, -80]:
    for main1 in [2.0, 4.0, 6.0]:
     for rec2 in [12, 24, 48]:
      
      count += 1
      if count % 50 == 0:
          log(f"  progress: {count}/486")
      
      p = {'bz1': bz1, 'main1': main1, 'rec1': 48,
           'bz2': bz2, 'main2': main2, 'rec2': rec2}
      
      m = DstV2({'sat_dst_half':1200,'self_saturation':True,'tilt_enabled':True,
                  'tilt_comp':True,'dcf_comp':True})
      m.inject_components(DipoleTilt(240,12), PressureCorrection())
      
      dt=0.5; dst=0.0; err_tot=0; n_m=0
      prof = []
      for i in range(336):
          t=i*dt
          bz=compute_bz(t, p) * 0.7
          _,dst=m.step(dst,2360,bz,5,dt,3.0,get_doy(t),t%24,2360)
          prof.append(dst)
      
      for tt, dh in zip(kt, kv):
          idx = min(int(tt/dt), len(prof)-1)
          dh_pred = factor * prof[idx]
          if dh and abs(dh) < 600:
              err_tot += abs(dh_pred - dh)
              n_m += 1
      
      if n_m < 20: continue
      rmse = math.sqrt(err_tot/n_m)
      results.append({'fac':factor,'bz2':bz2,'m2':main2,
                      'bz1':bz1,'m1':main1,'r2':rec2,'rm':rmse,'n':n_m})

results.sort(key=lambda r:r['rm'])
log(f"\n=== {len(results)}/{count} combos ===")
log(f"  fac bz2 m2  bz1 m1  rec2  RMSE  N")
for r in results[:20]:
    log(f"  {r['fac']:.2f} {r['bz2']:4d} {r['m2']:4.0f} {r['bz1']:4d} {r['m1']:4.0f} {r['r2']:4d}  {r['rm']:5.0f} {r['n']:4d}")

b=results[0]
log(f"\n=== BEST FIT ===")
log(f"  Factor(ΔH/Dst): {b['fac']}")
log(f"  CME1 Bz: {b['bz1']} nT, main={b['m1']:.0f}h")
log(f"  CME2 Bz: {b['bz2']} nT, main={b['m2']:.0f}h, rec={b['r2']}h")
log(f"  RMSE: {b['rm']:.0f} nT  N={b['n']}")

# Best fit detail
bp = {'bz1': b['bz1'], 'main1': b['m1'], 'rec1': 48,
      'bz2': b['bz2'], 'main2': b['m2'], 'rec2': b['r2']}
m=DstV2({'sat_dst_half':1200,'self_saturation':True,'tilt_enabled':True,
         'tilt_comp':True,'dcf_comp':True})
m.inject_components(DipoleTilt(240,12), PressureCorrection())
dst=0.0
log(f"\n  t(h) Bz Dst ΔHpr ΔHob")
for i in range(336):
    t=i*0.5
    bz=compute_bz(t,bp)*0.7
    _,dst=m.step(dst,2360,bz,5,0.5,3.0,get_doy(t),t%24,2360)
    dh_p=b['fac']*dst
    dh_o=None
    for tt,dd in zip(kt,kv):
        if abs(tt-t)<0.3 and dd and abs(dd)<600: dh_o=dd; break
    if i%24==0 or (abs(dh_p)>80 and i%8==0):
        ob=f"{dh_o:5.0f}" if dh_o else "  -- "
        # also log KEW obs if available
        if dh_o: log(f"  {t:5.1f} {bz:4.0f} {dst:6.0f} {dh_p:5.0f} {ob}  k={abs(dh_o-dh_p):.0f}")
outf.close()
