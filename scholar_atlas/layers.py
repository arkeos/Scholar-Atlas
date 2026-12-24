# -*- coding: utf-8 -*-
"""Criação e estilo das camadas QGIS a partir do resultado do processamento."""

from qgis.core import (Qgis, QgsCategorizedSymbolRenderer, QgsFeature, QgsFeatureRequest,
                       QgsField,
                       QgsGeometry, QgsLineSymbol, QgsMarkerSymbol, QgsPalLayerSettings,
                       QgsPointXY, QgsProject, QgsProperty, QgsRendererCategory,
                       QgsTextBufferSettings, QgsTextFormat, QgsVectorFileWriter,
                       QgsVectorLayer, QgsVectorLayerSimpleLabeling)

from .core.pipeline import curved_line
from .i18n import tr

# Paleta qualitativa (Okabe-Ito + Tableau), distinguível com daltonismo
# nas primeiras cores; as comunidades além da 10.ª ficam a cinzento.
PALETTE = ['#0072B2', '#E69F00', '#009E73', '#CC79A7', '#56B4E9', '#D55E00',
           '#F0E442', '#882255', '#44AA99', '#999933']
GREY = '#9e9e9e'


def enum(cls, scoped, name):
    """Acede a um enum tanto em PyQt5/QGIS 3 como em PyQt6/QGIS 4."""
    inner = getattr(cls, scoped, None)
    if inner is not None and hasattr(inner, name):
        return getattr(inner, name)
    return getattr(cls, name)


def _ftype(kind):
    if Qgis.QGIS_VERSION_INT >= 33800:
        from qgis.PyQt.QtCore import QMetaType
        return {'s': QMetaType.Type.QString, 'i': QMetaType.Type.Int,
                'd': QMetaType.Type.Double}[kind]
    from qgis.PyQt.QtCore import QVariant
    return {'s': QVariant.String, 'i': QVariant.Int, 'd': QVariant.Double}[kind]


def field_aliases():
    """Nome a mostrar para cada campo, na língua ativa. Os nomes internos dos
    campos são iguais em todas as línguas, para que filtros, expressões e
    projetos gravados continuem a funcionar quando se muda de língua."""
    return {
        'inst_id': tr('ID OpenAlex'), 'nome': tr('Nome'), 'ror': 'ROR', 'pais': tr('País'),
        'cidade': tr('Cidade'), 'tipo': tr('Tipo'), 'n_artigos': tr('N.º de artigos'),
        'n_autores': tr('N.º de autores'), 'tema': tr('Tema'),
        'tema_rotulo': tr('Descrição do tema'), 'grau': tr('Grau'), 'forca': tr('Força'),
        'intermediacao': tr('Intermediação'), 'comunidade_rede': tr('Comunidade de rede'),
        'artigos': tr('Artigos'), 'origem': tr('Origem (ID)'), 'destino': tr('Destino (ID)'),
        'nome_origem': tr('Origem'), 'nome_destino': tr('Destino'),
        'n_coautoria': tr('Artigos em coautoria'), 'coautoria': tr('Peso da coautoria'),
        'n_pares_tem': tr('Pares de artigos semelhantes'),
        'sim_max': tr('Semelhança máxima'), 'sim_soma': tr('Soma das semelhanças'),
        'tematica': tr('Peso temático'), 'peso': tr('Peso'), 'termos': tr('Termos'),
        'art_id': tr('ID do artigo'), 'ficheiro': tr('Ficheiro'), 'doi': 'DOI',
        'titulo': tr('Título'), 'ano': tr('Ano'), 'fonte': tr('Fonte'),
        'autores': tr('Autores'), 'instituicoes': tr('Instituições'),
        'palavras_chave': tr('Palavras-chave'), 'comunidade': tr('Comunidade temática'),
        'titulo_origem': tr('Título de origem'), 'titulo_destino': tr('Título de destino'),
        'semelhanca': tr('Semelhança'), 'termos_comuns': tr('Termos comuns')}


def _set_aliases(lyr):
    aliases = field_aliases()
    for idx, field in enumerate(lyr.fields()):
        if field.name() in aliases:
            lyr.setFieldAlias(idx, aliases[field.name()])


def _layer(uri, name, fields):
    lyr = QgsVectorLayer(uri, name, 'memory')
    lyr.dataProvider().addAttributes([QgsField(n, _ftype(t)) for n, t in fields])
    lyr.updateFields()
    _set_aliases(lyr)
    return lyr


def _add(lyr, rows, geoms=None):
    feats = []
    for k, row in enumerate(rows):
        f = QgsFeature(lyr.fields())
        f.setAttributes(row)
        if geoms is not None:
            f.setGeometry(geoms[k])
        feats.append(f)
    lyr.dataProvider().addFeatures(feats)
    lyr.updateExtents()


def _j(items, sep='; '):
    return sep.join(str(i) for i in items if i)


def build_layers(result):
    arts = result['artigos']
    insts = result['instituicoes']

    # --- Instituições (pontos) ---------------------------------------
    inst_l = _layer('Point?crs=EPSG:4326', tr('Instituições'), [
        ('inst_id', 's'), ('nome', 's'), ('ror', 's'), ('pais', 's'), ('cidade', 's'),
        ('tipo', 's'), ('n_artigos', 'i'), ('n_autores', 'i'), ('tema', 'i'),
        ('tema_rotulo', 's'), ('grau', 'i'), ('forca', 'd'), ('intermediacao', 'd'),
        ('comunidade_rede', 'i'), ('artigos', 's')])
    rows, geoms = [], []
    for iid, i in sorted(insts.items(), key=lambda kv: -len(kv[1]['artigos'])):
        if i['lat'] is None or i['lon'] is None:
            continue
        titles = [arts[k]['titulo'] for k in sorted(i['artigos'])]
        rows.append([iid, i['nome'], i['ror'], i['pais'], i['cidade'], i['tipo'],
                     len(i['artigos']), len(i['autores']), i.get('tema', 0),
                     i.get('tema_rotulo'), i.get('grau', 0), i.get('forca', 0.0),
                     i.get('intermediacao', 0.0), i.get('comunidade_rede', 0),
                     _j(titles, ' | ')])
        geoms.append(QgsGeometry.fromPointXY(QgsPointXY(i['lon'], i['lat'])))
    _add(inst_l, rows, geoms)
    _style_points(inst_l, result.get('comunidades') or {})

    # --- Ligações (linhas) -------------------------------------------
    link_l = _layer('LineString?crs=EPSG:4326', tr('Ligações entre instituições'), [
        ('origem', 's'), ('destino', 's'), ('nome_origem', 's'), ('nome_destino', 's'),
        ('tipo', 's'), ('n_coautoria', 'i'), ('coautoria', 'd'), ('n_pares_tem', 'i'),
        ('sim_max', 'd'), ('sim_soma', 'd'), ('tematica', 'd'), ('peso', 'd'),
        ('termos', 's')])
    rows, geoms = [], []
    for l in result['ligacoes']:
        a, b = insts.get(l['origem']), insts.get(l['destino'])
        if not a or not b or None in (a['lat'], a['lon'], b['lat'], b['lon']):
            continue
        pts = curved_line(a['lon'], a['lat'], b['lon'], b['lat'])
        rows.append([l['origem'], l['destino'], a['nome'], b['nome'], l['tipo'],
                     l['n_coautoria'], l['coautoria'], l['n_pares_tem'], l['sim_max'],
                     l['sim_soma'], l['tematica'], l['peso'], _j(l['termos'], ', ')])
        geoms.append(QgsGeometry.fromPolylineXY([QgsPointXY(x, y) for x, y in pts]))
    _add(link_l, rows, geoms)
    _style_lines(link_l)

    # --- Tabelas (sem geometria) -------------------------------------
    art_l = _layer('None', tr('Artigos'), [
        ('art_id', 's'), ('ficheiro', 's'), ('doi', 's'), ('titulo', 's'), ('ano', 'i'),
        ('fonte', 's'), ('n_autores', 'i'), ('autores', 's'), ('instituicoes', 's'),
        ('palavras_chave', 's'), ('termos', 's'), ('comunidade', 'i'), ('tema_rotulo', 's'),
        ('grau', 'i'), ('forca', 'd'), ('intermediacao', 'd')])
    rows = []
    for k, a in enumerate(arts):
        inst_names = sorted({inst['nome'] for au in a['autores']
                             for inst in au['instituicoes'] if inst['nome']})
        rows.append(['A%d' % k, a['ficheiro'], a['doi'], a['titulo'], a['ano'], a['fonte'],
                     len(a['autores']), _j(au['nome'] for au in a['autores']),
                     _j(inst_names), _j(a['palavras_chave']), _j(a.get('termos') or [], ', '),
                     a.get('comunidade', 0), a.get('tema_rotulo'), a.get('grau', 0),
                     a.get('forca', 0.0), a.get('intermediacao', 0.0)])
    _add(art_l, rows)

    sim_l = _layer('None', tr('Semelhança entre artigos'), [
        ('origem', 's'), ('destino', 's'), ('titulo_origem', 's'), ('titulo_destino', 's'),
        ('semelhanca', 'd'), ('termos_comuns', 's')])
    _add(sim_l, [['A%d' % i, 'A%d' % j, arts[i]['titulo'], arts[j]['titulo'], s, _j(c, ', ')]
                 for i, j, s, c in result['arestas']])

    return [inst_l, link_l, art_l, sim_l]


def community_color(c):
    if c <= 0:
        return GREY
    return PALETTE[c - 1] if c <= len(PALETTE) else GREY


def _style_points(lyr, labels):
    """Cor = comunidade temática dominante; tamanho = nº de artigos (relativo
    ao máximo da camada, para funcionar com 5 ou 500 artigos)."""
    size = QgsProperty.fromExpression(
        '2.2 + 6 * sqrt(coalesce("n_artigos", 1) / maximum("n_artigos"))')
    cats = []
    for c in sorted(labels):
        sym = QgsMarkerSymbol.createSimple({'name': 'circle', 'color': community_color(c),
                                            'outline_color': '255,255,255',
                                            'outline_width': '0.35'})
        sym.setOpacity(0.92)
        sym.setDataDefinedSize(size)
        if c == 0:
            text = labels[c]
        elif c > len(PALETTE):
            text = tr('Tema %d: %s (outros temas)') % (c, labels[c])
        else:
            text = tr('Tema %d: %s') % (c, labels[c])
        cats.append(QgsRendererCategory(c, sym, text))
    if cats:
        lyr.setRenderer(QgsCategorizedSymbolRenderer('tema', cats))
    else:
        sym = QgsMarkerSymbol.createSimple({'name': 'circle', 'color': PALETTE[0]})
        sym.setDataDefinedSize(size)
        lyr.renderer().setSymbol(sym)

    # Etiquetas com o nome (desligadas por defeito: ative-as no painel de camadas)
    s = QgsPalLayerSettings()
    s.fieldName = 'nome'
    fmt = QgsTextFormat()
    fmt.setSize(7)
    buf = QgsTextBufferSettings()
    buf.setEnabled(True)
    buf.setSize(0.8)
    fmt.setBuffer(buf)
    s.setFormat(fmt)
    lyr.setLabeling(QgsVectorLayerSimpleLabeling(s))
    lyr.setLabelsEnabled(False)


def _style_lines(lyr):
    """A cor fica reservada para os temas dos pontos: as linhas são cinzentas
    e distinguem-se pelo traço (contínuo = há coautoria) e pelo tom."""
    cats = []
    for value, color, dashed, label in (
            ('coautoria', '125,125,125', False, tr('Coautoria')),
            ('tematica', '125,125,125', True, tr('Semelhança temática')),
            ('ambas', '35,35,35', False, tr('Coautoria e temática'))):
        props = {'color': color + ',200', 'width': '0.4', 'capstyle': 'round'}
        if dashed:
            props.update({'capstyle': 'flat', 'use_custom_dash': '1', 'customdash': '2;1.4',
                          'customdash_unit': 'MM'})
        sym = QgsLineSymbol.createSimple(props)
        # Espessura proporcional ao peso, relativa à ligação mais forte
        sym.setDataDefinedWidth(QgsProperty.fromExpression(
            '0.25 + 2.2 * sqrt(coalesce("peso", 0) / maximum("peso"))'))
        cats.append(QgsRendererCategory(value, sym, label))
    renderer = QgsCategorizedSymbolRenderer('tipo', cats)
    # As ligações mais fortes são desenhadas por cima
    renderer.setOrderBy(QgsFeatureRequest.OrderBy(
        [QgsFeatureRequest.OrderByClause('peso', True)]))
    renderer.setOrderByEnabled(True)
    lyr.setRenderer(renderer)


def save_to_gpkg(layers, path, log=None):
    """Grava as camadas num GeoPackage e devolve as camadas lidas a partir dele."""
    names = ['instituicoes', 'ligacoes', 'artigos', 'semelhanca_artigos']
    out = []
    ctx = QgsProject.instance().transformContext()
    for k, (lyr, name) in enumerate(zip(layers, names)):
        opts = QgsVectorFileWriter.SaveVectorOptions()
        opts.driverName = 'GPKG'
        opts.layerName = name
        opts.fileEncoding = 'UTF-8'
        opts.actionOnExistingFile = enum(
            QgsVectorFileWriter, 'ActionOnExistingFile',
            'CreateOrOverwriteFile' if k == 0 else 'CreateOrOverwriteLayer')
        res = QgsVectorFileWriter.writeAsVectorFormatV3(lyr, path, ctx, opts)
        if res[0] != enum(QgsVectorFileWriter, 'WriterError', 'NoError'):
            raise RuntimeError(tr('Erro ao gravar %s: %s') % (name, res[1]))
        new = QgsVectorLayer('%s|layername=%s' % (path, name), lyr.name(), 'ogr')
        if not new.isValid():
            raise RuntimeError(tr('Erro ao gravar %s: %s') % (name, path))
        _set_aliases(new)
        if lyr.isSpatial():
            new.setRenderer(lyr.renderer().clone())
            if lyr.labeling() is not None:
                new.setLabeling(lyr.labeling().clone())
                new.setLabelsEnabled(lyr.labelsEnabled())
        out.append(new)
    return out


def add_to_project(layers, group_name=None):
    group_name = group_name or 'Scholar Atlas'
    project = QgsProject.instance()
    root = project.layerTreeRoot()
    base, k = group_name, 1
    while root.findGroup(group_name) is not None:
        k += 1
        group_name = '%s (%d)' % (base, k)
    group = root.insertGroup(0, group_name)
    for lyr in layers:
        project.addMapLayer(lyr, False)
        group.addLayer(lyr)
    return group
