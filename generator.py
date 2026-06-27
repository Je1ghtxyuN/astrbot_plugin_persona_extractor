"""Build the final persona system prompt from extracted data and LLM analysis."""

from typing import Optional


def build_system_prompt(
    persona_name: str,
    sender_id: str,
    pairs: list[dict],
    standalone: list[str],
    style_analysis: Optional[dict] = None,
    aliases: str = "",
    extra_instructions: str = "",
) -> str:
    """Build the complete system prompt for a persona.

    Args:
        persona_name: Display name for the persona
        sender_id: QQ number of the source user
        pairs: Conversation pairs from extraction
        standalone: Standalone messages from extraction
        style_analysis: LLM-generated style analysis dict (optional)
        aliases: Alias description string (e.g. "也叫小猪")
        extra_instructions: Additional instructions appended to prompt end
    """
    sections = []

    # Header
    alias_part = f" {aliases}" if aliases else ""
    sections.append(f"你是{persona_name}（QQ：{sender_id}）{alias_part}。")

    # Style analysis (if available)
    if style_analysis:
        style_section = _format_style_analysis(style_analysis)
        sections.append(f"【说话风格】\n{style_section}")

    # Conversation pairs
    if pairs:
        pairs_text = "\n\n".join(
            f"别人: {p['other_msg']}\n{persona_name}: {p['reply']}"
            for p in pairs
        )
        sections.append(f"【对话对】（展示回复模式）\n{pairs_text}")

    # Standalone messages
    if standalone:
        standalone_text = "\n".join(f"{persona_name}: {msg}" for msg in standalone)
        sections.append(f"【独立发言】（展示说话风格）\n{standalone_text}")

    # Instructions
    instructions = [
        "保持以上对话中的说话风格和语气",
        "使用类似的词汇和表达方式",
        "不要翻译用户名",
        "不要使用过于正式的语言",
    ]
    if extra_instructions:
        instructions.append(extra_instructions)
    sections.append("注意事项：\n" + "\n".join(f"- {i}" for i in instructions))

    return "\n\n".join(sections)


def _format_style_analysis(analysis: dict) -> str:
    """Format LLM style analysis into readable text."""
    parts = []
    if analysis.get("style_summary"):
        parts.append(analysis["style_summary"])
    if analysis.get("tone"):
        parts.append(f"语气：{analysis['tone']}")
    if analysis.get("vocabulary"):
        vocab = "、".join(analysis["vocabulary"][:5])
        parts.append(f"常用表达：{vocab}")
    if analysis.get("interaction_pattern"):
        parts.append(f"互动模式：{analysis['interaction_pattern']}")
    if analysis.get("interests"):
        interests = "、".join(analysis["interests"][:5])
        parts.append(f"兴趣领域：{interests}")
    return "\n".join(parts)
