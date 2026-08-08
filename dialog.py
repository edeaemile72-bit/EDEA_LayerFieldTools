# -*- coding: utf-8 -*-
"""
EDEA_LayerFieldTools - dialog.py

Boîte de dialogue principale :
  1. Chargement d'une couche depuis un fichier, avec aperçu des champs avant ajout
  2. Inspection des champs d'une couche vecteur chargée dans le projet
  3. Ajout / suppression de champ(s)
  4. Activation / désactivation des étiquettes + choix du champ + couleur (unique ou par valeur)
  5. Aide (mode d'emploi + lien vers le dépôt)

Aucune dépendance externe : uniquement PyQt5 et l'API PyQGIS.
"""

import os
import colorsys

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QKeySequence
from qgis.PyQt.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGroupBox,
    QLabel,
    QComboBox,
    QLineEdit,
    QSpinBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QCheckBox,
    QMessageBox,
    QColorDialog,
    QShortcut,
)

from qgis.core import (
    QgsProject,
    QgsMapLayer,
    QgsVectorLayer,
    QgsField,
    QgsVectorDataProvider,
    QgsVectorLayerSimpleLabeling,
    QgsRuleBasedLabeling,
    QgsPalLayerSettings,
    QgsTextFormat,
    QgsTextBufferSettings,
    QgsProviderRegistry,
    QgsWkbTypes,
)
from qgis.PyQt.QtCore import QVariant

PLUGIN_TITLE = "EDEA Layer Field Tools"

# Extensions de fichiers vecteur gérées directement par le fournisseur OGR de QGIS.
# Le CSV est volontairement exclu : il nécessite un fournisseur et des options
# d'URI dédiés (délimiteur, détection de géométrie) hors du périmètre de cet aperçu.
VECTOR_FILE_FILTER = (
    "Couches vecteur (*.shp *.gpkg *.geojson *.json *.kml *.gml *.tab *.mif);;"
    "Tous les fichiers (*.*)"
)

# URL du dépôt affichée dans la boîte "Aide". Mise à jour une fois le
# dépôt GitHub public créé (voir README.md / metadata.txt -> repository).
REPOSITORY_URL = "https://github.com/edeaemile72-bit/EDEA_LayerFieldTools"

HELP_TEXT = (
    "<b>{title}</b><br><br>"
    "Ce plugin permet, depuis une seule fenêtre :<br>"
    "1. De charger une couche depuis un fichier et d'en prévisualiser les champs "
    "avant de l'ajouter à la vue.<br>"
    "2. D'inspecter les champs (nom + type) d'une couche vecteur déjà chargée dans le projet QGIS.<br>"
    "3. De copier la liste des champs (sélection ou totalité) dans le presse-papiers.<br>"
    "4. De supprimer un ou plusieurs champs sélectionnés, avec confirmation préalable.<br>"
    "5. D'ajouter un nouveau champ à cette couche (Texte, Entier, Entier long, Décimal, Booléen, Date).<br>"
    "6. D'activer ou désactiver les étiquettes sur la couche, de choisir le champ affiché, "
    "la taille de police et la couleur du texte.<br>"
    "7. D'attribuer une couleur différente à chaque valeur du champ d'étiquette "
    "(ex. une couleur par type de canalisation).<br><br>"
    "<u>Mode d'emploi rapide :</u><br>"
    "- Pour charger et prévisualiser un fichier : cliquez sur « Parcourir… », choisissez "
    "un fichier vecteur (.shp, .gpkg, .geojson…). Si le fichier contient plusieurs "
    "couches (ex. GeoPackage), sélectionnez celle à examiner dans la liste. Les champs, "
    "le nombre d'entités et le type de géométrie s'affichent automatiquement. Cliquez "
    "sur « Ajouter cette couche à la vue » pour la charger dans le projet, ou "
    "« Annuler l'aperçu » pour l'ignorer sans rien ajouter.<br>"
    "- Choisissez une couche dans le menu déroulant en haut.<br>"
    "- La table affiche automatiquement ses champs.<br>"
    "- Pour copier des champs : sélectionnez une ou plusieurs lignes puis cliquez sur "
    "« Copier les champs » (ou Ctrl+C) ; sans sélection, tous les champs sont copiés.<br>"
    "- Pour supprimer des champs : sélectionnez une ou plusieurs lignes puis cliquez sur "
    "« Supprimer le(s) champ(s) sélectionné(s) » (confirmation demandée, action irréversible).<br>"
    "- Pour ajouter un champ : renseignez un nom, un type, puis cliquez sur "
    "« Ajouter le champ » (la couche doit être éditable).<br>"
    "- Pour les étiquettes : cochez « Afficher les étiquettes », choisissez le champ, "
    "la taille et la couleur, puis cliquez sur « Appliquer les étiquettes ».<br>"
    "- Pour une couleur par valeur : cochez « Couleur différente par valeur du champ », "
    "cliquez sur « Charger les valeurs du champ », ajustez les couleurs proposées "
    "(clic sur chaque pastille) puis « Appliquer les étiquettes ».<br><br>"
    "<u>Dépôt et signalement de bug :</u><br>"
    "<a href=\"{url}\">{url}</a>"
).format(title=PLUGIN_TITLE, url=REPOSITORY_URL)


# Correspondance type affiché -> QVariant.Type utilisé par QgsField
FIELD_TYPES = {
    "Texte (String)": QVariant.String,
    "Entier (Integer)": QVariant.Int,
    "Entier long (LongLong)": QVariant.LongLong,
    "Décimal (Double)": QVariant.Double,
    "Booléen (Bool)": QVariant.Bool,
    "Date": QVariant.Date,
}


class EdeaLayerFieldToolsDialog(QDialog):

    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.current_label_color = QColor(0, 0, 0)  # noir par défaut, utilisée en mode couleur unique et comme couleur de repli
        self.category_colors = {}  # row -> QColor
        self.category_values = {}  # row -> valeur brute du champ (pour construire l'expression de règle)
        self.preview_layer = None  # QgsVectorLayer temporaire, non ajouté au projet tant que l'utilisateur ne le confirme pas

        self.setWindowTitle(PLUGIN_TITLE)
        self.setMinimumWidth(480)

        self._build_ui()
        self._connect_signals()
        self._refresh_layer_list()

    # ------------------------------------------------------------------
    # Construction de l'interface
    # ------------------------------------------------------------------
    def _build_ui(self):
        main_layout = QVBoxLayout(self)

        # --- Charger une couche depuis un fichier (avec aperçu avant ajout) ---
        load_box = QGroupBox("Charger une couche depuis un fichier")
        load_layout = QVBoxLayout(load_box)

        browse_row = QHBoxLayout()
        browse_row.addWidget(QLabel("Fichier :"))
        self.browse_path_edit = QLineEdit()
        self.browse_path_edit.setReadOnly(True)
        self.browse_path_edit.setPlaceholderText("Aucun fichier sélectionné")
        browse_row.addWidget(self.browse_path_edit, stretch=1)
        self.browse_button = QPushButton("Parcourir…")
        browse_row.addWidget(self.browse_button)
        load_layout.addLayout(browse_row)

        sublayer_row = QHBoxLayout()
        sublayer_row.addWidget(QLabel("Couche dans le fichier :"))
        self.sublayer_combo = QComboBox()
        self.sublayer_combo.setEnabled(False)
        sublayer_row.addWidget(self.sublayer_combo, stretch=1)
        load_layout.addLayout(sublayer_row)

        self.preview_info_label = QLabel(" ")
        self.preview_info_label.setStyleSheet("color: #555;")
        load_layout.addWidget(self.preview_info_label)

        self.preview_fields_table = QTableWidget(0, 2)
        self.preview_fields_table.setHorizontalHeaderLabels(["Nom du champ", "Type"])
        self.preview_fields_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.preview_fields_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.preview_fields_table.setMaximumHeight(150)
        load_layout.addWidget(self.preview_fields_table)

        preview_buttons_row = QHBoxLayout()
        self.add_previewed_layer_button = QPushButton("Ajouter cette couche à la vue")
        self.add_previewed_layer_button.setEnabled(False)
        preview_buttons_row.addWidget(self.add_previewed_layer_button)
        self.discard_preview_button = QPushButton("Annuler l'aperçu")
        self.discard_preview_button.setEnabled(False)
        preview_buttons_row.addWidget(self.discard_preview_button)
        preview_buttons_row.addStretch(1)
        load_layout.addLayout(preview_buttons_row)

        main_layout.addWidget(load_box)

        # --- Sélection de la couche ---
        layer_box = QGroupBox("Couche")
        layer_layout = QHBoxLayout(layer_box)
        layer_layout.addWidget(QLabel("Couche chargée :"))
        self.layer_combo = QComboBox()
        layer_layout.addWidget(self.layer_combo, stretch=1)
        self.refresh_button = QPushButton("Actualiser")
        layer_layout.addWidget(self.refresh_button)
        main_layout.addWidget(layer_box)

        # --- Table des champs existants ---
        fields_box = QGroupBox("Champs de la couche")
        fields_layout = QVBoxLayout(fields_box)
        self.fields_table = QTableWidget(0, 2)
        self.fields_table.setHorizontalHeaderLabels(["Nom du champ", "Type"])
        self.fields_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.fields_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.fields_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.fields_table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        fields_layout.addWidget(self.fields_table)

        fields_buttons_row = QHBoxLayout()
        self.copy_fields_button = QPushButton("Copier les champs")
        self.copy_fields_button.setToolTip(
            "Copie les lignes sélectionnées (ou tous les champs si aucune sélection) "
            "au format « nom [tabulation] type », collable dans Excel/Notepad.\n"
            "Raccourci : Ctrl+C avec la table active."
        )
        fields_buttons_row.addWidget(self.copy_fields_button)

        self.delete_fields_button = QPushButton("Supprimer le(s) champ(s) sélectionné(s)")
        self.delete_fields_button.setToolTip(
            "Supprime définitivement, sur la couche, le ou les champs sélectionnés "
            "dans la table ci-dessus. Une confirmation est demandée avant suppression."
        )
        fields_buttons_row.addWidget(self.delete_fields_button)

        fields_buttons_row.addStretch(1)
        fields_layout.addLayout(fields_buttons_row)

        main_layout.addWidget(fields_box)

        # --- Ajout d'un champ ---
        add_box = QGroupBox("Ajouter un champ")
        add_layout = QHBoxLayout(add_box)
        add_layout.addWidget(QLabel("Nom :"))
        self.new_field_name = QLineEdit()
        self.new_field_name.setPlaceholderText("ex. diametre_mm")
        add_layout.addWidget(self.new_field_name)

        add_layout.addWidget(QLabel("Type :"))
        self.new_field_type = QComboBox()
        self.new_field_type.addItems(list(FIELD_TYPES.keys()))
        add_layout.addWidget(self.new_field_type)

        add_layout.addWidget(QLabel("Longueur :"))
        self.new_field_length = QSpinBox()
        self.new_field_length.setRange(1, 255)
        self.new_field_length.setValue(50)
        add_layout.addWidget(self.new_field_length)

        self.add_field_button = QPushButton("Ajouter le champ")
        add_layout.addWidget(self.add_field_button)
        main_layout.addWidget(add_box)

        # --- Étiquettes ---
        label_box = QGroupBox("Étiquettes")
        label_layout = QVBoxLayout(label_box)

        row1 = QHBoxLayout()
        self.enable_labels_checkbox = QCheckBox("Afficher les étiquettes")
        row1.addWidget(self.enable_labels_checkbox)
        row1.addWidget(QLabel("Champ à afficher :"))
        self.label_field_combo = QComboBox()
        row1.addWidget(self.label_field_combo, stretch=1)
        label_layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Taille de police :"))
        self.label_size_spin = QSpinBox()
        self.label_size_spin.setRange(6, 72)
        self.label_size_spin.setValue(10)
        row2.addWidget(self.label_size_spin)

        self.color_button = QPushButton("Couleur unique")
        self.color_button.setToolTip(
            "Couleur appliquée à toutes les étiquettes (ou, en mode « couleur par "
            "valeur », aux valeurs non listées dans le tableau ci-dessous)."
        )
        row2.addWidget(self.color_button)
        self.color_preview = QLabel()
        self.color_preview.setFixedSize(24, 24)
        self._update_color_preview()
        row2.addWidget(self.color_preview)
        row2.addStretch(1)
        label_layout.addLayout(row2)

        # --- Couleur différente par valeur du champ (étiquetage basé sur des règles) ---
        row3 = QHBoxLayout()
        self.categorize_checkbox = QCheckBox("Couleur différente par valeur du champ")
        self.categorize_checkbox.setToolTip(
            "Attribue une couleur distincte à chaque valeur du champ choisi ci-dessus "
            "(ex. une couleur par type de canalisation). Nécessite de cliquer sur "
            "« Charger les valeurs » avant d'appliquer."
        )
        row3.addWidget(self.categorize_checkbox)
        self.load_values_button = QPushButton("Charger les valeurs du champ")
        self.load_values_button.setEnabled(False)
        row3.addWidget(self.load_values_button)
        row3.addStretch(1)
        label_layout.addLayout(row3)

        self.values_color_table = QTableWidget(0, 2)
        self.values_color_table.setHorizontalHeaderLabels(["Valeur", "Couleur"])
        self.values_color_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.values_color_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.values_color_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.values_color_table.setMaximumHeight(160)
        self.values_color_table.setEnabled(False)
        label_layout.addWidget(self.values_color_table)

        self.apply_labels_button = QPushButton("Appliquer les étiquettes")
        label_layout.addWidget(self.apply_labels_button)

        main_layout.addWidget(label_box)

        # --- Bas de fenêtre : Aide + Fermer ---
        bottom_layout = QHBoxLayout()
        self.help_button = QPushButton("Aide")
        bottom_layout.addWidget(self.help_button)
        bottom_layout.addStretch(1)
        self.close_button = QPushButton("Fermer")
        bottom_layout.addWidget(self.close_button)
        main_layout.addLayout(bottom_layout)

    def _connect_signals(self):
        self.browse_button.clicked.connect(self._on_browse_file)
        self.sublayer_combo.currentIndexChanged.connect(self._on_sublayer_selection_changed)
        self.add_previewed_layer_button.clicked.connect(self._on_add_previewed_layer)
        self.discard_preview_button.clicked.connect(self._on_discard_preview)

        self.refresh_button.clicked.connect(self._refresh_layer_list)
        self.layer_combo.currentIndexChanged.connect(self._on_layer_changed)
        self.add_field_button.clicked.connect(self._on_add_field)
        self.copy_fields_button.clicked.connect(self._on_copy_fields)
        self.delete_fields_button.clicked.connect(self._on_delete_fields)
        self.color_button.clicked.connect(self._on_choose_color)
        self.categorize_checkbox.toggled.connect(self._on_toggle_categorize)
        self.load_values_button.clicked.connect(self._on_load_values)
        self.label_field_combo.currentIndexChanged.connect(self._on_label_field_changed)
        self.apply_labels_button.clicked.connect(self._on_apply_labels)
        self.help_button.clicked.connect(self._on_show_help)
        self.close_button.clicked.connect(self.close)

        # Raccourci Ctrl+C : actif uniquement quand la table a le focus
        # (WidgetShortcut évite d'intercepter le Ctrl+C d'un autre champ,
        # comme le QLineEdit du nom de nouveau champ).
        copy_shortcut = QShortcut(QKeySequence.Copy, self.fields_table)
        copy_shortcut.setContext(Qt.WidgetShortcut)
        copy_shortcut.activated.connect(self._on_copy_fields)

    # ------------------------------------------------------------------
    # Chargement d'une couche depuis un fichier + aperçu avant ajout
    # ------------------------------------------------------------------
    def _on_browse_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choisir un fichier de couche vecteur", "", VECTOR_FILE_FILTER
        )
        if not path:
            return

        self.browse_path_edit.setText(path)
        # keep_path=True, keep_sublayers=True : on ne vide que l'aperçu précédent
        # (table de champs, infos, couche temporaire) ; _populate_sublayer_combo()
        # se charge lui-même de reconstruire la liste des sous-couches juste après.
        self._clear_preview(keep_path=True, keep_sublayers=True)
        self._populate_sublayer_combo(path)

    def _populate_sublayer_combo(self, path):
        self.sublayer_combo.blockSignals(True)
        self.sublayer_combo.clear()

        sublayers = []
        try:
            sublayers = QgsProviderRegistry.instance().querySublayers(path)
        except Exception:
            # Méthode absente sur les versions de QGIS antérieures à 3.22 :
            # on repliera sur un chargement direct du fichier (une seule couche).
            sublayers = []

        if sublayers:
            for sublayer in sublayers:
                try:
                    uri = sublayer.uri()
                except Exception:
                    uri = None
                self.sublayer_combo.addItem(sublayer.name(), uri)
        else:
            display_name = os.path.splitext(os.path.basename(path))[0]
            self.sublayer_combo.addItem(display_name, None)

        self.sublayer_combo.setEnabled(self.sublayer_combo.count() > 0)
        self.sublayer_combo.blockSignals(False)

        if self.sublayer_combo.count() > 0:
            self.sublayer_combo.setCurrentIndex(0)
            self._preview_current_selection()

    def _on_sublayer_selection_changed(self):
        self._preview_current_selection()

    def _preview_current_selection(self):
        self._clear_preview(keep_path=True, keep_sublayers=True)

        path = self.browse_path_edit.text()
        if not path or self.sublayer_combo.count() == 0:
            return

        uri = self.sublayer_combo.currentData()
        if not uri:
            uri = path
        display_name = self.sublayer_combo.currentText() or os.path.splitext(os.path.basename(path))[0]

        layer = QgsVectorLayer(uri, display_name, "ogr")
        if not layer.isValid():
            QMessageBox.critical(
                self, PLUGIN_TITLE,
                f"Impossible de charger « {display_name} » : format non reconnu ou fichier corrompu."
            )
            return

        self.preview_layer = layer

        for field in layer.fields():
            row = self.preview_fields_table.rowCount()
            self.preview_fields_table.insertRow(row)
            self.preview_fields_table.setItem(row, 0, QTableWidgetItem(field.name()))
            self.preview_fields_table.setItem(row, 1, QTableWidgetItem(field.typeName()))

        geometry_label = QgsWkbTypes.displayString(layer.wkbType())
        self.preview_info_label.setText(
            f"{layer.featureCount()} entité(s) — géométrie : {geometry_label} — "
            f"{layer.fields().count()} champ(s)"
        )

        self.add_previewed_layer_button.setEnabled(True)
        self.discard_preview_button.setEnabled(True)

    def _clear_preview(self, keep_path=False, keep_sublayers=False):
        self.preview_fields_table.setRowCount(0)
        self.preview_info_label.setText(" ")
        self.preview_layer = None
        self.add_previewed_layer_button.setEnabled(False)
        self.discard_preview_button.setEnabled(False)
        if not keep_path:
            self.browse_path_edit.clear()
        if not keep_sublayers:
            self.sublayer_combo.blockSignals(True)
            self.sublayer_combo.clear()
            self.sublayer_combo.setEnabled(False)
            self.sublayer_combo.blockSignals(False)

    def _on_add_previewed_layer(self):
        if self.preview_layer is None or not self.preview_layer.isValid():
            QMessageBox.warning(self, PLUGIN_TITLE, "Aucun aperçu valide à ajouter.")
            return

        added_layer = self.preview_layer
        QgsProject.instance().addMapLayer(added_layer)

        # La couche appartient désormais au projet : on retire la référence locale
        # pour ne pas risquer de la ré-ajouter ou de la garder en double usage.
        self.preview_layer = None

        QMessageBox.information(
            self, PLUGIN_TITLE, f"Couche « {added_layer.name()} » ajoutée à la vue."
        )

        self._clear_preview(keep_path=False, keep_sublayers=False)
        self._refresh_layer_list()

        index = self.layer_combo.findData(added_layer.id())
        if index >= 0:
            self.layer_combo.setCurrentIndex(index)

    def _on_discard_preview(self):
        self._clear_preview(keep_path=False, keep_sublayers=False)

    # ------------------------------------------------------------------
    # Gestion de la liste des couches
    # ------------------------------------------------------------------
    def _refresh_layer_list(self):
        self.layer_combo.blockSignals(True)
        self.layer_combo.clear()

        layers = [
            lyr for lyr in QgsProject.instance().mapLayers().values()
            if lyr.type() == QgsMapLayer.VectorLayer
        ]
        for lyr in layers:
            self.layer_combo.addItem(lyr.name(), lyr.id())

        self.layer_combo.blockSignals(False)

        if layers:
            self.layer_combo.setCurrentIndex(0)
        self._on_layer_changed()

    def _current_layer(self):
        layer_id = self.layer_combo.currentData()
        if not layer_id:
            return None
        return QgsProject.instance().mapLayer(layer_id)

    def _on_layer_changed(self):
        layer = self._current_layer()
        self._populate_fields_table(layer)
        self._populate_label_field_combo(layer)
        self._clear_category_table()
        if layer is not None:
            self.enable_labels_checkbox.setChecked(layer.labelsEnabled())

    # ------------------------------------------------------------------
    # Table des champs
    # ------------------------------------------------------------------
    def _populate_fields_table(self, layer):
        self.fields_table.setRowCount(0)
        if layer is None:
            return
        for field in layer.fields():
            row = self.fields_table.rowCount()
            self.fields_table.insertRow(row)
            self.fields_table.setItem(row, 0, QTableWidgetItem(field.name()))
            self.fields_table.setItem(row, 1, QTableWidgetItem(field.typeName()))

    def _populate_label_field_combo(self, layer):
        self.label_field_combo.clear()
        if layer is None:
            return
        for field in layer.fields():
            self.label_field_combo.addItem(field.name())

    def _on_label_field_changed(self):
        # Un tableau de couleurs chargé pour un champ n'a plus de sens si
        # l'utilisateur change le champ d'étiquetage : on le vide.
        self._clear_category_table()

    # ------------------------------------------------------------------
    # Couleur différente par valeur du champ
    # ------------------------------------------------------------------
    MAX_CATEGORY_VALUES = 30

    def _on_toggle_categorize(self, checked):
        self.load_values_button.setEnabled(checked)
        self.values_color_table.setEnabled(checked)
        if not checked:
            self._clear_category_table()

    def _clear_category_table(self):
        self.values_color_table.setRowCount(0)
        self.category_colors = {}
        self.category_values = {}

    def _generate_color_palette(self, count):
        """Génère `count` couleurs visuellement distinctes (roue de teintes)."""
        colors = []
        if count <= 0:
            return colors
        for i in range(count):
            hue = i / count
            r, g, b = colorsys.hsv_to_rgb(hue, 0.60, 0.85)
            colors.append(QColor(int(r * 255), int(g * 255), int(b * 255)))
        return colors

    def _make_color_swatch_button(self, color, row):
        button = QPushButton()
        button.setFixedWidth(48)
        button.setStyleSheet(f"background-color: {color.name()}; border: 1px solid #444;")
        button.setToolTip("Cliquer pour changer la couleur de cette valeur")
        button.clicked.connect(lambda _checked, r=row: self._on_pick_category_color(r))
        return button

    def _on_pick_category_color(self, row):
        current = self.category_colors.get(row, QColor(0, 0, 0))
        color = QColorDialog.getColor(current, self, "Couleur de la valeur")
        if not color.isValid():
            return
        self.category_colors[row] = color
        button = self.values_color_table.cellWidget(row, 1)
        if button is not None:
            button.setStyleSheet(f"background-color: {color.name()}; border: 1px solid #444;")

    def _on_load_values(self):
        layer = self._current_layer()
        if layer is None:
            QMessageBox.warning(self, PLUGIN_TITLE, "Aucune couche sélectionnée.")
            return

        field_name = self.label_field_combo.currentText()
        if not field_name:
            QMessageBox.warning(self, PLUGIN_TITLE, "Aucun champ sélectionné pour l'étiquette.")
            return

        field_index = layer.fields().indexOf(field_name)
        if field_index < 0:
            QMessageBox.warning(self, PLUGIN_TITLE, f"Champ « {field_name} » introuvable sur la couche.")
            return

        unique_values = layer.uniqueValues(field_index)
        try:
            sorted_values = sorted(unique_values, key=lambda v: (v is None, v))
        except TypeError:
            # Valeurs de types hétérogènes non comparables entre elles : tri par texte.
            sorted_values = sorted(unique_values, key=lambda v: str(v))

        if not sorted_values:
            QMessageBox.information(self, PLUGIN_TITLE, "Cette couche ne contient aucune valeur pour ce champ.")
            return

        truncated = len(sorted_values) > self.MAX_CATEGORY_VALUES
        display_values = sorted_values[: self.MAX_CATEGORY_VALUES]

        self._clear_category_table()
        palette = self._generate_color_palette(len(display_values))

        for row, value in enumerate(display_values):
            self.values_color_table.insertRow(row)
            display_text = "NULL" if value is None else str(value)
            self.values_color_table.setItem(row, 0, QTableWidgetItem(display_text))

            color = palette[row]
            self.category_colors[row] = color
            self.category_values[row] = value
            self.values_color_table.setCellWidget(row, 1, self._make_color_swatch_button(color, row))

        if truncated:
            QMessageBox.information(
                self, PLUGIN_TITLE,
                f"{len(sorted_values)} valeurs distinctes trouvées ; seules les "
                f"{self.MAX_CATEGORY_VALUES} premières sont affichées ci-dessus.\n"
                "Les valeurs non listées utiliseront la couleur unique par défaut."
            )

    @staticmethod
    def _build_value_expression(field_name, value):
        quoted_field = f'"{field_name}"'
        if value is None:
            return f"{quoted_field} IS NULL"
        if isinstance(value, bool):
            return f"{quoted_field} = {'TRUE' if value else 'FALSE'}"
        if isinstance(value, (int, float)):
            return f"{quoted_field} = {value}"
        escaped = str(value).replace("'", "''")
        return f"{quoted_field} = '{escaped}'"

    # ------------------------------------------------------------------
    # Copie des champs (presse-papiers)
    # ------------------------------------------------------------------
    def _on_copy_fields(self):
        if self.fields_table.rowCount() == 0:
            QMessageBox.information(self, PLUGIN_TITLE, "Aucun champ à copier.")
            return

        selected_rows = sorted({index.row() for index in self.fields_table.selectedIndexes()})
        rows_to_copy = selected_rows if selected_rows else range(self.fields_table.rowCount())

        lines = []
        for row in rows_to_copy:
            name_item = self.fields_table.item(row, 0)
            type_item = self.fields_table.item(row, 1)
            name = name_item.text() if name_item else ""
            field_type = type_item.text() if type_item else ""
            lines.append(f"{name}\t{field_type}")

        QApplication.clipboard().setText("\n".join(lines))

        count = len(lines)
        label = "champ" if count == 1 else "champs"
        if self.iface:
            self.iface.messageBar().pushSuccess(
                PLUGIN_TITLE, f"{count} {label} copié(s) dans le presse-papiers."
            )

    # ------------------------------------------------------------------
    # Suppression de champ(s)
    # ------------------------------------------------------------------
    def _on_delete_fields(self):
        layer = self._current_layer()
        if layer is None:
            QMessageBox.warning(self, PLUGIN_TITLE, "Aucune couche sélectionnée.")
            return

        selected_rows = sorted({index.row() for index in self.fields_table.selectedIndexes()})
        if not selected_rows:
            QMessageBox.information(
                self, PLUGIN_TITLE,
                "Sélectionnez au moins une ligne (un champ) dans la table avant de supprimer."
            )
            return

        field_names = []
        for row in selected_rows:
            name_item = self.fields_table.item(row, 0)
            if name_item:
                field_names.append(name_item.text())

        if not field_names:
            return

        names_preview = ", ".join(f"« {n} »" for n in field_names)
        confirm = QMessageBox.question(
            self, PLUGIN_TITLE,
            f"Supprimer définitivement {len(field_names)} champ(s) sur cette couche ?\n\n"
            f"{names_preview}\n\n"
            "Cette action est irréversible et supprime aussi les valeurs associées "
            "sur toutes les entités.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            return

        provider = layer.dataProvider()
        if not (provider.capabilities() & QgsVectorDataProvider.DeleteAttributes):
            QMessageBox.critical(
                self, PLUGIN_TITLE,
                "Cette couche ne permet pas la suppression de champs (format en lecture "
                "seule ou source non éditable)."
            )
            return

        # Les index sont recalculés juste avant l'édition : plus sûr que de
        # réutiliser des index potentiellement obsolètes venus de la table.
        indices_to_delete = [
            layer.fields().indexOf(name)
            for name in field_names
            if layer.fields().indexOf(name) >= 0
        ]
        if not indices_to_delete:
            QMessageBox.warning(self, PLUGIN_TITLE, "Aucun des champs sélectionnés n'a été retrouvé sur la couche.")
            return

        layer.startEditing()
        success = provider.deleteAttributes(indices_to_delete)
        layer.updateFields()
        commit_ok = layer.commitChanges()

        if success and commit_ok:
            deleted_label = "champ" if len(indices_to_delete) == 1 else "champs"
            QMessageBox.information(
                self, PLUGIN_TITLE, f"{len(indices_to_delete)} {deleted_label} supprimé(s) avec succès."
            )
            self._on_layer_changed()
        else:
            layer.rollBack()
            QMessageBox.critical(self, PLUGIN_TITLE, "Échec de la suppression du/des champ(s).")

    # ------------------------------------------------------------------
    # Ajout de champ
    # ------------------------------------------------------------------
    def _on_add_field(self):
        layer = self._current_layer()
        if layer is None:
            QMessageBox.warning(self, PLUGIN_TITLE, "Aucune couche sélectionnée.")
            return

        name = self.new_field_name.text().strip()
        if not name:
            QMessageBox.warning(self, PLUGIN_TITLE, "Veuillez saisir un nom de champ.")
            return

        if name in [f.name() for f in layer.fields()]:
            QMessageBox.warning(self, PLUGIN_TITLE, f"Le champ « {name} » existe déjà.")
            return

        qvariant_type = FIELD_TYPES[self.new_field_type.currentText()]
        length = self.new_field_length.value()

        if qvariant_type == QVariant.String:
            new_field = QgsField(name, qvariant_type, "string", length)
        elif qvariant_type == QVariant.Double:
            new_field = QgsField(name, qvariant_type, "double", 20, 6)
        else:
            new_field = QgsField(name, qvariant_type)

        provider = layer.dataProvider()
        capabilities = provider.capabilities()

        if not (capabilities & QgsVectorDataProvider.AddAttributes):
            QMessageBox.critical(
                self, PLUGIN_TITLE,
                "Cette couche ne permet pas l'ajout de champs (format en lecture seule ou source non éditable)."
            )
            return

        layer.startEditing()
        success = provider.addAttributes([new_field])
        layer.updateFields()
        commit_ok = layer.commitChanges()

        if success and commit_ok:
            QMessageBox.information(self, PLUGIN_TITLE, f"Champ « {name} » ajouté avec succès.")
            self.new_field_name.clear()
            self._on_layer_changed()
        else:
            layer.rollBack()
            QMessageBox.critical(self, PLUGIN_TITLE, "Échec de l'ajout du champ.")

    # ------------------------------------------------------------------
    # Étiquettes
    # ------------------------------------------------------------------
    def _update_color_preview(self):
        self.color_preview.setStyleSheet(
            f"background-color: {self.current_label_color.name()}; border: 1px solid #444;"
        )

    def _on_choose_color(self):
        color = QColorDialog.getColor(self.current_label_color, self, "Couleur des étiquettes")
        if color.isValid():
            self.current_label_color = color
            self._update_color_preview()

    def _build_pal_settings(self, field_name, color):
        settings = QgsPalLayerSettings()
        settings.fieldName = field_name
        settings.placement = QgsPalLayerSettings.Placement.OverPoint

        text_format = QgsTextFormat()
        text_format.setSize(self.label_size_spin.value())
        text_format.setColor(color)

        buffer_settings = QgsTextBufferSettings()
        buffer_settings.setEnabled(True)
        buffer_settings.setSize(1.0)
        buffer_settings.setColor(QColor(255, 255, 255))
        text_format.setBuffer(buffer_settings)

        settings.setFormat(text_format)
        return settings

    def _build_simple_labeling(self, field_name):
        settings = self._build_pal_settings(field_name, self.current_label_color)
        return QgsVectorLayerSimpleLabeling(settings)

    def _build_rule_based_labeling(self, field_name):
        root_rule = QgsRuleBasedLabeling.Rule(QgsPalLayerSettings())

        for row in range(self.values_color_table.rowCount()):
            value = self.category_values.get(row)
            color = self.category_colors.get(row, self.current_label_color)
            settings = self._build_pal_settings(field_name, color)
            expression = self._build_value_expression(field_name, value)
            item = self.values_color_table.item(row, 0)
            description = item.text() if item else str(value)
            rule = QgsRuleBasedLabeling.Rule(
                settings, filterExp=expression, description=description
            )
            root_rule.appendChild(rule)

        # Règle « sinon » : couvre les valeurs non listées (au-delà de la limite
        # d'affichage, ou apparues après le chargement de la liste). Utilise la
        # couleur unique par défaut.
        else_settings = self._build_pal_settings(field_name, self.current_label_color)
        else_rule = QgsRuleBasedLabeling.Rule(
            else_settings, elseRule=True, description="Autres valeurs"
        )
        root_rule.appendChild(else_rule)

        return QgsRuleBasedLabeling(root_rule)

    def _on_apply_labels(self):
        layer = self._current_layer()
        if layer is None:
            QMessageBox.warning(self, PLUGIN_TITLE, "Aucune couche sélectionnée.")
            return

        enable = self.enable_labels_checkbox.isChecked()

        if enable:
            field_name = self.label_field_combo.currentText()
            if not field_name:
                QMessageBox.warning(self, PLUGIN_TITLE, "Aucun champ disponible pour l'étiquette.")
                return

            if self.categorize_checkbox.isChecked():
                if self.values_color_table.rowCount() == 0:
                    QMessageBox.warning(
                        self, PLUGIN_TITLE,
                        "Cliquez d'abord sur « Charger les valeurs du champ » avant "
                        "d'appliquer une couleur différente par valeur."
                    )
                    return
                labeling = self._build_rule_based_labeling(field_name)
            else:
                labeling = self._build_simple_labeling(field_name)

            layer.setLabeling(labeling)
            layer.setLabelsEnabled(True)
        else:
            layer.setLabelsEnabled(False)

        layer.triggerRepaint()
        if self.iface:
            self.iface.mapCanvas().refresh()

        QMessageBox.information(
            self, PLUGIN_TITLE,
            "Étiquettes activées." if enable else "Étiquettes désactivées."
        )

    # ------------------------------------------------------------------
    # Aide
    # ------------------------------------------------------------------
    def _on_show_help(self):
        # QMessageBox ne supporte pas setOpenExternalLinks (méthode propre à
        # QLabel) : on utilise donc une petite QDialog avec un QLabel interne,
        # qui elle gère correctement les liens cliquables en texte riche.
        help_dialog = QDialog(self)
        help_dialog.setWindowTitle(f"Aide — {PLUGIN_TITLE}")
        help_dialog.setMinimumWidth(420)

        layout = QVBoxLayout(help_dialog)

        label = QLabel(HELP_TEXT, help_dialog)
        label.setTextFormat(Qt.RichText)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextBrowserInteraction)
        label.setOpenExternalLinks(True)
        layout.addWidget(label)

        close_button = QPushButton("Fermer", help_dialog)
        close_button.clicked.connect(help_dialog.close)
        button_row = QHBoxLayout()
        button_row.addStretch(1)
        button_row.addWidget(close_button)
        layout.addLayout(button_row)

        help_dialog.exec_()
