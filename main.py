import sys
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QFormLayout, QComboBox, QGroupBox, QCheckBox, QFileDialog, QMessageBox)

import pyqtgraph as pg
from PyQt5.QtCore import Qt


class CMUT_BVD_Simulator(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Explorador Interactivo BVD - Transductores CMUT")
        self.resize(1200, 980)
        self.setMinimumHeight(900)

        # ==========================================
        # 1. CONFIGURACIÓN DE LA INTERFAZ (UI)
        # ==========================================
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QHBoxLayout(main_widget)

        # --- Panel Izquierdo: Controles ---
        control_panel = QWidget()
        control_layout = QVBoxLayout(control_panel)
        # Aumentamos el ancho del panel de controles para que los campos tengan más espacio
        control_panel.setFixedWidth(480)

        # Grupo de Parámetros BVD
        group_params = QGroupBox("Parámetros del Circuito")
        form_layout = QFormLayout(group_params)
        # Permitir que los campos crezcan horizontalmente para ocupar espacio disponible
        try:
            form_layout.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        except Exception:
            # compatibilidad: si ExpandingFieldsGrow no existe, ignorar
            pass

        # Límites numéricos para los parámetros (usados por los handlers)
        # Ajustados según los datos proporcionados por el usuario
        # Lm ~ 1.399e+01 H
        self.Lm_bounds = (1e-3, 1e3)
        # Cm ~ 9.66643e-17 F (sub-femto); mantenemos rango amplio en la cola baja
        self.Cm_bounds = (1e-20, 1e-12)
        # Rm ~ 3.832442e6 ohm
        self.Rm_bounds = (1e3, 1e9)
        # C0 ~ 0.0477 pF = 4.77e-14 F
        self.C0_bounds = (1e-16, 1e-10)
        # R0 ~ 1e9 ohm
        self.R0_bounds = (1e6, 1e12)
        # Rs ~ 1 ohm
        self.Rs_bounds = (1e-3, 1e6)

        # pyqtgraph SpinBoxes permiten notación científica (ej. 1e-15 se ve como 1 fF)
        # Valores iniciales adaptados a los datos provistos
        self.sp_Lm = pg.SpinBox(value=13.99, bounds=list(self.Lm_bounds), suffix='H', siPrefix=True, dec=True, step=0.001)
        self.sp_Cm = pg.SpinBox(value=9.66643e-17, bounds=list(self.Cm_bounds), suffix='F', siPrefix=True, dec=True, step=1e-18)
        self.sp_Rm = pg.SpinBox(value=3832442.37, bounds=list(self.Rm_bounds), suffix='Ω', siPrefix=True, dec=True, step=0.1)
        # Dar más ancho mínimo a los spinboxes para evitar cajas demasiado cortas
        for sb in (self.sp_Lm, self.sp_Cm, self.sp_Rm):
            try:
                sb.setMinimumWidth(220)
            except Exception:
                pass

        # C0 provisto en pF -> 0.0477 pF = 4.77e-14 F
        self.sp_C0 = pg.SpinBox(value=4.77e-14, bounds=list(self.C0_bounds), suffix='F', siPrefix=True, dec=True, step=1e-15)
        self.sp_R0 = pg.SpinBox(value=1e9, bounds=list(self.R0_bounds), suffix='Ω', siPrefix=True, dec=True, step=1e5)

        self.sp_Rs = pg.SpinBox(value=1.0, bounds=list(self.Rs_bounds), suffix='Ω', siPrefix=True, dec=True, step=0.01)
        for sb in (self.sp_C0, self.sp_R0, self.sp_Rs):
            try:
                sb.setMinimumWidth(220)
            except Exception:
                pass

        form_layout.addRow("Inductancia Mov. (Lm):", self.sp_Lm)
        form_layout.addRow("Capacitancia Mov. (Cm):", self.sp_Cm)
        form_layout.addRow("Resistencia Mov. (Rm):", self.sp_Rm)
        form_layout.addRow("Capacitancia Est. (C0):", self.sp_C0)
        form_layout.addRow("Resist. Fuga (R0):", self.sp_R0)
        form_layout.addRow("Resist. Serie (Rs):", self.sp_Rs)

        # --- Opciones de bloqueo de frecuencia resonante ---
        # Checkbox para fijar f0 y spinbox para valor objetivo en MHz
        from PyQt5.QtWidgets import QCheckBox, QLabel, QSlider
        self.check_fix_f0 = QCheckBox("Fijar frecuencia resonante (f0)")
        # f0 inicial calculado a partir de Lm y Cm provistos
        try:
            f0_init = 1.0 / (2 * np.pi * np.sqrt(13.99 * 9.66643e-17)) / 1e6
        except Exception:
            f0_init = 1.0
        self.spin_f0 = pg.SpinBox(value=float(f0_init), bounds=[1e-3, 1e6], suffix='MHz', siPrefix=True, dec=True, step=0.001)
        # Mayor resolución para sliders (más control fino)
        self.slider_resolution = 20000
        # Sliders (barras) para Lm y Cm con mapeo logarítmico
        self.lbl_slider_Lm = QLabel("Lm")
        self.sld_Lm = QSlider(Qt.Horizontal)
        self.sld_Lm.setRange(0, self.slider_resolution)
        self.sld_Lm.setSingleStep(1)
        self.sld_Lm.setPageStep(20)
        self.sld_Lm.setMinimumWidth(150)
        self.lbl_slider_Cm = QLabel("Cm")
        self.sld_Cm = QSlider(Qt.Horizontal)
        self.sld_Cm.setRange(0, self.slider_resolution)
        self.sld_Cm.setSingleStep(1)
        self.sld_Cm.setPageStep(20)
        self.sld_Cm.setMinimumWidth(150)
        # Slider para Rm
        self.lbl_slider_Rm = QLabel("Rm")
        self.sld_Rm = QSlider(Qt.Horizontal)
        self.sld_Rm.setRange(0, self.slider_resolution)
        self.sld_Rm.setSingleStep(1)
        self.sld_Rm.setPageStep(20)
        self.sld_Rm.setMinimumWidth(150)
        # Sliders para C0, R0, Rs (restantes)
        self.lbl_slider_C0 = QLabel("C0")
        self.sld_C0 = QSlider(Qt.Horizontal)
        self.sld_C0.setRange(0, self.slider_resolution)
        self.sld_C0.setSingleStep(1)
        self.sld_C0.setPageStep(20)
        self.sld_C0.setMinimumWidth(150)
        self.lbl_slider_R0 = QLabel("R0")
        self.sld_R0 = QSlider(Qt.Horizontal)
        self.sld_R0.setRange(0, self.slider_resolution)
        self.sld_R0.setSingleStep(1)
        self.sld_R0.setPageStep(20)
        self.sld_R0.setMinimumWidth(150)
        self.lbl_slider_Rs = QLabel("Rs")
        self.sld_Rs = QSlider(Qt.Horizontal)
        self.sld_Rs.setRange(0, self.slider_resolution)
        self.sld_Rs.setSingleStep(1)
        self.sld_Rs.setPageStep(20)
        self.sld_Rs.setMinimumWidth(150)

        form_layout.addRow(self.check_fix_f0, self.spin_f0)
        form_layout.addRow(self.lbl_slider_Lm, self.sld_Lm)
        form_layout.addRow(self.lbl_slider_Cm, self.sld_Cm)
        form_layout.addRow(self.lbl_slider_Rm, self.sld_Rm)
        form_layout.addRow(self.lbl_slider_C0, self.sld_C0)
        form_layout.addRow(self.lbl_slider_R0, self.sld_R0)
        form_layout.addRow(self.lbl_slider_Rs, self.sld_Rs)
        control_layout.addWidget(group_params)

        # Grupo de Visualización
        group_view = QGroupBox("Opciones de Gráfica")
        view_layout = QVBoxLayout(group_view)

        self.combo_plot = QComboBox()
        self.combo_plot.addItems([
            "Módulo de Impedancia |Z|",
            "Módulo de Admitancia |Y|",
            "Parte Real de Z (Resistencia)",
            "Parte Imag de Z (Reactancia)",
            "Parte Real de Y (Conductancia)",
            "Parte Imag de Y (Susceptancia)",
            "S11 (dB)"
        ])

        # Leyenda de líneas en la gráfica
        from PyQt5.QtWidgets import QLabel, QTextEdit, QPushButton, QMessageBox
        lbl_legend = QLabel("<b>Leyenda de líneas:</b><br>"
                           "<span style='color:red'>━ Roja</span>: Frecuencia de resonancia (f_r)<br>"
                           "<span style='color:green'>━ Verde</span>: Frecuencia anti-resonancia (f_a)")
        lbl_legend.setWordWrap(True)
        # Texto tipo caja para mostrar información del mínimo / máximo de |Z| y distancias
        self.txt_minmax_info = QTextEdit()
        self.txt_minmax_info.setReadOnly(True)
        self.txt_minmax_info.setMinimumHeight(115)
        self.txt_minmax_info.setStyleSheet(
            "QTextEdit {"
            "background: #f8f8f8;"
            "border: 1px solid #bdbdbd;"
            "border-radius: 4px;"
            "padding: 6px;"
            "}"
        )
        self.btn_reajustar = QPushButton("Reajustar")
        # Botón para cargar datos experimentales desde un archivo .txt
        self.btn_load_data = QPushButton("Cargar datos")
        # Checkbox para mostrar/ocultar los datos experimentales cargados
        self.chk_show_exp = QCheckBox("Mostrar datos experimentales")
        self.chk_show_exp.setChecked(True)
        # Impedancia de referencia para S11
        self.lbl_z0 = QLabel("Z0 para S11 (Ω):")
        self.sp_Z0 = pg.SpinBox(value=50.0, bounds=[1.0, 1e6], suffix='Ω', siPrefix=True, dec=True, step=1.0)
        try:
            self.sp_Z0.setMinimumWidth(220)
        except Exception:
            pass

        view_layout.addWidget(self.combo_plot)
        view_layout.addWidget(lbl_legend)
        view_layout.addWidget(self.txt_minmax_info)
        view_layout.addWidget(self.btn_reajustar)
        view_layout.addWidget(self.btn_load_data)
        view_layout.addWidget(self.chk_show_exp)
        view_layout.addWidget(self.lbl_z0)
        view_layout.addWidget(self.sp_Z0)

        self.check_use_custom_range = QCheckBox("Usar rango personalizado (MHz)")
        # Por defecto activamos el rango personalizado
        self.check_use_custom_range.setChecked(True)
        # estimación inicial de f_r en MHz para fijar valores por defecto
        try:
            f_r_est = 1.0 / (2 * np.pi * np.sqrt(self.sp_Lm.value() * self.sp_Cm.value())) / 1e6
        except Exception:
            f_r_est = 1.0
        self.spin_fmin = pg.SpinBox(value=max(0.0, f_r_est * 0.5), bounds=[1e-6, 1e6], suffix='MHz', dec=True, step=0.001)
        self.spin_fmax = pg.SpinBox(value=f_r_est * 1.5, bounds=[1e-6, 1e6], suffix='MHz', dec=True, step=0.001)

        # Añadir a la UI
        view_layout.addWidget(self.check_use_custom_range)
        view_layout.addWidget(self.spin_fmin)
        view_layout.addWidget(self.spin_fmax)

        control_layout.addWidget(group_view)
        control_layout.addStretch()

        # --- Panel Derecho: Gráfica (PyQtGraph) ---
        # Configuramos el fondo blanco y líneas más científicas
        pg.setConfigOption('background', 'w')
        pg.setConfigOption('foreground', 'k')

        self.plot_widget = pg.PlotWidget()
        self.plot_widget.showGrid(x=True, y=True, alpha=0.5)
        self.curve = self.plot_widget.plot(pen=pg.mkPen('b', width=2.5))

        # Líneas verticales para f_r y f_a analíticas
        # Mejoradas: línea más gruesa y visible
        self.line_fr = pg.InfiniteLine(angle=90, movable=False, pen=pg.mkPen('r', width=2.5, style=Qt.DashLine))
        self.line_fa = pg.InfiniteLine(angle=90, movable=False, pen=pg.mkPen('g', width=2.5, style=Qt.DashLine))
        self.plot_widget.addItem(self.line_fr)
        self.plot_widget.addItem(self.line_fa)
        # Markers para mínimo y máximo de |Z|
        self.min_marker = pg.ScatterPlotItem(size=10, brush=pg.mkBrush('m'))
        self.max_marker = pg.ScatterPlotItem(size=10, brush=pg.mkBrush('c'))
        self.plot_widget.addItem(self.min_marker)
        self.plot_widget.addItem(self.max_marker)

        # Curva de datos experimentales (inicialmente vacía)
        self.exp_curve = None
        self.loaded_data_info = []

        layout.addWidget(control_panel)
        layout.addWidget(self.plot_widget, stretch=1)

        # ==========================================
        # 2. CONEXIÓN DE SEÑALES
        # ==========================================
        # Flags para evitar recursión en sincronización
        self._syncing = False

        # Señales finas: cuando Lm/Cm cambian, pueden actualizarse mutuamente si f0 está fijada
        self.sp_Lm.sigValueChanged.connect(self.on_Lm_changed)
        self.sp_Cm.sigValueChanged.connect(self.on_Cm_changed)
        self.spin_f0.sigValueChanged.connect(self.on_f0_changed)
        self.check_fix_f0.stateChanged.connect(self.on_fix_f0_toggled)

        # Sliders sincronizados con spinboxes
        self.sld_Lm.valueChanged.connect(self.on_slider_Lm_changed)
        self.sld_Cm.valueChanged.connect(self.on_slider_Cm_changed)
        self.sld_Rm.valueChanged.connect(self.on_slider_Rm_changed)
        self.sld_C0.valueChanged.connect(self.on_slider_C0_changed)
        self.sld_R0.valueChanged.connect(self.on_slider_R0_changed)
        self.sld_Rs.valueChanged.connect(self.on_slider_Rs_changed)

        # Resto de parámetros sólo actualizan la gráfica
        # Conectar también el spin de Rm a su handler para sincronizar slider
        self.sp_Rm.sigValueChanged.connect(self.on_Rm_changed)
        self.sp_C0.sigValueChanged.connect(self.on_C0_changed)
        self.sp_R0.sigValueChanged.connect(self.on_R0_changed)
        self.sp_Rs.sigValueChanged.connect(self.on_Rs_changed)
        for sp in [self.sp_Rm, self.sp_C0, self.sp_R0, self.sp_Rs]:
            sp.sigValueChanged.connect(self.update_plot)

        self.combo_plot.currentIndexChanged.connect(self.on_combo_changed)
        self.check_use_custom_range.stateChanged.connect(self.update_plot)
        self.spin_fmin.sigValueChanged.connect(self.update_plot)
        self.spin_fmax.sigValueChanged.connect(self.update_plot)
        self.btn_reajustar.clicked.connect(self.reajustar_vista)
        self.btn_load_data.clicked.connect(self.load_experimental_data)
        self.chk_show_exp.stateChanged.connect(self.toggle_exp_visible)
        self.sp_Z0.sigValueChanged.connect(self.update_plot)

        # Ejecutar primera actualización
        # Inicializar posiciones de sliders según valores actuales y bounds configurados
        self.sld_Lm.setValue(self._value_to_slider(self.sp_Lm.value(), self.Lm_bounds[0], self.Lm_bounds[1]))
        self.sld_Cm.setValue(self._value_to_slider(self.sp_Cm.value(), self.Cm_bounds[0], self.Cm_bounds[1]))
        self.sld_Rm.setValue(self._value_to_slider(self.sp_Rm.value(), self.Rm_bounds[0], self.Rm_bounds[1]))
        self.sld_C0.setValue(self._value_to_slider(self.sp_C0.value(), self.C0_bounds[0], self.C0_bounds[1]))
        self.sld_R0.setValue(self._value_to_slider(self.sp_R0.value(), self.R0_bounds[0], self.R0_bounds[1]))
        self.sld_Rs.setValue(self._value_to_slider(self.sp_Rs.value(), self.Rs_bounds[0], self.Rs_bounds[1]))
        self.update_plot()

    # ==========================================
    # 3. MOTOR FÍSICO Y ACTUALIZACIÓN
    # ==========================================
    def update_plot(self):
        # 1. Leer parámetros
        Lm = self.sp_Lm.value()
        Cm = self.sp_Cm.value()
        Rm = self.sp_Rm.value()
        C0 = self.sp_C0.value()
        R0 = self.sp_R0.value()
        Rs = self.sp_Rs.value()
        Z0 = float(self.sp_Z0.value())

        # Si f0 no está fijada, mantener visible su valor calculado a partir de Lm y Cm
        if not self.check_fix_f0.isChecked():
            self._sync_f0_display(force=True)

        # 2. Calcular Frecuencias Clave para centrar la vista dinámicamente
        f_r_ideal = self.fs()
        f_a_ideal = f_r_ideal * np.sqrt(1 + Cm / C0)

        # Posicionar las líneas verticales analíticas (en MHz)
        self.line_fr.setPos(f_r_ideal / 1e6)
        self.line_fa.setPos(f_a_ideal / 1e6)

        # Crear vector de frecuencias con mayor resolución (50000 puntos para captar detalles finos)
        # Si el usuario activa un rango personalizado, usarlo
        if hasattr(self, 'check_use_custom_range') and self.check_use_custom_range.isChecked():
            fmin_hz = float(self.spin_fmin.value()) * 1e6
            fmax_hz = float(self.spin_fmax.value()) * 1e6
            # proteger contra invertir los límites
            if fmax_hz <= fmin_hz:
                fmax_hz = fmin_hz + 1.0
            # asegurar que fmin nunca sea negativo
            fmin_hz = max(fmin_hz, 1.0)
            f = np.linspace(fmin_hz, fmax_hz, 50000)
        else:
            # usar factor de span configurado por el usuario
            span = (f_a_ideal - f_r_ideal) * 3.0
            # asegurar que el rango siempre sea válido (positivo y con búfer mínimo)
            fmin_candidate = max(f_r_ideal - span, 1.0)  # nunca menor a 1 Hz
            fmax_candidate = f_a_ideal + span
            # asegurar que fmax sea al menos un poco mayor que fmin
            if fmax_candidate <= fmin_candidate:
                fmax_candidate = fmin_candidate + 1.0
            f = np.linspace(fmin_candidate, fmax_candidate, 50000)

        w = 2 * np.pi * f

        # 3. Calcular el Circuito BVD Completo
        # Rama Mecánica
        Xm = w * Lm - (1.0 / (w * Cm))
        Y_m = 1.0 / (Rm + 1j * Xm)

        # Rama Estática
        Y_0 = (1.0 / R0) + 1j * (w * C0)

        # Impedancia/Admitancia Total con Rs
        Z_tank = 1.0 / (Y_m + Y_0)
        Z_total = Rs + Z_tank
        Y_total = 1.0 / Z_total

        # 4. Seleccionar qué variable visualizar
        view_idx = self.combo_plot.currentIndex()
        if view_idx == 0:
            y_data = np.abs(Z_total)
            ylabel = "Módulo |Z| (Ω)"
        elif view_idx == 1:
            y_data = np.abs(Y_total)
            ylabel = "Módulo |Y| (S)"
        elif view_idx == 2:
            y_data = np.real(Z_total)
            ylabel = "Re(Z) - Resistencia (Ω)"
        elif view_idx == 3:
            y_data = np.imag(Z_total)
            ylabel = "Im(Z) - Reactancia (Ω)"
        elif view_idx == 4:
            y_data = np.real(Y_total)
            ylabel = "Re(Y) - Conductancia (S)"
        elif view_idx == 5:
            y_data = np.imag(Y_total)
            ylabel = "Im(Y) - Susceptancia (S)"
        elif view_idx == 6:
            S11 = self.S11(w, Z0=Z0)
            y_data = 20.0 * np.log10(np.maximum(np.abs(S11), 1e-300))
            ylabel = f"|S11| (dB, Z0={Z0:.1f} Ω)"
        else:
            y_data = np.abs(Z_total)
            ylabel = "Módulo |Z| (Ω)"

        # 5. Dibujar en PyQtGraph
        self.plot_widget.setLogMode(x=False, y=False)
        self.plot_widget.setLabel('bottom', 'Frecuencia', units='MHz')
        self.plot_widget.setLabel('left', ylabel)

        # Actualizar datos de la curva (X en MHz)
        self.curve.setData(f / 1e6, y_data)
        # Si hay datos experimentales cargados, actualizarlos también (f en MHz)
        if getattr(self, 'exp_curve', None) is not None and hasattr(self, 'exp_freq_mhz') and hasattr(self, 'exp_y'):
            try:
                self.exp_curve.setData(self.exp_freq_mhz, self.exp_y)
            except Exception:
                pass
        # Si el cambio actual fue provocado por cambiar la magnitud en el combo,
        # hacemos un autoajuste del eje Y para que la nueva magnitud se vea.
        try:
            if getattr(self, '_combo_triggered', False):
                y_arr = np.asarray(y_data)
                finite_mask = np.isfinite(y_arr)
                if finite_mask.any():
                    y_min = float(np.min(y_arr[finite_mask]))
                    y_max = float(np.max(y_arr[finite_mask]))
                    if np.isclose(y_min, y_max):
                        if abs(y_max) < 1e-18:
                            y_min = 0.0
                            y_max = 1e-18
                        else:
                            pad = abs(y_min) * 0.1 + 1e-18
                            y_min -= pad
                            y_max += pad
                    else:
                        pad = 0.08 * (y_max - y_min)
                        y_min -= pad
                        y_max += pad
                    self.plot_widget.setYRange(y_min, y_max, padding=0)
        except Exception:
            pass
        finally:
            self._combo_triggered = False

        # Título dinámico
        self.plot_widget.setTitle(f"Resonancia Analítica: {f_r_ideal / 1e6:.4f} MHz")

        # ===== Buscar mínimo |Z| por debajo de f_r y máximo |Z| por encima de f_a =====
        try:
            absZ = np.abs(Z_total)
            # índices por debajo (<=) de f_r_ideal
            idx_below = np.where(f <= f_r_ideal)[0]
            if idx_below.size > 0:
                rel_idx_min = np.argmin(absZ[idx_below])
                idx_min = idx_below[rel_idx_min]
                f_min_pos = f[idx_min]
                min_val = absZ[idx_min]
                dist_min_hz = f_r_ideal - f_min_pos
            else:
                f_min_pos = None
                min_val = None
                dist_min_hz = None

            # índices por encima (>=) de f_a_ideal
            idx_above = np.where(f >= f_a_ideal)[0]
            if idx_above.size > 0:
                rel_idx_max = np.argmax(absZ[idx_above])
                idx_max = idx_above[rel_idx_max]
                f_max_pos = f[idx_max]
                max_val = absZ[idx_max]
                dist_max_hz = f_max_pos - f_a_ideal
            else:
                f_max_pos = None
                max_val = None
                dist_max_hz = None

            # Actualizar marcadores en la gráfica (en MHz) SOLO si estamos
            # mostrando el módulo de la impedancia (view_idx == 0).
            if view_idx == 0:
                if f_min_pos is not None and min_val is not None:
                    self.min_marker.setData([f_min_pos / 1e6], [min_val])
                else:
                    self.min_marker.clear()
                if f_max_pos is not None and max_val is not None:
                    self.max_marker.setData([f_max_pos / 1e6], [max_val])
                else:
                    self.max_marker.clear()
            else:
                # Si no estamos en la vista de |Z|, borrar los marcadores
                self.min_marker.clear()
                self.max_marker.clear()

            # Formateo legible de frecuencias
            def fmt_freq(hz):
                if hz is None:
                    return 'N/A'
                if hz >= 1e6:
                    return f"{hz/1e6:.6f} MHz"
                if hz >= 1e3:
                    return f"{hz/1e3:.3f} kHz"
                return f"{hz:.3f} Hz"

            info_lines = []
            info_lines.append(f"<b>f_s:</b> {fmt_freq(f_r_ideal)}")
            info_lines.append(f"<b>Qm:</b> {self.Qm():.4f}")
            if getattr(self, 'loaded_data_info', None):
                info_lines.extend(self.loaded_data_info)

            if f_min_pos is not None:
                info_lines.append(f"<b>Mínimo |Z| (≤ f_r):</b> {fmt_freq(f_min_pos)} | Valor: {min_val:.3e} Ω")
                info_lines.append(f"Distancia f_r - f_min: {fmt_freq(dist_min_hz)}")
            else:
                info_lines.append("<b>Mínimo |Z| (≤ f_r):</b> N/A")
                info_lines.append("Distancia f_r - f_min: N/A")

            if f_max_pos is not None:
                info_lines.append(f"<b>Máximo |Z| (≥ f_a):</b> {fmt_freq(f_max_pos)} | Valor: {max_val:.3e} Ω")
                info_lines.append(f"Distancia f_max - f_a: {fmt_freq(dist_max_hz)}")
            else:
                info_lines.append("<b>Máximo |Z| (≥ f_a):</b> N/A")
                info_lines.append("Distancia f_max - f_a: N/A")

            if hasattr(self, 'txt_minmax_info'):
                self.txt_minmax_info.setHtml('<br>'.join(info_lines))
        except Exception:
            if hasattr(self, 'txt_minmax_info'):
                self.txt_minmax_info.setPlainText('No se pudo calcular mínimo/máximo.')

    def reajustar_vista(self):
        """Reajusta manualmente los ejes de la gráfica cuando el usuario lo pide."""
        try:
            self.plot_widget.autoRange()
        except Exception:
            try:
                self.plot_widget.enableAutoRange(x=True, y=True)
                self.plot_widget.autoRange()
            except Exception:
                pass

    def on_combo_changed(self, idx):
        """Handler cuando el usuario cambia la magnitud a plotear: activar
        el flag para que update_plot realice un autoajuste de Y una sola vez."""
        try:
            self._combo_triggered = True
        except Exception:
            self._combo_triggered = True
        self.update_plot()

    def _calc_f0_mhz(self) -> float:
        """Calcula la frecuencia resonante a partir de Lm y Cm."""
        Lm = float(self.sp_Lm.value())
        Cm = float(self.sp_Cm.value())
        return 1.0 / (2.0 * np.pi * np.sqrt(Lm * Cm)) / 1e6

    def _sync_f0_display(self, force: bool = False):
        """Actualiza la caja de f0 con el valor calculado.
        Si `force` es False, respeta el modo de fijación.
        """
        if self.check_fix_f0.isChecked() and not force:
            return
        if self._syncing and not force:
            return
        try:
            self._syncing = True
            self.spin_f0.blockSignals(True)
            self.spin_f0.setValue(self._calc_f0_mhz())
        finally:
            self.spin_f0.blockSignals(False)
            self._syncing = False

    def on_fix_f0_toggled(self, state):
        """Cuando el usuario fija/desfija f0, re-sincroniza el valor mostrado."""
        self._sync_f0_display(force=True)
        self.update_plot()

    def load_experimental_data(self):
        """Abrir un archivo .txt con dos columnas (frecuencia, magnitud) y plotearlo.
        Detecta cabeceras iniciadas con '%' (COMSOL export) y si la columna de frecuencia está en MHz.
        """
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar archivo de datos experimentales", "", "Text Files (*.txt);;All Files (*)")
        if not path:
            return

        # Leer las primeras líneas para detectar cabecera y unidades
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = [ln.rstrip('\n') for ln in f.readlines()]
        except Exception as e:
            QMessageBox.warning(self, "Error al leer archivo", f"No se pudo abrir el archivo:\n{e}")
            return

        # Buscar líneas de comentario que empiecen con '%' o '#' (COMSOL usa '%')
        header_lines = [ln for ln in lines if ln.strip().startswith('%') or ln.strip().startswith('#')]
        unit_mhz = None
        for hl in header_lines:
            low = hl.lower()
            if 'freq' in low and 'mhz' in low:
                unit_mhz = True
                break
            if 'freq' in low and 'hz' in low and 'mhz' not in low:
                unit_mhz = False
                break

        # Cargar datos ignorando líneas que empiecen por '%'
        try:
            data = np.loadtxt(path, comments='%')
        except Exception as e:
            # último recurso: intentar con '#' como comentario
            try:
                data = np.loadtxt(path, comments='#')
            except Exception as e2:
                QMessageBox.warning(self, "Error al leer archivo", f"No se pudo leer el archivo:\n{e}\n{e2}")
                return

        # Acomodar formatos 1D (pares) o 2D (columnas)
        if data.ndim == 1:
            if data.size == 2:
                data = data.reshape(1, 2)
            elif data.size % 2 == 0:
                data = data.reshape(-1, 2)
            else:
                QMessageBox.warning(self, "Formato inválido", "El archivo debe tener dos columnas (frecuencia, magnitud) o pares consecutivos.")
                return

        if data.shape[1] < 2:
            QMessageBox.warning(self, "Formato inválido", "Se esperaban al menos dos columnas: frecuencia y magnitud.")
            return

        freq = np.asarray(data[:, 0], dtype=float)
        y = np.asarray(data[:, 1], dtype=float)

        # Si la unidad se detectó en la cabecera, respetarla; si no, usar heurística
        if unit_mhz is None:
            median_f = np.median(np.abs(freq))
            if median_f > 1e4:
                freq_mhz = freq / 1e6
                unit_mhz = False
            else:
                freq_mhz = freq
                unit_mhz = True
        else:
            if unit_mhz:
                freq_mhz = freq
            else:
                freq_mhz = freq / 1e6

        self.exp_freq_mhz = freq_mhz
        self.exp_y = y
        self.exp_filename = path.split('\\')[-1]
        self.exp_unit_mhz = bool(unit_mhz)
        self.loaded_data_info = [f"<b>Datos cargados:</b> {self.exp_filename} (freq en {'MHz' if self.exp_unit_mhz else 'Hz'})"]

        # Si ya hay una curva experimental, removerla
        if getattr(self, 'exp_curve', None) is not None:
            try:
                self.plot_widget.removeItem(self.exp_curve)
            except Exception:
                pass

        # Dibujar: marcador negro con línea fina
        try:
            self.exp_curve = self.plot_widget.plot(self.exp_freq_mhz, self.exp_y,
                                                   pen=pg.mkPen('k', width=1),
                                                   symbol='o', symbolBrush=pg.mkBrush('k'), symbolSize=6)
            # Ajustar visibilidad según checkbox
            try:
                visible = bool(self.chk_show_exp.isChecked())
            except Exception:
                visible = True
            self.exp_curve.setVisible(visible)
        except Exception as e:
            QMessageBox.warning(self, "Error al plotear", f"No se pudo plotear los datos experimentales:\n{e}")
            self.exp_curve = None
            return

        # Refrescar la caja de resultados para integrar el aviso de carga
        self.update_plot()

    def toggle_exp_visible(self, state):
        """Mostrar/ocultar la curva experimental si existe."""
        try:
            if getattr(self, 'exp_curve', None) is not None:
                vis = bool(state)
                # PlotDataItem y ScatterPlotItem soportan setVisible
                try:
                    self.exp_curve.setVisible(vis)
                except Exception:
                    # fallback: remover/añadir
                    if not vis:
                        try:
                            self.plot_widget.removeItem(self.exp_curve)
                        except Exception:
                            pass
                    else:
                        try:
                            self.exp_curve = self.plot_widget.plot(self.exp_freq_mhz, self.exp_y,
                                                                   pen=pg.mkPen('k', width=1),
                                                                   symbol='o', symbolBrush=pg.mkBrush('k'), symbolSize=6)
                        except Exception:
                            pass
        except Exception:
            pass

    # =====================
    # Handlers y utilidades
    # =====================
    def fs(self) -> float:
        """Frecuencia de resonancia serie del ramo motional."""
        return 1.0 / (2.0 * np.pi * np.sqrt(self.sp_Lm.value() * self.sp_Cm.value()))

    def Z_total(self, w: np.ndarray) -> np.ndarray:
        """Impedancia total del modelo BVD."""
        Lm = self.sp_Lm.value()
        Cm = self.sp_Cm.value()
        Rm = self.sp_Rm.value()
        C0 = self.sp_C0.value()
        R0 = self.sp_R0.value()
        Rs = self.sp_Rs.value()

        Xm = w * Lm - (1.0 / (w * Cm))
        Y_m = 1.0 / (Rm + 1j * Xm)
        Y_0 = (1.0 / R0) + 1j * (w * C0)
        return Rs + (1.0 / (Y_m + Y_0))

    def S11(self, w: np.ndarray, Z0: float = 50.0) -> np.ndarray:
        Z = self.Z_total(w)
        return (Z - Z0) / (Z + Z0)

    def Qm(self) -> float:
        """Motional Q (series)."""
        ws = 2.0 * np.pi * self.fs()
        return (ws * self.sp_Lm.value()) / self.sp_Rm.value()

    def _slider_to_log(self, pos, vmin, vmax):
        # pos in [0, slider_resolution]
        res = max(1, int(getattr(self, 'slider_resolution', 1000)))
        if pos < 0:
            pos = 0
        if pos > res:
            pos = res
        logmin = np.log10(vmin)
        logmax = np.log10(vmax)
        return 10 ** (logmin + (pos / float(res)) * (logmax - logmin))

    def _value_to_slider(self, val, vmin, vmax):
        res = max(1, int(getattr(self, 'slider_resolution', 1000)))
        logmin = np.log10(vmin)
        logmax = np.log10(vmax)
        # protect against out-of-bounds values
        v = max(min(val, vmax), vmin)
        pos = int(round((np.log10(v) - logmin) / (logmax - logmin) * float(res)))
        return max(0, min(res, pos))

    def on_slider_Lm_changed(self, pos):
        if self._syncing:
            return
        self._syncing = True
        vmin, vmax = self.Lm_bounds
        Lm = self._slider_to_log(pos, vmin, vmax)
        # actualizar spinbox sin reentrar en actualización larga
        self.sp_Lm.setValue(Lm)
        # Si f0 está fijada, actualizar Cm para mantener f0
        if self.check_fix_f0.isChecked():
            f0 = self.spin_f0.value() * 1e6
            Cm_new = 1.0 / ((2 * np.pi * f0) ** 2 * Lm)
            # clamp
            cm_min, cm_max = self.Cm_bounds
            Cm_new = max(min(Cm_new, cm_max), cm_min)
            self.sp_Cm.setValue(Cm_new)
            # sincronizar slider de Cm
            self.sld_Cm.setValue(self._value_to_slider(Cm_new, cm_min, cm_max))
        # sincronizar slider con valor exacto
        self.sld_Lm.setValue(self._value_to_slider(Lm, vmin, vmax))
        self._syncing = False
        self.update_plot()

    def on_slider_Cm_changed(self, pos):
        if self._syncing:
            return
        self._syncing = True
        vmin, vmax = self.Cm_bounds
        Cm = self._slider_to_log(pos, vmin, vmax)
        self.sp_Cm.setValue(Cm)
        if self.check_fix_f0.isChecked():
            f0 = self.spin_f0.value() * 1e6
            Lm_new = 1.0 / ((2 * np.pi * f0) ** 2 * Cm)
            lm_min, lm_max = self.Lm_bounds
            Lm_new = max(min(Lm_new, lm_max), lm_min)
            self.sp_Lm.setValue(Lm_new)
            self.sld_Lm.setValue(self._value_to_slider(Lm_new, lm_min, lm_max))
        self.sld_Cm.setValue(self._value_to_slider(Cm, vmin, vmax))
        self._syncing = False
        self.update_plot()

    def on_slider_Rm_changed(self, pos):
        if self._syncing:
            return
        self._syncing = True
        vmin, vmax = self.Rm_bounds
        Rm = self._slider_to_log(pos, vmin, vmax)
        self.sp_Rm.setValue(Rm)
        # sincronizar slider con valor exacto
        self.sld_Rm.setValue(self._value_to_slider(Rm, vmin, vmax))
        self._syncing = False
        self.update_plot()

    def on_Rm_changed(self, val=None):
        if self._syncing:
            # ensure slider follows
            Rm = float(self.sp_Rm.value())
            self.sld_Rm.setValue(self._value_to_slider(Rm, self.Rm_bounds[0], self.Rm_bounds[1]))
            return
        self._syncing = True
        Rm = float(self.sp_Rm.value())
        self.sld_Rm.setValue(self._value_to_slider(Rm, self.Rm_bounds[0], self.Rm_bounds[1]))
        self._syncing = False
        self.update_plot()

    def on_slider_C0_changed(self, pos):
        if self._syncing:
            return
        self._syncing = True
        vmin, vmax = self.C0_bounds
        C0 = self._slider_to_log(pos, vmin, vmax)
        self.sp_C0.setValue(C0)
        self.sld_C0.setValue(self._value_to_slider(C0, vmin, vmax))
        self._syncing = False
        self.update_plot()

    def on_C0_changed(self, val=None):
        if self._syncing:
            C0 = float(self.sp_C0.value())
            self.sld_C0.setValue(self._value_to_slider(C0, self.C0_bounds[0], self.C0_bounds[1]))
            return
        self._syncing = True
        C0 = float(self.sp_C0.value())
        self.sld_C0.setValue(self._value_to_slider(C0, self.C0_bounds[0], self.C0_bounds[1]))
        self._syncing = False
        self.update_plot()

    def on_slider_R0_changed(self, pos):
        if self._syncing:
            return
        self._syncing = True
        vmin, vmax = self.R0_bounds
        R0 = self._slider_to_log(pos, vmin, vmax)
        self.sp_R0.setValue(R0)
        self.sld_R0.setValue(self._value_to_slider(R0, vmin, vmax))
        self._syncing = False
        self.update_plot()

    def on_R0_changed(self, val=None):
        if self._syncing:
            R0 = float(self.sp_R0.value())
            self.sld_R0.setValue(self._value_to_slider(R0, self.R0_bounds[0], self.R0_bounds[1]))
            return
        self._syncing = True
        R0 = float(self.sp_R0.value())
        self.sld_R0.setValue(self._value_to_slider(R0, self.R0_bounds[0], self.R0_bounds[1]))
        self._syncing = False
        self.update_plot()

    def on_slider_Rs_changed(self, pos):
        if self._syncing:
            return
        self._syncing = True
        vmin, vmax = self.Rs_bounds
        Rs = self._slider_to_log(pos, vmin, vmax)
        self.sp_Rs.setValue(Rs)
        self.sld_Rs.setValue(self._value_to_slider(Rs, vmin, vmax))
        self._syncing = False
        self.update_plot()

    def on_Rs_changed(self, val=None):
        if self._syncing:
            Rs = float(self.sp_Rs.value())
            self.sld_Rs.setValue(self._value_to_slider(Rs, self.Rs_bounds[0], self.Rs_bounds[1]))
            return
        self._syncing = True
        Rs = float(self.sp_Rs.value())
        self.sld_Rs.setValue(self._value_to_slider(Rs, self.Rs_bounds[0], self.Rs_bounds[1]))
        self._syncing = False
        self.update_plot()

    def on_Lm_changed(self, val=None):
        if self._syncing:
            # still ensure slider follows the value
            Lm = float(self.sp_Lm.value())
            self.sld_Lm.setValue(self._value_to_slider(Lm, self.Lm_bounds[0], self.Lm_bounds[1]))
            return
        self._syncing = True
        Lm = float(self.sp_Lm.value())
        # sincronizar slider
        self.sld_Lm.setValue(self._value_to_slider(Lm, self.Lm_bounds[0], self.Lm_bounds[1]))
        if self.check_fix_f0.isChecked():
            f0 = self.spin_f0.value() * 1e6
            Cm_new = 1.0 / ((2 * np.pi * f0) ** 2 * Lm)
            cm_min, cm_max = self.Cm_bounds
            Cm_new = max(min(Cm_new, cm_max), cm_min)
            self.sp_Cm.setValue(Cm_new)
            self.sld_Cm.setValue(self._value_to_slider(Cm_new, cm_min, cm_max))
        else:
            self._sync_f0_display(force=True)
        self._syncing = False
        self.update_plot()

    def on_Cm_changed(self, val=None):
        if self._syncing:
            Cm = float(self.sp_Cm.value())
            self.sld_Cm.setValue(self._value_to_slider(Cm, self.Cm_bounds[0], self.Cm_bounds[1]))
            return
        self._syncing = True
        Cm = float(self.sp_Cm.value())
        self.sld_Cm.setValue(self._value_to_slider(Cm, self.Cm_bounds[0], self.Cm_bounds[1]))
        if self.check_fix_f0.isChecked():
            f0 = self.spin_f0.value() * 1e6
            Lm_new = 1.0 / ((2 * np.pi * f0) ** 2 * Cm)
            lm_min, lm_max = self.Lm_bounds
            Lm_new = max(min(Lm_new, lm_max), lm_min)
            self.sp_Lm.setValue(Lm_new)
            self.sld_Lm.setValue(self._value_to_slider(Lm_new, lm_min, lm_max))
        else:
            self._sync_f0_display(force=True)
        self._syncing = False
        self.update_plot()

    def on_f0_changed(self, val=None):
        # Cuando no está fijado, f0 es solo un valor calculado por Lm/Cm.
        if not self.check_fix_f0.isChecked():
            self.update_plot()
            return
        if self._syncing:
            return
        self._syncing = True
        f0 = self.spin_f0.value() * 1e6
        # preferir mantener Lm y ajustar Cm
        Lm = float(self.sp_Lm.value())
        Cm_new = 1.0 / ((2 * np.pi * f0) ** 2 * Lm)
        cm_min, cm_max = self.Cm_bounds
        Cm_new = max(min(Cm_new, cm_max), cm_min)
        self.sp_Cm.setValue(Cm_new)
        self.sld_Cm.setValue(self._value_to_slider(Cm_new, cm_min, cm_max))
        self._syncing = False
        self.update_plot()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = CMUT_BVD_Simulator()
    window.show()
    sys.exit(app.exec_())