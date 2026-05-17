#!/usr/bin/env python3
"""Bartels(1937) vs 2023 digitization comparison for KEW H"""
import csv, datetime, statistics, math
root = r'C:\Users\13918\.qclaw\skills\轨道计算器\data\bgs_1859'
# Load 2023 digitization (HDZ)
with open(root + r'\hdz\182995\hdz\KEW_1859.hdz') as f:
    reader = csv.reader(f, delimiter='\t')
    next(reader)
    hdz = {}
    for r in reader:
        ts = datetime.datetime.strptime(r[0], '%Y-%m-%d %H:%M:%S')
        h = float(r[1]) if len(r)>1 and r[1].strip() else None
        hdz[ts] = h
# Load Bartels (1937) digitization
bt = {}
with open(root + r'\bartels\182995\bartels\Kew_H_digitization_from_Bartels_1937\Kew_H_0901_back_H.txt') as f:
    reader = csv.reader(f, delimiter='\t')
    next(reader)
    for r in reader:
        ts = datetime.datetime.strptime(f"{r[0]} {r[1]}", '%Y-%m-%d %H:%M:%S')
        h = float(r[4])  # subtractedH = ΔH
        bt[ts] = h
print("=== KEW: 2023 HDZ vs Bartels(1937) Digitization ===")
print(f"HDZ points: {len(hdz)} (with H: {sum(1 for v in hdz.values() if v)})")
print(f"Bartels points: {len(bt)}")
# Find overlapping timestamps
common = sorted([ts for ts in bt if ts in hdz and hdz[ts] is not None and bt[ts] is not None])
print(f"Common timestamps: {len(common)}")
# Compute baseline for HDZ (Aug 27 quiet day)
h0_hdz = statistics.mean([h for ts,h in hdz.items() if h and ts.month==8 and ts.day==27])
# Compare (filter NaN/inf)
h_diffs = []
h_2023_vals = []
h_bartels_vals = []
for ts in common:
    dh_2023 = hdz[ts] - h0_hdz
    dh_bart = bt[ts]
    if math.isnan(dh_bart) or math.isinf(dh_bart) or math.isnan(dh_2023) or math.isinf(dh_2023):
        continue
    h_2023_vals.append(dh_2023)
    h_bartels_vals.append(dh_bart)
    h_diffs.append(dh_2023 - dh_bart)
mean_diff = statistics.mean(h_diffs)
std_diff = statistics.stdev(h_diffs) if len(h_diffs) > 1 else 0
rms_diff = math.sqrt(sum(d*d for d in h_diffs)/len(h_diffs))
print(f"Valid comparisons: {len(h_diffs)}/{len(common)}")
print(f"\nHDZ baseline H0 = {h0_hdz:.0f} nT")
print(f"Bartels: subtracting △ from baseline = H(t) - H0_HDZ?")
print(f"  2023 uses: ΔH = rawH - H0(Aug27)")
print(f"  Bartels uses: ΔH directly as subtractedH")
print(f"")
print(f"Mean diff (2023-Bart): {mean_diff:.1f} nT")
print(f"Std diff:              {std_diff:.1f} nT")
print(f"RMS diff:              {rms_diff:.1f} nT")
# Key comparisons at storm peaks
print(f"\n=== Key comparison points ===")
targets = [
    (1859,8,28,23,30, "Precursor SC"),
    (1859,8,29,0,30,  "Precursor peak"),
    (1859,8,29,12,0,  "Precursor recovery"),
    (1859,8,30,0,0,   "Recovery day"),
    (1859,9,1,0,0,    "Pre-main quiet"),
    (1859,9,2,6,0,    "Main SC period"),
    (1859,9,2,8,0,    "Main storm deep"),
    (1859,9,3,0,0,    "Post-storm recovery"),
]
for y,m,d,hh,mm,label in targets:
    ts = datetime.datetime(y,m,d,hh,mm)
    nearest_hdz = None
    nearest_bt = None
    for dt in range(-5, 6):
        test_ts = ts + datetime.timedelta(minutes=dt)
        if test_ts in hdz and hdz[test_ts]:
            nearest_hdz = hdz[test_ts] - h0_hdz
            break
    for dt in range(-5, 6):
        test_ts = ts + datetime.timedelta(minutes=dt)
        if test_ts in bt and bt[test_ts] is not None:
            nearest_bt = bt[test_ts]
            break
    dh_23 = f"{nearest_hdz:5.0f}" if nearest_hdz is not None else "  -- "
    dh_37 = f"{nearest_bt:5.0f}" if nearest_bt is not None else "  -- "
    diff = ""
    if nearest_hdz is not None and nearest_bt is not None:
        diff = f"  diff={nearest_hdz - nearest_bt:.0f}"
    print(f"  {label:20s}:  2023={dh_23} nT  Bart={dh_37} nT{diff}")
# Overall stats
print(f"\n=== Quality assessment ===")
print(f"  RMS difference: {rms_diff:.1f} nT")
print(f"  Mean difference: {mean_diff:.1f} nT")
print(f"  Correlation: {statistics.correlation(h_2023_vals, h_bartels_vals):.3f}")
print(f"  Should be: < 50 nT RMS for reliable digitization")
print(f"\n=== Conclusion ===")
if rms_diff < 30:
    print(f"  EXCELLENT agreement (RMS={rms_diff:.0f} nT) — 1937 and 2023 digitizations consistent")
elif rms_diff < 60:
    print(f"  MODERATE agreement (RMS={rms_diff:.0f} nT) — some systematic offset")
else:
    print(f"  POOR agreement (RMS={rms_diff:.0f} nT) — possible digitization errors")

