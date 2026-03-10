

import json
import os


#---------------------------------------------------------------------------------------------------------------------------------
# " lecture_txt" : fonction pour importer les résultats
#---------------------------------------------------------------------------------------------------------------------------------
def lecture_txt(chemin_fichier) :
    with open(chemin_fichier, 'r',encoding='utf-8') as file:
        return file.read()


#---------------------------------------------------------------------------------------------------------------------------------
# " lecture_json" : fonction pour importer les résultats
#---------------------------------------------------------------------------------------------------------------------------------
def lecture_json(entree) :
    with open(entree, 'r',encoding='utf-8') as file:
        return json.load(file)


#---------------------------------------------------------------------------------------------------------------------------------
# " export_json" : fonction pour exporter les résultats
#---------------------------------------------------------------------------------------------------------------------------------

def export_json(input : str=None,folder_json : str = None, name_json : str = None,source : str = None, model : str = None) :
    "input : données à exporter"
    "name_json : composante 1 (prefixe) du nom du fichier json"
    "source : type de recherche : composante 2 du nom du fichier json"
    "model : modèle utilisé : composante 3 du nom du fichier json"
    
    "exemple : export_json(input = list_reranking, name_json='list_reranking', source='hybrid', model='Qwen')"


    if folder_json is None:
        return

    # Création du répertoire s'il n'existe pas
    os.makedirs(folder_json, exist_ok=True)

    file_path = os.path.join(
        folder_json,
        f"{name_json}_{source}_{model}.json"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(input, f, ensure_ascii=False, indent=3)
