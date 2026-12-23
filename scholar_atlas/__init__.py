# -*- coding: utf-8 -*-


def classFactory(iface):  # noqa: N802 - nome imposto pelo QGIS
    from .plugin import ScholarAtlasPlugin
    return ScholarAtlasPlugin(iface)
