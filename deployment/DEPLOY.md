# Déploiement CTFd ACE sur le VPS existant

Suivre [DEPLOIEMENT-VIZYONDIGITAL.md](../DEPLOIEMENT-VIZYONDIGITAL.md).

Le guide couvre les secrets partagés avec ACE Website, les DNS, Nginx/HTTPS, l’initialisation automatique, la génération du token, les épreuves et leur import.

```bash
cp .env.production.example .env
chmod 600 .env
nano .env
bash deployment/deploy.sh
```

CTFd est publié sur `127.0.0.1:8100`, et non sur le port 8000 déjà utilisé par Coolify. Utiliser les virtual hosts Nginx fournis ; les anciens fichiers Apache ne sont pas utilisés pour ce VPS.
