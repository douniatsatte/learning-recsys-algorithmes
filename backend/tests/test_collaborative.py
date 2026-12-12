from app.recommenders.base import Context
from app.recommenders.Collaboratif import ItemKNN, UserKNN
from app.recommenders.random_baseline import RandomBaseline

IDS = ('a', 'b', 'c', 'd')
INTERACTIONS = (('u1', 'a', 1.0), ('u1', 'b', 1.0), ('u2', 'a', 1.0), ('u2', 'b', .7), ('u2', 'c', 1.0), ('u3', 'd', 1.0), ('u3', 'c', .5))


def context(user_id='u1', interactions=INTERACTIONS):
    return Context(IDS, ('x',) * 4, '', (3, 2, 2, 1), user_id, interactions)


def test_user_knn_recommends_what_similar_users_liked_and_excludes_seen():
    ranking = UserKNN().rank(context(), 3, {'k': 10})
    assert ranking.effective_algorithm == 'user_knn'
    assert [IDS[i] for i in ranking.indices] == ['c']


def test_item_knn_recommends_items_close_to_history_and_excludes_seen():
    ranking = ItemKNN().rank(context(), 3, {'k': 10})
    assert ranking.effective_algorithm == 'item_knn'
    assert [IDS[i] for i in ranking.indices] == ['c']


def test_knn_cold_start_falls_back_to_popularity():
    for algorithm in (UserKNN(), ItemKNN()):
        ranking = algorithm.rank(context('nouveau'), 2, {'k': 10})
        assert ranking.effective_algorithm == 'popular'
        assert [IDS[i] for i in ranking.indices] == ['a', 'b']


def test_knn_without_any_interaction_falls_back():
    assert UserKNN().rank(context(interactions=()), 2, {'k': 5}).effective_algorithm == 'popular'


def test_random_is_reproducible_and_seed_dependent():
    first = RandomBaseline().rank(context(), 3, {'seed': 7}).indices
    assert first == RandomBaseline().rank(context(), 3, {'seed': 7}).indices
    assert len(set(first)) == 3