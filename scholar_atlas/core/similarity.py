# -*- coding: utf-8 -*-
"""Semelhança temática entre artigos: TF-IDF + semelhança do cosseno.

Implementação em Python puro (sem scikit-learn), suficiente para centenas
ou poucos milhares de artigos.
"""
import math
import re
import unicodedata
from collections import Counter

STOPWORDS = set("""
a about above after again against all also am an and any are as at be because been
before being below between both but by can could did do does doing down during each
few for from further had has have having here how however i if in into is it its itself
just may more most must no nor not now of off on once only or other our out over own
paper per same should since so some study such than that the their them then there
these they this those through thus to too under until up upon use used using very was
we were what when where which while who whom why will with within without would yet
results result based new approach analysis data method methods article research two
one three different also show shows shown present presents proposed propose however
abstract introduction conclusion conclusions keywords journal vol pp doi http https www
org com et al figure fig table copyright elsevier springer wiley published rights reserved
o os as um uma uns umas de do da dos das em no na nos nas por pelo pela pelos pelas para
com sem sob sobre entre ate até que se e é ou mas como mais menos muito muitos muita
muitas este esta estes estas esse essa esses essas aquele aquela isto isso aquilo ao aos
seu sua seus suas nosso nossa ser sao são foi foram era sido ter tem têm tinha ha há
estudo estudos resultados resultado analise análise artigo trabalho metodo método
dados partir atraves através onde quando qual quais cada também tambem ainda assim
resumo palavras chave introducao introdução conclusao conclusão
le les des du au aux et est sont dans avec sur ces cette cet ses leur leurs nous vous
ils elle elles qui dont ainsi afin aussi donc etre être avoir ete été ont peut selon entre
etude étude etudes études resultats résultats donnees données methode méthode resume résumé
mots cles clés travail recherche permet plusieurs
el la los las del y en con para por una uno es que se al lo
""".split())

TOKEN_RE = re.compile(r'[a-z][a-z0-9\-]{2,}')


def strip_accents(s):
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()


_STOP_NORM = set(strip_accents(w) for w in STOPWORDS)


def _norm_token(t):
    t = t.strip('-')
    if len(t) < 3 or t in _STOP_NORM or t.isdigit():
        return None
    # Normalização muito simples de plurais (en/pt)
    if len(t) > 4 and t.endswith('ies'):
        t = t[:-3] + 'y'
    elif len(t) > 4 and t.endswith('s') and not t.endswith('ss'):
        t = t[:-1]
    return t


def tokenize(text, bigrams=True):
    """Palavras e, opcionalmente, expressões de duas palavras seguidas
    (ex.: "land_cover", "ilha_calor"), que distinguem melhor os temas."""
    text = strip_accents((text or '').lower())
    toks = []
    prev, prev_pos = None, -2
    for pos, m in enumerate(TOKEN_RE.finditer(text)):
        t = _norm_token(m.group(0))
        if t is None:
            prev = None
            continue
        toks.append(t)
        if bigrams and prev is not None and pos == prev_pos + 1:
            toks.append(prev + '_' + t)
        prev, prev_pos = t, pos
    return toks


def build_document(article, max_text_chars=4000):
    """Texto usado para comparar artigos. As palavras-chave e os temas
    contam a dobrar; o texto do PDF só é usado se não houver resumo. De um PDF
    ilegível só se conhece o nome do ficheiro, que nada diz sobre o tema."""
    if article.get('ilegivel'):
        return ''
    parts = [article.get('titulo') or '']
    parts.append(article.get('resumo') or '')
    tags = (article.get('palavras_chave') or []) + (article.get('temas') or []) + \
        (article.get('conceitos') or [])
    parts.extend(tags * 2)
    if not article.get('resumo'):
        parts.append((article.get('texto') or '')[:max_text_chars])
    return ' '.join(parts)


def tfidf_vectors(docs):
    tfs = [Counter(tokenize(d)) for d in docs]
    n = len(docs)
    df = Counter()
    for tf in tfs:
        df.update(tf.keys())
    idf = {t: math.log((1.0 + n) / (1.0 + c)) + 1.0 for t, c in df.items()}
    vecs = []
    for tf in tfs:
        v = {t: (1.0 + math.log(c)) * idf[t] for t, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs.append({t: x / norm for t, x in v.items()})
    return vecs


def cosine(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(t, 0.0) for t, x in a.items())


def top_terms(vec, k=6):
    return [t.replace('_', ' ') for t, _ in sorted(vec.items(), key=lambda kv: -kv[1])[:k]]


def _unit(v):
    norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
    return {k: x / norm for k, x in v.items()}


# Peso do perfil temático do OpenAlex na semelhança final (o resto é TF-IDF)
TOPIC_WEIGHT = 0.35


def similarity_edges(articles, threshold=0.15, top_k=0, check=None):
    """Devolve (arestas, termos) em que arestas é uma lista de
    (i, j, semelhança, termos_comuns) com i < j, e termos é a lista dos
    termos mais característicos de cada artigo.

    top_k > 0 mantém, para cada artigo, apenas as k ligações mais fortes
    (útil para coleções grandes, para o grafo não ficar ilegível)."""
    docs = [build_document(a) for a in articles]
    vecs = tfidf_vectors(docs)
    terms = [top_terms(v) for v in vecs]
    # Perfis temáticos do OpenAlex: comparam artigos mesmo em línguas diferentes
    profiles = [_unit(a.get('perfil_tematico') or {}) if a.get('perfil_tematico') else None
                for a in articles]
    edges = []
    n = len(vecs)
    for i in range(n):
        if check is not None:  # permite cancelar em coleções grandes
            check()
        for j in range(i + 1, n):
            s = cosine(vecs[i], vecs[j])
            if profiles[i] and profiles[j]:
                s = (1 - TOPIC_WEIGHT) * s + TOPIC_WEIGHT * cosine(profiles[i], profiles[j])
            if s >= threshold:
                common = sorted(set(vecs[i]) & set(vecs[j]),
                                key=lambda t: -(vecs[i][t] * vecs[j][t]))[:5]
                edges.append((i, j, round(s, 4), [t.replace('_', ' ') for t in common]))
    if top_k and top_k > 0:
        keep = set()
        by_node = {}
        for e in edges:
            by_node.setdefault(e[0], []).append(e)
            by_node.setdefault(e[1], []).append(e)
        for lst in by_node.values():
            for e in sorted(lst, key=lambda e: -e[2])[:top_k]:
                keep.add((e[0], e[1]))
        edges = [e for e in edges if (e[0], e[1]) in keep]
    return edges, terms, vecs
