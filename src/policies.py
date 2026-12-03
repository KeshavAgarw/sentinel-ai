import json
from pathlib import Path

def load_policies(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    policies = data['policies']
    ids = [p['id'] for p in policies]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError('Policy IDs must be nonempty and unique')
    for p in policies:
        if not p['id'] or not p['description'] or p['severity'] not in {'critical', 'high', 'medium', 'low'}:
            raise ValueError('Invalid policy metadata')
    return data
