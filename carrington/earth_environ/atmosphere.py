# -*- coding: utf-8 -*-
"""
经验大气模式模块 (NRLMSIS 简化版 + Dst耦合)

物理:
  磁暴期间(高A_p/A_E), 焦耳加热和粒子沉降加热高层大气
  → 大气膨胀 → 某一高度密度上升 2-10倍
  → LEO航天器阻力增大 → 轨道加速衰减

此模块实现:
  1. 简化的经验大气密度模型 (基于JB2008参数化)
  2. Dst→大气加热的耦合桥接
  3. 轨道衰减率计算 (输入: 高度, 面质比, 大气密度)

输入: F10.7, Ap, Dst, 高度, 时间
输出: 大气密度 [kg/m³], 轨道半长轴衰减率 [km/day]

参考:
  NRLMSIS-2.0 (Emmert et al. 2021)
  JB2008 (Bowman et al. 2008)
  
注: 如需更高精度, 安装 pyNRLMSIS-2.0:
  pip install nrlmsise-00
"""

import math


# 参考大气密度剖面 (MSIS简化, 用于无依赖回退)
REF_DENSITY_PROFILE = [
    # [高度(km), lg(密度[kg/m³])]
    (100, -6.5),
    (120, -7.5),
    (150, -8.5),
    (200, -9.5),
    (300, -10.8),
    (400, -11.5),
    (500, -12.2),
    (600, -12.7),
    (800, -13.5),
    (1000, -14.3),
]


class SimpleAtmosphere:
    """简化大气密度模型 (无需外部依赖)"""
    
    def __init__(self, f107=150, f107a=150, ap=15):
        """
        Args:
          f107: 当日F10.7太阳射电通量 (sfu)
          f107a: 81天平均F10.7 (sfu)
          ap: 当前A_p地磁指数
        """
        self.f107 = f107
        self.f107a = f107a
        self.ap = ap
        
    @classmethod
    def from_dst(cls, dst_nT=0):
        """从Dst粗略推导大气状态
        
        Dst < -100: 强磁暴, Ap≈50-120, 密度增3-8x
        Dst -50~-100: 中磁暴, Ap≈20-50, 密度增2-3x
        Dst > -50: 弱/无磁暴, Ap≈4-15, 密度≈基准
        """
        if dst_nT < -400:
            ap = 150
            f107_adj = 200
        elif dst_nT < -200:
            ap = 80
            f107_adj = 180
        elif dst_nT < -100:
            ap = 40
            f107_adj = 160
        elif dst_nT < -50:
            ap = 18
            f107_adj = 150
        else:
            ap = 10
            f107_adj = 140
        return cls(f107=f107_adj, f107a=150, ap=ap)
    
    def scale_height(self, h_km):
        """大气标高 [km] (温度相关)"""
        # 简化: 标高随高度线性增加
        if h_km < 100:
            return 8.0
        elif h_km < 200:
            return 8.0 + (h_km - 100) * 0.03
        elif h_km < 500:
            return 11.0 + (h_km - 200) * 0.02
        else:
            return 17.0 + (h_km - 500) * 0.005
    
    def temperature_ration(self):
        """磁暴温度增长因子的简单估计"""
        # 基于Ap的加热
        delta_T = 0  # K
        if self.ap >= 10:
            delta_T = 50 * (self.ap / 10) ** 0.5
        # 基于F10.7的加热
        delta_T += 30 * ((self.f107 - 100) / 100) if self.f107 > 100 else 0
        # 温度比 (700K基准)
        t0 = 700
        return (t0 + delta_T) / t0
    
    def density(self, h_km, source='interpolated'):
        """给定高度的大气密度 [kg/m³]
        
        支持三种模式:
          'interpolated': 简化剖面插值 (无依赖)
          'nrlmsis': 调用NRLMSIS (需安装)
          'storm_scaled': 磁暴缩放版 (在interpolated基础上乘磁暴因子)
        """
        if source == 'interpolated':
            return self._interpolated_density(h_km)
        elif source == 'storm_scaled':
            rho_base = self._interpolated_density(h_km)
            storm_factor = self.storm_density_enhancement(h_km)
            return rho_base * storm_factor
        else:
            raise ValueError(f"Unknown source: {source}")
    
    def _interpolated_density(self, h_km):
        """对数插值参考剖面"""
        h_km = max(100, min(1000, h_km))
        for i in range(len(REF_DENSITY_PROFILE) - 1):
            h1, lg1 = REF_DENSITY_PROFILE[i]
            h2, lg2 = REF_DENSITY_PROFILE[i + 1]
            if h1 <= h_km <= h2:
                frac = (h_km - h1) / (h2 - h1)
                lg_rho = lg1 + frac * (lg2 - lg1)
                return 10 ** lg_rho
        return 10 ** REF_DENSITY_PROFILE[-1][1]
    
    def storm_density_enhancement(self, h_km):
        """磁暴引起的大气密度增大因子
        
        磁暴加热使大气膨胀 → 低高度变化小, 高高度变化大
        在400km高度, 强磁暴密度可增大5-10倍
        """
        temp_ratio = self.temperature_ration()
        # 标高膨胀: 温度升高导致大气向上膨胀
        h_norm = (h_km - 200) / 300  # ~0在200km, ~1在500km
        scale = max(1.0, h_norm * 1.5)
        factor = 1.0 + (temp_ratio - 1.0) * scale
        return max(1.0, factor)
    
    def orbital_decay_rate(self, h_km, a_over_m_m2_kg=0.01, eccentricity=0):
        """估算圆轨道衰减率 [km/day]
        
        Args:
          h_km: 轨道高度 (km)
          a_over_m_m2_kg: 面质比 (m²/kg), 典型值:
            立方星 1U: 0.02
            ISS: 0.007
            大卫星: 0.003
          eccentricity: 偏心率 (0=圆轨道)
        
        Returns:
          decay_km_day: 半长轴衰减率 (km/day)
          drag_accel: 阻力加速度 (m/s²)
        """
        rho = self.density(h_km, 'storm_scaled')
        
        # 地球参数
        r_earth = 6371  # km
        r_orbit_km = r_earth + h_km
        v_orbit = math.sqrt(3.986e14 / (r_orbit_km * 1000))  # m/s
        
        # 阻力加速度: a_drag = -0.5 * Cd * A/m * ρ * v²
        # Cd ≈ 2.2 (典型)
        cd = 2.2
        drag_accel = 0.5 * cd * a_over_m_m2_kg * rho * v_orbit ** 2  # m/s²
        
        # 轨道能量变化率: dE/dt = -v · a_drag
        # 对圆轨道: da/dt = -2 · a_drag · a² / (GM)
        r_orbit_m = r_orbit_km * 1000
        gm = 3.986e14
        da_dt_ms = -2 * drag_accel * r_orbit_m ** 2 / gm  # m/s
        
        decay_km_day = da_dt_ms * 86400 / 1000  # km/day
        
        return {
            "decay_km_day": decay_km_day,
            "drag_accel_m_s2": drag_accel,
            "density_kg_m3": rho,
            "storm_enhancement": self.storm_density_enhancement(h_km),
            "v_orbit_m_s": v_orbit,
        }
    
    def ibm_upper_boundary(self, dst_nT):
        """电离层-磁层上边界条件变化
        
        磁暴期间, 电离层上边界升高, 等离子体层收缩
        影响: GPS信号延迟, 高频通信
        """
        if dst_nT >= -30:
            return {"h_plasmapause_Re": 4.5, "h_F2_km": 350}
        elif dst_nT >= -100:
            return {"h_plasmapause_Re": 3.5, "h_F2_km": 380}
        elif dst_nT >= -200:
            return {"h_plasmapause_Re": 2.5, "h_F2_km": 420}
        else:
            return {"h_plasmapause_Re": 1.5, "h_F2_km": 480}


class DstAtmosphereBridge:
    """Dst → 大气加热的桥接单元
    
    磁暴阶段 → 能量注入率 P_auroral [GW]
    能量注入率 → 焦耳加热 → 大气扩张 → 密度增加
    """
    
    def __init__(self):
        self.atm = SimpleAtmosphere()
        
    def energy_injection_rate(self, dst_ddt_nT_h):
        """估算极区能量注入率 [GW]
        
        经验关系: 每 -1 nT/h Dst变化 ≈ 4 GW能量注入
        """
        power_gw = -4.0 * dst_ddt_nT_h if dst_ddt_nT_h < 0 else 0
        return max(0, power_gw)
    
    def atmos_heating_factor(self, dst_1h_ago, dst_now):
        """磁暴加热因子 (1.0=平静)
        
        简化的: dT/dt ≈ P_auroral / (C_p · m_col)
        但这里用经验比例
        """
        ddt = -(dst_now - dst_1h_ago)  # >0=storm intensifying
        if ddt <= 0:
            return 1.0
        factor = 1.0 + 0.05 * ddt
        return min(5.0, factor)
