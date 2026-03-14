import tkinter as tk
from tkinter import ttk, messagebox

# Try to import required packages with error handling
try:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    import matplotlib.dates as mdates
    import seaborn as sns
    MATPLOTLIB_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Could not import matplotlib or seaborn: {e}")
    print("Install with: pip install matplotlib seaborn")
    MATPLOTLIB_AVAILABLE = False

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Could not import pandas: {e}")
    print("Install with: pip install pandas")
    PANDAS_AVAILABLE = False

import psycopg2
from datetime import datetime, timedelta
from config_postgres import POSTGRES_CONFIG

class DashboardCampusApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Dashboard Campus - Análisis de Datos")
        self.root.state('zoomed')  # Maximizar ventana
        self.root.configure(bg='#1e1e1e')
        
        # Verificar dependencias
        if not MATPLOTLIB_AVAILABLE or not PANDAS_AVAILABLE:
            self.show_dependency_error()
            return
        
        # Configurar estilo
        self.setup_style()
        
        # Variables para almacenar datos
        self.accesos_data = None
        self.personas_data = None
        self.carreras_data = None
        
        # Verificar conexión
        self.test_connection()
        
        # Crear interfaz
        self.create_widgets()
        
        # Cargar datos iniciales
        self.cargar_datos()
        self.actualizar_dashboard()
    
    def show_dependency_error(self):
        """Mostrar error de dependencias faltantes"""
        error_frame = tk.Frame(self.root, bg='#1e1e1e')
        error_frame.pack(fill='both', expand=True, padx=50, pady=50)
        
        tk.Label(
            error_frame,
            text="⚠️ DEPENDENCIAS FALTANTES",
            font=("Arial", 24, "bold"),
            bg='#1e1e1e',
            fg='#F44336'
        ).pack(pady=20)
        
        tk.Label(
            error_frame,
            text="Para usar el dashboard necesitas instalar las siguientes librerías:",
            font=("Arial", 14),
            bg='#1e1e1e',
            fg='white'
        ).pack(pady=10)
        
        dependencies = []
        if not MATPLOTLIB_AVAILABLE:
            dependencies.append("matplotlib")
            dependencies.append("seaborn")
        if not PANDAS_AVAILABLE:
            dependencies.append("pandas")
        
        for dep in dependencies:
            tk.Label(
                error_frame,
                text=f"• {dep}",
                font=("Arial", 12),
                bg='#1e1e1e',
                fg='#FFC107'
            ).pack(pady=2)
        
        tk.Label(
            error_frame,
            text="\nEjecuta este comando en la terminal:",
            font=("Arial", 14, "bold"),
            bg='#1e1e1e',
            fg='white'
        ).pack(pady=(20, 10))
        
        command_text = f"pip install {' '.join(dependencies)}"
        command_frame = tk.Frame(error_frame, bg='#2d2d2d', relief='raised', bd=2)
        command_frame.pack(pady=10, padx=50, fill='x')
        
        tk.Label(
            command_frame,
            text=command_text,
            font=("Courier", 12, "bold"),
            bg='#2d2d2d',
            fg='#4CAF50'
        ).pack(pady=10)
    
    def setup_style(self):
        """Configurar estilo visual"""
        plt.style.use('dark_background')
        sns.set_palette("husl")
        
        # Configurar matplotlib para fondo oscuro
        plt.rcParams.update({
            'figure.facecolor': '#2d2d2d',
            'axes.facecolor': '#2d2d2d',
            'axes.edgecolor': 'white',
            'axes.labelcolor': 'white',
            'text.color': 'white',
            'xtick.color': 'white',
            'ytick.color': 'white',
            'grid.color': '#404040',
            'legend.facecolor': '#2d2d2d',
            'legend.edgecolor': 'white'
        })
    
    def test_connection(self):
        """Verificar conexión a la base de datos"""
        try:
            conn = psycopg2.connect(**POSTGRES_CONFIG)
            conn.close()
            print("✓ Conexión exitosa a la base de datos")
        except Exception as e:
            messagebox.showerror("Error de Conexión", 
                               f"No se puede conectar a la base de datos:\n{e}")
            self.root.quit()
    
    def create_widgets(self):
        """Crear elementos de la interfaz"""
        # Título principal
        title_frame = tk.Frame(self.root, bg='#1e1e1e')
        title_frame.pack(fill='x', padx=20, pady=10)
        
        tk.Label(
            title_frame,
            text="DASHBOARD CAMPUS - ANÁLISIS DE DATOS",
            font=("Arial", 24, "bold"),
            bg='#1e1e1e',
            fg='#4CAF50'
        ).pack()
        
        # Frame para controles
        controls_frame = tk.Frame(self.root, bg='#2d2d2d', relief='raised', bd=2)
        controls_frame.pack(fill='x', padx=20, pady=10)
        
        # Botón actualizar
        tk.Button(
            controls_frame,
            text="Actualizar Datos",
            command=self.actualizar_dashboard,
            font=("Arial", 12, "bold"),
            bg='#4CAF50',
            fg='white',
            padx=20,
            pady=5
        ).pack(side='left', padx=10, pady=10)
        
        # Selector de período
        tk.Label(
            controls_frame,
            text="Período de análisis:",
            font=("Arial", 12, "bold"),
            bg='#2d2d2d',
            fg='white'
        ).pack(side='left', padx=(20, 5), pady=10)
        
        self.periodo_var = tk.StringVar(value="7")
        periodo_combo = ttk.Combobox(
            controls_frame,
            textvariable=self.periodo_var,
            values=["1", "7", "15", "30", "90"],
            state="readonly",
            width=10
        )
        periodo_combo.pack(side='left', padx=5, pady=10)
        periodo_combo.bind('<<ComboboxSelected>>', lambda e: self.actualizar_dashboard())
        
        tk.Label(
            controls_frame,
            text="días",
            font=("Arial", 12),
            bg='#2d2d2d',
            fg='white'
        ).pack(side='left', padx=(5, 20), pady=10)
        
        # Frame para estadísticas generales
        stats_frame = tk.LabelFrame(
            self.root,
            text="Estadísticas Generales",
            font=("Arial", 14, "bold"),
            bg='#1e1e1e',
            fg='#4CAF50',
            relief='raised',
            bd=2
        )
        stats_frame.pack(fill='x', padx=20, pady=10)
        
        # Variables para estadísticas
        self.stats_vars = {
            'total_accesos': tk.StringVar(value="0"),
            'total_personas': tk.StringVar(value="0"),
            'accesos_hoy': tk.StringVar(value="0"),
            'personas_activas': tk.StringVar(value="0")
        }
        
        # Crear labels de estadísticas
        stats_labels = [
            ("Total Accesos:", self.stats_vars['total_accesos']),
            ("Total Personas:", self.stats_vars['total_personas']),
            ("Accesos Hoy:", self.stats_vars['accesos_hoy']),
            ("Personas Activas:", self.stats_vars['personas_activas'])
        ]
        
        for i, (label_text, var) in enumerate(stats_labels):
            stat_frame = tk.Frame(stats_frame, bg='#1e1e1e')
            stat_frame.pack(side='left', fill='both', expand=True, padx=10, pady=10)
            
            tk.Label(
                stat_frame,
                text=label_text,
                font=("Arial", 11, "bold"),
                bg='#1e1e1e',
                fg='white'
            ).pack()
            
            tk.Label(
                stat_frame,
                textvariable=var,
                font=("Arial", 18, "bold"),
                bg='#1e1e1e',
                fg='#2196F3'
            ).pack()
        
        # Notebook para gráficas
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Crear tabs para diferentes análisis
        self.create_accesos_tab()
        self.create_personas_tab()
        self.create_carreras_tab()
        self.create_comparativo_tab()
    
    def create_accesos_tab(self):
        """Tab para análisis de accesos"""
        accesos_frame = ttk.Frame(self.notebook)
        self.notebook.add(accesos_frame, text="Análisis de Accesos")
        
        # Frame superior para gráficas de accesos por tiempo
        top_frame = tk.Frame(accesos_frame, bg='#1e1e1e')
        top_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Gráfica de accesos por día
        self.accesos_fig, (self.ax_accesos_dia, self.ax_accesos_hora) = plt.subplots(1, 2, figsize=(16, 6))
        self.accesos_fig.patch.set_facecolor('#2d2d2d')
        
        self.accesos_canvas = FigureCanvasTkAgg(self.accesos_fig, top_frame)
        self.accesos_canvas.draw()
        self.accesos_canvas.get_tk_widget().pack(fill='both', expand=True)
        
        # Frame inferior para gráfica de accesos por nivel educativo
        bottom_frame = tk.Frame(accesos_frame, bg='#1e1e1e')
        bottom_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.nivel_fig, self.ax_nivel = plt.subplots(1, 1, figsize=(16, 6))
        self.nivel_fig.patch.set_facecolor('#2d2d2d')
        
        self.nivel_canvas = FigureCanvasTkAgg(self.nivel_fig, bottom_frame)
        self.nivel_canvas.draw()
        self.nivel_canvas.get_tk_widget().pack(fill='both', expand=True)
    
    def create_personas_tab(self):
        """Tab para análisis de personas"""
        personas_frame = ttk.Frame(self.notebook)
        self.notebook.add(personas_frame, text="Análisis de Personas")
        
        # Frame para gráficas de personas
        self.personas_fig, ((self.ax_personas_tipo, self.ax_personas_estado), 
                           (self.ax_personas_carrera, self.ax_personas_turno)) = plt.subplots(2, 2, figsize=(16, 12))
        self.personas_fig.patch.set_facecolor('#2d2d2d')
        
        self.personas_canvas = FigureCanvasTkAgg(self.personas_fig, personas_frame)
        self.personas_canvas.draw()
        self.personas_canvas.get_tk_widget().pack(fill='both', expand=True, padx=10, pady=10)
    
    def create_carreras_tab(self):
        """Tab para análisis de carreras"""
        carreras_frame = ttk.Frame(self.notebook)
        self.notebook.add(carreras_frame, text="Análisis de Carreras")
        
        # Frame para gráficas de carreras
        self.carreras_fig, (self.ax_carreras_top, self.ax_carreras_nivel) = plt.subplots(2, 1, figsize=(16, 12))
        self.carreras_fig.patch.set_facecolor('#2d2d2d')
        
        self.carreras_canvas = FigureCanvasTkAgg(self.carreras_fig, carreras_frame)
        self.carreras_canvas.draw()
        self.carreras_canvas.get_tk_widget().pack(fill='both', expand=True, padx=10, pady=10)
    
    def create_comparativo_tab(self):
        """Tab para análisis comparativo"""
        comparativo_frame = ttk.Frame(self.notebook)
        self.notebook.add(comparativo_frame, text="Análisis Comparativo")
        
        # Frame para análisis comparativo
        self.comparativo_fig, ((self.ax_comp_accesos, self.ax_comp_activos), 
                              (self.ax_comp_tendencia, self.ax_comp_ratio)) = plt.subplots(2, 2, figsize=(16, 12))
        self.comparativo_fig.patch.set_facecolor('#2d2d2d')
        
        self.comparativo_canvas = FigureCanvasTkAgg(self.comparativo_fig, comparativo_frame)
        self.comparativo_canvas.draw()
        self.comparativo_canvas.get_tk_widget().pack(fill='both', expand=True, padx=10, pady=10)
    
    def cargar_datos(self):
        """Cargar datos desde la base de datos"""
        try:
            conn = psycopg2.connect(**POSTGRES_CONFIG)
            
            # Obtener período seleccionado
            dias = int(self.periodo_var.get())
            fecha_inicio = datetime.now() - timedelta(days=dias)
            
            # Cargar accesos
            query_accesos = """
                SELECT 
                    a.fecha_hora,
                    a.tipo_acceso,
                    p.id_persona,
                    p.nombre,
                    ne.codigo as nivel_codigo,
                    ne.nombre as nivel_nombre,
                    c.nombre as carrera_nombre,
                    mt.valor as modalidad_turno,
                    tp.nombre as tipo_persona
                FROM accesos a
                JOIN personas p ON a.id_persona = p.id_persona
                LEFT JOIN niveles_educativos ne ON p.nivel_educativo_id = ne.id
                LEFT JOIN carreras c ON p.carrera_id = c.id
                LEFT JOIN modalidades_turnos mt ON p.modalidad_turno_id = mt.id
                LEFT JOIN tipos_persona tp ON p.tipo_persona_id = tp.id
                WHERE a.fecha_hora >= %s
                ORDER BY a.fecha_hora DESC
            """
            self.accesos_data = pd.read_sql(query_accesos, conn, params=[fecha_inicio])
            
            # Cargar personas
            query_personas = """
                SELECT 
                    p.id_persona,
                    p.nombre,
                    p.activo,
                    ne.codigo as nivel_codigo,
                    ne.nombre as nivel_nombre,
                    c.nombre as carrera_nombre,
                    mt.valor as modalidad_turno,
                    tp.nombre as tipo_persona,
                    p.grupo,
                    p.estatus_colegiatura
                FROM personas p
                LEFT JOIN niveles_educativos ne ON p.nivel_educativo_id = ne.id
                LEFT JOIN carreras c ON p.carrera_id = c.id
                LEFT JOIN modalidades_turnos mt ON p.modalidad_turno_id = mt.id
                LEFT JOIN tipos_persona tp ON p.tipo_persona_id = tp.id
            """
            self.personas_data = pd.read_sql(query_personas, conn)
            
            # Cargar carreras
            query_carreras = """
                SELECT 
                    c.codigo,
                    c.nombre,
                    ne.nombre as nivel_nombre,
                    COUNT(p.id_persona) as total_estudiantes,
                    COUNT(CASE WHEN p.activo = true THEN 1 END) as estudiantes_activos
                FROM carreras c
                LEFT JOIN personas p ON c.id = p.carrera_id
                LEFT JOIN niveles_educativos ne ON c.nivel_educativo_id = ne.id
                GROUP BY c.codigo, c.nombre, ne.nombre
                ORDER BY total_estudiantes DESC
            """
            self.carreras_data = pd.read_sql(query_carreras, conn)
            
            conn.close()
            
            # Convertir fechas
            if not self.accesos_data.empty:
                self.accesos_data['fecha_hora'] = pd.to_datetime(self.accesos_data['fecha_hora'])
                self.accesos_data['fecha'] = self.accesos_data['fecha_hora'].dt.date
                self.accesos_data['hora'] = self.accesos_data['fecha_hora'].dt.hour
            
            print("✓ Datos cargados exitosamente")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al cargar datos: {e}")
            print(f"Error: {e}")
    
    def actualizar_estadisticas(self):
        """Actualizar estadísticas generales"""
        if self.accesos_data is not None and self.personas_data is not None:
            # Total de accesos
            total_accesos = len(self.accesos_data)
            self.stats_vars['total_accesos'].set(f"{total_accesos:,}")
            
            # Total de personas
            total_personas = len(self.personas_data)
            self.stats_vars['total_personas'].set(f"{total_personas:,}")
            
            # Accesos de hoy
            hoy = datetime.now().date()
            if not self.accesos_data.empty:
                accesos_hoy = len(self.accesos_data[self.accesos_data['fecha'] == hoy])
            else:
                accesos_hoy = 0
            self.stats_vars['accesos_hoy'].set(f"{accesos_hoy:,}")
            
            # Personas activas
            personas_activas = len(self.personas_data[self.personas_data['activo'] == True])
            self.stats_vars['personas_activas'].set(f"{personas_activas:,}")
    
    def graficar_accesos(self):
        """Crear gráficas de análisis de accesos"""
        if self.accesos_data is None or self.accesos_data.empty:
            return
        
        # Limpiar gráficas anteriores
        self.ax_accesos_dia.clear()
        self.ax_accesos_hora.clear()
        self.ax_nivel.clear()
        
        # Gráfica 1: Accesos por día
        accesos_por_dia = self.accesos_data.groupby('fecha').size()
        self.ax_accesos_dia.plot(accesos_por_dia.index, accesos_por_dia.values, 
                                marker='o', linewidth=2, markersize=6, color='#4CAF50')
        self.ax_accesos_dia.set_title('Accesos por Día', fontsize=14, fontweight='bold')
        self.ax_accesos_dia.set_xlabel('Fecha')
        self.ax_accesos_dia.set_ylabel('Número de Accesos')
        self.ax_accesos_dia.grid(True, alpha=0.3)
        self.ax_accesos_dia.tick_params(axis='x', rotation=45)
        
        # Gráfica 2: Accesos por hora del día
        accesos_por_hora = self.accesos_data.groupby('hora').size()
        bars = self.ax_accesos_hora.bar(accesos_por_hora.index, accesos_por_hora.values, 
                                       color='#2196F3', alpha=0.8)
        self.ax_accesos_hora.set_title('Accesos por Hora del Día', fontsize=14, fontweight='bold')
        self.ax_accesos_hora.set_xlabel('Hora')
        self.ax_accesos_hora.set_ylabel('Número de Accesos')
        self.ax_accesos_hora.grid(True, alpha=0.3)
        self.ax_accesos_hora.set_xticks(range(0, 24, 2))
        
        # Gráfica 3: Accesos por nivel educativo
        if 'nivel_nombre' in self.accesos_data.columns:
            accesos_por_nivel = self.accesos_data.groupby('nivel_nombre').size().sort_values(ascending=True)
            colors = plt.cm.Set3(range(len(accesos_por_nivel)))
            bars = self.ax_nivel.barh(accesos_por_nivel.index, accesos_por_nivel.values, color=colors)
            self.ax_nivel.set_title('Accesos por Nivel Educativo', fontsize=14, fontweight='bold')
            self.ax_nivel.set_xlabel('Número de Accesos')
            self.ax_nivel.grid(True, alpha=0.3)
            
            # Agregar valores en las barras
            for i, bar in enumerate(bars):
                width = bar.get_width()
                self.ax_nivel.text(width + max(accesos_por_nivel.values) * 0.01, 
                                  bar.get_y() + bar.get_height()/2, 
                                  f'{int(width)}', ha='left', va='center')
        
        plt.tight_layout()
        self.accesos_canvas.draw()
        self.nivel_canvas.draw()
    
    def graficar_personas(self):
        """Crear gráficas de análisis de personas"""
        if self.personas_data is None or self.personas_data.empty:
            return
        
        # Limpiar gráficas anteriores
        for ax in [self.ax_personas_tipo, self.ax_personas_estado, 
                   self.ax_personas_carrera, self.ax_personas_turno]:
            ax.clear()
        
        # Gráfica 1: Distribución por tipo de persona
        if 'tipo_persona' in self.personas_data.columns:
            tipo_counts = self.personas_data['tipo_persona'].value_counts()
            wedges, texts, autotexts = self.ax_personas_tipo.pie(tipo_counts.values, 
                                                                labels=tipo_counts.index, 
                                                                autopct='%1.1f%%',
                                                                startangle=90)
            self.ax_personas_tipo.set_title('Distribución por Tipo de Persona', fontweight='bold')
        
        # Gráfica 2: Estado activo/inactivo
        estado_counts = self.personas_data['activo'].value_counts()
        colors = ['#4CAF50', '#F44336']
        labels = ['Activo', 'Inactivo']
        wedges, texts, autotexts = self.ax_personas_estado.pie(estado_counts.values,
                                                              labels=labels,
                                                              colors=colors,
                                                              autopct='%1.1f%%',
                                                              startangle=90)
        self.ax_personas_estado.set_title('Estado de Personas', fontweight='bold')
        
        # Gráfica 3: Top 10 carreras con más estudiantes
        if 'carrera_nombre' in self.personas_data.columns:
            carrera_counts = self.personas_data['carrera_nombre'].value_counts().head(10)
            bars = self.ax_personas_carrera.barh(range(len(carrera_counts)), 
                                               carrera_counts.values,
                                               color=plt.cm.viridis(range(len(carrera_counts))))
            self.ax_personas_carrera.set_yticks(range(len(carrera_counts)))
            self.ax_personas_carrera.set_yticklabels([name[:20] + '...' if len(name) > 20 else name 
                                                     for name in carrera_counts.index])
            self.ax_personas_carrera.set_title('Top 10 Carreras por Estudiantes', fontweight='bold')
            self.ax_personas_carrera.set_xlabel('Número de Estudiantes')
            
            # Agregar valores en las barras
            for i, bar in enumerate(bars):
                width = bar.get_width()
                self.ax_personas_carrera.text(width + max(carrera_counts.values) * 0.01, 
                                            bar.get_y() + bar.get_height()/2, 
                                            f'{int(width)}', ha='left', va='center')
        
        # Gráfica 4: Distribución por modalidad/turno
        if 'modalidad_turno' in self.personas_data.columns:
            turno_counts = self.personas_data['modalidad_turno'].value_counts()
            bars = self.ax_personas_turno.bar(range(len(turno_counts)), 
                                            turno_counts.values,
                                            color='#FF9800', alpha=0.8)
            self.ax_personas_turno.set_xticks(range(len(turno_counts)))
            self.ax_personas_turno.set_xticklabels(turno_counts.index, rotation=45)
            self.ax_personas_turno.set_title('Distribución por Modalidad/Turno', fontweight='bold')
            self.ax_personas_turno.set_ylabel('Número de Personas')
            
            # Agregar valores en las barras
            for i, bar in enumerate(bars):
                height = bar.get_height()
                self.ax_personas_turno.text(bar.get_x() + bar.get_width()/2, 
                                          height + max(turno_counts.values) * 0.01,
                                          f'{int(height)}', ha='center', va='bottom')
        
        plt.tight_layout()
        self.personas_canvas.draw()
    
    def graficar_carreras(self):
        """Crear gráficas de análisis de carreras"""
        if self.carreras_data is None or self.carreras_data.empty:
            return
        
        # Limpiar gráficas anteriores
        self.ax_carreras_top.clear()
        self.ax_carreras_nivel.clear()
        
        # Gráfica 1: Top 15 carreras por número de estudiantes
        top_carreras = self.carreras_data.head(15)
        bars = self.ax_carreras_top.barh(range(len(top_carreras)), 
                                       top_carreras['total_estudiantes'],
                                       color=plt.cm.plasma(range(len(top_carreras))))
        
        # Configurar etiquetas (acortar nombres largos)
        labels = [name[:25] + '...' if len(name) > 25 else name 
                 for name in top_carreras['nombre']]
        self.ax_carreras_top.set_yticks(range(len(top_carreras)))
        self.ax_carreras_top.set_yticklabels(labels)
        self.ax_carreras_top.set_title('Top 15 Carreras por Número de Estudiantes', 
                                     fontsize=14, fontweight='bold')
        self.ax_carreras_top.set_xlabel('Número de Estudiantes')
        self.ax_carreras_top.grid(True, alpha=0.3)
        
        # Agregar valores en las barras
        for i, bar in enumerate(bars):
            width = bar.get_width()
            self.ax_carreras_top.text(width + max(top_carreras['total_estudiantes']) * 0.01, 
                                    bar.get_y() + bar.get_height()/2, 
                                    f'{int(width)}', ha='left', va='center')
        
        # Gráfica 2: Estudiantes por nivel educativo
        estudiantes_por_nivel = self.carreras_data.groupby('nivel_nombre').agg({
            'total_estudiantes': 'sum',
            'estudiantes_activos': 'sum'
        })
        
        x = range(len(estudiantes_por_nivel))
        width = 0.35
        
        bars1 = self.ax_carreras_nivel.bar([i - width/2 for i in x], 
                                         estudiantes_por_nivel['total_estudiantes'],
                                         width, label='Total', color='#2196F3', alpha=0.8)
        bars2 = self.ax_carreras_nivel.bar([i + width/2 for i in x], 
                                         estudiantes_por_nivel['estudiantes_activos'],
                                         width, label='Activos', color='#4CAF50', alpha=0.8)
        
        self.ax_carreras_nivel.set_xlabel('Nivel Educativo')
        self.ax_carreras_nivel.set_ylabel('Número de Estudiantes')
        self.ax_carreras_nivel.set_title('Estudiantes por Nivel Educativo', 
                                       fontsize=14, fontweight='bold')
        self.ax_carreras_nivel.set_xticks(x)
        self.ax_carreras_nivel.set_xticklabels(estudiantes_por_nivel.index)
        self.ax_carreras_nivel.legend()
        self.ax_carreras_nivel.grid(True, alpha=0.3)
        
        # Agregar valores en las barras
        for bars in [bars1, bars2]:
            for bar in bars:
                height = bar.get_height()
                self.ax_carreras_nivel.text(bar.get_x() + bar.get_width()/2, 
                                          height + max(estudiantes_por_nivel['total_estudiantes']) * 0.01,
                                          f'{int(height)}', ha='center', va='bottom')
        
        plt.tight_layout()
        self.carreras_canvas.draw()
    
    def graficar_comparativo(self):
        """Crear gráficas de análisis comparativo"""
        if self.accesos_data is None or self.personas_data is None:
            return
        
        # Limpiar gráficas anteriores
        for ax in [self.ax_comp_accesos, self.ax_comp_activos, 
                   self.ax_comp_tendencia, self.ax_comp_ratio]:
            ax.clear()
        
        # Gráfica 1: Comparativo de accesos por nivel educativo
        if not self.accesos_data.empty and 'nivel_nombre' in self.accesos_data.columns:
            accesos_nivel = self.accesos_data.groupby('nivel_nombre').size()
            colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4']
            bars = self.ax_comp_accesos.bar(accesos_nivel.index, accesos_nivel.values, 
                                          color=colors[:len(accesos_nivel)])
            self.ax_comp_accesos.set_title('Accesos por Nivel Educativo', fontweight='bold')
            self.ax_comp_accesos.set_ylabel('Número de Accesos')
            self.ax_comp_accesos.tick_params(axis='x', rotation=45)
            
            # Agregar valores en las barras
            for bar in bars:
                height = bar.get_height()
                self.ax_comp_accesos.text(bar.get_x() + bar.get_width()/2, 
                                        height + max(accesos_nivel.values) * 0.01,
                                        f'{int(height)}', ha='center', va='bottom')
        
        # Gráfica 2: Ratio activos/inactivos por nivel
        if 'nivel_nombre' in self.personas_data.columns:
            ratio_data = self.personas_data.groupby('nivel_nombre')['activo'].agg(['sum', 'count'])
            ratio_data['inactivos'] = ratio_data['count'] - ratio_data['sum']
            
            x = range(len(ratio_data))
            width = 0.35
            
            bars1 = self.ax_comp_activos.bar([i - width/2 for i in x], ratio_data['sum'],
                                           width, label='Activos', color='#4CAF50', alpha=0.8)
            bars2 = self.ax_comp_activos.bar([i + width/2 for i in x], ratio_data['inactivos'],
                                           width, label='Inactivos', color='#F44336', alpha=0.8)
            
            self.ax_comp_activos.set_xlabel('Nivel Educativo')
            self.ax_comp_activos.set_ylabel('Número de Personas')
            self.ax_comp_activos.set_title('Personas Activas vs Inactivas por Nivel', fontweight='bold')
            self.ax_comp_activos.set_xticks(x)
            self.ax_comp_activos.set_xticklabels(ratio_data.index)
            self.ax_comp_activos.legend()
            self.ax_comp_activos.grid(True, alpha=0.3)
        
        # Gráfica 3: Tendencia de accesos (últimos 7 días)
        if not self.accesos_data.empty:
            fechas_recientes = pd.date_range(end=datetime.now().date(), periods=7, freq='D')
            accesos_tendencia = []
            
            for fecha in fechas_recientes:
                count = len(self.accesos_data[self.accesos_data['fecha'] == fecha.date()])
                accesos_tendencia.append(count)
            
            self.ax_comp_tendencia.plot(fechas_recientes, accesos_tendencia, 
                                      marker='o', linewidth=3, markersize=8, color='#FF9800')
            self.ax_comp_tendencia.set_title('Tendencia de Accesos (Últimos 7 días)', fontweight='bold')
            self.ax_comp_tendencia.set_xlabel('Fecha')
            self.ax_comp_tendencia.set_ylabel('Número de Accesos')
            self.ax_comp_tendencia.grid(True, alpha=0.3)
            self.ax_comp_tendencia.tick_params(axis='x', rotation=45)
        
        # Gráfica 4: Ratio de utilización del campus
        if not self.accesos_data.empty and not self.personas_data.empty:
            # Calcular personas únicas que accedieron vs total de personas activas
            personas_que_accedieron = len(self.accesos_data['id_persona'].unique())
            total_personas_activas = len(self.personas_data[self.personas_data['activo'] == True])
            
            utilizacion = (personas_que_accedieron / total_personas_activas * 100) if total_personas_activas > 0 else 0
            no_utilizacion = 100 - utilizacion
            
            sizes = [utilizacion, no_utilizacion]
            labels = [f'Utilizaron Campus\n({personas_que_accedieron})', 
                     f'No Utilizaron\n({total_personas_activas - personas_que_accedieron})']
            colors = ['#4CAF50', '#FF5722']
            
            wedges, texts, autotexts = self.ax_comp_ratio.pie(sizes, labels=labels, 
                                                            colors=colors, autopct='%1.1f%%',
                                                            startangle=90)
            self.ax_comp_ratio.set_title(f'Utilización del Campus\n(Período: {self.periodo_var.get()} días)', 
                                       fontweight='bold')
        
        plt.tight_layout()
        self.comparativo_canvas.draw()
    
    def actualizar_dashboard(self):
        """Actualizar todo el dashboard"""
        print("Actualizando dashboard...")
        
        # Cargar datos actualizados
        self.cargar_datos()
        
        # Actualizar estadísticas
        self.actualizar_estadisticas()
        
        # Actualizar todas las gráficas
        self.graficar_accesos()
        self.graficar_personas()
        self.graficar_carreras()
        self.graficar_comparativo()
        
        print("✓ Dashboard actualizado")

def main():
    print("=== DASHBOARD CAMPUS - ANÁLISIS DE DATOS ===")
    print("Iniciando interfaz de análisis...")
    
    root = tk.Tk()
    
    try:
        # Configurar icono si existe
        root.iconbitmap('Sgc.ico')
    except:
        pass
    
    app = DashboardCampusApp(root)
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        print("\nSaliendo del dashboard...")

if __name__ == "__main__":
    main()