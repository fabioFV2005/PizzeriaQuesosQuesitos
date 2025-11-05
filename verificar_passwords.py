"""
Script de verificación y corrección de passwords
Verifica que los hashes en la base de datos sean compatibles con Werkzeug
y opcionalmente genera nuevos hashes si es necesario.
"""

import mysql.connector
from werkzeug.security import check_password_hash, generate_password_hash
import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Configuración de la base de datos
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'pizzeria_db')
}

# Contraseñas de prueba conocidas
PASSWORDS_PRUEBA = {
    'admin': 'admin123',
    'vendedor': 'vendedor123'
}

def conectar_db():
    """Conectar a la base de datos"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"❌ Error de conexión: {err}")
        return None

def verificar_hash(stored_hash, password):
    """Verificar si un hash es válido y compatible"""
    if not stored_hash or stored_hash.strip() == '':
        return False, "Hash vacío"
    
    try:
        is_valid = check_password_hash(stored_hash, password)
        return is_valid, "Válido" if is_valid else "Contraseña incorrecta"
    except Exception as e:
        return False, f"Error: {str(e)}"

def analizar_usuarios():
    """Analizar todos los usuarios y sus hashes"""
    conn = conectar_db()
    if not conn:
        return
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, username, rol, password, activo FROM usuarios")
    usuarios = cursor.fetchall()
    
    print("\n" + "="*80)
    print("ANÁLISIS DE PASSWORDS EN LA BASE DE DATOS")
    print("="*80 + "\n")
    
    problemas = []
    
    for usuario in usuarios:
        username = usuario['username']
        stored_hash = usuario['password']
        rol = usuario['rol']
        activo = usuario['activo']
        
        print(f"👤 Usuario: {username} (Rol: {rol}, Activo: {activo})")
        print(f"   Hash: {stored_hash[:50]}..." if len(stored_hash) > 50 else f"   Hash: {stored_hash}")
        
        # Determinar qué contraseña probar
        password_prueba = PASSWORDS_PRUEBA.get(rol, PASSWORDS_PRUEBA.get(username, None))
        
        if password_prueba:
            valido, mensaje = verificar_hash(stored_hash, password_prueba)
            
            if valido:
                print(f"   ✅ Hash válido y compatible con Werkzeug")
                print(f"   🔑 Contraseña verificada: '{password_prueba}'")
            else:
                print(f"   ⚠️  Problema: {mensaje}")
                problemas.append({
                    'id': usuario['id'],
                    'username': username,
                    'rol': rol,
                    'error': mensaje,
                    'password_sugerida': password_prueba
                })
        else:
            print(f"   ℹ️  No hay contraseña de prueba definida para este usuario")
        
        print()
    
    cursor.close()
    conn.close()
    
    return problemas

def generar_nuevos_hashes():
    """Generar hashes nuevos compatibles con Werkzeug"""
    print("\n" + "="*80)
    print("GENERACIÓN DE NUEVOS HASHES (compatibles con Werkzeug)")
    print("="*80 + "\n")
    
    for username, password in PASSWORDS_PRUEBA.items():
        new_hash = generate_password_hash(password)
        print(f"Usuario: {username}")
        print(f"Contraseña: {password}")
        print(f"Nuevo Hash: {new_hash}")
        print(f"\nSQL para actualizar:")
        print(f"UPDATE usuarios SET password = '{new_hash}' WHERE username = '{username}' OR rol = '{username}';")
        print("-" * 80 + "\n")

def corregir_passwords_interactivo(problemas):
    """Ofrecer corrección interactiva de passwords"""
    if not problemas:
        print("\n✅ ¡No se encontraron problemas! Todos los hashes son válidos.\n")
        return
    
    print("\n" + "="*80)
    print(f"⚠️  SE ENCONTRARON {len(problemas)} USUARIO(S) CON PROBLEMAS")
    print("="*80 + "\n")
    
    for problema in problemas:
        print(f"Usuario: {problema['username']} (ID: {problema['id']})")
        print(f"Error: {problema['error']}")
        print()
    
    respuesta = input("¿Deseas generar nuevos hashes para corregir estos usuarios? (s/n): ").lower()
    
    if respuesta == 's':
        generar_nuevos_hashes()
        print("\n📋 Copia los comandos SQL de arriba y ejecútalos en tu base de datos.")
        print("   O ejecuta el script 'actualizar_passwords_generados.sql' que se generará.\n")
        
        # Generar archivo SQL
        generar_archivo_sql(problemas)

def generar_archivo_sql(problemas):
    """Generar archivo SQL con los updates necesarios"""
    with open('actualizar_passwords_generados.sql', 'w', encoding='utf-8') as f:
        f.write("-- Script generado automáticamente para actualizar passwords\n")
        f.write("-- Generado por verificar_passwords.py\n\n")
        f.write(f"USE {DB_CONFIG['database']};\n\n")
        
        for problema in problemas:
            password = problema['password_sugerida']
            new_hash = generate_password_hash(password)
            username = problema['username']
            
            f.write(f"-- Usuario: {username}\n")
            f.write(f"UPDATE usuarios SET password = '{new_hash}' WHERE id = {problema['id']};\n\n")
        
        f.write("SELECT 'Passwords actualizados correctamente' as mensaje;\n")
        f.write("SELECT id, username, rol, LEFT(password, 30) as password_inicio FROM usuarios;\n")
    
    print(f"✅ Archivo 'actualizar_passwords_generados.sql' generado exitosamente.\n")

if __name__ == "__main__":
    print("\n🔐 VERIFICADOR DE PASSWORDS - Don Oscar Pizzería")
    print("=" * 80)
    
    # Paso 1: Analizar usuarios existentes
    problemas = analizar_usuarios()
    
    # Paso 2: Ofrecer corrección si hay problemas
    if problemas:
        corregir_passwords_interactivo(problemas)
    else:
        print("\n✅ Todos los hashes de password son válidos y compatibles.")
        print("   No se requiere ninguna acción.\n")
