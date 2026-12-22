import pymysql
from pymysql.cursors import DictCursor
from dbutils.pooled_db import PooledDB
import hashlib

# Configuración del Pool de conexiones que ya tienes
pool = PooledDB(
    creator=pymysql, 
    maxconnections=10,
    mincached=2,
    blocking=True,
    host="200.58.106.156",
    port=3306,
    user="c2710325_killer",
    password="SistemaIES6021",
    database="c2710325_muni",
    charset="utf8mb4",
    cursorclass=DictCursor,
    autocommit=True
)

def get_connection():
    return pool.connection()

def init_db():
    """Crea las tablas necesarias en la base de datos MySQL si no existen"""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Tabla de usuarios
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)
        
        # Tabla de historial de importaciones
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS import_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                filename VARCHAR(255) NOT NULL,
                date_from DATE NOT NULL,
                date_to DATE NOT NULL,
                imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)
        
        # Crear usuario administrador por defecto si no existe (admin / 1234)
        hashed_pw = hashlib.sha256("1234".encode()).hexdigest()
        cursor.execute("""
            INSERT IGNORE INTO users (username, password) 
            VALUES (%s, %s)
        """, ("admin", hashed_pw))
        
        print("Tablas verificadas/creadas correctamente en MySQL.")
    except Exception as e:
        print(f"Error al inicializar las tablas: {e}")
    finally:
        cursor.close()
        conn.close()

def verify_user(username, password):
    conn = get_connection()
    cursor = conn.cursor()
    hashed_pw = hashlib.sha256(password.encode()).hexdigest()
    cursor.execute("SELECT * FROM users WHERE username = %s AND password = %s", (username, hashed_pw))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user is not None

def log_import(filename, date_from, date_to):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO import_history (filename, date_from, date_to) 
        VALUES (%s, %s, %s)
    """, (filename, date_from, date_to))
    cursor.close()
    conn.close()

def get_history():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT filename, date_from, date_to, imported_at 
        FROM import_history 
        ORDER BY imported_at DESC
    """)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows 