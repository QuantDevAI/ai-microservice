from dataclasses import dataclass, field
from typing import Any


@dataclass
class Detection:
    type: str
    severity: str
    description: str


@dataclass
class SecurityResult:
    allowed: bool
    risk_score: float
    detections: list[Detection] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "risk_score": self.risk_score,
            "detections": [
                {
                    "type": detection.type,
                    "severity": detection.severity,
                    "description": detection.description,
                }
                for detection in self.detections
            ],
        }