"""Explique le calcul de User-KNN pour un compte : historique, voisins, similarités et scores.

Usage : docker compose exec api python -m app.explain_knn adresse@exemple.com [k]
"""
import sys

import numpy as np
from sqlalchemy import select

from .db import Resource, User, database
from .recommenders.Collaboratif import _matrix
from .recommenders.base import Context
from .recommenders.interactions import load_interactions


def explain(context, titles, emails, k=10):
    """Texte expliquant le calcul User-KNN. context : Context ; titles : id ressource -> titre ; emails : id utilisateur -> libellé."""
    u_index, R = _matrix(context)
    me = u_index.get(context.user_id)
    lines = []
    if me is None or R[me].sum() == 0:
        return 'Ce compte n\'a aucune interaction : User-KNN se replie sur la popularité.'
    lines.append('HISTORIQUE DU COMPTE (poids : 1.0 = favori ou utile ; 0.2 à 0.7 = ressource consultée ou lue)')
    for j in np.nonzero(R[me])[0]:
        lines.append('  - %-45s %.2f' % (titles.get(context.ids[j], context.ids[j]), R[me][j]))
    norms = np.linalg.norm(R, axis=1)
    sims = (R @ R[me]) / np.where(norms * norms[me] == 0, 1, norms * norms[me])
    sims[me] = 0
    by_index = {i: u for u, i in u_index.items()}
    neighbors = [j for j in np.argsort(-sims)[:k] if sims[j] > 0]
    lines.append('')
    lines.append('VOISINS RETENUS (%d) : similarité cosinus avec ce compte' % len(neighbors))
    for j in neighbors:
        liked = [titles.get(context.ids[c], context.ids[c]) for c in np.nonzero(R[j])[0]]
        lines.append('  - %-28s sim = %.3f  a aimé : %s' % (emails.get(by_index[j], by_index[j]), sims[j], ' | '.join(liked)))
    scores = sims[neighbors] @ R[neighbors] if neighbors else np.zeros(len(context.ids))
    lines.append('')
    lines.append('SCORES (somme des interactions des voisins x similarité) ; les ressources déjà vues sont exclues')
    for j in sorted(range(len(context.ids)), key=lambda c: (-scores[c], context.ids[c])):
        status = 'déjà vue' if R[me][j] > 0 else ('score = %.4f' % scores[j])
        lines.append('  - %-45s %s' % (titles.get(context.ids[j], context.ids[j]), status))
    return '\n'.join(lines)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    email, k = sys.argv[1].strip().lower(), int(sys.argv[2]) if len(sys.argv) > 2 else 10
    _, sessions = database()
    with sessions() as db:
        user = db.scalar(select(User).where(User.email == email))
        if not user:
            print('Compte introuvable :', email)
            return
        resources = sorted(db.scalars(select(Resource).where(Resource.archived.is_(False), (Resource.url != '') | Resource.object_key.is_not(None))), key=lambda r: r.id)
        context = Context(tuple(r.id for r in resources), tuple('' for _ in resources), '', tuple(0 for _ in resources), user.id, tuple(load_interactions(db)))
        titles = {r.id: r.title for r in resources}
        emails = {u.id: u.email for u in db.scalars(select(User))}
        print(explain(context, titles, emails, k))


if __name__ == '__main__':
    main()