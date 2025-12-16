from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QTextEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QFormLayout, QMessageBox, QDialog, QSpacerItem,
    QFileDialog, QStackedLayout, QGroupBox, QFrame, QSlider, QSizePolicy 
)


def set_field_error_style(self, line_edit, is_error):
    if is_error:
        line_edit.setStyleSheet("background-color: #ff2301;")
    else:
        line_edit.setStyleSheet("") # Reset to default

def validar(self):
    self.nombre = self.nombre_input.text().strip()
    self.apellido = self.apellido_input.text().strip()
    self.nombre_completo = f"{self.nombre} {self.apellido}".strip()
    self.edad = self.edad_input.text().strip()
    self.altura = self.altura_input.text().strip() if hasattr(self, "altura_input") else ""
    self.segmento1 = self.segmento_cf_input.text().strip() if hasattr(self, "segmento_cf_input") else ""
    self.sistolica = self.sistolica_input.text().strip() if hasattr(self, "sistolica_input") else ""
    self.diastolica = self.diastolica_input.text().strip() if hasattr(self, "diastolica_input") else ""
    self.observacion = self.observacion_input.text().strip()

    # Reset styles
    for field in [
        getattr(self, "nombre_input", None),
        getattr(self, "apellido_input", None),
        getattr(self, "edad_input", None),
        getattr(self, "altura_input", None),
        getattr(self, "segmento2_input", None),
        getattr(self, "sistolica_input", None),
        getattr(self, "diastolica_input", None),
    ]:
        if field:
            self.set_field_error_style(field, False)

    error_messages = []

    # --- Nombre ---
    if not self.nombre or not self.apellido:
        error_messages.append("Debés ingresar Nombre y Apellido.")
        self.set_field_error_style(self.nombre_input, True)
        self.set_field_error_style(self.apellido_input, True)
    elif not all(char.isalpha() or char.isspace() for char in self.nombre_completo):
        error_messages.append("El Nombre solo debe contener caracteres alfabéticos.")
        self.set_field_error_style(self.nombre_input, True)
        self.set_field_error_style(self.apellido_input, True)

    # --- Altura ---
    if not self.modo_medicion == "vopcf":
        try:
            altura_cm = float(self.altura)
            if not (60 <= altura_cm <= 250):
                error_messages.append("La altura debe estar entre 60 y 250 cm.")
                self.set_field_error_style(self.altura_input, True)
        except ValueError:
            error_messages.append("La altura debe ser un número válido.")
            self.set_field_error_style(self.altura_input, True)
            altura_cm = None
    else:
        try:
            distancia_cf = float(self.segmento1)
            if not (60 <= distancia_cf <= 250):
                error_messages.append("La distancia entre sensores debe estar entre 60 y 250 cm.")
                self.set_field_error_style(self.segmento_cf_input, True)
        except ValueError:
            error_messages.append("La La distancia entre sensores debe ser un número válido.")
            self.set_field_error_style(self.segmento_cf_input, True)
            distancia_cf = None

    # --- Edad ---
    try:
        edad_int = int(self.edad)
        if not (5 <= edad_int <= 120):
            error_messages.append("La edad debe estar entre 5 y 120 años.")
            self.set_field_error_style(self.edad_input, True)
    except ValueError:
        error_messages.append("La edad debe ser un número entero válido.")
        self.set_field_error_style(self.edad_input, True)

    # -----------------
    # Validaciones según modo
    # -----------------
    """
    # Validaciones midinedo hasta los sensores
    if self.modo_medicion == "vopbt" or self.modo_medicion == "voprt" or self.modo_medicion == "vopbt_cavi":
        # Segmentos
        try:
            segmento1_cm = float(self.segmento1)
            if altura_cm and not (segmento1_cm < altura_cm):
                error_messages.append("La altura debe ser mayor al Segmento 2.")
                self.set_field_error_style(self.segmento2_input, True)
        except ValueError:
            error_messages.append("Segmento 2 debe ser un número válido.")
            self.set_field_error_style(self.segmento2_input, True)

        try:
            segmento2_cm = float(self.segmento2)
            if altura_cm and not (segmento2_cm < altura_cm):
                error_messages.append("La altura debe ser mayor al Segmento 3.")
                self.set_field_error_style(self.segmento3_input, True)
        except ValueError:
            error_messages.append("Segmento 3 debe ser un número válido.")
            self.set_field_error_style(self.segmento3_input, True)
    """

    if self.modo_medicion == "vopbt_cavi":
        # Presiones
        try:
            sistolica_val = float(self.sistolica)
            if not (70 <= sistolica_val <= 200):
                error_messages.append("La presión sistólica debe estar entre 70 y 200 mmHg.")
                self.set_field_error_style(self.sistolica_input, True)
        except ValueError:
            error_messages.append("La presión sistólica debe ser un número válido.")
            self.set_field_error_style(self.sistolica_input, True)

        try:
            diastolica_val = float(self.diastolica)
            if not (40 <= diastolica_val <= 120):
                error_messages.append("La presión diastólica debe estar entre 40 y 120 mmHg.")
                self.set_field_error_style(self.diastolica_input, True)
        except ValueError:
            error_messages.append("La presión diastólica debe ser un número válido.")
            self.set_field_error_style(self.diastolica_input, True)

    # -----------------
    # Mostrar errores
    # -----------------
    if error_messages:
        QMessageBox.warning(self, "Datos inválidos", "\n".join(error_messages))
        return

    # ✅ Si pasa validación: mostrar en labels
    self.nombre_label.setText(f"Nombre: {self.nombre_completo}")
    self.edad_label.setText(f"Edad: {self.edad}")
    if self.modo_medicion == "vopcf":
        self.altura_label.setText(f"Segmento: {self.segmento1} cm")
    else:
        self.altura_label.setText(f"Altura: {self.altura} cm")
    self.modo_label.setText(f"Modo de Medición: {self.modo_medicion}")
    self.observacion_label.setText(f"Observación: {self.observacion}")

    self.stacked_layout.setCurrentIndex(2)
