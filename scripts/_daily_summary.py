#!/usr/bin/env python3
"""完整解析 + 导出卡灵顿实测数据"""
import csv, datetime, statistics
from collections import defaultdict

root = r'C:\Users\13918\.qclaw\skills\轨道计算器\data\bgs_1859'
out = root + r'\parsed'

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

# Baseline from Aug 27 (quietest day)
def baseline_h(data, day=27):
    vals = [h for ts,h,d,z in data if ts.month==8 and ts.day==day and h]
    return statistics.mean(vals) if vals else None

h0_grw = baseline_h(grw) or 17516.8
h0_kew = baseline_h(kew) or 17440.4
print(f'Quiet H0: GRW={h0_grw:.1f}  KEW={h0_kew:.1f}')
print(f'Date        GRW_ΔH_min  time     KEW_ΔH_min  time     | GRW_H_min  KEW_H_min')

# Cross-station daily comparison
for day in range(25, 32):
    g = [(ts, h-h0_grw, h) for ts,h,d,z in grw if h and ts.day==day]
    k = [(ts, h-h0_kew, h) for ts,h,d,z in kew if h and ts.day==day]
    if not g: continue
    gm = min(g, key=lambda x: x[1])
    km = min(k, key=lambda x: x[1]) if k else (None, 0, 0)
    lbl = f'Aug{day:02d}'
    print(f'{lbl}  {gm[1]:+7.0f}   {gm[0].strftime("%H:%M")}  {km[1]:+7.0f}   {km[0].strftime("%H:%M") if km[0] else "--:--"}  |  {gm[2]:.0f}  {km[2]:.0f}')

for day in range(1, 6):
    g = [(ts, h-h0_grw, h) for ts,h,d,z in grw if h and ts.day==day]
    k = [(ts, h-h0_kew, h) for ts,h,d,z in kew if h and ts.day==day]
    if not g: continue
    gm = min(g, key=lambda x: x[1])
    km = min(k, key=lambda x: x[1]) if k else (None, 0, 0)
    lbl = f'Sep{day:02d}'
    # ts.month check
    gm2 = min([(ts, h-h0_grw, h) for ts,h,d,z in grw if h and ts.month==9 and ts.day==day and ts.hour<6], key=lambda x: x[1])
    print(f'{lbl}  {gm2[1]:+7.0f}   {gm2[0].strftime("%H:%M")}  {km[1]:+7.0f}   {km[0].strftime("%H:%M") if km[0] else "--:--"}  |  {gm2[2]:.0f}  {km[2]:.0f}')
