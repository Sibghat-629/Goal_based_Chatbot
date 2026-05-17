"""
NexusAI Token & Cost Service
"""
import tiktoken
from app.core.config import get_settings

settings = get_settings()

class TokenService:
    @staticmethod
    def count_tokens(text: str, model: str = "gpt-3.5-turbo") -> int:
        """
        Estimate token count. Using cl100k_base as a proxy for modern models.
        """
        try:
            encoding = tiktoken.get_encoding("cl100k_base")
            return len(encoding.encode(text))
        except Exception:
            # Fallback to rough estimation
            return len(text) // 4

    @staticmethod
    def calculate_cost(input_tokens: int, output_tokens: int) -> float:
        input_cost = (input_tokens / 1_000_000) * settings.INPUT_COST_1M
        output_cost = (output_tokens / 1_000_000) * settings.OUTPUT_COST_1M
        return input_cost + output_cost
