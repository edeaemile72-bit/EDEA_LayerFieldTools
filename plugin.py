# -*- coding: utf-8 -*-
"""
EDEA_LayerFieldTools - plugin.py

Classe principale du plugin : gère l'intégration dans QGIS
(menu, icône de barre d'outils, ouverture de la boîte de dialogue).
"""

import os

from qgis.PyQt.QtWidgets import QAction
from qgis.PyQt.QtGui import QIcon

from .dialog import EdeaLayerFieldToolsDialog

PLUGIN_MENU_NAME = "&EDEA Layer Field Tools"
PLUGIN_ACTION_LABEL = "EDEA Layer Field Tools"


class EdeaLayerFieldToolsPlugin:

    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.action = None
        self.dialog = None

    def initGui(self):
        icon_path = os.path.join(self.plugin_dir, "icons", "icon.png")
        icon = QIcon(icon_path) if os.path.exists(icon_path) else QIcon()

        self.action = QAction(icon, PLUGIN_ACTION_LABEL, self.iface.mainWindow())
        self.action.triggered.connect(self.run)

        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu(PLUGIN_MENU_NAME, self.action)

    def unload(self):
        self.iface.removePluginMenu(PLUGIN_MENU_NAME, self.action)
        self.iface.removeToolBarIcon(self.action)
        self.action = None

    def run(self):
        # Recrée la boîte de dialogue à chaque ouverture pour repartir
        # sur la liste de couches à jour du projet courant.
        self.dialog = EdeaLayerFieldToolsDialog(self.iface, parent=self.iface.mainWindow())
        self.dialog.show()
        self.dialog.exec_()
