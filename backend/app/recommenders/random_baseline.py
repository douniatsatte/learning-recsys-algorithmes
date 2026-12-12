import random

from .base import Ranking


class RandomBaseline:
    def rank(self, context, limit, parameters):
        seed = int(parameters.get('seed', 42))
        rng = random.Random(seed)
        # service.py trie déjà les ressources par id : le tirage est reproductible
        indices = rng.sample(range(len(context.ids)), min(limit, len(context.ids)))
        return Ranking(
            indices,
            [0.0] * len(indices),
            'random',
            f'Tirage aléatoire reproductible (graine {seed})',
            {'seed': seed},
        )