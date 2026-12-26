# -*- coding: utf-8 -*-
"""Extração de DOI, título, resumo e texto de ficheiros PDF.

Tenta, por ordem, as bibliotecas disponíveis:
  1. PyMuPDF (fitz)  - melhor resultado (deteta o título pelo tamanho de letra)
  2. pypdf (incluído no plugin, em vendor/)
  3. leitura "crua" do PDF (descompressão dos streams) - último recurso,
     suficiente na maioria dos casos para encontrar o DOI.

Este módulo não depende do QGIS, para poder ser testado isoladamente.
"""
import base64
import os
import re
import zlib

from ..i18n import tr
from .affiliations import find_affiliations

MAX_PAGES = 3

DOI_RE = re.compile(r'10\.\d{4,9}/[^\s"\'<>{}|\\^`\]]+', re.I)
XMP_DOI_RE = re.compile(
    r'<(?:prism:doi|dc:identifier|pdfx:doi|crossmark:DOI)[^>]*>\s*'
    r'(?:<rdf:\w+>\s*<rdf:li[^>]*>)?\s*(?:doi:|https?://(?:dx\.)?doi\.org/)?'
    r'(10\.\d{4,9}/[^<\s]+)', re.I)
KEYWORDS_RE = re.compile(
    r'(?:key\s*-?\s*words|palavras[\s-]*chave|mots[\s-]*cl[eé]s?|index terms)\s*[:\-\u2014\u2013.]?\s*(.+)',
    re.I)
ABSTRACT_RE = re.compile(
    r'(?:^|\n)\s*(?:abstract|resumo|summary|r[eé]sum[eé])\s*[:\-\u2014\u2013.]?\s*\n?(.{80,3000}?)'
    r'(?=\n\s*(?:key\s*-?\s*words|palavras[\s-]*chave|mots[\s-]*cl[eé]s?|index terms|'
    r'1\.?\s+introduc|introduc|\u00a9)|\Z)',
    re.I | re.S)

BAD_TITLES = re.compile(
    r'^(microsoft word|untitled|document\d*|\S+\.(docx?|pdf|tex|dvi))', re.I)


def clean_doi(doi):
    """Normaliza um DOI: minúsculas, sem prefixo de URL nem pontuação final."""
    if not doi:
        return None
    doi = doi.strip()
    doi = re.sub(r'^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)', '', doi, flags=re.I)
    # Pontuação final que normalmente não faz parte do DOI
    while doi and doi[-1] in '.,;:\'"':
        doi = doi[:-1]
    # Parêntesis de fecho sem par
    while doi.endswith(')') and doi.count('(') < doi.count(')'):
        doi = doi[:-1]
    # Lixo comum colado ao DOI na extração de texto
    doi = re.split(r'(?i)(?:received|accepted|published|available)', doi)[0]
    if not re.match(r'^10\.\d{4,9}/\S+$', doi):
        return None
    return doi.lower()


def find_doi(text):
    if not text:
        return None
    for m in DOI_RE.finditer(text):
        d = clean_doi(m.group(0))
        if d:
            return d
    return None


def find_doi_xmp(xmp):
    if not xmp:
        return None
    m = XMP_DOI_RE.search(xmp)
    return clean_doi(m.group(1)) if m else None


def _plausible_title(t):
    if not t or not isinstance(t, str):
        return False
    t = t.strip()
    return 8 <= len(t) <= 400 and len(t.split()) >= 2 and not BAD_TITLES.match(t)


def guess_title_from_text(text):
    """Heurística simples: primeira linha "comprida" do início da 1.ª página."""
    lines = [l.strip() for l in (text or '').splitlines() if l.strip()]
    for line in lines[:25]:
        low = line.lower()
        if DOI_RE.search(line) or 'http' in low or '@' in line:
            continue
        if re.search(r'(journal|vol\.|volume|issn|copyright|\u00a9|received|'
                     r'elsevier|springer|available online|contents lists|'
                     r'article in press|open access)', low):
            continue
        words = line.split()
        letters = sum(c.isalpha() for c in line)
        if len(words) >= 4 and letters > 0.6 * len(line):
            return line
    return None


def find_abstract(text):
    if not text:
        return None
    m = ABSTRACT_RE.search(text)
    if m:
        return re.sub(r'\s+', ' ', m.group(1)).strip()
    return None


def find_keywords(text):
    if not text:
        return []
    m = KEYWORDS_RE.search(text)
    if not m:
        return []
    raw = m.group(1)
    parts = re.split(r'[;,\u00b7\u2022|]', raw)
    kws = []
    for p in parts:
        p = p.strip(' .')
        if 1 < len(p) < 60:
            kws.append(p)
    return kws[:12]


# --------------------------------------------------------------------------
# Backends
# --------------------------------------------------------------------------

def _fitz():
    try:
        import pymupdf as fitz  # PyMuPDF >= 1.24
    except ImportError:
        import fitz  # PyMuPDF (nome antigo)
    return fitz


def _backend_fitz(path):
    fitz = _fitz()
    doc = fitz.open(path)
    try:
        if doc.needs_pass:
            raise ProtectedPdf(tr('PDF protegido por palavra-passe'))
        meta = doc.metadata or {}
        n = min(MAX_PAGES, doc.page_count)
        pages = [doc[i].get_text() for i in range(n)]
        title = None
        if doc.page_count:
            # Título = texto com o maior tamanho de letra na 1.ª página
            best, size = [], 0
            for block in doc[0].get_text('dict').get('blocks', []):
                for line in block.get('lines', []):
                    for span in line.get('spans', []):
                        s = round(span.get('size', 0), 1)
                        txt = span.get('text', '').strip()
                        if not txt:
                            continue
                        if s > size + 0.2:
                            best, size = [txt], s
                        elif abs(s - size) <= 0.2:
                            best.append(txt)
            title = ' '.join(best).strip() or None
        try:
            xmp = doc.get_xml_metadata() or ''
        except Exception:
            xmp = ''
        return {'pages': pages, 'meta_title': meta.get('title'),
                'meta_subject': meta.get('subject'), 'xmp': xmp,
                'font_title': title}
    finally:
        doc.close()


def _pdf_reader():
    """PdfReader do pypdf incluído no plugin ou, se este não servir (precisa
    de Python 3.10), do que estiver instalado. ImportError se não houver."""
    try:
        from ..vendor.pypdf import PdfReader
    except Exception:  # noqa: BLE001 - num Python antigo pode nem compilar
        try:
            from pypdf import PdfReader
        except ImportError:
            from PyPDF2 import PdfReader  # versões antigas
    return PdfReader


class ProtectedPdf(Exception):
    """O PDF está cifrado e não foi possível abri-lo."""


def _backend_pypdf(path):
    PdfReader = _pdf_reader()  # noqa: N806
    try:
        reader = PdfReader(path)
        if reader.is_encrypted:
            len(reader.pages)  # falha já aqui se não for possível decifrar
            reader.pages[0].extract_text()
    except Exception as e:  # noqa: BLE001
        # Pelo nome, porque o pypdf pode ser o incluído ou o instalado
        kind = type(e).__name__
        if kind in ('FileNotDecryptedError', 'WrongPasswordError'):
            raise ProtectedPdf(tr('PDF protegido por palavra-passe')) from e
        if kind == 'DependencyError' and 'AES' in str(e):
            raise ProtectedPdf(tr('PDF cifrado: para o ler, instale o PyMuPDF (ver README)')) from e
        raise
    pages = []
    for i, page in enumerate(reader.pages):
        if i >= MAX_PAGES:
            break
        try:
            pages.append(page.extract_text() or '')
        except Exception:
            pages.append('')
    meta = reader.metadata or {}
    try:
        md = reader.trailer['/Root'].get('/Metadata')
        xmp = '' if md is None else md.get_object().get_data().decode('utf-8', 'ignore')
    except Exception:
        xmp = ''
    return {'pages': pages, 'meta_title': _meta_str(meta, '/Title'),
            'meta_subject': _meta_str(meta, '/Subject'), 'xmp': xmp,
            'font_title': None}


def _meta_str(meta, key):
    """Valor de metadados como texto. No pypdf, meta.get() pode devolver um
    IndirectObject (não um str), o que fazia falhar a leitura do título."""
    try:
        v = meta.get(key)
        if v is not None and hasattr(v, 'get_object'):
            v = v.get_object()
    except Exception:  # noqa: BLE001
        return None
    if v is None:
        return None
    if isinstance(v, bytes):
        v = v.decode('utf-8', 'ignore')
    return str(v)


_STREAM_RE = re.compile(rb'stream\r?\n(.*?)\s*endstream', re.S)
# Elementos de um conteúdo de página, lidos uma só vez e por ordem. Os limites
# de tamanho evitam que dados sem fecho sejam percorridos vezes sem conta.
_TOKEN_RE = re.compile(
    rb'\((?P<text>(?:\\.|[^\\()]|\((?:\\.|[^\\()]){0,500}\)){0,4000})\)'
    rb'|(?P<num>[-+]?(?:\d+\.?\d*|\.\d+))|(?P<op>[A-Za-z\'"][A-Za-z*]*)|[\[\]]', re.S)
_INFO_TITLE_RE = re.compile(rb'/Title\s*\(((?:\\.|[^\\)])*)\)')


def _pdf_unescape(b):
    b = re.sub(rb'\\([nrtbf()\\])',
               lambda m: {b'n': b'\n', b'r': b'\r', b't': b'\t', b'b': b'',
                          b'f': b'', b'(': b'(', b')': b')', b'\\': b'\\'}[m.group(1)],
               b)
    b = re.sub(rb'\\([0-7]{1,3})', lambda m: bytes([int(m.group(1), 8) & 0xFF]), b)
    if b.startswith(b'\xfe\xff'):
        return b[2:].decode('utf-16-be', 'ignore')
    return b.decode('latin-1', 'ignore')


def _decode_stream(body):
    """Tenta FlateDecode e ASCII85Decode + FlateDecode."""
    candidates = [body]
    stripped = body.strip()
    if stripped.endswith(b'~>'):
        try:
            candidates.append(base64.a85decode(stripped[:-2].replace(b'<~', b''),
                                               ignorechars=b' \t\r\n'))
        except ValueError:
            pass  # não é ASCII85
    for c in reversed(candidates):
        for fn in (zlib.decompress, lambda b: zlib.decompressobj().decompress(b)):
            try:
                out = fn(c)
                if out:
                    return out
            except zlib.error:
                pass  # não está comprimido assim
    return None


def _info_title(chunk):
    """Título do documento. Os marcadores (índice) também têm /Title, mas são
    capítulos: reconhecem-se por indicarem o nível acima (/Parent)."""
    for m in _INFO_TITLE_RE.finditer(chunk):
        start = max(chunk.rfind(b'<<', 0, m.start()), 0)
        end = chunk.find(b'>>', m.end())
        if b'/Parent' not in chunk[start:end if end > 0 else len(chunk)]:
            return _pdf_unescape(m.group(1))
    return None


def _is_page_content(data):
    """Distingue o texto das páginas de imagens e tipos de letra."""
    if b'BT' not in data or not (b'Tj' in data or b'TJ' in data):
        return False
    sample = data[:4000]
    odd = sum(1 for c in sample if c < 9 or 13 < c < 32 or c > 126)
    return odd < 0.3 * len(sample)


def _page_text(content):
    """Texto de um conteúdo de página, com espaços entre palavras e linhas."""
    out, line, numbers = [], [], []
    pending = []  # textos à espera do operador que os mostra
    for m in _TOKEN_RE.finditer(content):
        kind = m.lastgroup
        if kind == 'text':
            pending.append(_pdf_unescape(m.group('text')))
        elif kind == 'num':
            value = float(m.group('num'))
            numbers.append(value)
            # Dentro de [...] TJ, um recuo grande é o espaço entre palavras
            if pending and value < -180 and not pending[-1].endswith(' '):
                pending.append(' ')
        elif kind == 'op':
            op = m.group('op')
            if op in (b'Tj', b'TJ', b"'", b'"'):
                line.append(''.join(pending))
            elif op in (b'Td', b'TD') and len(numbers) >= 2 and numbers[-1] == 0:
                if line and not line[-1].endswith(' '):
                    line.append(' ')  # avança na mesma linha
            elif op in (b'ET', b'T*', b'Td', b'TD', b'Tm') and line:
                out.append(''.join(line).strip())
                line = []
            pending, numbers = [], []
    if line:
        out.append(''.join(line).strip())
    return '\n'.join(t for t in out if t)


def _raw_streams(path, max_bytes=60 * 1024 * 1024):
    """Leitura sem bibliotecas: descomprime streams FlateDecode e recolhe
    o texto das strings literais. Grosseiro, mas costuma bastar para o DOI."""
    with open(path, 'rb') as fh:
        data = fh.read(max_bytes)
    chunks = [data]
    for m in _STREAM_RE.finditer(data):
        # Um stream que não se descomprime pode já estar em texto simples
        chunks.append(_decode_stream(m.group(1)) or m.group(1))
    xmp = ''
    meta_title = None
    text_parts = []
    for c in chunks:
        if not xmp and b'<x:xmpmeta' in c:
            s = c.find(b'<x:xmpmeta')
            e = c.find(b'</x:xmpmeta>', s)
            xmp = c[s:e + 12].decode('utf-8', 'ignore')
        if meta_title is None:
            meta_title = _info_title(c)
        if c is not data and _is_page_content(c):
            text_parts.append(_page_text(c))
    return {'xmp': xmp, 'meta_title': meta_title, 'text': '\n'.join(text_parts)}


def _backend_raw(path):
    raw = _raw_streams(path)
    return {'pages': [raw['text'][:20000]], 'meta_title': raw['meta_title'],
            'meta_subject': None, 'xmp': raw['xmp'], 'font_title': None}


BACKENDS = [('PyMuPDF', _backend_fitz), ('pypdf', _backend_pypdf),
            ('leitura direta', _backend_raw)]


def _available(name):
    try:
        if name == 'PyMuPDF':
            _fitz()
        elif name == 'pypdf':
            _pdf_reader()
    except Exception:  # noqa: BLE001 - uma biblioteca estragada é como se faltasse
        return False
    return True


def available_backends():
    return [name for name, _ in BACKENDS if _available(name)]


def extract_pdf(path):
    """Devolve um dicionário com doi, titulo, resumo, palavras_chave, texto
    e o método usado. Nunca levanta exceção: em caso de falha devolve campos
    vazios e a mensagem em 'erro'."""
    result = {'doi': None, 'titulo': None, 'resumo': None, 'palavras_chave': [],
              'afiliacoes': [], 'titulos_candidatos': [],
              'texto': '', 'metodo': None, 'erro': None}
    raw = None
    errors = []
    protected = None
    for name, fn in BACKENDS:
        try:
            raw = fn(path)
            if not any((p or '').strip() for p in raw['pages']) and name != 'leitura direta':
                # PDF digitalizado ou texto ilegível: tenta o próximo método
                errors.append(tr('%s: sem texto') % tr(name))
                continue
            result['metodo'] = name
            break
        except ImportError:
            continue
        except ProtectedPdf as e:
            # A leitura direta ainda pode encontrar o DOI nos metadados
            protected = protected or str(e)
            errors.append('%s: %s' % (tr(name), e))
            continue
        except Exception as e:  # noqa: BLE001
            errors.append('%s: %s' % (tr(name), e))
            continue
    if raw is None:
        result['erro'] = protected or '; '.join(errors) or tr('nenhum método de leitura disponível')
        return result

    try:
        _analyse(result, raw, path)
        if protected and not result['texto'].strip():
            result['erro'] = protected
    except Exception as e:  # noqa: BLE001 - nunca levantar exceção (ver docstring)
        result['erro'] = tr('análise do texto: %s') % e
        if not result['titulo']:
            result['titulo'] = os.path.splitext(os.path.basename(path))[0]
    return result


def _analyse(result, raw, path):
    pages = [p if isinstance(p, str) else '' for p in (raw.get('pages') or [])]
    if not any(p.strip() for p in pages):
        result['erro'] = tr('PDF sem texto legível (digitalizado ou danificado)')
        pages = []
    # Só a 1.ª página: as seguintes podem ter DOIs de referências bibliográficas
    first = pages[0] if pages else ''
    text = '\n'.join(pages)
    result['texto'] = text

    # DOI: metadados XMP > assunto do PDF > texto das primeiras páginas
    doi = find_doi_xmp(raw.get('xmp'))
    if not doi:
        doi = find_doi(raw.get('meta_subject') or '')
    if not doi:
        doi = find_doi(first)
    if not doi:
        doi = find_doi(os.path.splitext(os.path.basename(path))[0].replace('_', '/', 1))
    result['doi'] = doi

    result['titulo_fiavel'] = False
    cands = []
    for cand in (raw.get('meta_title'), raw.get('font_title'),
                 guess_title_from_text(first)):
        if _plausible_title(cand):
            cand = re.sub(r'\s+', ' ', cand).strip()
            if cand not in cands:
                cands.append(cand)
    # Todos os títulos plausíveis: se o 1.º falhar no OpenAlex, tenta-se o seguinte
    result['titulos_candidatos'] = cands
    if cands:
        result['titulo'] = cands[0]
        result['titulo_fiavel'] = True
    if not result['titulo']:
        result['titulo'] = os.path.splitext(os.path.basename(path))[0]

    result['afiliacoes'] = find_affiliations(first)
    result['resumo'] = find_abstract(text)
    result['palavras_chave'] = find_keywords(text)
