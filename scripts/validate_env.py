"""Validate deployment configuration without connecting to either database."""
import os
from datetime import datetime


def validate_env(environ=None):
    env = os.environ if environ is None else environ
    required = (
        'SECRET_KEY', 'MYSQL_ROOT_PASSWORD', 'MYSQL_PASSWORD', 'JWT_SECRET',
        'WEBHOOK_SECRET', 'REGISTRATION_SITE_URL', 'REGISTRATION_SITE_ADMIN_EMAIL',
        'REGISTRATION_SITE_ADMIN_PASSWORD', 'CTFD_ADMIN_EMAIL', 'CTFD_ADMIN_PASSWORD',
        'FRONTEND_URL', 'CTFD_PUBLIC_URL', 'EVENT_START_TIME', 'EVENT_END_TIME',
        'RESULTS_RELEASE_TIME',
    )
    invalid = [key for key in required if not env.get(key) or 'CHANGEME' in env[key]]
    if invalid:
        raise ValueError('Complete configuration: ' + ', '.join(invalid))
    for key in ('SECRET_KEY', 'JWT_SECRET', 'WEBHOOK_SECRET'):
        if len(env[key]) < 32:
            raise ValueError(f'{key} must contain at least 32 characters')
    dates = []
    for key in ('EVENT_START_TIME', 'EVENT_END_TIME', 'RESULTS_RELEASE_TIME'):
        value = datetime.fromisoformat(env[key].replace('Z', '+00:00'))
        if value.tzinfo is None:
            raise ValueError(f'{key} requires an explicit timezone')
        dates.append(value)
    if not dates[0] < dates[1] <= dates[2]:
        raise ValueError('Event dates must satisfy start < end <= results release')


if __name__ == '__main__':
    validate_env()
    print('Configuration CTFd valide.')
