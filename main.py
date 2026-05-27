import sys
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QFormLayout, QComboBox, QGroupBox, QCheckBox)

import pyqtgraph as pg
from PyQt5.QtCore import Qt


class CMUT_BVD_Simulator(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Explorador Interactivo BVD - Transductores CMUT")
        self.resize(1200, 800)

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
        self.sp_Lm = pg.SpinBox(value=13.99, bounds=list(self.Lm_bounds), suffix='H', siPrefix=True, dec=True, step=0.01)
        self.sp_Cm = pg.SpinBox(value=9.66643e-17, bounds=list(self.Cm_bounds), suffix='F', siPrefix=True, dec=True, step=1e-17)
        self.sp_Rm = pg.SpinBox(value=3832442.37, bounds=list(self.Rm_bounds), suffix='Ω', siPrefix=True, dec=True, step=1.0)
        # Dar más ancho mínimo a los spinboxes para evitar cajas demasiado cortas
        for sb in (self.sp_Lm, self.sp_Cm, self.sp_Rm):
            try:
                sb.setMinimumWidth(220)
            except Exception:
                pass

        # C0 provisto en pF -> 0.0477 pF = 4.77e-14 F
        self.sp_C0 = pg.SpinBox(value=4.77e-14, bounds=list(self.C0_bounds), suffix='F', siPrefix=True, dec=True, step=1e-14)
        self.sp_R0 = pg.SpinBox(value=1e9, bounds=list(self.R0_bounds), suffix='Ω', siPrefix=True, dec=True, step=1e6)

        self.sp_Rs = pg.SpinBox(value=1.0, bounds=list(self.Rs_bounds), suffix='Ω', siPrefix=True, dec=True, step=0.1)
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
        self.spin_f0 = pg.SpinBox(value=float(f0_init), bounds=[1e-3, 1e6], suffix='MHz', siPrefix=True, dec=True, step=0.01)
        # Sliders (barras) para Lm y Cm con mapeo logarítmico
        self.lbl_slider_Lm = QLabel("Lm")
        self.sld_Lm = QSlider(Qt.Horizontal)
        self.sld_Lm.setRange(0, 1000)
        self.sld_Lm.setMinimumWidth(150)
        self.lbl_slider_Cm = QLabel("Cm")
        self.sld_Cm = QSlider(Qt.Horizontal)
        self.sld_Cm.setRange(0, 1000)
        self.sld_Cm.setMinimumWidth(150)
        # Slider para Rm
        self.lbl_slider_Rm = QLabel("Rm")
        self.sld_Rm = QSlider(Qt.Horizontal)
        self.sld_Rm.setRange(0, 1000)
        self.sld_Rm.setMinimumWidth(150)
        # Sliders para C0, R0, Rs (restantes)
        self.lbl_slider_C0 = QLabel("C0")
        self.sld_C0 = QSlider(Qt.Horizontal)
        self.sld_C0.setRange(0, 1000)
        self.sld_C0.setMinimumWidth(150)
        self.lbl_slider_R0 = QLabel("R0")
        self.sld_R0 = QSlider(Qt.Horizontal)
        self.sld_R0.setRange(0, 1000)
        self.sld_R0.setMinimumWidth(150)
        self.lbl_slider_Rs = QLabel("Rs")
        self.sld_Rs = QSlider(Qt.Horizontal)
        self.sld_Rs.setRange(0, 1000)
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
            "Parte Imag de Y (Susceptancia)"
        ])

        self.check_log_y = QCheckBox("Eje Y en Escala Logarítmica")
        self.check_log_y.setChecked(True)

        # Leyenda de líneas en la gráfica
        from PyQt5.QtWidgets import QLabel
        lbl_legend = QLabel("<b>Leyenda de líneas:</b><br>"
                           "<span style='color:red'>━ Roja</span>: Frecuencia de resonancia (f_r)<br>"
                           "<span style='color:green'>━ Verde</span>: Frecuencia anti-resonancia (f_a)")
        lbl_legend.setWordWrap(True)

        view_layout.addWidget(self.combo_plot)
        view_layout.addWidget(self.check_log_y)
        view_layout.addWidget(lbl_legend)

        # --- Opciones de rango de visualización ---
        # Factor multiplicador del span por defecto
        self.spin_span_factor = pg.SpinBox(value=3.0, bounds=[0.1, 20.0], suffix='x', dec=True, step=0.1)
        self.check_use_custom_range = QCheckBox("Usar rango personalizado (MHz)")
        # estimación inicial de f_r en MHz para fijar valores por defecto
        try:
            f_r_est = 1.0 / (2 * np.pi * np.sqrt(self.sp_Lm.value() * self.sp_Cm.value())) / 1e6
        except Exception:
            f_r_est = 1.0
        self.spin_fmin = pg.SpinBox(value=max(0.0, f_r_est * 0.5), bounds=[1e-6, 1e6], suffix='MHz', dec=True, step=0.01)
        self.spin_fmax = pg.SpinBox(value=f_r_est * 1.5, bounds=[1e-6, 1e6], suffix='MHz', dec=True, step=0.01)

        # Añadir a la UI
        view_layout.addWidget(self.spin_span_factor)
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

        self.combo_plot.currentIndexChanged.connect(self.update_plot)
        self.check_log_y.stateChanged.connect(self.update_plot)
        self.spin_span_factor.sigValueChanged.connect(self.update_plot)
        self.check_use_custom_range.stateChanged.connect(self.update_plot)
        self.spin_fmin.sigValueChanged.connect(self.update_plot)
        self.spin_fmax.sigValueChanged.connect(self.update_plot)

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

        # 2. Calcular Frecuencias Clave para centrar la vista dinámicamente
        f_r_ideal = 1.0 / (2 * np.pi * np.sqrt(Lm * Cm))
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
            span = (f_a_ideal - f_r_ideal) * float(getattr(self, 'spin_span_factor', pg.SpinBox(value=3)).value())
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

        # 5. Dibujar en PyQtGraph
        self.plot_widget.setLogMode(x=False, y=self.check_log_y.isChecked())
        self.plot_widget.setLabel('bottom', 'Frecuencia', units='MHz')
        self.plot_widget.setLabel('left', ylabel)

        # Actualizar datos de la curva (X en MHz)
        self.curve.setData(f / 1e6, y_data)

        # Título dinámico
        self.plot_widget.setTitle(f"Resonancia Analítica: {f_r_ideal / 1e6:.4f} MHz")

    # =====================
    # Handlers y utilidades
    # =====================
    def _slider_to_log(self, pos, vmin, vmax):
        # pos in [0,1000]
        if pos < 0:
            pos = 0
        if pos > 1000:
            pos = 1000
        logmin = np.log10(vmin)
        logmax = np.log10(vmax)
        return 10 ** (logmin + (pos / 1000.0) * (logmax - logmin))

    def _value_to_slider(self, val, vmin, vmax):
        logmin = np.log10(vmin)
        logmax = np.log10(vmax)
        # protect against out-of-bounds values
        v = max(min(val, vmax), vmin)
        pos = int(round((np.log10(v) - logmin) / (logmax - logmin) * 1000.0))
        return max(0, min(1000, pos))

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
        self._syncing = False
        self.update_plot()

    def on_f0_changed(self, val=None):
        # cuando cambia f0 y está fijado, actualizar la otra magnitud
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