# -*- coding: utf-8 -*-
"""Cliente mínimo da API OpenAlex (https://docs.openalex.org).

Obtém os metadados de um artigo (pelo DOI ou, em alternativa, pelo título),
os autores e as suas instituições, e as coordenadas das instituições.
As respostas são guardadas numa cache em disco para não repetir pedidos.
"""
import json
import os
import re
import time
import unicodedata
import urllib.parse

from ..i18n import tr

BASE = 'https://api.openalex.org'
USER_AGENT = 'QGIS-ScholarAtlas/1.0.0'

WORK_FIELDS = ('id,doi,display_name,publication_year,authorships,keywords,'
               'topics,concepts,abstract_inverted_index')
# Uma resposta que pode mudar (artigo ainda não registado, pesquisas) volta a ser
# pedida ao fim deste tempo. As encontradas pelo identificador não caducam.
CACHE_DAYS = 7
CACHE_DATES = '_datas'  # chave da cache com o dia de cada resposta que caduca

INST_FIELDS = 'id,display_name,display_name_alternatives,ror,country_code,type,geo'


class OpenAlexError(Exception):
    """Erro de rede ou da API. fatal=True quando não vale a pena insistir
    (chave recusada ou limite diário esgotado). kind diz a causa: 'rede' (sem
    resposta), 'resposta' (respondeu com um erro), 'chave' ou 'limite'."""

    def __init__(self, message, fatal=False, kind='rede'):
        super().__init__(message)
        self.fatal = fatal
        self.kind = kind


class Canceled(Exception):
    """O utilizador cancelou a análise (também usado pelo pipeline)."""


class OpenAlexOffline(OpenAlexError):
    """Consulta não feita: o OpenAlex deixou de ser usado e não há cache."""


def short_id(oa_id):
    """'https://openalex.org/I123' -> 'I123'"""
    if not oa_id:
        return None
    return oa_id.rstrip('/').rsplit('/', 1)[-1]


def _norm_tokens(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return set(re.findall(r'[a-z0-9]{3,}', s))


_INST_STOP = {'the', 'of', 'and', 'for', 'de', 'da', 'do', 'das', 'dos', 'e', 'la', 'le',
              'des', 'del', 'di', 'und', 'fur', 'y', 'at', 'in'}


def _inst_tokens(s):
    return {t for t in _norm_tokens(s) if t not in _INST_STOP}


def _today():
    return int(time.time() // 86400)


def title_similarity(a, b):
    ta, tb = _norm_tokens(a), _norm_tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / float(len(ta | tb))


def abstract_from_index(inv):
    if not inv:
        return None
    pos = []
    for word, idxs in inv.items():
        for i in idxs:
            pos.append((i, word))
    pos.sort()
    return ' '.join(w for _, w in pos)


def _qgis_fetch(url, timeout=30):
    """Pedido pela rede do QGIS, que respeita o proxy definido nas opções.
    Devolve (código HTTP, texto) ou levanta OSError se não houver resposta."""
    from qgis.core import QgsBlockingNetworkRequest
    from qgis.PyQt.QtCore import QUrl
    from qgis.PyQt.QtNetwork import QNetworkRequest

    from ..layers import enum
    req = QNetworkRequest(QUrl(url))
    req.setRawHeader(b'User-Agent', USER_AGENT.encode('ascii'))
    req.setRawHeader(b'Accept', b'application/json')
    if hasattr(req, 'setTransferTimeout'):  # Qt 5.15 ou posterior
        req.setTransferTimeout(timeout * 1000)
    blocking = QgsBlockingNetworkRequest()
    blocking.get(req, True)
    reply = blocking.reply()
    status = reply.attribute(enum(QNetworkRequest, 'Attribute', 'HttpStatusCodeAttribute'))
    if status is None:
        # A mensagem do Qt inclui o endereço e, com ele, a chave da API
        message = blocking.errorMessage() or reply.errorString()
        raise OSError(re.sub(r'api_key=[^&\s"]+', 'api_key=***', message))
    return int(status), bytes(reply.content()).decode('utf-8', 'ignore')


class OpenAlexClient(object):
    def __init__(self, mailto=None, api_key=None, cache_path=None, fetch=None,
                 delay=0.12, retries=3, log=None, is_canceled=None):
        self.mailto = (mailto or '').strip() or None
        self.api_key = (api_key or '').strip() or None
        self.cache_path = cache_path
        self.fetch = fetch or _qgis_fetch
        self.delay = delay
        self.retries = retries
        self.log = log or (lambda msg: None)
        self.is_canceled = is_canceled or (lambda: False)
        self.cache = {}
        self.requests_made = 0
        self.offline = False  # True: responde só com o que está na cache
        if cache_path and os.path.exists(cache_path):
            try:
                with open(cache_path, 'r', encoding='utf-8') as fh:
                    self.cache = json.load(fh)
            except Exception:
                self.cache = {}
            if not isinstance(self.cache, dict):
                self.cache = {}
        self.dates = self.cache.pop(CACHE_DATES, None)
        if not isinstance(self.dates, dict):
            self.dates = {}
        self.use_stale = False  # True: não foi possível atualizar, serve a antiga

    # ------------------------------------------------------------------
    def save_cache(self):
        if not self.cache_path:
            return
        try:
            d = os.path.dirname(self.cache_path)
            if d and not os.path.isdir(d):
                os.makedirs(d)
            tmp = self.cache_path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as fh:
                json.dump(dict(self.cache, **{CACHE_DATES: self.dates}), fh)
            os.replace(tmp, self.cache_path)
        except Exception as e:  # noqa: BLE001
            self.log(tr('Não foi possível gravar a cache: %s') % e)

    def _url(self, path, params=None):
        params = dict(params or {})
        if self.mailto:
            params['mailto'] = self.mailto
        q = urllib.parse.urlencode(params, safe=':|,/')
        return BASE + path + ('?' + q if q else '')

    def get(self, path, params=None):
        url = self._url(path, params)
        key = path + '?' + urllib.parse.urlencode(sorted((params or {}).items()))
        if key in self.cache:
            if self.offline or self.use_stale or not self._expired(key):
                return self.cache[key]
            try:
                return self._request(url, path, key)
            except OpenAlexError as e:
                # Sem rede ou sem limite, a resposta antiga vale mais do que nenhuma
                self.use_stale = True
                self.log(tr('Não foi possível atualizar as respostas guardadas do OpenAlex; '
                            'são usadas as antigas: %s') % e)
                return self.cache[key]
        if self.offline:
            raise OpenAlexOffline(path)
        return self._request(url, path, key)

    def _expired(self, key):
        """True se a resposta guardada pode ter mudado e já é antiga. As caches
        até à versão 0.6.3 não têm datas: o que pode mudar é pedido de novo."""
        found = self.cache[key] is not None
        if found and (key.startswith('/works/doi:') or
                      (key.startswith('/institutions?') and 'filter=' in key)):
            return False
        day = self.dates.get(key)
        # Uma data no futuro (relógio acertado entretanto) também não serve
        return not isinstance(day, int) or not 0 <= _today() - day < CACHE_DAYS

    def _store(self, key, data):
        self.cache[key] = data
        self.dates[key] = _today()

    def _request(self, url, path, key):
        if self.api_key:
            url += ('&' if '?' in url else '?') + 'api_key=' + urllib.parse.quote(self.api_key)
        wait = 1.0
        for attempt in range(self.retries + 1):
            self._sleep(self.delay)
            self.requests_made += 1
            try:
                status, body = self.fetch(url)
            except Exception as e:  # noqa: BLE001 - erros de rede
                if attempt >= self.retries:
                    raise OpenAlexError(tr('Erro de rede: %s') % e)
                self._sleep(wait)
                wait *= 2
                continue
            if status == 200:
                try:
                    data = json.loads(body)
                except ValueError:
                    # Página de erro de um proxy/portal em vez de JSON
                    if attempt >= self.retries:
                        raise OpenAlexError(tr('Resposta inválida (não é JSON) em %s') % path)
                    self._sleep(wait)
                    wait *= 2
                    continue
                self._store(key, data)
                return data
            if status == 404:
                self._store(key, None)
                return None
            if status in (429, 500, 502, 503, 504) and attempt < self.retries:
                self._sleep(wait)
                wait *= 2
                continue
            if status in (401, 403):
                raise OpenAlexError(tr('O OpenAlex recusou o pedido (HTTP %s): confirme a '
                                       'chave da API') % status, fatal=True, kind='chave')
            if status == 429:
                raise OpenAlexError(tr('Limite de pedidos do OpenAlex esgotado (HTTP 429): '
                                       'tente mais tarde ou use uma chave da API'),
                                    fatal=True, kind='limite')
            raise OpenAlexError(tr('HTTP %s em %s') % (status, path), kind='resposta')
        return None

    def _sleep(self, seconds):
        """Espera em pequenos passos para o cancelamento responder depressa."""
        end = time.time() + seconds
        while True:
            if self.is_canceled():
                raise Canceled()
            left = end - time.time()
            if left <= 0:
                return
            time.sleep(min(0.1, left))

    # ------------------------------------------------------------------
    def work_by_doi(self, doi):
        return self.get('/works/doi:' + urllib.parse.quote(doi, safe='/:;()'),
                        {'select': WORK_FIELDS})

    def work_by_title(self, title, min_similarity=0.6):
        clean = re.sub(r'[^\w\s-]', ' ', title or '', flags=re.U)
        clean = re.sub(r'\s+', ' ', clean).strip()
        if len(clean) < 10:
            return None
        best, best_s = None, 0.0
        # 1.º pesquisa geral; 2.º pesquisa restrita ao campo título (mais precisa
        # quando o título tem palavras muito comuns)
        queries = [{'search': clean[:250]},
                   {'filter': 'title.search:' + clean[:200].replace(',', ' ')}]
        for q in queries:
            q.update({'per-page': '5', 'select': WORK_FIELDS})
            data = self.get('/works', q)
            for w in (data or {}).get('results', []):
                s = title_similarity(title, w.get('display_name') or '')
                if s > best_s:
                    best, best_s = w, s
            if best_s >= 0.85:
                break
        if best is not None and best_s >= min_similarity:
            return best
        return None

    def search_institution(self, name):
        """Procura uma instituição pelo nome (ex.: afiliação lida do PDF).
        Devolve o registo (com coordenadas) ou None se não houver confiança."""
        clean = re.sub(r'[^\w\s&-]', ' ', name or '', flags=re.U)
        clean = re.sub(r'\s+', ' ', clean).strip()
        if len(clean) < 4:
            return None
        data = self.get('/institutions', {'search': clean[:150], 'per-page': '5',
                                          'select': INST_FIELDS})
        q = _inst_tokens(clean)
        best, best_s = None, 0.0
        for rec in (data or {}).get('results', []):
            # O mesmo nome noutras línguas ("Universidade do Porto" /
            # "University of Porto") vem em display_name_alternatives.
            for cand in [rec.get('display_name')] + (rec.get('display_name_alternatives') or []):
                r = _inst_tokens(cand)
                if not q or not r:
                    continue
                cover = len(q & r) / float(len(q))
                jac = len(q & r) / float(len(q | r))
                score = 0.6 * cover + 0.4 * jac
                if score > best_s:
                    best, best_s = rec, score
        if best is not None and best_s >= 0.6:
            return best
        return None

    def institutions(self, ids):
        """Devolve {id_curto: registo} para uma lista de ids de instituições."""
        ids = sorted(set(i for i in ids if i))
        out = {}
        for start in range(0, len(ids), 50):
            chunk = ids[start:start + 50]
            data = self.get('/institutions', {'filter': 'openalex:' + '|'.join(chunk),
                                              'per-page': '50',
                                              'select': INST_FIELDS})
            for rec in (data or {}).get('results', []):
                out[short_id(rec.get('id'))] = rec
        return out


def parse_work(w):
    """Converte um registo 'work' do OpenAlex no formato interno do plugin."""
    authors = []
    for a in w.get('authorships') or []:
        insts = []
        for inst in a.get('institutions') or []:
            iid = short_id(inst.get('id'))
            if iid:
                insts.append({'id': iid, 'nome': inst.get('display_name'),
                              'ror': inst.get('ror'),
                              'pais': inst.get('country_code')})
        author = a.get('author') or {}
        authors.append({'nome': author.get('display_name') or a.get('raw_author_name'),
                        'id': short_id(author.get('id')),
                        'instituicoes': insts,
                        'afiliacoes_texto': a.get('raw_affiliation_strings') or []})
    keywords = [k.get('display_name') for k in (w.get('keywords') or []) if k.get('display_name')]
    topics = [t.get('display_name') for t in (w.get('topics') or []) if t.get('display_name')]
    concepts = [c.get('display_name') for c in (w.get('concepts') or [])
                if c.get('display_name') and (c.get('level') or 0) >= 1
                and (c.get('score') or 0) >= 0.3]
    # Perfil temático para comparar artigos (independente da língua):
    # tópico (peso = score), subárea (0,5) e área (0,25) do OpenAlex, e conceitos.
    profile = {}
    for t in w.get('topics') or []:
        sc = float(t.get('score') or 0.5)
        tid = short_id(t.get('id'))
        if tid:
            profile[tid] = max(profile.get(tid, 0), sc)
        for key, wgt in (('subfield', 0.5), ('field', 0.25)):
            sub = short_id((t.get(key) or {}).get('id'))
            if sub:
                profile['%s:%s' % (key, sub)] = max(profile.get('%s:%s' % (key, sub), 0),
                                                     sc * wgt)
    for c in w.get('concepts') or []:
        cid = short_id(c.get('id'))
        if cid and (c.get('level') or 0) >= 1 and (c.get('score') or 0) >= 0.3:
            profile[cid] = max(profile.get(cid, 0), float(c.get('score')) * 0.5)
    doi = w.get('doi')
    if doi:
        doi = re.sub(r'^https?://(dx\.)?doi\.org/', '', doi, flags=re.I).lower()
    return {'openalex_id': short_id(w.get('id')), 'doi': doi,
            'titulo': w.get('display_name'), 'ano': w.get('publication_year'),
            'resumo': abstract_from_index(w.get('abstract_inverted_index')),
            'palavras_chave': keywords, 'temas': topics, 'conceitos': concepts,
            'perfil_tematico': profile,
            'autores': authors}
