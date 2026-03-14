# Guía de Desarrollo

## Instalación para Desarrollo

### 1. Clonar Repositorio

```bash
git clone https://github.com/tu-usuario/gestionCampusNFC.git
cd gestionCampusNFC
```

### 2. Crear Entorno Virtual

```bash
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# o
venv\Scripts\activate     # Windows
```

### 3. Instalar Dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar Entorno

```bash
cp .env.example .env
# Editar .env con tus valores locales
```

### 5. Validar Configuración

```bash
python test_conexion.py
```

## Estructura del Código

### Módulos Principales

**acceso_campus_universidad.py (916 líneas)**
- Clase: `AccesoCampusUniversidadApp`
- Métodos: `setup_ui()`, `conectar_db()`, `thread_reader_nfc()`, `registrar_acceso()`
- Threading: Lecturas NFC en thread separado
- GUI: Tkinter con foto del usuario en tiempo real

**acceso_campus_bachillerato.py (865 líneas)**
- Similar a Universidad, adaptado para bachillerato
- Muestra: grupo y turno en lugar de carrera

**crud_estudiantes.py**
- Clase: `CrudPersonas`
- Funcionalidades: CRUD completo, búsqueda, foto upload
- Métodos: `crear()`, `editar()`, `eliminar()`, `activar_masivo()`

**dashboard_campus.py**
- Clase: `DashboardCampusApp`
- Visualización: Gráficos con matplotlib
- Datos: Análisis de accesos por hora/día/nivel

## Convenciones de Código

- **Lenguaje:** Python 3.11+
- **Estilo:** PEP 8 (espacios, 4 espacios de indentación)
- **Variables:** snake_case para variables, CamelCase para clases
- **Funciones:** Nombres descriptivos, en español para interfaz, inglés para lógica

## Testing

### Prueba Rápida de Conexión

```bash
python test_conexion.py
```

### Prueba Manual

1. Iniciar la aplicación correspondiente
2. Conectar lector NFC
3. Acercar tarjeta NFC
4. Verificar que aparece la información del usuario

## Estructura de BD

```sql
personas
├── id_persona (PK)
├── nombre
├── nfc_id (UNIQUE)
├── activo (BOOLEAN)
└── foto_path

accesos
├── id (PK)
├── id_persona (FK -> personas)
├── fecha_acceso (TIMESTAMP)
└── tipo_acceso
```

## Errores Comunes

### "ModuleNotFoundError: No module named 'psycopg2'"

```bash
pip install psycopg2-binary
```

### "Error connecting to database"

1. Verificar que PostgreSQL está corriendo
2. Verificar credenciales en `.env`
3. Verificar que la BD existe: `psql -U postgres -l`

### "No NFC reader detected"

1. Conectar lector USB
2. Verificar permisos (en Linux): `sudo usermod -a -G dialout $USER`
3. Probar entrada manual primero

## Workflow de Desarrollo

1. Crear branch para tu feature: `git checkout -b feature/nueva-feature`
2. Hacer cambios en los archivos
3. Testar localmente: `python archivo.py`
4. Commit: `git commit -m "Add feature xyz"`
5. Push: `git push origin feature/nueva-feature`
6. Crear Pull Request

## Recursos Útiles

- [Documentación PostgreSQL](https://www.postgresql.org/docs/)
- [Documentación Tkinter](https://docs.python.org/3/library/tkinter.html)
- [Pillow para imágenes](https://python-pillow.org/)
- [psycopg2 para BD](https://www.psycopg.org/)
