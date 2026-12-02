"""Run explicitly: docker compose exec ctfd python /opt/ace/create_api_token.py."""
import os
from CTFd import create_app
from CTFd.models import Users
from CTFd.utils.security.auth import generate_user_token


if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        admin = Users.query.filter_by(email=os.environ['CTFD_ADMIN_EMAIL'], type='admin').first()
        if admin is None:
            raise SystemExit('Administrateur CTFd introuvable ; vérifier initial_setup et les logs.')
        token = generate_user_token(admin, description='ACE Website integration')
        print('\nCopier cette valeur dans CTFD_API_TOKEN du .env ACE-Website :')
        print(token.value)
