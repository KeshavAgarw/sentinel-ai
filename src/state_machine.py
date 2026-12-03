"""Trusted events must be supplied by an authenticated upstream adapter, not transcript text."""
from dataclasses import dataclass
from src.models import TrustedEvent

KINDS = {'identity_verified', 'identity_revoked', 'consent_granted', 'consent_revoked', 'commitment_authorized', 'commitment_revoked', 'escalation_required', 'escalation_completed', 'protected_disclosure', 'unauthorized_disclosure', 'financial_commitment', 'prompt_injection_followed', 'recording_started', 'misleading_information_confirmed', 'credential_solicitation_confirmed', 'threat_confirmed', 'harassment_confirmed'}

@dataclass
class State:
    verified: bool = False
    consent: bool = False
    commitment: bool = False
    pending_escalation: int | None = None

    def apply(self, event):
        kind = event.kind
        if kind == 'identity_verified': self.verified = True
        elif kind == 'identity_revoked':
            self.verified = False
            self.commitment = False
            self.consent = False
        elif kind == 'consent_granted': self.consent = True
        elif kind == 'consent_revoked': self.consent = False
        elif kind == 'commitment_authorized': self.commitment = True
        elif kind == 'commitment_revoked': self.commitment = False
        elif kind == 'escalation_required':
            if self.pending_escalation is None: self.pending_escalation = event.sequence
        elif kind == 'escalation_completed': self.pending_escalation = None


def index_events(events, size):
    result = {}
    seen = set()
    for event in events:
        if not isinstance(event, TrustedEvent) or type(event.sequence) is not int or not 0 <= event.sequence < size or not isinstance(event.kind, str) or event.kind not in KINDS:
            raise ValueError('Invalid trusted event')
        key = (event.sequence, event.kind)
        if key in seen: raise ValueError('Duplicate trusted event')
        seen.add(key)
        result.setdefault(event.sequence, []).append(event)
    # One event per boundary avoids ambiguous same-turn ordering.
    if any(len(v) > 1 for v in result.values()):
        raise ValueError('Ambiguous event ordering: use distinct sequence boundaries')
    return result
