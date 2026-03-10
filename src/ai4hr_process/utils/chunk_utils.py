import pandas as pd
import re
from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer




#1er niveau de chunk pour la colonne SYNTHESE PROFIL : les sections
#---------------------------------------------------------------------------------------------------------------------------

def extract_sections(text):
    sections = {}

    patterns = {
        "profile": r"\[TITRE\][\s\S]*?\[Langues\]",
        "languages" :  r"\[Langues\][\s\S]*?\[Diplomes\]",
        "education": r"\[Diplomes\][\s\S]*?\[Domaines\]",
        "business_domain" : r"\[Domaines\][\s\S]*?\[Compétences\]",
        "skills": r"\[Compétences\][\s\S]*?\[Experiences\]",
        "experiences": r"\[Experiences\][\s\S]*$"
    }

    for key, pattern in patterns.items():
        match = re.search(pattern, text)
        if match:
            sections[key] = match.group(0)

    return sections

#2e niveau de chunk : les sous chunking
#---------------------------------------------------------------------------------------------------------------------------
#tokenizer = choix du modèle de tokenizer

# def token_chunk(tokenizer, text, max_tokens=None, overlap=50):
#     """
#         Chunking robuste basé sur la limite réelle du modèle.
#     """

#     if not text:
#         return []

#     # limite réelle du modèle
#     model_max_len = tokenizer.model_max_length

#     # marge de sécurité pour tokens spéciaux
#     safe_max_len = model_max_len - 20

#     if max_tokens is None or max_tokens > safe_max_len:
#         max_tokens = safe_max_len

#     tokens = tokenizer.encode(text, add_special_tokens=False)

#     chunks = []
#     start = 0

#     while start < len(tokens):
#             end = start + max_tokens
#             chunk_tokens = tokens[start:end]

#             chunk_text = tokenizer.decode(chunk_tokens)
#             chunks.append(chunk_text)

#             start = end - overlap
#             if start < 0:
#                 start = 0

#     return chunks



def token_chunk(tokenizer,text, max_tokens=512, overlap=100):
    tokens = tokenizer.encode(text)
    chunks = []
    start = 0
    while start < len(tokens):
        end = start + max_tokens
        chunk = tokenizer.decode(tokens[start:end])
        chunks.append(chunk)
        start = end - overlap

    return chunks

#2e niveau de chunk : les sous chunking pour les compétences
#---------------------------------------------------------------------------------------------------------------------------

def token_chunk_skills(tokenizer, text, max_tokens=512,overlap=100):
    """
    1 chunk = 1 compétence complète
    (ex: 'Big Data : ... dernière utilisation ...')
    """
    if not text:
        return []

    # split uniquement entre compétences
    parts = [p.strip() for p in re.split(r",\s*(?=[^,]+?\s*:)", text) if p.strip()]
    chunks = []

    for part in parts:
        token_count = len(tokenizer.encode(part,add_special_tokens=False))
        
        # # limite réelle
        # limit = tokenizer.model_max_length - 20
        # if max_tokens is None or max_tokens > limit:
        #     max_tokens = limit

        if token_count <= max_tokens:
            chunks.append(part)
        else:
            # sécurité si une compétence est vraiment trop longue
            chunks.extend(token_chunk(tokenizer, part, max_tokens=max_tokens,overlap = overlap))

    return chunks


#2e niveau de chunk : les sous chunking pour les expériences
#---------------------------------------------------------------------------------------------------------------------------

def split_experiences(exp_text):
    return re.split(r"/\s*Expérience\s+\d+\s*:", exp_text)


#---------------------------------------------------------------------------------------------------------------------------
# FONCTION PRINCIPALE DE CHUNKING
#---------------------------------------------------------------------------------------------------------------------------

def chunk_cv_dataframe(tokenizer, df: pd.DataFrame, text_col: str) -> pd.DataFrame:
    """Découpe un DataFrame de CV en chunks par section et par type."""
    all_rows = []

    for _, row in df.iterrows():
        doc_id = row["profil_id"]
        sections = extract_sections(row[text_col])

        # Découpage standard : profile, languages, education, business_domain
        for sec in ["profile", "languages", "education", "business_domain"]:
            all_rows.extend(
                {"profil_id": doc_id,  "section_dt": sec, "chunk_text": chunk}
                for chunk in token_chunk(tokenizer, sections.get(sec, ""))
            )

        # Compétences
        for i, chunk in enumerate(token_chunk_skills(tokenizer, sections.get("skills", ""), max_tokens=3000), start=1):
            all_rows.append({"profil_id": doc_id, "section_dt": f"skills_chunk{i}", "chunk_text": chunk})

        # Expériences
        for i, exp in enumerate(split_experiences(sections.get("experiences", "")), start=1):
            all_rows.extend(
                {"profil_id": doc_id, "section_dt": f"experience_{i}", "chunk_text": chunk}
                for chunk in token_chunk(tokenizer, exp, max_tokens=3000)
            )

    return pd.DataFrame(all_rows)