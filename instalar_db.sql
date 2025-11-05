-- Script de instalación completa - Ejecutar todo de una vez
-- IMPORTANTE: Ajusta el usuario y contraseña de MySQL según tu configuración

-- Eliminar la base de datos si existe (¡CUIDADO! Esto borrará todos los datos)
DROP DATABASE IF EXISTS pizzeria_db;

-- Crear base de datos
CREATE DATABASE IF NOT EXISTS pizzeria_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE pizzeria_db;

-- Tabla de puestos (locales/ubicaciones de venta)
CREATE TABLE puestos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    ubicacion VARCHAR(255),
    activo BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_activo (activo),
    INDEX idx_nombre (nombre)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de usuarios (administradores y vendedores)
CREATE TABLE usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    nombre_completo VARCHAR(150),
    rol ENUM('admin', 'vendedor') NOT NULL DEFAULT 'vendedor',
    puesto_id INT NULL,
    activo BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (puesto_id) REFERENCES puestos(id) ON DELETE SET NULL,
    INDEX idx_username (username),
    INDEX idx_rol (rol),
    INDEX idx_puesto (puesto_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de categorías de productos
CREATE TABLE categorias (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL UNIQUE,
    descripcion TEXT,
    orden INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_orden (orden)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de productos (pizzas)
CREATE TABLE productos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    descripcion TEXT,
    imagen VARCHAR(255),
    categoria_id INT,
    activo BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (categoria_id) REFERENCES categorias(id) ON DELETE SET NULL,
    INDEX idx_nombre (nombre),
    INDEX idx_categoria (categoria_id),
    INDEX idx_activo (activo)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de precios por puesto (cada puesto puede tener precios diferentes)
CREATE TABLE precios_puestos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    producto_id INT NOT NULL,
    puesto_id INT NOT NULL,
    precio DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE CASCADE,
    FOREIGN KEY (puesto_id) REFERENCES puestos(id) ON DELETE CASCADE,
    UNIQUE KEY unique_producto_puesto (producto_id, puesto_id),
    INDEX idx_producto (producto_id),
    INDEX idx_puesto (puesto_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de asignaciones diarias (inventario inicial por día)
CREATE TABLE asignaciones_diarias (
    id INT AUTO_INCREMENT PRIMARY KEY,
    puesto_id INT NOT NULL,
    producto_id INT NOT NULL,
    fecha DATE NOT NULL,
    cantidad INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (puesto_id) REFERENCES puestos(id) ON DELETE CASCADE,
    FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE CASCADE,
    UNIQUE KEY unique_asignacion_diaria (puesto_id, producto_id, fecha),
    INDEX idx_fecha (fecha),
    INDEX idx_puesto_fecha (puesto_id, fecha),
    INDEX idx_producto (producto_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de ventas diarias
CREATE TABLE ventas_diarias (
    id INT AUTO_INCREMENT PRIMARY KEY,
    puesto_id INT NOT NULL,
    producto_id INT NOT NULL,
    fecha DATE NOT NULL,
    cantidad_vendida INT NOT NULL DEFAULT 0,
    cantidad_sobrante INT NOT NULL DEFAULT 0,
    precio_unitario DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    total DECIMAL(10, 2) GENERATED ALWAYS AS (cantidad_vendida * precio_unitario) STORED,
    vendedor_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (puesto_id) REFERENCES puestos(id) ON DELETE CASCADE,
    FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE CASCADE,
    FOREIGN KEY (vendedor_id) REFERENCES usuarios(id) ON DELETE SET NULL,
    UNIQUE KEY unique_venta_diaria (puesto_id, producto_id, fecha),
    INDEX idx_fecha (fecha),
    INDEX idx_puesto_fecha (puesto_id, fecha),
    INDEX idx_producto (producto_id),
    INDEX idx_vendedor (vendedor_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Tabla de historial de acciones (auditoría)
CREATE TABLE historial_acciones (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT,
    accion VARCHAR(100) NOT NULL,
    tabla_afectada VARCHAR(50),
    registro_id INT,
    detalles TEXT,
    fecha_hora TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL,
    INDEX idx_usuario (usuario_id),
    INDEX idx_fecha (fecha_hora),
    INDEX idx_tabla (tabla_afectada)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Insertar categorías por defecto
INSERT INTO categorias (nombre, descripcion, orden) VALUES
('Grandes', 'Pizzas grandes para compartir', 1),
('Medianas', 'Pizzas medianas para 2-3 personas', 2),
('Especiales', 'Pizzas especiales de la casa', 3),
('Personales', 'Pizzas individuales', 4),
('Bebidas', 'Bebidas y refrescos', 5);

-- Insertar puestos de ejemplo
INSERT INTO puestos (nombre, ubicacion) VALUES
('Puesto Centro', 'Avenida Principal #123'),
('Puesto Norte', 'Zona Norte, Local 45');

-- Insertar usuario administrador por defecto
-- Usuario: admin | Contraseña: admin123
INSERT INTO usuarios (username, password, nombre_completo, rol) VALUES
('admin', 'scrypt:32768:8:1$X7kPgrDnK3MOabr7$e1bea22dcd38f6ee124f4e7e0009761ca80f94ed46b92fd9ab1b72c45fe17b3e9d4baea2ab55baac962121524b691d8d8cebf1ca94d0dc7f6bebca630ca1f666', 'Administrador', 'admin');

-- Crear vistas útiles para reportes

-- Vista de ventas con detalles
CREATE VIEW vista_ventas_detalladas AS
SELECT 
    v.id,
    v.fecha,
    p.nombre AS puesto,
    prod.nombre AS producto,
    cat.nombre AS categoria,
    v.cantidad_vendida,
    v.cantidad_sobrante,
    v.precio_unitario,
    v.total,
    u.nombre_completo AS vendedor,
    v.created_at
FROM ventas_diarias v
JOIN puestos p ON v.puesto_id = p.id
JOIN productos prod ON v.producto_id = prod.id
LEFT JOIN categorias cat ON prod.categoria_id = cat.id
LEFT JOIN usuarios u ON v.vendedor_id = u.id;

-- Vista de asignaciones con detalles
CREATE VIEW vista_asignaciones_detalladas AS
SELECT 
    a.id,
    a.fecha,
    p.nombre AS puesto,
    prod.nombre AS producto,
    cat.nombre AS categoria,
    a.cantidad AS cantidad_asignada,
    COALESCE(v.cantidad_vendida, 0) AS cantidad_vendida,
    COALESCE(v.cantidad_sobrante, 0) AS cantidad_sobrante,
    pp.precio
FROM asignaciones_diarias a
JOIN puestos p ON a.puesto_id = p.id
JOIN productos prod ON a.producto_id = prod.id
LEFT JOIN categorias cat ON prod.categoria_id = cat.id
LEFT JOIN ventas_diarias v ON a.puesto_id = v.puesto_id 
    AND a.producto_id = v.producto_id 
    AND a.fecha = v.fecha
LEFT JOIN precios_puestos pp ON a.producto_id = pp.producto_id 
    AND a.puesto_id = pp.puesto_id;

-- Vista de resumen diario por puesto
CREATE VIEW vista_resumen_diario_puesto AS
SELECT 
    v.fecha,
    v.puesto_id,
    p.nombre AS puesto,
    COUNT(DISTINCT v.producto_id) AS productos_diferentes,
    SUM(v.cantidad_vendida) AS total_vendido,
    SUM(v.cantidad_sobrante) AS total_sobrante,
    SUM(v.total) AS ingresos_totales
FROM ventas_diarias v
JOIN puestos p ON v.puesto_id = p.id
GROUP BY v.fecha, v.puesto_id, p.nombre;

-- Procedimiento almacenado para calcular sobras automáticamente
DELIMITER //

CREATE PROCEDURE calcular_sobras(
    IN p_puesto_id INT,
    IN p_producto_id INT,
    IN p_fecha DATE,
    IN p_cantidad_vendida INT,
    OUT p_cantidad_sobrante INT,
    OUT p_es_valido BOOLEAN
)
BEGIN
    DECLARE cantidad_asignada INT DEFAULT 0;
    
    -- Obtener cantidad asignada
    SELECT cantidad INTO cantidad_asignada
    FROM asignaciones_diarias
    WHERE puesto_id = p_puesto_id
        AND producto_id = p_producto_id
        AND fecha = p_fecha;
    
    -- Calcular sobra
    SET p_cantidad_sobrante = cantidad_asignada - p_cantidad_vendida;
    
    -- Validar que la suma sea correcta
    IF (p_cantidad_vendida + p_cantidad_sobrante = cantidad_asignada) AND (p_cantidad_sobrante >= 0) THEN
        SET p_es_valido = TRUE;
    ELSE
        SET p_es_valido = FALSE;
    END IF;
END //

DELIMITER ;

-- Función para obtener ingresos esperados vs reales
DELIMITER //

CREATE FUNCTION calcular_eficiencia_puesto(
    p_puesto_id INT,
    p_fecha DATE
) RETURNS DECIMAL(5,2)
DETERMINISTIC
READS SQL DATA
BEGIN
    DECLARE ingresos_esperados DECIMAL(10,2) DEFAULT 0;
    DECLARE ingresos_reales DECIMAL(10,2) DEFAULT 0;
    DECLARE eficiencia DECIMAL(5,2) DEFAULT 0;
    
    -- Calcular ingresos esperados (si se vendiera todo)
    SELECT SUM(a.cantidad * pp.precio) INTO ingresos_esperados
    FROM asignaciones_diarias a
    JOIN precios_puestos pp ON a.producto_id = pp.producto_id 
        AND a.puesto_id = pp.puesto_id
    WHERE a.puesto_id = p_puesto_id AND a.fecha = p_fecha;
    
    -- Calcular ingresos reales
    SELECT SUM(total) INTO ingresos_reales
    FROM ventas_diarias
    WHERE puesto_id = p_puesto_id AND fecha = p_fecha;
    
    -- Calcular eficiencia
    IF ingresos_esperados > 0 THEN
        SET eficiencia = (ingresos_reales / ingresos_esperados) * 100;
    END IF;
    
    RETURN eficiencia;
END //

DELIMITER ;

SELECT '✓ Base de datos creada exitosamente' as Estado;
SELECT 'admin / admin123' as 'Credenciales por defecto';
