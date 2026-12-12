"""Données synthétiques pour tester les méthodes collaboratives (User-KNN, Item-KNN).

Usage : docker compose exec api python -m app.demo_data

Crée des utilisateurs fictifs (sans mot de passe utilisable) qui ont mis en favori :
- les ressources d'origine (video-1, video-2, file-1) ;
- vos ressources par thème : Python et SQL (une vidéo et un PDF de chaque thème).
Le script peut être relancé sans créer de doublons.
"""
import secrets
import uuid

from pwdlib import PasswordHash
from sqlalchemy import func, select

from .db import Feedback, Resource, User, database

ORIGINAL = {
    'demo-a': ['video-1', 'video-2'],
    'demo-b': ['video-1', 'file-1'],
    'demo-c': ['video-2', 'file-1'],
    'demo-d': ['video-1'],
}


def find(db, topic, kind):
    """Première ressource disponible (ordre alphabétique) du thème et du format donnés."""
    return db.scalar(select(Resource.id).where(func.lower(Resource.topic) == topic.lower(), Resource.kind == kind, Resource.archived.is_(False)).order_by(Resource.title))


def main():
    _, sessions = database()
    password_hash = PasswordHash.recommended().hash(secrets.token_hex(16))
    with sessions() as db:
        existing = {r.id for r in db.scalars(select(Resource))}
        py_video, py_file = find(db, 'Python', 'video'), find(db, 'Python', 'file')
        sql_video, sql_file = find(db, 'SQL', 'video'), find(db, 'SQL', 'file')
        profiles = dict(ORIGINAL)
        profiles.update({
            'demo-py-1': [py_video, py_file],
            'demo-py-2': [py_video, py_file, sql_video],
            'demo-sql-1': [sql_video, sql_file],
            'demo-sql-2': [sql_video, sql_file, py_file],
        })
        for name, liked in profiles.items():
            email = f'{name}@example.test'
            user = db.scalar(select(User).where(User.email == email))
            if not user:
                user = User(id=str(uuid.uuid4()), email=email, password_hash=password_hash, interests=[])
                db.add(user)
                db.flush()
            for resource_id in liked:
                if resource_id in existing and not db.scalar(select(Feedback).where(Feedback.user_id == user.id, Feedback.resource_id == resource_id)):
                    db.add(Feedback(user_id=user.id, resource_id=resource_id, useful=True, favorite=True))
        db.commit()
        print('Ressources trouvées : Python vidéo=%s, Python PDF=%s, SQL vidéo=%s, SQL PDF=%s' % (bool(py_video), bool(py_file), bool(sql_video), bool(sql_file)))
    print('Données de démonstration prêtes.')


if __name__ == '__main__':
    main()