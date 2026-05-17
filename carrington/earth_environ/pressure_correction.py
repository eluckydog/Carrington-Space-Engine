# -*- coding: utf-8 -*-
"""
动压校正与磁层顶模型模块

物理:
  观测Dst = 环电流贡献(DCF) + 磁层顶电流贡献(DDCF) + 磁尾电流贡献(DT)
  
  磁层顶电流(DDCF)随太阳风动压变化:
    DDCF = b·√P_dyn - c    (b≈15.8, c≈20 nT)
    
  磁层顶位置(Shue et al. 1998):
    r_mp = r0 · (2 / (1 + cosθ))^α
  其中:
    r0 = (10.22 + 1.29 · tanh(0.184·(Bz+38.5))) · P_dyn^(-1/6.6)
    α  = (0.58 - 0.007·Bz) · (1 + 0.024·P_dyn)
    
  这是连接"太阳风冲压→磁层压缩→Dst增高→磁层顶内移"的完整链路。
  对GEO卫星(6.6 Re): 磁层顶<6.6 Re时卫星暴露在太阳风中。
"""

import math

class PressureCorrection:
    """动压校正与磁层顶模型"""
    
    def __init__(self, b_param=15.8, c_param=20.0):
        """
        Args:
          b_param: √P_dyn系数 (nT/nPa^0.5)
          c_param: 常数偏移 (nT)
        """
        self.b = b_param
        self.c = c_param
        
    def dcf_correction(self, p_dyn_nPa):
        """磁层顶电流贡献 DDCF = b·√P_dyn - c [nT]
        
        太阳风动压增大 → 磁层顶压缩 → 磁层顶电流增大
        """
        if p_dyn_nPa <= 0:
            return -self.c
        correction = self.b * math.sqrt(p_dyn_nPa) - self.c
        return correction
    
    def ring_current_separation(self, dst_obs, p_dyn_nPa):
        """从观测Dst分离环电流贡献
        
        Dst* = Dst_obs - DDCF
        返回纯环电流贡献 [nT]
        """
        dcf = self.dcf_correction(p_dyn_nPa)
        return dst_obs - dcf
    
    def magnetopause_standoff(self, bz_nT, p_dyn_nPa):
        """Shue et al. (1998) 磁层顶日下点距离 [Earth radii]
        
        Args:
          bz_nT: IMF Bz (nT, 南向负值)
          p_dyn_nPa: 太阳风动压 (nPa)
        
        Returns:
          r0: 日下点磁层顶距离 (Re)
          r_subsolar: 日下点 (简化)
        """
        # 磁层顶距离公式
        if bz_nT >= 0:
            r0 = (11.4 + 0.013 * bz_nT) * math.pow(p_dyn_nPa, -1/6.6)
        else:
            r0 = (11.4 + 0.013 * bz_nT) * math.pow(p_dyn_nPa, -1/6.6)
            # 南向Bz时近地侧磁层顶回缩
            r0 *= (1 - 0.01 * abs(bz_nT)) if abs(bz_nT) < 50 else 0.5
            
        # 尾侧张角参数
        alpha = (0.58 - 0.007 * bz_nT) * (1 + 0.024 * p_dyn_nPa)
        alpha = max(0.5, min(1.0, alpha))
        
        return {
            "r0_Re": max(3.5, r0),           # 日下点距离 (Re)
            "alpha": alpha,                   # 张角参数
            "geo_exposed": r0 < 6.6,          # GEO是否暴露在磁层外
            "geo_exposure_time": None,        # 将在时间序列中计算
        }
    
    def magnetosheath_compression(self, r0_Re):
        """磁鞘压缩比: 从弓形激波到磁层顶的压缩
        
        典型值: 弓形激波 ~15 Re → 磁层顶 ~10 Re
        """
        # 简化: 弓形激波 ≈ 1.3 × 磁层顶
        bow_shock = 1.3 * r0_Re
        return {"bow_shock_Re": bow_shock, "magnetopause_Re": r0_Re}
    
    def dynamic_pressure_from_cme(self, v_cme_km_s, density_cm3=5):
        """从CME速度估算动压 [nPa]
        
        P_dyn = n·m_p·v²
        典型密度: 背景~5 cm⁻³, 鞘区~20-50 cm⁻³
        """
        n_p = density_cm3 * 1e6  # 转换为 m⁻³
        m_p = 1.6726e-27         # 质子质量 (kg)
        v_ms = v_cme_km_s * 1000
        
        p_dyn = n_p * m_p * v_ms * v_ms  # Pa
        return p_dyn * 1e9  # 转换为 nPa
    
    def alfven_mach(self, v_sw_km_s, b_total_nT=5, n_cm3=5):
        """太阳风Alfvén马赫数
        
        M_A = v_sw / v_A
        v_A = B / √(μ₀·n·m_p)
        
        影响: M_A越高, 弓形激波越强, 磁层顶压缩越剧烈
        """
        mu0 = 4 * math.pi * 1e-7
        n = n_cm3 * 1e6
        m_p = 1.6726e-27
        v_a = b_total_nT * 1e-9 / math.sqrt(mu0 * n * m_p)
        return v_sw_km_s * 1000 / v_a if v_a > 0 else 0
    
    def solar_wind_imf_cone_angle(self, bx_nT, by_nT, bz_nT):
        """IMF锥角 (θ_xB) [度]
        
        影响: 0°(径向)时磁层顶日下点最远, 
              90°(横向)时最压缩
        """
        b_total = math.sqrt(bx_nT**2 + by_nT**2 + bz_nT**2)
        if b_total < 1e-10:
            return 0
        cone = math.degrees(math.acos(abs(bx_nT) / b_total))
        return cone
