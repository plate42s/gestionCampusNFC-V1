#  Configuración de Base de Datos

## Requisitos

- PostgreSQL 12 o superior
- Usuario con permisos para crear bases de datos
- Acceso a máquina con PostgreSQL instalado

## Creación de la Base de Datos

### 1. Conectarse a PostgreSQL

```bash
# En la terminal
psql -U postgres
```

### 2. Crear la Base de Datos

```sql
CREATE DATABASE gestion_Campus;
```

### 3. Ejecutar el Schema SQL

```bash
# El archivo schema.sql contiene:
# - Creación de todas las tablas
# - Índices para optimización
# - Funciones y triggers
# - Datos iniciales (catálogos)

psql -U postgres -d gestion_Campus -f docs/schema.sql
```

Este comando creará automáticamente:
-  10 tablas principales
-  14 índices para búsqueda rápida
-  Triggers para auditoría (updated_at)
-  Catálogos de datos iniciales (niveles, carreras, tipos de persona, etc.)

### 4. Validar Instalación

### Archivo: `.env`

```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=gestion_Campus
DB_USER=postgres
DB_PASSWORD=your_password
```

### Archivo: `config_postgres.py`

El archivo `config_postgres.py` lee automáticamente las variables de entorno de `.env`:

```python
# Valores por defecto
DB_HOST defaults to: localhost
DB_PORT defaults to: 5432
DB_NAME defaults to: gestion_Campus
DB_USER defaults to: postgres
```

## Validar Conexión

```bash
python test_conexion.py
```

Salida esperada:
```
 Conexión exitosa a PostgreSQL
Base de datos: gestion_Campus
Versión: PostgreSQL 12.x.x
```

## Estructura de Tablas

Las tablas se crean automáticamente al ejecutar:

```bash
psql -U postgres -d gestion_Campus -f schema.sql
```

### Tablas Principales

**personas**
- id_persona (PK)
- nombre (TEXT)
- nfc_id (VARCHAR)
- carrera_id (FK)
- nivel_educativo_id (FK)
- activo (BOOLEAN)
- foto_path (TEXT)
- created_at (TIMESTAMP)
- updated_at (TIMESTAMP)

**accesos**
- id (PK)
- id_persona (FK)
- fecha_acceso (TIMESTAMP)
- tipo_acceso (VARCHAR)

**niveles_educativos, carreras, tipos_persona, etc.**

## Backup y Restauración

### Crear Backup

```bash
pg_dump -U postgres -d gestion_Campus > backup_gestion_campus.sql
```

### Restaurar Backup

```bash
psql -U postgres -d gestion_Campus < backup_gestion_campus.sql
```

## Troubleshooting

### "Connection refused"

```bash
# Verificar que PostgreSQL está corriendo
# macOS
brew services list

# Linux
sudo systemctl status postgresql

# Windows
# Verificar en Servicios de Windows
```

### "Role does not exist"

```sql
-- Crear nuevo usuario en PostgreSQL
CREATE ROLE postgres WITH LOGIN PASSWORD 'your_password';
ALTER ROLE postgres CREATEDB;
```

### "Database does not exist"

```bash
psql -U postgres -c "CREATE DATABASE gestion_Campus;"
```
