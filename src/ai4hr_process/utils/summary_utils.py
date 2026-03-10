from ai4hr_process.utils.global_utils import export_json, lecture_json,lecture_txt
from ai4hr_process.utils.mongo_utils import get_database
from openai import AzureOpenAI
from tqdm import tqdm

from typing import List, Dict,Tuple
import pandas as pd
import re


def prompt_summary(fic_system_prompt : str = None, 
           fic_user_prompt : str = None,
           input_profil : list = None ) -> Tuple[str, str]:
    """
    Définition du prompt pour le re-ranking des profils sur la base de fichiers txt de template de prompt.
    
    Args:
        fic_system_prompt : nom du fichier txt contenant le prompt système
        fic_user_prompt : nom du fichier txt contenant le prompt utilisateur
        input_profil : liste des profils à re-ranker (issu du tmt de préparation des données pour le re-ranking)
    
    Returns:
        2 prompts : un prompt système et un prompt utilisateur
    """
    
    # Prompt système
    system_prompt = ( (lecture_txt(f"prompts/{fic_system_prompt}")))

    # Prompt utilisateur
    #1-le template du prompt utilisateur
    user_prompt_template = (lecture_txt(f"prompts/{fic_user_prompt}"))

    #2- Remplissage de la variable profils_section
    profile_text = f""" texte_profil:  \"\"\"{input_profil.get("synth_profil")}  \"\"\" """


    #4- Remplissage du prompt utilisateur avec les variables
    user_prompt = user_prompt_template.format(
        profile_text = profile_text
    )
    
    return system_prompt, user_prompt

def generate_structured_summaries(input_df: pd.DataFrame,client : str = None, model_LLM : str = "gpt-4o-mini") -> pd.DataFrame:
    
    df = input_df

    if "synth_profil" not in df.columns:
        raise ValueError("Colonne 'synth_profil' absente du fichier.")

    resumes = []
    total_profils = len(df)
    for idx,row in tqdm(df.iterrows(), total = total_profils, desc="Génération des résumés", unit = "profil"):

        #définition du profil à résumer
        texte_profil = row["synth_profil"]
        if pd.isna(texte_profil) or not str(texte_profil).strip():
            resumes.append(None)
            continue

        #Définition des prompts
        system_prompt, user_prompt = prompt_summary(fic_system_prompt="system_prompt_summary.txt",fic_user_prompt="user_prompt_summary.txt",
                                            input_profil={"synth_profil": texte_profil})
        # Appel LLM pour résumer
        response = client.chat.completions.create(model= model_LLM,
                                                  messages=[ {"role": "system", "content": system_prompt},
                                                             {"role": "user", "content": user_prompt} ],
                                                  temperature=0.2,
                                                  max_tokens=4000 )
        # Récupération réponse LLM
        summary = response.choices[0].message.content.strip()

        # Nettoyage de la réponse
        summary_LLM = re.sub(r"<\s*/?\s*REPONSE\s*>", "", summary, flags=re.IGNORECASE).strip()
        resumes.append(summary_LLM)

    df = df.copy()
    df["summary"] = resumes
    return df