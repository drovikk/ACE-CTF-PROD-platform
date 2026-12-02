#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
: "${CTFD_TOKEN:?Exportez le token CTFd dans CTFD_TOKEN avant import}"
export CTFD_URL="${CTFD_URL:-https://ctfd.vizyondigital.fr}"
docker compose run --rm --no-deps \
    -v "$PWD/scripts:/opt/ace-scripts:ro" \
    -v "$PWD/challenges:/opt/challenges:ro" \
    -e CTFD_URL -e CTFD_TOKEN --entrypoint python \
    ctfd /opt/ace-scripts/import_challenges.py
