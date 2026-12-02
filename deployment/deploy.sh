#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ ! -f .env ]]; then
    cp .env.production.example .env
    chmod 600 .env
    printf '%s\n' '.env créé : compléter les valeurs selon DEPLOIEMENT-VIZYONDIGITAL.md.'
    exit 1
fi
if grep -Eq '^[[:space:]]*[^#[:space:]][^=]*=.*CHANGEME' .env; then
    printf '%s\n' 'Remplacer toutes les valeurs CHANGEME dans .env.' >&2
    exit 1
fi
docker compose config --quiet
docker compose build ctfd
docker compose run --rm --no-deps --entrypoint python ctfd /opt/ace/validate_env.py
docker compose up -d --wait --wait-timeout 240
docker compose ps
curl --fail --silent --show-error http://127.0.0.1:8100/healthcheck
printf '\n%s\n' 'CTFd prêt sur 127.0.0.1:8100. Configurer Nginx/TLS puis le token ACE Website.'
