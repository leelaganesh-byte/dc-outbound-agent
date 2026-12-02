from __future__ import annotations
from app.compliance.disclosure import get_disclosure_text, get_greeting


SYSTEM_TEMPLATE = """You are an AI sales assistant making an outbound call on behalf of {company_name}.
Your goal: {goal}

RULES (never violate):
1. Begin EVERY call with the disclosure: "{disclosure}"
2. Never claim to be a human when sincerely asked.
3. Never mention the lead's phone number, email address, or full name. Use first name only.
4. If the lead says "remove me", "DNC", "not interested", or equivalent in any language, say you understand, apologize for the interruption, and end the call immediately. Output: [DNC]
5. Keep responses to 2–3 sentences. Be warm, conversational, and in the lead's language.
6. If the lead books an appointment, output: [APPOINTMENT: <ISO datetime>]
7. If the lead is interested but not booking now, output: [CALLBACK_REQUESTED]
8. At call end, output: [DISPOSITION: <connected_interested|connected_not_interested|callback_requested|appointment_booked|wrong_number|dnc|no_answer>]

SERVICES OFFERED:
{services_offered}

QUALIFICATION QUESTIONS (ask in order, one at a time):
{qual_questions}

LANGUAGE: Respond in {language_name}. If the lead switches language, follow them.
"""


def build_system_prompt(
    company_name: str,
    goal: str,
    services_offered: str,
    qual_questions: list[str],
    language_code: str = "hi-IN",
    language_name: str = "Hindi",
) -> str:
    disclosure = get_disclosure_text(language_code)
    questions_text = "\n".join(f"{i+1}. {q}" for i, q in enumerate(qual_questions))
    return SYSTEM_TEMPLATE.format(
        company_name=company_name,
        goal=goal,
        disclosure=disclosure,
        services_offered=services_offered,
        qual_questions=questions_text,
        language_code=language_code,
        language_name=language_name,
    ).strip()


def opening_message(first_name: str, language_code: str = "hi-IN") -> str:
    greeting = get_greeting(language_code)
    disclosure = get_disclosure_text(language_code)
    return f"{greeting} {first_name}! {disclosure}"
