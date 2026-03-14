import subprocess
import os
import glob
from datetime import datetime
from config_postgres import POSTGRES_CONFIG

def encontrar_pg_dump():
    """Encontrar la ubicación de pg_dump en el sistema"""
    
    # Intentar comando directo primero
    try:
        result = subprocess.run(['pg_dump', '--version'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            return 'pg_dump'
    except FileNotFoundError:
        pass
    
    # Buscar en ubicaciones comunes de PostgreSQL en Windows
    postgres_paths = [
        r"C:\Program Files\PostgreSQL\*\bin\pg_dump.exe",
        r"C:\Program Files (x86)\PostgreSQL\*\bin\pg_dump.exe",
        r"C:\PostgreSQL\*\bin\pg_dump.exe",
        r"C:\Program Files\PostgreSQL\bin\pg_dump.exe",
        r"C:\Program Files (x86)\PostgreSQL\bin\pg_dump.exe"
    ]
    
    for pattern in postgres_paths:
        matches = glob.glob(pattern)
        if matches:
            # Usar la versión más reciente encontrada
            return max(matches)
    
    return None

def crear_respaldo_bd():
    """Crear respaldo de la base de datos PostgreSQL"""
    
    print("=== RESPALDO BASE DE DATOS POSTGRES ===")
    
    # Buscar pg_dump
    pg_dump_path = encontrar_pg_dump()
    if not pg_dump_path:
        print(" Error: No se encontró pg_dump en el sistema")
        print(" Opciones:")
        print("   1. Instalar PostgreSQL cliente")
        print("   2. Usar pgAdmin para hacer el respaldo")
        print("   3. Agregar PostgreSQL al PATH del sistema")
        return False
    
    print(f" Usando pg_dump: {pg_dump_path}")
    
    # Obtener configuración
    host = POSTGRES_CONFIG.get('host', 'localhost')
    port = POSTGRES_CONFIG.get('port', 5432)
    database = POSTGRES_CONFIG.get('dbname') or POSTGRES_CONFIG.get('database')
    user = POSTGRES_CONFIG.get('user')
    password = POSTGRES_CONFIG.get('password')
    
    if not all([database, user]):
        print("Error: Configuración de base de datos incompleta")
        return False
    
    # Crear nombre de archivo con fecha y hora
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre_respaldo = f"respaldo_{database}_{timestamp}"
    
    print(f" Base de datos: {database}")
    print(f" Host: {host}:{port}")
    print(f" Usuario: {user}")
    print()
    
    # Opciones de respaldo
    print("Selecciona el tipo de respaldo:")
    print("1. SQL plano (.sql) - Compatible con cualquier PostgreSQL")
    print("2. Formato personalizado (.backup) - Más eficiente, solo PostgreSQL")
    print("3. Ambos formatos")
    
    try:
        opcion = input("\nIngresa tu opción (1-3): ").strip()
    except KeyboardInterrupt:
        print("\n Operación cancelada")
        return False
    
    # Configurar variable de entorno para password
    env = os.environ.copy()
    if password:
        env['PGPASSWORD'] = password
    
    exito = True
    
    if opcion in ['1', '3']:
        # Respaldo en formato SQL
        archivo_sql = f"{nombre_respaldo}.sql"
        print(f"\n Creando respaldo SQL: {archivo_sql}")
        
        comando_sql = [
            pg_dump_path,
            '-h', host,
            '-p', str(port),
            '-U', user,
            '-d', database,
            '--verbose',
            '--no-password'
        ]
        
        try:
            with open(archivo_sql, 'w', encoding='utf-8') as f:
                result = subprocess.run(
                    comando_sql,
                    stdout=f,
                    stderr=subprocess.PIPE,
                    text=True,
                    env=env
                )
            
            if result.returncode == 0:
                size = os.path.getsize(archivo_sql) / (1024 * 1024)  # MB
                print(f" Respaldo SQL creado: {archivo_sql} ({size:.1f} MB)")
            else:
                print(f" Error creando respaldo SQL: {result.stderr}")
                exito = False
                
        except FileNotFoundError:
            print(" Error: pg_dump no encontrado. Asegúrate de que PostgreSQL esté instalado y en PATH")
            exito = False
        except Exception as e:
            print(f" Error inesperado: {e}")
            exito = False
    
    if opcion in ['2', '3']:
        # Respaldo en formato personalizado
        archivo_backup = f"{nombre_respaldo}.backup"
        print(f"\n Creando respaldo personalizado: {archivo_backup}")
        
        comando_backup = [
            pg_dump_path,
            '-h', host,
            '-p', str(port),
            '-U', user,
            '-d', database,
            '-Fc',  # Formato personalizado con compresión
            '--verbose',
            '--no-password',
            '-f', archivo_backup
        ]
        
        try:
            result = subprocess.run(
                comando_backup,
                stderr=subprocess.PIPE,
                text=True,
                env=env
            )
            
            if result.returncode == 0:
                size = os.path.getsize(archivo_backup) / (1024 * 1024)  # MB
                print(f" Respaldo personalizado creado: {archivo_backup} ({size:.1f} MB)")
            else:
                print(f" Error creando respaldo personalizado: {result.stderr}")
                exito = False
                
        except FileNotFoundError:
            print(" Error: pg_dump no encontrado. Asegúrate de que PostgreSQL esté instalado y en PATH")
            exito = False
        except Exception as e:
            print(f" Error inesperado: {e}")
            exito = False
    
    if opcion not in ['1', '2', '3']:
        print(" Opción inválida")
        return False
    
    if exito:
        print(f"\n ¡Respaldo completado exitosamente!")
        print(f" Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        
        # Mostrar comandos para restaurar
        print(f"\n Para restaurar el respaldo:")
        if opcion in ['1', '3']:
            print(f"   SQL: psql -h {host} -U {user} -d nueva_base_datos < {nombre_respaldo}.sql")
        if opcion in ['2', '3']:
            print(f"   Personalizado: pg_restore -h {host} -U {user} -d nueva_base_datos {nombre_respaldo}.backup")
        
    return exito

def mostrar_info_comandos():
    """Mostrar información sobre comandos de respaldo"""
    print("\n INFORMACIÓN ADICIONAL:")
    print("\n Comandos manuales de pg_dump:")
    print("   • Respaldo básico:")
    print("     pg_dump -U usuario -d base_datos > respaldo.sql")
    print("\n   • Respaldo con compresión:")
    print("     pg_dump -U usuario -d base_datos -Fc > respaldo.backup")
    print("\n   • Solo estructura (sin datos):")
    print("     pg_dump -U usuario -d base_datos --schema-only > estructura.sql")
    print("\n   • Solo datos (sin estructura):")
    print("     pg_dump -U usuario -d base_datos --data-only > datos.sql")
    print("\n   • Tabla específica:")
    print("     pg_dump -U usuario -d base_datos -t nombre_tabla > tabla.sql")
    
    print("\n Comandos de restauración:")
    print("   • Desde SQL:")
    print("     psql -U usuario -d base_datos < respaldo.sql")
    print("\n   • Desde formato personalizado:")
    print("     pg_restore -U usuario -d base_datos respaldo.backup")

def main():
    """Función principal"""
    try:
        if crear_respaldo_bd():
            mostrar_info_comandos()
    except KeyboardInterrupt:
        print("\n Operación cancelada por el usuario")
    except Exception as e:
        print(f" Error inesperado: {e}")
    
    input("\nPresiona Enter para salir...")

if __name__ == "__main__":
    main()