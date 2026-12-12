import numpy as np

from .base import Ranking
from .popular import Popular


def _fallback(context, limit, why):
    ranking = Popular().rank(context, limit, {})
    ranking.reason = 'Repli sur la popularité : ' + why
    return ranking


def _matrix(context):
    users = sorted({u for u, _, _ in context.interactions})
    u_index = {u: i for i, u in enumerate(users)}
    r_index = {r: j for j, r in enumerate(context.ids)}
    R = np.zeros((len(users), len(context.ids)))
    for u, r, w in context.interactions:
        if r in r_index:
            cell = (u_index[u], r_index[r])
            R[cell] = max(R[cell], w)
    return u_index, R


def _top(scores, seen, context, limit):
    candidates = [j for j in range(len(scores)) if scores[j] > 1e-12 and not seen[j]]
    return sorted(candidates, key=lambda j: (-scores[j], context.ids[j]))[:limit]


class UserKNN:
    def rank(self, context, limit, parameters):
        u_index, R = _matrix(context)
        me = u_index.get(context.user_id)
        if me is None or R[me].sum() == 0:
            return _fallback(context, limit, 'aucun historique pour cet utilisateur')
        norms = np.linalg.norm(R, axis=1)
        sims = (R @ R[me]) / np.where(norms * norms[me] == 0, 1, norms * norms[me])
        sims[me] = 0
        neighbors = [j for j in np.argsort(-sims)[: int(parameters['k'])] if sims[j] > 0]
        if not neighbors:
            return _fallback(context, limit, 'aucun utilisateur proche')
        scores = sims[neighbors] @ R[neighbors]
        order = _top(scores, R[me] > 0, context, limit)
        if not order:
            return _fallback(context, limit, 'aucune ressource nouvelle chez les voisins')
        return Ranking(order, [float(scores[j]) for j in order], 'user_knn', f'User-KNN : {len(neighbors)} voisins pondérés par cosinus', {'neighbors': len(neighbors)})


class ItemKNN:
    def rank(self, context, limit, parameters):
        u_index, R = _matrix(context)
        me = u_index.get(context.user_id)
        if me is None or R[me].sum() == 0:
            return _fallback(context, limit, 'aucun historique pour cet utilisateur')
        norms = np.linalg.norm(R, axis=0)
        S = (R.T @ R) / np.where(np.outer(norms, norms) == 0, 1, np.outer(norms, norms))
        np.fill_diagonal(S, 0)
        k = int(parameters['k'])
        for j in range(S.shape[0]):
            S[j, np.argsort(-S[j])[k:]] = 0     # garder les k voisins les plus proches de chaque ressource
        scores = S @ R[me]
        order = _top(scores, R[me] > 0, context, limit)
        if not order:
            return _fallback(context, limit, 'aucune ressource proche de l’historique')
        return Ranking(order, [float(scores[j]) for j in order], 'item_knn', 'Item-KNN : ressources proches de celles déjà appréciées', {'k': k})