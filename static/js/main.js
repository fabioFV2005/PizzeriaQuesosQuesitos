// Main JavaScript para Don Oscar Pizzería

// Auto-cerrar alertas después de 5 segundos
document.addEventListener('DOMContentLoaded', function() {
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            setTimeout(() => alert.remove(), 300);
        }, 5000);
    });
    
    // Mobile menu toggle
    const mobileToggle = document.getElementById('mobileMenuToggle');
    const navbarMenu = document.getElementById('navbarMenu');
    if (mobileToggle && navbarMenu) {
        mobileToggle.addEventListener('click', function(e) {
            const open = navbarMenu.classList.toggle('open');
            mobileToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
        });

        // Close menu when clicking a link (improves UX on mobile)
        navbarMenu.addEventListener('click', function(e) {
            if (e.target.tagName === 'A' || e.target.closest('a')) {
                navbarMenu.classList.remove('open');
                mobileToggle.setAttribute('aria-expanded', 'false');
            }
        });

        // Close menu when clicking outside
        document.addEventListener('click', function(e) {
            if (!navbarMenu.contains(e.target) && !mobileToggle.contains(e.target)) {
                navbarMenu.classList.remove('open');
                mobileToggle.setAttribute('aria-expanded', 'false');
            }
        });
    }
});

// Confirmación de eliminación
function confirmarEliminacion(mensaje) {
    return confirm(mensaje || '¿Estás seguro de que deseas eliminar este elemento?');
}

// Validación de formularios
function validarFormulario(formId) {
    const form = document.getElementById(formId);
    if (!form) return false;
    
    const inputs = form.querySelectorAll('[required]');
    let valido = true;
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.style.borderColor = 'var(--danger)';
            valido = false;
        } else {
            input.style.borderColor = '';
        }
    });
    
    return valido;
}

// Formatear moneda
function formatearMoneda(valor) {
    return new Intl.NumberFormat('es-MX', {
        style: 'currency',
        currency: 'MXN'
    }).format(valor);
}

// Formatear número
function formatearNumero(valor) {
    return new Intl.NumberFormat('es-MX').format(valor);
}

// Preview de imágenes antes de subir
function previewImagen(input, targetId) {
    if (input.files && input.files[0]) {
        const reader = new FileReader();
        reader.onload = function(e) {
            const target = document.getElementById(targetId);
            if (target) {
                target.src = e.target.result;
                target.style.display = 'block';
            }
        };
        reader.readAsDataURL(input.files[0]);
    }
}

// Agregar listeners para inputs de archivo
document.addEventListener('DOMContentLoaded', function() {
    const imageInputs = document.querySelectorAll('input[type="file"][accept*="image"]');
    imageInputs.forEach(input => {
        input.addEventListener('change', function() {
            const preview = document.createElement('img');
            preview.id = 'preview-' + this.id;
            preview.style.maxWidth = '200px';
            preview.style.marginTop = '10px';
            preview.style.borderRadius = '8px';
            
            // Remover preview anterior si existe
            const oldPreview = document.getElementById(preview.id);
            if (oldPreview) {
                oldPreview.remove();
            }
            
            if (this.files && this.files[0]) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    preview.src = e.target.result;
                };
                reader.readAsDataURL(this.files[0]);
                this.parentNode.appendChild(preview);
            }
        });
    });
});

// Validación de números positivos
document.addEventListener('DOMContentLoaded', function() {
    const numberInputs = document.querySelectorAll('input[type="number"]');
    numberInputs.forEach(input => {
        input.addEventListener('input', function() {
            if (this.value < 0) {
                this.value = 0;
            }
            if (this.max && parseFloat(this.value) > parseFloat(this.max)) {
                this.value = this.max;
            }
        });
    });
});

// Búsqueda en tablas
function buscarEnTabla(inputId, tableId) {
    const input = document.getElementById(inputId);
    const table = document.getElementById(tableId);
    
    if (!input || !table) return;
    
    input.addEventListener('keyup', function() {
        const filter = this.value.toLowerCase();
        const rows = table.getElementsByTagName('tr');
        
        for (let i = 1; i < rows.length; i++) { // Empezar en 1 para saltar el header
            const row = rows[i];
            const cells = row.getElementsByTagName('td');
            let found = false;
            
            for (let j = 0; j < cells.length; j++) {
                const cell = cells[j];
                if (cell.textContent.toLowerCase().indexOf(filter) > -1) {
                    found = true;
                    break;
                }
            }
            
            row.style.display = found ? '' : 'none';
        }
    });
}

// Mostrar mensaje de notificación
function mostrarNotificacion(mensaje, tipo = 'info') {
    const container = document.querySelector('.flash-messages') || crearContenedorNotificaciones();
    
    const alerta = document.createElement('div');
    alerta.className = `alert alert-${tipo}`;
    alerta.innerHTML = `
        <i class="fas fa-${getIconoPorTipo(tipo)}"></i>
        <span>${mensaje}</span>
        <button class="alert-close" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    container.appendChild(alerta);
    
    setTimeout(() => {
        alerta.style.opacity = '0';
        setTimeout(() => alerta.remove(), 300);
    }, 5000);
}

function crearContenedorNotificaciones() {
    const container = document.createElement('div');
    container.className = 'flash-messages';
    document.body.appendChild(container);
    return container;
}

function getIconoPorTipo(tipo) {
    const iconos = {
        'success': 'check-circle',
        'danger': 'exclamation-circle',
        'warning': 'exclamation-triangle',
        'info': 'info-circle'
    };
    return iconos[tipo] || 'info-circle';
}

// Confirmar antes de salir si hay cambios sin guardar
let formularioModificado = false;

document.addEventListener('DOMContentLoaded', function() {
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        const inputs = form.querySelectorAll('input, textarea, select');
        inputs.forEach(input => {
            input.addEventListener('change', () => {
                formularioModificado = true;
            });
        });
        
        form.addEventListener('submit', () => {
            formularioModificado = false;
        });
    });
});

window.addEventListener('beforeunload', function(e) {
    if (formularioModificado) {
        e.preventDefault();
        e.returnValue = '';
    }
});

// Animación de carga
function mostrarCarga() {
    const loader = document.createElement('div');
    loader.id = 'loader';
    loader.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0, 0, 0, 0.7);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 99999;
    `;
    loader.innerHTML = '<i class="fas fa-spinner fa-spin" style="font-size: 48px; color: var(--accent-primary);"></i>';
    document.body.appendChild(loader);
}

function ocultarCarga() {
    const loader = document.getElementById('loader');
    if (loader) {
        loader.remove();
    }
}

// Copiar al portapapeles
function copiarTexto(texto) {
    navigator.clipboard.writeText(texto).then(() => {
        mostrarNotificacion('Texto copiado al portapapeles', 'success');
    }).catch(() => {
        mostrarNotificacion('No se pudo copiar el texto', 'danger');
    });
}

// Imprimir reporte
function imprimirReporte() {
    window.print();
}

// Exportar tabla a CSV
function exportarTablaCSV(tableId, filename = 'reporte.csv') {
    const table = document.getElementById(tableId);
    if (!table) return;
    
    let csv = [];
    const rows = table.querySelectorAll('tr');
    
    rows.forEach(row => {
        const cols = row.querySelectorAll('td, th');
        const rowData = [];
        cols.forEach(col => {
            rowData.push('"' + col.textContent.trim().replace(/"/g, '""') + '"');
        });
        csv.push(rowData.join(','));
    });
    
    const csvString = csv.join('\n');
    const blob = new Blob([csvString], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    window.URL.revokeObjectURL(url);
}

console.log('Don Oscar Pizzería - Sistema de Control de Ventas cargado correctamente');

// ============================================================================
// MOBILE MENU TOGGLE CON ACCESIBILIDAD MEJORADA
// ============================================================================
document.addEventListener('DOMContentLoaded', function() {
    const toggle = document.getElementById('mobileMenuToggle');
    const menu = document.getElementById('navbarMenu');
    if (!toggle || !menu) return;

    // Obtener todos los enlaces focusables del menú
    const focusableElements = menu.querySelectorAll('a[href], button:not([disabled])');
    const firstFocusable = focusableElements[0];
    const lastFocusable = focusableElements[focusableElements.length - 1];

    // Toggle menu
    toggle.addEventListener('click', function(e) {
        e.stopPropagation();
        const isOpen = menu.classList.toggle('show');
        toggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
        
        // Focus first link when opening
        if (isOpen && firstFocusable) {
            setTimeout(() => firstFocusable.focus(), 100);
        }
    });

    // Cerrar con ESC
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' && menu.classList.contains('show')) {
            menu.classList.remove('show');
            toggle.setAttribute('aria-expanded', 'false');
            toggle.focus();
        }
    });

    // Trap focus dentro del menú cuando está abierto
    menu.addEventListener('keydown', function(e) {
        if (!menu.classList.contains('show')) return;
        
        if (e.key === 'Tab') {
            if (e.shiftKey) {
                // Shift+Tab
                if (document.activeElement === firstFocusable) {
                    e.preventDefault();
                    lastFocusable.focus();
                }
            } else {
                // Tab
                if (document.activeElement === lastFocusable) {
                    e.preventDefault();
                    firstFocusable.focus();
                }
            }
        }
    });

    // Cerrar cuando se hace clic fuera
    document.addEventListener('click', function(e) {
        if (!menu.contains(e.target) && e.target !== toggle && !toggle.contains(e.target)) {
            if (menu.classList.contains('show')) {
                menu.classList.remove('show');
                toggle.setAttribute('aria-expanded', 'false');
            }
        }
    });

    // Cerrar en resize a desktop
    let resizeTimer;
    window.addEventListener('resize', function() {
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(function() {
            if (window.innerWidth > 768 && menu.classList.contains('show')) {
                menu.classList.remove('show');
                toggle.setAttribute('aria-expanded', 'false');
            }
        }, 250);
    });
});

// ============================================================================
// HELPER: DETECTAR MOBILE
// ============================================================================
function isMobile() {
    return window.innerWidth <= 768;
}

// ============================================================================
// SMOOTH SCROLL PARA NAVEGACIÓN INTERNA
// ============================================================================
document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            const href = this.getAttribute('href');
            if (href !== '#' && href !== '#!') {
                e.preventDefault();
                const target = document.querySelector(href);
                if (target) {
                    target.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }
            }
        });
    });
});
