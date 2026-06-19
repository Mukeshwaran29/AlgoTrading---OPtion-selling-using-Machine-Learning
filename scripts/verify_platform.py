"""Verify all imports and core functionality before running the platform."""
import sys
from pathlib import Path
# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))
import numpy as np

ok = True

def check(label, fn):
    global ok
    try:
        fn()
        print(f"  ✅ {label}")
    except Exception as e:
        print(f"  ❌ {label}: {e}")
        ok = False

print("\n=== Core Package Imports ===\n")
check("numpy", lambda: __import__("numpy"))
check("pandas", lambda: __import__("pandas"))
check("xgboost", lambda: __import__("xgboost"))
check("lightgbm", lambda: __import__("lightgbm"))
check("plotly", lambda: __import__("plotly"))
check("streamlit", lambda: __import__("streamlit"))
check("fastapi", lambda: __import__("fastapi"))
check("sqlalchemy", lambda: __import__("sqlalchemy"))
check("openai", lambda: __import__("openai"))
check("joblib", lambda: __import__("joblib"))

print("\n=== App Modules ===\n")
check("greeks", lambda: __import__("app.features.greeks"))
check("volume_profile", lambda: __import__("app.features.volume_profile"))
check("gamma_features", lambda: __import__("app.features.gamma_features"))
check("cvd_features", lambda: __import__("app.features.cvd_features"))
check("market_features", lambda: __import__("app.features.market_features"))
check("labels", lambda: __import__("app.features.labels"))
check("feature_pipeline", lambda: __import__("app.features.feature_pipeline"))
check("train", lambda: __import__("app.models.train"))
check("predict", lambda: __import__("app.models.predict"))
check("calibration", lambda: __import__("app.models.calibration"))
check("explain", lambda: __import__("app.models.explain"))
check("registry", lambda: __import__("app.models.registry"))
check("structures", lambda: __import__("app.strategy.structures"))
check("strike_selection", lambda: __import__("app.strategy.strike_selection"))
check("rules", lambda: __import__("app.strategy.rules"))
check("position_sizing", lambda: __import__("app.strategy.position_sizing"))
check("exits", lambda: __import__("app.strategy.exits"))
check("limits", lambda: __import__("app.risk.limits"))
check("margin", lambda: __import__("app.risk.margin"))
check("portfolio_risk", lambda: __import__("app.risk.portfolio_risk"))
check("kill_switch", lambda: __import__("app.risk.kill_switch"))
check("backtest.engine", lambda: __import__("app.backtest.engine"))
check("execution.kite_client", lambda: __import__("app.execution.kite_client"))
check("execution.paper_broker", lambda: __import__("app.execution.paper_broker"))
check("execution.order_manager", lambda: __import__("app.execution.order_manager"))
check("llm.deepseek_client", lambda: __import__("app.llm.deepseek_client"))
check("summarizer", lambda: __import__("app.llm.summarizer"))
check("metrics", lambda: __import__("app.core.metrics"))
check("services.signal_service", lambda: __import__("app.services.signal_service"))
check("services.retrain_service", lambda: __import__("app.services.retrain_service"))

print("\n=== Functional Verification ===\n")
from app.features.greeks import black_scholes_greeks
g = black_scholes_greeks(spot=24500, strike=25000, dte=7, iv=0.12, option_type="CE")
print(f"  Greeks (NIFTY 25000CE, 7DTE, IV=12%):")
print(f"    Premium={g['premium']}, Delta={g['delta']:.3f}, Gamma={g['gamma']:.6f}")

from app.features.volume_profile import compute_volume_profile
import pandas as pd
vp = compute_volume_profile(pd.DataFrame({"close": [24000,24500,25000], "volume": [100,500,200]}))
print(f"  Volume Profile: POC={vp['poc']:.0f}, VAH={vp['vah']:.0f}, VAL={vp['val']:.0f}")

from app.models.train import _TimeSeriesSplit, _roc_auc_score
ts = _TimeSeriesSplit(3)
folds = len(list(ts.split(np.arange(100))))
print(f"  TimeSeriesSplit: {folds} folds")
auc = _roc_auc_score(np.array([1,1,0,0]), np.array([0.9,0.8,0.2,0.1]))
print(f"  ROC AUC (perfect): {auc:.4f}")

from app.strategy.structures import create_bull_put_spread
s = create_bull_put_spread(24500, 24200, 300, 150, 50, 75)
print(f"  Bull Put Spread: Credit={s.max_credit:.0f}, MaxLoss={s.max_loss:.0f}, RRR={s.reward_risk_ratio:.2f}")

from app.risk.kill_switch import KillSwitch
ks = KillSwitch()
ks.engage("Test")
print(f"  Kill Switch: engaged={ks.is_engaged}, blocked={not ks.check_before_trade()}")
ks.disengage()

print(f"\n{'='*50}")
if ok:
    print("🎉  ALL CHECKS PASSED - Platform is ready!")
else:
    print("⚠️  Some checks failed - review errors above.")
print(f"{'='*50}")
