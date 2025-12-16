from ArtemisHeader import ArtemisHeader
     
from PyQt5.QtWidgets import (
    QLabel, QVBoxLayout, QHBoxLayout, QPushButton,
    QWidget, QFormLayout, QLineEdit, QSizePolicy,
    QCheckBox, QButtonGroup
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from functools import partial
from ScalableImage import ScalableImage

# ----------- PÁGINA 1: Selección de medición -----------
def init_inicio(self):
    self.artemis_header = ArtemisHeader(self)  

    # --- Estilos CSS ---
    style_medicion = """
        QPushButton { background-color: #ECECEC; color: #333333; border: 2px solid #BBBBBB; border-radius: 8px; padding: 10px 20px; font-size: 14px; font-weight: 500; }
        QPushButton:hover { background-color: #DDDDDD; }
        QPushButton:checked { background-color: #1A73E8; color: white; border: 2px solid #005AEE; font-weight: bold; }
    """
    style_cavi = """
        QPushButton { background-color: white; color: #555555; border: 1px dashed #AAAAAA; border-radius: 6px; padding: 8px 15px; font-size: 13px; }
        QPushButton:checked { background-color: #FFC107; color: #333333; border: 2px solid #FFA000; font-weight: bold; }
        QPushButton:hover { background-color: #F8F8F8; }
    """

    # Definir paciente nuevo o cargar paciente
    patient_info_layout = QHBoxLayout() 
    
    self.carga_btn = QPushButton("Cargar datos")
    self.carga_btn.setCheckable(True)
    self.carga_btn.setStyleSheet(style_medicion)
    self.carga_btn.clicked.connect(self.leer_y_graficar)
    self.stacked_layout.setCurrentIndex(2)

    self.newp_btn = QPushButton("Nuevo paciente")
    self.newp_btn.setCheckable(True)
    self.newp_btn.setStyleSheet(style_medicion)

    self.modo_grupo = QButtonGroup(self)
    self.modo_grupo.setExclusive(True) # Esto asegura que solo uno esté marcado a la vez
    self.modo_grupo.addButton(self.carga_btn)
    self.modo_grupo.addButton(self.newp_btn)


    patient_info_layout.addWidget(self.carga_btn)
    patient_info_layout.addWidget(self.newp_btn)    

    self.newp_btn.toggled.connect(self.toggle_patient_options)
    self.carga_btn.toggled.connect(self.toggle_patient_options)

    # Layout para la carga de un nuevo paciente
    new_patient_layout = QVBoxLayout() 
    
    # Título
    titulo_label = QLabel("Tipos de Mediciones")
    titulo_label.setAlignment(Qt.AlignCenter)
    titulo_label.setStyleSheet("font-size: 18px; font-weight: bold;")

    # Botones de medición
    self.vopcf_btn = QPushButton("VOP Carótida - Femoral")
    self.vopbt_btn = QPushButton("VOP Braquial - Tibial")
    self.voprt_btn = QPushButton("VOP Radial - Tibial")
    self.vopcf_btn.setCheckable(True)
    self.vopbt_btn.setCheckable(True)
    self.voprt_btn.setCheckable(True)

    self.vopcf_btn.setStyleSheet(style_medicion)
    self.vopbt_btn.setStyleSheet(style_medicion)
    self.voprt_btn.setStyleSheet(style_medicion)

    # Grupo exclusivo
    self.tipo_grupo = QButtonGroup()
    self.tipo_grupo.setExclusive(True)
    self.tipo_grupo.addButton(self.vopcf_btn)
    self.tipo_grupo.addButton(self.vopbt_btn)
    self.tipo_grupo.addButton(self.voprt_btn)

    botones_layout = QHBoxLayout()
    botones_layout.addWidget(self.vopcf_btn)
    botones_layout.addWidget(self.vopbt_btn)
    botones_layout.addWidget(self.voprt_btn)

    # Boton de CAVI (solo visible si se selecciona VOPbt)
    self.cavi_btn = QPushButton("Medir CAVI")
    self.cavi_btn.setCheckable(True)  # CRUCIAL: Lo hace funcionar como un toggle
    self.cavi_btn.setVisible(False)

    self.cavi_btn.setStyleSheet(style_cavi)
    
    self.vopcf_btn.clicked.connect(lambda: self.cavi_btn.setVisible(False))
    self.vopbt_btn.clicked.connect(lambda: self.cavi_btn.setVisible(True))
    self.voprt_btn.clicked.connect(lambda: self.cavi_btn.setVisible(False))

    # Botón continuar
    continuar_btn = QPushButton("Continuar")
    continuar_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
    continuar_btn.clicked.connect(self.ir_a_formulario)

    new_patient_layout.addWidget(titulo_label)
    new_patient_layout.addLayout(botones_layout)
    new_patient_layout.addWidget(self.cavi_btn)
    new_patient_layout.addSpacing(20)
    new_patient_layout.addWidget(continuar_btn, alignment=Qt.AlignCenter)

    self.new_patient_options_widget = QWidget()
    self.new_patient_options_widget.setLayout(new_patient_layout)

    self.new_patient_options_widget.setVisible(False)

    # Layout de la página
    layout = QVBoxLayout()
    layout.addWidget(self.artemis_header)
    layout.addSpacing(15)
    layout.addLayout(patient_info_layout)
    layout.addSpacing(15)
    layout.addWidget(self.new_patient_options_widget)
    layout.addStretch(1) 

    contenedor = QWidget()
    contenedor.setLayout(layout)
    self.stacked_layout.addWidget(contenedor)

def toggle_patient_options(self, checked):
    # 'checked' es True si el botón que emitió la señal está marcado
    if self.newp_btn.isChecked():
        # Si 'Nuevo paciente' está seleccionado, muestra las opciones
        self.new_patient_options_widget.setVisible(True)
    elif self.carga_btn.isChecked():
        # Si 'Cargar datos' está seleccionado, oculta las opciones
        self.new_patient_options_widget.setVisible(False)
    else:
        # Si ninguno está marcado, también oculta
        self.new_patient_options_widget.setVisible(False)


# ----------- Formulario "persistente" -----------
def init_formulario(self):
    self.artemis_header = ArtemisHeader(self)
     
    # Ahora podés crear los inputs dinámicamente según el modo
    min_input_height = 35
    def make_input():
        w = QLineEdit()
        w.setMinimumHeight(min_input_height)
        w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        return w

    # Campos obligatorios
    self.nombre_input = make_input()
    self.apellido_input = make_input()
    self.edad_input = make_input()
    self.altura_input = make_input()
    self.observacion_input = make_input()
    self.segmento_cf_input = make_input()
    self.sistolica_input = make_input()
    self.diastolica_input = make_input()

    self.form = QFormLayout()
    self.form.addRow("Nombre:", self.nombre_input)
    self.form.addRow("Apellido:", self.apellido_input)
    self.form.addRow("Edad:", self.edad_input)
    self.form.addRow("Altura (cm):", self.altura_input)

    self.form.addRow("Distancia entre \n sensores (cm):", self.segmento_cf_input)

    self.form.addRow("Presión Sistólica (mmHg):", self.sistolica_input)
    self.form.addRow("Presión Diastólica (mmHg):", self.diastolica_input)

    """
    # Inputs condicionales
    if self.modo_medicion in ["vopbt", "voprt", "vopbt_cavi"]:
        self.row_seg2= self.segmento2_input = QLineEdit()
        self.row_seg3 = self.segmento3_input = QLineEdit()
        self.form.addRow("Segmento 2 (cm):", self.segmento2_input)
        self.form.addRow("Segmento 3 (cm):", self.segmento3_input)

    if self.modo_medicion == "vopbt_cavi":
        self.sistolica_input = QLineEdit()
        self.diastolica_input = QLineEdit()
        self.form.addRow("Presión Sistólica (mmHg):", self.sistolica_input)
        self.form.addRow("Presión Diastólica (mmHg):", self.diastolica_input)

    """
        
    self.form.addRow("Observación:", self.observacion_input)

    # ---------- Botones ----------
    botones_hbox = QHBoxLayout()

    volver_btn = QPushButton("Volver")
    volver_btn.setStyleSheet("background-color: #f44336; color: white; font-weight: bold;")
    volver_btn.clicked.connect(partial(self.stacked_layout.setCurrentIndex, 0))
    botones_hbox.addWidget(volver_btn)

    borrar_btn = QPushButton("Borrar todo")
    borrar_btn.setStyleSheet("background-color: #FFC107; color: black; font-weight: bold;")
    borrar_btn.clicked.connect(self.limpiar_formulario)
    botones_hbox.addWidget(borrar_btn)

    continuar_btn = QPushButton("Continuar")
    continuar_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
    continuar_btn.clicked.connect(self.validar)
    botones_hbox.addWidget(continuar_btn)


    # ----------- IMAGEN SEGÚN OPCIÓN -----------
    """
    self.img_label = QLabel()
    self.img_label = ScalableImage("anatomia_cf.jpeg", parent=self)
    self.img_label.setAlignment(Qt.AlignCenter)
    """

    self.img_label = QLabel(parent=self)
    self.img_label.setScaledContents(True)      # ¡Esta es la clave para que la imagen se escale!
    self.img_label.setPixmap(QPixmap("anatomia_cf.jpeg")) # Le ponemos la imagen inicial
    # self.img_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding) # Le decimos que ocupe el espacio disponible
    self.img_label.setAlignment(Qt.AlignCenter)
    self.img_label.setMaximumHeight(400)

    # Layout para la imagen (columna izquierda)
    image_vbox = QVBoxLayout()
    image_vbox.addWidget(self.img_label, alignment=Qt.AlignCenter)
    image_vbox.addStretch(1)

    # Layout para el formulario (columna derecha)
    form_vbox = QVBoxLayout()
    form_vbox.addLayout(self.form)
    form_vbox.addSpacing(20)
    form_vbox.addLayout(botones_hbox)
    form_vbox.addStretch(1)

    # HBox general con imagen a la izquierda y formulario a la derecha
    image_and_form_hbox = QHBoxLayout()
    image_and_form_hbox.addLayout(image_vbox, stretch=1)
    image_and_form_hbox.addSpacing(30)
    image_and_form_hbox.addLayout(form_vbox, stretch=2)

    # Layout principal
    layout = QVBoxLayout()
    layout.addWidget(self.artemis_header)
    layout.addSpacing(15)
    layout.addLayout(image_and_form_hbox)
    layout.addStretch(1)

    self.form_widget = QWidget()
    self.form_widget.setLayout(layout)
    self.stacked_layout.addWidget(self.form_widget)

    #self.actualizar_formulario()

def set_row_visible(self, input_widget, visible):
    """Oculta o muestra una fila completa (etiqueta + campo) del QFormLayout."""
    for i in range(self.form.rowCount()):
        label_item = self.form.itemAt(i, QFormLayout.LabelRole)
        field_item = self.form.itemAt(i, QFormLayout.FieldRole)

        if field_item and field_item.widget() == input_widget:
            # Oculta o muestra ambos
            if label_item and label_item.widget():
                label_item.widget().setVisible(visible)
            if field_item.widget():
                field_item.widget().setVisible(visible)
            return 

    print(f"No se encontró el widget {input_widget} en el formulario.")

def actualizar_formulario(self):
    print(f"Actualizando formulario | modo: {self.modo_medicion}")

    image_map = {
        "vopcf": "anatomia_cf.jpeg",
        "voprt": "anatomia_rt.jpeg",
        "vopbt": "anatomia_bt.jpeg",
        "vopbt_cavi": "anatomia_bt.jpeg"  # Usa la misma imagen que vopbt
    }
    
    image_path = image_map.get(self.modo_medicion, "anatomia_bt.jpeg")
    
    # --- Con un QLabel estándar, solo necesitas setPixmap. ---
    self.img_label.setPixmap(QPixmap(image_path))

    # --- Reglas de visibilidad ---
    mostrar_segmentos = self.modo_medicion == "vopcf"
    mostrar_altura = not mostrar_segmentos
    mostrar_presiones = self.modo_medicion == "vopbt_cavi"

    # --- Altura / Distancia ---
    self.set_row_visible(self.altura_input, mostrar_altura)
    self.set_row_visible(self.segmento_cf_input, mostrar_segmentos)
    print(f"   • Altura visible: {mostrar_altura} | Distancia visible: {mostrar_segmentos}")

    # --- Presiones sistólica y diastólica ---
    for input_widget in [self.sistolica_input, self.diastolica_input]:
        self.set_row_visible(input_widget, mostrar_presiones)
        print(f"   • Presión visible: {mostrar_presiones}")

    # --- Forzar actualización visual ---
    """
    self.form_widget.adjustSize()
    self.form_widget.updateGeometry()
    self.form_widget.repaint()
    """

    # También actualiza el layout contenedor por seguridad
    if self.form_widget.parentWidget():
        self.form_widget.parentWidget().updateGeometry()
        self.form_widget.parentWidget().adjustSize()
    
def ir_a_formulario(self):
    # Determinar el modo
    if self.vopcf_btn.isChecked():
        self.modo_medicion = "vopcf"
    elif self.vopbt_btn.isChecked():
        # Solo tiene sentido CAVI si estamos en vopbt
        self.modo_medicion = "vopbt_cavi" if self.cavi_btn.isChecked() else "vopbt"
    elif self.voprt_btn.isChecked():
        self.modo_medicion = "voprt"

    # 🔑 Construir formulario recién acá
    print("Modo actual:", self.modo_medicion)
    self.actualizar_formulario()

    self.stacked_layout.setCurrentWidget(self.form_widget)


# ----------- Función para limpiar todos los campos -----------
def limpiar_formulario(self):
    for widget in [self.nombre_input, self.apellido_input, self.edad_input,
                   self.altura_input, self.segmento2_input, self.segmento3_input,
                   self.sistolica_input, self.diastolica_input, self.observacion_input]:
        if widget:
            widget.clear()
