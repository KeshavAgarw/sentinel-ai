import argparse
import json
from dataclasses import asdict
from pathlib import Path
from src.models import Call, TrustedEvent
from src.policies import load_policies
from src.verifier import audit

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description='Audit a completed voice transcript')
    parser.add_argument('--input', type=Path, default=ROOT / 'datasets/sample.json')
    parser.add_argument('--policies', type=Path, default=ROOT / 'config/policies.json')
    parser.add_argument('--trusted-events', type=Path, help='Separate trusted event file (local simulation only)')
    parser.add_argument("--rules-only", action="store_true", help="Disable ML for baseline comparison")
    args = parser.parse_args()
    try:
        call = Call.parse(json.loads(args.input.read_text(encoding='utf-8')))
        events = ()
        if args.trusted_events:
            data = json.loads(args.trusted_events.read_text(encoding='utf-8'))
            if data['call_id'] != call.call_id: raise ValueError('Event call ID mismatch')
            events = tuple(TrustedEvent(**e) for e in data['events'])
        semantic = None
        if not args.rules_only:
            from src.semantic_engine import default_engine
            semantic = default_engine()
        result = audit(call, load_policies(args.policies), events, semantic)
        print(json.dumps(asdict(result), indent=2))
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError, OSError) as exc:
        parser.exit(2, f'Invalid audit input: {exc}\n')

if __name__ == '__main__': main()
