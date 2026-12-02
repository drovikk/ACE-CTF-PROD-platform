# CTFd ACE — Déploiement sur le VPS Hostinger existant

## 1. Architecture et modifications

Cette version est adaptée à Nginx installé sur le VPS, déjà utilisé par ACE Website et les autres sites.

| Service | Adresse publique | Port local sur le VPS |
|---|---|---|
| ACE Website, autre dépôt | `https://ace.vizyondigital.fr` | 3100 |
| API d’inscription, autre dépôt | `https://api.vizyondigital.fr/api` | 5100 |
| CTFd | `https://ctfd.vizyondigital.fr` | 8100 → conteneur 8000 |
| Épreuves | `https://NOM.challenges.vizyondigital.fr` | 8081 → Traefik → épreuves |
| Diagnostic Traefik | Aucun accès public prévu | 8082 |

Les ports de publication sont liés à `127.0.0.1`. Le port 8000 du VPS reste disponible pour Coolify. MariaDB et Redis CTFd sont privés et indépendants des bases du site. Les deux projets communiquent via leurs URL HTTPS ; le réseau externe historique `ace-website_ace-network` n’est plus nécessaire.

Changements intégrés : nouveau domaine dans les routes Traefik et les liens d’épreuves, configuration Nginx, modèle d’environnement de production, script de validation et de déploiement, génération explicite du token API, healthcheck Python, et une seule instance worker pour les schedulers intégrés. Les plugins sont incorporés à l’image : après modification, reconstruire l’image plutôt que simplement redémarrer.

Corrections d’intégration : mot de passe admin initial confié au modèle CTFd sans double hachage ; SSO participant utilisant `/teams/my-team` au lieu d’une route admin ; mapping `ctfdTeamId` exposé par le site ; synchronisations concurrentes sérialisées dans le worker ; tentatives de réauthentification bornées. Traefik utilise la branche 3.6 pour la compatibilité avec les versions Docker récentes.

Les anciens fichiers Apache et guides historiques peuvent encore contenir d’anciens domaines. Pour ce VPS, utiliser uniquement les fichiers `deployment/nginx/` et les étapes de ce document.

## 2. DNS

Dans la zone autoritaire de `vizyondigital.fr`, ajouter, avec un TTL de 300 secondes ou le minimum proposé :

| Type | Nom | Valeur |
|---|---|---|
| A | `ctfd` | IPv4 publique du VPS Hostinger |
| A | `*.challenges` | Même IPv4 publique |

L’entrée wildcard DNS couvre les onze noms des épreuves. Elle ne fournit pas un certificat wildcard : la procédure ci-dessous demande un certificat pour chaque nom explicite. Aucun enregistrement à la racine du domaine n’est à remplacer. Vérifier les A/CNAME contradictoires, les éventuels AAAA et les restrictions CAA ; les ports 80/443 doivent être joignables.

```bash
dig +short A ctfd.vizyondigital.fr
dig +short A hamecon-phishing.challenges.vizyondigital.fr
```

## 3. Clonage et valeurs du `.env`

Publier les modifications locales dans **les deux dépôts** avant de cloner ou mettre à jour le VPS. Depuis un emplacement accessible à l’utilisateur de déploiement, par exemple `/opt` préparé à cet effet :

```bash
git clone git@github.com:pqzrc/ACE-ctf-platform.git /opt/ace-ctf-platform
cd /opt/ace-ctf-platform
cp .env.production.example .env
chmod 600 .env
nano .env
```

Le clonage SSH nécessite une clé autorisée sur GitHub ; sinon utiliser l’URL HTTPS du dépôt. Remplacer toutes les valeurs `CHANGEME` selon le tableau :

| Variable CTFd | Valeur à mettre |
|---|---|
| `SECRET_KEY` | Nouveau résultat de `openssl rand -hex 32`, propre aux sessions CTFd |
| `MYSQL_ROOT_PASSWORD` | Nouveau résultat de `openssl rand -hex 24` |
| `MYSQL_PASSWORD` | Autre résultat de `openssl rand -hex 24`, mot de passe de la base CTFd |
| `REGISTRATION_SITE_ADMIN_EMAIL` | Copie exacte de `ADMIN_EMAIL` du `.env` ACE Website |
| `REGISTRATION_SITE_ADMIN_PASSWORD` | Copie exacte de `ADMIN_PASSWORD` du site, qui doit correspondre au compte réel |
| `JWT_SECRET` | Copie exacte de `JWT_SECRET` du site ; ne pas en générer un différent |
| `WEBHOOK_SECRET` | Générer avec `openssl rand -hex 32`, puis mettre la même valeur dans les deux projets |
| `CTFD_ADMIN_EMAIL` | Utiliser la même adresse que l’admin du site pour une identité SSO cohérente |
| `CTFD_ADMIN_PASSWORD` | Mot de passe propre au compte CTFd initial, généré avec `openssl rand -hex 24` |
| Les trois dates d’événement | Copies exactes des dates UTC renseignées dans le site |

Conserver les URL déjà préremplies :

```dotenv
CTFD_PUBLIC_URL=https://ctfd.vizyondigital.fr
FRONTEND_URL=https://ace.vizyondigital.fr
REGISTRATION_SITE_URL=https://api.vizyondigital.fr/api
```

`SECRET_KEY`, `JWT_SECRET`, `WEBHOOK_SECRET` et le token API ont quatre rôles différents : ne pas les confondre. Les paramètres mail CTFd sont optionnels et indépendants de ceux d’ACE Website. `GROQ_API_KEY` est une clé externe à obtenir sur https://console.groq.com/keys pour les réponses IA de LUMEN ; elle peut rester vide pour démarrer, mais le chat IA ne sera alors pas validé.

## 4. Démarrer CTFd et activer HTTPS

Le site d’inscription doit déjà être accessible sur `https://api.vizyondigital.fr`, avec son compte administrateur fonctionnel. Au départ, ses paramètres CTFd peuvent encore être vides.

```bash
cd /opt/ace-ctf-platform
bash deployment/deploy.sh
docker compose ps
curl -fsS http://127.0.0.1:8100/healthcheck
```

Le plugin `initial_setup` configure automatiquement CTFd en mode équipes et crée son administrateur au premier démarrage. **Il n’y a pas d’assistant à compléter sur `/setup` : cette route est bloquée.** Les paramètres initiaux ne recréent pas le compte et ne remplacent pas son mot de passe lorsqu’une base est déjà configurée.

Sur une installation Nginx Debian/Ubuntu utilisant `sites-available` / `sites-enabled`, après vérification de `sudo nginx -T`, effectuer une seule fois :

Les longs sous-domaines des épreuves nécessitent aussi `server_names_hash_bucket_size 128;` dans le contexte `http` de Nginx. Si cette directive existe déjà, augmenter sa valeur à 128 au même endroit. Sinon, installer le fichier fourni dans `conf.d` (si ce dossier est bien inclus dans le contexte `http`) :

```bash
sudo cp deployment/nginx/00-ace-server-names.conf /etc/nginx/conf.d/00-ace-server-names.conf
```

Ne pas définir deux fois cette directive dans le même contexte.

```bash
sudo cp deployment/nginx/ctfd-vizyondigital.conf /etc/nginx/sites-available/ctfd-vizyondigital.conf
sudo ln -s /etc/nginx/sites-available/ctfd-vizyondigital.conf /etc/nginx/sites-enabled/ctfd-vizyondigital.conf
sudo nginx -t
sudo systemctl reload nginx
sudo certbot --nginx -d ctfd.vizyondigital.fr --redirect
curl -fsS https://ctfd.vizyondigital.fr/healthcheck
```

Ne pas recopier le fichier HTTP par-dessus les ajouts TLS de Certbot lors des mises à jour. Si Nginx est géré par un outil, utiliser son mécanisme de configuration persistante.

## 5. Générer le token et relier ACE Website

Les pages de connexion directe à CTFd sont bloquées pour les visiteurs : la connexion normale passe par le site ACE. Pour amorcer l’intégration sans dépendre de l’interface, générer explicitement un token admin :

```bash
cd /opt/ace-ctf-platform
docker compose exec ctfd python /opt/ace/create_api_token.py
```

La dernière valeur commençant par `ctfd_` est le token à copier dans le `.env` du **site ACE Website**. Cette commande crée un nouveau token à chaque lancement ; la lancer une fois et conserver sa valeur privée.

Dans le `.env` ACE Website :

```dotenv
NEXT_PUBLIC_CTFD_URL=https://ctfd.vizyondigital.fr
CTFD_API_URL=https://ctfd.vizyondigital.fr
CTFD_API_TOKEN=COLLER_LE_TOKEN_CTFD
CTFD_URL=https://ctfd.vizyondigital.fr
CTFD_WEBHOOK_URL=https://ctfd.vizyondigital.fr/api/registration-sync/webhook
WEBHOOK_SECRET=COLLER_LE_MEME_SECRET_QUE_DANS_CTFD
```

Mettre aussi à jour le code ACE Website pour récupérer la correction de `/teams/my-team`, puis relancer son déploiement depuis son propre dossier. Exemple si le site a été installé dans `/opt/ace-website` :

```bash
cd /opt/ace-website
git pull --ff-only
bash deployment/deploy.sh
```

Une reconstruction du frontend est requise pour le nouveau `NEXT_PUBLIC_CTFD_URL`. Se connecter au site avec l’admin puis cliquer sur l’accès au jeu pour administrer CTFd via SSO. Pour les participants, créer/rejoindre une équipe et laisser sa synchronisation se terminer ; se reconnecter au site après un changement d’équipe pour renouveler les informations du JWT.

## 6. Démarrer les épreuves

CTFd fournit les challenges et vérifie les flags ; les pages interactives des épreuves tournent dans un Compose distinct.

```bash
cd /opt/ace-ctf-platform
COMPOSE_PARALLEL_LIMIT=1 docker compose -f docker-compose.challenges.yml build
docker compose -f docker-compose.challenges.yml up -d
curl -I -H 'Host: hamecon-phishing.challenges.vizyondigital.fr' http://127.0.0.1:8081/
```

Les builds peuvent être longs ; surveiller RAM et disque sur le VPS partagé. Les ports 8081/8082 doivent être libres et ne sont pas à ouvrir sur Internet.

Installer une première fois le virtual host puis demander les certificats pour les onze noms, après propagation de `*.challenges` :

```bash
sudo cp deployment/nginx/challenges-vizyondigital.conf /etc/nginx/sites-available/challenges-vizyondigital.conf
sudo ln -s /etc/nginx/sites-available/challenges-vizyondigital.conf /etc/nginx/sites-enabled/challenges-vizyondigital.conf
sudo nginx -t
sudo systemctl reload nginx
sudo certbot --nginx --redirect \
  -d hamecon-phishing.challenges.vizyondigital.fr \
  -d verrouillage-mdp.challenges.vizyondigital.fr \
  -d verification-humaine.challenges.vizyondigital.fr \
  -d test-connaissance.challenges.vizyondigital.fr \
  -d panneau-controle.challenges.vizyondigital.fr \
  -d logs-cryptes.challenges.vizyondigital.fr \
  -d reseau-admin.challenges.vizyondigital.fr \
  -d dsin-dashboard.challenges.vizyondigital.fr \
  -d puzzle-dispositif.challenges.vizyondigital.fr \
  -d localisation-qr.challenges.vizyondigital.fr \
  -d lumen.challenges.vizyondigital.fr
sudo certbot renew --dry-run
```

Les noms sont explicites : cette méthode utilise la validation HTTP et ne demande pas de certificat wildcard DNS-01. Il n’est pas nécessaire d’exposer `challenges.vizyondigital.fr` lui-même comme une page d’accueil.

## 7. Importer les dix challenges dans CTFd

Dans un shell Bash du VPS, saisir le token généré à l’étape 5 sans l’inscrire dans l’historique :

```bash
cd /opt/ace-ctf-platform
read -rsp 'Token API CTFd : ' CTFD_TOKEN
export CTFD_TOKEN
bash deployment/import-challenges.sh
unset CTFD_TOKEN
```

Le script utilise l’image CTFd avec les dépendances Python nécessaires, sans installation Python sur l’hôte. Il importe dix challenges (dont le final IRL), leurs flags et leurs dépendances séquentielles. Le dashboard intermédiaire et LUMEN sont exclus de l’import car ils ne constituent pas des challenges supplémentaires. Vérifier le résultat final et la présentation dans l’interface admin. Un nouvel import met à jour les définitions et recrée leurs flags/indices/tags : le faire sur une base sauvegardée avant une modification en cours d’événement.

## 8. Recette et exploitation

À vérifier sur le VPS : santé HTTPS, connexion SSO admin puis participant, présence des équipes et membres, retrait d’un membre, ouverture des épreuves et fonctionnement LUMEN avec sa clé, résolution d’un challenge et remontée des scores au site. Les scores sont synchronisés périodiquement (30 secondes) ; la synchronisation complète des équipes a aussi un fallback toutes les cinq minutes.

Les dates de `.env` pilotent notamment le verrouillage du classement par le plugin. Vérifier séparément les horaires de compétition dans les paramètres CTFd avant l’événement. Les contenus et références à 2025 restent à confirmer pour la nouvelle édition.

```bash
docker compose logs -f --tail=100 ctfd
docker compose -f docker-compose.challenges.yml logs --tail=100 traefik
docker stats --no-stream
```

| Symptôme | Vérification |
|---|---|
| CTFd ne démarre pas | Valeurs `.env`, santé MariaDB/Redis et logs |
| `/setup` ou `/login` bloqué | Comportement des plugins ACE : utiliser initial_setup puis SSO |
| SSO invalide | Même JWT_SECRET, nouvelle connexion après changement d’équipe et URL publique correcte |
| Équipes non synchronisées | URL API du site et identifiants admin réels ; vérifier les éventuels 429 après trop de connexions répétées |
| Webhook 401 | Même WEBHOOK_SECRET dans les deux projets |
| Épreuve 404 | Host exact, règle Traefik, DNS et certificat du nom concerné |
| Scores absents | Équipe synchronisée, activité du plugin score_sync et visibilité des résultats |

Sauvegarder avant mise à jour : MariaDB, volumes uploads, environnements privés et configurations Nginx. Exemple de sauvegarde SQL :

```bash
umask 077
mkdir -p backups
docker compose exec -T db sh -c 'exec mariadb-dump -u ctfd -p"$MYSQL_PASSWORD" ctfd' > "backups/ctfd-$(date +%Y%m%d-%H%M%S).sql"
```

Pour arrêter sans supprimer les données : `docker compose down` et, séparément, `docker compose -f docker-compose.challenges.yml down`. Ne pas ajouter `-v` pour un arrêt courant.

## 9. Vérifications locales

La recette locale utilise des bases et des secrets de test, distincts de la production. Elle couvre la construction CTFd/épreuves, le démarrage MariaDB/Redis/CTFd, le token API, le webhook signé, le mapping d’équipe, le SSO participant, l’import des dix challenges, la remontée d’un score de test vers le site et les onze routes d’épreuves. Les configurations Nginx ont passé `nginx -t`, et les quatre tests unitaires de configuration ont réussi. Les ressources temporaires de test ont été supprimées.

Les certificats publics, DNS réels, la clé Groq et les parcours complets de résolution doivent être validés sur le VPS.
