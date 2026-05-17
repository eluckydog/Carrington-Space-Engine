#!/usr/bin/env python3
"""解析BGS卡灵顿HDZ数据"""
import csv, datetime, statistics, sys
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

grw = parse_hdz(root + r'\hdz\182995\hdz\GRW_1859.hdz')
kew = parse_hdz(root + r'\hdz\182995\hdz\KEW_1859.hdz')

# Quiet baseline - use Aug 27 (quiet day before precursor)
def quiet_baseline(data, day=27, hour_start=0, hour_end=6):
    vals = [h for ts,h,d,z in data if ts.day==day and hour_start<=ts.hour<hour_end and h]
    return statistics.mean(vals) if vals else None

h0_grw = quiet_baseline(grw)
if h0_grw is None:
    h0_grw = quiet_baseline(grw, day=25, hour_start=11, hour_end=23)
h0_kew = quiet_baseline(kew)
if h0_kew is None:
    h0_kew = quiet_baseline(kew, day=25, hour_start=0, hour_end=23)
print(f'Quiet H0: GRW={h0_grw:.1f} nT  KEW={h0_kew:.1f} nT')

# Daily min delta-H
for stn, data, h0 in [('GRW', grw, h0_grw), ('KEW', kew, h0_kew)]:
    print(f'\n=== {stn} hourly ΔH-H0 ===')
    print('  Date      minΔH(nT)  time    H(nT)')
    by_day = defaultdict(list)
    for ts,h,d,z in data:
        if h: by_day[ts.day].append((ts, h, d))
    for day in sorted(by_day.keys()):
        vals = by_day[day]
        mn = min(vals, key=lambda x: x[1])
        dh = mn[1] - h0
        lbl = f'Aug{day:02d}' if day <= 31 else f'Sep{day-31:02d}'
        print(f'  {lbl}  {dh:8.0f}   {mn[0].strftime("%H:%M")}  {mn[1]:.0f}')

# Storm peak analysis
print('\n=== STORM PEAK ANALYSIS ===')
for stn, data, h0 in [('GRW', grw, h0_grw), ('KEW', kew, h0_kew)]:
    dh_vals = [(ts, h-h0, h) for ts,h,d,z in data if h]
    min_dh = min(dh_vals, key=lambda x: x[1])
    max_dh = max(dh_vals, key=lambda x: x[1])
    print(f'{stn}:')
    print(f'  Overall min ΔH = {min_dh[1]:.0f} nT at {min_dh[0]}')
    print(f'  Overall max ΔH = {max_dh[1]:.0f} nT at {max_dh[0]}')
    
    # Precursor (Aug 28-29)
    prec = [(ts,h-h0) for ts,h,d,z in data if h and ts.day in (28,29)]
    if prec:
        pm = min(prec, key=lambda x: x[1])
        print(f'  Precursor (Aug 28-29) min ΔH = {pm[1]:.0f} nT at {pm[0]}')

# Aug 28 vs Sep 1/2 shape
print('\n=== AUG 28 (precursor) FINE STRUCTURE ===')
for stn, data, h0 in [('GRW', grw, h0_grw)]:
    dh_28 = [(ts, h-h0) for ts,h,d,z in data if h and ts.day==28 and ts.hour>=6]
    if dh_28:
        pm = min(dh_28, key=lambda x: x[1])
        print(f'{stn} Aug 28 after 06:00: min ΔH={pm[1]:.0f} nT at {pm[0]}')
        # Show hourly around minimum
        for ts,dh in dh_28:
            h_str = ts.strftime("%H:%M")
            if abs(ts.hour - pm[0].hour) <= 2:
                print(f'  {h_str}  ΔH={dh:.0f}')

print('\n=== SEP 2 (main storm) FINE STRUCTURE ===')
for stn, data, h0 in [('GRW', grw, h0_grw)]:
    for day in [1, 2, 3]:
        dh = [(ts, h-h0) for ts,h,d,z in data if h and ts.day==day]
        if dh:
            pm = min(dh, key=lambda x: x[1])
            print(f'{stn} Sep {day}: min ΔH = {pm[1]:.0f} nT at {pm[0]}')
