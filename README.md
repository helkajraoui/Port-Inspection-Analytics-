
# Port Inspection Analytics — Maroc

**Projet portfolio de Data Analytics / Analytics Engineering**  
**Stack : MySQL 8 · Python · pandas · Tableau**  
**Langue du tableau de bord : français**

## 1. Objectif métier

Construire une chaîne de traitement pour analyser un flux de contrôle des marchandises importées au Maroc :
1. réception des nouveaux dossiers par une API Python ;
2. enregistrement immédiat des données brutes dans MySQL (`staging_records`) ;
3. nettoyage, validation et structuration avec Python/pandas ;
4. alimentation des tables analytiques MySQL ;
5. exposition de vues SQL prêtes pour Tableau ;
6. visualisation des volumes, statuts, produits, transitaires, laboratoires, inspecteurs et opérations MEC.

Le projet est conçu comme une démonstration technique. **Toutes les lignes fournies dans `data/` sont synthétiques** : elles ne représentent pas des inspections réelles et ne contiennent pas les noms réels de personnes ou d'entreprises.

## 2. Périmètre et nomenclature

### Zones / bureaux

| Code bureau | Libellé utilisé |
|---:|---|
| 411 | Tanger Med |
| 401 | Tanger |
| 602 | Nador |
| 309 | Casaport |
| 300 | Casa |
| 301 | Casa Aéroport |

### Laboratoires

ACLAB, CERIMME, CETEMCO, CETIEV, CMTC, CTIBA, CTPC, CTTH, ESITH, LABOMETAL, LPEE, SGS, TEXAD, TTEC.

### Données générées

| Dataset | Volume | Grain |
|---|---:|---|
| Inspections | 5 995 lignes | 1 ligne par N° DUM |
| MEC | 826 lignes | 1 ligne par dossier MEC |

Les volumes reprennent l'ordre de grandeur des deux onglets détaillés du fichier de référence. Les lignes ont été générées artificiellement pour la démonstration.

## 3. Architecture

```text
Client / formulaire / système amont
              |
              v
      API Python FastAPI
       POST /api/inspections
       POST /api/mec
              |
              v
    MySQL : staging_records
       (payload JSON brut)
              |
              v
     Python + pandas ETL
   validation / nettoyage /
   standardisation / qualité
              |
       +------+------+
       |             |
       v             v
 fact_inspections  fact_mec
       |             |
       +------+------+
              |
              v
     Vues analytiques SQL
              |
              v
       Tableau Desktop
     Dashboard en français
```

**À noter :** l'API enregistre immédiatement les données dans MySQL, dans la table de staging. Après l'enregistrement dans `staging_records`, l'API déclenche le pipeline pandas en tâche de fond via FastAPI `BackgroundTasks`. Le traitement peut aussi être lancé manuellement avec `python python/pipeline.py` pour retraiter un lot ou exécuter une maintenance.

## 4. Structure du projet

```text
port_inspection_analytics/
├── api/
│   └── main.py
├── data/
│   ├── demo_inspections.jsonl
│   └── demo_mec.jsonl
├── python/
│   ├── load_demo_data.py
│   └── pipeline.py
├── sql/
│   └── 01_schema.sql
├── tableau/
│   └── TABLEAU_DASHBOARD_FR.md
├── docs/
├── .env.example
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## 5. Modèle de données MySQL

### `staging_records` — réception des données

| Champ | Type | Description |
|---|---|---|
| staging_id | BIGINT | Identifiant technique |
| record_type | ENUM | INSPECTION ou MEC |
| payload | JSON | Données reçues du client |
| source_label | VARCHAR | CLIENT_API ou SYNTHETIC_DEMO |
| processing_status | ENUM | PENDING / PROCESSED / ERROR |
| created_at | TIMESTAMP | Date d'arrivée |
| processed_at | TIMESTAMP | Date de traitement |

### `fact_inspections` — faits de contrôle

| Champ | Description |
|---|---|
| inspection_id | Identifiant technique |
| dum_number | Numéro DUM, unique |
| bureau_code | Code du bureau / zone |
| sci_date, received_date | Dates SCI et réception |
| transitaire | Transitaire |
| product_1, product_2, product_3 | Produits associés au dossier |
| status | Statut du contrôle |
| first_inspection_date, last_inspection_date | Dates de première et dernière inspection |
| sampling | Prélèvement Oui / Non |
| laboratory_1, laboratory_2, laboratory_3 | Laboratoires associés |
| inspector | Inspecteur |
| zone | Zone opérationnelle |
| comments | Commentaires |
| source_label | Origine des données |

### `fact_mec` — suivi MEC

Contient le numéro DUM, le bureau, les dates SCI/réception/opération, le transitaire, l'adresse, la région, le statut opérationnel, le prélèvement, le laboratoire, l'inspecteur, la réalisation MEC, le PV, l'agent MCI et les commentaires.

### `data_quality_log` — anomalies détectées

Enregistre les problèmes détectés par le pipeline : N° DUM absent, code zone inconnu, laboratoire incohérent avec l'indicateur de prélèvement, ordre de dates incohérent ou erreur de lecture du payload.

### Dimensions

- `dim_zone` : référentiel des six codes de zone.
- `dim_laboratory` : référentiel des quatorze laboratoires.

## 6. Exemples de tables SQL

### Exemple A — volumes par zone

```sql
SELECT z.zone_name, COUNT(*) AS nb_dossiers
FROM fact_inspections i
JOIN dim_zone z ON z.bureau_code = i.bureau_code
GROUP BY z.zone_name
ORDER BY nb_dossiers DESC;
```

### Exemple B — produit × port

```sql
SELECT zone_name, product_name, nb_dossiers
FROM v_tableau_produit_port
ORDER BY zone_name, nb_dossiers DESC;
```

### Exemple C — prélèvements par laboratoire

```sql
SELECT laboratory_name, nb_dossiers_preleves
FROM v_tableau_laboratoire
ORDER BY nb_dossiers_preleves DESC;
```

### Exemple D — transitaire × produit

```sql
SELECT transitaire, product_name, nb_dossiers
FROM v_tableau_transitaire_produit
ORDER BY nb_dossiers DESC
LIMIT 20;
```

### Exemple E — traçabilité par inspecteur

```sql
SELECT inspector, zone_name, nb_dossiers, nb_termines, nb_prelevements
FROM v_tableau_inspecteur
ORDER BY nb_dossiers DESC;
```

### Exemple F — délai moyen de prise en charge

```sql
SELECT zone_name, ROUND(AVG(delai_prise_en_charge_jours), 1) AS delai_moyen_jours
FROM v_tableau_inspections
WHERE delai_prise_en_charge_jours >= 0
GROUP BY zone_name
ORDER BY delai_moyen_jours DESC;
```

## 7. Installation locale

Prérequis : Docker Desktop, Python 3.10+, Tableau Desktop ou Tableau Public (avec connecteur MySQL approprié).

```bash
# 1. Démarrer MySQL
docker compose up -d

# 2. Installer les dépendances Python
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
pip install -r requirements.txt

# 3. Configurer la connexion
# Copier .env.example vers .env et adapter DB_URL.
# Exemple : mysql+pymysql://pca_user:pca_change_me@localhost:3306/port_inspection_analytics?charset=utf8mb4

# 4. Charger les données synthétiques dans le staging MySQL
python python/load_demo_data.py

# 5. Exécuter le traitement pandas
python python/pipeline.py
```

## 8. Démarrer l'API d'ajout client

```bash
uvicorn api.main:app --reload --port 8000
```

Documentation interactive : `http://127.0.0.1:8000/docs`

### Exemple d'ajout d'une inspection

```bash
curl -X POST "http://127.0.0.1:8000/api/inspections" \
-H "Content-Type: application/json" \
-d '{
  "dum_number": "DEMO-2026-000001",
  "bureau_code": 411,
  "sci_date": "2026-12-01",
  "received_date": "2026-12-02",
  "transitaire": "TRANSITAIRE DEMO",
  "product_1": "TEXTILE",
  "status": "Completed",
  "sampling": "Oui",
  "laboratory_1": "ACLAB",
  "inspector": "Inspecteur 01"
}'
```

Réponse attendue : un identifiant `staging_id`. Le dossier est d'abord stocké dans `staging_records`, puis la tâche de fond pandas le valide et l'intègre dans `fact_inspections`. Le traitement peut être vérifié en consultant `processing_status`.

### Exemple d'ajout MEC

```bash
curl -X POST "http://127.0.0.1:8000/api/mec" \
-H "Content-Type: application/json" \
-d '{
  "dum_number": "DEMO-MEC-2026-000001",
  "bureau_code": 309,
  "sci_date": "2026-12-01",
  "received_date": "2026-12-02",
  "transitaire": "TRANSITAIRE DEMO",
  "ops_status": "Completed",
  "operation_date": "2026-12-04",
  "mec_done": "Oui",
  "inspector": "Inspecteur 02"
}'
```

## 9. Connexion Tableau et visualisations

Dans Tableau : **Connecter → MySQL**, saisir serveur, port, base et identifiants. Utiliser les vues `v_tableau_*` comme sources. Le document `tableau/TABLEAU_DASHBOARD_FR.md` détaille les six pages, filtres et calculs Tableau.

Pages :
1. Vue générale — Contrôle des marchandises
2. Analyse Produit × Port
3. Transitaires × Produits
4. Prélèvements par laboratoire
5. Traçabilité par inspecteur
6. Suivi MEC

Les vues sont prêtes pour Tableau ; le classeur visuel `.twb` doit être construit et enregistré depuis Tableau Desktop, une fois la connexion MySQL configurée. Ce dépôt ne prétend pas fournir un classeur Tableau natif non testé.

## 10. Contrôles qualité et limites

- Validation du numéro DUM et des codes de zone.
- Nettoyage des chaînes vides et valeurs nulles.
- Conversion des dates avec `pandas.to_datetime`.
- Détection de certaines incohérences entre prélèvement et laboratoire.
- Détection de dates de réception antérieures à la date SCI.
- Journalisation dans `data_quality_log`.

**Limites de cette version :**
- Les données de démonstration sont synthétiques.
- Les statuts et règles métier doivent être validés avec le propriétaire du processus avant un usage opérationnel.
- Les identifiants d'inspecteurs et transitaires de démonstration sont fictifs.
- Les contrôles qualité sont des alertes ; ils ne remplacent pas une validation métier.
- L'API doit être sécurisée avant exposition : authentification, HTTPS, validation stricte, journalisation et gestion des rôles.
- Pour un usage multi-utilisateur en production, ajouter une stratégie de déduplication métier, reprise sur erreur et orchestration automatique du pipeline.

## 11. Résultat attendu

À la fin de l'installation :
- MySQL contient les tables métier et les vues analytiques ;
- les 5 995 dossiers d'inspection et 826 dossiers MEC synthétiques sont intégrés ;
- les nouveaux dossiers clients sont reçus dans MySQL via l'API ;
- l'API déclenche le traitement pandas en tâche de fond ;
- pandas nettoie et alimente les tables de faits ;
- Tableau exploite les vues SQL pour un dashboard entièrement en français.
