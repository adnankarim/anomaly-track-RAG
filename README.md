# 01_SCRIPT — Moteur de Recommandation de Consultants pour les missions DIN

Projet Python de recommandation de consultants basé sur 3 types de recherche (lexicale, vectorielle, hybride), suivi d'un re-ranking basé sur LLM as a judge

Ce projet permet :
	- de choisir n'importe quel mercato (arrêté à début octobre 2025) et voir les profils à étudier
	- de structurer et définir de nouveaux indicateurs pour chaque profil consultant
	- de définir un résumé déterministe sur cette nouvelle base de profil consultant
	- d'effectuer 3 types de recherches pour la partie Retrieval
	- de classer les résultats de recherche via un LLM as a judge et apporter une justification sur le choix de la recommandation
	- de tester deux bases pour le re-ranking des résultats via LLM

---

## Structure du projet à fin février 2026
```
<nom_dossier_perso>/
│
├── data/                          # Dataset du DT re-défini
├── debug/                         # Fichiers de debug temporaires pour les résultats brutes du LLM de re-ranking 
├── prompts/                       # Templates de prompts LLM pour le re-ranking et pour le résumé
│── result/                        # Résultats des scripts de recommandation
│── src/                           # les scripts Python
├── .env                           # Variables d'environnement (non versionné)
├── .gitignore
├── poetry.lock
├── pyproject.toml                 # Dépendances & configuration Poetry
└── README.md


```
---

## Structure du projet à fin février 2026 : détail pour dossier result/

```
<nom_dossier_perso>/
├── result/
│   ├── result_multi_missions_summary/   # Résultats de la recommandation pour plusieurs missions lancées 
│   ├── result_single_mission_summary/   #  Résultats de la recommandation pour une seule mission lancée
│   └── Liste_consultants_sans_TD_11_2025.xlsx   # Fichier information des consultants sans TD du mercato étudiée
```
---

## Structure du projet à fin février 2026 : détail pour dossier src/
```
<nom_dossier_perso>/
├── src/                              # Code source principal
│    └── ai4hr_process/               # nom du projet dans poetry
│		 └── utils/                     # Modules utilitaires partagés
│	       ├── __init__.py
│	       ├── chunk_utils.py         # Découpage de texte en chunks
│	       ├── dt_utils.py            # Fonction d'extraction des DT de MongoDB
│	       ├── global_utils.py        # Fonctions génériques (JSON, env…)
│	       ├── index_filtres_utils.py # Construction des filtres et index de recherche des collections MongoDB
│	       ├── mongo_utils.py         # Connexion et opérations MongoDB
│	       ├── profils_utils.py       # Structuration des profils consultants 
│	       ├── rerank_utils.py        # Re-ranking des résultats
│	       ├── search_utils.py        # Recherche lexicale, vectorielle & hybride
│	       └── summary_utils.py       # Génération de résumés via LLM
│	       └── translations.json      # Libellé des codes MongoDB (pour phase pre process DT)
│
│		 ├── A_pre_process.py           # Étape A : Chargement & nettoyage & structuration des données
│		 ├── B_collection.py            # Étape B : Génération embedding & création des collection & indexation des collections
│		 ├── C_recommandation.py        # Étape C : Moteur de recommandation
│		 ├── D_test_reco.py             # Étape D : Tests & évaluation
│		 ├── run_pre_process.py         # Lancement de l'étape PRE PROCESS (A et B)
│		 ├── run_reco.py                # Lancement RECOMMANDATION (C et D)
│		 └── 10_QA.py                   # Constitution base cible sur existant
│
│    ├── zscaler.py                     # Configuration proxy réseau Zscaler

```

---

## Pipeline principal

```
[Connexion MongoDb] 
      ↓
  A_pre_process.py   →  Extraction DT d'un mercato et Structure DT (inclut résumé LLM)
      ↓
  B_collection.py    →  Génération embeddings & Création Collections MongoDb & Création des Index des collections (de recherche et de filtrage)
      ↓
  C_recommandation.py →  Recherche  + re-ranking
      ↓
  D_test_reco.py     →  Lancement des recommandations sur plusieurs recherches, une ou plusieurs missions, une base de re-ranking
      
      
  10_QA.py           →  Définition des consultants réellement affectés par pilote pour un mercato donné, avec les questions utilisateur
```

---

## Installation

### Prérequis

- Python 3.13+
- [Poetry](https://python-poetry.org/docs/)
- Accès à MongoDB (local ou distant)

### Mise en place

```bash
# Cloner le dépôt
git clone <url-du-repo>
cd <nomdossier>

# Installer les dépendances
poetry install

# Créer un fichier .env
cat .env 
# Éditer .env avec vos clés API et URI MongoDB
```

---

## Configuration (`.env`)

| Variable         | Description                      | Exemple                                |
| ---------------- | -------------------------------- | -------------------------------------- |
| `DB_URI`         | URI de connexion MongoDB         | `'mongodb://AI4HR_Recruiter_User:A...` |
| `DB_NAME`        | Nom de la base de données        | `AI4HR_Recruiter`                      |
| `API_KEY`        | Clé API LLM                      | `sk-...`                               |
| `HF_TOKEN`       | Token pour Sentence Transformers | hf_...                                 |
| `AZURE_ENDPOINT` | lien vers Azure                  | `http://openai ...'                    |

---

## Utilisation

### 1. Pré-traitement des consultants et Création Collections MongoDB

```bash
poetry run pre_process
```

Modifier si nécessaire les éléments dans la partie configuration du script sous src/ai4hr_process/run_pre_process.py

Extraction DT MongoDb, Définition Indicateurs DT, Résumé DT, Création Dataset avec les DT structurés. Puis Création Embedding sur les chunks du Dataset, Création Collections MongoDb, Indexation et définition des filtres des Collections pour la recherche

**Output :**

| Chemin   | Fichier                              | Description                                               |
| -------- | ------------------------------------ | --------------------------------------------------------- |
| ./Data   | Dataset_profil (.json, .csv, .xlsx)  | base profils structuré incluant le résumé                 |
| ./result | Liste_consultants_sans_TD_week_annee | Liste des consultants sans TD renseigné du mercato étudié |


### 2. Recommandation

```bash
poetry run reco
```
Modifier si nécessaire les éléments dans la partie configuration du script sous src/ai4hr_process/run_reco.py


Lance le moteur de recommandation complet  (3 types de recherches + re-ranking avec justification finale) en fonction d'une ou plusieurs missions (questions utilisateurs), d'une base de re-ranking (concat ou summary).

**Output :**

| Chemin  | Fichier                                      | Description                                                                                      |
| ------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| /result | 01_retrieval_by_chunk_typesearch_model.json  | Résultats de la recherche par chunk                                                              |
| /result | 02_retrieval_by_profil_typesearch_model.json | Résultats de la recherche par profil                                                             |
| /result | 03_reco_LLM_typesearch_model.json            | Résultats de la recommandation (re-ranking) par type de recherche                                |
| /result | 04_reco_LLM_mission_typesearch_model.xlsx    | Fichier final de la recommandation regroupant l'ensemble des recherches, l'ensemble des missions |
| /result  | dataset_rerank_typesearch_model.json        | base pour le re-ranking                                                                          |

Selon le test d'une ou plusieurs missions (questions utilisateur), créé le répertoire en automatique:
- /result/result_multi_missions_typererank : pour plusieurs missions testées, 
- /result/result_single_mission_typererank : pour une seule mission testée, 
avec "typererank" correspond à "concat" ou "summary" pour la base du re-ranking.

Chaque fichier a pour extension, créée par défaut :
	- "type_search" : lexical, semantic, hybrid
	- "model" : nom du modèle d'embedding abrégé (par exemple Qwen)
	- "mission" : soit "single_mission" pour une seule question utilisateur, soit "multi_missions" pour plusieurs missions successives (plusieurs questions utilisateurs testés)	



### 3. Lancer un module spécifique

```bash
poetry run A_pre_process
poetry run B_collection
poetry run C_recommandation

poetry run python src/ai4hr_process/10_QA.py
```

---

NB : voir le fichier pyproject.toml où les packages à la racine sont définis dans la partie [project.scripts] pour identifier les lancements de module spécifique

## Modules utilitaires (`src/utils/`)

| Module                   | Rôle                                                                             |
| ------------------------ | -------------------------------------------------------------------------------- |
| `mongo_utils.py`         | Connexion MongoDB, accès aux collections                                         |
| `chunk_utils.py`         | Découpage de texte par profil pour les embeddings                                |
| `dt_utils.py`            | Extraction des DT et fonctions de "nettoyage"                                    |
| `global_utils.py`        | Fonctions génériques (lecture fichier, export)                                   |
| `index_filtres_utils.py` | Définition des index et filtres des collections MongoDb                          |
| `profils_utils.py`       | Structuration des profils consultants et définition indicateurs                  |
| `rerank_utils.py`        | Préparation dataset pour le re-ranking et re-ranking via LLM                     |
| `search_utils.py`        | Recherche lexicale, vectorielle et hybride et normalisation des scores au profil |
| `summary_utils.py`       | Résumé via LLM du profil consultant                                              |

---

## Proxy réseau (Zscaler)

Vérifier le fichier zscaler.py


---

## Libellés des codes des DT

Les libellés des DT sont centralisés dans `translations.json` (FR/EN) et si modification, il doit être positionné dans src/ai4hr_process/utils
Ce fichier a été récupéré de l'application AI4HR existante. 
Il est indispensable dans l'étape de pre-process du DT, et est utilisé dans le script "src_ai4hr_process.utils.profils_utils.py"


---



## Auteur

Hassina TEMMAR - Projet interne — pipeline de recommandation de consultants en inter contrats pour la DIN.
#   a n o m a l y - t r a c k - R A G  
 