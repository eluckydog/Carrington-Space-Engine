#!/usr/bin/env python3
"""GRW实测反演验证 + KEW/GRW双站联合"""
import csv, datetime, statistics, sys, math
sys.path.insert(0, 'modules')
sys.path.insert(0, '.')
from geomagnetic_storm.dst_model_v2 import DstEvolutionModelV2 as DstV2
from earth_environ import DipoleTilt, PressureCorrection

root = r'C:\Users\13918\.qclaw\skills\轨道计算器\data\bgs_1859'

def parse_hdz(fn):
    with open(fn) as f:
        reader = csv.reader(f, delimiter='\t')
        next(reader)
        data = []
        for r in reader:
            ts = datetime.datetime.strptime(r[0], '%Y-%m-%d %H:%M:%S')
            h = float(r[1]) if len(r)>1 and r[1].strip() else None
            data.append((ts, h))
        return data

kew = parse_hdz(root + r'\hdz\182995\hdz\KEW_1859.hdz')
grw = parse_hdz(root + r'\hdz\182995\hdz\GRW_1859.hdz')

def get_h0(data, day=27):
    vals = [h for _,h in data if h and _.month==8 and _.day==day]
    return statistics.mean(vals) if vals else None

h0_k = get_h0(kew)
h0_g = get_h0(grw)
print(f"KEW H0={h0_k:.0f}  GRW H0={h0_g:.0f}")

def bins(data, h0, start, end):
    obs = {}
    for ts, h in data:
        if not h or ts < start or ts >= end: continue
        rm = (ts.minute // 30) * 30
        t = ts.replace(minute=rm, second=0)
        obs.setdefault(t, []).append(h - h0)
    ts_s = []; vs = []
    for t in sorted(obs):
        ts_s.append((t - start).total_seconds() / 3600)
        vs.append(statistics.mean(obs[t]))
    return ts_s, vs

st = datetime.datetime(1859, 8, 28)
et = datetime.datetime(1859, 9, 4)
kt, kv = bins(kew, h0_k, st, et)
gt, gv = bins(grw, h0_g, st, et)

print(f"KEW bins: {len(kt)}, GRW bins: {len(gt)}")

# Find peaks
k_min = min([(t,v) for t,v in zip(kt,kv) if v], key=lambda x:x[1])
g_min = min([(t,v) for t,v in zip(gt,gv) if v], key=lambda x:x[1])
print(f"KEW min: ΔH={k_min[1]:.0f} @ t={k_min[0]:.0f}h")
print(f"GRW min: ΔH={g_min[1]:.0f} @ t={g_min[0]:.0f}h")

# ---- Dual station inversion ----
def compute_bz(t, p):
    bz = 0.0
    if 22 <= t < 23: bz = 25 * (t - 22)
    elif 23 <= t < 24: bz = 25 - 50 * (t - 23)
    elif 24 <= t < 24 + p['m1']:
        f = (t - 24) / p['m1']
        bz = -abs(p['bz1']) * (1.0 - 0.3 * math.sin(2 * math.pi * f))
    elif 24 + p['m1'] <= t < 24 + p['m1'] + 48:
        rec = math.exp(-(t - 24 - p['m1']) / 48)
        bz = -abs(p['bz1']) * 0.2 * rec
    elif 101 <= t < 102: bz = 30 * (t - 101)
    elif 102 <= t < 102.5: bz = 30 - 60 * (t - 102)
    elif 102.5 <= t < 102.5 + p['m2']:
        f = (t - 102.5) / p['m2']
        bz = -abs(p['bz2']) * (0.8 + 0.2 * math.sin(math.pi * f))
    elif 102.5 + p['m2'] <= t < 102.5 + p['m2'] + p['r2']:
        rec = math.exp(-(t - 102.5 - p['m2']) / p['r2'])
        bz = -abs(p['bz2']) * 0.15 * rec
    elif t < 22 or (24+p['m1']+48 <= t < 101):
        bz = -3
    return bz

def get_doy(t): return min(248, max(240, 240+int(t/24)))

def run_inversion(bz1_vals, bz2_vals, m1_vals, m2_vals, r2_vals, fac_vals):
    results = []
    for factor in fac_vals:
     for bz2 in bz2_vals:
      for m2 in m2_vals:
       for bz1 in bz1_vals:
        for m1 in m1_vals:
         for r2 in r2_vals:
          p = {'bz1':bz1,'m1':m1,'bz2':bz2,'m2':m2,'r2':r2}
          m = DstV2({'sat_dst_half':1200,'self_saturation':True,'tilt_enabled':True,'tilt_comp':True,'dcf_comp':True})
          m.inject_components(DipoleTilt(240,12), PressureCorrection())
          dt=0.5; dst=0.0
          prof = [0.0]*336
          for i in range(336):
              t=i*dt
              bz=compute_bz(t,p)*0.7
              _, dst = m.step(dst,2360,bz,5,dt,3.0,get_doy(t),t%24,2360)
              prof[i]=dst
          # GRW error
          err_g=0; n_g=0
          for tt,dd in zip(gt,gv):
              idx = min(int(tt/dt),335)
              dh_p = factor * prof[idx]
              if dd and abs(dd)<600:
                  err_g += abs(dh_p - dd)
                  n_g += 1
          if n_g<20: continue
          rms_g = math.sqrt(err_g/n_g)
          results.append({'fac':factor,'bz2':bz2,'m2':m2,'bz1':bz1,'m1':m1,'r2':r2,'rms':rms_g,'n':n_g,'type':'GRW'})
    return results

# GRW inversion
res_g = run_inversion([-30,-50,-80], [-60,-80,-120,-180], [2,4,6], [2,4,6], [12,24,48], [0.35,0.55,0.8])
res_g.sort(key=lambda r:r['rms'])

print(f"\n=== GRW INVERSION: {len(res_g)} combos ===")
print(f"  fac bz2 m2 bz1 m1 r2  RMSE  N")
for r in res_g[:15]:
    print(f"  {r['fac']:.2f} {r['bz2']:4d} {r['m2']:4.0f} {r['bz1']:4d} {r['m1']:4.0f} {r['r2']:4d} {r['rms']:5.0f} {r['n']:4d}")

b_g = res_g[0]
print(f"\n=== GRW BEST FIT ===")
print(f"  Factor: {b_g['fac']}")
print(f"  CME1 Bz: {b_g['bz1']} nT, m1={b_g['m1']:.0f}h")
print(f"  CME2 Bz: {b_g['bz2']} nT, m2={b_g['m2']:.0f}h, r2={b_g['r2']}h")
print(f"  GRW RMSE: {b_g['rms']:.0f} nT")

# ---- Sensitivity analysis ----
print(f"\n=== GRW Sensitivity ===")
for pk, pl in [('fac','Factor'),('bz2','Bz2'),('m2','m2'),('bz1','Bz1'),('r2','r2')]:
    vals = {}
    for r in res_g:
        k = r[pk]
        vals.setdefault(k,[]).append(r['rms'])
    for k in sorted(vals):
        vs = vals[k]
        print(f"  {pl}={str(k):>5s}: avg={sum(vs)/len(vs):5.0f} (n={len(vs)})")

# Best fit detail
p_best = {'bz1':b_g['bz1'],'m1':b_g['m1'],'bz2':b_g['bz2'],'m2':b_g['m2'],'r2':b_g['r2']}
m = DstV2({'sat_dst_half':1200,'self_saturation':True,'tilt_enabled':True,'tilt_comp':True,'dcf_comp':True})
m.inject_components(DipoleTilt(240,12), PressureCorrection())
dst=0.0
print(f"\n  t(h) Bz  Dst  ΔH_GRW  ΔH_KEW  (obsG) (obsK)")
for i in range(336):
    t=i*0.5
    bz=compute_bz(t,p_best)*0.7
    _, dst = m.step(dst,2360,bz,5,0.5,3.0,get_doy(t),t%24,2360)
    dh_p = b_g['fac'] * dst
    if i%12==0 or (abs(dh_p)>80 and i%4==0):
        obs_g = None; obs_k = None
        for tt,dd in zip(gt,gv):
            if abs(tt-t)<0.3 and dd: obs_g=dd; break
        for tt,dd in zip(kt,kv):
            if abs(tt-t)<0.3 and dd: obs_k=dd; break
        og = f"{obs_g:5.0f}" if obs_g else "  -- "
        ok = f"{obs_k:5.0f}" if obs_k else "  -- "
        print(f"  {t:5.1f} {bz:4.0f} {dst:5.0f} {dh_p:5.0f} {dh_p:5.0f}      {og}  {ok}")
