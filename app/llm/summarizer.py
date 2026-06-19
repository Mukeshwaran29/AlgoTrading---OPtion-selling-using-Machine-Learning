"""High-level summarization orchestration over the LLM layer."""

import json
from typing import Dict, Optional
from app.llm.deepseek_client import DeepSeekClient
from app.llm.prompts import *


class Summarizer:
    """Orchestrates LLM-based summaries and reports."""

    def __init__(self):
        self.llm = DeepSeekClient()

    def summarize_backtest(self, results: Dict) -> str:
        """Get LLM summary of backtest results."""
        return self.llm.summarize_backtest(results)

    def explain_trade(self, trade: Dict) -> str:
        """Get LLM explanation for a trade."""
        return self.llm.explain_trade(trade)

    def daily_report(self, snapshot: Dict) -> str:
        """Get daily portfolio report."""
        return self.llm.daily_report(snapshot)

    def generate_report_file(self, results: Dict, output_path: str):
        """Generate and save a client report."""
        summary = self.summarize_backtest(results)
        with open(output_path, "w") as f:
            f.write("# Client Report\n\n")
            f.write(summary)
            f.write("\n\n")
            f.write("## Key Metrics\n\n")
            for k, v in results.items():
                if isinstance(v, (int, float)):
                    f.write(f"- {k}: {v}\n")
        print(f"[Summarizer] Report saved to {output_path}")
