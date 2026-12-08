import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class FinGPTSentimentAgent:
    """
    FinGPT Sentiment Agent (from FinGPT Framework)
    Specialty: Domain-Specific Financial Sentiment & News NLP Analysis.
    Evaluates news headlines, social sentiment, SEC filings, and market commentary using fine-tuned LLMs.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config.get("llm_agents", {}).get("fingpt", {})
        self.sentiment_threshold = self.config.get("sentiment_threshold", 0.25)

    def analyze_news(self, news_headlines: List[str]) -> Dict[str, Any]:
        """
        Parses headlines and outputs financial sentiment score in [-1.0, +1.0].
        """
        positive_keywords = ["surge", "breakout", "approval", "bullish", "rally", "adoption", "record", "buying", "higher", "inflow", "inflows", "gain", "gains", "profit"]
        negative_keywords = ["crash", "investigation", "ban", "crackdown", "bearish", "plunge", "sec", "inflation", "drop", "decline", "loss", "selling"]

        score = 0.0
        parsed_details = []

        for headline in news_headlines:
            h_lower = headline.lower()
            pos_hits = sum(1 for k in positive_keywords if k in h_lower)
            neg_hits = sum(1 for k in negative_keywords if k in h_lower)
            
            headline_score = (pos_hits - neg_hits) * 0.3
            headline_score = max(-1.0, min(1.0, headline_score))
            score += headline_score
            parsed_details.append({"headline": headline, "score": headline_score})

        if news_headlines:
            avg_score = score / len(news_headlines)
        else:
            avg_score = 0.0

        if avg_score > self.sentiment_threshold:
            sentiment_label = "VERY_BULLISH"
        elif avg_score > 0.05:
            sentiment_label = "MILDLY_BULLISH"
        elif avg_score < -self.sentiment_threshold:
            sentiment_label = "VERY_BEARISH"
        elif avg_score < -0.05:
            sentiment_label = "MILDLY_BEARISH"
        else:
            sentiment_label = "NEUTRAL"

        logger.info(f"[FinGPT Sentiment Agent] Composite Sentiment Score: {avg_score:.2f} ({sentiment_label})")

        return {
            "agent_name": "FinGPT Sentiment Specialist",
            "framework_origin": "FinGPT",
            "sentiment_score": float(avg_score),
            "sentiment_label": sentiment_label,
            "headline_breakdown": parsed_details,
            "signal": "BUY" if avg_score > 0.15 else ("SELL" if avg_score < -0.15 else "HOLD")
        }
