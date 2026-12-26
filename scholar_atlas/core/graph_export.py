# -*- coding: utf-8 -*-
"""Exportação dos grafos para GraphML (Gephi, Cytoscape, networkx) e CSV."""
import csv
import os
import re
from html import escape as _escape

from ..i18n import language

# Caracteres de controlo (vêm por vezes do texto dos PDFs) tornam o XML
# inválido e o Gephi recusa abrir o ficheiro.
_XML_BAD = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]')


def escape(v):
    return _escape(_XML_BAD.sub(' ', v), quote=False)


def quoteattr(v):
    text = _escape(_XML_BAD.sub(' ', v))
    # Sem isto, as mudanças de linha de um atributo perdem-se ao ler o XML
    for char, code in (('\n', '&#10;'), ('\r', '&#13;'), ('\t', '&#9;')):
        text = text.replace(char, code)
    return '"%s"' % text


def _graphml(path, node_attrs, edge_attrs, nodes, edges):
    """node_attrs/edge_attrs: lista de (nome, tipo graphml)."""
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        fh.write('<graphml xmlns="http://graphml.graphdrawing.org/xmlns">\n')
        for name, typ in node_attrs:
            fh.write('  <key id="n_%s" for="node" attr.name=%s attr.type="%s"/>\n'
                     % (name, quoteattr(name), typ))
        for name, typ in edge_attrs:
            fh.write('  <key id="e_%s" for="edge" attr.name=%s attr.type="%s"/>\n'
                     % (name, quoteattr(name), typ))
        fh.write('  <graph id="G" edgedefault="undirected">\n')
        for nid, attrs in nodes:
            fh.write('    <node id=%s>' % quoteattr(str(nid)))
            for name, _ in node_attrs:
                v = attrs.get(name)
                if v is not None and v != '':
                    fh.write('<data key="n_%s">%s</data>' % (name, escape(str(v))))
            fh.write('</node>\n')
        for k, (a, b, attrs) in enumerate(edges):
            fh.write('    <edge id="e%d" source=%s target=%s>'
                     % (k, quoteattr(str(a)), quoteattr(str(b))))
            for name, _ in edge_attrs:
                v = attrs.get(name)
                if v is not None and v != '':
                    fh.write('<data key="e_%s">%s</data>' % (name, escape(str(v))))
            fh.write('</edge>\n')
        fh.write('  </graph>\n</graphml>\n')


def _csv(path, header, rows):
    # utf-8-sig e ';' para abrir diretamente no Excel em português
    with open(path, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh, delimiter=';')
        w.writerow(header)
        w.writerows([_number(v) for v in row] for row in rows)


def _number(value):
    """Em português e francês o Excel espera vírgula decimal: com ponto, lê os
    números como texto ou como datas."""
    if isinstance(value, float) and language() != 'en':
        return repr(value).replace('.', ',')
    return value


def result_names(suffix=''):
    """Nomes dos ficheiros de uma análise. O GeoPackage é gravado pelo plugin."""
    return {'gpkg': 'scholar_atlas%s.gpkg' % suffix,
            'artigos': 'grafo_artigos%s.graphml' % suffix,
            'instituicoes': 'grafo_instituicoes%s.graphml' % suffix,
            'tabela': 'artigos%s.csv' % suffix,
            'semelhanca': 'semelhanca_artigos%s.csv' % suffix}


def free_suffix(out_dir, in_use=()):
    """'' ou '_2', '_3'…: o primeiro número que não substitui nenhum ficheiro.
    É o mesmo para todos, para se saber quais são da mesma análise. in_use são
    caminhos a evitar mesmo que o ficheiro já não exista."""
    def norm(p):
        return os.path.normcase(os.path.abspath(p))
    taken = {norm(p) for p in in_use}
    k, suffix = 1, ''
    while any(os.path.lexists(p) or norm(p) in taken for p in
              (os.path.join(out_dir, n) for n in result_names(suffix).values())):
        k += 1
        suffix = '_%d' % k
    return suffix


def export_all(result, out_dir, on_error=None, suffix=''):
    """Escreve os grafos de artigos e de instituições. Devolve os caminhos.
    suffix: ver free_suffix.

    Um ficheiro que não se consiga gravar (ex.: CSV aberto no Excel, que o
    bloqueia no Windows) é comunicado em on_error(caminho, erro) e não
    impede a gravação dos restantes."""
    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    arts = result['artigos']
    insts = result['instituicoes']
    files = []
    names = result_names(suffix)

    def write(fn, path, *args):
        try:
            fn(path, *args)
            files.append(path)
        except OSError as e:
            if on_error is None:
                raise
            on_error(path, e)

    # Grafo de artigos: nós = artigos, arestas = semelhança temática
    p = os.path.join(out_dir, names['artigos'])
    nodes = [('A%d' % i, {'titulo': a['titulo'], 'doi': a['doi'], 'ano': a['ano'],
                          'ficheiro': a['ficheiro'], 'fonte': a['fonte'],
                          'termos': ', '.join(a.get('termos') or []),
                          'comunidade': a.get('comunidade'), 'tema_rotulo': a.get('tema_rotulo'),
                          'grau': a.get('grau'), 'forca': a.get('forca'),
                          'intermediacao': a.get('intermediacao')})
             for i, a in enumerate(arts)]
    edges = [('A%d' % i, 'A%d' % j, {'semelhanca': s, 'weight': s,
                                     'termos_comuns': ', '.join(c)})
             for i, j, s, c in result['arestas']]
    write(_graphml, p, [('titulo', 'string'), ('doi', 'string'), ('ano', 'int'),
                 ('ficheiro', 'string'), ('fonte', 'string'), ('termos', 'string'),
                 ('comunidade', 'int'), ('tema_rotulo', 'string'), ('grau', 'int'),
                 ('forca', 'double'), ('intermediacao', 'double')],
          [('semelhanca', 'double'), ('weight', 'double'), ('termos_comuns', 'string')],
             nodes, edges)

    # Grafo de instituições
    p = os.path.join(out_dir, names['instituicoes'])
    nodes = [(iid, {'nome': i['nome'], 'pais': i['pais'], 'ror': i['ror'],
                    'latitude': i['lat'], 'longitude': i['lon'],
                    'n_artigos': len(i['artigos']), 'tema': i.get('tema'),
                    'tema_rotulo': i.get('tema_rotulo'), 'grau': i.get('grau'),
                    'forca': i.get('forca'), 'intermediacao': i.get('intermediacao'),
                    'comunidade_rede': i.get('comunidade_rede')})
             for iid, i in insts.items()]
    edges = [(l['origem'], l['destino'],
              {'tipo': l['tipo'], 'n_coautoria': l['n_coautoria'], 'coautoria': l['coautoria'],
               'tematica': l['tematica'], 'sim_max': l['sim_max'],
               'sim_soma': l['sim_soma'], 'weight': l['peso'],
               'termos': ', '.join(l['termos'])})
             for l in result['ligacoes']]
    write(_graphml, p, [('nome', 'string'), ('pais', 'string'), ('ror', 'string'),
                 ('latitude', 'double'), ('longitude', 'double'), ('n_artigos', 'int'),
                 ('tema', 'int'), ('tema_rotulo', 'string'), ('grau', 'int'),
                 ('forca', 'double'), ('intermediacao', 'double'), ('comunidade_rede', 'int')],
             [('tipo', 'string'), ('n_coautoria', 'int'), ('coautoria', 'double'),
              ('tematica', 'double'), ('sim_max', 'double'),
              ('sim_soma', 'double'), ('weight', 'double'), ('termos', 'string')],
             nodes, edges)

    # Tabelas CSV
    p = os.path.join(out_dir, names['tabela'])
    rows = []
    for i, a in enumerate(arts):
        inst_names = sorted({inst['nome'] for au in a['autores'] for inst in au['instituicoes']
                             if inst['nome']})
        rows.append(['A%d' % i, a['ficheiro'], a['doi'] or '', a['titulo'] or '', a['ano'] or '',
                     a['fonte'], len(a['autores']),
                     '; '.join(au['nome'] or '' for au in a['autores']),
                     '; '.join(inst_names), '; '.join(a['palavras_chave']),
                     ', '.join(a.get('termos') or []), a.get('comunidade'),
                     a.get('tema_rotulo') or '', a.get('grau'), a.get('forca'),
                     a.get('intermediacao')])
    write(_csv, p, ['id', 'ficheiro', 'doi', 'titulo', 'ano', 'fonte', 'n_autores', 'autores',
             'instituicoes', 'palavras_chave', 'termos', 'comunidade', 'tema_rotulo',
             'grau', 'forca', 'intermediacao'], rows)

    p = os.path.join(out_dir, names['semelhanca'])
    write(_csv, p, ['origem', 'destino', 'titulo_origem', 'titulo_destino', 'semelhanca',
             'termos_comuns'],
         [['A%d' % i, 'A%d' % j, arts[i]['titulo'], arts[j]['titulo'], s, ', '.join(c)]
          for i, j, s, c in result['arestas']])
    return files
