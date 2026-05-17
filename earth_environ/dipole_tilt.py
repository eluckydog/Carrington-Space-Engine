# -*- coding: utf-8 -*-
"""
Russell-McPherron 偶极倾角修正模块

核心物理: 地球偶极轴与太阳风的耦合效率随季节和世界时变化。
GSM坐标系中, 偶极轴在Y-Z平面摆动, 导致IMF Bz的"有效耦合分量"变化。

理论:
  θ_eff = arctan(By/Bz) - ψ    (ψ = 偶极轴在GSM-Y方向投影)
  当By和Bz同号时耦合增强, 异号时减弱。
  
Russell-McPherron (1973) 发现:
  春季(3月)和秋季(9月)耦合效率最高, 夏冬最低。
  这种半年度变化可导致Dst振幅差异达2倍。

使用方式:
  tilt = DipoleTilt(doy=80, ut_hour=12)
  factor = tilt.coupling_factor(bz=-10, by=5)
"""

import math

# 偶极轴方向 (J2000, 地心偶极近似)
DIPOLE_TILT_DEG = 11.5  # 偶极轴相对于地球自转轴的倾角

# 北磁极位置 (地理坐标, 2025 IGRF)
# 用于极光椭圆中心定位 + 磁层顶晨昏不对称性
MAG_NORTH_LAT_DEG = 80.4   # 北磁纬度 (逐年缓慢漂移)
MAG_NORTH_LON_DEG = -72.6  # 西经72.6°

# 极盖边界偏移 (相对于北磁极的余纬角)
# 磁暴越强, 极光椭圆向赤道扩展越多
PC_BOUNDARY_OFFSET = {0: 10, 2: 13, 4: 17, 6: 22, 8: 28, 9: 35}

# GSM坐标系: Z轴指向北(地心偶极方向在Z-Y平面), Y轴垂直于太阳方向-偶极轴平面
# 偶极轴在GSM中的位置由:
#   - 一年中的第几天 (决定太阳经度)
#   - 世界时 (决定地球自转相位)
# 共同决定


class DipoleTilt:
    """偶极倾角与Russell-McPherron效率修正"""
    
    def __init__(self, doy=80, ut_hour=12, by_nT=5):
        """
        Args:
          doy: 一年中的第几天 (1-366)
          ut_hour: 世界时 (0-24)
          by_nT: IMF By分量参考值 (用于效率修正)
        """
        self.doy = doy
        self.ut_hour = ut_hour
        self.by_ref = by_nT
        
    @classmethod
    def from_datetime(cls, dt):
        """从datetime对象构造"""
        doy = dt.timetuple().tm_yday
        ut_hour = dt.hour + dt.minute/60.0 + dt.second/3600.0
        return cls(doy, ut_hour)
    
    def dipole_tilt_angle_gsm(self):
        """GSM坐标系中偶极轴与Z轴的夹角 [度]
        
        季节变化: 春分/秋分时倾角最大 (~±11.5°)
        日内变化: UT驱动偶极轴绕GSM-X轴摆动
        """
        # 太阳黄经 (λ_sun)
        lambda_sun = (self.doy - 80) * 360.0 / 365.25  # 春分(0°)为基准
        
        # 偶极倾角分解为Y和Z分量
        # 在GSM中: tilt_y = 11.5° * sin(λ_sun)     (季节项)
        #           tilt_z = 11.5° * cos(λ_sun) * cos(UT角) (日内项)
        ut_angle = (self.ut_hour - 12) * 15.0  # UT 12h时偶极指向太阳
        lambda_rad = math.radians(lambda_sun)
        ut_rad = math.radians(ut_angle)
        
        tilt_deg = DIPOLE_TILT_DEG
        tilt_y = tilt_deg * math.sin(lambda_rad)
        tilt_z = tilt_deg * math.cos(lambda_rad) * math.cos(ut_rad)
        
        # 合成GSM倾角
        tilt_total = math.sqrt(tilt_y**2 + tilt_z**2) * (1 if tilt_z > 0 else -1)
        return tilt_total
    
    def coupling_efficiency(self, bz_nT, by_nT=None):
        """Russell-McPherron 耦合效率因子
        
        核心机制: GSM坐标系旋转使得偶极轴在Y-Z平面摆动
        当By和Bz的符号相同时, 有效Bz增大; 异号时减小
        
        Returns:
          eta: 耦合效率 (0.4-1.6, 1.0=平均)
        """
        if by_nT is None:
            by_nT = self.by_ref
            
        # 偶极轴GSM-Y投影 (确定By→Bz耦合效率)
        lambda_sun = (self.doy - 80) * 360.0 / 365.25
        lambda_rad = math.radians(lambda_sun)
        
        # 季节调制幅度
        seasonal_factor = abs(math.sin(lambda_rad))  # 春秋高(~1), 夏冬低(~0)
        
        # By-Bz 符号匹配影响
        sign_match = 1.0 if bz_nT * by_nT < 0 else -1.0  # Bz<0, By>0 => 增强
        # 注意: Bz<0(南向)驱动注入, By>0(东向)在偶极倾斜下转化为有效南向
        
        # 综合效率: 基准1.0 ± 调制幅度 * 符号因子 * 倾角因子
        tilt_factor = math.sin(math.radians(DIPOLE_TILT_DEG))
        modulation = seasonal_factor * sign_match * tilt_factor * 0.6
        
        eta = 1.0 + modulation
        return max(0.4, min(1.6, eta))
    
    def effective_bz(self, bz_nT, by_nT=None):
        """计算有效Bz [nT] (经偶极倾角修正后)"""
        eta = self.coupling_efficiency(bz_nT, by_nT)
        return bz_nT * eta
    
    def east_west_asymmetry(self, vz_km_s, bz_nT, by_nT, v_sw=400):
        """日侧-夜侧磁层顶不对称性修正
        
        当By较大时, 磁层顶在日侧晨昏方向不对称
        这会影响磁层顶电流的贡献
        北磁极经度(MAG_NORTH_LON_DEG)影响不对称方向
        
        Returns: 不对称修正因子 (1.0=对称)
        """
        if abs(by_nT) < 2:
            return 1.0
        tilt = self.dipole_tilt_angle_gsm()
        # 磁极经度调节不对称方向 (东西经偏移影响By→Bz耦合符号)
        _lon_factor = math.cos(math.radians(MAG_NORTH_LON_DEG + 72.6))
        return 1.0 + 0.05 * (by_nT / 10.0) * (tilt / 11.5) * (0.5 + 0.5 * _lon_factor)
    
    def auroral_oval_latitude(self, kp):
        """极光椭圆边界纬度 [度]
        
        根据磁暴强度估计极光活动最南端纬度
        基于北磁极位置(MAG_NORTH_LAT_DEG)减去余纬偏移
        """
        levels = sorted(PC_BOUNDARY_OFFSET.keys())
        for lvl in levels:
            if kp <= lvl:
                return MAG_NORTH_LAT_DEG - PC_BOUNDARY_OFFSET[lvl]
        return MAG_NORTH_LAT_DEG - PC_BOUNDARY_OFFSET[levels[-1]]
    
    def season_name(self):
        """返回季节名称"""
        if 70 <= self.doy <= 110:
            return "Spring (high coupling)"
        elif 250 <= self.doy <= 290:
            return "Autumn (high coupling)"
        elif 150 <= self.doy <= 200:
            return "Summer (low coupling)"
        elif 330 <= self.doy or self.doy <= 30:
            return "Winter (low coupling)"
        else:
            return "Transition"
