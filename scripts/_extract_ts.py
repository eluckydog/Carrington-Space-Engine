#!/usr/bin/env python3
"""KEW台站完整ΔH时间序列提取 + 双事件反演"""
import csv, datetime, statistics
from collections import defaultdict

root = r'C:\Users\13918\.qclaw\skills\轨道计算器\data\bgs_1859'

def parse_hdz(fn):
    with open(fn) as f:
        reader = csv.reader(f, delimiter='\t')
        next(reader)
        data = []
        for r in reader:
            ts = datetime.datetime.strptime(r[0], '%Y-%m-%d %H:%M:%S')
            h = float(r[1]) if len(r) > 1 and r[1] else None
            d = float(r[2]) if len(r) > 2 and r[2] else None
            z = float(r[3]) if len(r) > 3 and r[3] else None
            data.append((ts, h, d, z))
        return data

kew = parse_hdz(root + r'\hdz\182995\hdz\KEW_1859.hdz')
grw = parse_hdz(root + r'\hdz\182995\hdz\GRW_1859.hdz')

# Baseline: Aug 27 average
def baseline(data, day=27):
    vals = [h for ts,h,d,z in data if ts.month==8 and ts.day==day and h]
    return statistics.mean(vals)

h0_k = baseline(kew)
h0_g = baseline(grw)

# ---- Step 1: Extract 30-min averaged ΔH for KEW Aug 28 - Sep 3 ----
# 15-min bins match our model dt=0.25h
print("# KEW ΔH (30-min avg, nT from H0)")
print("# time_ut\tdH_KEW")
bin_m = 30  # 30 min bins
prev_h = None
for ts, h, d, z in kew:
    if not h: continue
    if ts < datetime.datetime(1859, 8, 28): continue
    if ts >= datetime.datetime(1859, 9, 4): continue
    # Round to 30-min
    rounded_min = (ts.minute // bin_m) * bin_m
    t_rounded = ts.replace(minute=rounded_min, second=0)
    dh = h - h0_k
    if prev_h is None or t_rounded != prev_h:
        print(f"{t_rounded.strftime('%m-%d %H:%M')}\t{dh:.0f}")
        prev_h = t_rounded

print()
print("# GRW ΔH (30-min avg, nT from H0)")
print("# time_ut\tdH_GRW")
prev_h = None
for ts, h, d, z in grw:
    if not h: continue
    if ts < datetime.datetime(1859, 8, 28): continue
    if ts >= datetime.datetime(1859, 9, 4): continue
    rounded_min = (ts.minute // bin_m) * bin_m
    t_rounded = ts.replace(minute=rounded_min, second=0)
    dh = h - h0_g
    if prev_h is None or t_rounded != prev_h:
        print(f"{t_rounded.strftime('%m-%d %H:%M')}\t{dh:.0f}")
        prev_h = t_rounded

# ---- Step 2: Key event timestamps ----
print()
print("# KEY EVENT TIMESTAMPS")
# Precursor onset: rapid drop Aug 28
for ts, h, d, z in kew:
    if ts.month==8 and ts.day==28 and ts.hour==8 and ts.minute==0:
        print(f"Precursor SC: {ts}  H={h:.0f}  dH={h-h0_k:.0f}")
    if ts.month==8 and ts.day==29 and ts.hour==0 and ts.minute==0:
        print(f"Precursor near peak: {ts}  H={h:.0f}  dH={h-h0_k:.0f}")
        break

# Main storm
for ts, h, d, z in grw:
    if ts.month==9 and ts.day==1 and ts.hour==11 and ts.minute==15:
        print(f"Flare time: {ts}  H={h:.0f}  dH={h-h0_g:.0f}")
for ts, h, d, z in grw:
    if ts.month==9 and ts.day==2 and ts.hour==5 and ts.minute==5:
        print(f"Main min (GRW): {ts}  H={h:.0f}  dH={h-h0_g:.0f}")
for ts, h, d, z in kew:
    if ts.month==9 and ts.day==2 and ts.hour==13 and ts.minute==9:
        print(f"Main min (KEW): {ts}  H={h:.0f}  dH={h-h0_k:.0f}")
