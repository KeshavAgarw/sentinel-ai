"""Merge same-policy, same-turn evidence without losing confirmation or provenance."""
from dataclasses import replace

def fuse(findings):
    groups={}
    for f in findings:
        key=(f.policy_id,f.sequence)
        if key not in groups: groups[key]=f; continue
        old=groups[key]
        scores=[v for v in (old.score,f.score) if v is not None]
        primary=f if f.confirmed and not old.confirmed else old
        groups[key]=replace(primary,confirmed=old.confirmed or f.confirmed,
            sources=tuple(dict.fromkeys(old.sources+f.sources)),
            reasons=tuple(dict.fromkeys((old.reasons or (old.reason,))+(f.reasons or (f.reason,)))),
            score=max(scores) if scores else None)
    return tuple(groups.values())
