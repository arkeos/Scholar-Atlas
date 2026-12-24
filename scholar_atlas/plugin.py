# -*- coding: utf-8 -*-
import os
import shutil
import traceback

from qgis.core import (Qgis, QgsApplication, QgsCoordinateReferenceSystem,
                       QgsCoordinateTransform, QgsMessageLog, QgsProject, QgsSettings, QgsTask)
from qgis.PyQt.QtCore import pyqtSignal
from qgis.PyQt.QtGui import QIcon
try:  # Qt6 / QGIS 4: QAction está em QtGui
    from qgis.PyQt.QtGui import QAction
except ImportError:  # Qt5 / QGIS 3
    from qgis.PyQt.QtWidgets import QAction

from .core import pipeline
from .core.graph_export import export_all
from .i18n import resolve, set_language, tn, tr
from .layers import add_to_project, build_layers, enum, save_to_gpkg

TAG = 'Scholar Atlas'  # nome próprio: igual em todas as línguas
OLD_PREFIX = 'rede_artigos'  # nome interno até à versão 0.4.0
PREFIX = 'scholar_atlas'


def migrate_old_profile():
    """Copia, uma única vez, as definições (incluindo a chave da API) e a
    cache guardadas com o nome antigo do plugin. Os originais não são
    apagados."""
    st = QgsSettings()
    if st.value(PREFIX + '/migrado', False, type=bool):
        return
    st.beginGroup(OLD_PREFIX)
    old = {k: st.value(k) for k in st.allKeys()}
    st.endGroup()
    for key, value in old.items():
        if not st.contains('%s/%s' % (PREFIX, key)):
            st.setValue('%s/%s' % (PREFIX, key), value)
    base = QgsApplication.qgisSettingsDirPath()
    src = os.path.join(base, OLD_PREFIX, 'cache_openalex.json')
    dst = os.path.join(base, PREFIX, 'cache_openalex.json')
    try:
        if os.path.exists(src) and not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
    except OSError as e:  # a cache volta a ser criada na próxima análise
        log(str(e), 'Warning')
    st.setValue(PREFIX + '/migrado', True)


def apply_language():
    """Ativa a língua escolhida na janela ou, por defeito, a do QGIS."""
    set_language(resolve(QgsSettings().value('scholar_atlas/lingua', '') or '',
                         QgsApplication.locale()))


def log(msg, level='Info'):
    QgsMessageLog.logMessage(msg, TAG, enum(Qgis, 'MessageLevel', level))


def _free_gpkg_path(path):
    """Se o GeoPackage já está aberto no projeto (análise anterior para a
    mesma pasta), não o sobrescreve: as camadas antigas ficariam inválidas
    (e no Windows o ficheiro está bloqueado). Usa scholar_atlas_2.gpkg, etc."""
    def in_use(p):
        norm = os.path.normcase(os.path.abspath(p))
        for lyr in QgsProject.instance().mapLayers().values():
            src = lyr.source().split('|')[0]
            if src and os.path.normcase(os.path.abspath(src)) == norm:
                return True
        return False
    base, ext = os.path.splitext(path)
    k, cand = 1, path
    while in_use(cand):
        k += 1
        cand = '%s_%d%s' % (base, k, ext)
    return cand


class ScholarAtlasTask(QgsTask):
    """Corre o processamento em segundo plano para não bloquear o QGIS."""
    statusChanged = pyqtSignal(str)

    def __init__(self, params, on_finished):
        super().__init__(tr('Scholar Atlas: a analisar PDFs'),
                         enum(QgsTask, 'Flag', 'CanCancel'))
        self.params = params
        self.on_finished = on_finished
        self.result = None
        self.error = None
        self.canceled_by_user = False
        self.unsaved = 0

    def run(self):
        p = self.params
        cache = os.path.join(QgsApplication.qgisSettingsDirPath(), PREFIX,
                             'cache_openalex.json')
        try:
            self.result = pipeline.run(
                p['folder'], recursive=p['recursive'], use_openalex=p['use_openalex'],
                mailto=p['mailto'], api_key=p['api_key'], cache_path=cache,
                threshold=p['threshold'], top_k=p['top_k'],
                min_weight=p.get('min_weight', 0.2),
                progress=self.setProgress, log=log, is_canceled=self.isCanceled,
                status=self.statusChanged.emit)
            if p['out_dir'] and self.result.get('artigos'):
                self.statusChanged.emit(tr('A gravar os resultados'))
                try:
                    for f in export_all(self.result, p['out_dir'], self._not_saved):
                        log(tr('Gravado: %s') % f)
                except OSError as e:  # pasta de resultados inacessível
                    self._not_saved(p['out_dir'], e)
            return True
        except pipeline.Canceled:
            self.canceled_by_user = True
            return False
        except Exception:  # noqa: BLE001
            self.error = traceback.format_exc()
            return False

    def _not_saved(self, path, error):
        self.unsaved += 1
        log(tr('Não foi possível gravar %s: %s') % (path, error), 'Warning')

    def finished(self, ok):
        self.on_finished(self, ok)


class ScholarAtlasPlugin(object):
    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.task = None
        self.dlg = None
        self.menu = ''

    def initGui(self):
        migrate_old_profile()
        apply_language()
        icon = QIcon(os.path.join(os.path.dirname(__file__), 'icon.svg'))
        self.action = QAction(icon, '', self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self._add_menu()
        self.iface.addVectorToolBarIcon(self.action)
        QgsApplication.messageLog().messageReceived.connect(self._on_log)

    def _add_menu(self):
        self.action.setText('Scholar Atlas…')
        self.action.setToolTip(tr('Mapa e grafo de artigos científicos e instituições'))
        self.menu = '&' + TAG
        self.iface.addPluginToVectorMenu(self.menu, self.action)

    def _change_language(self):
        """Muda a língua sem reiniciar o QGIS: refaz o menu e a janela, que
        recupera os valores dos campos a partir das definições guardadas."""
        old = self.dlg
        self.iface.removePluginVectorMenu(self.menu, self.action)
        apply_language()
        self._add_menu()
        self.dlg = None
        geometry = old.geometry()
        self.run()
        self.dlg.setGeometry(geometry)
        self.dlg.language.setFocus()
        old.hide()
        old.deleteLater()

    def unload(self):
        try:
            QgsApplication.messageLog().messageReceived.disconnect(self._on_log)
        except (TypeError, RuntimeError):
            pass  # já estava desligado
        if self.task is not None:
            # A tarefa pode terminar depois de o plugin ser descarregado
            # (ex.: ao recarregar o plugin): desliga-a da janela e do plugin.
            task = self.task
            task.on_finished = lambda *args: None
            for sig in (task.progressChanged, task.statusChanged):
                try:
                    sig.disconnect()
                except (TypeError, RuntimeError):
                    pass  # já estava desligado
            task.cancel()
            self.task = None
        if self.dlg is not None:
            self.dlg.close()
            self.dlg.deleteLater()
            self.dlg = None
        self.iface.removePluginVectorMenu(self.menu, self.action)
        self.iface.removeVectorToolBarIcon(self.action)

    def _on_log(self, message, tag, level):
        if tag == TAG and self.dlg is not None:
            self.dlg.append_log(message)

    def run(self):
        """Abre a janela (ou volta a mostrá-la, se já existir)."""
        if self.dlg is None:
            from .dialog import ScholarAtlasDialog
            self.dlg = ScholarAtlasDialog(self.iface.mainWindow())
            self.dlg.run_requested.connect(self._start)
            self.dlg.cancel_requested.connect(self._cancel)
            self.dlg.language_changed.connect(self._change_language)
        self.dlg.show()
        self.dlg.raise_()
        self.dlg.activateWindow()

    def _start(self, params):
        if self.task is not None:
            return
        self.dlg.set_running()  # limpa o registo da análise anterior
        log(tr('Início da análise: %s') % params['folder'])
        self.task = ScholarAtlasTask(params, self._done)
        self.task.progressChanged.connect(self.dlg.set_progress)
        self.task.statusChanged.connect(self.dlg.set_status)
        QgsApplication.taskManager().addTask(self.task)

    def _cancel(self):
        if self.task is not None:
            self.task.cancel()

    def _done(self, task, ok):
        self.task = None
        bar = self.iface.messageBar()
        dlg_visible = self.dlg is not None and self.dlg.isVisible()
        res = task.result or {}
        files = res.get('ficheiros', [])
        if not ok:
            if task.canceled_by_user:
                self._finish_dialog(False, '', files)
                if not dlg_visible:
                    bar.pushMessage(TAG, tr('Análise cancelada.'),
                                    level=enum(Qgis, 'MessageLevel', 'Warning'))
            else:
                log(task.error or tr('Erro desconhecido'), 'Critical')
                self._finish_dialog(False, '', files, error=True)
                bar.pushMessage(TAG, tr('A análise falhou. Veja os detalhes na janela do plugin.'),
                                level=enum(Qgis, 'MessageLevel', 'Critical'))
            return
        r = res['resumo']
        if not res['artigos']:
            self._finish_dialog(False, tr('Não foram encontrados PDFs na pasta.'), files, error=True)
            return
        try:
            layers = build_layers(res)
            out_dir = task.params['out_dir']
            if out_dir:
                try:
                    gpkg = _free_gpkg_path(os.path.join(out_dir, 'scholar_atlas.gpkg'))
                    layers = save_to_gpkg(layers, gpkg)
                    log(tr('Gravado: %s') % gpkg)
                except Exception as e:  # noqa: BLE001
                    # Não perde a análise: as camadas ficam em memória
                    task.unsaved += 1
                    log(tr('GeoPackage não gravado; as camadas ficam só em memória: %s') % e,
                        'Warning')
            add_to_project(layers)
            self._zoom(layers[0])
        except Exception:  # noqa: BLE001
            log(traceback.format_exc(), 'Critical')
            self._finish_dialog(False, tr('Erro ao criar as camadas.'), files, error=True)
            bar.pushMessage(TAG, tr('Erro ao criar as camadas. Veja os detalhes na janela do plugin.'),
                            level=enum(Qgis, 'MessageLevel', 'Critical'))
            return
        problems, summary = self._summary(r, task.unsaved)
        no_map = self._cause(r.get('sem_mapa'))
        self._finish_dialog(True, summary, files, task.params['out_dir'], no_map=no_map,
                            problems=problems)
        summary = ' '.join(t for t in (problems, summary) if t)
        if no_map:
            summary = '%s %s %s' % (tr('Análise concluída, mas sem mapa.'), no_map, summary)
        log(tr('Concluído: %s') % summary)
        level = 'Success'
        if r.get('erros_rede') or task.unsaved or no_map:
            level = 'Warning'
        bar.pushMessage(TAG, summary, level=enum(Qgis, 'MessageLevel', level), duration=15)

    @staticmethod
    def _cause(code):
        """Causa de um mapa vazio ou de respostas em falta, e o que fazer."""
        return {
            'desligado': tr('O OpenAlex está desligado, e sem ele não há instituições para '
                            'localizar. Para ter mapa, ative-o e analise de novo.'),
            'chave': tr('O OpenAlex recusou o pedido. Confirme a chave da API e analise de '
                        'novo.'),
            'limite': tr('O limite diário de pedidos do OpenAlex esgotou-se. Tente mais tarde '
                         'ou use uma chave da API.'),
            'rede': tr('O OpenAlex não respondeu. Confirme a ligação à Internet e analise de '
                       'novo.'),
            'ilegiveis': tr('Nenhum dos PDFs tem texto legível (digitalizados ou '
                            'danificados).'),
            'sem_instituicoes': tr('Não foram encontradas instituições com localização para '
                                   'estes artigos. Veja o detalhe de cada ficheiro na tabela.'),
        }.get(code, '')

    @classmethod
    def _summary(cls, r, unsaved=0):
        """(o que o utilizador tem de ver, resto do resumo)"""
        articles = tn('%d artigo analisado', '%d artigos analisados', r.get('artigos', 0))
        no_map = bool(r.get('sem_mapa'))
        if no_map:
            parts = [articles + '.']
        else:
            parts = [tr('%s. No mapa: %s e %s.') % (
                articles,
                tn('%d instituição', '%d instituições',
                   r.get('instituicoes', 0) - r.get('instituicoes_sem_coord', 0)),
                tn('%d ligação', '%d ligações', r.get('ligacoes_mapa', 0)))]
            if r.get('instituicoes_sem_coord'):
                parts.append(tn('%d instituição sem coordenadas ficou fora do mapa.',
                                '%d instituições sem coordenadas ficaram fora do mapa.',
                                r['instituicoes_sem_coord']))
        if r.get('ilegiveis'):
            parts.append(tn('%d PDF não pôde ser lido.', '%d PDFs não puderam ser lidos.',
                            r['ilegiveis']))
        if r.get('comunidades_tematicas') and not no_map:
            parts.append(tn('%d comunidade temática (cores dos pontos).',
                            '%d comunidades temáticas (cores dos pontos).',
                            r['comunidades_tematicas']))
        if r.get('ligacoes_filtradas') and not no_map:
            parts.append(tn('%d ligação fraca, abaixo do peso mínimo, não foi incluída.',
                            '%d ligações fracas, abaixo do peso mínimo, não foram incluídas.',
                            r['ligacoes_filtradas']))
        problems = []
        attention = r.get('atencao', 0)
        if attention:
            problems.append(tn('%d ficheiro precisa de atenção (ver tabela).',
                               '%d ficheiros precisam de atenção (ver tabela).', attention))
        if r.get('erros_rede') and not no_map:
            if r.get('erro_openalex') in ('chave', 'limite'):
                problems.append(cls._cause(r['erro_openalex']))
            problems.append(tr('Houve erros de ligação ao OpenAlex: veja o registo detalhado.'))
        if unsaved:
            problems.append(tr('Alguns resultados não foram gravados: veja o registo detalhado.'))
        return ' '.join(problems), ' '.join(parts)

    def _finish_dialog(self, ok, summary, files, out_dir='', error=False, no_map='',
                       problems=''):
        if self.dlg is not None:
            self.dlg.set_finished(ok, summary, files, out_dir, error, no_map, problems)

    def _zoom(self, lyr):
        if lyr.featureCount() == 0:
            return
        canvas = self.iface.mapCanvas()
        ext = lyr.extent()
        dest = canvas.mapSettings().destinationCrs()
        src = QgsCoordinateReferenceSystem('EPSG:4326')
        if dest.isValid() and dest != src:
            try:
                ext = QgsCoordinateTransform(src, dest, QgsProject.instance()).transformBoundingBox(ext)
            except Exception:  # noqa: BLE001
                return
        if ext.width() == 0 or ext.height() == 0:
            ext.grow(0.5 if dest == src or not dest.isValid() else 50000)
        else:
            ext.scale(1.15)
        canvas.setExtent(ext)
        canvas.refresh()
