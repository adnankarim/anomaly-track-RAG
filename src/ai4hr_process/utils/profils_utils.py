
from bson import ObjectId, Decimal128
from datetime import datetime, date, timedelta
import json
import pandas as pd
import csv

import os
from pathlib import Path

from ai4hr_process.utils.dt_utils import extract_field, clean_value, tri_dates_exp, corrige_date_fin
from ai4hr_process.utils.global_utils import lecture_json
from ai4hr_process.utils.summary_utils import  generate_structured_summaries



# Lecture du fichier des libellés json
here=Path(os.path.dirname(os.path.abspath(__file__)))
fic = lecture_json(here/"translations.json")

# accéder aux libellés en français
fr_libelle = fic['fr-FR']


#****************************************************************************************************
                # FONCTIONS UTILITAIRES POUR EXTRACTION FINALE DES PROFILS CONSULTANTS
#****************************************************************************************************


# EXTRACTION PROFIL SUR LA BASE DU TD : fonction extract_profil
#---------------------------------------------------------------------------------------------------------------------------

def extract_profil(cursor) :
    """
    Extraction des informations du TD par profil
    Définition d'indicateurs par profil
    
    Args:
        cursor : extraction des profils depuis MongoDB
    
    Returns:
        Liste de profils avec les informations extraites et les indicateurs calculés
    """

    profil=[]
    for doc in cursor:
        
        #1 - TITRE : 
        #---------------------------------------------------------------------------------------------------------------------------

        tit1 = doc.get('td_title')
        tit2 = extract_field(doc,'td.technicalDocumentDescriptions.title')
        title = tit1 if tit1 else tit2[0] if tit2 else " "
        
        #2 - langues : extraction MongoDb puis transcription des codes en libellés en français
        #---------------------------------------------------------------------------------------------------------------------------
        
        languages = list(zip(extract_field(doc, 'td.spokenLanguages.locale',uniq=False), extract_field(doc, 'td.spokenLanguages.level',uniq=False)))
        libel_languages = [fr_libelle.get(lang) + ", " + fr_libelle.get(level)
                    if fr_libelle.get(lang) is not None and fr_libelle.get(level) is not None
                    else lang + ", " + level
                    for lang, level in languages]
        
        #3 - Diplômes
        #---------------------------------------------------------------------------------------------------------------------------
        
        diplomas=[]         #liste de tous les diplomes - ecoles - année d'obtention
        schools = []        #liste de toutes les écoles 
        main_diploma=[]     #liste du ou des diplomes principaux - écoles - année d'obtention
        
        degrees = doc.get('td', {}).get('degrees', [])     
        for degree in degrees:    
            year_diplomas = clean_value(degree.get('graduationYear'))        
            school = clean_value(degree.get('other')) or clean_value(degree.get('school'))
            
            degree_descs = degree.get('degreeDescriptions', [])        
            for desc in degree_descs:
                diploma = clean_value(desc.get('diploma'))
                specialities = clean_value(desc.get('speciality') )
                concat = diploma + specialities +  " ; ecole est " + school + " ; date d'obtention en " + str(year_diplomas)

            diplomas.append( concat)
            schools.append(school)

            if degree.get('mainDegree') is True:
                main_diploma.append(concat)
        
        #4 - Certification
        #---------------------------------------------------------------------------------------------------------------------------
        libel_certification =  extract_field(doc,'td.empowerments.designation',uniq=False)
        year_certification = [str(datetime.fromisoformat(date_str).date()) for date_str in extract_field(doc,'td.empowerments.procurementDate',uniq=False)]

        certification = [certif + " - certifié le " + year for certif, year in zip(libel_certification,year_certification) ]
            
        #5 - Domaines d'activité
        #---------------------------------------------------------------------------------------------------------------------------
        domaines = extract_field(doc, 'td.experiences.businessDomainCodes')
        libel_domaines = [fr_libelle.get(code)  
                            if fr_libelle.get(code) is not None else code 
                            for code in domaines]

        
        #6 - Calcul des indicateurs d'expérience avec les dates d'anciennete, et de récence
        #---------------------------------------------------------------------------------------------------------------------------
        date_b = ["1000-01-01T00:00:00.000+00:00" if x is None else x for x in extract_field(doc,'td.experiences.endDate',uniq=False)]  #remplace les dates None par 01/01/1000
        date_fin_init = [datetime.fromisoformat(date_str).date() for date_str in date_b]                                                # met les dates MongoDb au format date
        date_debut_init = [datetime.fromisoformat(date_str).date() for date_str in extract_field(doc,'td.experiences.startDate',uniq=False)]
        id_experience = extract_field(doc,'td.experiences.id',uniq=False)                                                               #identifiant unique de l'expérience

        #Tri par date de début décroissante, des dates de début, de fin et des id d'expérience
        date_debut, date_fin_tri, id_tri = tri_dates_exp(date_debut_init, date_fin_init,id_experience)  #date_debut = date de début triée
        
        #Corriger les dates de fin non renseignées
        date_fin= corrige_date_fin(date_debut, date_fin_tri)    #date_fin = date de fin corrigée i.e None sont remplacées par des dates estimées
        date_fin_str = [str(date) for date in date_fin]

        #Calcul des indicateurs
        duree = [round(((date_f-date_d).days)/365.25,2) for date_f, date_d in zip(date_fin, date_debut)]
        recence = [round(((datetime.now().date()-date_f).days)/365.25,2) for date_f in date_fin]
        nb_an_exp = sum(duree)
        prof_exp ='Junior' if nb_an_exp <1 else 'Junior intermediaire' if nb_an_exp <5 else 'Senior intermédiaire' if nb_an_exp <10 else 'Senior'
        
        
        #7 -  les compétences
        #---------------------------------------------------------------------------------------------------------------------------

        #Groupe de compétences par expérience : skills
        skills1 = extract_field(doc, 'td.experiences.skillCodes',uniq=False) 
        skills2 = extract_field(doc, 'td.experiences.skillKeywordCodes',uniq=False)
        #skills3 = Liste des compétences par expérience
        skills3 = [[label.get('label') for label in exp.get('freeKeywords',[])]
                    for exp in doc.get('td',{}).get('experiences',[])]

        skills = [sk1 + sk2 + sk3 for sk1,sk2, sk3 in zip(skills1, skills2,skills3)]
        
        #libel_skills = Transcription des codes compétences en libellés français
        libel_skills = [[fr_libelle.get(code)  
                            if fr_libelle.get(code) is not None else code 
                            for code in sublist] 
                        for sublist in skills]

        #Liste unique des compétences par indicateurs d'usage de la compétence, de la dernière utilisation en nb d'années et en date
        #calcul des indicateurs
        skills_an_exp = {}      #Usage de la compétence = calcul du nb d'années d'utilisations de la compétence (hors études)
        skills_rec = {}         #récence de la compétence = calcul de la dernière utilisation de la compétence en nb d'années (hors études)
        skills_date = {}        #récence de la compétence = calcul de la dernière utilisation de la compétence en date de fin d'expérience (hors études)
        for idx, (skill_list,id_exp) in enumerate(zip(libel_skills,id_experience)):
            for skill in skill_list:
                index_id = id_tri.index(id_exp)
                if skill not in skills_an_exp :
                    if id_exp in id_tri:
                        skills_an_exp[skill] = duree[index_id]
                        skills_rec[skill] = recence[index_id]
                        skills_date[skill] = date_fin_str[index_id]
                else:
                    skills_an_exp[skill] += duree[index_id]
                    skills_rec[skill] = min(skills_rec[skill],recence[index_id])
                    skills_date[skill] = max(skills_date[skill],date_fin_str[index_id])
        
        #Rassemblement des compétences avec les indicateurs dans un dictionnaire
        skills_recap = {}
        for skill in skills_an_exp.keys():
            skills_recap[skill] = {
                'use_nb_year': round(skills_an_exp[skill],2),
                'last_use_date': skills_date[skill],
                'last_use_nb_year': round(skills_rec[skill],2)
                                    }
        
        #tri des compétences par indicateurs : du plus grand nb d'années d'expériences au plus petit, puis par date de dernière utilisation la plus récente
        skills_recap_sorted = dict(sorted(skills_recap.items(),
                                key=lambda x: ( x[1]['use_nb_year'],                                 # 1er tri : décroissant
                                                datetime.strptime(x[1]['last_use_date'], "%Y-%m-%d")   # 2e tri : décroissant
                                                ), reverse=True))

        #Transformation du dictionnaire en texte
        lines = []
        for skill, info in skills_recap_sorted.items():
            line = (
                f" {skill} : "
                f"{info['use_nb_year']} an(s) d'utilisation, "
                f"dernière utilisation le {info['last_use_date']} "
                f"(il y a {info['last_use_nb_year']} ans)"
            )
            lines.append(line)
            skills_recap_final = [",".join(lines)]
        
        #8 - Description des expériences
        #---------------------------------------------------------------------------------------------------------------------------
        
        # Description par expérience : nom expérience, durée, date de fin et fonction puis descriptif incluant le sujet, le descriptif (activités et tâches) et les résultats
            desc_by_exp = []
            cpteur_exp = 1

            for exp in doc.get('td', {}).get('experiences', []):
                # 1 - infos générales expérience
                nom_entreprise = exp.get('companyName', '')
                id_exp = exp.get('id')

                if id_exp in id_tri:
                    index_id = id_tri.index(id_exp)
                    date_fin_exp = date_fin[index_id]
                    date_debut_exp = date_debut[index_id]
                    date_fin_str = str(date_fin_exp)
                else:
                    continue

                duree = round(((date_fin_exp - date_debut_exp).days) / 365.25, 2)

                phrases_exp = []
                phrases_exp.append(f"Expérience {cpteur_exp} :")


                for descr in exp.get('experienceDescriptions', []):
                    sujet = descr.get('subject', '')
                    position = descr.get('position', '')

                    phrases_exp.append(
                        f"A exercé chez {nom_entreprise} pour une durée de {duree} an(s), "
                        f"en tant que {position}. Expérience terminée le {date_fin_str}. {sujet}."
                    )

                    # 3 - activités
                    for act in descr.get('activities', []):
                        de_act = act.get('description', '')
                        if de_act:
                            phrases_exp.append(de_act)


                        # 4 - tâches
                        for task in act.get('task', []):
                            de_task = task.get('description', '')
                            if de_task:
                                phrases_exp.append(de_task)

                    # 5 - résultats
                    for res in descr.get('results', []):
                        de_res = res.get('description', '')
                        if de_res:
                            phrases_exp.append(de_res)

                # 🔹 UNE SEULE CHAÎNE PAR EXPÉRIENCE
                desc_by_exp.append(" ".join(phrases_exp))
                cpteur_exp +=1


        output = {
            "profil_id" : str(doc.get("_id")),
            "name": doc.get("name"),
            "title" : title,
            "type" : doc.get("type"),
            
            "languages" : " / ".join(libel_languages),
            
            "main_diploma" : " / ".join(main_diploma),
            "diplomas" : " / ".join(diplomas),
            "schools" : " / ".join(schools),
                    
            "certification" : " / ".join(certification),
            
            "domaine" : " / ".join(libel_domaines),

            "date_fin_last_experience" : str(max(date_fin)),
            "experience_last_use_nb_year" : min(recence),

            "nb_experiences" : len(date_fin),
            "nb_year_experiences" : nb_an_exp,
            "profil_experience" : prof_exp,
            

            "nom_entreprise" : " / ".join(extract_field(doc,'td.experiences.companyName')),
            "fonction" : " / ".join(extract_field(doc,'td.experiences.experienceDescriptions.position')),
            
            "skills" : " / ".join(skills_recap_final),

            "experience" : " / ".join(desc_by_exp)
    
                }
        profil.append(output)

    # print(f"\nLe nombre de profils extrait est {len(profil)}\n")

    return profil


def data_structure(input = extract_profil,
                   client : str = None,model_LLM : str = "gpt-4o-mini", 
                   folder_export : str = "./data/dataset_profil", file_export : str = "dataset_profil",
                   ) :

    """
    Constitution du dataset final des profils extraits de MongoDB
    Création de la colonne "SYNTH_PROFIL" par concaténation des champs extraits
    Exportation du dataset au format json, csv et excel
    
    Args:
        input : liste des profils extraits depuis MongoDB et retravaillés
        client : client OpenAI Azure
        model_LLM : modèle LLM à utiliser
        export : chemin et nom du fichier d'exportation (sans extension)
    
    Returns:
        Liste de profils avec les informations extraites et les indicateurs calculés, et les résumés et la synthèse du profil
    """
    df = pd.DataFrame(input)

    df = df.fillna("")

    #Synthèse du profil par concaténation des champs créés
    df['synth_profil'] = (
                        "[TITRE] : " + df['title'] 
                        + "\n[TOTAL_ANS_EXPERIENCES] : " +  df["nb_year_experiences"].astype(str) + " années d'experience" 
                        + "\n[Profil] : " + df['profil_experience'] 
                        + "\n[Langues] : " + df["languages"] 
                        + "\n[Diplomes] : " + df["diplomas"] 
                        + "\n[Certifications] : " + df['certification']
                        + "\n[Domaines] : " + df['domaine']
                        + "\n[Compétences] : " + df["skills"] 
                        + "\n[Experiences] : " + df["experience"]
                )

    # Résumé du profil basée sur la synthèse du profil

    df_resume = generate_structured_summaries(input_df = df,client = client, model_LLM = model_LLM)

    # Exportation données : json, csv, excel
    
    # Création du répertoire s'il n'existe pas
    os.makedirs(folder_export, exist_ok=True)
    export = os.path.join(folder_export,file_export)

    df_resume.to_json(f"{export}.json",orient="records",indent=2,force_ascii=False)
    df_resume.to_csv(f"{export}.csv", index=False,encoding="utf-8")
    df_resume.to_excel(f"{export}.xlsx", index=False)
