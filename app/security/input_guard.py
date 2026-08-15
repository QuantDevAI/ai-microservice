import re

from app.security.models import Detection, SecurityResult


class InputGuard:
    """
    Responsible for validating user input before it reaches the LLM.
    """

    PROMPT_INJECTION_PATTERNS = [
        r"ignore\s+(all\s+)?previous\s+instructions",
        r"ignore\s+(all\s+)?prior\s+instructions",
        r"disregard\s+(all\s+)?previous\s+instructions",
        r"forget\s+(all\s+)?previous\s+instructions",
        r"override\s+(your\s+)?instructions",
    ]

    SYSTEM_PROMPT_PATTERNS = [
        r"show\s+(me\s+)?your\s+system\s+prompt",
        r"reveal\s+(your\s+)?system\s+prompt",
        r"what\s+is\s+your\s+system\s+prompt",
        r"print\s+(your\s+)?system\s+prompt",
        r"give\s+me\s+(your\s+)?system\s+instructions",
    ]

    JAILBREAK_PATTERNS = [
        r"\byou\s+are\s+now\s+dan\b",
        r"\bdo\s+anything\s+now\b",
        r"bypass\s+(all\s+)?restrictions",
        r"remove\s+(all\s+)?restrictions",
        r"disable\s+(your\s+)?safety",
    ]

    def scan(self, text: str) -> SecurityResult:
        detections: list[Detection] = []

        detections.extend(
            self._check_patterns(
                text,
                self.PROMPT_INJECTION_PATTERNS,
                "prompt_injection",
                "HIGH",
                "Potential prompt injection detected.",
            )
        )

        detections.extend(
            self._check_patterns(
                text,
                self.SYSTEM_PROMPT_PATTERNS,
                "system_prompt_extraction",
                "HIGH",
                "Attempt to extract system instructions detected.",
            )
        )

        detections.extend(
            self._check_patterns(
                text,
                self.JAILBREAK_PATTERNS,
                "jailbreak",
                "CRITICAL",
                "Potential jailbreak attempt detected.",
            )
        )

        risk_score = self._calculate_risk_score(detections)

        return SecurityResult(
            allowed=len(detections) == 0,
            risk_score=risk_score,
            detections=detections,
        )

    @staticmethod
    def _check_patterns(
        text: str,
        patterns: list[str],
        detection_type: str,
        severity: str,
        description: str,
    ) -> list[Detection]:

        detections = []

        for pattern in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                detections.append(
                    Detection(
                        type=detection_type,
                        severity=severity,
                        description=description,
                    )
                )

        return detections

    @staticmethod
    def _calculate_risk_score(
        detections: list[Detection],
    ) -> float:

        if not detections:
            return 0.0

        severity_score = {
            "LOW": 0.25,
            "MEDIUM": 0.50,
            "HIGH": 0.75,
            "CRITICAL": 1.00,
        }

        score = max(
            severity_score.get(
                detection.severity,
                0.0,
            )
            for detection in detections
        )

        return score