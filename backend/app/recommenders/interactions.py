from collections import defaultdict

from sqlalchemy import select

from ..db import Event, Feedback, Resource


def load_interactions(db):
    durations = dict(db.execute(select(Resource.id, Resource.duration)).all())
    seen, watched = set(), defaultdict(float)
    for user_id, resource_id, kind, payload in db.execute(select(Event.user_id, Event.resource_id, Event.event_type, Event.payload)):
        seen.add((user_id, resource_id))
        if kind == 'heartbeat':
            watched[(user_id, resource_id)] += max(0.0, payload.get('to_seconds', 0) - payload.get('from_seconds', 0))
    weights = {}
    for key in seen:
        duration = durations.get(key[1]) or 0
        coverage = min(1.0, watched[key] / duration) if duration else 0.0
        weights[key] = 0.2 + 0.5 * coverage
    for f in db.scalars(select(Feedback)):
        key = (f.user_id, f.resource_id)
        if f.useful is False:
            weights.pop(key, None)       # rejet explicite : pas un signal positif
        elif f.favorite or f.useful:
            weights[key] = 1.0
    return [(u, r, w) for (u, r), w in weights.items()]