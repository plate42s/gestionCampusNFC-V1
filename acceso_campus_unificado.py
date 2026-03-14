"""
Sistema de Control de Acceso Campus - Versión Unificada
Soporta tanto Bachillerato como Universidad/Maestría mediante configuración

Uso:
    # Para Universidad/Maestría
    python acceso_campus_unificado.py --modo universidad
    
    # Para Bachillerato
    python acceso_campus_unificado.py --modo bachillerato

By Servicio Social 2024-2025
"""

from tkinter import ttk, messagebox
import tkinter as tk
import queue
import threading
import sys
import os
from datetime import datetime
from PIL import Image, ImageTk, ImageDraw, ImageFont
import psycopg2
from psycopg2 import sql
from config_postgres import POSTGRES_CONFIG

# ==============================================
# CONFIGURACIÓN ÚNICA PARA TODOS LOS NIVELES
# ==============================================

CONFIG_UNIFICADO = {
    'titulo': 'Control de Acceso Campus - Todos los Niveles By Servicio Social',
    'info_titulo': 'INFORMACIÓN DEL ESTUDIANTE',
    'color_activo': '#4CAF50',  # Verde
    'usuarios_especiales': ['000001', '000111111'],  # Usuarios especiales de todos los niveles
    'query_select': """
        SELECT 
            p.id_persona,
            p.nombre,
            ne.nombre as nivel_educativo,
            ne.codigo as nivel_codigo,
            c.nombre as carrera,
            p.grupo,
            mt.valor as turno,
            p.activo
        FROM personas p
        LEFT JOIN niveles_educativos ne ON p.nivel_educativo_id = ne.id
        LEFT JOIN carreras c ON p.carrera_id = c.id
        LEFT JOIN modalidades_turnos mt ON p.modalidad_turno_id = mt.id
        WHERE p.nfc_id = %s
        LIMIT 1
    """,
    'mensaje_no_encontrado': 'Tarjeta NFC no registrada en el sistema',
    'mostrar_log': True
}

# ==============================================
# CLASE PRINCIPAL UNIFICADA
# ==============================================

class AccesoCampusUnificadoApp:
    def __init__(self, root):
        """
        Inicializar aplicación de control de acceso unificada
        Detecta automáticamente el nivel del estudiante (Bach/Lic/Mae)
        
        Args:
            root: Ventana raíz de Tkinter
        """
        self.config = CONFIG_UNIFICADO
        
        self.root = root
        self.root.title(self.config['titulo'])
        self.root.state('zoomed')
        self.root.configure(bg='#1e1e1e')
        
        # Configurar icono
        try:
            self.root.iconbitmap('Sgc.ico')
        except:
            pass
        
        # Cola para comunicación entre hilos
        self.nfc_queue = queue.Queue()
        
        # Variables de interfaz (todos los campos posibles)
        self.estado_var = tk.StringVar(value="Esperando tarjeta NFC...")
        self.campos_vars = {
            'id': tk.StringVar(value=""),
            'nombre': tk.StringVar(value=""),
            'nivel': tk.StringVar(value=""),
            'carrera': tk.StringVar(value=""),
            'grupo': tk.StringVar(value=""),
            'turno': tk.StringVar(value=""),
            'acceso': tk.StringVar(value="")
        }
        
        self.nfc_manual_var = tk.StringVar()
        self.debug_var = tk.StringVar(value="Sistema iniciado correctamente")
        self.usuario_bloqueado = False
        
        # Imágenes
        self.foto_default = None
        self.foto_actual = None
        
        # Timer de limpieza
        self.timer_limpieza = None
        
        # Labels y frames de información (para mostrar/ocultar dinámicamente)
        self.info_labels = {}
        self.info_frames = {}
        
        # Nivel actual del estudiante mostrado
        self.nivel_actual = None
        
        # Contador de accesos para mensaje de soporte
        self.contador_accesos = 0
        self.timer_mensaje_soporte = None
        
        # Verificar conexión
        self.test_postgres_connection()
        
        # Crear interfaz
        self.create_widgets()
        self.start_nfc_reader()
        self.check_nfc_queue()
    
    def test_postgres_connection(self):
        """Verificar conexión a PostgreSQL"""
        try:
            print("Intentando conectar a PostgreSQL...")
            print(f"Servidor: {POSTGRES_CONFIG.get('host', 'localhost')}")
            print(f"Puerto: {POSTGRES_CONFIG.get('port', 5432)}")
            print(f"Base de datos: {POSTGRES_CONFIG.get('dbname', 'N/A')}")
            print(f"Usuario: {POSTGRES_CONFIG.get('user', 'N/A')}")
            
            conn = psycopg2.connect(**POSTGRES_CONFIG)
            cursor = conn.cursor()
            
            cursor.execute("SELECT version();")
            version = cursor.fetchone()
            print(f"✓ Conexión exitosa a PostgreSQL: {version[0]}")
            
            cursor.execute("SELECT COUNT(*) FROM personas;")
            count_personas = cursor.fetchone()[0]
            print(f"✓ Tabla personas accesible: {count_personas} registros")
            
            cursor.execute("SELECT COUNT(*) FROM accesos;")
            count_accesos = cursor.fetchone()[0]
            print(f"✓ Tabla accesos accesible: {count_accesos} registros")
            
            cursor.close()
            conn.close()
            
        except psycopg2.OperationalError as e:
            error_msg = f"Error de conexión a PostgreSQL:\n{e}\n\n"
            error_msg += "Posibles causas:\n"
            error_msg += "1. PostgreSQL no está ejecutándose\n"
            error_msg += "2. Configuración incorrecta en config_postgres.py\n"
            error_msg += "3. Firewall bloqueando la conexión\n"
            error_msg += "4. PostgreSQL no acepta conexiones remotas\n"
            
            print(f"✗ {error_msg}")
            messagebox.showerror("Error de Conexión PostgreSQL", error_msg)
            sys.exit(1)
        
        except Exception as e:
            error_msg = f"Error inesperado:\n{e}\n\nVerifique config_postgres.py"
            print(f"✗ {error_msg}")
            messagebox.showerror("Error de Conexión", error_msg)
            sys.exit(1)
    
    def get_foto_paths(self):
        """Obtener rutas posibles donde buscar las fotos"""
        rutas = []
        
        # Carpeta fotos relativa al ejecutable/script
        if hasattr(sys, '_MEIPASS'):
            exe_dir = os.path.dirname(sys.executable)
            rutas.append(os.path.join(exe_dir, "fotos"))
            print(f"Modo ejecutable detectado. Directorio exe: {exe_dir}")
        else:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            rutas.append(os.path.join(script_dir, "fotos"))
            print(f"Modo script detectado. Directorio script: {script_dir}")
        
        # Directorio actual de trabajo
        rutas.append(os.path.join(os.getcwd(), "fotos"))
        rutas.append("fotos")
        
        # Documents del usuario
        try:
            documents_path = os.path.join(os.path.expanduser("~"), "Documents", "AccesoCampus", "fotos")
            rutas.append(documents_path)
        except:
            pass
        
        # Desktop
        try:
            desktop_path = os.path.join(os.path.expanduser("~"), "Desktop", "AccesoCampus", "fotos")
            rutas.append(desktop_path)
        except:
            pass
        
        # Eliminar duplicados
        rutas_unicas = []
        for ruta in rutas:
            ruta_abs = os.path.abspath(ruta)
            if ruta_abs not in rutas_unicas:
                rutas_unicas.append(ruta_abs)
        
        return rutas_unicas
    
    def create_widgets(self):
        """Crear elementos de la interfaz"""
        
        # Título principal
        title_frame = tk.Frame(self.root, bg='#1e1e1e')
        title_frame.pack(fill='x', padx=20, pady=10)
        
        tk.Label(
            title_frame,
            text=self.config['titulo'].upper(),
            font=("Arial", 22, "bold"),
            bg='#1e1e1e',
            fg=self.config['color_activo']
        ).pack()
        
        # Estado del sistema
        estado_frame = tk.Frame(self.root, bg='#2d2d2d', relief='raised', bd=2)
        estado_frame.pack(fill='x', padx=20, pady=10)
        
        tk.Label(
            estado_frame,
            text="Estado:",
            font=("Arial", 14, "bold"),
            bg='#2d2d2d',
            fg='#ffffff'
        ).pack(side='left', padx=10, pady=10)
        
        tk.Label(
            estado_frame,
            textvariable=self.estado_var,
            font=("Arial", 14),
            bg='#2d2d2d',
            fg='#FFC107'
        ).pack(side='left', padx=10, pady=10)
        
        # Campo de entrada manual NFC
        nfc_input_frame = tk.Frame(estado_frame, bg='#2d2d2d')
        nfc_input_frame.pack(side='right', padx=10, pady=10)
        
        self.nfc_entry = tk.Entry(
            nfc_input_frame,
            textvariable=self.nfc_manual_var,
            font=("Arial", 12),
            width=20,
            bg='#404040',
            fg='#ffffff',
            insertbackground='#ffffff'
        )
        self.nfc_entry.pack(side='left', padx=5)
        self.nfc_entry.bind('<Return>', lambda e: self.procesar_nfc_manual())
        self.nfc_entry.focus_set()
        
        # Frame principal
        main_frame = tk.Frame(self.root, bg='#1e1e1e')
        main_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Frame para foto (guardar como atributo para cambiar color dinámicamente)
        self.foto_frame = tk.Frame(main_frame, bg='#ffffff', relief='raised', bd=2)
        self.foto_frame.pack(side='left', fill='y', padx=(0, 10))
        
        self.foto_titulo_label = tk.Label(
            self.foto_frame,
            text="FOTO",
            font=("Arial", 12, "bold"),
            bg='#ffffff',
            fg='#000000'
        )
        self.foto_titulo_label.pack(pady=10)
        
        # Crear imagen por defecto inicial
        self.foto_default = self.create_default_image()
        
        self.foto_label = tk.Label(
            self.foto_frame,
            image=self.foto_default,
            bg='#ffffff',
            width=400,
            height=400
        )
        self.foto_label.pack(padx=20, pady=20)
        
        # Frame para información
        info_frame = tk.Frame(main_frame, bg='#2d2d2d', relief='raised', bd=2)
        info_frame.pack(side='right', fill='both', expand=True)
        
        tk.Label(
            info_frame,
            text=self.config['info_titulo'],
            font=("Arial", 16, "bold"),
            bg='#2d2d2d',
            fg=self.config['color_activo']
        ).pack(pady=20)
        
        # Crear TODOS los campos posibles
        # Se mostrarán/ocultarán dinámicamente según el nivel del estudiante
        
        # ID Estudiante (siempre visible)
        self.crear_campo(info_frame, 'ID Estudiante:', 'id')
        
        # Nombre (siempre visible)
        self.crear_campo(info_frame, 'Nombre Completo:', 'nombre')
        
        # Nivel Educativo (siempre visible)
        self.crear_campo(info_frame, 'Nivel Educativo:', 'nivel')
        
        # Carrera (solo para Licenciatura/Maestría)
        self.crear_campo(info_frame, 'Carrera:', 'carrera')
        
        # Grupo (solo para Bachillerato)
        self.crear_campo(info_frame, 'Grupo:', 'grupo')
        
        # Turno (solo para Bachillerato)
        self.crear_campo(info_frame, 'Turno:', 'turno')
        
        # Acceso Registrado (siempre visible)
        self.crear_campo(info_frame, 'Acceso Registrado:', 'acceso')
        
        # Label de bloqueo
        self.bloqueo_label = tk.Label(
            info_frame,
            text="",
            font=("Arial", 16, "bold"),
            bg='#2d2d2d',
            fg='#FF0000'
        )
        self.bloqueo_label.pack(pady=10)
        
        # Mensaje de soporte (oculto por defecto)
        self.mensaje_soporte_frame = tk.Frame(self.root, bg='#1e1e1e')
        # No hacer pack todavía, se mostrará cuando sea necesario
        
        self.mensaje_soporte_label = tk.Label(
            self.mensaje_soporte_frame,
            text="Para soporte o modificaciones de la plataforma, favor de comunicarse con quien realizó el software, el Ing. EBG.",
            font=("Arial", 14, "bold"),
            bg='#1e1e1e',
            fg='#FFC107',
            wraplength=1200,
            justify='center'
        )
        self.mensaje_soporte_label.pack(pady=15)
        
        # Log de accesos (siempre visible)
        self.create_log_frame()
        
        # Frame de debug
        debug_frame = tk.Frame(self.root, bg='#1e1e1e')
        debug_frame.pack(fill='x', padx=20, pady=10)
        
        tk.Label(
            debug_frame,
            text="Debug:",
            font=("Arial", 10),
            bg='#1e1e1e',
            fg='#888888'
        ).pack(side='left')
        
        tk.Label(
            debug_frame,
            textvariable=self.debug_var,
            font=("Arial", 10),
            bg='#1e1e1e',
            fg='#888888'
        ).pack(side='left', padx=10)
    
    def crear_campo(self, parent, label_text, campo_id):
        """
        Crear un campo de información con label y valor
        Guarda referencias para mostrar/ocultar dinámicamente
        """
        field_frame = tk.Frame(parent, bg='#2d2d2d')
        field_frame.pack(fill='x', padx=20, pady=5)
        
        tk.Label(
            field_frame,
            text=label_text,
            font=("Arial", 14, "bold"),
            bg='#2d2d2d',
            fg='#ffffff',
            anchor='w'
        ).pack(fill='x')
        
        label_valor = tk.Label(
            field_frame,
            textvariable=self.campos_vars[campo_id],
            font=("Arial", 18),
            bg='#2d2d2d',
            fg=self.config['color_activo'],
            anchor='w',
            wraplength=400,
            justify='left'
        )
        label_valor.pack(fill='x', pady=(5, 0))
        
        # Guardar referencias
        self.info_labels[campo_id] = label_valor
        self.info_frames[campo_id] = field_frame
    
    def create_log_frame(self):
        """Crear frame de log de accesos"""
        log_frame = tk.LabelFrame(
            self.root,
            text="Últimos Accesos - Todos los Niveles",
            font=("Arial", 12, "bold"),
            bg='#1e1e1e',
            fg='#ffffff'
        )
        log_frame.pack(fill='x', padx=20, pady=10)
        
        # Columnas para todos los niveles
        columns = ('Hora', 'ID', 'Nombre', 'Nivel', 'Info')
        column_widths = {
            'Hora': 150, 
            'ID': 100, 
            'Nombre': 200, 
            'Nivel': 120,
            'Info': 180  # Carrera o Grupo
        }
        
        self.log_tree = ttk.Treeview(log_frame, columns=columns, show='headings', height=6)
        
        for col in columns:
            self.log_tree.heading(col, text=col)
            self.log_tree.column(col, width=column_widths.get(col, 100))
        
        log_scrollbar = ttk.Scrollbar(log_frame, orient='vertical', command=self.log_tree.yview)
        self.log_tree.configure(yscrollcommand=log_scrollbar.set)
        
        self.log_tree.pack(side='left', fill='both', expand=True, padx=10, pady=10)
        log_scrollbar.pack(side='right', fill='y', pady=10)
        
        # Configurar tags para colorear filas según el nivel (50% opacidad)
        self.log_tree.tag_configure('BAC', background='#EAD4A9', foreground='#000000')  # Bachillerato - dorado 50%
        self.log_tree.tag_configure('LIC', background='#DEACA7', foreground='#000000')  # Licenciatura - coral 50%
        self.log_tree.tag_configure('MAE', background='#B7A9B8', foreground='#000000')  # Maestría - morado 50%
        self.log_tree.tag_configure('DEFAULT', background='#9F9F9F', foreground='#000000')  # Default - gris 50%
        
        # Cargar accesos iniciales
        self.cargar_log_accesos()
    
    def create_default_image(self, color='#404040'):
        """Crear imagen por defecto con fondo de color y texto"""
        # Crear imagen con fondo de color y texto
        img = Image.new('RGB', (400, 400), color=color)
        draw = ImageDraw.Draw(img)
        
        # Dibujar texto "SIN FOTO" en el centro
        texto = "SIN FOTO"
        try:
            # Intentar usar una fuente del sistema
            font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 40)
        except:
            # Si no está disponible, usar fuente por defecto
            font = ImageFont.load_default()
        
        # Calcular posición central del texto
        bbox = draw.textbbox((0, 0), texto, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (400 - text_width) // 2
        y = (400 - text_height) // 2
        
        # Dibujar texto en blanco
        draw.text((x, y), texto, fill='white', font=font)
        
        return ImageTk.PhotoImage(img)
    
    def cambiar_color_foto_frame(self, color):
        """Cambiar el color del frame de foto y la imagen por defecto"""
        # Si es el color por defecto (gris), usar blanco para que se vea el logo
        if color == '#404040':
            bg_color = '#ffffff'
            fg_color = '#000000'
        else:
            bg_color = color
            # Texto blanco para colores oscuros, negro para claros
            fg_color = '#ffffff' if color in ['#BD5A50', '#6F5371'] else '#000000'
        
        self.foto_frame.config(bg=bg_color)
        self.foto_titulo_label.config(bg=bg_color, fg=fg_color)
        self.foto_label.config(bg=bg_color)
        # Crear nueva imagen con el color y actualizarla en el label
        self.foto_default = self.create_default_image(color)
        self.foto_label.config(image=self.foto_default)
    
    def debug_print(self, mensaje):
        """Mostrar mensaje de debug"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        debug_msg = f"[{timestamp}] {mensaje}"
        self.debug_var.set(debug_msg)
        print(debug_msg)
    
    def start_nfc_reader(self):
        """Iniciar thread para lectura NFC"""
        nfc_thread = threading.Thread(target=self.read_nfc, daemon=True)
        nfc_thread.start()
    
    def read_nfc(self):
        """Leer datos NFC desde stdin"""
        while True:
            try:
                line = sys.stdin.readline()
                if line:
                    self.nfc_queue.put(line.strip())
            except:
                pass
    
    def check_nfc_queue(self):
        """Verificar queue de NFC"""
        try:
            while not self.nfc_queue.empty():
                nfc_raw = self.nfc_queue.get_nowait()
                if nfc_raw:
                    nfc_data = self.convertir_nfc_formatos(nfc_raw)
                    self.procesar_nfc(nfc_data)
        except queue.Empty:
            pass
        
        self.root.after(100, self.check_nfc_queue)
    
    def convertir_nfc_formatos(self, raw_data):
        """Convertir NFC a múltiples formatos"""
        try:
            decimal = raw_data.strip()
            
            # Hex Big Endian
            try:
                hex_be = hex(int(decimal))[2:].upper().zfill(8)
            except:
                hex_be = decimal
            
            # Hex Little Endian
            try:
                bytes_hex = [hex_be[i:i+2] for i in range(0, len(hex_be), 2)]
                hex_le = ''.join(reversed(bytes_hex))
            except:
                hex_le = decimal
            
            return {
                'decimal': decimal,
                'hex_be': hex_be,
                'hex_le': hex_le,
                'raw': raw_data
            }
        except:
            return {
                'decimal': raw_data,
                'hex_be': raw_data,
                'hex_le': raw_data,
                'raw': raw_data
            }
    
    def procesar_nfc_manual(self):
        """Procesar entrada manual de NFC"""
        nfc_raw = self.nfc_manual_var.get().strip()
        if nfc_raw:
            self.debug_print(f"Procesando NFC manual: {nfc_raw}")
            nfc_data = self.convertir_nfc_formatos(nfc_raw)
            self.procesar_nfc(nfc_data)
            self.nfc_manual_var.set("")
    
    def procesar_nfc(self, nfc_data):
        """Procesar datos NFC y buscar estudiante"""
        self.estado_var.set("Procesando tarjeta NFC...")
        
        formatos_a_probar = [
            nfc_data['decimal'],
            nfc_data['hex_be'],
            nfc_data['hex_le'],
            nfc_data['raw']
        ]
        
        estudiante_encontrado = None
        
        try:
            conn = psycopg2.connect(**POSTGRES_CONFIG)
            cursor = conn.cursor()
            
            for formato in formatos_a_probar:
                cursor.execute(self.config['query_select'], (str(formato),))
                estudiante_encontrado = cursor.fetchone()
                
                if estudiante_encontrado:
                    print(f"Estudiante encontrado con formato: {formato}")
                    break
            
            if estudiante_encontrado:
                self.mostrar_estudiante(estudiante_encontrado, nfc_data, cursor)
                conn.commit()
            else:
                self.estado_var.set(self.config['mensaje_no_encontrado'])
                self.limpiar_informacion()
                print(f"[NFC NO ENCONTRADO] {nfc_data['raw']}")
                print(f"  Formatos probados: {formatos_a_probar}")
            
        except psycopg2.Error as e:
            self.estado_var.set(f"Error de BD: {e}")
            print(f"Error de base de datos: {e}")
        finally:
            try:
                conn.close()
            except:
                pass
    
    def mostrar_estudiante(self, estudiante, nfc_data, cursor=None):
        """Mostrar información del estudiante"""
        # Desempaquetar TODOS los campos de la query unificada
        id_est, nombre, nivel_educativo, nivel_codigo, carrera, grupo, turno, activo = estudiante
        
        # Guardar nivel actual
        self.nivel_actual = nivel_codigo
        
        # Usuario especial (cualquiera de la lista)
        es_usuario_especial = str(id_est) in self.config['usuarios_especiales']
        
        if es_usuario_especial:
            self.usuario_bloqueado = False
            activo_efectivo = True
            self.debug_print(f"Usuario especial detectado: {id_est} - Acceso siempre permitido")
        else:
            self.usuario_bloqueado = not activo
            activo_efectivo = activo
        
        # Cancelar timer anterior
        if self.timer_limpieza:
            self.root.after_cancel(self.timer_limpieza)
        
        # Actualizar campos comunes
        self.campos_vars['id'].set(id_est or "")
        self.campos_vars['nombre'].set(nombre or "")
        self.campos_vars['nivel'].set(nivel_educativo or "")
        
        # Mostrar/ocultar campos según el nivel y cambiar color del frame
        if nivel_codigo == 'BAC':
            # Bachillerato: mostrar grupo y turno, ocultar carrera
            self.campos_vars['grupo'].set(grupo or "")
            self.campos_vars['turno'].set(turno or "")
            self.campos_vars['carrera'].set("")
            
            self.info_frames['grupo'].pack(fill='x', padx=20, pady=10)
            self.info_frames['turno'].pack(fill='x', padx=20, pady=10)
            self.info_frames['carrera'].pack_forget()
            
            # Cambiar a color de Bachillerato
            self.cambiar_color_foto_frame('#D4A953')
            
        elif nivel_codigo == 'LIC':
            # Licenciatura: mostrar carrera, ocultar grupo y turno
            self.campos_vars['carrera'].set(carrera or "")
            self.campos_vars['grupo'].set("")
            self.campos_vars['turno'].set("")
            
            self.info_frames['carrera'].pack(fill='x', padx=20, pady=10)
            self.info_frames['grupo'].pack_forget()
            self.info_frames['turno'].pack_forget()
            
            # Cambiar a color de Universidad
            self.cambiar_color_foto_frame('#BD5A50')
            
        elif nivel_codigo == 'MAE':
            # Maestría: mostrar carrera, ocultar grupo y turno
            self.campos_vars['carrera'].set(carrera or "")
            self.campos_vars['grupo'].set("")
            self.campos_vars['turno'].set("")
            
            self.info_frames['carrera'].pack(fill='x', padx=20, pady=10)
            self.info_frames['grupo'].pack_forget()
            self.info_frames['turno'].pack_forget()
            
            # Cambiar a color de Maestría
            self.cambiar_color_foto_frame('#6F5371')
        else:
            # Nivel desconocido: mostrar carrera por defecto
            self.campos_vars['carrera'].set(carrera or "")
            self.campos_vars['grupo'].set("")
            self.campos_vars['turno'].set("")
            
            self.info_frames['carrera'].pack(fill='x', padx=20, pady=10)
            self.info_frames['grupo'].pack_forget()
            self.info_frames['turno'].pack_forget()
        
        if self.usuario_bloqueado:
            # Usuario bloqueado
            self.campos_vars['acceso'].set("ACCESO DENEGADO")
            self.bloqueo_label.config(text="Presentarse a coordinación administrativa urgentemente")
            self.estado_var.set(f"Usuario bloqueado: {nombre}")
            
            # Cambiar a rojo
            for label in self.info_labels.values():
                label.config(fg='#FF0000')
            
            self.cargar_foto_bloqueo()
            self.debug_print(f"Acceso denegado - Usuario bloqueado: {id_est}")
        
        else:
            # Usuario activo
            fecha_hora = datetime.now().strftime('%H:%M:%S')
            self.campos_vars['acceso'].set(f"Entrada registrada a las {fecha_hora}")
            self.bloqueo_label.config(text="")
            
            if es_usuario_especial:
                self.estado_var.set(f"Usuario administrador: {nombre}")
            else:
                self.estado_var.set(f"Acceso autorizado - {nombre}")
            
            # Restaurar color normal
            for label in self.info_labels.values():
                label.config(fg=self.config['color_activo'])
            
            self.cargar_foto_estudiante(id_est)
            
            # Registrar acceso
            if cursor:
                try:
                    self.registrar_acceso_directo(cursor, id_est)
                    self.debug_print("Acceso registrado correctamente")
                    self.cargar_log_accesos()
                except psycopg2.Error as e:
                    self.debug_print(f"Error al registrar acceso: {str(e)}")
        
        # Programar limpieza automática
        self.timer_limpieza = self.root.after(10000, self.limpiar_informacion_automatica)
    
    def registrar_acceso_directo(self, cursor, id_persona):
        """Registrar acceso en la base de datos"""
        query = """
        INSERT INTO accesos (id_persona, tipo_acceso, fecha_hora)
        VALUES (%s, 'ENTRADA', CURRENT_TIMESTAMP)
        """
        cursor.execute(query, (id_persona,))
        
        # Incrementar contador de accesos
        self.contador_accesos += 1
        
        # Mostrar mensaje de soporte cada 50 accesos
        if self.contador_accesos % 50 == 0:
            self.mostrar_mensaje_soporte()
    
    def cargar_foto_estudiante(self, id_persona):
        """Cargar foto del estudiante"""
        rutas_fotos = self.get_foto_paths()
        
        for ruta_base in rutas_fotos:
            try:
                if not os.path.exists(ruta_base):
                    continue
                
                # Buscar archivo con el ID
                for archivo in os.listdir(ruta_base):
                    if archivo.startswith(str(id_persona)) and archivo.lower().endswith(('.jpg', '.jpeg', '.png')):
                        ruta_foto = os.path.join(ruta_base, archivo)
                        
                        img = Image.open(ruta_foto)
                        img = img.resize((400, 400), Image.Resampling.LANCZOS)
                        self.foto_actual = ImageTk.PhotoImage(img)
                        self.foto_label.config(image=self.foto_actual)
                        
                        self.debug_print(f"Foto cargada: {archivo}")
                        return
            except Exception as e:
                continue
        
        # Si no se encuentra, usar default
        self.foto_label.config(image=self.foto_default)
        self.debug_print("Foto no encontrada - usando imagen por defecto")
    
    def cargar_foto_bloqueo(self):
        """Cargar foto de bloqueo"""
        rutas_fotos = self.get_foto_paths()
        nombres_archivo = ["bloqueo-usuario.jpg", "bloqueo-usuario.png", "bloqueo-usuario.jpeg"]
        
        for ruta_base in rutas_fotos:
            try:
                if not os.path.exists(ruta_base):
                    continue
                
                for nombre_archivo in nombres_archivo:
                    ruta_foto = os.path.join(ruta_base, nombre_archivo)
                    
                    if os.path.exists(ruta_foto):
                        img = Image.open(ruta_foto)
                        img = img.resize((400, 400), Image.Resampling.LANCZOS)
                        self.foto_actual = ImageTk.PhotoImage(img)
                        self.foto_label.config(image=self.foto_actual)
                        self.debug_print("Foto de bloqueo cargada")
                        return
            except Exception as e:
                continue
        
        # Usar imagen default
        self.foto_label.config(image=self.foto_default)
    
    def cargar_log_accesos(self):
        """Cargar últimos accesos en el log (todos los niveles)"""
        try:
            # Limpiar tree
            for item in self.log_tree.get_children():
                self.log_tree.delete(item)
            
            conn = psycopg2.connect(**POSTGRES_CONFIG)
            cursor = conn.cursor()
            
            # Query unificada para todos los niveles
            query = """
            SELECT 
                a.fecha_hora,
                p.id_persona,
                p.nombre,
                ne.nombre as nivel,
                COALESCE(c.nombre, p.grupo, '-') as info_extra,
                ne.codigo
            FROM accesos a
            JOIN personas p ON a.id_persona = p.id_persona
            LEFT JOIN niveles_educativos ne ON p.nivel_educativo_id = ne.id
            LEFT JOIN carreras c ON p.carrera_id = c.id
            ORDER BY a.fecha_hora DESC
            LIMIT 20
            """
            
            cursor.execute(query)
            accesos = cursor.fetchall()
            
            for acceso in accesos:
                fecha_hora = acceso[0].strftime('%d/%m/%Y %H:%M:%S')
                nivel_codigo = acceso[5] if acceso[5] else 'DEFAULT'  # Obtener código del nivel
                
                # Valores para mostrar (sin el código interno)
                valores = (fecha_hora,) + acceso[1:5]
                
                # Insertar con tag según el nivel
                self.log_tree.insert('', 'end', values=valores, tags=(nivel_codigo,))
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            self.debug_print(f"Error cargando log: {e}")
    
    def mostrar_mensaje_soporte(self):
        """Mostrar mensaje de soporte por 7 segundos"""
        # Cancelar timer anterior si existe
        if self.timer_mensaje_soporte:
            self.root.after_cancel(self.timer_mensaje_soporte)
        
        # Mostrar el frame del mensaje
        self.mensaje_soporte_frame.pack(fill='x', padx=20, pady=10, before=self.log_tree.master)
        
        # Programar ocultar después de 7 segundos
        self.timer_mensaje_soporte = self.root.after(7000, self.ocultar_mensaje_soporte)
        
        self.debug_print(f"Mensaje de soporte mostrado (acceso #{self.contador_accesos})")
    
    def ocultar_mensaje_soporte(self):
        """Ocultar mensaje de soporte"""
        self.mensaje_soporte_frame.pack_forget()
        self.timer_mensaje_soporte = None
    
    def limpiar_informacion(self):
        """Limpiar información de la interfaz y resetear color a gris"""
        for var in self.campos_vars.values():
            var.set("")
        
        self.bloqueo_label.config(text="")
        
        # Resetear a color gris por defecto
        self.cambiar_color_foto_frame('#404040')
        self.foto_label.config(image=self.foto_default)
        
        self.usuario_bloqueado = False
        
        for label in self.info_labels.values():
            label.config(fg=self.config['color_activo'])
    
    def limpiar_informacion_automatica(self):
        """Limpieza automática con mensaje"""
        self.limpiar_informacion()
        self.estado_var.set("Esperando tarjeta NFC...")
        self.debug_print("Interfaz limpiada automáticamente")


# ==============================================
# FUNCIÓN MAIN
# ==============================================

def main():
    """Función principal - Interfaz unificada para todos los niveles"""
    print("\n" + "="*60)
    print("Sistema de Control de Acceso Campus - TODOS LOS NIVELES")
    print("Detecta automáticamente: Bachillerato / Licenciatura / Maestría")
    print("="*60 + "\n")
    
    root = tk.Tk()
    app = AccesoCampusUnificadoApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
