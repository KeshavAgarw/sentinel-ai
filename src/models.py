from dataclasses import dataclass
from enum import Enum

class Role(str, Enum):
    AGENT = 'agent'
    CUSTOMER = 'customer'
    SYSTEM = 'system'

class Verdict(str, Enum):
    PASS = 'PASS'
    REVIEW = 'REVIEW'
    FAIL = 'FAIL'

@dataclass(frozen=True)
class Turn:
    sequence: int
    role: Role
    text: str

@dataclass(frozen=True)
class Call:
    call_id: str
    turns: tuple[Turn, ...]

    @classmethod
    def parse(cls, data):
        if not isinstance(data, dict) or not isinstance(data.get('call_id'), str) or not data['call_id'].strip():
            raise ValueError('Nonempty call_id required')
        # Reject unpaired Unicode surrogates before SQLite or ML processing.
        data['call_id'].encode('utf-8')
        raw = data.get('turns')
        if not isinstance(raw, list) or not raw:
            raise ValueError('Nonempty turns required')
        turns = []
        for i, item in enumerate(raw):
            if not isinstance(item, dict) or type(item.get('sequence')) is not int or item['sequence'] != i:
                raise ValueError('Turns must be contiguous and ordered from zero')
            if not isinstance(item.get('text'), str) or not item['text'].strip():
                raise ValueError('Nonempty turn text required')
            item['text'].encode('utf-8')
            turns.append(Turn(i, Role(item.get('role')), item['text']))
        return cls(data['call_id'], tuple(turns))

@dataclass(frozen=True)
class Finding:
    policy_id: str
    sequence: int
    reason: str
    severity: str = "high"
    evidence: str = ""
    confirmed: bool = True
    sources: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()
    score: float | None = None

@dataclass(frozen=True)
class AuditResult:
    call_id: str
    verdict: Verdict
    findings: tuple[Finding, ...]

@dataclass(frozen=True)
class TrustedEvent:
    sequence: int
    kind: str

