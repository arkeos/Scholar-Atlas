# -*- coding: utf-8 -*-
"""End-to-end test of Scholar Atlas inside a real, running QGIS.

    qgis --profiles-path <empty folder> --code tests/qgis_gui_test.py

QGIS has no console on Windows, so the outcome goes to the folder named in
SCHOLAR_ATLAS_TEST_OUT: results.txt (last line "PASSED" or "FAILED") and
screenshots. OpenAlex is replaced by canned answers, except in one check that
really connects to it, because HTTPS certificates are platform specific.
"""
import json
import os
import platform
import shutil
import sys
import time
import traceback
import urllib.parse
import xml.dom.minidom
import zlib

import qgis.utils
from qgis.core import Qgis, QgsApplication, QgsProject, QgsSettings, QgsTask
from qgis.PyQt.QtCore import QT_VERSION_STR, QTimer

NAME = 'scholar_atlas'
OUT = os.environ['SCHOLAR_ATLAS_TEST_OUT']
SOURCE = os.environ['SCHOLAR_ATLAS_TEST_SOURCE']  # the scholar_atlas folder to install
WATCHDOG_S = 300
os.makedirs(OUT, exist_ok=True)
report = open(os.path.join(OUT, 'results.txt'), 'w', encoding='utf-8')
failures = []


def say(text):
    report.write(text + '\n')
    report.flush()


def finish():
    say('FAILED' if failures else 'PASSED')
    report.close()
    # Skips QGIS's "save the project?" prompt, which would block the test
    os._exit(1 if failures else 0)


def wait(condition, what, seconds=60):
    end = time.monotonic() + seconds
    while not condition():
        if time.monotonic() > end:
            raise AssertionError('timed out waiting for ' + what)
        QgsApplication.processEvents()
        time.sleep(0.01)


def settle(seconds=0.5):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        QgsApplication.processEvents()
        time.sleep(0.01)


# --- Test data -------------------------------------------------------------
WORKS = {
    '10.1234/porto.1': ('W1', 'Coastal flood risk mapping with satellite imagery', ['I1', 'I2']),
    '10.1234/lyon.2': ('W2', 'Satellite imagery for coastal flood hazard mapping', ['I2', 'I3']),
    '10.1234/evora.3': ('W3', 'Groundwater quality in olive orchards of the Alentejo', ['I4']),
}
INSTITUTIONS = {
    'I1': ('Universidade do Porto', 'PT', 41.15, -8.61),
    'I2': ('Université de Lyon', 'FR', 45.75, 4.85),
    'I3': ('University of Tokyo', 'JP', 35.71, 139.76),
    'I4': ('Universidade de Évora', 'PT', 38.57, -7.91),
}


def make_pdf(path, lines, compress=False, image=b'', coded=False):
    """One-page PDF. image is unrelated binary data, as in PDFs with figures;
    coded writes glyph numbers instead of letters, as Word and InDesign do."""
    # Like most articles, words are separated by an offset and not by a space
    text = ('BT /F1 12 Tf 60 780 Td ' + ' '.join(
        '[(%s)] TJ 0 -20 Td' % s.replace(' ', ')-333(') for s in lines) + ' ET').encode('ascii')
    font = '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>'
    cmap = b''
    if coded:
        # Glyph number = letter + 100, translated back by the ToUnicode table
        text = ('BT /F1 12 Tf 60 780 Td ' + ' '.join(
            '<%s> Tj 0 -20 Td' % ''.join('%04X' % (ord(c) + 100) for c in s)
            for s in lines) + ' ET').encode('ascii')
        font = ('<< /Type /Font /Subtype /Type0 /BaseFont /Test /Encoding /Identity-H '
                '/DescendantFonts [<< /Type /Font /Subtype /CIDFontType2 /BaseFont /Test '
                '/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> '
                '/DW 600 >>] /ToUnicode 7 0 R >>')
        cmap = (b'/CIDInit /ProcSet findresource begin 12 dict begin begincmap\n'
                b'1 begincodespacerange <0000> <FFFF> endcodespacerange\n'
                b'1 beginbfrange <0084> <00E2> <0020> endbfrange\n'
                b'endcmap end end')
    if compress:
        text = zlib.compress(text)
    objects = ['<< /Type /Catalog /Pages 2 0 R >>',
               '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
               '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R '
               '/Resources << /Font << /F1 5 0 R >> >> >>',
               b'<< /Length %d %s>>\nstream\n%s\nendstream' % (
                   len(text), b'/Filter /FlateDecode ' if compress else b'', text),
               font,
               b'<< /Length %d >>\nstream\n%s\nendstream' % (len(image), image),
               b'<< /Length %d >>\nstream\n%s\nendstream' % (len(cmap), cmap)]
    data, offsets = b'%PDF-1.4\n', []
    for n, obj in enumerate(objects, 1):
        offsets.append(len(data))
        obj = obj.encode('ascii') if isinstance(obj, str) else obj
        data += b'%d 0 obj\n%s\nendobj\n' % (n, obj)
    xref = len(data)
    data += b'xref\n0 8\n0000000000 65535 f \n'
    data += b''.join(b'%010d 00000 n \n' % o for o in offsets)
    data += b'trailer\n<< /Size 8 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % xref
    with open(path, 'wb') as fh:
        fh.write(data)


def fake_openalex(url, timeout=30):
    time.sleep(0.05)
    parts = urllib.parse.urlparse(url)
    path = urllib.parse.unquote(parts.path)
    if path.startswith('/works/doi:'):
        doi = path[len('/works/doi:'):]
        if doi not in WORKS:
            return 404, ''
        wid, title, insts = WORKS[doi]
        return 200, json.dumps({
            'id': 'https://openalex.org/' + wid, 'doi': 'https://doi.org/' + doi,
            'display_name': title, 'publication_year': 2024,
            'authorships': [{'author': {'id': 'https://openalex.org/A%s%s' % (wid, i),
                                        'display_name': 'Author ' + i},
                             'institutions': [{'id': 'https://openalex.org/' + i,
                                               'display_name': INSTITUTIONS[i][0],
                                               'country_code': INSTITUTIONS[i][1]}]}
                            for i in insts],
            'abstract_inverted_index': {w: [n] for n, w in enumerate(title.split())}})
    if path == '/institutions' and 'filter' in urllib.parse.parse_qs(parts.query):
        return 200, json.dumps({'results': [
            {'id': 'https://openalex.org/' + i, 'display_name': n, 'country_code': c,
             'type': 'education', 'geo': {'latitude': la, 'longitude': lo, 'city': n}}
            for i, (n, c, la, lo) in INSTITUTIONS.items()]})
    return 200, json.dumps({'results': []})


# --- Helpers ---------------------------------------------------------------
class State:
    plugin = None
    base = os.path.join(OUT, 'work')
    # Accents, spaces and brackets, as in real Windows folders
    pdfs = os.path.join(base, 'Artigos científicos (ação)')
    out = os.path.join(base, 'Résultats é ç')


def module(name):
    return sys.modules['%s.%s' % (NAME, name)]


def screenshot(name):
    settle()
    State.plugin.dlg.grab().save(os.path.join(OUT, name + '.png'))


def analyse(cancel=False):
    State.plugin.run()
    dlg = State.plugin.dlg
    if dlg.new_btn.isVisible():
        dlg.new_btn.click()
    dlg.folder.setFilePath(State.pdfs)
    dlg.out_dir.setFilePath(State.out)
    wait(dlg.run_btn.isEnabled, 'the Run button')
    dlg.run_btn.click()
    assert dlg.is_running(), 'the analysis did not start'
    if cancel:
        dlg.cancel_btn.click()
    wait(lambda: not dlg.is_running(), 'the end of the analysis')
    return dlg


def group_layers(suffix=''):
    group = QgsProject.instance().layerTreeRoot().findGroup('Scholar Atlas' + suffix)
    assert group is not None, 'layer group missing'
    return [node.layer() for node in group.findLayers()]


def same_file(layer, path):
    return os.path.normcase(os.path.abspath(layer.source().split('|')[0])) == \
        os.path.normcase(os.path.abspath(path))


# --- Tests, run in this order ----------------------------------------------
def test_install_and_start():
    target = os.path.join(QgsApplication.qgisSettingsDirPath(), 'python', 'plugins', NAME)
    shutil.copytree(SOURCE, target, ignore=shutil.ignore_patterns('__pycache__'))
    sys.path.insert(0, os.path.dirname(target))
    qgis.utils.updateAvailablePlugins()
    assert qgis.utils.loadPlugin(NAME), 'QGIS could not load the plugin'
    assert qgis.utils.startPlugin(NAME), 'QGIS could not start the plugin'
    State.plugin = qgis.utils.plugins[NAME]
    assert not State.plugin.action.icon().isNull(), 'the icon did not load'
    assert State.plugin.action.icon().pixmap(24, 24).width() > 0, 'the icon is empty'


def test_real_https_connection():
    openalex = module('core.openalex')
    fetch, answers = openalex._qgis_fetch, []

    def ask(task):  # in the background, as in an analysis
        for url in (openalex.BASE + '/works/doi:10.7717/peerj.4375?select=id,display_name',
                    openalex.BASE + '/institutions/I1?select=id',
                    'https://no-such-host.invalid/?api_key=SECRET'):
            try:
                answers.append(fetch(url))
            except OSError as e:
                answers.append(e)

    task = QgsTask.fromFunction('test', ask)
    QgsApplication.taskManager().addTask(task)
    wait(lambda: len(answers) == 3, 'OpenAlex')
    found, missing, unreachable = answers
    say('      OpenAlex answered HTTP %s and %s' % (found[0], missing[0]))
    # OpenAlex may refuse a shared address (429), but any answer proves HTTPS works
    if found[0] == 200:
        assert json.loads(found[1])['display_name'], found
    assert missing[0] in (404, 429), missing
    assert isinstance(unreachable, OSError), unreachable
    assert 'SECRET' not in str(unreachable), unreachable
    openalex._qgis_fetch = fake_openalex


def test_pdf_readers():
    """QGIS for Windows brings no PDF library: articles are read by the pypdf
    shipped with the plugin and, if that fails, by the plugin's own reader."""
    reader = module('core.pdf_extract')
    all_readers = list(reader.BACKENDS)
    say('      PDF readers in this QGIS: ' + ', '.join(reader.available_backends()))
    assert reader._pdf_reader().__module__.startswith(NAME + '.vendor.pypdf'), \
        reader._pdf_reader().__module__
    os.makedirs(State.base)
    title = 'Coastal flood risk mapping with satellite imagery'
    path = os.path.join(State.base, 'reader.pdf')
    figure = b'BT Tj ' + b'[(\x00\x81\xfe' * 60000
    own = 'leitura direta'
    everywhere = [{}, {'compress': True}, {'compress': True, 'image': figure}]
    for name, cases in ((own, everywhere),
                        ('pypdf', everywhere + [{'compress': True, 'coded': True}])):
        reader.BACKENDS[:] = [b for b in all_readers if b[0] == name]
        for case in cases:
            make_pdf(path, [title, 'doi:10.1234/porto.1'], **case)
            start = time.monotonic()
            info = reader.extract_pdf(path)
            seconds = time.monotonic() - start
            assert info['doi'] == '10.1234/porto.1', (name, info)
            assert info['titulo'] == title, (name, info)
            assert seconds < 5, '%s took %.0f s to read one PDF' % (name, seconds)
    # From here on, the readers of a clean Windows installation on every system
    reader.BACKENDS[:] = [b for b in all_readers if b[0] in ('pypdf', own)]


def test_analysis():
    os.makedirs(os.path.join(State.pdfs, 'Sub pasta'))
    make_pdf(os.path.join(State.pdfs, 'Inundações costeiras.pdf'),
             ['Coastal flood risk mapping with satellite imagery', 'doi:10.1234/porto.1'])
    make_pdf(os.path.join(State.pdfs, 'Sub pasta', 'Aléa côtier.PDF'),
             ['Satellite imagery for coastal flood hazard mapping', 'doi:10.1234/lyon.2'],
             compress=True, coded=True)
    make_pdf(os.path.join(State.pdfs, 'Água subterrânea – Évora.pdf'),
             ['Groundwater quality in olive orchards of the Alentejo', 'doi:10.1234/evora.3'],
             compress=True)
    with open(os.path.join(State.pdfs, 'danificado.pdf'), 'wb') as fh:
        fh.write(b'%PDF-1.4 nothing here')
    State.plugin.run()
    screenshot('dialog')
    dlg = analyse()
    screenshot('results')
    states = sorted(dlg.table.item(r, 0).data(256) for r in range(dlg.table.rowCount()))
    assert states == ['doi', 'doi', 'doi', 'ilegivel'], (states, dlg.log.toPlainText())
    points, lines, articles, similar = group_layers()
    assert points.featureCount() == 4, points.featureCount()
    assert lines.featureCount() >= 2, lines.featureCount()
    assert articles.featureCount() == 4, articles.featureCount()
    assert all(lyr.isValid() for lyr in (points, lines, articles, similar))
    names = {f['nome'] for f in points.getFeatures()}
    assert 'Universidade de Évora' in names, names
    files = {f['ficheiro'] for f in articles.getFeatures()}
    assert os.path.join('Sub pasta', 'Aléa côtier.PDF') in files, files


def test_saved_files():
    gpkg = os.path.join(State.out, 'scholar_atlas.gpkg')
    for lyr in group_layers():
        assert same_file(lyr, gpkg), 'not read from the GeoPackage: ' + lyr.source()
    for name in ('grafo_artigos.graphml', 'grafo_instituicoes.graphml'):
        xml.dom.minidom.parse(os.path.join(State.out, name))
    with open(os.path.join(State.out, 'artigos.csv'), encoding='utf-8-sig') as fh:
        text = fh.read()
    assert 'Évora' in text and '\n\n' not in text, text


def test_map_is_drawn():
    canvas = qgis.utils.iface.mapCanvas()
    canvas.setExtent(group_layers()[0].extent())
    canvas.refresh()
    canvas.waitWhileRendering()
    settle(1)
    image = canvas.grab().toImage()
    colours = {image.pixel(x, y) for x in range(0, image.width(), 2)
               for y in range(0, image.height(), 2)}
    assert len(colours) > 1, 'the map is blank'
    qgis.utils.iface.mainWindow().grab().save(os.path.join(OUT, 'qgis.png'))


def test_repeat_with_locked_files():
    """The GeoPackage is open in QGIS and, on Windows, a CSV open in Excel."""
    csv_path = os.path.join(State.out, 'artigos.csv')
    handle = None
    if os.name == 'nt':
        import ctypes
        create = ctypes.windll.kernel32.CreateFileW
        create.restype = ctypes.c_void_p
        # GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING: what Excel does
        handle = create(csv_path, 0x80000000, 1, None, 3, 0, None)
        assert handle != ctypes.c_void_p(-1).value, 'could not lock the CSV'
    try:
        dlg = analyse()
    finally:
        if handle is not None:
            ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(handle))
    assert os.path.exists(os.path.join(State.out, 'artigos_2.csv')), dlg.log.toPlainText()
    assert '_2' in dlg.summary.text(), dlg.summary.text()
    second = group_layers(' (2)')
    assert len(second) == 4
    assert all(same_file(lyr, os.path.join(State.out, 'scholar_atlas_2.gpkg'))
               for lyr in second), [lyr.source() for lyr in second]
    assert all(lyr.isValid() and lyr.featureCount() >= 0 for lyr in group_layers())


def test_earlier_results_are_kept():
    """Also when the project that is open does not use them."""
    project = QgsProject.instance()
    root = project.layerTreeRoot()
    project.removeMapLayers([lyr.id() for lyr in group_layers(' (2)')])
    root.removeChildNode(root.findGroup('Scholar Atlas (2)'))
    before = {}
    for name in os.listdir(State.out):
        if not name.endswith(('-wal', '-shm')):
            with open(os.path.join(State.out, name), 'rb') as fh:
                before[name] = fh.read()
    analyse()
    for name in ('scholar_atlas_2.gpkg', 'artigos.csv', 'artigos_2.csv',
                 'grafo_artigos.graphml', 'grafo_instituicoes_2.graphml'):
        with open(os.path.join(State.out, name), 'rb') as fh:
            assert fh.read() == before[name], name + ' was changed'
    assert all(same_file(lyr, os.path.join(State.out, 'scholar_atlas_3.gpkg'))
               for lyr in group_layers(' (2)'))


def test_rules():
    """Rules that do not depend on the window."""
    pipeline, openalex = module('core.pipeline'), module('core.openalex')
    export, i18n = module('core.graph_export'), module('i18n')
    folder = os.path.join(State.base, 'regras')
    os.makedirs(folder)

    # Unreadable PDFs are not compared by their file names
    for name in ('scan_001.pdf', 'scan_002.pdf'):
        with open(os.path.join(folder, name), 'wb') as fh:
            fh.write(b'%PDF-1.4 nothing here')
    result = pipeline.run(folder, use_openalex=False)
    assert result['arestas'] == [], result['arestas']
    assert result['resumo']['comunidades_tematicas'] == 0, result['resumo']

    # A password is reported as such
    writer = sys.modules[NAME + '.vendor.pypdf'].PdfWriter()
    writer.add_blank_page(200, 200)
    writer.encrypt('secret', algorithm='RC4-128')
    path = os.path.join(folder, 'protected.pdf')
    writer.write(path)
    error = module('core.pdf_extract').extract_pdf(path)['erro']
    assert error == i18n.tr('PDF protegido por palavra-passe'), error

    # Similar articles stay linked when they have several institutions, and
    # large consortia are still left out
    def links(size, **options):
        titles = ['coastal flood mapping satellite imagery lisbon',
                  'coastal flood hazard satellite radar porto']

        def fetch(url):
            url = urllib.parse.unquote(url)
            if '/works/doi:' in url:
                n = int(url.split('doi:10.1234/')[1].split('?')[0])
                return 200, json.dumps({
                    'id': 'W%d' % n, 'display_name': titles[n], 'authorships': [
                        {'author': {'id': 'A%d' % n}, 'institutions': [
                            {'id': 'I%d' % (100 * n + k), 'display_name': 'x'}
                            for k in range(size)]}]})
            return 200, json.dumps({'results': []})

        def extract(path):
            n = int(os.path.basename(path)[0])
            return {'doi': '10.1234/%d' % n, 'titulo': titles[n], 'texto': titles[n]}
        pair = os.path.join(folder, 'pair')
        os.makedirs(pair, exist_ok=True)
        for n in range(2):
            open(os.path.join(pair, '%d.pdf' % n), 'w').close()
        client = openalex.OpenAlexClient(fetch=fetch, delay=0)
        out = pipeline.run(pair, client=client, extractor=extract, **options)
        return len([x for x in out['ligacoes'] if x['tipo'] == 'tematica'])
    assert [links(n) for n in (1, 2, 5, 6)] == [1, 4, 25, 0]
    assert links(6, min_weight=0) == 36

    # What was not found is asked again after some days; what was found is not
    cache, calls = os.path.join(folder, 'cache.json'), []

    def fetch(url):
        calls.append(url)
        return (200, '{"id": "W1"}') if 'found' in url else (404, '')

    def ask(days, answer=fetch):
        real = openalex._today
        openalex._today = lambda: real() + days
        try:
            client = openalex.OpenAlexClient(cache_path=cache, fetch=answer, delay=0, retries=0)
            found = [client.work_by_doi('10.1234/' + d) for d in ('found', 'new')]
            client.save_cache()
        finally:
            openalex._today = real
        return found, len(calls)
    assert ask(0) == ([{'id': 'W1'}, None], 2)
    assert ask(6)[1] == 2 and ask(8)[1] == 3

    def unreachable(url):
        raise OSError('no network')
    assert ask(30, unreachable) == ([{'id': 'W1'}, None], 3)

    # Decimal comma for Excel in Portuguese and French
    before = i18n.language()
    try:
        for code, text in (('pt', '0,25'), ('fr', '0,25'), ('en', '0.25')):
            i18n.set_language(code)
            path = os.path.join(folder, code + '.csv')
            export._csv(path, ['a', 'b'], [['10.1/x', 0.25]])
            with open(path, encoding='utf-8-sig') as fh:
                assert fh.read().split() == ['a;b', '10.1/x;' + text], code
    finally:
        i18n.set_language(before)


def test_keyboard_and_screen_readers():
    from qgis.PyQt.QtCore import Qt
    from qgis.PyQt.QtTest import QTest
    enum = module('layers').enum
    State.plugin.run()
    dlg = State.plugin.dlg
    if dlg.new_btn.isVisible():
        dlg.new_btn.click()
    dlg.activateWindow()
    settle()
    opened = []
    dlg.key_hint.setOpenExternalLinks(False)
    dlg.key_hint.linkActivated.connect(opened.append)
    dlg.show_key.setFocus()
    QTest.keyClick(dlg.show_key, enum(Qt, 'Key', 'Key_Tab'))  # to the text
    QTest.keyClick(dlg.key_hint, enum(Qt, 'Key', 'Key_Tab'))  # to the link in it
    QTest.keyClick(dlg.key_hint, enum(Qt, 'Key', 'Key_Return'))
    assert opened == ['https://openalex.org/signup'], opened
    for field in (dlg.folder.lineEdit(), dlg.out_dir.lineEdit(), dlg.threshold, dlg.top_k,
                  dlg.min_weight, dlg.api_key):
        assert field.accessibleName(), field
    dlg.results_btn.click()
    settle()
    # The arrow keys show the full text of each row
    dlg.table.setCurrentCell(0, 0)
    first = dlg.detail.text()
    QTest.keyClick(dlg.table, enum(Qt, 'Key', 'Key_Down'))
    assert dlg.detail.isVisible() and dlg.detail.text() != first
    assert dlg.table.item(1, 3).text() in dlg.detail.text(), dlg.detail.text()
    # Widths chosen by the user survive a change of window size
    dlg.table.setColumnWidth(1, 222)
    dlg.resize(dlg.width() + 40, dlg.height())
    settle()
    assert dlg.table.columnWidth(1) == 222, dlg.table.columnWidth(1)


def test_warnings_and_back_to_results():
    """A DOI that belongs to another article, and an article OpenAlex cannot answer for."""
    openalex = module('core.openalex')
    pdfs, out = State.pdfs, State.out
    State.pdfs, State.out = os.path.join(State.base, 'Avisos'), ''
    os.makedirs(State.pdfs)
    make_pdf(os.path.join(State.pdfs, 'outro.pdf'),
             ['Urban heat islands in Mediterranean cities', 'doi:10.1234/lyon.2'])
    make_pdf(os.path.join(State.pdfs, 'falha.pdf'),
             ['Olive tree phenology under drought stress', 'doi:10.1234/falha.9'])

    def failing(url, timeout=30):
        return (400, '') if 'falha.9' in url else fake_openalex(url, timeout)
    openalex._qgis_fetch = failing
    try:
        dlg = analyse()
        screenshot('warnings')
        rows = {dlg.table.item(r, 1).text(): r for r in range(dlg.table.rowCount())}
        states = {f: dlg.table.item(r, 0).data(256) for f, r in rows.items()}
        assert states == {'outro.pdf': 'titulo_diferente', 'falha.pdf': 'sem_resposta'}, states
        assert 'Urban heat' in dlg.table.item(rows['outro.pdf'], 3).text()
        assert dlg.problems.isVisible() and '2' in dlg.problems.text(), dlg.problems.text()
        assert dlg.table.columnWidth(3) >= 0.3 * dlg.table.viewport().width()
        assert not dlg.new_btn.hasFocus(), 'a key press would hide the results'
        dlg.new_btn.click()
        assert dlg.cfg_scroll.isVisible() and not dlg.table.isVisible()
        dlg.results_btn.click()
        assert dlg.table.isVisible() and dlg.table.rowCount() == 2
        assert not dlg.run_btn.isVisible() and not dlg.results_btn.isVisible()
    finally:
        openalex._qgis_fetch = fake_openalex
        State.pdfs, State.out = pdfs, out
        group = QgsProject.instance().layerTreeRoot().findGroup('Scholar Atlas (3)')
        if group is not None:
            QgsProject.instance().layerTreeRoot().removeChildNode(group)


def test_cache():
    path = os.path.join(QgsApplication.qgisSettingsDirPath(), NAME, 'cache_openalex.json')
    with open(path, encoding='utf-8') as fh:
        assert any('evora' in key for key in json.load(fh)), 'the cache is empty'


def test_cancel():
    os.remove(os.path.join(QgsApplication.qgisSettingsDirPath(), NAME, 'cache_openalex.json'))
    dlg = analyse(cancel=True)
    tr = module('i18n').tr
    assert dlg.status.text() == tr('Análise cancelada. Nada foi adicionado ao projeto.')
    root = QgsProject.instance().layerTreeRoot()
    assert root.findGroup('Scholar Atlas (3)') is None, 'a cancelled analysis added layers'


def test_languages():
    analyse()
    texts, summaries = {}, set()
    for code in ('pt', 'en', 'fr'):
        old = State.plugin.dlg
        old.language.setCurrentIndex(old.language.findData(code))
        # Picking the language already selected changes nothing
        if QgsSettings().value('scholar_atlas/lingua') == code:
            wait(lambda: State.plugin.dlg is not old, 'the window in ' + code, 10)
        settle()
        texts[code] = State.plugin.dlg.run_btn.text()
        screenshot('dialog_' + code)
        # The last results are still there, in the new language
        State.plugin.dlg.results_btn.click()
        assert State.plugin.dlg.table.rowCount() == 4
        summaries.add(State.plugin.dlg.summary.text())
        screenshot('results_' + code)
        State.plugin.dlg.new_btn.click()
    assert len(set(texts.values())) == 3, texts
    assert len(summaries) == 3, summaries


def test_delete_stored_responses():
    path = os.path.join(QgsApplication.qgisSettingsDirPath(), NAME, 'cache_openalex.json')
    assert os.path.exists(path)
    State.plugin.dlg.cache_btn.click()
    assert not os.path.exists(path)


def test_reload():
    assert qgis.utils.reloadPlugin(NAME) is not False
    State.plugin = qgis.utils.plugins[NAME]
    State.plugin.run()
    assert State.plugin.dlg.isVisible()
    assert qgis.utils.unloadPlugin(NAME), 'QGIS could not unload the plugin'


TESTS = [test_install_and_start, test_real_https_connection, test_pdf_readers, test_analysis,
         test_saved_files, test_map_is_drawn, test_repeat_with_locked_files,
         test_earlier_results_are_kept, test_rules, test_keyboard_and_screen_readers,
         test_warnings_and_back_to_results, test_cache, test_cancel, test_languages,
         test_delete_stored_responses, test_reload]


def main():
    say('QGIS %s, Qt %s, Python %s, %s' % (Qgis.QGIS_VERSION, QT_VERSION_STR,
                                          platform.python_version(), platform.platform()))
    # QGIS shows Python errors raised in slots in a window; here they are failures
    sys.excepthook = lambda *exc: failures.append('slot') or say(
        'ERROR in a slot\n' + ''.join(traceback.format_exception(*exc)))
    for test in TESTS:
        try:
            test()
            say('ok    ' + test.__name__)
        except Exception:  # noqa: BLE001
            failures.append(test.__name__)
            say('FAIL  %s\n%s' % (test.__name__, traceback.format_exc()))
    finish()


def timed_out():
    failures.append('watchdog')
    say('The test did not finish in %d s' % WATCHDOG_S)
    finish()


# The watchdog also fires inside a modal window, which has its own event loop
QTimer.singleShot(WATCHDOG_S * 1000, timed_out)
QTimer.singleShot(3000, main)
