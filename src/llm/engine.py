"""LLM recommendation + chat engine.

Uses the OpenAI API when ``OPENAI_API_KEY`` is configured and the ``openai``
package is installed; otherwise transparently falls back to a deterministic,
template-based generator built from the rule recommender and analytics. This
keeps the AI Insights panel and chat assistant fully functional offline.
"""

from __future__ import annotations

from src.config import settings
from src.logger import get_logger
from src.service import CampaignAnalysis

logger = get_logger(__name__)

_SYSTEM_PROMPT = (
    "You are an expert media-buying strategist. Given a campaign brief, its "
    "predicted performance, score, and SHAP feature impacts, give concise, "
    "actionable advice for the media buyer. Be specific and prioritise impact."
)


class LLMEngine:
    """Generate narrative insights and answer chat questions about campaigns."""

    def __init__(self) -> None:
        self._client = self._init_client()

    @property
    def is_live(self) -> bool:
        """Whether a real LLM backend is active (vs. the offline fallback)."""
        return self._client is not None

    def _init_client(self):
        if not (settings.llm_enabled and settings.openai_api_key):
            logger.info("LLM disabled or no API key — using template fallback.")
            return None
        try:
            from openai import OpenAI

            return OpenAI(api_key=settings.openai_api_key)
        except Exception as exc:  # noqa: BLE001
            logger.warning("OpenAI client unavailable (%s) — using fallback.", exc)
            return None

    # ------------------------------------------------------------------
    # Insights
    # ------------------------------------------------------------------
    def generate_insights(
        self,
        campaign: dict,
        analysis: CampaignAnalysis,
        explanation: dict | None = None,
    ) -> str:
        """Produce a narrative AI insights paragraph for a campaign."""
        context = self._build_context(campaign, analysis, explanation)
        if self._client is None:
            return self._fallback_insights(campaign, analysis, explanation)
        try:
            return self._chat_completion(
                [
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": f"Analyse this campaign:\n{context}"},
                ]
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("LLM insight call failed (%s) — using fallback.", exc)
            return self._fallback_insights(campaign, analysis, explanation)

    # ------------------------------------------------------------------
    # Chat
    # ------------------------------------------------------------------
    def chat(self, question: str, context: str = "", history: list[dict] | None = None) -> str:
        """Answer a free-form question, optionally with campaign context."""
        if self._client is None:
            return self._fallback_chat(question, context)
        messages = [{"role": "system", "content": _SYSTEM_PROMPT}]
        messages.extend(history or [])
        user = question if not context else f"Context:\n{context}\n\nQuestion: {question}"
        messages.append({"role": "user", "content": user})
        try:
            return self._chat_completion(messages)
        except Exception as exc:  # noqa: BLE001
            logger.warning("LLM chat call failed (%s) — using fallback.", exc)
            return self._fallback_chat(question, context)

    # ------------------------------------------------------------------
    # OpenAI call
    # ------------------------------------------------------------------
    def _chat_completion(self, messages: list[dict]) -> str:
        resp = self._client.chat.completions.create(
            model=settings.openai_model,
            messages=messages,
            temperature=0.4,
            max_tokens=400,
        )
        return resp.choices[0].message.content.strip()

    # ------------------------------------------------------------------
    # Offline fallbacks
    # ------------------------------------------------------------------
    @staticmethod
    def _build_context(campaign, analysis, explanation) -> str:
        pred = analysis.prediction
        lines = [
            f"Brief: {campaign}",
            f"Predicted CTR: {pred.ctr:.2%}, CPC: ${pred.cpc:.2f}, "
            f"Conversions: {pred.conversions}, Engagement: {pred.engagement.total}",
            f"Score: {analysis.score.score}/100 ({analysis.score.rating.value})",
        ]
        if explanation and explanation.get("top_features"):
            tops = ", ".join(
                f"{t['feature']} ({t['impact']:+.3f})"
                for t in explanation["top_features"][:5]
            )
            lines.append(f"Top drivers: {tops}")
        return "\n".join(lines)

    def _fallback_insights(self, campaign, analysis, explanation) -> str:
        pred = analysis.prediction
        score = analysis.score
        parts = [
            f"This campaign scores **{score.score}/100 ({score.rating.value})**. "
            f"It is predicted to achieve a {pred.ctr:.2%} CTR at ${pred.cpc:.2f} CPC, "
            f"driving roughly {pred.conversions} conversions and "
            f"{pred.engagement.total:,} total engagements."
        ]
        if explanation and explanation.get("top_features"):
            top = explanation["top_features"][0]["feature"]
            parts.append(
                f"The strongest performance driver is **{top}**; adjusting it is "
                "likely to move results the most."
            )
        # Surface the highest-priority recommendation.
        if analysis.recommendations:
            rec = analysis.recommendations[0]
            parts.append(f"Top priority: **{rec.title}** — {rec.detail}")
        parts.append(
            "_(Generated by the built-in template engine. Set OPENAI_API_KEY to "
            "enable richer GPT-powered insights.)_"
        )
        return " ".join(parts)

    def _fallback_chat(self, question: str, context: str) -> str:
        q = question.lower()
        # Check specific topics before the generic "improve/optimise" catch-all.
        if "cpc" in q or "cost" in q:
            tip = ("Lower CPC by improving ad relevance, testing cheaper "
                   "placements, and broadening bidding strategy.")
        elif "ctr" in q or "click" in q:
            tip = ("Lift CTR with stronger hooks in the first 3 seconds, video "
                   "creative, and sharper audience segmentation.")
        elif "improve" in q or "better" in q or "optimi" in q:
            tip = ("Focus on the highest-severity recommendation first, refresh "
                   "creative toward video, tighten audience targeting, and shift "
                   "delivery to peak hours (12-14h, 19-21h).")
        else:
            tip = ("Ask about CTR, CPC, conversions, budget, audience, or how to "
                   "improve a specific campaign and I'll give targeted guidance.")
        prefix = f"Based on the campaign context:\n{context}\n\n" if context else ""
        return (
            f"{prefix}{tip}\n\n_(Offline assistant. Set OPENAI_API_KEY for full "
            "conversational AI.)_"
        )
