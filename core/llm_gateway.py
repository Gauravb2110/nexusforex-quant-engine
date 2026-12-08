import os
import json
import logging
import urllib.request
import urllib.parse
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

class LLMDeploymentGateway:
    """
    Open-Source LLM Deployment & API Gateway (NexusForex)
    Provides a unified OpenAI-compatible interface for executing Open-Source LLMs across:
    1. Local GPU Execution (Ollama / vLLM / TGI via http://localhost:11434 or http://localhost:8000)
    2. Hosted Cloud API Gateways (Together AI, Groq, Hugging Face Inference, OpenRouter)
    3. Standalone Simulation Mode (Zero-dependency fallback)
    """

    def __init__(self, config: Dict[str, Any]):
        llm_config = config.get("llm_gateway", {})
        self.provider = llm_config.get("provider", "simulation").lower() # ollama, vllm, together, groq, huggingface, simulation
        self.model_name = llm_config.get("model", "llama3.3-70b-instruct")
        self.base_url = llm_config.get("base_url", os.getenv("OPENAI_BASE_URL", "http://localhost:11434/v1"))
        self.api_key = llm_config.get("api_key", os.getenv("TOGETHER_API_KEY", os.getenv("GROQ_API_KEY", "EMPTY")))

    def generate_completion(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        """
        Executes standard OpenAI-compatible ChatCompletion request to local or cloud provider.
        """
        if self.provider == "simulation":
            return self._simulation_response(user_prompt)

        url = f"{self.base_url.rstrip('/')}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": temperature,
            "max_tokens": 1024
        }

        try:
            req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers)
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.status == 200:
                    resp_json = json.loads(response.read().decode("utf-8"))
                    return resp_json["choices"][0]["message"]["content"]
        except Exception as e:
            logger.warning(f"[LLM Gateway] API Provider '{self.provider}' request failed ({e}). Falling back to simulation response.")

        return self._simulation_response(user_prompt)

    def _simulation_response(self, user_prompt: str) -> str:
        """
        Fallback response generator for simulation mode.
        """
        prompt_lower = user_prompt.lower()
        if "bull" in prompt_lower:
            return "Bullish argument: Momentum indicators and macro liquidity favor upside continuation."
        elif "bear" in prompt_lower:
            return "Bearish argument: Overhead resistance and volatility warnings counsel caution."
        else:
            return "Consensus: Neutral holding posture recommended based on mixed signal alignment."
