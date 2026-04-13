import pymysql
import hashlib
import secrets

connection = pymysql.connect(
    host='localhost',
    port=3306,
    user='root',
    password='Krsona@7909'
)

try:
    with connection.cursor() as cursor:
        cursor.execute("CREATE DATABASE IF NOT EXISTS bom_system")
        print("Database 'bom_system' created successfully")
        
        cursor.execute("USE bom_system")
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                email VARCHAR(255) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                role VARCHAR(50) DEFAULT 'user',
                is_active BOOLEAN DEFAULT TRUE,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """)
        print("Users table created successfully")
        
        cursor.execute("SELECT id FROM users WHERE email = 'admin@example.com'")
        existing_admin = cursor.fetchone()
        
        if not existing_admin:
            salt = secrets.token_hex(16)
            hash_obj = hashlib.pbkdf2_hmac('sha256', b'admin123', salt.encode('utf-8'), 100000)
            admin_password = f'pbkdf2_sha256${salt}${hash_obj.hex()}'
            cursor.execute(
                "INSERT INTO users (name, email, password, role, is_active, created_at, updated_at) VALUES (%s, %s, %s, %s, %s, NOW(), NOW())",
                ("Admin", "admin@example.com", admin_password, "admin", True)
            )
            print("Admin user created: admin@example.com / admin123")
        else:
            print("Admin user already exists")
            
finally:
    connection.close()