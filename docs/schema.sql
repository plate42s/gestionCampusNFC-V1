-- ==============================================
-- SISTEMA DE CONTROL DE ACCESO CAMPUS - NFC
-- Schema de Base de Datos PostgreSQL
-- ==============================================

-- ==============================================
-- TABLA: usuarios (credenciales de acceso)
-- ==============================================
CREATE TABLE IF NOT EXISTS usuarios (
    id SERIAL PRIMARY KEY,
    username VARCHAR(40) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==============================================
-- TABLA: niveles_educativos (catálogo de niveles)
-- ==============================================
CREATE TABLE IF NOT EXISTS niveles_educativos (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(10) UNIQUE NOT NULL,
    nombre VARCHAR(40) NOT NULL,
    descripcion TEXT
);

-- ==============================================
-- TABLA: tipos_persona (clasificación del personal del campus)
-- ==============================================
CREATE TABLE IF NOT EXISTS tipos_persona (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(20) UNIQUE NOT NULL,
    nombre VARCHAR(40) NOT NULL,
    descripcion TEXT
);

-- ==============================================
-- TABLA: carreras (catálogo de carreras/especialidades)
-- ==============================================
CREATE TABLE IF NOT EXISTS carreras (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(20) UNIQUE NOT NULL,
    nombre VARCHAR(70) NOT NULL,
    nivel_educativo_id INTEGER REFERENCES niveles_educativos(id),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==============================================
-- TABLA: modalidades_turnos
-- ==============================================
CREATE TABLE IF NOT EXISTS modalidades_turnos (
    id SERIAL PRIMARY KEY,
    nivel_educativo_id INTEGER REFERENCES niveles_educativos(id) NOT NULL,
    tipo VARCHAR(20) NOT NULL,
    valor VARCHAR(40) NOT NULL
);

-- ==============================================
-- TABLA: personas (estudiantes/personal del campus)
-- ==============================================
CREATE TABLE IF NOT EXISTS personas (
    id_persona VARCHAR(20) PRIMARY KEY,
    
    -- Información personal
    nombre VARCHAR(100) NOT NULL,
    email VARCHAR(40) UNIQUE,
    
    -- Clasificación institucional
    tipo_persona_id INTEGER REFERENCES tipos_persona(id) NOT NULL,
    nivel_educativo_id INTEGER REFERENCES niveles_educativos(id) NOT NULL,
    carrera_id INTEGER REFERENCES carreras(id),
    
    modalidad_turno_id INTEGER REFERENCES modalidades_turnos(id),
    grupo VARCHAR(10),

    -- Vigencia y estado
    fecha_vigencia VARCHAR(25),
    activo BOOLEAN DEFAULT TRUE,
    
    -- Archivos multimedia
    foto_path TEXT,
    nfc_id VARCHAR(20),
    
    -- Estatus de colegiatura
    estatus_colegiatura VARCHAR(20), 
    
    -- Auditoría
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==============================================
-- TABLA: roles (para futuras expansiones)
-- ==============================================
CREATE TABLE IF NOT EXISTS roles (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(40) NOT NULL UNIQUE,
    descripcion TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==============================================
-- TABLA: vehiculos (registro de autos/motos)
-- ==============================================
CREATE TABLE IF NOT EXISTS vehiculos (
    id SERIAL PRIMARY KEY,
    id_persona VARCHAR(20) REFERENCES personas(id_persona),
    tipo VARCHAR(20) NOT NULL,
    marca VARCHAR(40),
    modelo VARCHAR(40),
    placa VARCHAR(20),
    color VARCHAR(20),
    estatus_estacionamiento VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==============================================
-- TABLA: accesos (histórico de entradas/salidas)
-- ==============================================
CREATE TABLE IF NOT EXISTS accesos (
    id SERIAL PRIMARY KEY,
    id_persona VARCHAR(20) REFERENCES personas(id_persona),
    tipo_acceso VARCHAR(10) NOT NULL,
    fecha_hora TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==============================================
-- TABLA: historial_credenciales
-- ==============================================
CREATE TABLE IF NOT EXISTS historial_credenciales (
    id SERIAL PRIMARY KEY,
    id_persona VARCHAR(20) REFERENCES personas(id_persona),
    tipo_credencial VARCHAR(20) NOT NULL,
    fecha_emision TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    motivo TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==============================================
-- ÍNDICES PARA OPTIMIZACIÓN
-- ==============================================
CREATE INDEX IF NOT EXISTS idx_personas_nombre ON personas(nombre);
CREATE INDEX IF NOT EXISTS idx_personas_email ON personas(email);
CREATE INDEX IF NOT EXISTS idx_personas_tipo ON personas(tipo_persona_id);
CREATE INDEX IF NOT EXISTS idx_personas_nivel ON personas(nivel_educativo_id);
CREATE INDEX IF NOT EXISTS idx_personas_carrera ON personas(carrera_id);
CREATE INDEX IF NOT EXISTS idx_personas_vigencia ON personas(fecha_vigencia);
CREATE INDEX IF NOT EXISTS idx_personas_colegiatura ON personas(estatus_colegiatura);
CREATE INDEX IF NOT EXISTS idx_usuarios_username ON usuarios(username);
CREATE INDEX IF NOT EXISTS idx_carreras_codigo ON carreras(codigo);
CREATE INDEX IF NOT EXISTS idx_niveles_codigo ON niveles_educativos(codigo);
CREATE INDEX IF NOT EXISTS idx_tipos_persona_codigo ON tipos_persona(codigo);
CREATE INDEX IF NOT EXISTS idx_vehiculos_persona ON vehiculos(id_persona);
CREATE INDEX IF NOT EXISTS idx_accesos_persona ON accesos(id_persona);
CREATE INDEX IF NOT EXISTS idx_historial_credenciales_persona ON historial_credenciales(id_persona);
CREATE INDEX IF NOT EXISTS idx_historial_credenciales_fecha ON historial_credenciales(fecha_emision);
CREATE INDEX IF NOT EXISTS idx_modalidad_turno ON personas(modalidad_turno_id);

-- ==============================================
-- FUNCIONES Y TRIGGERS
-- ==============================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

DROP TRIGGER IF EXISTS update_personas_updated_at ON personas;
CREATE TRIGGER update_personas_updated_at
    BEFORE UPDATE ON personas
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ==============================================
-- DATOS INICIALES (CATÁLOGOS)
-- ==============================================

-- Niveles educativos
INSERT INTO niveles_educativos(codigo, nombre, descripcion)
VALUES 
('BAC', 'Bachillerato', 'Bachillerato General'),
('LIC', 'Licenciatura', 'Estudios de licenciatura'),
('MAE', 'Maestría', 'Estudios de posgrado a nivel maestría')
ON CONFLICT DO NOTHING;

-- Turnos para Bachillerato
INSERT INTO modalidades_turnos (nivel_educativo_id, tipo, valor)
VALUES
(1, 'TURNO', 'Matutino'),
(1, 'TURNO', 'Vespertino')
ON CONFLICT DO NOTHING;

-- Modalidades para Licenciatura
INSERT INTO modalidades_turnos (nivel_educativo_id, tipo, valor)
VALUES
(2, 'MODALIDAD', 'Escolarizado'),
(2, 'MODALIDAD', 'Sabatino')
ON CONFLICT DO NOTHING;

-- Tipos de persona
INSERT INTO tipos_persona (codigo, nombre, descripcion)
VALUES 
('EST', 'Estudiante', 'Alumno inscrito en el campus'),
('DOC', 'Docente', 'Personal académico: maestros y profesores'),
('ADM-LAB', 'Administrador de Laboratorios', 'Encargado de los laboratorios'),
('ADM-ASESOR', 'Asesor Comercial', 'Atiende procesos de promoción y captación'),
('ADM-CONTROL', 'Auxiliar de Control Escolar', 'Soporte administrativo escolar'),
('ADM-BIBLIO', 'Bibliotecario', 'Encargado de biblioteca'),
('ADM-CAJERO', 'Cajero', 'Encargado de caja'),
('ADM-CONSER', 'Conserje', 'Apoyo general en instalaciones'),
('ADM-CORD-ACAD', 'Coordinador Académico', 'Gestión académica'),
('ADM-CORD-ADM', 'Coordinador Administrativo', 'Gestión administrativa'),
('ADM-CORD-COM', 'Coordinador Comercial', 'Gestión comercial'),
('ADM-CORD-CTRL', 'Coordinador de Control Escolar', 'Gestión del control escolar'),
('ADM-CORD-SALUD', 'Coordinador de Salud', 'Atención médica y salud'),
('ADM-INT', 'Intendencia', 'Servicio de limpieza y apoyo'),
('ADM-MANT', 'Mantenimiento', 'Soporte de instalaciones'),
('ADM-PREF', 'Prefecto', 'Supervisión de alumnos'),
('ADM-RECT', 'Rectora', 'Máxima autoridad institucional'),
('ADM-SUBDIR', 'Subdirector', 'Dirección académica o administrativa secundaria')
ON CONFLICT DO NOTHING;

-- Carreras - Bachillerato
INSERT INTO carreras (codigo, nombre, nivel_educativo_id)
VALUES 
('BAC-GRAL', 'Bachillerato', 1)
ON CONFLICT DO NOTHING;

-- Carreras - Licenciaturas
INSERT INTO carreras (codigo, nombre, nivel_educativo_id)
VALUES
('LIC-ADM-TUR', 'Administración de Empresas Turísticas', 2),
('LIC-ADM-EMP', 'Administración de Empresas', 2),
('LIC-ADM-TI', 'Administración de Tecnologías de la Información', 2),
('LIC-ARQ', 'Arquitectura', 2),
('LIC-COM', 'Ciencias de la Comunicación', 2),
('LIC-COM-INT', 'Comercio Internacional', 2),
('LIC-CONT', 'Contaduría Pública', 2),
('LIC-DER', 'Derecho', 2),
('LIC-DIS-GRAF', 'Diseño Gráfico', 2),
('LIC-GAST', 'Gastronomía', 2),
('LIC-IMR', 'Ingeniería en Manufactura y Robótica', 2),
('LIC-IIS', 'Ingeniería Industrial y de Sistemas', 2),
('LIC-ISC', 'Ingeniería en Sistemas Computacionales', 2),
('LIC-MERC', 'Mercadotecnia', 2),
('LIC-PED', 'Pedagogía', 2),
('LIC-NEG-DIG', 'Licenciatura en Negocios Digitales', 2),
('LIC-MERC-DIG', 'Licenciatura en Mercadotecnia y Diseño Digital', 2),
('LIC-IDS', 'Ingeniería en Desarrollo de Software y Aplicaciones', 2),
('LIC-CIB-TELE', 'Ingeniería en Ciberseguridad y Telecomunicaciones', 2),
('LIC-ENF', 'Enfermería', 2),
('LIC-FISIO', 'Fisioterapia', 2),
('LIC-NUT', 'Nutrición', 2),
('LIC-PSI', 'Psicología', 2)
ON CONFLICT DO NOTHING;

-- Carreras - Maestrías
INSERT INTO carreras (codigo, nombre, nivel_educativo_id)
VALUES
('MAE-ADM-NEG', 'Maestría en Administración de Negocios', 3),
('MAE-ADM-FIN', 'Maestría en Administración y Finanzas', 3),
('MAE-ADM-SAL', 'Maestría en Administración de los Servicios de Salud', 3),
('MAE-DER-ADM-FISC', 'Maestría en Derecho Administrativo y Fiscal', 3),
('MAE-DER-CONST', 'Maestría en Derecho Constitucional y Amparo', 3),
('MAE-DER-CORP', 'Maestría en Derecho Corporativo', 3),
('MAE-DER-LAB', 'Maestría en Derecho Laboral', 3),
('MAE-DER-PP', 'Maestría en Derecho Procesal Penal', 3),
('MAE-DER-JUORAL', 'Maestría en Derecho y Juicios Orales', 3),
('MAE-EDU-DOC', 'Maestría en Educación y Docencia', 3),
('MAE-GES-PROY', 'Maestría en Gestión de Proyectos', 3),
('MAE-GES-TH', 'Maestría en Gestión y Talento Humano', 3),
('MAE-GES-EDU', 'Maestría en Gestión Educativa', 3),
('MAE-MERC', 'Maestría en Mercadotecnia', 3)
ON CONFLICT DO NOTHING;
