def classFactory(iface):
    """Point d'entrée appelé par QGIS au chargement du plugin.

    :param iface: Interface QGIS (QgisInterface)
    """
    from .plugin import EdeaLayerFieldToolsPlugin
    return EdeaLayerFieldToolsPlugin(iface)
