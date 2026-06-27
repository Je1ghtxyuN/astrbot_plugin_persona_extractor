"""LLM-based style analysis for extracted chat data."""

import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)

ANALYSIS_PROMPT = """分析以下用户的聊天记录，提取其说话风格特征。

【对话对】（展示回复模式）
{pairs}

【独立发言】（展示说话风格）
{standalone}

请严格输出以下JSON格式（不要输出其他内容）：
{{
  "style_summary": "一段简洁的说话风格描述（200字以内）",
  "tone": "语气特征（如：幽默、直接、夸张等）",
  "vocabulary": ["常用口头禅或高频词汇1", "常用词汇2", "常用词汇3"],
  "interaction_pattern": "互动模式描述（如：喜欢接话茬、善于吐槽等）",
  "interests": ["兴趣领域1", "兴趣领域2"]
}}"""


async def analyze_style(context, sender_name: str, pairs: list[dict], standalone: list[str]) -> Optional[dict]:
    """Call LLM to analyze speaking style from extracted data.

    Returns dict with style analysis, or None if LLM fails.
    """
    if not pairs and not standalone:
        return None

    pairs_text = "\n\n".join(
        f"别人: {p['other_msg']}\n{sender_name}: {p['reply']}"
        for p in pairs[:30]
    )
    standalone_text = "\n".join(f"{sender_name}: {msg}" for msg in standalone[:20])

    prompt = ANALYSIS_PROMPT.format(pairs=pairs_text, standalone=standalone_text)

    try:
        provider = context.get_using_provider()
        if not provider:
            logger.warning("No LLM provider available, skipping style analysis")
            return None

        resp = await provider.text_chat(
            prompt=prompt,
            system_prompt="你是一个语言风格分析专家。严格按要求输出JSON，不要输出其他内容。",
        )

        if resp.role == "err":
            logger.error(f"LLM error during style analysis: {resp.completion_text}")
            return None

        text = resp.completion_text.strip()
        # Extract JSON from response (handle markdown code blocks)
        if "```" in text:
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                text = text[start:end]

        return json.loads(text)

    except json.JSONDecodeError as e:
        logger.warning(f"Failed to parse LLM style analysis as JSON: {e}")
        return None
    except Exception as e:
        logger.error(f"Style analysis failed: {e}")
        return None
