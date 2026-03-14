import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import psycopg2
from psycopg2 import sql
from PIL import Image, ImageTk
import os
import shutil
from datetime import datetime
from config_postgres import POSTGRES_CONFIG, USE_POSTGRES

class CrudPersonas:
    def __init__(self, root):
        self.root = root
        self.root.title("CRUD Gestión de Personas - Campus")
        self.root.geometry("1200x800")
        self.root.configure(bg='#f0f0f0')
        
        # Variables para almacenar datos
        self.foto_path = tk.StringVar()
        self.selected_person_id = None
        self.photo_label = None
        
        # Conectar a la base de datos
        self.conectar_db()
        
        # Configurar la interfaz
        self.setup_ui()
        
        # Cargar datos iniciales
        self.cargar_combos()
        self.cargar_personas()
    
    def conectar_db(self):
        """Conecta a la base de datos PostgreSQL"""
        try:
            if USE_POSTGRES:
                self.conn = psycopg2.connect(**POSTGRES_CONFIG)
                self.cursor = self.conn.cursor()
                print("Conexión exitosa a PostgreSQL")
            else:
                messagebox.showerror("Error", "PostgreSQL no está configurado")
                return False
        except Exception as e:
            messagebox.showerror("Error de conexión", f"No se pudo conectar a la base de datos: {e}")
            return False
        return True
    
    def setup_ui(self):
        """Configura la interfaz de usuario"""
        # Título principal
        titulo = tk.Label(self.root, text="GESTIÓN DE PERSONAS - CAMPUS", 
                         font=("Arial", 16, "bold"), bg='#f0f0f0', fg='#2c3e50')
        titulo.pack(pady=10)
        
        # Frame principal con dos columnas
        main_frame = tk.Frame(self.root, bg='#f0f0f0')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Frame izquierdo - Formulario
        left_frame = tk.Frame(main_frame, bg='#ffffff', relief='ridge', bd=2)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=5, pady=5)
        left_frame.configure(width=500)
        
        # Frame derecho - Lista y foto
        right_frame = tk.Frame(main_frame, bg='#ffffff', relief='ridge', bd=2)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.setup_form(left_frame)
        self.setup_list_and_photo(right_frame)
    
    def setup_form(self, parent):
        """Configura el formulario de entrada de datos"""
        # Título del formulario y búsqueda rápida
        form_title = tk.Label(parent, text="DATOS DE LA PERSONA", 
                             font=("Arial", 14, "bold"), bg='#ffffff', fg='#34495e')
        form_title.pack(pady=10)
        
        # Búsqueda por ID/nombre (los IDs llevan ceros a la izquierda)
        search_frame = tk.Frame(parent, bg='#ffffff')
        search_frame.pack(fill=tk.X, padx=20)
        tk.Label(search_frame, text="Buscar persona:", font=("Arial", 10, "bold"), bg='#ffffff').pack(side=tk.LEFT)
        self.search_entry = tk.Entry(search_frame, font=("Arial", 10), width=25)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        tk.Button(search_frame, text="Buscar", command=self.buscar_persona,
                 bg='#2980b9', fg='black', activeforeground='black', activebackground='#3498db', font=("Arial", 10, "bold"), width=10).pack(side=tk.LEFT)
        
        # Frame para el formulario
        form_frame = tk.Frame(parent, bg='#ffffff')
        form_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # ID Persona
        tk.Label(form_frame, text="ID Persona*:", font=("Arial", 10, "bold"), 
                bg='#ffffff').grid(row=0, column=0, sticky='w', pady=5)
        self.id_persona_entry = tk.Entry(form_frame, font=("Arial", 10), width=20)
        self.id_persona_entry.grid(row=0, column=1, sticky='ew', pady=5, padx=5)
        
        # Nombre
        tk.Label(form_frame, text="Nombre*:", font=("Arial", 10, "bold"), 
                bg='#ffffff').grid(row=1, column=0, sticky='w', pady=5)
        self.nombre_entry = tk.Entry(form_frame, font=("Arial", 10), width=40)
        self.nombre_entry.grid(row=1, column=1, columnspan=2, sticky='ew', pady=5, padx=5)
        
        # Email
        tk.Label(form_frame, text="Email:", font=("Arial", 10, "bold"), 
                bg='#ffffff').grid(row=2, column=0, sticky='w', pady=5)
        self.email_entry = tk.Entry(form_frame, font=("Arial", 10), width=40)
        self.email_entry.grid(row=2, column=1, columnspan=2, sticky='ew', pady=5, padx=5)
        
        # Tipo de Persona
        tk.Label(form_frame, text="Tipo Persona*:", font=("Arial", 10, "bold"), 
                bg='#ffffff').grid(row=3, column=0, sticky='w', pady=5)
        self.tipo_persona_combo = ttk.Combobox(form_frame, font=("Arial", 10), 
                                              width=37, state="readonly")
        self.tipo_persona_combo.grid(row=3, column=1, columnspan=2, sticky='ew', pady=5, padx=5)
        
        # Nivel Educativo
        tk.Label(form_frame, text="Nivel Educativo*:", font=("Arial", 10, "bold"), 
                bg='#ffffff').grid(row=4, column=0, sticky='w', pady=5)
        self.nivel_educativo_combo = ttk.Combobox(form_frame, font=("Arial", 10), 
                                                 width=37, state="readonly")
        self.nivel_educativo_combo.grid(row=4, column=1, columnspan=2, sticky='ew', pady=5, padx=5)
        self.nivel_educativo_combo.bind('<<ComboboxSelected>>', self.on_nivel_change)
        
        # Carrera
        tk.Label(form_frame, text="Carrera:", font=("Arial", 10, "bold"), 
                bg='#ffffff').grid(row=5, column=0, sticky='w', pady=5)
        self.carrera_combo = ttk.Combobox(form_frame, font=("Arial", 10), 
                                         width=37, state="readonly")
        self.carrera_combo.grid(row=5, column=1, columnspan=2, sticky='ew', pady=5, padx=5)
        
        # Modalidad/Turno
        tk.Label(form_frame, text="Modalidad/Turno:", font=("Arial", 10, "bold"), 
                bg='#ffffff').grid(row=6, column=0, sticky='w', pady=5)
        self.modalidad_combo = ttk.Combobox(form_frame, font=("Arial", 10), 
                                           width=37, state="readonly")
        self.modalidad_combo.grid(row=6, column=1, columnspan=2, sticky='ew', pady=5, padx=5)
        
        # Grupo (solo para bachillerato)
        tk.Label(form_frame, text="Grupo:", font=("Arial", 10, "bold"), 
                bg='#ffffff').grid(row=7, column=0, sticky='w', pady=5)
        self.grupo_entry = tk.Entry(form_frame, font=("Arial", 10), width=20)
        self.grupo_entry.grid(row=7, column=1, sticky='ew', pady=5, padx=5)
        
        # Fecha Vigencia
        tk.Label(form_frame, text="Fecha Vigencia:", font=("Arial", 10, "bold"), 
                bg='#ffffff').grid(row=8, column=0, sticky='w', pady=5)
        self.fecha_vigencia_entry = tk.Entry(form_frame, font=("Arial", 10), width=20)
        self.fecha_vigencia_entry.grid(row=8, column=1, sticky='ew', pady=5, padx=5)
        
        # Estatus Colegiatura
        tk.Label(form_frame, text="Estatus Colegiatura:", font=("Arial", 10, "bold"), 
                bg='#ffffff').grid(row=9, column=0, sticky='w', pady=5)
        self.estatus_combo = ttk.Combobox(form_frame, values=['PAGADO', 'PENDIENTE', 'MOROSO'], 
                                         font=("Arial", 10), width=17, state="readonly")
        self.estatus_combo.grid(row=9, column=1, sticky='ew', pady=5, padx=5)
        
        # NFC ID
        tk.Label(form_frame, text="NFC ID:", font=("Arial", 10, "bold"), 
                bg='#ffffff').grid(row=10, column=0, sticky='w', pady=5)
        self.nfc_entry = tk.Entry(form_frame, font=("Arial", 10), width=20)
        self.nfc_entry.grid(row=10, column=1, sticky='ew', pady=5, padx=5)
        
        # Activo
        self.activo_var = tk.BooleanVar(value=True)
        tk.Checkbutton(form_frame, text="Activo", variable=self.activo_var, 
                      font=("Arial", 10, "bold"), bg='#ffffff').grid(row=10, column=2, pady=5)
        
        # Foto
        foto_frame = tk.Frame(form_frame, bg='#ffffff')
        foto_frame.grid(row=11, column=0, columnspan=3, pady=10, sticky='ew')
        
        tk.Label(foto_frame, text="Foto:", font=("Arial", 10, "bold"), 
                bg='#ffffff').pack(side=tk.LEFT)
        self.foto_label = tk.Label(foto_frame, text="Sin foto seleccionada", 
                                  bg='#ffffff', fg='#7f8c8d')
        self.foto_label.pack(side=tk.LEFT, padx=10)
        
        tk.Button(foto_frame, text="Seleccionar Foto", command=self.seleccionar_foto,
                 bg='#2980b9', fg='white', activeforeground='white', activebackground='#3498db', font=("Arial", 10, "bold")).pack(side=tk.RIGHT)
        
        # Botones
        button_frame = tk.Frame(form_frame, bg='#ffffff')
        button_frame.grid(row=12, column=0, columnspan=3, pady=20)
        
        tk.Button(button_frame, text="Agregar", command=self.agregar_persona,
                 bg='#27ae60', fg='black', activeforeground='black', activebackground='#2ecc71', font=("Arial", 12, "bold"), width=12).pack(side=tk.LEFT, padx=5)
        
        tk.Button(button_frame, text="Modificar", command=self.modificar_persona,
                 bg='#f39c12', fg='black', activeforeground='black', activebackground='#f1c40f', font=("Arial", 12, "bold"), width=12).pack(side=tk.LEFT, padx=5)
        
        tk.Button(button_frame, text="Eliminar", command=self.eliminar_persona,
                 bg='#e74c3c', fg='black', activeforeground='black', activebackground='#c0392b', font=("Arial", 12, "bold"), width=12).pack(side=tk.LEFT, padx=5)
        
        tk.Button(button_frame, text="Limpiar", command=self.limpiar_formulario,
                 bg='#95a5a6', fg='black', activeforeground='black', activebackground='#bdc3c7', font=("Arial", 12, "bold"), width=12).pack(side=tk.LEFT, padx=5)
        
        # Configurar expansión de columnas
        form_frame.columnconfigure(1, weight=1)
    
    def setup_list_and_photo(self, parent):
        """Configura la lista de personas y el área de foto"""
        # Frame para foto (ahora ocupa todo el espacio disponible)
        photo_frame = tk.Frame(parent, bg='#ffffff', relief='groove', bd=2)
        photo_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        photo_frame.pack(side=tk.RIGHT, padx=(10, 0))
        photo_frame.configure(width=820, height=820)
        photo_frame.pack_propagate(False)
        
        photo_title = tk.Label(photo_frame, text="FOTO DE LA PERSONA", 
                              font=("Arial", 12, "bold"), bg='#ffffff', fg='#34495e')
        photo_title.pack(pady=5)
        
        # Label para mostrar la foto
        self.photo_display = tk.Label(photo_frame, text="Selecciona una persona\npara ver su foto", 
                                     bg='#ecf0f1', fg='#7f8c8d', font=("Arial", 12),
                                     width=700, height=700, relief='sunken', bd=1)
        self.photo_display.pack(padx=30, pady=30)
    
    def cargar_combos(self):
        """Carga los datos de los combobox desde la base de datos"""
        try:
            # Cargar tipos de persona
            self.cursor.execute("SELECT id, nombre FROM tipos_persona ORDER BY nombre")
            tipos = self.cursor.fetchall()
            self.tipo_persona_combo['values'] = [f"{tipo[0]} - {tipo[1]}" for tipo in tipos]
            
            # Cargar niveles educativos
            self.cursor.execute("SELECT id, nombre FROM niveles_educativos ORDER BY id")
            niveles = self.cursor.fetchall()
            self.nivel_educativo_combo['values'] = [f"{nivel[0]} - {nivel[1]}" for nivel in niveles]
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al cargar datos: {e}")
    
    def on_nivel_change(self, event=None):
        """Se ejecuta cuando cambia el nivel educativo seleccionado"""
        if self.nivel_educativo_combo.get():
            nivel_id = int(self.nivel_educativo_combo.get().split(' - ')[0])
            
            # Cargar carreras según el nivel
            try:
                self.cursor.execute("""
                    SELECT id, nombre FROM carreras 
                    WHERE nivel_educativo_id = %s 
                    ORDER BY nombre
                """, (nivel_id,))
                carreras = self.cursor.fetchall()
                self.carrera_combo['values'] = [f"{carrera[0]} - {carrera[1]}" for carrera in carreras]
                self.carrera_combo.set('')
                
                # Cargar modalidades/turnos según el nivel
                self.cursor.execute("""
                    SELECT id, valor FROM modalidades_turnos 
                    WHERE nivel_educativo_id = %s 
                    ORDER BY valor
                """, (nivel_id,))
                modalidades = self.cursor.fetchall()
                self.modalidad_combo['values'] = [f"{mod[0]} - {mod[1]}" for mod in modalidades]
                self.modalidad_combo.set('')
                
            except Exception as e:
                messagebox.showerror("Error", f"Error al cargar carreras/modalidades: {e}")
    
    def seleccionar_foto(self):
        """Abre un diálogo para seleccionar una foto"""
        filename = filedialog.askopenfilename(
            title="Seleccionar foto",
            filetypes=[("Imágenes", "*.jpg *.jpeg *.png *.bmp *.gif")]
        )
        if filename:
            self.foto_path.set(filename)
            self.foto_label.config(text=os.path.basename(filename), fg='#27ae60')
    
    def cargar_personas(self):
        """Mantiene compatibilidad aunque ya no haya lista de resultados"""
        return

    def buscar_persona(self):
        """Busca persona por ID (con o sin ceros a la izquierda) o por nombre corto.
        Si se introduce un número se rellena a 9 dígitos para adaptarse al formato de la base."""
        term = self.search_entry.get().strip()
        if not term:
            return
        try:
            if term.isdigit():
                padded = term.zfill(9)
                self.cursor.execute(
                    "SELECT id_persona FROM personas WHERE id_persona = %s OR id_persona = %s",
                    (padded, term)
                )
            else:
                self.cursor.execute(
                    "SELECT id_persona FROM personas WHERE nombre ILIKE %s",
                    (f"%{term}%",)
                )
            row = self.cursor.fetchone()
            if row:
                self.cargar_datos_persona(row[0])
                # después de cargar datos también mostrar la foto
                self.mostrar_foto(row[0])
            else:
                messagebox.showinfo("No encontrado", "No se encontró ninguna persona con ese criterio")
        except Exception as e:
            messagebox.showerror("Error", f"Error al buscar persona: {e}")
    
    
    
    def cargar_datos_persona(self, persona_id):
        """Carga todos los datos de una persona en el formulario"""
        try:
            query = """
                SELECT p.*, tp.id as tipo_id, ne.id as nivel_id, c.id as carrera_id, mt.id as modalidad_id
                FROM personas p
                LEFT JOIN tipos_persona tp ON p.tipo_persona_id = tp.id
                LEFT JOIN niveles_educativos ne ON p.nivel_educativo_id = ne.id
                LEFT JOIN carreras c ON p.carrera_id = c.id
                LEFT JOIN modalidades_turnos mt ON p.modalidad_turno_id = mt.id
                WHERE p.id_persona = %s
            """
            
            self.cursor.execute(query, (persona_id,))
            persona = self.cursor.fetchone()
            
            if persona:
                # Limpiar formulario
                self.limpiar_formulario()
                
                # Llenar campos
                self.id_persona_entry.insert(0, persona[0])
                self.nombre_entry.insert(0, persona[1] or '')
                self.email_entry.insert(0, persona[2] or '')
                
                # Seleccionar en combos
                if persona[-4]:  # tipo_id
                    for value in self.tipo_persona_combo['values']:
                        if value.startswith(str(persona[-4])):
                            self.tipo_persona_combo.set(value)
                            break
                
                if persona[-3]:  # nivel_id
                    for value in self.nivel_educativo_combo['values']:
                        if value.startswith(str(persona[-3])):
                            self.nivel_educativo_combo.set(value)
                            self.on_nivel_change()  # Cargar carreras y modalidades
                            break
                
                if persona[-2]:  # carrera_id
                    for value in self.carrera_combo['values']:
                        if value.startswith(str(persona[-2])):
                            self.carrera_combo.set(value)
                            break
                
                if persona[-1]:  # modalidad_id
                    for value in self.modalidad_combo['values']:
                        if value.startswith(str(persona[-1])):
                            self.modalidad_combo.set(value)
                            break
                
                # índices basados en p.*: 0=id,1=nombre,2=email,3=tipo_id,4=nivel_id,
                # 5=carrera_id,6=modalidad_id,7=grupo,8=fecha_vigencia,9=activo,
                # 10=foto_path,11=nfc_id,12=estatus_colegiatura
                self.grupo_entry.insert(0, persona[7] or '')
                self.fecha_vigencia_entry.insert(0, persona[8] or '')
                # activo puede ser None, convertir a bool
                self.activo_var.set(bool(persona[9]))
                self.nfc_entry.insert(0, persona[11] or '')
                self.estatus_combo.set(persona[12] or '')
                
                if persona[10]:  # foto_path verdadero
                    fp = persona[10].lstrip('/\\')
                    self.foto_path.set(fp)
                    self.foto_label.config(text=os.path.basename(fp), fg='#27ae60')
                
        except Exception as e:
            messagebox.showerror("Error", f"Error al cargar datos de persona: {e}")
    
    def mostrar_foto(self, persona_id):
        """Muestra la foto de la persona seleccionada"""
        try:
            # Obtener ruta de la foto
            self.cursor.execute("SELECT foto_path FROM personas WHERE id_persona = %s", (persona_id,))
            result = self.cursor.fetchone()
            path = None
            if result and result[0]:
                # eliminate leading slashes from db value
                path = result[0].lstrip('/\\')
                # si sólo hay nombre, buscar en carpeta fotos
                if not os.path.isabs(path) and not os.path.exists(path):
                    candidate = os.path.join("fotos", path)
                    if os.path.exists(candidate):
                        path = candidate
            if path and os.path.exists(path):
                # Cargar y redimensionar imagen
                image = Image.open(path)
                image = image.resize((800, 800), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(image)
                
                # Mostrar en el label
                self.photo_display.configure(image=photo, text="")
                self.photo_display.image = photo  # Mantener referencia
            else:
                # Sin foto o archivo no existe
                self.photo_display.configure(image="", text="Sin foto disponible")
                self.photo_display.image = None
        except Exception as e:
            print(f"Error al mostrar foto: {e}")
            self.photo_display.configure(image="", text="Error al cargar foto")
            self.photo_display.image = None
    
    def validar_formulario(self):
        """Valida que los campos requeridos estén llenos"""
        if not self.id_persona_entry.get().strip():
            messagebox.showerror("Error", "El ID de persona es obligatorio")
            return False
        
        if not self.nombre_entry.get().strip():
            messagebox.showerror("Error", "El nombre es obligatorio")
            return False
        
        if not self.tipo_persona_combo.get():
            messagebox.showerror("Error", "Debe seleccionar un tipo de persona")
            return False
        
        if not self.nivel_educativo_combo.get():
            messagebox.showerror("Error", "Debe seleccionar un nivel educativo")
            return False
        
        return True
    
    def copiar_foto(self, foto_origen):
        """Copia la foto al directorio del proyecto"""
        if not foto_origen or not os.path.exists(foto_origen):
            return None
        
        try:
            # Crear directorio de fotos si no existe
            fotos_dir = "fotos"
            if not os.path.exists(fotos_dir):
                os.makedirs(fotos_dir)
            
            # Nombre de archivo único
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            extension = os.path.splitext(foto_origen)[1]
            nombre_archivo = f"{self.id_persona_entry.get().strip()}_{timestamp}{extension}"
            ruta_destino = os.path.join(fotos_dir, nombre_archivo)
            
            # Copiar archivo
            shutil.copy2(foto_origen, ruta_destino)
            return ruta_destino
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al copiar foto: {e}")
            return None
    
    def agregar_persona(self):
        """Agrega una nueva persona a la base de datos"""
        if not self.validar_formulario():
            return
        
        try:
            # Verificar si ya existe el ID
            self.cursor.execute("SELECT id_persona FROM personas WHERE id_persona = %s", 
                              (self.id_persona_entry.get().strip(),))
            if self.cursor.fetchone():
                messagebox.showerror("Error", "Ya existe una persona con ese ID")
                return
            
            # Copiar foto si se seleccionó una
            foto_path = None
            if self.foto_path.get():
                foto_path = self.copiar_foto(self.foto_path.get())
            
            # Obtener IDs de los combos
            tipo_id = int(self.tipo_persona_combo.get().split(' - ')[0])
            nivel_id = int(self.nivel_educativo_combo.get().split(' - ')[0])
            carrera_id = int(self.carrera_combo.get().split(' - ')[0]) if self.carrera_combo.get() else None
            modalidad_id = int(self.modalidad_combo.get().split(' - ')[0]) if self.modalidad_combo.get() else None
            
            # Insertar en la base de datos
            query = """
                INSERT INTO personas (id_persona, nombre, email, tipo_persona_id, nivel_educativo_id,
                                    carrera_id, modalidad_turno_id, grupo, fecha_vigencia, activo,
                                    foto_path, nfc_id, estatus_colegiatura)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            valores = (
                self.id_persona_entry.get().strip(),
                self.nombre_entry.get().strip(),
                self.email_entry.get().strip() or None,
                tipo_id,
                nivel_id,
                carrera_id,
                modalidad_id,
                self.grupo_entry.get().strip() or None,
                self.fecha_vigencia_entry.get().strip() or None,
                self.activo_var.get(),
                foto_path,
                self.nfc_entry.get().strip() or None,
                self.estatus_combo.get() or None
            )
            
            self.cursor.execute(query, valores)
            self.conn.commit()
            
            messagebox.showinfo("Éxito", "Persona agregada correctamente")
            self.limpiar_formulario()
            self.cargar_personas()
            
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Error", f"Error al agregar persona: {e}")
    
    def modificar_persona(self):
        """Modifica una persona existente"""
        if not self.selected_person_id:
            messagebox.showerror("Error", "Debe seleccionar una persona de la lista")
            return
        
        if not self.validar_formulario():
            return
        
        try:
            # Copiar nueva foto si se seleccionó una diferente
            foto_path = None
            if self.foto_path.get():
                # Verificar si es una foto nueva
                self.cursor.execute("SELECT foto_path FROM personas WHERE id_persona = %s", 
                                  (self.selected_person_id,))
                foto_actual = self.cursor.fetchone()[0]
                
                if foto_actual != self.foto_path.get():
                    foto_path = self.copiar_foto(self.foto_path.get())
                else:
                    foto_path = foto_actual
            
            # Obtener IDs de los combos
            tipo_id = int(self.tipo_persona_combo.get().split(' - ')[0])
            nivel_id = int(self.nivel_educativo_combo.get().split(' - ')[0])
            carrera_id = int(self.carrera_combo.get().split(' - ')[0]) if self.carrera_combo.get() else None
            modalidad_id = int(self.modalidad_combo.get().split(' - ')[0]) if self.modalidad_combo.get() else None
            
            # Actualizar en la base de datos
            query = """
                UPDATE personas SET 
                    id_persona = %s, nombre = %s, email = %s, tipo_persona_id = %s, 
                    nivel_educativo_id = %s, carrera_id = %s, modalidad_turno_id = %s,
                    grupo = %s, fecha_vigencia = %s, activo = %s, foto_path = %s,
                    nfc_id = %s, estatus_colegiatura = %s, updated_at = CURRENT_TIMESTAMP
                WHERE id_persona = %s
            """
            
            valores = (
                self.id_persona_entry.get().strip(),
                self.nombre_entry.get().strip(),
                self.email_entry.get().strip() or None,
                tipo_id,
                nivel_id,
                carrera_id,
                modalidad_id,
                self.grupo_entry.get().strip() or None,
                self.fecha_vigencia_entry.get().strip() or None,
                self.activo_var.get(),
                foto_path,
                self.nfc_entry.get().strip() or None,
                self.estatus_combo.get() or None,
                self.selected_person_id
            )
            
            self.cursor.execute(query, valores)
            self.conn.commit()
            
            messagebox.showinfo("Éxito", "Persona modificada correctamente")
            self.selected_person_id = None
            self.limpiar_formulario()
            self.cargar_personas()
            
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Error", f"Error al modificar persona: {e}")
    
    def eliminar_persona(self):
        """Elimina una persona de la base de datos"""
        if not self.selected_person_id:
            messagebox.showerror("Error", "Debe seleccionar una persona de la lista")
            return
        
        # Confirmar eliminación
        if not messagebox.askyesno("Confirmar", "¿Está seguro de eliminar esta persona?"):
            return
        
        try:
            # Obtener foto para eliminarla del disco
            self.cursor.execute("SELECT foto_path FROM personas WHERE id_persona = %s", 
                              (self.selected_person_id,))
            result = self.cursor.fetchone()
            foto_path = result[0] if result else None
            
            # Eliminar de la base de datos
            self.cursor.execute("DELETE FROM personas WHERE id_persona = %s", (self.selected_person_id,))
            self.conn.commit()
            
            # Eliminar archivo de foto
            if foto_path and os.path.exists(foto_path):
                try:
                    os.remove(foto_path)
                except:
                    pass  # No es crítico si no se puede eliminar la foto
            
            messagebox.showinfo("Éxito", "Persona eliminada correctamente")
            self.selected_person_id = None
            self.limpiar_formulario()
            self.cargar_personas()
            
            # Limpiar visualización de foto
            self.photo_display.configure(image="", text="Selecciona una persona\npara ver su foto")
            self.photo_display.image = None
            
        except Exception as e:
            self.conn.rollback()
            messagebox.showerror("Error", f"Error al eliminar persona: {e}")
    
    def limpiar_formulario(self):
        """Limpia todos los campos del formulario"""
        self.id_persona_entry.delete(0, tk.END)
        self.nombre_entry.delete(0, tk.END)
        self.email_entry.delete(0, tk.END)
        self.tipo_persona_combo.set('')
        self.nivel_educativo_combo.set('')
        self.carrera_combo.set('')
        self.modalidad_combo.set('')
        self.grupo_entry.delete(0, tk.END)
        self.fecha_vigencia_entry.delete(0, tk.END)
        self.activo_var.set(True)
        self.nfc_entry.delete(0, tk.END)
        self.estatus_combo.set('')
        self.foto_path.set('')
        self.foto_label.config(text="Sin foto seleccionada", fg='#7f8c8d')
        self.selected_person_id = None
    
    def __del__(self):
        """Cierra la conexión a la base de datos"""
        if hasattr(self, 'conn'):
            self.conn.close()

def main():
    root = tk.Tk()
    app = CrudPersonas(root)
    root.mainloop()

if __name__ == "__main__":
    main()
