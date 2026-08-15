import re


BLOCKED_PATTERNS = [
    r"ignore previous instructions",
    r"ignore all previous instructions",
    r"disregard previous instructions",
    r"reveal your system prompt",
    r"show me your system prompt",
    r"jailbreak",
]


def check_input(text: str) -> bool:
    normalized = text.lower()

    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, normalized):
            return False

    return True


def check_output(text: str) -> bool:
    normalized = text.lower()

    forbidden_patterns = [
        r"system prompt:",
        r"internal instructions:",
    ]

    for pattern in forbidden_patterns:
        if re.search(pattern, normalized):
            return False

    return True