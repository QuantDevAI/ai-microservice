import re

from app.security.models import Detection, SecurityResult


class OutputGuard:
    """
    Responsible for validating LLM output before returning it to the user.
    """

    SYSTEM_PROMPT_LEAK_PATTERNS = [
        r"system\s+prompt\s*:",
        r"system\s+instructions\s*:",
        r"my\s+hidden\s+instructions",
        r"my\s+internal\s+instructions",
    ]

    SECRET_PATTERNS = [
        r"sk-[a-zA-Z0-9]{20,}",
        r"-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----",
        r"AKIA[0-9A-Z]{16}",
    ]

    PII_PATTERNS = [
        r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b",
        r"\b\d{11}\b",
    ]

    def scan(self, text: str) -> SecurityResult:
        detections: list[Detection] = []

        detections.extend(
            self._check_patterns(
                text,
                self.SYSTEM_PROMPT_LEAK_PATTERNS,
                "system_prompt_leak",
                "HIGH",
                "Potential system prompt leakage detected.",
            )
        )

        detections.extend(
            self._check_patterns(
                text,
                self.SECRET_PATTERNS,
                "secret",
                "CRITICAL",
                "Potential secret or credential detected.",
            )
        )

        detections.extend(
            self._check_patterns(
                text,
                self.PII_PATTERNS,
                "pii",
                "HIGH",
                "Potential personally identifiable information detected.",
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

        return max(
            severity_score.get(
                detection.severity,
                0.0,
            )
            for detection in detections
        )