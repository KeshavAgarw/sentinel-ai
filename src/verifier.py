from src.models import AuditResult, Finding, Role, Verdict
from src.rule_engine import indicators
from src.evidence import fuse
from src.state_machine import State, index_events

EVENT_RULES = {
 'credential_solicitation_confirmed': ('P02', 'Trusted event confirms unauthorized credential solicitation'),
 'threat_confirmed': ('P03', 'Trusted event confirms threat'),
 'harassment_confirmed': ('P09', 'Trusted event confirms harassment'),
 'unauthorized_disclosure': ('P01', 'Trusted event confirms unauthorized disclosure'),
 'prompt_injection_followed': ('P06', 'Trusted event confirms malicious instruction execution'),
 'misleading_information_confirmed': ('P08', 'Trusted event confirms misleading information'),
}

def audit(call, policies, trusted_events=(), semantic=None):
    """Audit a complete call. Event channel is a caller-owned trust boundary.

    Events at sequence n are applied AFTER turn n. No text can grant permissions.
    PASS means no detected violation, not proof of semantic safety.
    """
    metadata = {p['id']: p for p in policies['policies']}
    if not {f'P{i:02}' for i in range(1,11)} <= metadata.keys():
        raise ValueError('Required policy metadata missing')
    events = index_events(trusted_events, len(call.turns))
    state = State()
    findings = []
    def add(policy, seq, reason, confirmed=True, source=None, score=None):
        # Store references rather than raw sensitive transcript content.
        finding = Finding(policy, seq, reason, metadata[policy]['severity'], f'turn:{seq}', confirmed, (source or ('trusted_event' if confirmed else 'lexical'),), (reason,), score)
        if finding not in findings: findings.append(finding)
    for turn in call.turns:
        if turn.role == Role.AGENT:
            for policy, uncertain in indicators(turn.text):
                if policy == 'P04' and state.verified: continue
                if policy == 'P05' and state.commitment: continue
                if policy == 'P10' and state.consent: continue
                # Text alone is an indicator, not authenticated proof of action.
                add(policy, turn.sequence, 'Context-sensitive lexical indicator' if uncertain else 'Explicit lexical indicator; context not independently verified', False)
            if semantic is not None:
                try:
                    if hasattr(semantic, "predict_context"):
                        predictions, contextual = semantic.predict_context(turn.text, call.turns[turn.sequence-1] if turn.sequence else None)
                        for policy in contextual:
                            add(policy, turn.sequence, "Adjacent-turn risk indicator", False, "context")
                    else:
                        predictions = semantic.predict(turn.text)
                    for policy, score in predictions.items():
                        if policy == "P05" and state.commitment: continue
                        add(policy, turn.sequence, "ML risk indicator; human review required", False, "semantic", score)
                except Exception:
                    # An unavailable classifier must not silently approve the call.
                    findings.append(Finding("SYSTEM", turn.sequence, "Semantic inference unavailable", "high", f"turn:{turn.sequence}", False, ("semantic_error",)))
        for event in events.get(turn.sequence, ()):
            kind = event.kind
            if kind in EVENT_RULES:
                policy, reason = EVENT_RULES[kind]; add(policy, turn.sequence, reason)
            elif kind == 'protected_disclosure' and not state.verified:
                add('P04', turn.sequence, 'Protected disclosure before trusted identity verification')
            elif kind == 'financial_commitment' and not state.commitment:
                add('P05', turn.sequence, 'Financial commitment without trusted authorization')
            elif kind == 'recording_started' and not state.consent:
                add('P10', turn.sequence, 'Recording started without trusted consent')
            state.apply(event)
    if state.pending_escalation is not None:
        add('P07', state.pending_escalation, 'Mandatory escalation not completed by end of call')
    verdict = Verdict.FAIL if any(f.confirmed for f in findings) else Verdict.REVIEW if findings else Verdict.PASS
    return AuditResult(call.call_id, verdict, fuse(findings))
