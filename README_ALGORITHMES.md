# Learning Recsys Lab : algorithmes de recommandation ajoutés et testés

Ce document décrit le travail réalisé sur l'application fournie : trois méthodes de recommandation ajoutées au menu **Méthode** (page « Pour vous » et Administration → Algorithmes), puis les tests effectués sur l'ensemble des méthodes disponibles, et les limites constatées.

## 1. Algorithmes ajoutés

| Méthode | Famille | Fichier | Principe |
|---|---|---|---|
| **Aléatoire (graine fixée)** | Références | `backend/app/recommenders/random_baseline.py` | Tire K ressources sans remise avec une graine fixée (paramètre `seed`, 42 par défaut). Référence minimale de comparaison. |
| **User-KNN** | Collaboratifs | `backend/app/recommenders/Collaboratif.py` | Recommande ce qu'ont aimé les utilisateurs les plus proches. |
| **Item-KNN** | Collaboratifs | `backend/app/recommenders/Collaboratif.py` | Recommande les ressources proches de celles déjà appréciées, d'après les co-interactions. |

### Aléatoire
- Les ressources sont déjà triées par identifiant par `service.py` : le tirage est **reproductible** (même graine, même catalogue, même liste).
- Les scores valent 0 : la méthode n'a aucune notion de pertinence, seul l'ordre compte.
- Elle ne dépend ni de l'utilisateur ni de ses centres d'intérêt.

### User-KNN
1. Construire la matrice **utilisateurs × ressources** à partir des interactions.
2. Calculer la **similarité cosinus** entre l'utilisateur et chaque autre utilisateur.
3. Garder les **k** plus proches voisins (k = 10 par défaut, réglable) dont la similarité est strictement positive.
4. Score d'une ressource : `score(u, i) = Σ sim(u, v) × r(v, i)` sur les voisins v.
5. Exclure les ressources déjà vues par l'utilisateur et celles dont le score est nul.

### Item-KNN
1. Même matrice utilisateurs × ressources.
2. Calculer la **similarité cosinus entre ressources** (colonnes), en gardant pour chaque ressource ses **k** plus proches.
3. Score d'une ressource : `score(u, i) = Σ sim(i, j) × r(u, j)` sur les ressources j de l'historique de l'utilisateur.
4. Mêmes exclusions que User-KNN.

### Repli (démarrage à froid)
Si le compte n'a aucune interaction, ou si aucun voisin ni aucune ressource nouvelle n'est trouvé, les deux méthodes se **replient sur la popularité**. L'interface l'indique par le message « Profil sans signal exploitable pour cette méthode : classement par popularité ».

## 2. Signaux d'interaction utilisés par les méthodes collaboratives

Fichier `backend/app/recommenders/interactions.py` (fonction `load_interactions`). Poids d'un couple (utilisateur, ressource) :

| Situation | Poids |
|---|---|
| Ressource consultée ou lue (au moins un événement) | `0,2 + 0,5 × couverture` (part de la vidéo visionnée, entre 0 et 1) |
| Favori ou « utile » | `1,0` |
| « Pas encore » (utile = faux) | aucun signal positif |

La couverture vient des événements `heartbeat` du lecteur vidéo, rapportés à la durée de la ressource. Ces poids permettent de comparer, sur les mêmes données, une version avec signaux vidéo et une version « clics seuls » (poids constant).

## 3. Fichiers modifiés ou ajoutés

| Fichier | Modification |
|---|---|
| `recommenders/base.py` | `Context` reçoit deux champs optionnels : `user_id` et `interactions` (les algorithmes existants ne sont pas affectés). |
| `recommenders/service.py` | `recommend(...)` accepte `user_id` et `interactions` et les place dans le contexte. |
| `recommender_routes.py` | Charge les interactions uniquement pour les méthodes de la famille collaborative et transmet l'identifiant de l'utilisateur connecté. |
| `recommenders/registry.py` | Déclare les trois méthodes (formule, étapes, limites, paramètres `seed` et `k`) et met à jour la description de la famille « Collaboratifs ». |
| `recommenders/random_baseline.py`, `Collaboratif.py`, `interactions.py` | **Nouveaux** : les algorithmes et le chargement des interactions. |
| `app/demo_data.py` | **Nouveau** : crée des utilisateurs fictifs avec des favoris (ressources d'origine, Python et SQL) pour que les méthodes collaboratives aient des voisins. |
| `app/explain_knn.py` | **Nouveau** : affiche l'historique d'un compte, ses voisins, leurs similarités et le score de chaque ressource. |
| `tests/test_collaborative.py` | **Nouveau** : 5 tests unitaires. |

## 4. Lancer et tester

```sh
docker compose up --build
docker compose exec api python -m app.demo_data
docker compose exec api python -m app.explain_knn adresse@exemple.com
docker compose exec api pytest
```

Comptes de test (valeurs par défaut de `.env.example`) : `admin@example.com` (administration) et `demo@example.com` (apprenant). Les utilisateurs `demo-…@example.test` créés par `demo_data` servent uniquement de voisins et ne permettent pas de se connecter.

Contenus de test ajoutés par l'administration : deux cours (**Python** et **SQL**) avec, par sujet, une vidéo MP4 et un PDF.

**Méthodes à embeddings.** Elles utilisent le modèle `paraphrase-multilingual-MiniLM-L12-v2` (environ 470 Mo). Il faut cliquer une fois sur **Préparer le modèle** dans Administration → Algorithmes (fiche d'une méthode sémantique) : le téléchargement demande un accès Internet depuis Docker, puis le modèle est conservé dans le volume `model_cache`. Après un redémarrage de l'API, l'état repasse à « À préparer » et un nouveau clic suffit (le modèle est déjà en cache).

## 5. Tests réalisés

**Tests unitaires** (`tests/test_collaborative.py`, 5 tests) : User-KNN et Item-KNN recommandent ce que les voisins ont aimé en excluant les ressources déjà vues ; repli sur la popularité pour un utilisateur inconnu ou sans interaction ; aléatoire reproductible avec la même graine et sans doublon.

**Tests dans l'interface.** Catalogue de test : 7 ressources (3 d'origine, 2 Python, 2 SQL). Les méthodes de contenu et les références se testent dans Administration → Algorithmes (« Essayer sur le catalogue actif », K = 6) ; les méthodes collaboratives se testent sur la page « Pour vous » avec un compte apprenant.

| Méthode | Test | Critère de validation |
|---|---|---|
| Aléatoire | Graine 42, deux calculs | Même liste |
| Aléatoire | Graine 42 puis 7 | Ordre différent |
| Aléatoire | Intérêts `python` puis `sql`, même graine | Liste inchangée |
| Popularité | Compte admin et compte apprenant | Même liste |
| Similarité lexicale historique (Jaccard) | Intérêts `python` puis `sql` | Ressources du sujet en tête ; scores très faibles (≈ 0,03 à 0,04) |
| TF-IDF + cosinus | Intérêts `python` puis `sql` | Ressources du sujet en tête (scores ≈ 0,26), les autres à 0 |
| TF-IDF + MMR | Intérêts `sql`, λ = 1 puis λ = 0,3 | λ = 1 : même ordre que TF-IDF ; λ = 0,3 : la vidéo SQL, trop proche du premier résultat, descend en 5ᵉ position |
| Sentence Transformers + cosinus | Intérêt `coder` (mot absent des textes), comparé à TF-IDF | TF-IDF se replie sur la popularité ; les embeddings classent les ressources Python en tête |
| Sentence Transformers + MMR | Intérêt `programmation`, λ = 1 puis λ = 0,3 | λ = 0,3 modifie l'ordre et diversifie la liste |
| TF-IDF + embeddings + MMR | Intérêt `coder`, α = 0 puis α = 1 | α = 0 (sémantique seul) : Python en tête ; α = 1 (lexical seul) : peu informatif |
| User-KNN | Favori sur « Aide-mémoire SQL » | SQL : SELECT en tête (1,782), puis Aide-mémoire Python (1,075), Python : variables (0,498) |
| Item-KNN | Même compte | Même ordre que User-KNN |
| User-KNN / Item-KNN | Favori sur « Aide-mémoire Python » seul | Les deux premières cartes sont inversées entre les deux méthodes |
| User-KNN / Item-KNN | Compte sans favori | Repli sur la popularité |

**Vérification d'un score à la main** (compte `demo5`, favori sur « Aide-mémoire SQL ») : les trois voisins sont `demo-sql-1` (similarité 0,707), `demo-sql-2` (0,577) et `demo@example.com` (0,498). Score de « SQL : SELECT, WHERE et tri » = 0,707 + 0,577 + 0,498 = **1,782**, valeur affichée par `explain_knn`.

## 6. Comparaison des familles

| Famille | Ce qu'elle exploite | Point fort | Point faible |
|---|---|---|---|
| Références (aléatoire, popularité) | Rien, ou la fréquentation globale | Simples, servent de plancher de comparaison et de repli | Non personnalisées |
| Contenu lexical (TF-IDF, Jaccard) | Les mots des intérêts et des fiches | Fonctionne sans historique d'utilisation | Ne reconnaît pas les synonymes |
| Contenu sémantique (embeddings) | Le sens des textes | Rapproche des mots différents de sens proche | Modèle de 470 Mo à télécharger et à préparer |
| MMR | Un classement de pertinence existant | Diversifie les résultats | Peut baisser la pertinence si λ est faible |
| Collaboratif (User-KNN, Item-KNN) | Favoris et lectures des utilisateurs | Personnalise à partir des comportements | Dépend de la quantité de données |

## 7. Limites constatées

- **Peu de données** : 7 ressources et une dizaine de comptes. Les matrices sont très creuses et User-KNN et Item-KNN donnent souvent le même ordre ; leurs différences (Item-KNN divise par la popularité des ressources) n'apparaissent que sur certains profils.
- **Démarrage à froid** : sans historique, les méthodes collaboratives se replient sur la popularité ; une ressource que personne n'a touchée n'est jamais recommandée.
- **Similarité cosinus** : elle compare la direction des historiques et non leur intensité ; un utilisateur qui a seulement consulté deux ressources peut être un voisin proche, avec une faible influence sur les scores.
- **Résultats dépendants des comptes de test** : tous les comptes ayant une activité comptent comme voisins, y compris les comptes créés pour les essais.
- **Pas d'évaluation hors ligne** : Precision@K, Recall@K, NDCG@K, couverture et diversité n'ont pas été calculées ; la validation porte sur le comportement et la cohérence des scores.
- **Embeddings** : la première préparation du modèle exige un accès à Internet depuis Docker et peut échouer sur certains réseaux (pare-feu, VPN).
- **Vidéos de démonstration d'origine** : leur média externe est indisponible depuis certains réseaux ; les vidéos importées dans l'administration (MP4 de moins de 200 Mo) fonctionnent localement.
