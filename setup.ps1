# Script de inicialización para Don Oscar Pizzería

Write-Host "==================================================" -ForegroundColor Green
Write-Host "Don Oscar Pizzeria - Sistema de Control de Ventas" -ForegroundColor Green
Write-Host "==================================================" -ForegroundColor Green
Write-Host ""

# Verificar si Python está instalado
Write-Host "[1/6] Verificando Python..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ $pythonVersion encontrado" -ForegroundColor Green
} catch {
    Write-Host "✗ Error: Python no está instalado o no está en el PATH" -ForegroundColor Red
    exit 1
}

# Verificar si MySQL está disponible
Write-Host ""
Write-Host "[2/6] Verificando MySQL..." -ForegroundColor Yellow
try {
    $mysqlVersion = mysql --version 2>&1
    Write-Host "✓ MySQL encontrado" -ForegroundColor Green
} catch {
    Write-Host "! MySQL no encontrado en PATH. Asegúrate de tenerlo instalado." -ForegroundColor Yellow
}

# Crear entorno virtual si no existe
Write-Host ""
Write-Host "[3/6] Configurando entorno virtual..." -ForegroundColor Yellow
if (!(Test-Path "venv")) {
    python -m venv venv
    Write-Host "✓ Entorno virtual creado" -ForegroundColor Green
} else {
    Write-Host "✓ Entorno virtual ya existe" -ForegroundColor Green
}

# Activar entorno virtual
Write-Host ""
Write-Host "[4/6] Activando entorno virtual..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1
Write-Host "✓ Entorno virtual activado" -ForegroundColor Green

# Instalar dependencias
Write-Host ""
Write-Host "[5/6] Instalando dependencias..." -ForegroundColor Yellow
pip install --upgrade pip | Out-Null
pip install -r requirements.txt
Write-Host "✓ Dependencias instaladas" -ForegroundColor Green

# Crear directorio para imágenes de productos
Write-Host ""
Write-Host "[6/6] Creando directorios necesarios..." -ForegroundColor Yellow
if (!(Test-Path "static\imgs\productos")) {
    New-Item -ItemType Directory -Path "static\imgs\productos" -Force | Out-Null
    Write-Host "✓ Directorio de productos creado" -ForegroundColor Green
} else {
    Write-Host "✓ Directorio de productos ya existe" -ForegroundColor Green
}

Write-Host ""
Write-Host "==================================================" -ForegroundColor Green
Write-Host "Instalación completada exitosamente!" -ForegroundColor Green
Write-Host "==================================================" -ForegroundColor Green
Write-Host ""
Write-Host "Próximos pasos:" -ForegroundColor Cyan
Write-Host "1. Configura MySQL y ejecuta el archivo schema.sql" -ForegroundColor White
Write-Host "2. Edita app.py y configura tus credenciales de MySQL" -ForegroundColor White
Write-Host "3. Ejecuta: python app.py" -ForegroundColor White
Write-Host "4. Abre tu navegador en: http://localhost:5000" -ForegroundColor White
Write-Host ""
Write-Host "Credenciales por defecto:" -ForegroundColor Cyan
Write-Host "Usuario: admin" -ForegroundColor White
Write-Host "Contraseña: admin123" -ForegroundColor White
Write-Host ""
Write-Host "¡Listo para comenzar! 🍕" -ForegroundColor Green
