#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Prueba de Conexión a PostgreSQL
Este script prueba la conexión a la base de datos antes de ejecutar la aplicación principal.
"""

import os
import sys

def test_connection():
    """Probar conexión a PostgreSQL"""
    
    print("=" * 50)
    print("PRUEBA DE CONEXIÓN A POSTGRESQL")
    print("=" * 50)
    
    try:
        # Importar psycopg2
        print("1. Verificando psycopg2... ", end="")
        import psycopg2
        print("✅ OK")
        
        # Cargar configuración
        print("2. Cargando configuración... ", end="")
        try:
            from config_postgres import POSTGRES_CONFIG, USE_POSTGRES
            print("✅ OK")
        except ImportError:
            print("❌ ERROR")
            print("   No se encontró config_postgres.py")
            return False
        
        if not USE_POSTGRES:
            print("❌ PostgreSQL deshabilitado en configuración")
            return False
        
        # Mostrar configuración
        print("3. Configuración:")
        print(f"   Host: {POSTGRES_CONFIG['host']}")
        print(f"   Puerto: {POSTGRES_CONFIG['port']}")
        print(f"   Base de datos: {POSTGRES_CONFIG['dbname']}")
        print(f"   Usuario: {POSTGRES_CONFIG['user']}")
        print(f"   Contraseña: {'*' * len(POSTGRES_CONFIG['password'])}")
        
        # Probar conexión
        print("4. Probando conexión... ", end="")
        conn = psycopg2.connect(**POSTGRES_CONFIG)
        cursor = conn.cursor()
        print("✅ OK")
        
        # Probar consulta
        print("5. Probando consulta... ", end="")
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        print("✅ OK")
        print(f"   PostgreSQL: {version[0][:50]}...")
        
        # Verificar tablas
        print("6. Verificando tablas... ", end="")
        cursor.execute("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'public' AND table_name = 'personas'
        """)
        
        if cursor.fetchone():
            print("✅ OK")
            
            # Contar registros
            cursor.execute("SELECT COUNT(*) FROM personas")
            count = cursor.fetchone()[0]
            print(f"   Registros en tabla personas: {count}")
        else:
            print("❌ ERROR")
            print("   Tabla 'personas' no encontrada")
            return False
        
        conn.close()
        
        print("=" * 50)
        print("✅ CONEXIÓN EXITOSA - LISTA PARA USAR")
        print("=" * 50)
        return True
        
    except psycopg2.OperationalError as e:
        print("❌ ERROR DE CONEXIÓN")
        print(f"   {e}")
        print("\nPosibles soluciones:")
        print("1. Verificar que PostgreSQL esté ejecutándose")
        print("2. Verificar host/IP en config_postgres.py")
        print("3. Verificar credenciales de usuario")
        print("4. Verificar conectividad de red")
        return False
        
    except Exception as e:
        print("❌ ERROR INESPERADO")
        print(f"   {e}")
        return False

def main():
    """Función principal"""
    
    # Cambiar al directorio del script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    success = test_connection()
    
    if success:
        input("\nPresione Enter para continuar...")
    else:
        print("\n" + "=" * 50)
        print("❌ CONFIGURAR ANTES DE USAR LA APLICACIÓN")
        print("=" * 50)
        input("\nPresione Enter para salir...")

if __name__ == "__main__":
    main()