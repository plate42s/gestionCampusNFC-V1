from tkinter import ttk, messagebox
import tkinter as tk
import queue
import threading
import sys
import os
from datetime import datetime
from PIL import Image, ImageTk
import psycopg2
from psycopg2 import sql
from config_postgres import POSTGRES_CONFIG

class AccesoCampusBachilleratoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Control de Acceso Campus - Bachillerato By Servicio Social")
        
        # Configurar ventana maximizada
        self.root.state('zoomed')  # Maximizar en Windows
        self.root.configure(bg='#1e1e1e')

            # Configurar icono de la ventana
        try:
            self.root.iconbitmap('Sgc.ico')
        except:
            pass 
        
        # Cola para comunicación entre hilos
        self.nfc_queue = queue.Queue()
        
        # Variables
        self.estado_var = tk.StringVar(value="Esperando tarjeta NFC...")
        self.id_var = tk.StringVar(value="")
        self.nombre_var = tk.StringVar(value="")
        self.grupo_var = tk.StringVar(value="")
        self.turno_var = tk.StringVar(value="")
        self.acceso_var = tk.StringVar(value="")
        self.nfc_manual_var = tk.StringVar()  # Para entrada manual
        self.debug_var = tk.StringVar(value="Sistema iniciado correctamente")  # Para mostrar debug
        self.usuario_bloqueado = False  # Para controlar el estado de bloqueo del usuario
        
        # Imagen por defecto
        self.foto_default = None
        self.foto_actual = None
        
        # Variable para controlar el timer de limpieza
        self.timer_limpieza = None
        
        # Variables para controlar los labels de información (para cambiar colores)
        self.info_labels = {}
        
        # Verificar conexión 
        self.test_postgres_connection()
        
        self.create_widgets()
        self.start_nfc_reader()
        self.check_nfc_queue()
        
    def test_postgres_connection(self):
        """Verificar conexión """
        try:
            conn = psycopg2.connect(**POSTGRES_CONFIG)
            conn.close()
            print("✓ Conexión exitosa ")
        except Exception as e:
            messagebox.showerror("Error de Conexión", 
                               f"No se puede conectar:\n{e}\n\nVerifique config_postgres.py")
            sys.exit(1)
        
    def get_foto_paths(self):
        """
        Obtener rutas posibles donde buscar las fotos
        Retorna lista de rutas en orden de prioridad
        """
        rutas = []
        
        # 1. Carpeta fotos relativa al ejecutable/script
        if hasattr(sys, '_MEIPASS'):
            # Es ejecutable PyInstaller - buscar en directorio del ejecutable
            exe_dir = os.path.dirname(sys.executable)
            rutas.append(os.path.join(exe_dir, "fotos"))
            print(f"Modo ejecutable detectado. Directorio exe: {exe_dir}")
        else:
            # Es script normal
            script_dir = os.path.dirname(os.path.abspath(__file__))
            rutas.append(os.path.join(script_dir, "fotos"))
            print(f"Modo script detectado. Directorio script: {script_dir}")
        
        # 2. Carpeta fotos en el directorio actual de trabajo
        rutas.append(os.path.join(os.getcwd(), "fotos"))
        
        # 3. Carpeta fotos relativa al directorio actual
        rutas.append("fotos")
        
        # 4. Carpeta en Documents del usuario
        try:
            documents_path = os.path.join(os.path.expanduser("~"), "Documents", "AccesoCampus", "fotos")
            rutas.append(documents_path)
        except:
            pass
        
        # 5. Carpeta en Desktop del usuario (por si la pusieron ahí)
        try:
            desktop_path = os.path.join(os.path.expanduser("~"), "Desktop", "AccesoCampus", "fotos")
            rutas.append(desktop_path)
        except:
            pass
        
        # 6. Buscar en subdirectorios del ejecutable
        if hasattr(sys, '_MEIPASS'):
            try:
                exe_dir = os.path.dirname(sys.executable)
                # Buscar carpetas que contengan "foto" en el nombre
                for item in os.listdir(exe_dir):
                    item_path = os.path.join(exe_dir, item)
                    if os.path.isdir(item_path) and "foto" in item.lower():
                        rutas.append(item_path)
            except:
                pass
        
        # Eliminar duplicados manteniendo el orden
        rutas_unicas = []
        for ruta in rutas:
            ruta_abs = os.path.abspath(ruta)
            if ruta_abs not in rutas_unicas:
                rutas_unicas.append(ruta_abs)
        
        return rutas_unicas
        
    def create_widgets(self):
        # Título principal
        title_frame = tk.Frame(self.root, bg='#1e1e1e')
        title_frame.pack(fill='x', padx=20, pady=10)
        
        tk.Label(
            title_frame,
            text="CONTROL DE ACCESO CAMPUS - BACHILLERATO BY SERVICIO SOCIAL",
            font=("Arial", 22, "bold"),
            bg='#1e1e1e',
            fg='#4CAF50'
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
        
        estado_label = tk.Label(
            estado_frame,
            textvariable=self.estado_var,
            font=("Arial", 14),
            bg='#2d2d2d',
            fg='#FFC107'
        )
        estado_label.pack(side='left', padx=10, pady=10)
        
        # Frame para entrada manual de NFC
        nfc_input_frame = tk.Frame(estado_frame, bg='#2d2d2d')
        nfc_input_frame.pack(side='right', padx=10, pady=10)
        
        self.nfc_manual_var = tk.StringVar()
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
        
        # Bind Enter key para procesar automáticamente
        self.nfc_entry.bind('<Return>', lambda e: self.procesar_nfc_manual())
        
        # Establecer foco en el campo de entrada NFC
        self.nfc_entry.focus_set()
        
        # Frame principal para información del estudiante
        main_frame = tk.Frame(self.root, bg='#1e1e1e')
        main_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Frame izquierdo para foto
        foto_frame = tk.Frame(main_frame, bg='#2d2d2d', relief='raised', bd=2)
        foto_frame.pack(side='left', fill='y', padx=(0, 10))
        
        tk.Label(
            foto_frame,
            text="FOTO",
            font=("Arial", 12, "bold"),
            bg='#2d2d2d',
            fg='#ffffff'
        ).pack(pady=10)
        
        # Crear imagen por defecto
        self.create_default_image()
        
        self.foto_label = tk.Label(
            foto_frame,
            image=self.foto_default,
            bg='#2d2d2d',
            width=400,
            height=400
        )
        self.foto_label.pack(padx=20, pady=20)
        
        # Frame derecho para información
        info_frame = tk.Frame(main_frame, bg='#2d2d2d', relief='raised', bd=2)
        info_frame.pack(side='right', fill='both', expand=True)
        
        tk.Label(
            info_frame,
            text="INFORMACIÓN DEL ESTUDIANTE",
            font=("Arial", 16, "bold"),
            bg='#2d2d2d',
            fg='#4CAF50'
        ).pack(pady=20)
        
        # Campos de información
        campos = [
            ("ID Estudiante:", self.id_var),
            ("Nombre Completo:", self.nombre_var),
            ("Grupo:", self.grupo_var),
            ("Turno:", self.turno_var),
            ("Acceso Registrado:", self.acceso_var)
        ]
        
        for label_text, var in campos:
            campo_frame = tk.Frame(info_frame, bg='#2d2d2d')
            campo_frame.pack(fill='x', padx=20, pady=8)
            
            tk.Label(
                campo_frame,
                text=label_text,
                font=("Arial", 12, "bold"),
                bg='#2d2d2d',
                fg='#ffffff',
                anchor='w'
            ).pack(fill='x')
            
            label_valor = tk.Label(
                campo_frame,
                textvariable=var,
                font=("Arial", 14),
                bg='#2d2d2d',
                fg='#2196F3',
                anchor='w',
                wraplength=400
            )
            label_valor.pack(fill='x', padx=20)
            
            # Guardar referencia al label de valor para poder cambiar su color
            self.info_labels[label_text] = label_valor
        
        # Label especial para mostrar "USUARIO BLOQUEADO"
        self.bloqueo_label = tk.Label(
            info_frame,
            text="",
            font=("Arial", 16, "bold"),
            bg='#2d2d2d',
            fg='#FF0000'
        )
        self.bloqueo_label.pack(pady=10)
        
        # Frame inferior para log de accesos
        log_frame = tk.LabelFrame(
            self.root,
            text="Últimos Accesos",
            font=("Arial", 12, "bold"),
            bg='#1e1e1e',
            fg='#ffffff'
        )
        log_frame.pack(fill='x', padx=20, pady=10)
        
        # Crear Treeview para log
        columns = ('Hora', 'ID Estudiante', 'Nombre', 'Grupo', 'Turno')
        self.log_tree = ttk.Treeview(log_frame, columns=columns, show='headings', height=6)
        
        # Configurar columnas
        column_widths = {'Hora': 150, 'ID Estudiante': 100, 'Nombre': 200, 'Grupo': 100, 'Turno': 120}
        for col in columns:
            self.log_tree.heading(col, text=col)
            self.log_tree.column(col, width=column_widths.get(col, 100))
        
        # Scrollbar para el log
        log_scrollbar = ttk.Scrollbar(log_frame, orient='vertical', command=self.log_tree.yview)
        self.log_tree.configure(yscrollcommand=log_scrollbar.set)
        
        self.log_tree.pack(side='left', fill='both', expand=True, padx=10, pady=10)
        log_scrollbar.pack(side='right', fill='y', pady=10)
        
        # Frame para información de debug (en la parte inferior)
        debug_frame = tk.Frame(self.root, bg='#1e1e1e')
        debug_frame.pack(fill='x', padx=20, pady=5)
        
        tk.Label(
            debug_frame,
            text="Debug:",
            font=("Arial", 10, "bold"),
            bg='#1e1e1e',
            fg='#888888'
        ).pack(side='left')
        
        debug_label = tk.Label(
            debug_frame,
            textvariable=self.debug_var,
            font=("Arial", 10),
            bg='#1e1e1e',
            fg='#CCCCCC',
            wraplength=800,
            justify='left'
        )
        debug_label.pack(side='left', padx=10)
        
        # Cargar log inicial
        self.cargar_log_accesos()
    
    def debug_print(self, mensaje):
        """Mostrar mensaje de debug en la interfaz"""
        try:
            self.debug_var.set(mensaje)
            self.root.update_idletasks()
            print(mensaje)  # También mantener en consola para desarrollo
        except:
            print(mensaje)  # Fallback a print normal
    
    def create_default_image(self):
        """Crear imagen por defecto"""
        # Crear una imagen más atractiva por defecto con tamaño 400x400
        img = Image.new('RGB', (400, 400), color='#404040')
        
        # Intentar agregar texto (opcional, puede fallar si no hay fuentes)
        try:
            from PIL import ImageDraw, ImageFont
            draw = ImageDraw.Draw(img)
            
            # Texto centrado
            text = "SIN FOTO"
            
            # Usar fuente por defecto
            try:
                font = ImageFont.truetype("arial.ttf", 36)
            except:
                font = ImageFont.load_default()
            
            # Calcular posición centrada
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            x = (400 - text_width) // 2
            y = (400 - text_height) // 2
            
            draw.text((x, y), text, fill='#CCCCCC', font=font)
            
        except Exception as e:
            print(f"Info: No se pudo agregar texto a imagen por defecto: {e}")
        
        self.foto_default = ImageTk.PhotoImage(img)
    
    def posibles_hex(self, des):
        """
        Convierte salida decimal a hex (copiado de nfc-read.py)
        """
        try:
            v = int(des)
        except ValueError:
            return None
        ancho = 8 if v <= 0xFFFFFFFF else 12
        hex_be = f"{v:0{ancho}X}"
        hex_le = "".join(reversed([hex_be[i:i+2] for i in range(0, len(hex_be), 2)]))
        return hex_be, hex_le
    
    def nfc_reader_thread(self):
        """Hilo para leer datos NFC desde stdin"""
        try:
            while True:
                line = sys.stdin.readline().strip()
                if line:
                    self.nfc_queue.put({'raw': line, 'timestamp': datetime.now()})
                    
        except Exception as e:
            self.nfc_queue.put({'error': str(e)})
    
    def start_nfc_reader(self):
        """Iniciar el hilo del lector NFC solo si no es ejecutable"""
        # Detectar si estamos ejecutando como script o ejecutable
        if hasattr(sys, '_MEIPASS'):
            # Es un ejecutable PyInstaller, no iniciar lector automático
            print("Modo ejecutable: usar entrada manual de NFC")
            self.estado_var.set("Modo ejecutable - Usar entrada manual")
        else:
            # Es script normal, iniciar lector NFC
            self.nfc_thread = threading.Thread(target=self.nfc_reader_thread, daemon=True)
            self.nfc_thread.start()
    
    def procesar_nfc_manual(self):
        """Procesar ID NFC ingresado manualmente"""
        id_nfc = self.nfc_manual_var.get().strip()
        
        if not id_nfc:
            messagebox.showwarning("Advertencia", "Por favor ingrese un ID NFC")
            self.nfc_entry.focus_set()  # Mantener foco después de advertencia
            return
        
        # Simular datos NFC como si viniera del lector
        conv = self.posibles_hex(id_nfc)
        if conv:
            hex_be, hex_le = conv
            nfc_data = {
                'decimal': id_nfc,
                'hex_be': hex_be,
                'hex_le': hex_le,
                'raw': id_nfc
            }
            
            self.procesar_nfc(nfc_data)
            self.nfc_manual_var.set("")  # Limpiar campo
            self.nfc_entry.focus_set()  # Mantener foco después de procesar
        else:
            # Intentar buscar directamente sin conversión hex
            nfc_data = {
                'decimal': id_nfc,
                'hex_be': id_nfc,
                'hex_le': id_nfc,
                'raw': id_nfc
            }
            self.procesar_nfc(nfc_data)
            self.nfc_manual_var.set("")  # Limpiar campo
            self.nfc_entry.focus_set()  # Mantener foco después de procesar
    
    def check_nfc_queue(self):
        """Verificar la cola de datos NFC"""
        try:
            while True:
                data = self.nfc_queue.get_nowait()
                if 'error' in data:
                    self.estado_var.set(f"Error NFC: {data['error']}")
                else:
                    # Procesar dato NFC
                    conv = self.posibles_hex(data['raw'])
                    if conv:
                        hex_be, hex_le = conv
                        nfc_data = {
                            'decimal': data['raw'],
                            'hex_be': hex_be,
                            'hex_le': hex_le,
                            'raw': data['raw']
                        }
                    else:
                        nfc_data = {
                            'decimal': data['raw'],
                            'hex_be': data['raw'],
                            'hex_le': data['raw'],
                            'raw': data['raw']
                        }
                    
                    self.procesar_nfc(nfc_data)
                    
        except queue.Empty:
            pass
        
        # Verificar nuevamente después de 100ms
        self.root.after(100, self.check_nfc_queue)
    
    def procesar_nfc(self, nfc_data):
        """Procesar datos NFC y buscar estudiante en"""
        self.estado_var.set("Procesando tarjeta NFC...")
        
        # Probar con diferentes formatos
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
                # Buscar estudiante de bachillerato 
                query = """
                SELECT 
                    p.id_persona,
                    p.nombre,
                    p.grupo,
                    mt.valor as turno,
                    p.activo
                FROM personas p
                LEFT JOIN modalidades_turnos mt ON p.modalidad_turno_id = mt.id
                LEFT JOIN niveles_educativos ne ON p.nivel_educativo_id = ne.id
                WHERE p.nfc_id = %s 
                    AND ne.codigo = 'BAC'
                LIMIT 1
                """
                
                cursor.execute(query, (str(formato),))
                estudiante_encontrado = cursor.fetchone()
                
                if estudiante_encontrado:
                    print(f"Estudiante encontrado con formato: {formato}")
                    break
            
            if estudiante_encontrado:
                self.mostrar_estudiante(estudiante_encontrado, nfc_data, cursor)
                conn.commit()
            else:
                self.estado_var.set("Tarjeta NFC no registrada o no es de bachillerato")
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
        """Mostrar información del estudiante en la interfaz"""
        id_est, nombre, grupo, turno, activo = estudiante
        
       
        es_usuario_especial = str(id_est) == '000111111'
        
        # Verificar si el usuario está bloqueado (excepto usuario especial)
        if es_usuario_especial:
            self.usuario_bloqueado = False  # Siempre activo para usuario especial
            activo_efectivo = True  # Forzar como activo
            self.debug_print(f"Usuario especial detectado: {id_est} - Acceso siempre permitido")
        else:
            self.usuario_bloqueado = not activo
            activo_efectivo = activo
        
        # Cancelar timer anterior si existe
        if self.timer_limpieza:
            self.root.after_cancel(self.timer_limpieza)
        
        # Actualizar información en la interfaz
        self.id_var.set(id_est or "")
        self.nombre_var.set(nombre or "")
        self.grupo_var.set(grupo or "")
        self.turno_var.set(turno or "")
        
        if self.usuario_bloqueado:
            # Usuario bloqueado - mostrar información en rojo
            self.acceso_var.set("ACCESO DENEGADO")
            self.bloqueo_label.config(text="Presentarse a coordinación administrativa urgentemente")
            self.estado_var.set(f"Usuario bloqueado: {nombre}")
            
            # Cambiar colores a rojo para todos los labels de información
            for label in self.info_labels.values():
                label.config(fg='#FF0000')
            
            # Cargar foto de bloqueo
            self.cargar_foto_bloqueo()
            
            self.debug_print(f"Acceso denegado - Usuario bloqueado: {id_est}")
            # NO registrar acceso para usuarios bloqueados
            
        else:
            # Usuario activo - comportamiento normal (incluye usuario especial)
            fecha_hora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            self.acceso_var.set(fecha_hora)
            self.bloqueo_label.config(text="")
            
            if es_usuario_especial:
                self.estado_var.set(f"Usuario administrador: {nombre}")
            else:
                self.estado_var.set(f"Acceso autorizado - {nombre}")
            
            # Restaurar colores normales (azul) para todos los labels de información
            for label in self.info_labels.values():
                label.config(fg='#2196F3')
            
            # Cargar foto del estudiante
            self.cargar_foto_estudiante(id_est)
            
            # Registrar acceso en la base de datos solo si el cursor está disponible
            if cursor:
                self.debug_print(f"Intentando registrar acceso para: {id_est}")
                try:
                    self.registrar_acceso_directo(cursor, id_est)
                    self.debug_print("Acceso registrado correctamente")
                    # Recargar log de accesos
                    self.cargar_log_accesos()
                except psycopg2.Error as e:
                    self.debug_print(f"Error al registrar acceso: {str(e)}")
            else:
                # Si no hay cursor, crear conexión propia (para compatibilidad)
                try:
                    conn = psycopg2.connect(**POSTGRES_CONFIG)
                    cursor_temp = conn.cursor()
                    self.registrar_acceso_directo(cursor_temp, id_est)
                    conn.commit()
                    cursor_temp.close()
                    conn.close()
                    self.debug_print("Acceso registrado correctamente")
                    # Recargar log de accesos
                    self.cargar_log_accesos()
                except psycopg2.Error as e:
                    self.debug_print(f"Error al registrar acceso: {str(e)}")
        
        # Programar limpieza automática después de 10 segundos
        self.timer_limpieza = self.root.after(10000, self.limpiar_informacion_automatica)
    
    def cargar_foto_bloqueo(self):
        """Cargar la foto de bloqueo-usuario (jpg o png)"""
        rutas_fotos = self.get_foto_paths()
        
        # Intentar diferentes extensiones
        nombres_archivo = ["bloqueo-usuario.jpg", "bloqueo-usuario.png", "bloqueo-usuario.jpeg"]
        
        for ruta_base in rutas_fotos:
            try:
                if not os.path.exists(ruta_base):
                    continue
                
                for nombre_archivo in nombres_archivo:
                    ruta_foto = os.path.join(ruta_base, nombre_archivo)
                    
                    if os.path.exists(ruta_foto):
                        self.debug_print(f"Cargando foto de bloqueo desde: {ruta_foto}")
                        
                        # Cargar y redimensionar imagen
                        img = Image.open(ruta_foto)
                        img = img.resize((400, 400), Image.Resampling.LANCZOS)
                        
                        # Convertir a PhotoImage
                        self.foto_actual = ImageTk.PhotoImage(img)
                        
                        # Actualizar label
                        self.foto_label.config(image=self.foto_actual)
                        
                        self.debug_print("Foto de bloqueo cargada correctamente")
                        return
                    
            except Exception as e:
                self.debug_print(f"Error al cargar foto de bloqueo desde {ruta_base}: {str(e)}")
                continue
        
        # Si no se encuentra la foto de bloqueo, usar imagen por defecto en rojo
        self.debug_print("No se encontró bloqueo-usuario (jpg/png), usando imagen por defecto")
        
        # Crear imagen por defecto roja para usuario bloqueado
        img = Image.new('RGB', (400, 400), color='#8B0000')  # Rojo oscuro
        
        try:
            from PIL import ImageDraw, ImageFont
            draw = ImageDraw.Draw(img)
            
            try:
                font_large = ImageFont.truetype("arial.ttf", 48)
                font_small = ImageFont.truetype("arial.ttf", 24)
            except:
                font_large = ImageFont.load_default()
                font_small = ImageFont.load_default()
            
            # Texto "BLOQUEADO"
            bbox = draw.textbbox((0, 0), "BLOQUEADO", font=font_large)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            x = (400 - text_width) // 2
            y = (400 - text_height) // 2 - 20
            
            draw.text((x, y), "BLOQUEADO", fill='#FFFFFF', font=font_large)
            
            # Texto "ACCESO DENEGADO"
            bbox2 = draw.textbbox((0, 0), "ACCESO DENEGADO", font=font_small)
            text_width2 = bbox2[2] - bbox2[0]
            x2 = (400 - text_width2) // 2
            y2 = y + text_height + 20
            
            draw.text((x2, y2), "ACCESO DENEGADO", fill='#FFFFFF', font=font_small)
            
        except Exception as e:
            self.debug_print(f"Error al agregar texto a imagen de bloqueo: {str(e)}")
        
        self.foto_actual = ImageTk.PhotoImage(img)
        self.foto_label.config(image=self.foto_actual)
    
    def cargar_foto_estudiante(self, id_estudiante):
        """Cargar foto del estudiante probando múltiples formatos"""
        try:
            # Lista de extensiones posibles
            extensiones = ['.png', '.jpg', '.jpeg', '.PNG', '.JPG', '.JPEG']
            foto_encontrada = None
            
            # Formatos posibles para el nombre de archivo
            formatos_nombres = [
                str(id_estudiante),
                f"{id_estudiante:0>9}",  # Con ceros a la izquierda (9 dígitos)
                f"{id_estudiante:0>6}",  # Con ceros a la izquierda (6 dígitos)
            ]
            
            print(f"Buscando foto para ID: {id_estudiante}")
            print(f"Formatos a probar: {formatos_nombres}")
            
            # Buscar en todas las rutas posibles
            rutas_fotos = self.get_foto_paths()
            print(f"Rutas a buscar: {rutas_fotos}")
            self.debug_print(f"Buscando foto para ID {id_estudiante} en {len(rutas_fotos)} rutas (400x400)")
            
            for ruta_fotos in rutas_fotos:
                print(f"  Verificando ruta: {ruta_fotos}")
                if not os.path.exists(ruta_fotos):
                    print(f"    Ruta no existe: {ruta_fotos}")
                    continue
                    
                # Listar archivos en la carpeta para debug
                try:
                    archivos = os.listdir(ruta_fotos)
                    print(f"    Archivos en carpeta: {archivos[:5]}{'...' if len(archivos) > 5 else ''}")
                except:
                    print(f"    No se puede listar carpeta: {ruta_fotos}")
                    continue
                    
                for formato_nombre in formatos_nombres:
                    for ext in extensiones:
                        archivo_foto = os.path.join(ruta_fotos, f"{formato_nombre}{ext}")
                        print(f"    Probando: {archivo_foto}")
                        if os.path.exists(archivo_foto):
                            foto_encontrada = archivo_foto
                            print(f"    ✓ FOTO ENCONTRADA: {archivo_foto}")
                            break
                    if foto_encontrada:
                        break
                if foto_encontrada:
                    break
            
            if foto_encontrada:
                # Cargar y redimensionar imagen
                print(f"  Cargando imagen: {foto_encontrada}")
                self.debug_print(f"Cargando foto: {os.path.basename(foto_encontrada)}")
                img = Image.open(foto_encontrada)
                # Redimensionar exactamente a 400x400 (sin mantener proporción para llenar el espacio)
                img = img.resize((400, 400), Image.Resampling.LANCZOS)
                self.foto_actual = ImageTk.PhotoImage(img)
                self.foto_label.configure(image=self.foto_actual)
                print(f"  ✓ Foto cargada exitosamente: {foto_encontrada}")
                self.debug_print(f"✓ Foto cargada exitosamente")
            else:
                # No se encontró foto, usar imagen por defecto
                self.foto_label.configure(image=self.foto_default)
                print(f"  ✗ No se encontró foto para ID: {id_estudiante}")
                self.debug_print(f"No se encontró foto para ID: {id_estudiante}")
                
        except Exception as e:
            print(f"  ✗ Error cargando foto: {e}")
            self.debug_print(f"Error cargando foto: {str(e)}")
            import traceback
            traceback.print_exc()
            self.foto_label.configure(image=self.foto_default)
    
    def registrar_acceso_directo(self, cursor, id_estudiante):
        """Registrar acceso usando cursor existente"""
        try:
            query = """
            INSERT INTO accesos (id_persona, tipo_acceso, fecha_hora)
            VALUES (%s, 'ENTRADA', CURRENT_TIMESTAMP)
            """
            cursor.execute(query, (id_estudiante,))
            print(f"  Acceso registrado en para ID: {id_estudiante}")
            
        except psycopg2.Error as e:
            print(f"Error registrando acceso: {e}")
    
    def limpiar_informacion(self):
        """Limpiar información de la interfaz"""
        # Restaurar colores normales
        for label in self.info_labels.values():
            label.config(fg='#2196F3')
        
        # Limpiar mensaje de bloqueo
        self.bloqueo_label.config(text="")
        
        # Resetear estado de bloqueo
        self.usuario_bloqueado = False
        
        # Limpiar campos
        self.id_var.set("")
        self.nombre_var.set("")
        self.grupo_var.set("")
        self.turno_var.set("")
        self.acceso_var.set("")
        self.foto_label.configure(image=self.foto_default)
        
    def limpiar_informacion_automatica(self):
        """Limpiar información automáticamente y restablecer estado"""
        self.limpiar_informacion()
        self.estado_var.set("Esperando tarjeta NFC...")
        self.debug_var.set("Sistema listo - Información limpiada automáticamente")
        # Cancelar el timer para evitar referencias colgantes
        self.timer_limpieza = None
        # Mantener foco en el input de NFC
        self.nfc_entry.focus_set()
    
    def cargar_log_accesos(self):
        """Cargar últimos accesos en el log"""
        # Limpiar tree
        for item in self.log_tree.get_children():
            self.log_tree.delete(item)
        
        try:
            conn = psycopg2.connect(**POSTGRES_CONFIG)
            cursor = conn.cursor()
            
            # Obtener últimos 20 accesos de bachillerato
            query = """
            SELECT 
                a.fecha_hora,
                p.id_persona,
                p.nombre,
                p.grupo,
                mt.valor as turno
            FROM accesos a
            JOIN personas p ON a.id_persona = p.id_persona
            LEFT JOIN modalidades_turnos mt ON p.modalidad_turno_id = mt.id
            LEFT JOIN niveles_educativos ne ON p.nivel_educativo_id = ne.id
            WHERE ne.codigo = 'BAC'
                AND p.activo = true
            ORDER BY a.fecha_hora DESC
            LIMIT 20
            """
            
            cursor.execute(query)
            accesos = cursor.fetchall()
            
            for acceso in accesos:
                fecha_hora, id_persona, nombre, grupo, turno = acceso
                fecha_str = fecha_hora.strftime("%d/%m/%Y %H:%M:%S") if fecha_hora else ""
                
                self.log_tree.insert('', 'end', values=(
                    fecha_str,
                    id_persona or '',
                    nombre or '',
                    grupo or '',
                    turno or ''
                ))
            
            conn.close()
            
        except psycopg2.Error as e:
            print(f"Error cargando log de accesos: {e}")
        finally:
            try:
                conn.close()
            except:
                pass

def main():
    print("=== SISTEMA DE CONTROL DE ACCESO CAMPUS - BACHILLERATO===")
    print("Acerca una tarjeta NFC al lector R20C...")
    print("La interfaz se abrirá y procesará automáticamente las tarjetas.")
    print()
    
    root = tk.Tk()
    app = AccesoCampusBachilleratoApp(root)
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        print("\nSaliendo del sistema...")

if __name__ == "__main__":
    main()