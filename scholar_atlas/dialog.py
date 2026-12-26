# -*- coding: utf-8 -*-
"""Janela do plugin: configuração, progresso e resultados num só sítio.

A janela não é modal: o utilizador pode continuar a usar o QGIS, fechar a
janela (a análise continua em segundo plano) e voltar a abri-la pelo menu.
"""
import os
import time

from qgis.core import QgsSettings
from qgis.gui import QgsFileWidget
from qgis.PyQt.QtCore import QEvent, QPoint, QRect, Qt, QTimer, QUrl, pyqtSignal
from qgis.PyQt.QtGui import QBrush, QColor, QDesktopServices
from qgis.PyQt.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog,
                                 QDoubleSpinBox,
                                 QGroupBox, QHBoxLayout, QHeaderView, QLabel,
                                 QGridLayout, QScrollArea, QFrame,
                                 QLineEdit, QPlainTextEdit, QProgressBar, QPushButton,
                                 QSpinBox, QTableWidget, QTableWidgetItem, QToolButton,
                                 QVBoxLayout, QWidget)

from .core import pipeline
from .core.pdf_extract import available_backends
from .i18n import LANGUAGES, decimal, tn, tr
from .layers import enum

S = 'scholar_atlas/'
SIGNUP_URL = 'https://openalex.org/signup'
# Cada cor tem uma versão para fundos claros e outra para fundos escuros
ERR = ('#b02a37', '#ff8a94')
WARN = ('#8a5a00', '#f0b840')
GOOD = ('#1e7e34', '#6fd68a')
MIN_CONTRAST = 4.5

# Ordem da tabela: primeiro o que precisa de atenção.
STATE_ORDER = [pipeline.ST_UNREADABLE, pipeline.ST_MISMATCH, pipeline.ST_NOT_FOUND,
               pipeline.ST_NO_ANSWER, pipeline.ST_OFF_MAP,
               pipeline.ST_TITLE, pipeline.ST_PDF_AFF, pipeline.ST_TEXT_ONLY,
               pipeline.ST_DUPLICATE, pipeline.ST_DOI]
# A cor é só um reforço: o estado está sempre escrito por extenso.
STATE_COLORS = {pipeline.ST_DOI: GOOD, pipeline.ST_TITLE: WARN,
                pipeline.ST_PDF_AFF: WARN, pipeline.ST_OFF_MAP: WARN,
                pipeline.ST_MISMATCH: WARN, pipeline.ST_NO_ANSWER: WARN,
                pipeline.ST_NOT_FOUND: ERR, pipeline.ST_UNREADABLE: ERR}


def _luminance(color):
    def linear(v):
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return (0.2126 * linear(color.redF()) + 0.7152 * linear(color.greenF()) +
            0.0722 * linear(color.blueF()))


def _contrast(a, b):
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _background(widget):
    """Cor de fundo realmente desenhada (a mais frequente). Os temas do QGIS
    são folhas de estilo e nem sempre coincidem com a paleta do Qt. Lê-se da
    janela, porque os rótulos são transparentes."""
    window = widget.window()
    area = QRect(widget.mapTo(window, QPoint(0, 0)), widget.size())
    image = window.grab(area).toImage()
    counts = {}
    for x in range(0, image.width(), 4):
        for y in range(0, image.height(), 4):
            rgb = image.pixel(x, y)
            counts[rgb] = counts.get(rgb, 0) + 1
    if not counts:
        return widget.palette().color(widget.backgroundRole())
    return QColor(max(counts, key=counts.get))


def _readable(pair, background):
    """Versão da cor que se lê bem sobre o fundo; em fundos de tom médio,
    onde nenhuma serve, preto ou branco (o texto diz sempre o estado)."""
    for name in pair:
        if _contrast(QColor(name), background) >= MIN_CONTRAST:
            return name
    return max(('#000000', '#ffffff'), key=lambda n: _contrast(QColor(n), background))


def _hint(text):
    lbl = QLabel(text)
    lbl.setWordWrap(True)
    lbl.setTextFormat(enum(Qt, 'TextFormat', 'RichText'))
    lbl.setOpenExternalLinks(True)
    if '<a ' in text:  # por defeito, o Qt só deixa abrir ligações com o rato
        lbl.setTextInteractionFlags(enum(Qt, 'TextInteractionFlag', 'LinksAccessibleByMouse') |
                                    enum(Qt, 'TextInteractionFlag', 'LinksAccessibleByKeyboard'))
    font = lbl.font()
    font.setPointSizeF(font.pointSizeF() * 0.92)
    lbl.setFont(font)
    return lbl


def _plain_label(text):
    """'&Pasta com os PDFs:' -> 'Pasta com os PDFs'"""
    return text.replace('&', '').rstrip(': \u00a0')


def _folder_field(title):
    """Campo para escolher uma pasta. O QgsFileWidget não recebe o foco nem diz
    o nome do campo aos leitores de ecrã: isso cabe à caixa de texto e ao botão."""
    field = QgsFileWidget()
    field.setStorageMode(enum(QgsFileWidget, 'StorageMode', 'GetDirectory'))
    field.setDialogTitle(title)
    for button in field.findChildren(QToolButton):
        if button.parent() is field:
            button.setAccessibleName(tr('Procurar: %s') % title)
            button.setToolTip(tr('Procurar: %s') % title)
    return field


class _Form(QGridLayout):
    """Grelha de duas colunas (rótulo | campo). Ao contrário do QFormLayout,
    calcula bem a altura dos textos de ajuda com várias linhas."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setColumnStretch(1, 1)
        self._row = 0

    def addRow(self, label, field=None):  # noqa: N802 - mesmo nome que QFormLayout
        if field is None:  # widget a ocupar as duas colunas
            self.addWidget(label, self._row, 0, 1, 2)
        else:
            if isinstance(label, str):
                label = QLabel(label) if label else None
                if label is not None and isinstance(field, QWidget):
                    target = field.lineEdit() if isinstance(field, QgsFileWidget) else field
                    label.setBuddy(target)
                    target.setAccessibleName(_plain_label(label.text()))
            if label is not None:
                self.addWidget(label, self._row, 0)
            if isinstance(field, QWidget):
                self.addWidget(field, self._row, 1)
            else:
                self.addLayout(field, self._row, 1)
        self._row += 1


class ScholarAtlasDialog(QDialog):
    run_requested = pyqtSignal(dict)
    cancel_requested = pyqtSignal()
    language_changed = pyqtSignal()
    clear_cache_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Scholar Atlas')
        self.setMinimumWidth(640)
        self._running = False
        self._out_dir = ''
        self._folder_error = False
        self._failed = False
        self._can_open = False
        st = QgsSettings()
        lay = QVBoxLayout(self)

        intro = QLabel(tr('Escolha uma pasta com artigos em PDF. O plugin identifica cada '
                       'artigo, localiza as instituições dos autores e desenha no mapa as '
                       'ligações entre elas, por coautoria e por semelhança de tema.'))
        intro.setWordWrap(True)
        lay.addWidget(intro)

        self.cfg = QWidget()
        cfg = QVBoxLayout(self.cfg)
        cfg.setContentsMargins(0, 0, 0, 0)

        # --- Língua ----------------------------------------------------
        lang_row = QHBoxLayout()
        lang_label = QLabel('Língua / Language / Langue:')
        self.language = QComboBox()
        self.language.addItem(tr('Automática (a do QGIS)'), '')
        for code, name in LANGUAGES:
            self.language.addItem(name, code)
        self.language.setCurrentIndex(
            max(0, self.language.findData(st.value(S + 'lingua', '') or '')))
        self.language.currentIndexChanged.connect(self._language_chosen)
        lang_label.setBuddy(self.language)
        lang_row.addStretch(1)
        lang_row.addWidget(lang_label)
        lang_row.addWidget(self.language)
        cfg.addLayout(lang_row)

        # --- 1. Artigos ------------------------------------------------
        g1 = QGroupBox(tr('1. Artigos'))
        f1 = _Form(g1)
        self.folder = _folder_field(tr('Pasta com os artigos em PDF'))
        self.folder.setFilePath(st.value(S + 'pasta', ''))
        f1.addRow(tr('&Pasta com os PDFs:'), self.folder)
        self.recursive = QCheckBox(tr('Incluir &subpastas'))
        self.recursive.setChecked(st.value(S + 'subpastas', True, type=bool))
        f1.addRow('', self.recursive)
        self.pdf_count = QLabel('')
        self.pdf_count.setWordWrap(True)
        self.pdf_count.setAccessibleName(tr('PDFs encontrados na pasta'))
        f1.addRow('', self.pdf_count)
        cfg.addWidget(g1)

        # --- 2. Identificação -----------------------------------------
        g2 = QGroupBox(tr('2. Identificação dos artigos (OpenAlex)'))
        f2 = _Form(g2)
        self.use_oa = QCheckBox(tr('Consultar o &OpenAlex (precisa de Internet)'))
        self.use_oa.setChecked(st.value(S + 'openalex', True, type=bool))
        f2.addRow(self.use_oa)
        f2.addRow(_hint(tr('Só são enviados o DOI, o título e, quando faltam, os nomes das '
                        'instituições de cada artigo: os PDFs não saem do seu computador. '
                           'Sem o OpenAlex não há autores nem instituições, e por isso não '
                           'há mapa, só a análise temática.')))
        key_row = QHBoxLayout()
        self.api_key = QLineEdit(st.value(S + 'api_key', ''))
        self.api_key.setEchoMode(enum(QLineEdit, 'EchoMode', 'Password'))
        self.api_key.setPlaceholderText(tr('opcional, mas recomendada'))
        self.api_key.setAccessibleName(tr('Chave da API do OpenAlex'))
        self.show_key = QCheckBox(tr('Mostrar'))
        self.show_key.setAccessibleName(tr('Mostrar a chave'))
        self.show_key.toggled.connect(lambda on: self.api_key.setEchoMode(
            enum(QLineEdit, 'EchoMode', 'Normal' if on else 'Password')))
        key_row.addWidget(self.api_key, 1)
        key_row.addWidget(self.show_key)
        self.key_label = QLabel(tr('&Chave da API:'))
        self.key_label.setBuddy(self.api_key)
        f2.addRow(self.key_label, key_row)
        self.key_hint = _hint(tr('Sem chave funciona, mas o limite diário de pedidos é baixo. '
                              '<a href="%s">Criar uma chave gratuita</a>. A chave fica '
                              'guardada no seu perfil do QGIS.') % SIGNUP_URL)
        f2.addRow('', self.key_hint)
        cache_row = QHBoxLayout()
        self.cache_btn = QPushButton(tr('Apagar respostas guardadas'))
        self.cache_btn.setAutoDefault(False)
        self.cache_btn.clicked.connect(self.clear_cache_requested)
        cache_row.addWidget(self.cache_btn)
        self.cache_msg = _hint(tr('As respostas do OpenAlex ficam guardadas para não gastar '
                                  'pedidos. O que não foi encontrado volta a ser procurado ao '
                                  'fim de 7 dias.'))
        self.cache_btn.setAccessibleDescription(self.cache_msg.text())
        cache_row.addWidget(self.cache_msg, 1)
        f2.addRow('', cache_row)
        self.use_oa.toggled.connect(self._toggle_oa)
        self._toggle_oa(self.use_oa.isChecked())
        cfg.addWidget(g2)

        # --- 3. Opções -------------------------------------------------
        g3 = QGroupBox(tr('3. Opções'))
        f3 = _Form(g3)
        self.threshold = QDoubleSpinBox()
        self.threshold.setRange(0.01, 0.95)
        self.threshold.setSingleStep(0.05)
        self.threshold.setDecimals(2)
        self.threshold.setValue(float(st.value(S + 'limiar', 0.15)))
        f3.addRow(tr('Semelhança &mínima:'), self.threshold)
        f3.addRow('', _hint(tr('De 0 a 1 (por defeito %s). Um valor mais baixo cria mais '
                            'ligações temáticas; um mais alto só liga artigos muito parecidos.')
                            % decimal(0.15)))
        self.top_k = QSpinBox()
        self.top_k.setRange(0, 100)
        self.top_k.setValue(int(st.value(S + 'top_k', 0)))
        self.top_k.setSpecialValueText(tr('sem limite'))
        f3.addRow(tr('Máx. &ligações por artigo:'), self.top_k)
        self.min_weight = QDoubleSpinBox()
        self.min_weight.setRange(0.0, 10.0)
        self.min_weight.setSingleStep(0.05)
        self.min_weight.setDecimals(2)
        self.min_weight.setValue(float(st.value(S + 'peso_min', 0.2)))
        f3.addRow(tr('&Quota mínima da ligação:'), self.min_weight)
        f3.addRow('', _hint(tr('Por defeito %s. Cada artigo reparte 1 ponto pelas suas '
                            'instituições: com 2, o par recebe 1; com 10, cada par recebe '
                            '1/9. Assim, os grandes consórcios não enchem o mapa de linhas. '
                            'A semelhança não conta aqui, porque tem a sua própria opção. '
                            'Use 0 para ver todas as ligações.') % decimal(0.2)))
        self.out_dir = _folder_field(tr('Pasta para gravar os resultados'))
        self.out_dir.setFilePath(st.value(S + 'saida', ''))
        f3.addRow(tr('Pasta de &resultados:'), self.out_dir)
        f3.addRow('', _hint(tr('Opcional. Grava um GeoPackage, os grafos para o Gephi e '
                            'tabelas CSV. Sem pasta, as camadas ficam só em memória e '
                            'perdem-se quando fechar o QGIS.')))
        cfg.addWidget(g3)

        backends = available_backends()
        txt = tr('Leitura de PDF: %s.') % ', '.join(tr(b) for b in backends)
        if 'PyMuPDF' not in backends:
            txt += ' ' + tr('Para detetar melhor os títulos, instale o PyMuPDF (ver README).')
        cfg.addWidget(_hint(txt))
        cfg.addStretch(1)
        # Área com scroll: em ecrãs baixos (portáteis) nada fica cortado
        self.cfg_scroll = QScrollArea()
        self.cfg_scroll.setWidgetResizable(True)
        self.cfg_scroll.setFrameShape(enum(QFrame, 'Shape', 'NoFrame'))
        self.cfg_scroll.setWidget(self.cfg)
        lay.addWidget(self.cfg_scroll, 1)

        # --- Progresso e resultados ------------------------------------
        self.run_box = QGroupBox(tr('Análise'))
        rb = QVBoxLayout(self.run_box)
        self.status = QLabel('')
        self.status.setWordWrap(True)
        self.status.setAccessibleName(tr('Estado da análise'))
        rb.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setAccessibleName(tr('Progresso da análise'))
        rb.addWidget(self.progress)
        self.problems = QLabel('')  # antes do resumo, para não passar despercebido
        self.problems.setWordWrap(True)
        bold = self.problems.font()
        bold.setBold(True)
        self.problems.setFont(bold)
        self.problems.setVisible(False)
        rb.addWidget(self.problems)
        self.summary = QLabel('')
        self.summary.setWordWrap(True)
        self.summary.setTextInteractionFlags(
            enum(Qt, 'TextInteractionFlag', 'TextSelectableByMouse'))
        rb.addWidget(self.summary)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([tr('Estado'), tr('Ficheiro'), tr('Título'),
                                              tr('Detalhe')])
        self.table.setEditTriggers(enum(QAbstractItemView, 'EditTrigger', 'NoEditTriggers'))
        self.table.setSelectionBehavior(enum(QAbstractItemView, 'SelectionBehavior', 'SelectRows'))
        self.table.verticalHeader().setVisible(False)
        self.table.setWordWrap(False)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(enum(QHeaderView, 'ResizeMode', 'Interactive'))
        hh.setStretchLastSection(True)
        self._fitting = False
        self._user_widths = False
        hh.sectionResized.connect(self._column_resized)
        self.table.setMinimumHeight(120)
        self.table.setAccessibleName(tr('Resultado de cada ficheiro'))
        self.table.setToolTip(tr('Duplo clique ou Enter numa linha para abrir o PDF'))
        # 'activated' cobre o duplo clique e a tecla Enter
        self.table.activated.connect(lambda idx: self._open_pdf(idx.row(), idx.column()))
        self.table.currentCellChanged.connect(self._show_detail)
        rb.addWidget(self.table)
        # O texto completo da linha escolhida, que na tabela pode estar cortado
        self.detail = QLabel('')
        self.detail.setWordWrap(True)
        self.detail.setTextFormat(enum(Qt, 'TextFormat', 'PlainText'))
        self.detail.setTextInteractionFlags(
            enum(Qt, 'TextInteractionFlag', 'TextSelectableByMouse') |
            enum(Qt, 'TextInteractionFlag', 'TextSelectableByKeyboard'))
        self.detail.setVisible(False)
        rb.addWidget(self.detail)
        self.log_toggle = QPushButton(tr('Mostrar registo detalhado'))
        self.log_toggle.setCheckable(True)
        self.log_toggle.toggled.connect(self._toggle_log)
        rb.addWidget(self.log_toggle, 0, enum(Qt, 'AlignmentFlag', 'AlignLeft'))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(2000)
        self.log.setMinimumHeight(80)
        self.log.setAccessibleName(tr('Registo detalhado'))
        self.log.setVisible(False)
        rb.addWidget(self.log)
        rb.setStretchFactor(self.table, 3)
        rb.setStretchFactor(self.log, 2)
        rb.addStretch(1)  # mantém o conteúdo junto ao topo enquanto corre
        self.run_box.setVisible(False)
        lay.addWidget(self.run_box, 1)

        # --- Botões ----------------------------------------------------
        btns = QHBoxLayout()
        self.error = QLabel('')
        self.error.setWordWrap(True)
        btns.addWidget(self.error, 1)
        self.open_btn = QPushButton(tr('Abrir pasta de resultados'))
        self.open_btn.clicked.connect(lambda: QDesktopServices.openUrl(
            QUrl.fromLocalFile(self._out_dir)))
        self.open_btn.setVisible(False)
        btns.addWidget(self.open_btn)
        self.results_btn = QPushButton(tr('Ver resultados'))
        self.results_btn.setToolTip(tr('Voltar aos resultados da última análise'))
        self.results_btn.clicked.connect(self._show_results)
        self.results_btn.setVisible(False)
        btns.addWidget(self.results_btn)
        self.new_btn = QPushButton(tr('Nova análise'))
        self.new_btn.setToolTip(tr('Voltar às opções para correr de novo'))
        self.new_btn.clicked.connect(self.back_to_config)
        self.new_btn.setVisible(False)
        btns.addWidget(self.new_btn)
        self.cancel_btn = QPushButton(tr('Cancelar análise'))
        self.cancel_btn.clicked.connect(self._cancel)
        self.cancel_btn.setVisible(False)
        btns.addWidget(self.cancel_btn)
        self.run_btn = QPushButton(tr('Executar'))
        self.run_btn.setDefault(True)
        self.run_btn.clicked.connect(self._run)
        btns.addWidget(self.run_btn)
        self.close_btn = QPushButton(tr('Fechar'))
        self.close_btn.clicked.connect(self.close)
        btns.addWidget(self.close_btn)
        lay.addLayout(btns)

        # Espera que se acabe de escrever o caminho antes de percorrer a pasta
        self._count_timer = QTimer(self)
        self._count_timer.setSingleShot(True)
        self._count_timer.setInterval(350)
        self._count_timer.timeout.connect(self._update_count)
        # Volta a escolher as cores quando a janela abre ou o tema do QGIS muda
        self._color_timer = QTimer(self)
        self._color_timer.setSingleShot(True)
        self._color_timer.setInterval(0)
        self._color_timer.timeout.connect(self._recolor)
        self.folder.fileChanged.connect(self._folder_edited)
        self.recursive.toggled.connect(self._update_count)
        self._update_count()
        self._initial_size()

    def _initial_size(self):
        screen = self.screen() if hasattr(self, 'screen') else None
        avail = screen.availableGeometry().height() if screen else 900
        want = self.cfg.sizeHint().height() + 140
        self.resize(780, int(min(want, avail * 0.9)))

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        self._color_timer.start()

    def changeEvent(self, event):  # noqa: N802
        super().changeEvent(event)
        if event.type() in (enum(QEvent, 'Type', 'PaletteChange'),
                            enum(QEvent, 'Type', 'StyleChange')) and \
                hasattr(self, '_color_timer'):
            self._color_timer.start()

    def _recolor(self):
        """Aplica as cores de estado que se leem bem no tema atual."""
        self.pdf_count.setStyleSheet(
            'color: %s;' % _readable(ERR, _background(self.pdf_count))
            if self._folder_error else '')
        self.error.setStyleSheet('color: %s;' % _readable(ERR, _background(self.error)))
        self.problems.setStyleSheet(
            'color: %s;' % _readable(WARN, _background(self.problems))
            if self.problems.text() else '')
        if self._failed:
            self.status.setText(tr('<b style="color:%s">A análise falhou.</b> '
                                   'Veja o registo detalhado abaixo.')
                                % _readable(ERR, _background(self.status)))
        if self.table.rowCount():
            back = _background(self.table.viewport())
            for r in range(self.table.rowCount()):
                item = self.table.item(r, 0)
                pair = STATE_COLORS.get(item.data(enum(Qt, 'ItemDataRole', 'UserRole')))
                if pair:
                    item.setForeground(QBrush(QColor(_readable(pair, back))))

    # ------------------------------------------------------------------
    def _toggle_oa(self, on):
        for w in (self.api_key, self.show_key, self.key_label, self.key_hint,
                  self.cache_btn, self.cache_msg):
            w.setEnabled(on)

    def _toggle_log(self, on):
        self.log.setVisible(on)
        self.log_toggle.setText(tr('Esconder registo detalhado') if on
                                else tr('Mostrar registo detalhado'))

    def _folder_edited(self, *args):
        self.run_btn.setEnabled(False)
        self._count_timer.start()

    def _count_pdfs(self, path, budget=1.5):
        """Conta os PDFs sem bloquear o QGIS em pastas enormes (ex.: C:\\).
        Devolve (número, True se a contagem ficou completa)."""
        n, end = 0, time.monotonic() + budget
        for pdf in pipeline.iter_pdfs(path, self.recursive.isChecked()):
            n += 1 if pdf else 0
            if time.monotonic() > end:
                return n, False
        return n, True

    def _update_count(self, *args):
        self._count_timer.stop()
        path = self.folder.filePath()
        ok, error, msg = False, True, ''
        if not path:
            msg, error = tr('Escolha a pasta onde estão os artigos.'), False
        elif not os.path.isdir(path):
            msg = tr('Esta pasta não existe.')
        else:
            try:
                n, complete = self._count_pdfs(path)
            except OSError as e:
                msg = tr('Não foi possível ler a pasta: %s') % e
            else:
                ok = n > 0 or not complete
                error = not ok
                if not complete:
                    msg = tr('Pasta muito grande: %d PDFs encontrados até agora. A contagem '
                             'termina durante a análise.') % n
                elif n:
                    msg = tn('%d PDF encontrado.', '%d PDFs encontrados.', n)
                elif self.recursive.isChecked():
                    msg = tr('Não há PDFs nesta pasta.')
                else:
                    msg = tr('Não há PDFs nesta pasta (experimente incluir as subpastas).')
        self.pdf_count.setText(msg)
        self._folder_error = error
        self._recolor()
        self.run_btn.setEnabled(ok and not self._running)
        self.error.setText('')

    def _run(self):
        if self._count_timer.isActive():
            return
        p = self.params()
        if p['out_dir'] and not os.path.isdir(p['out_dir']):
            try:
                os.makedirs(p['out_dir'])
            except OSError as e:
                self.error.setText(tr('Não foi possível criar a pasta de resultados: %s') % e)
                return
        self._save_settings(p)
        self._out_dir = p['out_dir']
        self.run_requested.emit(p)

    def _language_chosen(self, index):
        self._save_settings(self.params())
        QgsSettings().setValue(S + 'lingua', self.language.itemData(index))
        # A janela vai ser refeita: só depois de este sinal acabar
        QTimer.singleShot(0, self.language_changed.emit)

    def _save_settings(self, p):
        st = QgsSettings()
        st.setValue(S + 'pasta', p['folder'])
        st.setValue(S + 'subpastas', p['recursive'])
        st.setValue(S + 'openalex', p['use_openalex'])
        st.setValue(S + 'api_key', self.api_key.text().strip())
        st.setValue(S + 'limiar', p['threshold'])
        st.setValue(S + 'top_k', p['top_k'])
        st.setValue(S + 'peso_min', p['min_weight'])
        st.setValue(S + 'saida', p['out_dir'])

    def _cancel(self):
        self.cancel_btn.setEnabled(False)
        self.status.setText(tr('A cancelar…'))
        self.cancel_requested.emit()

    def back_to_config(self):
        self.cfg_scroll.setVisible(True)
        self.run_box.setVisible(False)
        self.new_btn.setVisible(False)
        self.open_btn.setVisible(False)
        self.results_btn.setVisible(self.table.rowCount() > 0)
        self.run_btn.setVisible(True)
        self._update_count()
        self.run_btn.setFocus()

    def _show_results(self):
        self.cfg_scroll.setVisible(False)
        self.run_box.setVisible(True)
        self.results_btn.setVisible(False)
        self.run_btn.setVisible(False)
        self.error.setText('')
        self.new_btn.setVisible(True)
        self.open_btn.setVisible(self._can_open)
        self._focus_results()

    def _focus_results(self):
        """Na tabela, para que uma tecla não a esconda sem querer."""
        self._fit_columns()
        (self.table if self.table.rowCount() else self.new_btn).setFocus()

    def _show_detail(self, row, *args):
        cells = [self.table.item(row, c) for c in range(4)] if row >= 0 else []
        ok = bool(cells) and all(cells)
        if ok:
            state, name, title, detail = (c.text() for c in cells)
            self.detail.setText('\n'.join(t for t in ('%s: %s' % (name, state), title, detail)
                                          if t))
            self.detail.setAccessibleName(self.detail.text())
        self.detail.setVisible(ok)

    def _open_pdf(self, row, col):
        item = self.table.item(row, 1)
        path = item.data(enum(Qt, 'ItemDataRole', 'UserRole')) if item else None
        if path and os.path.exists(path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    # --- Chamado pelo plugin ------------------------------------------
    def is_running(self):
        return self._running

    def params(self):
        return {'folder': self.folder.filePath(),
                'recursive': self.recursive.isChecked(),
                'use_openalex': self.use_oa.isChecked(),
                'mailto': '',
                'api_key': self.api_key.text().strip() if self.use_oa.isChecked() else '',
                'threshold': self.threshold.value(),
                'top_k': self.top_k.value(),
                'min_weight': self.min_weight.value(),
                'out_dir': self.out_dir.filePath().strip()}

    def set_running(self):
        self._running = True
        self._failed = False
        self.cfg_scroll.setVisible(False)
        self.run_box.setVisible(True)
        self.progress.setValue(0)
        self.progress.setVisible(True)
        self.status.setText(tr('A iniciar…'))
        self.summary.setText(tr('Pode fechar esta janela e continuar a usar o QGIS: a análise '
                             'continua em segundo plano. Para a acompanhar, volte a abri-la '
                             'pelo menu Vetor ▸ Scholar Atlas.'))
        self.table.setRowCount(0)
        self.table.setVisible(False)
        self.detail.setVisible(False)
        self.problems.setText('')
        self.problems.setVisible(False)
        self.log.clear()
        self.run_btn.setVisible(False)
        self.results_btn.setVisible(False)
        self.new_btn.setVisible(False)
        self.open_btn.setVisible(False)
        self.cancel_btn.setVisible(True)
        self.cancel_btn.setEnabled(True)
        self.error.setText('')

    def set_progress(self, value):
        self.progress.setValue(int(value))

    def set_status(self, text):
        if self.cancel_btn.isEnabled():  # senão, mantém "A cancelar…"
            self.status.setText(text)

    def set_cache_message(self, text):
        self.cache_msg.setText(text)
        self.cache_btn.setAccessibleDescription(text)

    def append_log(self, text):
        self.log.appendPlainText(text)

    def set_finished(self, ok, summary, files=None, out_dir='', error=False,
                     no_map='', problems=''):
        self._running = False
        self._failed = bool(error and not ok)
        self.cancel_btn.setVisible(False)
        self.new_btn.setVisible(True)
        self.progress.setVisible(False)
        if ok and no_map:
            self.status.setText('<b>%s</b> %s' % (tr('Análise concluída, mas sem mapa.'),
                                                  no_map))
            summary = '%s %s' % (summary, tr('As tabelas dos artigos foram adicionadas ao '
                                             'projeto, no grupo "Scholar Atlas".'))
        elif ok:
            self.status.setText(tr('<b>Análise concluída.</b> As camadas foram adicionadas ao '
                                'projeto, no grupo "Scholar Atlas".'))
        elif error:
            self.log_toggle.setChecked(True)
        else:
            self.status.setText(tr('Análise cancelada. Nada foi adicionado ao projeto.'))
        self.summary.setText(summary or '')
        self.problems.setText(problems)
        self.problems.setVisible(bool(problems))
        self._can_open = bool(ok and out_dir)
        self.open_btn.setVisible(self._can_open)
        # Lido em voz alta quando o foco chega à tabela, no fim da análise
        self.table.setAccessibleDescription(' '.join(t for t in (problems, summary) if t))
        self._fill_table(files or [])
        self._recolor()
        self._focus_results()

    def _fill_table(self, files):
        role = enum(Qt, 'ItemDataRole', 'UserRole')
        order = {s: k for k, s in enumerate(STATE_ORDER)}
        files = sorted(files, key=lambda f: (order.get(f['estado'], 99), f['ficheiro']))
        self.table.setRowCount(len(files))
        for r, f in enumerate(files):
            st = QTableWidgetItem(pipeline.state_text(f['estado']))
            st.setData(role, f['estado'])  # a cor é aplicada em _recolor
            st.setToolTip(st.text())
            name = QTableWidgetItem(f['ficheiro'])
            name.setData(role, f.get('caminho'))
            name.setToolTip(f.get('caminho') or '')
            title = QTableWidgetItem(f.get('titulo') or '')
            title.setToolTip(f.get('titulo') or '')
            det = QTableWidgetItem(f.get('detalhe') or '')
            det.setToolTip(f.get('detalhe') or '')
            for c, item in enumerate((st, name, title, det)):
                self.table.setItem(r, c, item)
        self.table.setVisible(bool(files))
        self._user_widths = False
        self._fit_columns()
        if files:
            self.table.setCurrentCell(0, 0)
            self._show_detail(0)

    def _fit_columns(self):
        """Reparte a largura de modo a que o detalhe, onde está a causa de cada
        aviso, fique com pelo menos 35 % da tabela. O texto completo da linha
        escolhida aparece por baixo. Respeita as larguras dadas pelo utilizador."""
        if not self.table.rowCount() or self._user_widths:
            return
        self._fitting = True
        self.layout().activate()  # a largura da tabela pode ainda não estar feita
        self.table.resizeColumnsToContents()
        total = self.table.viewport().width()
        self.table.setColumnWidth(0, min(self.table.columnWidth(0), int(total * 0.3)))
        self.table.setColumnWidth(1, min(self.table.columnWidth(1), int(total * 0.17)))
        left = int(total * 0.65) - self.table.columnWidth(0) - self.table.columnWidth(1)
        self.table.setColumnWidth(2, min(self.table.columnWidth(2), max(left, 60)))
        # O detalhe ocupa o resto (última coluna, elástica)
        self._fitting = False

    def _column_resized(self, index, *args):
        if not self._fitting and index < self.table.columnCount() - 1:
            self._user_widths = True

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self._fit_columns()
