from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import mysql.connector
from mysql.connector import Error
from datetime import datetime, timedelta, date
from functools import wraps
import os
import json
from decimal import Decimal

app = Flask(__name__)
app.secret_key = 'tu_clave_secreta_aqui_cambiar_en_produccion'
app.config['UPLOAD_FOLDER'] = 'static/imgs/productos'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Configuración de la base de datos
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',  # Cambiar según tu configuración
    'database': 'pizzeria_db',
    'charset': 'utf8mb4',
    'collation': 'utf8mb4_unicode_ci'
}

# Crear directorio de uploads si no existe
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def get_db_connection():
    """Obtener conexión a la base de datos"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        print(f"Error conectando a MySQL: {e}")
        return None


def safe_float(value, default=0.0):
    try:
        if value is None:
            return float(default)
        return float(value)
    except Exception:
        return float(default)


def verify_password(stored_hash, password):
    """Verifica un password contra el hash almacenado de forma segura.
    Devuelve True si coincide, False en caso contrario. Captura formatos de hash
    desconocidos y evita que la app rompa con ValueError.
    """
    if not stored_hash or not isinstance(stored_hash, str):
        return False
    try:
        return check_password_hash(stored_hash, password)
    except ValueError as e:
        # Hash en formato no reconocido por Werkzeug (ej. 'scrypt:...').
        # Registrar para diagnóstico y requerir migración de hashes a bcrypt/pbkdf2.
        print(f"verify_password: hash format not supported: {e}")
        return False
    except TypeError as e:
        print(f"verify_password: type error during check: {e}")
        return False

def allowed_file(filename):
    """Verificar si el archivo tiene una extensión permitida"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def login_required(f):
    """Decorador para requerir login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Debes iniciar sesión para acceder a esta página', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorador para requerir rol de admin"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Debes iniciar sesión para acceder a esta página', 'warning')
            return redirect(url_for('login'))
        if session.get('rol') != 'admin':
            flash('No tienes permisos para acceder a esta página', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# ============================================================================
# RUTAS DE AUTENTICACIÓN
# ============================================================================

@app.route('/')
def index():
    """Página de inicio - redirige según autenticación"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Página de login"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT u.*, p.nombre as nombre_puesto 
                FROM usuarios u 
                LEFT JOIN puestos p ON u.puesto_id = p.id 
                WHERE u.username = %s AND u.activo = TRUE
            """, (username,))
            user = cursor.fetchone()
            
            if user and verify_password(user.get('password'), password):
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['nombre_completo'] = user['nombre_completo']
                session['rol'] = user['rol']
                session['puesto_id'] = user['puesto_id']
                session['nombre_puesto'] = user['nombre_puesto']
                
                flash(f'Bienvenido, {user["nombre_completo"]}', 'success')
                cursor.close()
                conn.close()
                return redirect(url_for('dashboard'))
            else:
                flash('Usuario o contraseña incorrectos', 'danger')
            
            cursor.close()
            conn.close()
    
    return render_template('auth/login.html')

@app.route('/logout')
def logout():
    """Cerrar sesión"""
    session.clear()
    flash('Sesión cerrada exitosamente', 'info')
    return redirect(url_for('login'))

# ============================================================================
# DASHBOARD PRINCIPAL
# ============================================================================

@app.route('/dashboard')
@login_required
def dashboard():
    """Dashboard principal - diferente para admin y vendedor"""
    conn = get_db_connection()
    if not conn:
        flash('Error de conexión a la base de datos', 'danger')
        return redirect(url_for('login'))
    
    cursor = conn.cursor(dictionary=True)
    
    if session['rol'] == 'admin':
        # Dashboard para administrador
        hoy = date.today()
        hace_semana = hoy - timedelta(days=6)
        hace_mes = hoy - timedelta(days=29)
        
        # Resumen de ventas de hoy
        cursor.execute("""
            SELECT 
                COUNT(DISTINCT puesto_id) as puestos_activos,
                SUM(cantidad_vendida) as total_vendido,
                SUM(cantidad_sobrante) as total_sobras,
                SUM(total) as ingresos_totales
            FROM ventas_diarias
            WHERE fecha = %s
        """, (hoy,))
        resumen_hoy = cursor.fetchone()
        
        # Comparativa con ayer
        ayer = hoy - timedelta(days=1)
        cursor.execute("""
            SELECT SUM(total) as ingresos_ayer
            FROM ventas_diarias
            WHERE fecha = %s
        """, (ayer,))
        resumen_ayer = cursor.fetchone()
        
        # Ventas por puesto hoy
        cursor.execute("""
            SELECT * FROM vista_resumen_diario_puesto
            WHERE fecha = %s
            ORDER BY ingresos_totales DESC
        """, (hoy,))
        ventas_por_puesto = cursor.fetchall()
        
        # Top 10 productos más vendidos hoy
        cursor.execute("""
            SELECT 
                prod.nombre,
                cat.nombre as categoria,
                SUM(v.cantidad_vendida) as total_vendido,
                SUM(v.cantidad_sobrante) as total_sobras,
                SUM(v.total) as ingresos,
                ROUND((SUM(v.cantidad_vendida) / (SUM(v.cantidad_vendida) + SUM(v.cantidad_sobrante))) * 100, 1) as eficiencia
            FROM ventas_diarias v
            JOIN productos prod ON v.producto_id = prod.id
            LEFT JOIN categorias cat ON prod.categoria_id = cat.id
            WHERE v.fecha = %s
            GROUP BY prod.id, prod.nombre, cat.nombre
            ORDER BY total_vendido DESC
            LIMIT 10
        """, (hoy,))
        top_productos = cursor.fetchall()
        
        # Productos con más sobras (mermas) hoy
        cursor.execute("""
            SELECT 
                prod.nombre,
                SUM(v.cantidad_sobrante) as total_sobras,
                SUM(v.cantidad_vendida) as total_vendido,
                SUM(v.cantidad_sobrante * v.precio_unitario) as valor_perdido
            FROM ventas_diarias v
            JOIN productos prod ON v.producto_id = prod.id
            WHERE v.fecha = %s AND v.cantidad_sobrante > 0
            GROUP BY prod.id, prod.nombre
            ORDER BY total_sobras DESC
            LIMIT 5
        """, (hoy,))
        productos_sobras = cursor.fetchall()
        
        # Ventas de la última semana (para gráfica)
        cursor.execute("""
            SELECT 
                fecha,
                SUM(cantidad_vendida) as unidades,
                SUM(total) as ingresos
            FROM ventas_diarias
            WHERE fecha BETWEEN %s AND %s
            GROUP BY fecha
            ORDER BY fecha
        """, (hace_semana, hoy))
        ventas_semana = cursor.fetchall()
        
        # Resumen del mes
        cursor.execute("""
            SELECT 
                SUM(cantidad_vendida) as total_vendido,
                SUM(cantidad_sobrante) as total_sobras,
                SUM(total) as ingresos_totales,
                COUNT(DISTINCT fecha) as dias_operados
            FROM ventas_diarias
            WHERE fecha BETWEEN %s AND %s
        """, (hace_mes, hoy))
        resumen_mes = cursor.fetchone()
        
        # Rentabilidad por puesto (últimos 7 días)
        cursor.execute("""
            SELECT 
                p.nombre,
                COUNT(DISTINCT v.fecha) as dias_activos,
                SUM(v.cantidad_vendida) as total_vendido,
                SUM(v.total) as ingresos,
                ROUND(AVG(v.total), 2) as promedio_diario
            FROM ventas_diarias v
            JOIN puestos p ON v.puesto_id = p.id
            WHERE v.fecha BETWEEN %s AND %s
            GROUP BY p.id, p.nombre
            ORDER BY ingresos DESC
        """, (hace_semana, hoy))
        rentabilidad_puestos = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return render_template('admin/dashboard.html',
                             resumen_hoy=resumen_hoy,
                             resumen_ayer=resumen_ayer,
                             resumen_mes=resumen_mes,
                             ventas_por_puesto=ventas_por_puesto,
                             top_productos=top_productos,
                             productos_sobras=productos_sobras,
                             ventas_semana=ventas_semana,
                             rentabilidad_puestos=rentabilidad_puestos,
                             fecha=hoy)
    else:
        # Dashboard para vendedor
        hoy = date.today()
        puesto_id = session['puesto_id']
        
        if not puesto_id:
            flash('No tienes un puesto asignado. Contacta al administrador.', 'warning')
            cursor.close()
            conn.close()
            return render_template('vendedor/sin_puesto.html')
        
        # Asignaciones de hoy
        cursor.execute("""
            SELECT * FROM vista_asignaciones_detalladas
            WHERE puesto = %s AND fecha = %s
            ORDER BY categoria, producto
        """, (session['nombre_puesto'], hoy))
        asignaciones = cursor.fetchall()

        # Sanitizar datos: asegurar tipos y valores por defecto (precio puede ser NULL en la vista)
        for a in asignaciones:
            # campos esperados: cantidad_asignada, cantidad_vendida, cantidad_sobrante, precio
            try:
                a['cantidad_asignada'] = int(a.get('cantidad_asignada') or 0)
            except Exception:
                a['cantidad_asignada'] = 0
            try:
                a['cantidad_vendida'] = int(a.get('cantidad_vendida') or 0)
            except Exception:
                a['cantidad_vendida'] = 0
            try:
                a['cantidad_sobrante'] = int(a.get('cantidad_sobrante') or 0)
            except Exception:
                a['cantidad_sobrante'] = 0
            # precio puede venir como None
            try:
                a['precio'] = float(a.get('precio') or 0.0)
            except Exception:
                a['precio'] = 0.0
        
        # Resumen del día
        cursor.execute("""
            SELECT 
                SUM(cantidad_vendida) as total_vendido,
                SUM(cantidad_sobrante) as total_sobrante,
                SUM(total) as ingresos_totales,
                COUNT(*) as productos_registrados
            FROM ventas_diarias
            WHERE puesto_id = %s AND fecha = %s
        """, (puesto_id, hoy))
        resumen = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        return render_template('vendedor/dashboard.html',
                             asignaciones=asignaciones,
                             resumen=resumen,
                             fecha=hoy)

# ============================================================================
# GESTIÓN DE PRODUCTOS (ADMIN)
# ============================================================================

@app.route('/admin/productos')
@admin_required
def admin_productos():
    """Listar todos los productos"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT p.*, c.nombre as categoria_nombre
        FROM productos p
        LEFT JOIN categorias c ON p.categoria_id = c.id
        ORDER BY c.orden, p.nombre
    """)
    productos = cursor.fetchall()
    
    cursor.execute("SELECT * FROM categorias ORDER BY orden")
    categorias = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/productos.html', productos=productos, categorias=categorias)

@app.route('/admin/productos/crear', methods=['GET', 'POST'])
@admin_required
def admin_productos_crear():
    """Crear nuevo producto"""
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        descripcion = request.form.get('descripcion')
        categoria_id = request.form.get('categoria_id')
        
        # Procesar imagen
        imagen_filename = None
        if 'imagen' in request.files:
            file = request.files['imagen']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                imagen_filename = f"{timestamp}_{filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], imagen_filename))
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO productos (nombre, descripcion, imagen, categoria_id)
            VALUES (%s, %s, %s, %s)
        """, (nombre, descripcion, imagen_filename, categoria_id))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        flash('Producto creado exitosamente', 'success')
        return redirect(url_for('admin_productos'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM categorias ORDER BY orden")
    categorias = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('admin/productos_form.html', categorias=categorias)

@app.route('/admin/productos/editar/<int:id>', methods=['GET', 'POST'])
@admin_required
def admin_productos_editar(id):
    """Editar producto existente"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        descripcion = request.form.get('descripcion')
        categoria_id = request.form.get('categoria_id')
        activo = request.form.get('activo') == 'on'
        
        # Obtener imagen actual
        cursor.execute("SELECT imagen FROM productos WHERE id = %s", (id,))
        producto_actual = cursor.fetchone()
        imagen_filename = producto_actual['imagen']
        
        # Procesar nueva imagen si se subió
        if 'imagen' in request.files:
            file = request.files['imagen']
            if file and file.filename and allowed_file(file.filename):
                # Eliminar imagen anterior si existe
                if imagen_filename:
                    old_path = os.path.join(app.config['UPLOAD_FOLDER'], imagen_filename)
                    if os.path.exists(old_path):
                        os.remove(old_path)
                
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                imagen_filename = f"{timestamp}_{filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], imagen_filename))
        
        cursor.execute("""
            UPDATE productos 
            SET nombre = %s, descripcion = %s, imagen = %s, 
                categoria_id = %s, activo = %s
            WHERE id = %s
        """, (nombre, descripcion, imagen_filename, categoria_id, activo, id))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        flash('Producto actualizado exitosamente', 'success')
        return redirect(url_for('admin_productos'))
    
    cursor.execute("""
        SELECT * FROM productos WHERE id = %s
    """, (id,))
    producto = cursor.fetchone()
    
    cursor.execute("SELECT * FROM categorias ORDER BY orden")
    categorias = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/productos_form.html', 
                         producto=producto, 
                         categorias=categorias,
                         editar=True)

@app.route('/admin/productos/eliminar/<int:id>', methods=['POST'])
@admin_required
def admin_productos_eliminar(id):
    """Eliminar producto"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Obtener imagen para eliminarla
    cursor.execute("SELECT imagen FROM productos WHERE id = %s", (id,))
    producto = cursor.fetchone()
    
    if producto and producto['imagen']:
        imagen_path = os.path.join(app.config['UPLOAD_FOLDER'], producto['imagen'])
        if os.path.exists(imagen_path):
            os.remove(imagen_path)
    
    cursor.execute("DELETE FROM productos WHERE id = %s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    
    flash('Producto eliminado exitosamente', 'success')
    return redirect(url_for('admin_productos'))

# ============================================================================
# GESTIÓN DE PUESTOS (ADMIN)
# ============================================================================

@app.route('/admin/puestos')
@admin_required
def admin_puestos():
    """Listar todos los puestos"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT p.*, COUNT(u.id) as num_vendedores
        FROM puestos p
        LEFT JOIN usuarios u ON p.id = u.puesto_id AND u.rol = 'vendedor'
        GROUP BY p.id
        ORDER BY p.nombre
    """)
    puestos = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/puestos.html', puestos=puestos)

@app.route('/admin/puestos/crear', methods=['GET', 'POST'])
@admin_required
def admin_puestos_crear():
    """Crear nuevo puesto"""
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        ubicacion = request.form.get('ubicacion')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO puestos (nombre, ubicacion)
            VALUES (%s, %s)
        """, (nombre, ubicacion))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        flash('Puesto creado exitosamente', 'success')
        return redirect(url_for('admin_puestos'))
    
    return render_template('admin/puestos_form.html')

@app.route('/admin/puestos/editar/<int:id>', methods=['GET', 'POST'])
@admin_required
def admin_puestos_editar(id):
    """Editar puesto existente"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        ubicacion = request.form.get('ubicacion')
        activo = request.form.get('activo') == 'on'
        
        cursor.execute("""
            UPDATE puestos 
            SET nombre = %s, ubicacion = %s, activo = %s
            WHERE id = %s
        """, (nombre, ubicacion, activo, id))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        flash('Puesto actualizado exitosamente', 'success')
        return redirect(url_for('admin_puestos'))
    
    cursor.execute("SELECT * FROM puestos WHERE id = %s", (id,))
    puesto = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/puestos_form.html', puesto=puesto, editar=True)

# ============================================================================
# GESTIÓN DE PRECIOS POR PUESTO (ADMIN)
# ============================================================================

@app.route('/admin/precios')
@admin_required
def admin_precios():
    """Gestionar precios por puesto"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM puestos WHERE activo = TRUE ORDER BY nombre")
    puestos = cursor.fetchall()
    
    cursor.execute("""
        SELECT p.*, c.nombre as categoria_nombre
        FROM productos p
        LEFT JOIN categorias c ON p.categoria_id = c.id
        WHERE p.activo = TRUE
        ORDER BY c.orden, p.nombre
    """)
    productos = cursor.fetchall()
    
    # Obtener todos los precios
    cursor.execute("""
        SELECT producto_id, puesto_id, precio
        FROM precios_puestos
    """)
    precios_data = cursor.fetchall()
    
    # Organizar precios en un diccionario
    precios = {}
    for p in precios_data:
        key = f"{p['producto_id']}_{p['puesto_id']}"
        precios[key] = safe_float(p.get('precio'), 0.0)
    
    cursor.close()
    conn.close()
    
    return render_template('admin/precios.html', 
                         puestos=puestos, 
                         productos=productos,
                         precios=precios)

@app.route('/admin/precios/guardar', methods=['POST'])
@admin_required
def admin_precios_guardar():
    """Guardar precios por puesto"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Obtener todos los precios del formulario
    for key, value in request.form.items():
        if key.startswith('precio_'):
            _, producto_id, puesto_id = key.split('_')
            precio = float(value) if value else 0
            
            # Insertar o actualizar precio
            cursor.execute("""
                INSERT INTO precios_puestos (producto_id, puesto_id, precio)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE precio = %s
            """, (producto_id, puesto_id, precio, precio))
    
    conn.commit()
    cursor.close()
    conn.close()
    
    flash('Precios actualizados exitosamente', 'success')
    return redirect(url_for('admin_precios'))

# ============================================================================
# ASIGNACIONES DIARIAS (ADMIN)
# ============================================================================

@app.route('/admin/asignaciones')
@admin_required
def admin_asignaciones():
    """Gestionar asignaciones diarias"""
    fecha_param = request.args.get('fecha')
    if fecha_param:
        try:
            fecha = datetime.strptime(fecha_param, '%Y-%m-%d').date()
        except:
            fecha = date.today()
    else:
        fecha = date.today()
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM puestos WHERE activo = TRUE ORDER BY nombre")
    puestos = cursor.fetchall()
    
    cursor.execute("""
        SELECT p.*, c.nombre as categoria_nombre
        FROM productos p
        LEFT JOIN categorias c ON p.categoria_id = c.id
        WHERE p.activo = TRUE
        ORDER BY c.orden, p.nombre
    """)
    productos = cursor.fetchall()
    
    # Obtener asignaciones existentes para la fecha
    cursor.execute("""
        SELECT puesto_id, producto_id, cantidad
        FROM asignaciones_diarias
        WHERE fecha = %s
    """, (fecha,))
    asignaciones_data = cursor.fetchall()
    
    # Organizar asignaciones en un diccionario
    asignaciones = {}
    for a in asignaciones_data:
        key = f"{a['producto_id']}_{a['puesto_id']}"
        asignaciones[key] = a['cantidad']
    
    cursor.close()
    conn.close()
    
    return render_template('admin/asignaciones.html',
                         puestos=puestos,
                         productos=productos,
                         asignaciones=asignaciones,
                         fecha=fecha)

@app.route('/admin/asignaciones/guardar', methods=['POST'])
@admin_required
def admin_asignaciones_guardar():
    """Guardar asignaciones diarias"""
    fecha = request.form.get('fecha')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Guardar cada asignación
    for key, value in request.form.items():
        if key.startswith('cantidad_'):
            _, producto_id, puesto_id = key.split('_')
            cantidad = int(value) if value else 0
            
            if cantidad > 0:
                cursor.execute("""
                    INSERT INTO asignaciones_diarias (puesto_id, producto_id, fecha, cantidad)
                    VALUES (%s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE cantidad = %s
                """, (puesto_id, producto_id, fecha, cantidad, cantidad))
    
    conn.commit()
    cursor.close()
    conn.close()
    
    flash('Asignaciones guardadas exitosamente', 'success')
    return redirect(url_for('admin_asignaciones', fecha=fecha))

# ============================================================================
# REGISTRO DE VENTAS (VENDEDOR)
# ============================================================================

@app.route('/vendedor/ventas')
@login_required
def vendedor_ventas():
    """Vista de registro de ventas para vendedor"""
    if session['rol'] != 'vendedor':
        return redirect(url_for('dashboard'))
    
    fecha_param = request.args.get('fecha')
    if fecha_param:
        try:
            fecha = datetime.strptime(fecha_param, '%Y-%m-%d').date()
        except:
            fecha = date.today()
    else:
        fecha = date.today()
    
    puesto_id = session['puesto_id']
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Obtener asignaciones del día con toda la información necesaria incluyendo imágenes
    cursor.execute("""
        SELECT 
            a.id as asignacion_id,
            p.id as producto_id,
            p.nombre as producto,
            p.imagen,
            c.nombre as categoria,
            a.cantidad as cantidad_asignada,
            COALESCE(v.cantidad_vendida, 0) as cantidad_vendida,
            COALESCE(a.cantidad - v.cantidad_vendida, a.cantidad) as cantidad_sobrante,
            COALESCE(pr.precio, 0) as precio,
            COALESCE(v.total, 0) as total
        FROM asignaciones_diarias a
        JOIN productos p ON a.producto_id = p.id
        LEFT JOIN categorias c ON p.categoria_id = c.id
        LEFT JOIN ventas_diarias v ON v.puesto_id = a.puesto_id 
            AND v.producto_id = a.producto_id 
            AND v.fecha = a.fecha
        LEFT JOIN precios_puestos pr ON pr.puesto_id = a.puesto_id 
            AND pr.producto_id = p.id
        WHERE a.puesto_id = %s AND a.fecha = %s
        ORDER BY c.nombre, p.nombre
    """, (puesto_id, fecha))
    asignaciones = cursor.fetchall()

    # Normalizar campos numéricos
    for a in asignaciones:
        a['precio'] = float(a.get('precio') or 0)
        a['cantidad_asignada'] = int(a.get('cantidad_asignada') or 0)
        a['cantidad_vendida'] = int(a.get('cantidad_vendida') or 0)
        a['cantidad_sobrante'] = int(a.get('cantidad_sobrante') or 0)
        a['total'] = float(a.get('total') or 0)
    
    cursor.close()
    conn.close()
    
    return render_template('vendedor/ventas.html',
                         asignaciones=asignaciones,
                         fecha=fecha)

@app.route('/vendedor/ventas/registrar', methods=['POST'])
@login_required
def vendedor_ventas_registrar():
    """Registrar venta de un producto"""
    if session['rol'] != 'vendedor':
        return jsonify({'success': False, 'message': 'No autorizado'}), 403
    
    data = request.get_json()
    producto_id = data.get('producto_id')
    fecha = data.get('fecha')
    cantidad_vendida = int(data.get('cantidad_vendida', 0))
    
    puesto_id = session['puesto_id']
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Obtener cantidad asignada
    cursor.execute("""
        SELECT cantidad FROM asignaciones_diarias
        WHERE puesto_id = %s AND producto_id = %s AND fecha = %s
    """, (puesto_id, producto_id, fecha))
    asignacion = cursor.fetchone()
    
    if not asignacion:
        cursor.close()
        conn.close()
        return jsonify({'success': False, 'message': 'No hay asignación para este producto'}), 400
    
    cantidad_asignada = asignacion['cantidad']
    
    # Validar que no se venda más de lo asignado
    if cantidad_vendida > cantidad_asignada:
        cursor.close()
        conn.close()
        return jsonify({'success': False, 'message': 'No puedes vender más de lo asignado'}), 400
    
    # Calcular sobra
    cantidad_sobrante = cantidad_asignada - cantidad_vendida
    
    # Obtener precio
    cursor.execute("""
        SELECT precio FROM precios_puestos
        WHERE producto_id = %s AND puesto_id = %s
    """, (producto_id, puesto_id))
    precio_data = cursor.fetchone()
    # precio_data puede existir pero precio ser NULL -> manejar ambos casos
    precio_unitario = float(precio_data['precio']) if (precio_data and precio_data.get('precio') is not None) else 0.0
    
    # Insertar o actualizar venta
    cursor.execute("""
        INSERT INTO ventas_diarias 
        (puesto_id, producto_id, fecha, cantidad_vendida, cantidad_sobrante, 
         precio_unitario, vendedor_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE 
            cantidad_vendida = %s,
            cantidad_sobrante = %s,
            precio_unitario = %s,
            vendedor_id = %s
    """, (puesto_id, producto_id, fecha, cantidad_vendida, cantidad_sobrante,
          precio_unitario, session['user_id'],
          cantidad_vendida, cantidad_sobrante, precio_unitario, session['user_id']))
    
    conn.commit()
    
    # Obtener totales actualizados
    cursor.execute("""
        SELECT 
            SUM(cantidad_vendida) as total_vendido,
            SUM(total) as ingresos_totales
        FROM ventas_diarias
        WHERE puesto_id = %s AND fecha = %s
    """, (puesto_id, fecha))
    totales = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    return jsonify({
        'success': True,
        'message': 'Venta registrada exitosamente',
        'cantidad_sobrante': cantidad_sobrante,
        'total': cantidad_vendida * precio_unitario,
        'totales': {
            'total_vendido': int(totales['total_vendido']) if totales['total_vendido'] else 0,
            'ingresos_totales': float(totales['ingresos_totales']) if totales['ingresos_totales'] else 0
        }
    })

# ============================================================================
# REPORTES (ADMIN)
# ============================================================================

@app.route('/admin/reportes')
@admin_required
def admin_reportes():
    """Vista de reportes"""
    return render_template('admin/reportes.html')

@app.route('/admin/reportes/diario')
@admin_required
def admin_reportes_diario():
    """Reporte diario"""
    fecha_param = request.args.get('fecha')
    if fecha_param:
        try:
            fecha = datetime.strptime(fecha_param, '%Y-%m-%d').date()
        except:
            fecha = date.today()
    else:
        fecha = date.today()
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Resumen general
    cursor.execute("""
        SELECT 
            SUM(cantidad_vendida) as total_vendido,
            SUM(cantidad_sobrante) as total_sobrante,
            SUM(total) as ingresos_totales,
            COUNT(DISTINCT puesto_id) as puestos_activos
        FROM ventas_diarias
        WHERE fecha = %s
    """, (fecha,))
    resumen = cursor.fetchone()
    
    # Ventas por puesto
    cursor.execute("""
        SELECT * FROM vista_resumen_diario_puesto
        WHERE fecha = %s
        ORDER BY ingresos_totales DESC
    """, (fecha,))
    ventas_por_puesto = cursor.fetchall()
    
    # Detalle de ventas
    cursor.execute("""
        SELECT * FROM vista_ventas_detalladas
        WHERE fecha = %s
        ORDER BY puesto, categoria, producto
    """, (fecha,))
    detalle_ventas = cursor.fetchall()
    
    # Top productos
    cursor.execute("""
        SELECT 
            prod.nombre,
            cat.nombre as categoria,
            SUM(v.cantidad_vendida) as total_vendido,
            SUM(v.total) as ingresos
        FROM ventas_diarias v
        JOIN productos prod ON v.producto_id = prod.id
        LEFT JOIN categorias cat ON prod.categoria_id = cat.id
        WHERE v.fecha = %s
        GROUP BY prod.id, prod.nombre, cat.nombre
        ORDER BY total_vendido DESC
    """, (fecha,))
    top_productos = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/reportes_diario.html',
                         fecha=fecha,
                         resumen=resumen,
                         ventas_por_puesto=ventas_por_puesto,
                         detalle_ventas=detalle_ventas,
                         top_productos=top_productos)

@app.route('/admin/reportes/periodo')
@admin_required
def admin_reportes_periodo():
    """Reporte por período"""
    fecha_inicio_param = request.args.get('fecha_inicio')
    fecha_fin_param = request.args.get('fecha_fin')
    
    if fecha_inicio_param and fecha_fin_param:
        try:
            fecha_inicio = datetime.strptime(fecha_inicio_param, '%Y-%m-%d').date()
            fecha_fin = datetime.strptime(fecha_fin_param, '%Y-%m-%d').date()
        except:
            fecha_fin = date.today()
            fecha_inicio = fecha_fin - timedelta(days=6)
    else:
        fecha_fin = date.today()
        fecha_inicio = fecha_fin - timedelta(days=6)
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Resumen del período
    cursor.execute("""
        SELECT 
            SUM(cantidad_vendida) as total_vendido,
            SUM(cantidad_sobrante) as total_sobrante,
            SUM(total) as ingresos_totales,
            COUNT(DISTINCT fecha) as dias_activos,
            COUNT(DISTINCT puesto_id) as puestos_activos
        FROM ventas_diarias
        WHERE fecha BETWEEN %s AND %s
    """, (fecha_inicio, fecha_fin))
    resumen = cursor.fetchone()
    
    # Ventas por día
    cursor.execute("""
        SELECT 
            fecha,
            SUM(cantidad_vendida) as total_vendido,
            SUM(total) as ingresos
        FROM ventas_diarias
        WHERE fecha BETWEEN %s AND %s
        GROUP BY fecha
        ORDER BY fecha
    """, (fecha_inicio, fecha_fin))
    ventas_por_dia = cursor.fetchall()
    
    # Ventas por puesto
    cursor.execute("""
        SELECT 
            p.nombre as puesto,
            SUM(v.cantidad_vendida) as total_vendido,
            SUM(v.total) as ingresos
        FROM ventas_diarias v
        JOIN puestos p ON v.puesto_id = p.id
        WHERE v.fecha BETWEEN %s AND %s
        GROUP BY p.id, p.nombre
        ORDER BY ingresos DESC
    """, (fecha_inicio, fecha_fin))
    ventas_por_puesto = cursor.fetchall()
    
    # Top productos
    cursor.execute("""
        SELECT 
            prod.nombre,
            cat.nombre as categoria,
            SUM(v.cantidad_vendida) as total_vendido,
            SUM(v.total) as ingresos
        FROM ventas_diarias v
        JOIN productos prod ON v.producto_id = prod.id
        LEFT JOIN categorias cat ON prod.categoria_id = cat.id
        WHERE v.fecha BETWEEN %s AND %s
        GROUP BY prod.id, prod.nombre, cat.nombre
        ORDER BY total_vendido DESC
        LIMIT 10
    """, (fecha_inicio, fecha_fin))
    top_productos = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/reportes_periodo.html',
                         fecha_inicio=fecha_inicio,
                         fecha_fin=fecha_fin,
                         resumen=resumen,
                         ventas_por_dia=ventas_por_dia,
                         ventas_por_puesto=ventas_por_puesto,
                         top_productos=top_productos)

# ============================================================================
# GESTIÓN DE USUARIOS (ADMIN)
# ============================================================================

@app.route('/admin/usuarios')
@admin_required
def admin_usuarios():
    """Listar usuarios"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT u.*, p.nombre as nombre_puesto
        FROM usuarios u
        LEFT JOIN puestos p ON u.puesto_id = p.id
        ORDER BY u.rol, u.username
    """)
    usuarios = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/usuarios.html', usuarios=usuarios)

@app.route('/admin/usuarios/crear', methods=['GET', 'POST'])
@admin_required
def admin_usuarios_crear():
    """Crear nuevo usuario"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        nombre_completo = request.form.get('nombre_completo')
        rol = request.form.get('rol')
        puesto_id = request.form.get('puesto_id') if request.form.get('puesto_id') else None
        
        password_hash = generate_password_hash(password)
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO usuarios (username, password, nombre_completo, rol, puesto_id)
                VALUES (%s, %s, %s, %s, %s)
            """, (username, password_hash, nombre_completo, rol, puesto_id))
            
            conn.commit()
            flash('Usuario creado exitosamente', 'success')
            cursor.close()
            conn.close()
            return redirect(url_for('admin_usuarios'))
        except Error as e:
            conn.rollback()
            flash(f'Error al crear usuario: {e}', 'danger')
        
        cursor.close()
        conn.close()
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM puestos WHERE activo = TRUE ORDER BY nombre")
    puestos = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('admin/usuarios_form.html', puestos=puestos)

@app.route('/admin/usuarios/editar/<int:id>', methods=['GET', 'POST'])
@admin_required
def admin_usuarios_editar(id):
    """Editar usuario"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'POST':
        nombre_completo = request.form.get('nombre_completo')
        rol = request.form.get('rol')
        puesto_id = request.form.get('puesto_id') if request.form.get('puesto_id') else None
        activo = request.form.get('activo') == 'on'
        password = request.form.get('password')
        
        if password:
            password_hash = generate_password_hash(password)
            cursor.execute("""
                UPDATE usuarios 
                SET nombre_completo = %s, rol = %s, puesto_id = %s, 
                    activo = %s, password = %s
                WHERE id = %s
            """, (nombre_completo, rol, puesto_id, activo, password_hash, id))
        else:
            cursor.execute("""
                UPDATE usuarios 
                SET nombre_completo = %s, rol = %s, puesto_id = %s, activo = %s
                WHERE id = %s
            """, (nombre_completo, rol, puesto_id, activo, id))
        
        conn.commit()
        flash('Usuario actualizado exitosamente', 'success')
        cursor.close()
        conn.close()
        return redirect(url_for('admin_usuarios'))
    
    cursor.execute("SELECT * FROM usuarios WHERE id = %s", (id,))
    usuario = cursor.fetchone()
    
    cursor.execute("SELECT * FROM puestos WHERE activo = TRUE ORDER BY nombre")
    puestos = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/usuarios_form.html', 
                         usuario=usuario, 
                         puestos=puestos,
                         editar=True)

# ============================================================================
# FILTROS PERSONALIZADOS PARA TEMPLATES
# ============================================================================

@app.template_filter('currency')
def currency_filter(value):
    """Formatear como moneda"""
    if value is None:
        return 'Bs. 0.00'
    return f'Bs. {float(value):,.2f}'

@app.template_filter('number')
def number_filter(value):
    """Formatear como número"""
    if value is None:
        return '0'
    return f'{int(value):,}'

# ============================================================================
# MANEJO DE ERRORES
# ============================================================================

@app.errorhandler(404)
def page_not_found(e):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('errors/500.html'), 500

# ============================================================================
# INICIAR APLICACIÓN
# ============================================================================

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
