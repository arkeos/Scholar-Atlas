# -*- coding: utf-8 -*-
"""Textos do plugin em português (língua de origem), inglês e francês.

O texto português serve de chave: tr('Fechar') devolve 'Close' ou 'Fermer'
conforme a língua ativa. Para acrescentar uma língua basta criar um módulo
como en.py, com o dicionário STRINGS, e juntá-lo a CATALOGS e LANGUAGES.

Não depende do QGIS, para poder ser usado também pelo pacote core.
"""
from . import en, fr

LANGUAGES = [('pt', 'Português'), ('en', 'English'), ('fr', 'Français')]
CATALOGS = {'pt': {}, 'en': en.STRINGS, 'fr': fr.STRINGS}

_current = 'pt'


def resolve(setting, locale):
    """Língua a usar: a escolhida pelo utilizador ('pt', 'en', 'fr') ou, em
    modo automático (''), a do QGIS. Outras línguas do QGIS dão inglês."""
    if setting in CATALOGS:
        return setting
    code = (locale or '').replace('-', '_').split('_')[0].lower()
    return code if code in CATALOGS else 'en'


def set_language(code):
    global _current
    _current = code if code in CATALOGS else 'en'


def language():
    return _current


def tr(text):
    return CATALOGS[_current].get(text, text)


def tn(one, many, n):
    """Singular ou plural, já com o número. Em francês, 0 usa o singular."""
    singular = n in (0, 1) if _current == 'fr' else n == 1
    return tr(one if singular else many) % n


def decimal(value, places=2):
    """Número com o separador decimal da língua ativa."""
    text = '%.*f' % (places, value)
    return text if _current == 'en' else text.replace('.', ',')
