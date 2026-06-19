"""DeepSeek API client for LLM-powered summaries and explanations."""

from openai import OpenAI
from typing import Optional, List, Dict
from app.config import settings


class DeepSeekClient:
    """Client for DeepSeek LLM API (OpenAI-compatible)."""

    def __init__(self):
        self.api_key = settings.deepseek_api_key
        self.base_url = settings.deepseek_base_url
        self.model = settings.deepseek_model
        self.client: Optional[OpenAI] = None

        if self.api_key:
            self.client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
            )
            print(f"[DeepSeek] Connected to {self.base_url}")
        else:
            print("[DeepSeek] No API key configured - running in stub mode")

    def chat(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Send a chat prompt to DeepSeek and get response.

        Args:
            prompt: User message content
            system_prompt: Optional system-level instruction

        Returns:
            Response text from DeepSeek
        """
        if self.client is None:
            return f"[DeepSeek Stub] Response to: {prompt[:100]}..."

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.3,
                max_tokens=2000,
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"[DeepSeek] API error: {e}")
            return f"Error generating response: {str(e)}"

    def summarize_backtest(self, results: Dict) -> str:
        """Generate a natural language summary of backtest results."""
        prompt = f"""
        Summarize the following trading strategy backtest results in plain English 
        for a non-technical client. Keep it concise and highlight key performance metrics.

        Strategy: {results.get('config', {}).get('strategy_type', 'N/A')}
        Total Return: {results.get('total_return', 0):.2%}
        CAGR: {results.get('cagr', 0):.2%}
        Sharpe Ratio: {results.get('sharpe_ratio', 0):.2f}
        Max Drawdown: {results.get('max_drawdown', 0):.2%}
        Win Rate: {results.get('win_rate', 0):.1%}
        Total Trades: {results.get('num_trades', 0)}
        Profit Factor: {results.get('profit_factor', 0):.2f}

        Write 3-4 sentences summarizing whether this strategy performed well and why.
        """
        return self.chat(prompt)

    def explain_trade(self, trade_data: Dict) -> str:
        """Generate a plain-English explanation for why a trade was taken."""
        prompt = f"""
        Explain the following trade in simple language for a client who is not a trader:

        Strategy: {trade_data.get('strategy_type', 'N/A')}
        Entry Premium: ₹{trade_data.get('entry_credit', 0):,.0f}
        Max Loss: ₹{trade_data.get('max_loss', 0):,.0f}
        Market Regime: {trade_data.get('regime', 'N/A')}
        Model Confidence: {trade_data.get('model_probability', 0):.0%}

        Write 2-3 sentences explaining what this trade does and why it was selected.
        """
        return self.chat(prompt)

    def daily_report(self, portfolio_snapshot: Dict) -> str:
        """Generate a daily client report."""
        prompt = f"""
        Write a brief daily update for a client about their option selling strategy portfolio.

        Current Capital: ₹{portfolio_snapshot.get('capital', 0):,.0f}
        Today's P&L: ₹{portfolio_snapshot.get('daily_pnl', 0):,.0f}
        Open Positions: {portfolio_snapshot.get('open_positions', 0)}
        Total Return: {portfolio_snapshot.get('total_return', 0):.2%}
        Current Drawdown: {portfolio_snapshot.get('drawdown', 0):.2%}

        Write 2-3 sentences summarizing today's activity and the current state of the portfolio.
        """
        return self.chat(prompt)
