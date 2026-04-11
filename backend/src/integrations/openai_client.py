"""OpenAI client configuration."""

from openai import OpenAI
from src.lib.config import settings
from src.lib.logging import get_logger

logger = get_logger(__name__)


def get_openai_client() -> OpenAI | None:
    """Get OpenAI client instance."""
    if not settings.openai_api_key:
        logger.warning("OpenAI API key not configured")
        return None

    return OpenAI(api_key=settings.openai_api_key)


class OpenAIClient:
    """OpenAI client wrapper."""

    def __init__(self):
        self._client: OpenAI | None = None
        self.model = settings.openai_model

    @property
    def client(self) -> OpenAI | None:
        if self._client is None:
            self._client = get_openai_client()
        return self._client

    async def analyze_logs(self, logs: str, prompt_template: str | None = None) -> str | None:
        """Analyze execution logs using OpenAI."""
        if not self.client:
            return None

        try:
            system_prompt = prompt_template or (
                "你是 Spark 任务分析专家，请分析以下日志并提供诊断建议。"
                "输出格式：Markdown，包含：1. 执行诊断 2. 潜在问题 3. 优化建议"
            )

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": logs},
                ],
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI analysis failed: {e}")
            return None

    async def analyze_trend(self, summary: str) -> str | None:
        """Analyze execution trend using OpenAI."""
        if not self.client:
            return None

        try:
            system_prompt = (
                "你是 Spark 任务趋势分析专家，请分析历史执行趋势并提供优化建议。"
                "输出格式：Markdown，包含：1. 成功率分析 2. 性能趋势 3. 常见问题总结"
            )

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": summary},
                ],
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI trend analysis failed: {e}")
            return None