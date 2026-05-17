# -*- coding: utf-8 -*-
"""
地球环境插拔引擎 (Pluggable Earth Environment Engine)

架构: 所有地球环境模块遵循统一接口, 可通过配置开/关。

接口规范:
  每个组件继承 EarthComponent 基类并实现:
    - name: str (唯一标识)
    - requires: list[str] (依赖的组件名)
    - init(config): 初始化 (带配置dict)
    - compute(context): 核心计算 (输入/输出均为context dict)
    
使用方式:
  engine = EarthEngine()
  engine.register(DipoleTiltComponent())
  engine.register(PressureCorrectionComponent())
  engine.register(AtmosphereComponent())
  engine.set_config({"dipole_tilt": {"enabled": True}})
  
  result = engine.run_all({"dst": -400, "v_sw": 1000, "bz": -50})
  
  在轨道计算器中:
    如果剥离地球 → engine.set_config("...", enabled=False)
"""

import math
from datetime import datetime


class EarthComponent:
    """地球环境组件基类"""
    name = "base"
    # 依赖列表: 子类通过覆盖requires声明对其他组件的依赖
    # 被_resolve_order中的getattr(comp, 'requires', [])读取
    requires = []
    
    def init(self, config):
        self.config = config.get(self.name, {})
        self.enabled = self.config.get("enabled", True)
        
    def compute(self, context):
        """核心计算, 返回更新后的context"""
        raise NotImplementedError


class EarthEngine:
    """插拔引擎 - 管理所有地球环境组件"""
    
    def __init__(self, auto_order=True):
        self.components = {}
        self.config = {}
        self.enabled_components = set()
        self.context = {}
        
    def register(self, component):
        """注册一个组件"""
        name = component.name
        self.components[name] = component
        
    def set_config(self, config_dict):
        """设置全局配置和组件使能状态
        
        格式:
          {
            "dipole_tilt": {"enabled": True, "b_param": 15.8},
            "pressure_correction": {"enabled": False},
            ...
          }
        """
        self.config = config_dict
        for name, comp in self.components.items():
            comp.init(config_dict)
            if comp.enabled:
                self.enabled_components.add(name)
            else:
                self.enabled_components.discard(name)
    
    def enable(self, name):
        """启用组件"""
        if name in self.components:
            self.components[name].enabled = True
            self.enabled_components.add(name)
            
    def disable(self, name):
        """禁用组件"""
        if name in self.components:
            self.components[name].enabled = False
            self.enabled_components.discard(name)
    
    def disable_all_except(self, *names):
        """只保留指定组件"""
        for name in self.components:
            if name not in names:
                self.disable(name)
            else:
                self.enable(name)
    
    def run(self, context):
        """以正确的依赖顺序运行所有启用的组件
        
        返回: 更新后的context
        """
        self.context = dict(context)
        self._ensure_event_time()
        
        # 拓扑排序
        order = self._resolve_order()
        
        for name in order:
            if name not in self.enabled_components:
                continue
            comp = self.components[name]
            try:
                self.context = comp.compute(self.context)
            except Exception as e:
                self.context[f"_error_{name}"] = str(e)
                
        return self.context
    
    def _ensure_event_time(self):
        """确保context中有事件时间信息"""
        if "doy" not in self.context and "event_time" in self.context:
            dt = self.context["event_time"]
            self.context["doy"] = dt.timetuple().tm_yday
            self.context["ut_hour"] = dt.hour + dt.minute/60.0
            
    def _resolve_order(self):
        """拓扑排序 (依赖解析)"""
        available = set(self.components.keys())
        ordered = []
        visited = set()
        
        def visit(name, path):
            if name in visited:
                return
            if name in path:
                raise ValueError(f"Circular dependency: {path + [name]}")
            if name not in available:
                return
            comp = self.components[name]
            # 通过getattr读取requires (子类可覆盖)
            _deps = getattr(comp, 'requires', [])
            for req in _deps:
                if req in available:
                    visit(req, path + [name])
            visited.add(name)
            ordered.append(name)
        
        for name in self.components:
            visit(name, [])
            
        return ordered
    
    def summary(self):
        """打印所有组件状态"""
        lines = ["EarthEngine Components:"]
        for name, comp in sorted(self.components.items()):
            status = "●" if comp.enabled else "○"
            deps = f" → {comp.requires}" if comp.requires else ""
            lines.append(f"  {status} {name}{deps}")
        return "\n".join(lines)
    
    def list_available_upgrades(self):
        """列出所有可用的额外升级方案 (高收益)"""
        upgrades = [
            {
                "name": "Tsyganenko场模型",
                "desc": "磁层磁场外源模型(环电流+尾电流+磁层顶电流)",
                "compute": "~5秒/事件",
                "code": "~200行",
                "gain": "磁力线追踪精度↑↑, 内磁层粒子漂移路径计算",
            },
            {
                "name": "多CME相互作用",
                "desc": "多个连续CME在日球层中的追赶与合并",
                "compute": "~2秒/双CME",
                "code": "~150行",
                "gain": "多CME事件到达时间和Dst精度↑↑ (1989/2024年)",
            },
            {
                "name": "极光电集流(EEJ/AE)",
                "desc": "基于Dst和偶极倾角估算极光电集流强度",
                "compute": "~0.1毫秒",
                "code": "~60行",
                "gain": "地磁感应电流(GIC)估算, 电网风险",
            },
            {
                "name": "电离层总电子含量(TEC)",
                "desc": "磁暴期间电离层TEC扰动估算",
                "compute": "~0.5秒",
                "code": "~80行",
                "gain": "GPS信号延迟估算, 通信影响评估",
            },
            {
                "name": "辐射带径向扩散",
                "desc": "磁暴期间外辐射带电子通量演化(简化版)",
                "compute": "~3秒/事件",
                "code": "~120行",
                "gain": "航天器内带电风险, 高能粒子环境",
            },
            {
                "name": "太阳风动压统计模型",
                "desc": "从CME参数统计估算密度和动压分布",
                "compute": "~0.1毫秒",
                "code": "~40行",
                "gain": "历史事件动压估算(无观测数据时)",
            },
        ]
        return upgrades
