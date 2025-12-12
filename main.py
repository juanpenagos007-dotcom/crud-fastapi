from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import mysql.connector
import json
from decimal import Decimal

# Esta función convierte valores que no son compatibles con JSON (como Decimal) a tipos que sí se pueden guardar.
def convertir_a_json(data):
    if isinstance(data, dict):
        return {k: convertir_a_json(v) for k, v in data.items()}
    if isinstance(data, list):
        return [convertir_a_json(i) for i in data]
    if isinstance(data, Decimal):
        return float(data)  # Convertimos Decimal a float para que JSON lo acepte
    return data

app = FastAPI()  # Creamos la aplicación principal de FastAPI

# Modelo de datos que define cómo debe venir la información al crear o actualizar productos
class Producto(BaseModel):
    nombre: str
    costo: float
    categoria: str
    stock: int
    peso: float
    precio_venta: float

# Esta función crea la conexión con la base de datos MySQL. Cada vez que la llamamos, abre una conexión nueva.
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",   # Usuario de MySQL
        password="",   # Pon tu contraseña si tienes
        database="productos_api"  # La base de datos donde guardamos nuestros productos
    )

# Obtiene todos los productos para poder generar un respaldo en JSON
def obtener_todos_los_productos():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM productos")
    productos = cursor.fetchall()
    conn.close()
    return productos

# Archivo de respaldo
RESPALDO_FILE = "productos_respaldo.json"

# Esta función crea o actualiza el archivo JSON con todos los datos actuales de MySQL
# La usamos después de crear, actualizar o eliminar un producto

def generar_respaldo():
    productos = obtener_todos_los_productos()
    productos_convertidos = convertir_a_json(productos)

    with open(RESPALDO_FILE, "w", encoding="utf-8") as f:
        json.dump(productos_convertidos, f, indent=4, ensure_ascii=False)

# Ruta de inicio, solo para verificar que la API funciona
@app.get("/")
def inicio():
    return {"message": "API de productos con MySQL y respaldo JSON"}

# Devuelve todos los productos guardados en MySQL
@app.get("/productos")
def listar_productos():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM productos")
    productos = cursor.fetchall()
    conn.close()
    return {"data": productos}

# Devuelve un producto específico usando su ID
@app.get("/productos/{id}")
def obtener_producto(id: int):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM productos WHERE id = %s", (id,))
    producto = cursor.fetchone()
    conn.close()

    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    return {"data": producto}

# Crea un producto nuevo y lo guarda en la BD; luego actualiza el respaldo JSON
@app.post("/productos")
def crear_producto(producto: Producto):
    conn = get_connection()
    cursor = conn.cursor()

    sql = """
    INSERT INTO productos (nombre, costo, categoria, stock, peso, precio_venta)
    VALUES (%s, %s, %s, %s, %s, %s)
    """

    valores = (
        producto.nombre,
        producto.costo,
        producto.categoria,
        producto.stock,
        producto.peso,
        producto.precio_venta
    )

    cursor.execute(sql, valores)
    conn.commit()
    conn.close()

    generar_respaldo()  # Actualizamos el JSON

    return {"message": "Producto creado exitosamente"}

# Actualiza un producto ya existente
@app.put("/productos/{id}")
def actualizar_producto(id: int, producto: Producto):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM productos WHERE id = %s", (id,))
    existe = cursor.fetchone()

    if not existe:
        conn.close()
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    sql = """
    UPDATE productos
    SET nombre=%s, costo=%s, categoria=%s, stock=%s, peso=%s, precio_venta=%s
    WHERE id=%s
    """

    valores = (
        producto.nombre,
        producto.costo,
        producto.categoria,
        producto.stock,
        producto.peso,
        producto.precio_venta,
        id
    )

    cursor.execute(sql, valores)
    conn.commit()
    conn.close()

    generar_respaldo()

    return {"message": "Producto actualizado exitosamente"}

# Elimina un producto por ID
@app.delete("/productos/{id}")
def eliminar_producto(id: int):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM productos WHERE id = %s", (id,))
    existe = cursor.fetchone()

    if not existe:
        conn.close()
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    cursor.execute("DELETE FROM productos WHERE id = %s", (id,))
    conn.commit()
    conn.close()

    generar_respaldo()

    return {"message": "Producto eliminado exitosamente"}
