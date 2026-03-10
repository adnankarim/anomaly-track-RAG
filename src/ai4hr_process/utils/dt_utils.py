from bson import ObjectId, Decimal128
from datetime import datetime, date, timedelta




#****************************************************************************************************
                # LES FONCTIONS UTILITAIRES pour les extractions des TD 
#****************************************************************************************************



#1. Fonction utilitaire pour extraire un champ imbriqué en gérant les listes, les dictionnaires, les valeurs
#---------------------------------------------------------------------------------------------------------------------------

ALLOWED_TYPES = (list, int, float, str, bool, ObjectId, Decimal128, datetime, type(None))

def extract_field(data, path, uniq=True,allowed_types=ALLOWED_TYPES):
    """
    Récupère toutes les valeurs imbriquées correspondant au chemin donné,
    même si elles sont dans des listes multiples.
    - data : document MongoDB (dict ou list)
    - path : chemin sous forme de chaîne avec clés séparées par '.'
    - allowed_types : types acceptés comme valeur finale

    ```
    Renvoie les valeurs trouvées dans une liste unique (sans doublons).
    """

    keys = path.split('.')

    def _recurse(current, keys):
        if not keys:
            if isinstance(current, allowed_types):
                return [current]
            return []
        
        key = keys[0]
        rest_keys = keys[1:]
        results = []
        
        #correction pour inclure les valeurs nulles (None) dans les listes
        if isinstance(current, dict):
            # Vérifier si la clé existe vraiment
            if key in current:
                next_current = current[key]
                # IMPORTANT : même si next_current est None, on poursuit
                results.extend(_recurse(next_current, rest_keys))
            else:
                return []  # clé absente → on ignore
        
        elif isinstance(current, list):
            for item in current:
                results.extend(_recurse(item, keys))
        
        return results

    # Récupération brute des valeurs selon le chemin
    values = _recurse(data, keys)

    # Si ce sont des listes imbriquées, on les "aplatit" i.e fait une unique liste
    flat_values = []
    for v in values:
        if isinstance(v, list):
            flat_values.extend(v)
        else:
            flat_values.append(v)

# Suppression des doublons tout en conservant l'ordre
    unique_values = list(dict.fromkeys(flat_values))
    return unique_values if uniq else values


#2. Fonction utilitaire pour mettre une valeur à blanc si None ou [None]
#---------------------------------------------------------------------------------------------------------------------------

def clean_value(value):
    """
    Retourne une chaîne vide si value est None ou [None],
    sinon retourne la valeur telle quelle.
    """
    if value is None or value == [None]:
        return ""
    return value

#3. Fonction de tri des dates de début et de fin d'expériences + de l'id expérience pour corriger les valeurs de date de fin non renseignées
#---------------------------------------------------------------------------------------------------------------------------

def tri_dates_exp(date_deb, date_fin,id_experience):
    #Mettre les dates de début et de fin dans l'ordre décroissant des expériences (la plus récente en premier)
    max_debut = max(date_deb)
    if max_debut != date_deb[0] :
        date_debut_t, date_fin_t, id_t = zip(*sorted(zip(date_deb, date_fin,id_experience), reverse=True))
        date_debut_tri = list(date_debut_t)
        date_fin_tri = list(date_fin_t)
        id_exp_tri = list(id_t)
    else:  
        date_debut_tri = date_deb
        date_fin_tri = date_fin
        id_exp_tri = id_experience
    return date_debut_tri, date_fin_tri,id_exp_tri

#4. Fonction de correction des dates de fin non renseignées (date fictive 1000-01-01)
#---------------------------------------------------------------------------------------------------------------------------

def corrige_date_fin(date_debut_tri, date_fin_tri):
    date_fin_corrige = []
    for i in range(len(date_fin_tri) - 1, -1, -1):
        if date_fin_tri[i] == date(1000, 1, 1):
            if i != 0 :   
                date_fin_tri[i] = date_debut_tri[i - 1] - timedelta(days=1)
            else:
                date_fin_tri[i] = date.today()
        date_fin_corrige.append(date_fin_tri[i])
    date_fin_corrige.reverse()  # comme on a append en parcourant à l’envers, il faut remettre dans l’ordre 
    return date_fin_corrige

