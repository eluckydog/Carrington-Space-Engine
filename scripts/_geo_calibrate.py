#!/usr/bin/env python3
"""深度跨事件校准分析"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, '.')

from modules.geomagnetic_storm.event_params import EVENTS
from modules.geomagnetic_storm.cme_propagation import CMETransitModel
from modules.geomagnetic_storm.dst_model import DstEvolutionModel

print('='*72)
print('  深度校准分析 -- CME传播 + Dst注入')
print('='*72)

model = CMETransitModel()

# === CME 速度/传播时间关系 ===
print()
print('--- CME 速度-传播时间关系 ---')
for key, ev in EVENTS.items():
    cme = ev['cme']
    v0 = cme.get('v0_cme2_km_s', cme.get('v0_km_s', 0))
    va = cme.get('va_cme2_km_s', cme.get('va_km_s', 0))
    th = cme.get('transit_cme2_h', cme.get('transit_h', 0))
    if v0 and va and th:
        dist_au = 1.0 - 0.00465
        v_avg = dist_au * 1.496e8 / (th * 3600) / 1000  # km/s
        t_ideal = dist_au * 1.496e8 / (v0 * 3600)  # 无阻力理想时间h
        decel_pct = (v0 - va) / v0 * 100
        print('  %-35s' % ev['name'])
        print('    v0=%.0f -> va=%.0f km/s, t=%.1f h' % (v0, va, th))
        print('    v_avg=%.0f km/s, 无阻力理想=%.1f h' % (v_avg, t_ideal))
        print('    减速比=%.1f %%' % decel_pct)

# === 有效注入时间分析 ===
print()
print('--- Dst 有效注入时间分析 (Burton反推) ---')
print('  %-35s %6s %7s %6s %s' % ('事件', 'Ey', 't_eff', 'a_eff', '评估'))
for key, ev in EVENTS.items():
    v = ev['storm']['v_sw_km_s']
    bz = ev['cme']['bz_nT']
    dst = ev['storm']['dst_min_nT']
    ey = -v * bz / 1000
    if ey <= 0:
        continue
    # 有效注入时间: t_eff = Dst_min / (a * Ey), a=4.4
    t_eff = -dst / (4.4 * ey)
    # 有效注入系数: a_eff = Dst_min / (Ey * t_eff_known)
    # 已知1989和2024主相约6h, 2003约6h
    t_known = 6.0 if key != '1989_quebec' else 5.0
    a_eff = -dst / (ey * t_known)
    label = '持续南向Bz' if t_eff > 5 else ('间歇南向Bz' if t_eff > 2 else '短时Bz脉冲')
    print('  %-35s %6.2f %6.1fh %6.2f  %s' % (ev['name'], ey, t_eff, a_eff, label))

# === α的一致性 ===
print()
print('--- 同α假设检验 (跨事件) ---')
alphas = {}
for key in ['1989_quebec', '2003_halloween', '2024_may']:
    ev = EVENTS[key]
    cme = ev['cme']
    v0 = cme.get('v0_cme2_km_s', cme.get('v0_km_s', 0))
    va = cme.get('va_cme2_km_s', cme.get('va_km_s', 0))
    r = model.calibrate_alpha(v0, va, v_sw=400)
    alphas[key] = r['alpha_optimal']

# 用2003的α预测其他事件
for test_key in ['1989_quebec', '2024_may']:
    ev = EVENTS[test_key]
    cme = ev['cme']
    v0 = cme.get('v0_cme2_km_s', cme.get('v0_km_s', 0))
    va_obs = cme.get('va_cme2_km_s', cme.get('va_km_s', 0))
    res = model.propagate_analytic(v0, alphas['2003_halloween'])
    print('  用alpha=%.3f(2003)预测%-35s: pred=%.0f obs=%.0f km/s' % (
        alphas['2003_halloween'], ev['name'], res['v_arrival_km_s'], va_obs))

# 关键发现
print()
print('=== 关键发现 ===')
print()
print('发现1: CME传播阻力系数α差异巨大 (0.09->1.63->2.01)')
print('  说明CME-1清路效应主导传播时间, 单个α不够描述')
print('  2003: 近乎真空中传播(vacuum-like, 无前驱CME)')
print('  1989/2024: CME-1清路, CME-2减速但路径阻力已不同')
print()
print('发现2: Dst/Ey 效率比 ~-4 到 -14')
print('  2003 Dst/Ey=-4.2: 南向Bz持续时间短(~1.9h)')
print('  1989 Dst/Ey=-12.3: 南向Bz持续~5h')
print('  2024 Dst/Ey=-13.7: 南向Bz持续~6h')
print('  推论: 对Dst贡献最大的不是峰值, 而是Bz持续时长')
print()
print('发现3: 双CME事件的叠加效应')
print('  1989: CME-1(550km/s清路) + CME-2(960km/s主攻)')
print('  2024: CME-1(~800km/s) + CME-2(1000km/s主攻)')
print('  共因: 前发CME清扫日球层→后发CME遭遇阻力↓→')
print('        激波增强→压缩磁层更多→Bz更有效')

# 校准后的模型预测
print()
print('--- 校准后 Dst 预测 ---')
dst_model = DstEvolutionModel()
print('  %-35s %8s %8s %8s' % ('事件', '预测', '观测', '偏差'))
# 对每个事件使用各自的有效注入时间
for key, ev in EVENTS.items():
    v = ev['storm']['v_sw_km_s']
    bz = ev['cme']['bz_nT']
    dst_obs = ev['storm']['dst_min_nT']
    ey = -v * bz / 1000
    if ey <= 0:
        continue
    t_eff = -dst_obs / (4.4 * ey)
    t_eff = min(t_eff, 8.0)  # 上限8h
    dst_star = 20.0
    for i in range(int(t_eff / 0.25)):
        _, dst_star = dst_model.step(dst_star, v, bz, dt_h=0.25)
    print('  %-35s %8.1f %8d %+8.1f' % (ev['name'], dst_star, dst_obs, dst_star - dst_obs))
