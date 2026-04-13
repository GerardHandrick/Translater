"""Prompt templates for translation operations."""


def build_system_prompt(
    source_language: str,
    target_language: str,
    glossary_terms: dict[str, str] | None = None,
    instructions: str = "",
) -> str:
    parts = [
        f"You are a professional translator specializing in {source_language} to {target_language} translation.",
        "Translate the text accurately, preserving meaning, tone, and register.",
        "Return ONLY the translated text with no explanations or commentary.",
    ]

    if glossary_terms:
        glossary_lines = [
            f"  {source} -> {target}"
            for source, target in glossary_terms.items()
        ]
        parts.append(
            "You MUST use these exact translations for the following terms:\n"
            + "\n".join(glossary_lines)
        )

    if instructions:
        parts.append(f"Additional instructions: {instructions}")

    return "\n\n".join(parts)


def build_back_translate_prompt(
    source_language: str,
    target_language: str,
) -> str:
    return (
        f"You are a professional translator specializing in {source_language} to {target_language} translation. "
        f"Translate the text accurately, preserving meaning, tone, and register. "
        f"Return ONLY the translated text with no explanations or commentary."
    )


def build_score_prompt() -> str:
    return """You are a translation quality evaluator. Given the original text and its translation, evaluate:

1. Fluency (0-10): How natural and grammatically correct is the translation?
2. Semantic Preservation (0-10): How well does the translation preserve the original meaning?

Respond in JSON format only:
{"fluency": <score>, "semantic_preservation": <score>}"""
