from werkzeug.security import generate_password_hash

# Generar hash para admin123
admin_hash = generate_password_hash('admin123')
print(f"Hash para 'admin123':")
print(admin_hash)
print()

# Generar hash para vendedor123
vendedor_hash = generate_password_hash('vendedor123')
print(f"Hash para 'vendedor123':")
print(vendedor_hash)
