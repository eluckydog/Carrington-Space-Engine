#!/usr/bin/env python3
"""Carrington Space Engine — AI Agent Entry Point.

This module provides the agent interface for OpenClaw and other AI platforms.
Called via:
    python agent.py --discover    # List available capabilities
    python agent.py --help        # Print this message
    python agent.py <query>       # Process a natural-language query

Or imported as a library:
    from agent import CarringtonAgent
    agent = CarringtonAgent()
    agent.answer("What was the Dst of the Carrington event?")
"""

import sys, os, json

SKILL_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SKILL_DIR)

class CarringtonAgent:
    """The Carrington Space Engine AI agent.
    
    Provides structured answers about:
    - The 1859 Carrington event and its dual-CME structure
    - Dst model physics and self-consistent saturation
    - 9 cross-calibrated historical geomagnetic storms
    - Bz waveform inversion methodology
    - Data sources and citations
    """
    
    def __init__(self):
        from carrington.event_params import EVENT_PARAMS
        self.events = EVENT_PARAMS
        
        # Agent's core facts (for quick lookup without model inference)
        self.facts = {
            "carrington_dst": -774,
            "carrington_dst_original": -1600,
            "carrington_bz_cme1": -50,
            "carrington_bz_cme2": -80,
            "carrington_v_cme1": 1300,
            "carrington_v_cme2": 2360,
            "carrington_dh_factor": 0.35,
            "carrington_saturation": 1200,
            "carrington_dst_model": "V2",
            "carrington_precursor_dst": -319,
            "carrington_main_dst": -774,
            "carrington_precursor_date": "1859-08-28/29",
            "carrington_main_date": "1859-09-01/02",
            "carrington_kew_dh": -352,
            "carrington_grw_dh": -231,
            "bgs_paper": "Beggan+ 2024, Space Weather, doi:10.1029/2024SW004123",
            "events_calibrated": 9,
            "model_rmse_v2": 190,
            "model_rmse_v1": 250,
            "key_refs": [
                "Beggan+ 2024 (BGS digitisation)",
                "Hayakawa+ 2019 (event review)",
                "Siscoe 2006 (Dst saturation)",
                "Cliver 2013 (1859 revisit)",
                "Viljanen+ 2004 (ΔH-Dst conversion)",
            ]
        }
    
    def discover(self):
        """Return list of all capabilities."""
        return [
            "carrington_summary",
            "event_detail",
            "model_explain",
            "saturation_explain",
            "cross_calibrate",
            "data_sources",
            "citations",
            "limitations",
            "run_inversion",
            "compare_events",
        ]
    
    def answer(self, query: str) -> str:
        """Process a natural language query (stub for integration).
        
        In production, this would be called by an LLM agent.
        The agent reads SKILL.md for persona and knowledge,
        then uses this module's imports and self.facts to
        generate an informed answer.
        """
        query_lower = query.lower()
        if "dst" in query_lower and "carrington" in query_lower:
            return (
                f"The Carrington event Dst is approximately **−774 nT**, "
                f"inverted from KEW ΔH = −352 nT (off-scale peak −315 nT) "
                f"using a validated mid-latitude conversion factor of 0.35. "
                f"This is significantly lower than Siscoe's (2006) −1600 nT "
                f"extrapolation, because self-consistent ring-current saturation "
                f"(half-value ≈ 1200 nT) caps injection at extreme Bz."
            )
        elif "saturation" in query_lower:
            return (
                f"The self-consistent saturation model (DstV2) modifies the "
                f"Burton equation with a quadratic saturation term:\n\n"
                f"  dDst/dt = a·E_y − Dst/τ − Dst²/(2·Dst_sat)\n\n"
                f"Where Dst_sat ≈ 1200 nT is the saturation half-value. "
                f"This prevents the unbounded injection implied by the "
                f"energy-integral method, capping Carrington Dst near −800 nT."
            )
        elif "factor" in query_lower or "significance" in query_lower:
            return (
                f"The ΔH/Dst conversion factor of 0.35 for mid-latitude "
                f"stations was cross-validated across the 1859 (KEW/GRW), "
                f"1989 Québec (0.34), and 2003 Halloween events. "
                f"This is consistent with Viljanen+ (2004) who found "
                f"mid-latitude station amplitude ≈ ⅓ of equatorial Dst."
            )
        else:
            return (
                f"I can answer questions about the Carrington event, "
                f"Dst model, cross-calibration, data sources, and "
                f"limitations. Try asking about Dst, saturation, "
                f"or the conversion factor."
            )
    
    def to_json(self) -> str:
        return json.dumps({
            "version": "1.0.0",
            "facts": self.facts,
            "capabilities": self.discover(),
            "events": {k: {"dst_observed": v.get("dst_observed"),
                           "dst_v2": v.get("dst_v2"),
                           "bz": v.get("bz"),
                           "v_sw": v.get("v_sw")}
                      for k, v in self.events.items()}
        }, indent=2, ensure_ascii=False)


def main():
    agent = CarringtonAgent()
    if len(sys.argv) < 2:
        print(agent.answer("help"))
        return
    cmd = sys.argv[1]
    if cmd == "--discover":
        print("\n".join(agent.discover()))
    elif cmd == "--json":
        print(agent.to_json())
    elif cmd == "--facts":
        for k, v in agent.facts.items():
            print(f"  {k}: {v}")
    else:
        print(agent.answer(cmd))

if __name__ == "__main__":
    main()
