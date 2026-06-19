"""Signal generation service - orchestrates feature computation and ML inference."""

from typing import Optional, Dict, List
from app.data.storage import DataStore
from app.features.feature_pipeline import build_feature_row
from app.features.volume_profile import compute_volume_profile
from app.features.gamma_features import compute_gamma_features
from app.features.cvd_features import compute_cvd_features
from app.features.market_features import compute_all_market_features
from app.models.predict import Predictor
from app.strategy.rules import generate_signals, select_strategy_for_regime
from app.core.enums import MarketRegime


class SignalService:
    """Generates trading signals from live market data."""

    def __init__(self):
        self.predictor = Predictor()
        self.store = DataStore()

    def generate_signals(
        self, chain_df, spot_df, spot_price: float
    ) -> List[Dict]:
        """Generate trade signals from current market data."""
        # Market features
        market_feats = compute_all_market_features(spot_df)
        latest_market = market_feats.iloc[-1].to_dict() if len(market_feats) > 0 else {}

        # Volume profile
        vp_result = compute_volume_profile(spot_df)

        # Detect regime
        regime_str = latest_market.get("regime", "RANGE_BOUND")
        try:
            regime = MarketRegime(regime_str)
        except ValueError:
            regime = MarketRegime.RANGE_BOUND

        # Get model predictions for each option
        probabilities = {}
        for _, row in chain_df.iterrows():
            feats = build_feature_row(
                spot=row.get("underlying", spot_price),
                strike=row["strike"],
                option_type=row["option_type"],
                dte=row.get("dte", 7),
                iv=row.get("iv", 0.15),
                delta=row.get("delta", 0),
                gamma=row.get("gamma", 0),
                theta=row.get("theta", 0),
                vega=row.get("vega", 0),
                oi=row.get("open_interest", 0),
                oi_change=row.get("oi_change", 0),
                volume=row.get("volume", 0),
                bid=row.get("bid", 0),
                ask=row.get("ask", 0),
                vp_result=vp_result,
                gamma_features={},
                cvd_features={},
                market_features=latest_market,
            )
            prob = self.predictor.predict(feats)
            probabilities[(row["strike"], row["option_type"])] = prob

        # Generate signals
        signals = generate_signals(
            chain_df=chain_df,
            spot_df=spot_df,
            spot_price=spot_price,
            regime=regime,
            model_probabilities=probabilities,
        )

        return signals.to_dict("records") if len(signals) > 0 else []
