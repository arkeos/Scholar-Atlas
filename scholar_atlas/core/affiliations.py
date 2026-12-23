# -*- coding: utf-8 -*-
"""Extração de afiliações a partir do texto da 1.ª página de um PDF.

Usado quando o artigo não está no OpenAlex, ou quando o OpenAlex não tem
as instituições dos autores. As afiliações encontradas são depois
procuradas no OpenAlex (/institutions), que devolve as coordenadas.
"""
import re
import unicodedata

# Palavras que indicam uma organização, por ordem de preferência: quando
# uma afiliação tem várias partes ("Departamento X, Universidade Y, Porto"),
# escolhe-se a parte com a palavra mais forte (a universidade, não o departamento).
ORG_WORDS = [
    (r'universi', 10), (r'polytechn|politecn|polit[eé]cnico', 9),
    (r'institut|instituto|istituto', 8), (r'college|colegio', 8),
    (r'\bcnrs\b|\binserm\b|\binrae?\b|\bird\b|\bcirad\b|\bifremer\b|\bcsic\b|\bcnr\b|\binesc|\blneg\b|\blnec\b|\bipma\b', 8),
    (r'hospital|hôpital|clinic', 7), (r'academy|academia|acad[eé]mie', 7),
    (r'agency|ag[eê]ncia|ministry|minist[eé]rio|survey', 6),
    (r'cent(er|re)|centro', 5), (r'laborat', 5), (r'museum|museu', 5),
    (r'research|recherche|investiga', 4), (r'school|escola|[eé]cole|faculdade|faculty|facult', 3),
    (r'department|departamento|dept\.?|d[eé]partement', 1),
]
ORG_RE = re.compile('|'.join(p for p, _ in ORG_WORDS), re.I)
STOP_LINE = re.compile(r'^\s*(abstract|resumo|summary|r[eé]sum[eé]|keywords?|palavras|mots[\s-]*cl|introduc|a r t i c l e)',
                       re.I)
EMAIL_RE = re.compile(r'\S+@\S+')


def _score(part):
    best = 0
    for pat, w in ORG_WORDS:
        if re.search(pat, part, re.I):
            best = max(best, w)
    return best


def org_from_affiliation(text):
    """'Dept. of Geography, University of Porto, 4150 Porto, Portugal'
    -> 'University of Porto'"""
    text = EMAIL_RE.sub(' ', text or '')
    text = re.sub(r'^[\s\d*†‡§¶a-z,]{0,6}(?=[A-ZÀ-ÖØ-Þ])', '', text)  # marcas de nota (¹, a, *)
    parts = [p.strip(' .;:()') for p in re.split(r'[,;]|\s[–—-]\s', text)]
    parts = [p for p in parts if len(p) >= 4]
    if not parts:
        return None
    scored = sorted(((_score(p), -k, p) for k, p in enumerate(parts)), reverse=True)
    sc, _, best = scored[0]
    if sc <= 1:  # só "departamento": não chega para identificar a instituição
        return None
    best = re.sub(r'\s+', ' ', best).strip()
    return best if 4 <= len(best) <= 150 else None


def find_affiliations(first_page_text, max_lines=40, limit=10):
    """Devolve a lista (sem repetições) de nomes de organizações encontradas
    entre o título e o resumo da 1.ª página."""
    lines = [l.strip() for l in (first_page_text or '').splitlines()]
    orgs, seen = [], set()
    for line in lines[:max_lines]:
        if STOP_LINE.match(line):
            break
        if not line or not ORG_RE.search(line):
            continue
        low = line.lower()
        if re.search(r'journal|elsevier|springer|©|copyright|received|accepted|'
                     r'press|published|licen[cs]e|https?://|www\.', low):
            continue
        org = org_from_affiliation(line)
        if not org:
            continue
        key = unicodedata.normalize('NFKD', org).encode('ascii', 'ignore').decode().lower()
        if key not in seen:
            seen.add(key)
            orgs.append(org)
        if len(orgs) >= limit:
            break
    return orgs
