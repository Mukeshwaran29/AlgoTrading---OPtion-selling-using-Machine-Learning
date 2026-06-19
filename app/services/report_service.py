"""Report generation service for client-facing reports."""

from typing import Dict, Optional
from app.llm.summarizer import Summarizer
from app.backtest.report import generate_backtest_summary
from app.backtest.report import trades_to_dataframe, equity_to_dataframe
from app.config import settings


class ReportService:
    """Generates client-friendly reports and summaries."""

    def __init__(self):
        self.summarizer = Summarizer()

    def generate_backtest_report(self, results: Dict) -> str:
        """Generate a complete backtest report."""
        # Text summary
        text_summary = generate_backtest_summary(results)
        return text_summary

    def generate_client_report(self, results: Dict) -> str:
        """Generate a client-friendly report with LLM summary."""
        llm_summary = self.summarizer.summarize_backtest(results)
        text_summary = generate_backtest_summary(results)
        return f"{llm_summary}\n\n---\n\n{text_summary}"

    def save_report(self, content: str, filename: str = "latest_report.txt"):
        """Save report to file."""
        path = settings.reports_dir / filename
        with open(path, "w") as f:
            f.write(content)
        print(f"[Reports] Saved to {path}")
