# Sistema de Control de Acceso Campus - NFC

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![PostgreSQL 12+](https://img.shields.io/badge/PostgreSQL-12+-336791.svg)](https://www.postgresql.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Production-success.svg)]()

## Descripción del Proyecto

Sistema integral de control de acceso para la universidad realizado por el servicio social que gestiona el ingreso de estudiantes, docentes y personal administrativo mediante tecnología NFC (Near Field Communication). 

**Estado:**  En producción activa  
**Usuarios Activos:** 2,000+ personas registradas  
**Institución:** [Universidad/Campus]  
**Desarrollado:** Servicio Social 2025-2026

---

##  Características Principales

###  Funcionalidades Core

#### **1. Control de Acceso por NFC**
-  Lectura automática de tarjetas NFC (Lector R20C)
-  Múltiples formatos de lectura (decimal, hex BE/LE)
-  Registro automático de accesos con timestamp
-  Visualización de foto del usuario
-  Sistemas separados para Bachillerato y Universidad/Maestría

#### **2. Sistema de Seguridad**
-  Usuarios bloqueados (campo `activo = false`)
-  Visualización en rojo para usuarios inactivos
-  Prevención de registro de acceso para bloqueados
-  Usuarios especiales con bypass (000001, 000111111)
-  Foto de bloqueo personalizada

#### **3. Gestión de Estudiantes**
-  Panel administrativo completo
-  Búsqueda avanzada por nombre o ID
-  Filtros por nivel educativo y estado
-  Visualización de últimos 20 modificados
-  Activación/desactivación individual
-  Visualización de fotos de estudiantes

---

##  Arquitectura del Sistema

### **Componentes Principales**

```
accesos-nfc-postgres-12-11/
├──  acceso_campus_universidad.py      # Control acceso Universidad/Maestría
├──  acceso_campus_bachillerato.py     # Control acceso Bachillerato
├──  acceso_campus_unificado.py            # Control acceso Unificado
├──  dashboard_campus.py               # Dashboard de analítica (opcional)
├──  crear_respaldo_bd.py              # Sistema de respaldos (opcional)
├──  config_postgres.py                # Configuración de BD
├──  gestion_Campus.sql                # Esquema de base de datos
├──  fotos/                            # Fotografías de estudiantes
├──  dist/                             # Ejecutables compilados
└──  build/                            # Archivos de compilación
```

### **Stack Tecnológico**

| Componente | Tecnología | Versión |
|------------|------------|---------|
| **Lenguaje** | Python | 3.11+ |
| **Base de Datos** | PostgreSQL | 12+ |
| **GUI Framework** | Tkinter | Built-in |
| **Conexión BD** | psycopg2 | 2.9.7 |
| **Procesamiento Imágenes** | Pillow (PIL) | Latest |
| **Hardware** | Lector NFC R20C | - |
| **Analítica** | matplotlib, pandas, seaborn | Latest |

---

##  Base de Datos

### **Esquema de Tablas**

```sql
 Tablas Principales:
├── personas (2,000+ registros)
│   ├── id_persona (PK)
│   ├── nombre
│   ├── email
│   ├── nfc_id
│   ├── activo (BOOLEAN)
│   ├── foto_path
│   ├── nivel_educativo_id (FK)
│   ├── carrera_id (FK)
│   ├── tipo_persona_id (FK)
│   └── updated_at (timestamp)
│
├── accesos (histórico completo)
│   ├── id (PK)
│   ├── id_persona (FK)
│   ├── tipo_acceso (ENTRADA/SALIDA)
│   └── fecha_hora
│
├── niveles_educativos
│   ├── Bachillerato
│   ├── Licenciatura
│   └── Maestría
│
├── carreras (26+ carreras)
├── tipos_persona (Estudiante, Docente, Admin)
├── modalidades_turnos
└── vehiculos (opcional)
```

### **Optimizaciones**
-  11 índices para búsquedas rápidas
-  Trigger automático para `updated_at`
-  Integridad referencial con FK
-  Timezone configurado: America/Mexico_City

---

##  Módulos del Sistema

### **1. Control de Acceso Universidad/Maestría**
**Archivo:** `acceso_campus_universidad.py`

**Características:**
- Interfaz maximizada con diseño oscuro profesional
- Visualización de información completa del estudiante
- Log de últimos accesos en tiempo real
- Entrada manual NFC como respaldo
- Gestión de usuarios bloqueados
- Soporte para usuarios especiales

**Campos Mostrados:**
- ID Estudiante
- Nombre Completo
- Nivel Académico
- Carrera
- Acceso Registrado
- Foto del estudiante

### **2. Control de Acceso Bachillerato**
**Archivo:** `acceso_campus_bachillerato.py`

**Características:**
- Interfaz idéntica adaptada para bachillerato
- Muestra grupo y turno en lugar de carrera
- Mismas funcionalidades de seguridad
- Usuario especial: 000111111

**Campos Mostrados:**
- ID Estudiante
- Nombre Completo
- Grupo
- Turno
- Acceso Registrado
- Foto del estudiante

---

##  Instalación y Configuración

### **Prerrequisitos**
```bash
# Python 3.11 o superior
python --version

# PostgreSQL 12 o superior
psql --version

# Librerías Python
pip install psycopg2 pillow matplotlib pandas seaborn
```

### **Configuración de Base de Datos**

1. **Crear Base de Datos Vacía:**
```bash
psql -U postgres -c "CREATE DATABASE gestion_Campus;"
```

2. **Cargar Schema (Tablas, Índices, Datos Iniciales):**
```bash
psql -U postgres -d gestion_Campus -f docs/schema.sql
```

3. **Configurar Variables de Entorno:**
```bash
# Editar el archivo .env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=gestion_Campus
DB_USER=postgres
DB_PASSWORD=tu_contraseña_aqui
```

### **Configuración de Hardware NFC**

1. Conectar lector NFC R20C por USB
2. El sistema detecta automáticamente el puerto
3. Lectura vía stdin del programa nfc-read

### **Organización de Fotos**

Crear carpeta `fotos/` con estructura:
```
fotos/
├── 000001443.jpg
├── 000002156.png
├── 000003789.jpg
└── ... (más fotos de estudiantes)
```

**Formatos soportados:** JPG, PNG, JPEG  
**Nombres aceptados:** ID con o sin ceros a la izquierda

---

##  Uso del Sistema

### **Iniciar Control de Acceso Universidad**
```bash
python acceso_campus_universidad.py
```

### **Iniciar Control de Acceso Bachillerato**
```bash
python acceso_campus_bachillerato.py
```

### **Iniciar Panel de Gestión**
```bash
python gestion_estudiantes.py
```

### **Crear Ejecutables**
```bash
# Universidad
pyinstaller acceso_uni_camp.spec

# Bachillerato
pyinstaller acceso_bach_camp.spec

# Gestión
pyinstaller gestion_estudiantes.spec
```

---

## Sistema de Seguridad

### **Usuarios Bloqueados**
- Campo `activo = false` en BD
- Foto de bloqueo roja mostrada
- Información en color rojo
- Mensaje: "USUARIO BLOQUEADO"
- **NO se registra acceso en la tabla**

### **Usuarios Especiales (Bypass)**
- **000001:** Sistema universidad - ignora campo activo
- **000111111:** Sistema bachillerato - ignora campo activo
- Útil para administradores y personal crítico

### **Imagen de Bloqueo**
Colocar archivo en carpeta raíz:
- `bloqueo-usuario.jpg` o
- `bloqueo-usuario.png`

Si no existe, se genera automáticamente imagen roja con texto.

---

## Consultas SQL Útiles

### **Ver Estudiantes Inactivos**
```sql
SELECT id_persona, nombre, activo
FROM personas
WHERE activo = false AND tipo_persona_id = (
    SELECT id FROM tipos_persona WHERE codigo = 'EST'
)
ORDER BY nombre;
```

### **Buscar por Nombre**
```sql
-- Búsqueda exacta
SELECT * FROM personas WHERE LOWER(nombre) = LOWER('Juan Pérez');

-- Búsqueda parcial
SELECT * FROM personas WHERE LOWER(nombre) LIKE LOWER('%juan%');

-- Por nivel educativo
SELECT p.*, ne.nombre as nivel
FROM personas p
JOIN niveles_educativos ne ON p.nivel_educativo_id = ne.id
WHERE ne.codigo = 'LIC';
```

### **Estadísticas de Accesos**
```sql
-- Accesos hoy
SELECT COUNT(*) as total_accesos_hoy
FROM accesos
WHERE DATE(fecha_hora) = CURRENT_DATE;

-- Top 10 estudiantes con más accesos
SELECT p.nombre, COUNT(a.id) as total_accesos
FROM accesos a
JOIN personas p ON a.id_persona = p.id_persona
GROUP BY p.id_persona, p.nombre
ORDER BY total_accesos DESC
LIMIT 10;
```

### **Activar/Desactivar Estudiantes**
```sql
-- Activar un estudiante
UPDATE personas SET activo = true WHERE id_persona = '000001443';

-- Desactivar un estudiante
UPDATE personas SET activo = false WHERE id_persona = '000001443';

-- Desactivar todos
UPDATE personas 
SET activo = false 
WHERE tipo_persona_id = (SELECT id FROM tipos_persona WHERE codigo = 'EST');
```

---

### **Archivos de Configuración**

**config_postgres.py:**
```python
POSTGRES_CONFIG = {
    'host': '192.168.6.69',
    'port': 5432,
    'database': 'gestion_Campus',
    'user': 'postgres',
    'password': 'your_password'
}
```

### **Archivos .spec para PyInstaller**

Incluidos en el proyecto:
- `acceso_uni_camp.spec`
- `acceso_bach_camp.spec`
- `gestion_estudiantes.spec`

### **Dependencias Python**
```txt
psycopg2==2.9.7
Pillow>=10.0.0
matplotlib>=3.7.0
pandas>=2.0.0
seaborn>=0.12.0
```

---

##  Solución de Problemas

### **Error: No se conecta a PostgreSQL**
```python
# Verificar:
1. PostgreSQL está ejecutándose
2. IP y puerto correctos en config_postgres.py
3. Firewall permite conexión al puerto 5432
4. Usuario tiene permisos en la BD
```

### **Error: No reconoce tarjeta NFC**
```python
# Verificar:
1. Lector NFC conectado por USB
2. Drivers instalados correctamente
3. Probar entrada manual primero
4. Verificar formato NFC en BD (decimal vs hex)
```

### **Error: No muestra fotos**
```python
# Verificar:
1. Carpeta 'fotos/' existe en directorio correcto
2. Nombres de archivo coinciden con id_persona
3. Formato de imagen: JPG, PNG, JPEG
4. Permisos de lectura en carpeta
```

### **Error: Usuario bloqueado sigue accediendo**
```python
# Verificar:
1. Campo activo = false en BD
2. No es usuario especial (000001, 000111111)
3. Actualizar tabla: UPDATE personas SET activo = false...
4. Reiniciar aplicación de acceso
```
