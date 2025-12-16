import numpy as np

from Conexión import WebSocketThread
from PyQt5.QtCore import QTimer
from MainGrafico import procesar_y_graficar
from datetime import datetime
from pathlib import Path


def iniciar_medicion_tiempo_real(self):
    if self.websocket_thread is None or not self.websocket_thread.isRunning():
        #self.websocket_thread = WebSocketThread("ws://10.254.221.219:81/") # Dirección con datos
        self.websocket_thread = WebSocketThread("ws://10.72.150.219:81/") # Dirección con datos
        #self.websocket_thread = WebSocketThread("ws://192.168.0.233:81/") # Dirección con WIFI de mi casa
        self.websocket_thread.data_received.connect(self.on_data_received_rt)
        self.websocket_thread.connection_status.connect(self.on_connection_status_rt)
        self.websocket_thread.start()

        self.t0_rt = None  # Tiempo base para normalizar

        # ✅ Limpiar gráfico
        if hasattr(self, 'graph_rt'):
            self.graph_rt.clear()

        self.timestamps_rt = []
        self.braquial_vals_rt = []
        self.tibial_vals_rt = []
        
        self.logged_lines = []
        
        self.measuring = True
        if self.modo_medicion == "vopbt" or self.modo_medicion == "voprt":
            pat_info = (f'{{"Nombre":"{self.nombre_completo}",'
                        f'"Edad":{self.edad},'
                        f'"Altura":{self.altura},'
                        f'"Modo":"{self.modo_medicion}",'
                        f'"Observaciones":"{self.observacion}"}}')
        elif self.modo_medicion == "vopcf":
            pat_info = (f'{{"Nombre":"{self.nombre_completo}",'
                        f'"Edad":{self.edad},'
                        f'"Segmento":{self.altura},'
                        f'"Modo":"{self.modo_medicion}",'
                        f'"Observaciones":"{self.observacion}"}}')
        elif self.modo_medicion == "vopbt_cavi":
            pat_info = (f'{{"Nombre":"{self.nombre_completo}",'
                        f'"Edad":{self.edad},'
                        f'"Altura":{self.altura},'
                        f'"Modo":"{self.modo_medicion}",'
                        f'"Presion Sistolica":"{self.sistolica}",'
                        f'"Presion Diastolica":"{self.diastolica}",'
                        f'"Observaciones":"{self.observacion}"}}')

        self.logged_lines.append(pat_info)

        self.iniciar_medicion_button.setText("Cancelar medición")
        self.iniciar_medicion_button.setStyleSheet("background-color: #e00707; color: black; font-weight: bold;")       
    
    else:
        if self.websocket_thread is not None:
            try:
                self.websocket_thread.send_command({"action": "stop_measurement"})
            except Exception as e:
                print(f"Error enviando stop: {e}")
            self.websocket_thread.stop()
            self.websocket_thread = None

        self.iniciar_medicion_button.setStyleSheet("background-color: #ffc107; color: black; font-weight: bold;")
        self.iniciar_medicion_button.setText("Iniciar medición en tiempo real")
        self.measuring = False
    
def on_connection_status_rt(self, status):
    print(f"[Estado WebSocket] {status}")
    if status == "Conectado":
        duracion = 35  # segundos
        comando = {"action": "start_measurement", "duration": duracion}
        self.websocket_thread.send_command(comando)

        # Configurar un temporizador para detener medición
        self.timer_medicion = QTimer()
        self.timer_medicion.timeout.connect(self.finalizar_medicion_rt)
        self.timer_medicion.setSingleShot(True)
        self.timer_medicion.start(duracion * 1000)      

def on_data_received_rt(self, data):
    if "pin32" in data and "pin35" in data and "timestamp" in data:
        timestamp = data["timestamp"]

        # Establecer t0 una vez
        if self.t0_rt is None:
            self.t0_rt = timestamp

        t = timestamp - self.t0_rt  # normalizar a partir de 0

        v_braquial = (data["pin32"] / 4095.0) * 3.3
        v_tibial = (data["pin35"] / 4095.0) * 3.3

        self.timestamps_rt.append(timestamp / 1000)
        self.braquial_vals_rt.append(v_braquial)
        self.tibial_vals_rt.append(v_tibial)

        json_part= (f'{{"t":{t},'f'"braquial":{v_braquial:.6f},'f'"tibial":{v_tibial:.6f}}}')
        log_line = f"Datos recibidos de Arduino: {json_part}"
        self.logged_lines.append(log_line)

        # Usar el nuevo gráfico con PyQtGraph
        self.graph_rt.update_plot(t, v_braquial, v_tibial)

def finalizar_medicion_rt(self):
    if self.websocket_thread:
        self.websocket_thread.send_command({"action": "stop_measurement"})
        self.websocket_thread.stop()
        self.websocket_thread = None

    self.iniciar_medicion_button.setStyleSheet("background-color: #ffc107; color: black; font-weight: bold;")
    self.iniciar_medicion_button.setText("Iniciar medición en tiempo real")
    
    self.measuring = False

    try:
        t_array = np.array(self.timestamps_rt)
        b_array = np.array(self.braquial_vals_rt)
        t_array_ = np.array(self.tibial_vals_rt)
        altura_cm = float(self.altura)  # Usar atributo de altura cargada

        procesar_y_graficar(self, t_array, b_array, t_array_, altura_cm)

    except Exception as e:
        print(f"[ERROR procesamiento final] {e}")
        self.vop_box.setText("VOP: Error")
        self.fc_box.setText("Frecuencia: --")
        self.cavi_box.setText("CAVI: --")
        self.report_button.setEnabled(False)
        self.export_image_button.setEnabled(False)
    
    # Guardar archivo de texto al finalizar
    timestamp_str = datetime.now().strftime("%Y-%m-%d %H%M%S")
    date_str = datetime.now().strftime("%Y-%m-%d")
    full_label_text = self.nombre_completo
    patient_name = full_label_text.replace(" ", "_").replace("-", "_").lower()
    
    main_dir = Path("Mediciones")
    main_dir.mkdir(parents=True, exist_ok=True)
    
    daily_dir = main_dir / date_str
    daily_dir.mkdir(parents=True, exist_ok=True)
    
    filename = f"Patient_{patient_name}_Fecha_{timestamp_str}.txt"
    full_file_path = daily_dir / filename
    
    try:
        with open(full_file_path, 'w') as f:
            for line in self.logged_lines:
                f.write(line + '\n')
        print(f"Archivo guardado: {full_file_path}")
    except Exception as e:
        print(f"Error al guardar archivo: {e}")
