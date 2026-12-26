# -*- coding: utf-8 -*-
"""Orquestra todo o processamento, sem depender do QGIS:

  pasta de PDFs -> metadados (PDF + OpenAlex) -> instituições georreferenciadas
  -> semelhança temática entre artigos -> ligações entre instituições
"""
import itertools
from collections import Counter
import math
import os
import re

from ..i18n import decimal, tn, tr
from .pdf_extract import extract_pdf
from .affiliations import org_from_affiliation
from .openalex import (Canceled, OpenAlexClient, OpenAlexError, OpenAlexOffline,
                       parse_work, short_id, title_similarity)
from . import graph
from .similarity import similarity_edges


__all__ = ['Canceled', 'run', 'find_pdfs', 'iter_pdfs', 'state_text', 'great_circle', 'curved_line']


# Códigos do estado de cada PDF (o texto mostrado vem de state_text)
ST_DOI, ST_TITLE, ST_PDF_AFF, ST_NOT_FOUND = 'doi', 'titulo', 'afil_pdf', 'nao_encontrado'
ST_UNREADABLE, ST_DUPLICATE, ST_TEXT_ONLY = 'ilegivel', 'duplicado', 'so_texto'
ST_OFF_MAP, ST_MISMATCH, ST_NO_ANSWER = 'fora_mapa', 'titulo_diferente', 'sem_resposta'

# Estados que o utilizador deve ver. ST_TEXT_ONLY fica de fora: só acontece com
# o OpenAlex desligado, e aí é o resultado esperado.
ATTENTION = {ST_TITLE, ST_PDF_AFF, ST_NOT_FOUND, ST_UNREADABLE, ST_OFF_MAP, ST_MISMATCH,
             ST_NO_ANSWER}


def state_text(code):
    return {ST_DOI: tr('Identificado pelo DOI'),
            ST_TITLE: tr('Identificado pelo título: confirme'),
            ST_PDF_AFF: tr('Afiliações lidas do PDF: confirme'),
            ST_NOT_FOUND: tr('Não encontrado no OpenAlex'),
            ST_UNREADABLE: tr('PDF ilegível'),
            ST_DUPLICATE: tr('Duplicado (ignorado)'),
            ST_TEXT_ONLY: tr('Só texto do PDF'),
            ST_OFF_MAP: tr('Fora do mapa'),
            ST_MISMATCH: tr('DOI com outro título: confirme'),
            ST_NO_ANSWER: tr('Sem resposta do OpenAlex')}[code]


def _title_candidates(info, path):
    """Títulos a tentar no OpenAlex, do mais para o menos provável."""
    cands = list(info.get('titulos_candidatos') or [])
    stem = re.sub(r'[_\-]+', ' ', os.path.splitext(os.path.basename(path))[0]).strip()
    # Nomes de ficheiro do tipo "Autor 2020 - Título do artigo"
    stem = re.sub(r'^\S+\s+(et al\.?\s+)?(19|20)\d\d\s+', '', stem)
    if len(stem.split()) >= 4 and stem not in cands:
        cands.append(stem)
    return cands[:4]


def _plain(text):
    return ' '.join(re.findall(r'\w+', (text or '').lower()))


def _title_in_pdf(title, info, path):
    """True se o título do OpenAlex parece ser o deste PDF: está no início do
    texto ou é parecido com um dos títulos possíveis. Os metadados trazem
    muitas vezes um título que não é o do artigo, e por isso não bastam."""
    plain = _plain(title)
    if not plain or plain in _plain((info.get('texto') or '')[:800]):
        return True
    return any(title_similarity(c, title) >= 0.25 for c in _title_candidates(info, path))


def _fill_affiliations(client, art, pdf_affs):
    """Completa as instituições em falta de um artigo. Devolve a origem usada
    ('texto' = afiliações em texto do OpenAlex, 'pdf' = 1.ª página) ou None."""
    found = {}

    def resolve(text):
        org = org_from_affiliation(text)
        if not org:
            return None
        if org not in found:
            rec = client.search_institution(org)
            found[org] = None if not rec else {
                'id': short_id(rec.get('id')), 'nome': rec.get('display_name'),
                'ror': rec.get('ror'), 'pais': rec.get('country_code')}
        return found[org]

    origin = None
    for au in art['autores']:
        if not au['instituicoes'] and au.get('afiliacoes_texto'):
            for t in au['afiliacoes_texto'][:3]:
                inst = resolve(t)
                if inst and inst['id'] not in {i['id'] for i in au['instituicoes']}:
                    au['instituicoes'].append(inst)
                    origin = 'texto'
    if not any(au['instituicoes'] for au in art['autores']) and pdf_affs:
        insts = []
        for org in pdf_affs:
            inst = resolve(org)
            if inst and inst['id'] not in {i['id'] for i in insts}:
                insts.append(inst)
        if insts:
            art['autores'].append({'nome': tr('Autores (afiliações lidas no PDF)'),
                                   'id': 'pdf:' + art['ficheiro'], 'instituicoes': insts,
                                   'afiliacoes_texto': pdf_affs})
            origin = 'pdf'
    return origin


def _community_label(vec_sum, k=3):
    """Rótulo legível de uma comunidade: os termos mais fortes, preferindo
    expressões ("remote sensing") às palavras soltas que as compõem."""
    scores = {t: v * (1.6 if '_' in t else 1.0) for t, v in vec_sum.items()}
    chosen = []
    for t, _ in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0])):
        parts = t.split('_')
        if len(parts) > 1:
            if any(set(parts) & set(c.split('_')) for c in chosen if '_' in c):
                continue
            chosen = [c for c in chosen if c not in parts]
        elif any(t in c.split('_') for c in chosen):
            continue
        chosen.append(t)
        if len(chosen) >= k:
            break
    return ', '.join(c.replace('_', ' ') for c in chosen)


def _graph_metrics(articles, edges, vecs, insts, links, check=None):
    """Centralidade e comunidades, guardadas como atributos.

    Artigos: grafo de semelhança temática -> comunidade temática (Louvain),
    com um rótulo feito dos termos mais característicos.
    Instituições: grafo das ligações -> grau, força, intermediação,
    comunidade de rede, e tema dominante (comunidade temática mais
    frequente entre os seus artigos)."""
    a_adj = graph.adjacency(range(len(articles)), [(i, j, s) for i, j, s, _ in edges])
    a_part = graph.renumber(graph.louvain(a_adj), a_adj)
    a_deg, a_str = graph.degree(a_adj), graph.strength(a_adj)
    a_btw = graph.betweenness(a_adj, check=check)
    members = {}
    for k, art in enumerate(articles):
        art['comunidade'] = a_part[k]
        art['grau'] = a_deg[k]
        art['forca'] = round(a_str[k], 4)
        art['intermediacao'] = round(a_btw[k], 5)
        members.setdefault(a_part[k], []).append(k)
    labels = {0: tr('Sem ligações temáticas')}
    for c, ms in members.items():
        if c == 0:
            continue
        agg = Counter()
        for k in ms:
            agg.update(vecs[k])
        labels[c] = _community_label(agg)
    for art in articles:
        art['tema_rotulo'] = labels[art['comunidade']]

    i_adj = graph.adjacency(list(insts), [(l['origem'], l['destino'], l['peso']) for l in links])
    i_part = graph.renumber(graph.louvain(i_adj), i_adj)
    i_deg, i_str = graph.degree(i_adj), graph.strength(i_adj)
    i_btw = graph.betweenness(i_adj, check=check)
    for iid, rec in insts.items():
        rec['grau'] = i_deg[iid]
        rec['forca'] = round(i_str[iid], 4)
        rec['intermediacao'] = round(i_btw[iid], 5)
        rec['comunidade_rede'] = i_part[iid]
        cnt = Counter(articles[k]['comunidade'] for k in rec['artigos']
                      if articles[k]['comunidade'])
        if cnt:
            tema = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        else:
            tema = 0
        rec['tema'] = tema
        rec['tema_rotulo'] = labels[tema]
    return labels


def _flag_off_map(articles, art_files, insts, geo_failed):
    """Assinala na tabela os artigos identificados que não chegam ao mapa e
    as instituições sem coordenadas dos que chegam só em parte."""
    for art, f in zip(articles, art_files):
        if f['estado'] not in (ST_DOI, ST_TITLE, ST_PDF_AFF, ST_MISMATCH):
            continue
        ids = {i['id'] for au in art['autores'] for i in au['instituicoes']}
        missing = sorted(insts[i]['nome'] or i for i in ids
                         if insts[i]['lat'] is None or insts[i]['lon'] is None)
        if not ids:
            why = tr('sem instituições conhecidas')
        elif geo_failed:
            why = tr('não foi possível obter as coordenadas das instituições')
        elif missing:
            why = tr('sem coordenadas: %s') % ', '.join(missing)
        else:
            continue
        # A causa vem primeiro, para se ver mesmo com a coluna estreita
        f['detalhe'] = '%s; %s' % (why, f['detalhe'])
        # Os que já pedem confirmação mantêm esse estado
        if len(missing) == len(ids) and f['estado'] == ST_DOI:
            f['estado'] = ST_OFF_MAP


def iter_pdfs(folder, recursive=True):
    """Percorre os PDFs da pasta um a um. Devolve também None por cada pasta
    visitada, para quem precise de limitar o tempo (ver a contagem na janela)."""
    if recursive:
        for root, dirs, files in os.walk(folder):
            dirs.sort()
            yield None
            for f in sorted(files):
                if f.lower().endswith('.pdf'):
                    yield os.path.join(root, f)
    else:
        for f in sorted(os.listdir(folder)):
            p = os.path.join(folder, f)
            if f.lower().endswith('.pdf') and os.path.isfile(p):
                yield p


def find_pdfs(folder, recursive=True):
    return [p for p in iter_pdfs(folder, recursive) if p]


def great_circle(lon1, lat1, lon2, lat2, segments=32):
    """Pontos ao longo do círculo máximo entre dois pontos (graus)."""
    if (lon1, lat1) == (lon2, lat2):
        return [(lon1, lat1), (lon2, lat2)]
    p1, l1, p2, l2 = map(math.radians, (lat1, lon1, lat2, lon2))
    d = 2 * math.asin(math.sqrt(math.sin((p2 - p1) / 2) ** 2 +
                                math.cos(p1) * math.cos(p2) * math.sin((l2 - l1) / 2) ** 2))
    if d < 1e-9:
        return [(lon1, lat1), (lon2, lat2)]
    # Ligações curtas (< ~200 km) ficam como segmentos retos
    if d < 0.03:
        return [(lon1, lat1), (lon2, lat2)]
    pts = []
    prev_lon = None
    for k in range(segments + 1):
        f = k / float(segments)
        a = math.sin((1 - f) * d) / math.sin(d)
        b = math.sin(f * d) / math.sin(d)
        x = a * math.cos(p1) * math.cos(l1) + b * math.cos(p2) * math.cos(l2)
        y = a * math.cos(p1) * math.sin(l1) + b * math.cos(p2) * math.sin(l2)
        z = a * math.sin(p1) + b * math.sin(p2)
        lat = math.degrees(math.atan2(z, math.sqrt(x * x + y * y)))
        lon = math.degrees(math.atan2(y, x))
        # Mantém a linha contínua ao cruzar o antimeridiano
        if prev_lon is not None:
            while lon - prev_lon > 180:
                lon -= 360
            while lon - prev_lon < -180:
                lon += 360
        prev_lon = lon
        pts.append((lon, lat))
    return pts


def curved_line(lon1, lat1, lon2, lat2, bend=0.15, segments=24):
    """Linha em arco entre duas instituições: segue o círculo máximo e é
    depois encurvada para o lado esquerdo (no sentido origem -> destino), para
    que ligações sobrepostas se distingam e a direção do arco seja estável."""
    pts = great_circle(lon1, lat1, lon2, lat2, segments)
    if len(pts) == 2:  # ligação curta: densifica a reta
        # (pelo lado mais curto, mesmo que atravesse o antimeridiano)
        if lon2 - lon1 > 180:
            lon2 -= 360
        elif lon2 - lon1 < -180:
            lon2 += 360
        pts = [(lon1 + (lon2 - lon1) * k / float(segments),
                lat1 + (lat2 - lat1) * k / float(segments)) for k in range(segments + 1)]
    if bend <= 0 or (lon1, lat1) == (lon2, lat2):
        return pts
    c = math.cos(math.radians((lat1 + lat2) / 2.0)) or 1e-6
    dx, dy = (pts[-1][0] - pts[0][0]) * c, pts[-1][1] - pts[0][1]
    length = math.hypot(dx, dy)
    if length == 0:
        return pts
    px, py = -dy / length, dx / length
    n = len(pts) - 1
    out = []
    for k, (x, y) in enumerate(pts):
        off = bend * length * math.sin(math.pi * k / float(n))
        out.append((x + px * off / c, max(-89.9, min(89.9, y + py * off))))
    return out


def run(folder, recursive=True, use_openalex=True, client=None, mailto=None,
        api_key=None, cache_path=None, threshold=0.15, top_k=0, min_weight=0.2,
        progress=None, log=None, is_canceled=None, extractor=extract_pdf, status=None):
    """Executa o processamento completo e devolve um dicionário com:

    artigos       lista de artigos (dicionários)
    instituicoes  {id: {nome, ror, pais, tipo, lat, lon, cidade, artigos, autores}}
    arestas       lista de (i, j, semelhança, termos_comuns) entre artigos
    ligacoes      lista de ligações entre instituições
                  (min_weight: quota mínima; cada artigo reparte 1 ponto pelas
                  suas instituições, ver _run)
    resumo        contagens para o relatório final
    ficheiros     estado de cada PDF: [{ficheiro, caminho, estado, titulo, detalhe}]
    """
    progress = progress or (lambda p: None)
    status = status or (lambda m: None)
    log = log or (lambda m: None)
    is_canceled = is_canceled or (lambda: False)

    def check():
        if is_canceled():
            raise Canceled()

    pdfs = []
    for pdf in iter_pdfs(folder, recursive):
        check()
        if pdf:
            pdfs.append(pdf)
    log(tn('%d PDF encontrado.', '%d PDFs encontrados.', len(pdfs)) + ' ' + folder)
    if not pdfs:
        return {'artigos': [], 'instituicoes': {}, 'arestas': [], 'ligacoes': [],
                'resumo': {'pdfs': 0}, 'ficheiros': []}

    if use_openalex and client is None:
        client = OpenAlexClient(mailto=mailto, api_key=api_key,
                                cache_path=cache_path, log=log, is_canceled=is_canceled)

    try:
        return _run(folder, pdfs, use_openalex, client, threshold, top_k, min_weight,
                    progress, log, check, extractor, status)
    finally:
        # Grava a cache mesmo em caso de cancelamento ou erro, para não repetir
        # os pedidos já feitos na próxima análise.
        if client is not None:
            client.save_cache()


def _run(folder, pdfs, use_openalex, client, threshold, top_k, min_weight,
         progress, log, check, extractor, status):
    stats = {'pdfs': len(pdfs), 'com_doi': 0, 'por_doi': 0, 'por_titulo': 0,
             'so_pdf': 0, 'duplicados': 0, 'erros_leitura': 0, 'erros_rede': 0}
    articles = []
    files = []
    art_files = []  # entrada de files correspondente a cada artigo
    seen = {}
    failures = 0  # erros seguidos do OpenAlex
    error_kind = None  # causa a explicar: uma chave recusada diz mais do que a rede

    def network_error(e):
        """Conta o erro. Ao fim de 3 seguidos (ou logo, se a chave foi recusada
        ou o limite se esgotou) passa a usar só as respostas já em cache, para
        não esperar por cada um dos artigos restantes."""
        nonlocal failures, error_kind
        stats['erros_rede'] += 1
        failures += 1
        if e.fatal or error_kind is None:
            error_kind = e.kind
        if e.fatal or failures >= 3:
            client.offline = True
            log(tr('O OpenAlex deixa de ser consultado nesta análise: os restantes '
                   'artigos usam só as respostas já guardadas e o texto dos PDFs.'))

    # 1) Ler PDFs e consultar o OpenAlex --------------------------------
    for n, path in enumerate(pdfs):
        check()
        progress(70.0 * n / len(pdfs))
        name = os.path.relpath(path, folder)
        status(tr('A ler %d de %d: %s') % (n + 1, len(pdfs), name))
        try:
            info = extractor(path)
        except Exception as e:  # noqa: BLE001 - um PDF estranho não pode parar tudo
            info = {'erro': '%s: %s' % (type(e).__name__, e)}
        unreadable = bool(info.get('erro') and not info.get('texto'))
        if unreadable:
            stats['erros_leitura'] += 1
            log(tr('[%s] não foi possível ler o PDF: %s') % (name, info['erro']))
        art = {'ficheiro': name, 'caminho': path, 'doi': info.get('doi'),
               'titulo': info.get('titulo'), 'ano': None,
               'resumo': info.get('resumo'), 'palavras_chave': info.get('palavras_chave') or [],
               'temas': [], 'conceitos': [], 'autores': [], 'texto': info.get('texto') or '',
               'openalex_id': None, 'fonte': 'pdf', 'leitura': info.get('metodo')}
        if art['doi']:
            stats['com_doi'] += 1

        work, failed = None, False
        pdf_title = None  # título do PDF, se não corresponder ao do DOI
        if use_openalex:
            try:
                if art['doi']:
                    work = client.work_by_doi(art['doi'])
                    if work and info.get('titulo_fiavel') and \
                            title_similarity(art['titulo'], work.get('display_name') or '') < 0.25:
                        # O DOI pode ser de outro artigo (ex.: citado na 1.ª página):
                        # confirma pelo título antes de aceitar.
                        if not _title_in_pdf(work.get('display_name'), info, path):
                            pdf_title = art['titulo']
                        alt = client.work_by_title(art['titulo'])
                        if alt:
                            log(tr('[%s] o DOI %s não corresponde ao título do PDF; usado o '
                                   'artigo encontrado pelo título') % (name, art['doi']))
                            work, art['doi'], pdf_title = alt, None, None
                        else:
                            log(tr('[%s] atenção: o título do OpenAlex ("%s") difere do '
                                   'título lido no PDF') % (name, work.get('display_name')))
                    if work:
                        art['fonte'] = 'doi' if art['doi'] else 'titulo'
                    else:
                        log(tr('[%s] DOI %s não encontrado no OpenAlex') % (name, art['doi']))
                if work is None:
                    for cand in _title_candidates(info, path):
                        work = client.work_by_title(cand)
                        if work:
                            art['fonte'] = 'titulo'
                            log(tr('[%s] identificado pelo título (confirme): "%s"')
                                % (name, work.get('display_name')))
                            break
                if not client.offline:
                    failures = 0
            except OpenAlexOffline:
                failed = work is None
                if work and art['fonte'] == 'pdf':
                    art['fonte'] = 'doi' if art['doi'] else 'titulo'
            except OpenAlexError as e:
                failed = work is None
                log(tr('[%s] erro no OpenAlex: %s') % (name, e))
                if work and art['fonte'] == 'pdf':
                    # O DOI já tinha sido encontrado antes do erro (na confirmação
                    # pelo título): fica identificado pelo DOI.
                    art['fonte'] = 'doi' if art['doi'] else 'titulo'
                network_error(e)

        if work:
            meta = parse_work(work)
            oid = meta['openalex_id']
            if oid in seen:
                stats['duplicados'] += 1
                log(tr('[%s] duplicado de %s, ignorado') % (name, articles[seen[oid]]['ficheiro']))
                same = tr('Mesmo artigo que %s') % articles[seen[oid]]['ficheiro']
                if pdf_title:  # pode ser outro artigo, com o DOI errado
                    same = '%s; %s' % (tr('título no PDF: %s') % pdf_title, same)
                files.append({'ficheiro': name, 'caminho': path,
                              'estado': ST_MISMATCH if pdf_title else ST_DUPLICATE,
                              'titulo': meta['titulo'], 'detalhe': same})
                continue
            seen[oid] = len(articles)
            art['openalex_id'] = oid
            art['doi'] = meta['doi'] or art['doi']
            art['titulo'] = meta['titulo'] or art['titulo']
            art['ano'] = meta['ano']
            art['resumo'] = meta['resumo'] or art['resumo']
            art['palavras_chave'] = meta['palavras_chave'] or art['palavras_chave']
            art['temas'] = meta['temas']
            art['conceitos'] = meta['conceitos']
            art['perfil_tematico'] = meta['perfil_tematico']
            art['autores'] = meta['autores']
            stats['por_doi' if art['fonte'] == 'doi' else 'por_titulo'] += 1
            if pdf_title:
                st = ST_MISMATCH
                det = '%s; %s' % (tr('título no PDF: %s') % pdf_title, art['doi'])
            elif art['fonte'] == 'doi':
                st, det = ST_DOI, art['doi']
            else:
                st, det = ST_TITLE, tr('Encontrado por semelhança de título')
            n_inst = len({i['id'] for au in art['autores'] for i in au['instituicoes']})
            files.append({'ficheiro': name, 'caminho': path, 'estado': st, 'titulo': art['titulo'],
                          'detalhe': '%s; %s, %s' % (
                              det or '', tn('%d autor', '%d autores', len(art['autores'])),
                              tn('%d instituição', '%d instituições', n_inst))})
        else:
            stats['so_pdf'] += 1
            if use_openalex and not failed:
                log(tr('[%s] sem correspondência no OpenAlex') % name)
            if unreadable:
                st, det = ST_UNREADABLE, info.get('erro')
                art['ilegivel'] = True
            elif not use_openalex:
                st, det = ST_TEXT_ONLY, tr('OpenAlex desligado')
            elif failed:
                # Não se sabe se o artigo existe no OpenAlex: não foi possível perguntar
                st, det = ST_NO_ANSWER, tr('Só entra na análise temática (sem mapa)')
            else:
                st, det = ST_NOT_FOUND, tr('Só entra na análise temática (sem mapa)')
            files.append({'ficheiro': name, 'caminho': path, 'estado': st,
                          'titulo': art['titulo'], 'detalhe': det})
        # Afiliações em falta: texto do OpenAlex ou 1.ª página do PDF
        if use_openalex and not unreadable:
            try:
                origin = _fill_affiliations(client, art, info.get('afiliacoes') or [])
            except OpenAlexOffline:
                origin = None
            except OpenAlexError as e:
                origin = None
                log(tr('[%s] erro ao procurar afiliações: %s') % (name, e))
                network_error(e)
            art['afiliacoes_origem'] = origin
            if origin:
                n_inst = len({i['id'] for au in art['autores'] for i in au['instituicoes']})
                log('[%s] %s' % (name, tn(
                    '%d instituição obtida do texto do PDF',
                    '%d instituições obtidas do texto do PDF', n_inst) if origin == 'pdf' else tn(
                    '%d instituição obtida das afiliações em texto do OpenAlex',
                    '%d instituições obtidas das afiliações em texto do OpenAlex', n_inst)))
                f = files[-1]
                if f['estado'] == ST_NOT_FOUND:
                    f['estado'] = ST_PDF_AFF
                    f['detalhe'] = tr('%s: %s') % (
                        tn('%d instituição encontrada pelo nome',
                           '%d instituições encontradas pelo nome', n_inst),
                        ', '.join(sorted({i['nome'] for au in art['autores']
                                          for i in au['instituicoes']})))
                else:
                    f['detalhe'] += '; ' + tr('afiliações completadas pelo texto')
        articles.append(art)
        art_files.append(files[-1])

    # 2) Instituições e coordenadas ------------------------------------
    check()
    progress(72)
    status(tr('A obter a localização das instituições'))
    insts = {}
    geo_failed = False
    for idx, art in enumerate(articles):
        for au in art['autores']:
            for inst in au['instituicoes']:
                rec = insts.setdefault(inst['id'], {
                    'id': inst['id'], 'nome': inst['nome'], 'ror': inst.get('ror'),
                    'pais': inst.get('pais'), 'tipo': None, 'cidade': None,
                    'lat': None, 'lon': None, 'artigos': set(), 'autores': set()})
                rec['artigos'].add(idx)
                rec['autores'].add(au['id'] or au['nome'])
    if use_openalex and insts:
        # São poucos pedidos e sem eles não há mapa: tenta-se sempre
        client.offline = False
        try:
            geo = client.institutions(list(insts))
            for iid, g in geo.items():
                if iid not in insts:
                    continue
                gg = g.get('geo') or {}
                insts[iid]['lat'] = gg.get('latitude')
                insts[iid]['lon'] = gg.get('longitude')
                insts[iid]['cidade'] = gg.get('city')
                insts[iid]['tipo'] = g.get('type')
                insts[iid]['ror'] = insts[iid]['ror'] or g.get('ror')
                insts[iid]['pais'] = insts[iid]['pais'] or g.get('country_code')
        except OpenAlexError as e:
            geo_failed = True
            network_error(e)
            log(tr('Erro ao obter as coordenadas das instituições: %s') % e)
    sem_geo = [i for i in insts.values() if i['lat'] is None or i['lon'] is None]
    for i in sem_geo:
        log(tr('Instituição sem coordenadas: %s') % i['nome'])
    if use_openalex:
        _flag_off_map(articles, art_files, insts, geo_failed)

    # 3) Semelhança temática -------------------------------------------
    check()
    progress(80)
    status(tr('A calcular a semelhança temática'))
    edges, terms, vecs = similarity_edges(articles, threshold=threshold, top_k=top_k,
                                          check=check)
    for art, t in zip(articles, terms):
        art['termos'] = t
    log(tr('Pares de artigos com semelhança a partir de %s: %d')
        % (decimal(threshold), len(edges)))

    # 4) Ligações entre instituições -----------------------------------
    check()
    progress(90)
    art_insts = []
    for art in articles:
        s = set()
        for au in art['autores']:
            for inst in au['instituicoes']:
                s.add(inst['id'])
        art_insts.append(s)

    links = {}

    def link(a, b):
        key = (a, b) if a < b else (b, a)
        return links.setdefault(key, {'origem': key[0], 'destino': key[1],
                                      'n_coautoria': 0, 'artigos_coautoria': set(),
                                      'quota': 0.0,
                                      'coautoria': 0.0, 'tematica': 0.0,
                                      'sim_max': 0.0, 'sim_soma': 0.0, 'n_pares_tem': 0,
                                      'termos': {}})

    # Contagem fracionada: cada artigo distribui 1 ponto por instituição.
    # Com k instituições, cada par recebe 1/(k-1): um artigo de 2 instituições
    # vale 1; um de 26 instituições vale 0,04 por par. Assim os grandes
    # consórcios não dominam a rede.
    for idx, s in enumerate(art_insts):
        k = len(s)
        for a, b in itertools.combinations(sorted(s), 2):
            l = link(a, b)
            l['n_coautoria'] += 1
            l['coautoria'] += 1.0 / (k - 1)
            l['quota'] += 1.0 / (k - 1)
            l['artigos_coautoria'].add(idx)

    for i, j, sim, common in edges:
        pairs = set()
        for a in art_insts[i]:
            for b in art_insts[j]:
                if a != b:
                    pairs.add((a, b) if a < b else (b, a))
        # A semelhança de um par de artigos reparte-se pelos pares de instituições
        quota = 1.0 / math.sqrt(len(art_insts[i]) * len(art_insts[j]) or 1)
        for a, b in pairs:
            l = link(a, b)
            l['sim_max'] = max(l['sim_max'], sim)
            l['sim_soma'] += sim
            l['tematica'] += sim * quota
            l['quota'] += quota
            l['n_pares_tem'] += 1
            for t in common:
                l['termos'][t] = l['termos'].get(t, 0) + sim

    link_list = []
    filtered = 0
    for l in links.values():
        l['coautoria'] = round(l['coautoria'], 4)
        l['tematica'] = round(l['tematica'], 4)
        l['peso'] = round(l['coautoria'] + l['tematica'], 4)
        # Só conta a repartição pelas instituições: a semelhança já foi filtrada
        # pelo limiar, e contá-la outra vez apagava quase todas as temáticas.
        if round(l['quota'], 4) < min_weight:
            filtered += 1
            continue
        if l['n_coautoria'] and l['n_pares_tem']:
            l['tipo'] = 'ambas'
        elif l['n_coautoria']:
            l['tipo'] = 'coautoria'
        else:
            l['tipo'] = 'tematica'
        l['sim_soma'] = round(l['sim_soma'], 4)
        l['termos'] = [t for t, _ in sorted(l['termos'].items(), key=lambda kv: -kv[1])[:5]]
        link_list.append(l)
    link_list.sort(key=lambda l: -l['peso'])
    if filtered:
        log(tr('Ligações com quota inferior a %s, não incluídas: %d')
            % (decimal(min_weight), filtered))

    # 5) Análise de grafos --------------------------------------------
    check()
    progress(95)
    status(tr('A calcular a centralidade e as comunidades'))
    labels = _graph_metrics(articles, edges, vecs, insts, link_list, check=check)
    stats['comunidades_tematicas'] = len([c for c in labels if c])

    unreadable_n = len([f for f in files if f['estado'] == ST_UNREADABLE])
    attention = len([f for f in files if f['estado'] in ATTENTION])
    located = {iid for iid, i in insts.items() if i['lat'] is not None and i['lon'] is not None}
    # Porque é que o mapa ficou vazio ('' se não ficou)
    if located:
        reason = ''
    elif unreadable_n == len(files):
        reason = 'ilegiveis'
    elif not use_openalex:
        reason = 'desligado'
    else:
        reason = error_kind or 'sem_instituicoes'
    stats.update({'artigos': len(articles) - unreadable_n, 'ilegiveis': unreadable_n,
                  'atencao': attention, 'sem_mapa': reason, 'erro_openalex': error_kind,
                  'ligacoes_mapa': len([l for l in link_list if l['origem'] in located and
                                        l['destino'] in located]),
                  'instituicoes': len(insts),
                  'instituicoes_sem_coord': len(sem_geo), 'pares_tematicos': len(edges),
                  'ligacoes': len(link_list), 'ligacoes_filtradas': filtered,
                  'pedidos_openalex': client.requests_made if client else 0})
    progress(100)
    return {'artigos': articles, 'instituicoes': insts, 'arestas': edges,
            'ligacoes': link_list, 'resumo': stats, 'ficheiros': files,
            'comunidades': labels}
