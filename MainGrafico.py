import json
import numpy as np
import pandas as pd
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QTextEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QFormLayout, QMessageBox, QDialog, QSpacerItem,
    QFileDialog, QStackedLayout, QGroupBox, QFrame, QSlider, QSizePolicy 
)
from PyQt5.QtGui import QPixmap, QFont, QPalette, QColor, QPainter
from PyQt5.QtCore import Qt, QDateTime
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from scipy.signal import butter, filtfilt, find_peaks
from ScalableImage import ScalableImage
from Procesamiento import DataProcessor
from RealTimeGraph import RealTimeGraph

#El botón de cargar archivo debería ser en el inicio, no en el final → Pregunta Paciente nuevo o Cargar archivo 

#Tengo que cambiar los nombres, altura, etc. para los labels de arriba → ok

#Además, el gráfico se ve mal → ok

def abrir_archivos(self, path):
    datos = []

    try:
        with open(path, 'r') as archivo:
            for i, linea in enumerate(archivo):
                linea = linea.strip()
                if not linea:
                    continue
            
                # Info del paciente
                if i == 0:
                    try:
                        paciente_info = json.loads(linea)
                        print("Paciente:", paciente_info)
                        self.nombre_completo = paciente_info["Nombre"]
                        self.edad = paciente_info["Edad"]
                        self.modo_medicion = paciente_info["Modo"]
                        self.observacion = paciente_info["Observaciones"]

                        if paciente_info["Modo"] == "vopcf":
                            self.segmento1 = paciente_info["Segmento"]
                        else:
                            self.altura = paciente_info["Altura"]

                        if paciente_info["Modo"] == "vopbt_cavi":
                            self.sistolica = paciente_info["Presion Sistolica"]
                            self.diastolica = paciente_info["Presion Diastolica"]
                        
                        self.nombre_label.setText(f"Nombre: {self.nombre_completo}")
                        self.edad_label.setText(f"Edad: {self.edad}")
                        if self.modo_medicion == "vopcf":
                            self.altura_label.setText(f"Segmento: {self.segmento1} cm")
                        else:
                            self.altura_label.setText(f"Altura: {self.altura} cm")
                        self.modo_label.setText(f"Modo de Medición: {self.modo_medicion}")
                        self.observacion_label.setText(f"Observación: {self.observacion}")

                        self.stacked_layout.setCurrentIndex(2)

                    except Exception as e:
                        print(f"Error pasando info paciente: {e}")
                    continue


                if "Datos recibidos de Arduino:" in linea:
                    try:
                        json_str = linea.strip().split("Datos recibidos de Arduino: ")[1]
                        dato = json.loads(json_str)
                        if all(k in dato for k in ["t", "braquial", "tibial"]):
                            datos.append({
                                "t": float(dato["t"]),
                                "braquial": float(dato["braquial"]),
                                "tibial": float(dato["tibial"])
                            })
                    except Exception:
                        continue
    except FileNotFoundError:
        QMessageBox.critical(self, "Error", f"No se pudo leer el archivo {path}")
        return

    return datos

def leer_y_graficar(self):
    path, _ = QFileDialog.getOpenFileName(self, "Seleccionar archivo", "", "Text Files (*.txt)")
    if not path:
        return

    rt = self.graph_rt

    """try:
        altura_cm = float(self.altura)
    except ValueError:
        QMessageBox.warning(self, "Entrada inválida", "La altura debe ser un número válido.")
        return"""

    datos = []
    datos= abrir_archivos(self, path)
    
    if not datos:
        QMessageBox.warning(self, "Sin datos", "No se encontraron datos válidos.")
        return

    fs=50
    t0 = datos[0]["t"]
    self.t_vals_raw = np.array([(d["t"]-t0) / 1000 for d in datos])
    self.braquial_vals_raw = np.array([d["braquial"] for d in datos])
    self.tibial_vals_raw = np.array([d["tibial"] for d in datos])
    
    self.scroll_slider.setValue(0)

    try:
        self.subject_age_result = int(self.edad)
    except ValueError:
        self.subject_age_result = None

    # Usar la nueva función para filtrar, graficar y calcular VOP/CAVI
    if self.modo_medicion == "vopcf":
        procesar_y_graficar(
            self,
            self.t_vals_raw,
            self.braquial_vals_raw,
            self.tibial_vals_raw,
            float(self.segmento1),
            max_y= max(self.braquial_vals_raw.max(), self.tibial_vals_raw.max())+0.5
        )
    else:
        procesar_y_graficar(
            self,
            self.t_vals_raw,
            self.braquial_vals_raw,
            self.tibial_vals_raw,
            float(self.altura),
            max_y= max(self.braquial_vals_raw.max(), self.tibial_vals_raw.max())+0.5
        )

    # Y hacé esto en su lugar:
    arr_t = self.t_vals_raw
    arr_b = rt.filtro_pasabajo(rt.apply_notch(self.braquial_vals_raw))
    arr_ti = rt.filtro_pasabajo(rt.apply_notch(self.tibial_vals_raw))

    rt.curve_braquial.setData(arr_t, arr_b)
    rt.curve_tibial.setData(arr_t, arr_ti)

    # Ajustar la vista a toda la señal
    if len(arr_t) > 0:
        t_max = arr_t[-1]
        rt.plot_widget.setXRange(0, t_max)
    
def update_plot_window(self, start_time):
    end_time = start_time + 5  # Ventana de 5 segundos

    # Si hay datos filtrados, usalos
    if hasattr(self, "t_vals_filt") and self.t_vals_filt.size > 0:
        t_base = self.t_vals_filt
        braquial_base = self.braquial_vals_filt
        tibial_base = self.tibial_vals_filt
    # Si no, usá los datos raw
    elif hasattr(self, "t_vals_raw") and self.t_vals_raw.size > 0:
        t_base = self.t_vals_raw
        braquial_base = self.braquial_vals_raw
        tibial_base = self.tibial_vals_raw
    else:
        print("❌ No hay datos para graficar")
        return

    idx = np.where((t_base >= start_time) & (t_base <= end_time))[0]

    if idx.size > 1:
        t_window = t_base[idx]
        b_window = braquial_base[idx]
        t2_window = tibial_base[idx]
        self.graph_rt.clear()
        self.graph_rt.plot_dual_signal(t_window, b_window, t2_window)
    else:
        print("⚠️ No hay datos en la ventana de tiempo seleccionada.")


"""def update_plot_window(self, start_time):
        # Usar los datos filtrados para graficar
        if not hasattr(self, "t_vals_raw") or not self.t_vals_raw.size > 0:
            return 
        
        end_time = start_time + 5 # Ventana de 5 segundos
        
        # Encontrar los índices de los datos dentro de la ventana de tiempo
        idx = np.where((self.t_vals_raw >= start_time) & (self.t_vals_raw <= end_time))[0]

        if idx.size > 1:
            t_window = self.t_vals_raw[idx]
            b_window_filt = self.braquial_vals_filt[idx]
            t_window_filt = self.tibial_vals_filt[idx]
            self.graph_rt.plot_dual_signal(t_window, b_window_filt, t_window_filt)
        #else:
            # Limpiar el gráfico si no hay datos en la ventana (o muy pocos)
            #self.graph_rt.clear() 
"""
            

#Mejorar procesamiento en rt

def procesar_y_graficar(self, t_array, braquial_array, tibial_array, altura_cm, max_y = None):
    fs = 200
    self.t_vals_raw = t_array
    self.braquial_vals_raw = braquial_array
    self.tibial_vals_raw = tibial_array

    self.braquial_vals_filt = self.data_filt.preprocess(braquial_array, fs)
    self.tibial_vals_filt = self.data_filt.preprocess(tibial_array, fs)

    # Calcular límites del eje Y
    min_y = min(self.braquial_vals_filt.min(), self.tibial_vals_filt.min())
    if max_y == None:
        max_y = max(self.braquial_vals_filt.max(), self.tibial_vals_filt.max())
    margin = (max_y - min_y) * 0.1
    self.graph_rt.y_min = min_y - margin
    self.graph_rt.y_max = max_y + margin

    # Mostrar primeros 5 segundos (o hasta lo que haya)
    self.update_plot_window(0)

    # Calcular VOP y frecuencia
    datos_dict = [
        {"t": t * 1000, "braquial": b, "tibial": ti}
        for t, b, ti in zip(t_array, braquial_array, tibial_array)
    ]
    
    vop_list, freq_bpm = self.data_filt.calcular_vop(datos_dict, altura_cm, fs, self.modo_medicion,self.edad)

    if vop_list:
        self.subject_vop_result = np.median(vop_list)
        self.subject_fc_result = freq_bpm
        self.vop_box.setText(f"VOP: {self.subject_vop_result:.2f} m/s")
        self.fc_box.setText(f"Frecuencia: {freq_bpm:.0f} bpm")
        
        if self.modo_medicion == "vopbt_cavi":
            sistolica = float(self.sistolica_input.text())
            diastolica = float(self.diastolica_input.text())
            cavi = self.data_filt.calcular_cavi(self.subject_vop_result, sistolica, diastolica)
            self.subject_cavi_result = cavi
            self.cavi_box.setText(f"CAVI: {cavi:.2f}" if cavi is not None else "CAVI: N/A")

        self.report_button.setEnabled(True)
        self.export_image_button.setEnabled(True)
    else:
        print(vop_list)
        self.vop_box.setText("VOP: -- m/s")
        self.fc_box.setText("Frecuencia: -- bpm")
        self.cavi_box.setText("CAVI: --")
        self.report_button.setEnabled(False)
        self.export_image_button.setEnabled(False)
