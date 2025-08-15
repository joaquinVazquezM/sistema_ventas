# sistema_ventas.py
# Sistema de Gestión de Ventas y Control de Stock
# Autor: Sistema de Ventas v1.0
# Fecha: Agosto 2024

import sqlite3
import datetime
import os
from typing import List, Dict, Optional

class DatabaseManager:
    """Maneja todas las operaciones de base de datos"""
    
    def __init__(self, db_name: str = "ventas.db"):
        self.db_name = db_name
        self.init_database()
    
    def init_database(self):
        """Inicializa la base de datos y crea las tablas necesarias"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        
        # Tabla de productos
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS productos (
                id_producto INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo_barras TEXT UNIQUE,
                nombre_producto TEXT NOT NULL,
                descripcion TEXT,
                precio_venta REAL NOT NULL,
                precio_compra REAL,
                stock_actual INTEGER DEFAULT 0,
                stock_minimo INTEGER DEFAULT 5,
                categoria TEXT,
                estado TEXT DEFAULT 'activo'
            )
        ''')
        
        # Tabla de clientes
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS clientes (
                id_cliente INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre_completo TEXT NOT NULL,
                telefono TEXT,
                email TEXT,
                direccion TEXT,
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                estado TEXT DEFAULT 'activo'
            )
        ''')
        
        # Tabla de ventas
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ventas (
                id_venta INTEGER PRIMARY KEY AUTOINCREMENT,
                folio_venta TEXT UNIQUE NOT NULL,
                id_cliente INTEGER,
                fecha_venta TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                subtotal REAL NOT NULL,
                descuento_porcentaje REAL DEFAULT 0,
                descuento_monto REAL DEFAULT 0,
                total REAL NOT NULL,
                metodo_pago TEXT DEFAULT 'efectivo',
                estado TEXT DEFAULT 'completada',
                observaciones TEXT,
                FOREIGN KEY (id_cliente) REFERENCES clientes (id_cliente)
            )
        ''')
        
        # Tabla de detalle de ventas
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS detalle_ventas (
                id_detalle INTEGER PRIMARY KEY AUTOINCREMENT,
                id_venta INTEGER NOT NULL,
                id_producto INTEGER NOT NULL,
                cantidad INTEGER NOT NULL,
                precio_unitario REAL NOT NULL,
                subtotal_linea REAL NOT NULL,
                FOREIGN KEY (id_venta) REFERENCES ventas (id_venta),
                FOREIGN KEY (id_producto) REFERENCES productos (id_producto)
            )
        ''')
        
        conn.commit()
        conn.close()
        print("✅ Base de datos inicializada correctamente")
    
    def execute_query(self, query: str, params: tuple = ()) -> List[Dict]:
        """Ejecuta una consulta y retorna los resultados"""
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            cursor.execute(query, params)
            results = [dict(row) for row in cursor.fetchall()]
            conn.commit()
            return results
        except Exception as e:
            print(f"❌ Error en consulta: {e}")
            return []
        finally:
            conn.close()
    
    def execute_insert(self, query: str, params: tuple = ()) -> int:
        """Ejecuta una inserción y retorna el ID del registro insertado"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        
        try:
            cursor.execute(query, params)
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            print(f"❌ Error en inserción: {e}")
            return 0
        finally:
            conn.close()

class ProductManager:
    """Gestiona operaciones relacionadas con productos"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def agregar_producto(self, nombre: str, precio_venta: float, stock: int, 
                        codigo_barras: str = "", descripcion: str = "", 
                        precio_compra: float = 0, stock_minimo: int = 5, 
                        categoria: str = "") -> bool:
        """Agrega un nuevo producto al inventario"""
        
        if not codigo_barras:
            # Generar código automático si no se proporciona
            codigo_barras = f"PROD{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        query = '''
            INSERT INTO productos (codigo_barras, nombre_producto, descripcion, 
                                 precio_venta, precio_compra, stock_actual, 
                                 stock_minimo, categoria)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        '''
        
        params = (codigo_barras, nombre, descripcion, precio_venta, 
                 precio_compra, stock, stock_minimo, categoria)
        
        producto_id = self.db.execute_insert(query, params)
        
        if producto_id > 0:
            print(f"✅ Producto agregado exitosamente con ID: {producto_id}")
            return True
        else:
            print("❌ Error al agregar producto")
            return False
    
    def buscar_producto(self, criterio: str) -> Optional[Dict]:
        """Busca un producto por código de barras o nombre"""
        query = '''
            SELECT * FROM productos 
            WHERE (codigo_barras = ? OR nombre_producto LIKE ?) 
            AND estado = 'activo'
        '''
        
        resultados = self.db.execute_query(query, (criterio, f"%{criterio}%"))
        
        if resultados:
            return resultados[0]
        return None
    
    def listar_productos(self) -> List[Dict]:
        """Lista todos los productos activos"""
        query = '''
            SELECT id_producto, codigo_barras, nombre_producto, precio_venta, 
                   stock_actual, stock_minimo, categoria
            FROM productos 
            WHERE estado = 'activo'
            ORDER BY nombre_producto
        '''
        
        return self.db.execute_query(query)
    
    def actualizar_stock(self, id_producto: int, nueva_cantidad: int) -> bool:
        """Actualiza el stock de un producto"""
        query = '''
            UPDATE productos 
            SET stock_actual = ? 
            WHERE id_producto = ?
        '''
        
        self.db.execute_insert(query, (nueva_cantidad, id_producto))
        print(f"✅ Stock actualizado para producto ID: {id_producto}")
        return True
    
    def productos_bajo_stock(self) -> List[Dict]:
        """Retorna productos con stock por debajo del mínimo"""
        query = '''
            SELECT * FROM productos 
            WHERE stock_actual <= stock_minimo 
            AND estado = 'activo'
            ORDER BY stock_actual ASC
        '''
        
        return self.db.execute_query(query)

class CustomerManager:
    """Gestiona operaciones relacionadas con clientes"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def agregar_cliente(self, nombre: str, telefono: str = "", 
                       email: str = "", direccion: str = "") -> int:
        """Agrega un nuevo cliente"""
        query = '''
            INSERT INTO clientes (nombre_completo, telefono, email, direccion)
            VALUES (?, ?, ?, ?)
        '''
        
        cliente_id = self.db.execute_insert(query, (nombre, telefono, email, direccion))
        
        if cliente_id > 0:
            print(f"✅ Cliente agregado con ID: {cliente_id}")
        
        return cliente_id
    
    def buscar_cliente(self, criterio: str) -> Optional[Dict]:
        """Busca un cliente por nombre o teléfono"""
        query = '''
            SELECT * FROM clientes 
            WHERE (nombre_completo LIKE ? OR telefono = ?) 
            AND estado = 'activo'
        '''
        
        resultados = self.db.execute_query(query, (f"%{criterio}%", criterio))
        
        if resultados:
            return resultados[0]
        return None
    
    def listar_clientes(self) -> List[Dict]:
        """Lista todos los clientes activos"""
        query = '''
            SELECT id_cliente, nombre_completo, telefono, email
            FROM clientes 
            WHERE estado = 'activo'
            ORDER BY nombre_completo
        '''
        
        return self.db.execute_query(query)

class SalesManager:
    """Gestiona operaciones de ventas"""
    
    def __init__(self, db_manager: DatabaseManager, product_manager: ProductManager):
        self.db = db_manager
        self.product_manager = product_manager
        self.items_venta = []  # Lista temporal para almacenar items de la venta actual
    
    def generar_folio(self) -> str:
        """Genera un folio único para la venta"""
        fecha_actual = datetime.datetime.now()
        folio_base = f"VTA{fecha_actual.strftime('%Y%m%d')}"
        
        # Buscar el último folio del día
        query = '''
            SELECT folio_venta FROM ventas 
            WHERE folio_venta LIKE ? 
            ORDER BY folio_venta DESC LIMIT 1
        '''
        
        resultados = self.db.execute_query(query, (f"{folio_base}%",))
        
        if resultados:
            ultimo_folio = resultados[0]['folio_venta']
            ultimo_numero = int(ultimo_folio[-3:])
            nuevo_numero = ultimo_numero + 1
        else:
            nuevo_numero = 1
        
        return f"{folio_base}{nuevo_numero:03d}"
    
    def agregar_item_venta(self, codigo_producto: str, cantidad: int) -> bool:
        """Agrega un item a la venta actual"""
        producto = self.product_manager.buscar_producto(codigo_producto)
        
        if not producto:
            print(f"❌ Producto no encontrado: {codigo_producto}")
            return False
        
        if producto['stock_actual'] < cantidad:
            print(f"❌ Stock insuficiente. Disponible: {producto['stock_actual']}, Solicitado: {cantidad}")
            return False
        
        # Verificar si el producto ya está en la venta
        for item in self.items_venta:
            if item['id_producto'] == producto['id_producto']:
                item['cantidad'] += cantidad
                item['subtotal'] = item['cantidad'] * item['precio_unitario']
                print(f"✅ Cantidad actualizada para {producto['nombre_producto']}")
                return True
        
        # Agregar nuevo item
        item = {
            'id_producto': producto['id_producto'],
            'codigo_barras': producto['codigo_barras'],
            'nombre_producto': producto['nombre_producto'],
            'cantidad': cantidad,
            'precio_unitario': producto['precio_venta'],
            'subtotal': cantidad * producto['precio_venta']
        }
        
        self.items_venta.append(item)
        print(f"✅ Agregado: {cantidad}x {producto['nombre_producto']} - ${item['subtotal']:.2f}")
        return True
    
    def mostrar_venta_actual(self):
        """Muestra el resumen de la venta actual"""
        if not self.items_venta:
            print("🛒 Carrito vacío")
            return
        
        print("\n" + "="*60)
        print("🧾 RESUMEN DE VENTA ACTUAL")
        print("="*60)
        
        subtotal = 0
        for i, item in enumerate(self.items_venta, 1):
            print(f"{i:2d}. {item['nombre_producto']:<30} {item['cantidad']:>3} x ${item['precio_unitario']:>7.2f} = ${item['subtotal']:>8.2f}")
            subtotal += item['subtotal']
        
        print("-"*60)
        print(f"{'SUBTOTAL:':<50} ${subtotal:>8.2f}")
        print("="*60)
    
    def aplicar_descuento(self, porcentaje: float) -> float:
        """Calcula y aplica descuento a la venta"""
        subtotal = sum(item['subtotal'] for item in self.items_venta)
        descuento = subtotal * (porcentaje / 100)
        return descuento
    
    def finalizar_venta(self, id_cliente: int = None, descuento_porcentaje: float = 0, 
                       metodo_pago: str = "efectivo", observaciones: str = "") -> bool:
        """Procesa y guarda la venta en la base de datos"""
        
        if not self.items_venta:
            print("❌ No hay items en la venta")
            return False
        
        try:
            # Calcular totales
            subtotal = sum(item['subtotal'] for item in self.items_venta)
            descuento_monto = self.aplicar_descuento(descuento_porcentaje)
            total = subtotal - descuento_monto
            
            # Generar folio
            folio = self.generar_folio()
            
            # Insertar venta principal
            query_venta = '''
                INSERT INTO ventas (folio_venta, id_cliente, subtotal, descuento_porcentaje,
                                  descuento_monto, total, metodo_pago, observaciones)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            '''
            
            venta_id = self.db.execute_insert(query_venta, 
                                            (folio, id_cliente, subtotal, descuento_porcentaje,
                                             descuento_monto, total, metodo_pago, observaciones))
            
            if venta_id == 0:
                print("❌ Error al guardar la venta")
                return False
            
            # Insertar detalles de venta y actualizar stock
            query_detalle = '''
                INSERT INTO detalle_ventas (id_venta, id_producto, cantidad, precio_unitario, subtotal_linea)
                VALUES (?, ?, ?, ?, ?)
            '''
            
            for item in self.items_venta:
                # Insertar detalle
                self.db.execute_insert(query_detalle, 
                                     (venta_id, item['id_producto'], item['cantidad'],
                                      item['precio_unitario'], item['subtotal']))
                
                # Actualizar stock
                producto = self.product_manager.buscar_producto(str(item['id_producto']))
                nuevo_stock = producto['stock_actual'] - item['cantidad']
                self.product_manager.actualizar_stock(item['id_producto'], nuevo_stock)
            
            # Mostrar ticket de venta
            self.imprimir_ticket(folio, subtotal, descuento_monto, total, metodo_pago)
            
            # Limpiar venta actual
            self.items_venta = []
            
            print(f"✅ Venta procesada exitosamente. Folio: {folio}")
            return True
            
        except Exception as e:
            print(f"❌ Error al procesar venta: {e}")
            return False
    
    def imprimir_ticket(self, folio: str, subtotal: float, descuento: float, 
                       total: float, metodo_pago: str):
        """Genera el ticket de venta"""
        fecha_actual = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        
        print("\n" + "="*50)
        print("🏪 SISTEMA DE GESTIÓN DE VENTAS")
        print("="*50)
        print(f"Folio: {folio}")
        print(f"Fecha: {fecha_actual}")
        print("-"*50)
        
        for item in self.items_venta:
            print(f"{item['nombre_producto']:<25}")
            print(f"  {item['cantidad']} x ${item['precio_unitario']:.2f} = ${item['subtotal']:.2f}")
        
        print("-"*50)
        print(f"Subtotal: ${subtotal:.2f}")
        if descuento > 0:
            print(f"Descuento: -${descuento:.2f}")
        print(f"TOTAL: ${total:.2f}")
        print(f"Método de pago: {metodo_pago.upper()}")
        print("="*50)
        print("¡Gracias por su compra!")
        print("="*50)
    
    def cancelar_venta(self):
        """Cancela la venta actual"""
        self.items_venta = []
        print("✅ Venta cancelada")
    
    def reporte_ventas_diarias(self, fecha: str = None) -> List[Dict]:
        """Genera reporte de ventas del día"""
        if not fecha:
            fecha = datetime.datetime.now().strftime("%Y-%m-%d")
        
        query = '''
            SELECT v.folio_venta, v.fecha_venta, c.nombre_completo,
                   v.total, v.metodo_pago, v.estado
            FROM ventas v
            LEFT JOIN clientes c ON v.id_cliente = c.id_cliente
            WHERE DATE(v.fecha_venta) = ?
            ORDER BY v.fecha_venta DESC
        '''
        
        return self.db.execute_query(query, (fecha,))

class SistemaVentas:
    """Clase principal del sistema de ventas"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.product_manager = ProductManager(self.db_manager)
        self.customer_manager = CustomerManager(self.db_manager)
        self.sales_manager = SalesManager(self.db_manager, self.product_manager)
        
        # Datos iniciales para prueba
        self.cargar_datos_iniciales()
    
    def cargar_datos_iniciales(self):
        """Carga datos de ejemplo si la base de datos está vacía"""
        productos = self.product_manager.listar_productos()
        
        if not productos:
            print("📦 Cargando productos de ejemplo...")
            
            productos_ejemplo = [
                ("Zapatos Deportivos Nike", 1250.00, 15, "Zapatos deportivos para correr", 800.00, 3, "Calzado"),
                ("Botas Trabajo Caterpillar", 1890.00, 8, "Botas de seguridad industrial", 1200.00, 2, "Calzado"),
                ("Sandalias Casual", 450.00, 25, "Sandalias cómodas para uso diario", 250.00, 5, "Calzado"),
                ("Tenis Casual Adidas", 980.00, 12, "Tenis casuales para uso diario", 600.00, 3, "Calzado"),
                ("Zapatos Formales", 750.00, 6, "Zapatos elegantes para oficina", 450.00, 2, "Calzado")
            ]
            
            for nombre, precio, stock, desc, precio_compra, stock_min, categoria in productos_ejemplo:
                self.product_manager.agregar_producto(
                    nombre, precio, stock, "", desc, precio_compra, stock_min, categoria
                )
            
            print("✅ Productos de ejemplo cargados")
        
        # Cargar cliente general si no existe
        clientes = self.customer_manager.listar_clientes()
        if not clientes:
            self.customer_manager.agregar_cliente("Cliente General", "000-000-0000", "", "")
    
    def mostrar_menu_principal(self):
        """Muestra el menú principal del sistema"""
        print("\n" + "="*60)
        print("🏪 SISTEMA DE GESTIÓN DE VENTAS Y CONTROL DE STOCK")
        print("="*60)
        print("1. 🛍️  Nueva Venta")
        print("2. 📦 Gestión de Productos")
        print("3. 👥 Gestión de Clientes")
        print("4. 📊 Reportes")
        print("5. ⚙️  Configuración")
        print("0. 🚪 Salir")
        print("="*60)
    
    def menu_nueva_venta(self):
        """Maneja el proceso de nueva venta"""
        print("\n🛍️ NUEVA VENTA")
        print("-" * 40)
        
        while True:
            print("\n1. Agregar producto")
            print("2. Ver carrito actual")
            print("3. Aplicar descuento")
            print("4. Finalizar venta")
            print("5. Cancelar venta")
            print("0. Volver al menú principal")
            
            opcion = input("\nSeleccione una opción: ").strip()
            
            if opcion == "1":
                self.agregar_producto_venta()
            elif opcion == "2":
                self.sales_manager.mostrar_venta_actual()
            elif opcion == "3":
                self.aplicar_descuento_venta()
            elif opcion == "4":
                self.finalizar_venta()
                break
            elif opcion == "5":
                self.sales_manager.cancelar_venta()
                break
            elif opcion == "0":
                break
            else:
                print("❌ Opción no válida")
    
    def agregar_producto_venta(self):
        """Agrega un producto a la venta actual"""
        codigo = input("Ingrese código de barras o nombre del producto: ").strip()
        
        if not codigo:
            print("❌ Código no puede estar vacío")
            return
        
        try:
            cantidad = int(input("Cantidad: "))
            if cantidad <= 0:
                print("❌ La cantidad debe ser mayor a 0")
                return
        except ValueError:
            print("❌ Cantidad debe ser un número entero")
            return
        
        self.sales_manager.agregar_item_venta(codigo, cantidad)
    
    def aplicar_descuento_venta(self):
        """Aplica descuento a la venta"""
        if not self.sales_manager.items_venta:
            print("❌ No hay productos en la venta")
            return
        
        try:
            descuento = float(input("Ingrese porcentaje de descuento (0-50): "))
            if 0 <= descuento <= 50:
                descuento_monto = self.sales_manager.aplicar_descuento(descuento)
                subtotal = sum(item['subtotal'] for item in self.sales_manager.items_venta)
                total_con_descuento = subtotal - descuento_monto
                
                print(f"💰 Descuento aplicado: {descuento}% (-${descuento_monto:.2f})")
                print(f"💵 Total con descuento: ${total_con_descuento:.2f}")
            else:
                print("❌ El descuento debe estar entre 0% y 50%")
        except ValueError:
            print("❌ Descuento debe ser un número")
    
    def finalizar_venta(self):
        """Procesa la venta final"""
        if not self.sales_manager.items_venta:
            print("❌ No hay productos en la venta")
            return
        
        # Mostrar resumen
        self.sales_manager.mostrar_venta_actual()
        
        # Confirmar venta
        confirmar = input("\n¿Confirmar venta? (s/N): ").strip().lower()
        if confirmar != 's':
            print("❌ Venta cancelada")
            return
        
        # Datos adicionales
        try:
            descuento = float(input("Descuento % (0 si no aplica): ") or "0")
        except ValueError:
            descuento = 0
        
        metodo_pago = input("Método de pago (efectivo/tarjeta/transferencia) [efectivo]: ").strip() or "efectivo"
        observaciones = input("Observaciones (opcional): ").strip()
        
        # Procesar venta
        self.sales_manager.finalizar_venta(
            id_cliente=None,  # Cliente general por defecto
            descuento_porcentaje=descuento,
            metodo_pago=metodo_pago,
            observaciones=observaciones
        )
    
    def menu_productos(self):
        """Menú de gestión de productos"""
        while True:
            print("\n📦 GESTIÓN DE PRODUCTOS")
            print("-" * 40)
            print("1. Listar productos")
            print("2. Agregar producto")
            print("3. Buscar producto")
            print("4. Productos bajo stock")
            print("5. Actualizar stock")
            print("0. Volver")
            
            opcion = input("\nSeleccione una opción: ").strip()
            
            if opcion == "1":
                self.listar_productos()
            elif opcion == "2":
                self.agregar_producto()
            elif opcion == "3":
                self.buscar_producto()
            elif opcion == "4":
                self.productos_bajo_stock()
            elif opcion == "5":
                self.actualizar_stock()
            elif opcion == "0":
                break
            else:
                print("❌ Opción no válida")
    
    def listar_productos(self):
        """Lista todos los productos"""
        productos = self.product_manager.listar_productos()
        
        if not productos:
            print("📦 No hay productos registrados")
            return
        
        print(f"\n{'ID':<4} {'Código':<15} {'Producto':<30} {'Precio':<10} {'Stock':<8} {'Mín':<5}")
        print("-" * 75)
        
        for producto in productos:
            stock_indicator = "⚠️ " if producto['stock_actual'] <= producto['stock_minimo'] else "✅ "
            print(f"{producto['id_producto']:<4} {producto['codigo_barras']:<15} "
                  f"{producto['nombre_producto']:<30} ${producto['precio_venta']:<9.2f} "
                  f"{stock_indicator}{producto['stock_actual']:<5} {producto['stock_minimo']:<5}")
    
    def agregar_producto(self):
        """Agrega un nuevo producto"""
        print("\n➕ AGREGAR NUEVO PRODUCTO")
        print("-" * 30)
        
        nombre = input("Nombre del producto: ").strip()
        if not nombre:
            print("❌ El nombre es obligatorio")
            return
        
        try:
            precio_venta = float(input("Precio de venta: $"))
            stock = int(input("Stock inicial: "))
            
            codigo = input("Código de barras (opcional): ").strip()
            descripcion = input("Descripción (opcional): ").strip()
            
            precio_compra = 0
            try:
                precio_compra = float(input("Precio de compra (opcional): $") or "0")
            except ValueError:
                pass
            
            stock_minimo = 5
            try:
                stock_minimo = int(input("Stock mínimo [5]: ") or "5")
            except ValueError:
                pass
            
            categoria = input("Categoría (opcional): ").strip()
            
            self.product_manager.agregar_producto(
                nombre, precio_venta, stock, codigo, descripcion,
                precio_compra, stock_minimo, categoria
            )
            
        except ValueError:
            print("❌ Error en los datos ingresados")
    
    def buscar_producto(self):
        """Busca un producto por código o nombre"""
        criterio = input("Ingrese código o nombre del producto: ").strip()
        
        if not criterio:
            print("❌ Debe ingresar un criterio de búsqueda")
            return
        
        producto = self.product_manager.buscar_producto(criterio)
        
        if producto:
            print(f"\n✅ Producto encontrado:")
            print(f"ID: {producto['id_producto']}")
            print(f"Código: {producto['codigo_barras']}")
            print(f"Nombre: {producto['nombre_producto']}")
            print(f"Precio: ${producto['precio_venta']:.2f}")
            print(f"Stock actual: {producto['stock_actual']}")
            print(f"Stock mínimo: {producto['stock_minimo']}")
            print(f"Categoría: {producto['categoria']}")
            
            if producto['stock_actual'] <= producto['stock_minimo']:
                print("⚠️  ALERTA: Stock bajo!")
        else:
            print("❌ Producto no encontrado")
    
    def productos_bajo_stock(self):
        """Muestra productos con stock bajo"""
        productos = self.product_manager.productos_bajo_stock()
        
        if not productos:
            print("✅ Todos los productos tienen stock suficiente")
            return
        
        print(f"\n⚠️  PRODUCTOS CON STOCK BAJO ({len(productos)})")
        print("-" * 50)
        
        for producto in productos:
            print(f"• {producto['nombre_producto']}")
            print(f"  Stock actual: {producto['stock_actual']} | Mínimo: {producto['stock_minimo']}")
    
    def actualizar_stock(self):
        """Actualiza el stock de un producto"""
        criterio = input("Ingrese código o nombre del producto: ").strip()
        
        producto = self.product_manager.buscar_producto(criterio)
        
        if not producto:
            print("❌ Producto no encontrado")
            return
        
        print(f"Producto: {producto['nombre_producto']}")
        print(f"Stock actual: {producto['stock_actual']}")
        
        try:
            nuevo_stock = int(input("Nuevo stock: "))
            if nuevo_stock < 0:
                print("❌ El stock no puede ser negativo")
                return
            
            self.product_manager.actualizar_stock(producto['id_producto'], nuevo_stock)
            print(f"✅ Stock actualizado: {producto['stock_actual']} → {nuevo_stock}")
            
        except ValueError:
            print("❌ El stock debe ser un número entero")
    
    def menu_reportes(self):
        """Menú de reportes"""
        while True:
            print("\n📊 REPORTES")
            print("-" * 20)
            print("1. Ventas del día")
            print("2. Resumen diario")
            print("3. Productos más vendidos")
            print("0. Volver")
            
            opcion = input("\nSeleccione una opción: ").strip()
            
            if opcion == "1":
                self.reporte_ventas_diarias()
            elif opcion == "2":
                self.resumen_diario()
            elif opcion == "3":
                self.productos_mas_vendidos()
            elif opcion == "0":
                break
            else:
                print("❌ Opción no válida")
    
    def reporte_ventas_diarias(self):
        """Muestra reporte de ventas del día"""
        fecha = input("Fecha (YYYY-MM-DD) o Enter para hoy: ").strip()
        
        if not fecha:
            fecha = datetime.datetime.now().strftime("%Y-%m-%d")
        
        ventas = self.sales_manager.reporte_ventas_diarias(fecha)
        
        if not ventas:
            print(f"📊 No hay ventas registradas para {fecha}")
            return
        
        print(f"\n📈 REPORTE DE VENTAS - {fecha}")
        print("=" * 80)
        print(f"{'Folio':<15} {'Hora':<8} {'Cliente':<20} {'Total':<12} {'Pago':<12} {'Estado'}")
        print("-" * 80)
        
        total_ventas = 0
        for venta in ventas:
            hora = datetime.datetime.strptime(venta['fecha_venta'], '%Y-%m-%d %H:%M:%S').strftime('%H:%M')
            cliente = venta['nombre_completo'] or "Cliente General"
            
            print(f"{venta['folio_venta']:<15} {hora:<8} {cliente:<20} "
                  f"${venta['total']:<11.2f} {venta['metodo_pago']:<12} {venta['estado']}")
            
            total_ventas += venta['total']
        
        print("-" * 80)
        print(f"TOTAL DE VENTAS: {len(ventas)} | MONTO TOTAL: ${total_ventas:.2f}")
        print("=" * 80)
    
    def resumen_diario(self):
        """Genera resumen ejecutivo del día"""
        fecha = datetime.datetime.now().strftime("%Y-%m-%d")
        ventas = self.sales_manager.reporte_ventas_diarias(fecha)
        productos_bajo_stock = self.product_manager.productos_bajo_stock()
        
        print(f"\n📋 RESUMEN EJECUTIVO - {fecha}")
        print("=" * 50)
        
        if ventas:
            total_ventas = sum(venta['total'] for venta in ventas)
            
            # Análisis por método de pago
            metodos_pago = {}
            for venta in ventas:
                metodo = venta['metodo_pago']
                metodos_pago[metodo] = metodos_pago.get(metodo, 0) + venta['total']
            
            print(f"💰 Ventas del día: {len(ventas)} transacciones")
            print(f"💵 Ingresos totales: ${total_ventas:.2f}")
            print(f"📊 Ticket promedio: ${total_ventas/len(ventas):.2f}")
            
            print("\n🏦 Distribución por método de pago:")
            for metodo, monto in metodos_pago.items():
                porcentaje = (monto / total_ventas) * 100
                print(f"  • {metodo.capitalize()}: ${monto:.2f} ({porcentaje:.1f}%)")
        else:
            print("💰 No hay ventas registradas hoy")
        
        print(f"\n📦 Productos con stock bajo: {len(productos_bajo_stock)}")
        if productos_bajo_stock:
            print("⚠️  Requieren reabastecimiento:")
            for producto in productos_bajo_stock[:5]:  # Mostrar solo los primeros 5
                print(f"  • {producto['nombre_producto']} (Stock: {producto['stock_actual']})")
        
        print("=" * 50)
    
    def productos_mas_vendidos(self):
        """Muestra los productos más vendidos"""
        query = '''
            SELECT p.nombre_producto, SUM(dv.cantidad) as total_vendido,
                   SUM(dv.subtotal_linea) as ingresos
            FROM detalle_ventas dv
            JOIN productos p ON dv.id_producto = p.id_producto
            JOIN ventas v ON dv.id_venta = v.id_venta
            WHERE DATE(v.fecha_venta) >= DATE('now', '-30 days')
            GROUP BY p.id_producto, p.nombre_producto
            ORDER BY total_vendido DESC
            LIMIT 10
        '''
        
        resultados = self.db_manager.execute_query(query)
        
        if not resultados:
            print("📊 No hay datos de ventas disponibles")
            return
        
        print("\n🏆 TOP 10 PRODUCTOS MÁS VENDIDOS (Últimos 30 días)")
        print("=" * 70)
        print(f"{'#':<3} {'Producto':<35} {'Cantidad':<10} {'Ingresos'}")
        print("-" * 70)
        
        for i, producto in enumerate(resultados, 1):
            print(f"{i:<3} {producto['nombre_producto']:<35} "
                  f"{producto['total_vendido']:<10} ${producto['ingresos']:.2f}")
        
        print("=" * 70)
    
    def ejecutar(self):
        """Método principal para ejecutar el sistema"""
        print("🚀 Iniciando Sistema de Gestión de Ventas...")
        print("✅ Sistema listo para usar")
        
        while True:
            try:
                self.mostrar_menu_principal()
                opcion = input("\nSeleccione una opción: ").strip()
                
                if opcion == "1":
                    self.menu_nueva_venta()
                elif opcion == "2":
                    self.menu_productos()
                elif opcion == "3":
                    self.menu_clientes()
                elif opcion == "4":
                    self.menu_reportes()
                elif opcion == "5":
                    self.menu_configuracion()
                elif opcion == "0":
                    print("\n👋 ¡Gracias por usar el Sistema de Gestión de Ventas!")
                    break
                else:
                    print("❌ Opción no válida. Intente nuevamente.")
                    
            except KeyboardInterrupt:
                print("\n\n👋 Sistema cerrado por el usuario")
                break
            except Exception as e:
                print(f"\n❌ Error inesperado: {e}")
                print("El sistema continuará funcionando...")
    
    def menu_clientes(self):
        """Menú de gestión de clientes"""
        while True:
            print("\n👥 GESTIÓN DE CLIENTES")
            print("-" * 30)
            print("1. Listar clientes")
            print("2. Agregar cliente")
            print("3. Buscar cliente")
            print("0. Volver")
            
            opcion = input("\nSeleccione una opción: ").strip()
            
            if opcion == "1":
                self.listar_clientes()
            elif opcion == "2":
                self.agregar_cliente()
            elif opcion == "3":
                self.buscar_cliente_menu()
            elif opcion == "0":
                break
            else:
                print("❌ Opción no válida")
    
    def listar_clientes(self):
        """Lista todos los clientes"""
        clientes = self.customer_manager.listar_clientes()
        
        if not clientes:
            print("👥 No hay clientes registrados")
            return
        
        print(f"\n{'ID':<4} {'Nombre':<30} {'Teléfono':<15} {'Email'}")
        print("-" * 65)
        
        for cliente in clientes:
            print(f"{cliente['id_cliente']:<4} {cliente['nombre_completo']:<30} "
                  f"{cliente['telefono'] or 'N/A':<15} {cliente['email'] or 'N/A'}")
    
    def agregar_cliente(self):
        """Agrega un nuevo cliente"""
        print("\n➕ AGREGAR NUEVO CLIENTE")
        print("-" * 25)
        
        nombre = input("Nombre completo: ").strip()
        if not nombre:
            print("❌ El nombre es obligatorio")
            return
        
        telefono = input("Teléfono (opcional): ").strip()
        email = input("Email (opcional): ").strip()
        direccion = input("Dirección (opcional): ").strip()
        
        self.customer_manager.agregar_cliente(nombre, telefono, email, direccion)
    
    def buscar_cliente_menu(self):
        """Busca un cliente"""
        criterio = input("Ingrese nombre o teléfono del cliente: ").strip()
        
        if not criterio:
            print("❌ Debe ingresar un criterio de búsqueda")
            return
        
        cliente = self.customer_manager.buscar_cliente(criterio)
        
        if cliente:
            print(f"\n✅ Cliente encontrado:")
            print(f"ID: {cliente['id_cliente']}")
            print(f"Nombre: {cliente['nombre_completo']}")
            print(f"Teléfono: {cliente['telefono'] or 'N/A'}")
            print(f"Email: {cliente['email'] or 'N/A'}")
            print(f"Dirección: {cliente['direccion'] or 'N/A'}")
            print(f"Registrado: {cliente['fecha_registro']}")
        else:
            print("❌ Cliente no encontrado")
    
    def menu_configuracion(self):
        """Menú de configuración del sistema"""
        while True:
            print("\n⚙️ CONFIGURACIÓN")
            print("-" * 20)
            print("1. Información del sistema")
            print("2. Backup de base de datos")
            print("3. Reinicializar base de datos")
            print("0. Volver")
            
            opcion = input("\nSeleccione una opción: ").strip()
            
            if opcion == "1":
                self.info_sistema()
            elif opcion == "2":
                self.backup_database()
            elif opcion == "3":
                self.reinicializar_bd()
            elif opcion == "0":
                break
            else:
                print("❌ Opción no válida")
    
    def info_sistema(self):
        """Muestra información del sistema"""
        productos_count = len(self.product_manager.listar_productos())
        clientes_count = len(self.customer_manager.listar_clientes())
        
        query_ventas = "SELECT COUNT(*) as total FROM ventas"
        ventas_result = self.db_manager.execute_query(query_ventas)
        ventas_count = ventas_result[0]['total'] if ventas_result else 0
        
        print("\n📋 INFORMACIÓN DEL SISTEMA")
        print("=" * 40)
        print(f"🏪 Sistema de Gestión de Ventas v1.0")
        print(f"📅 Fecha actual: {datetime.datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        print(f"💾 Base de datos: {self.db_manager.db_name}")
        print(f"📦 Productos registrados: {productos_count}")
        print(f"👥 Clientes registrados: {clientes_count}")
        print(f"🧾 Ventas procesadas: {ventas_count}")
        
        # Verificar tamaño de archivo de BD
        if os.path.exists(self.db_manager.db_name):
            size_bytes = os.path.getsize(self.db_manager.db_name)
            size_kb = size_bytes / 1024
            print(f"💾 Tamaño BD: {size_kb:.2f} KB")
        
        print("=" * 40)
    
    def backup_database(self):
        """Crea una copia de seguridad de la base de datos"""
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"ventas_backup_{timestamp}.db"
        
        try:
            import shutil
            shutil.copy2(self.db_manager.db_name, backup_name)
            print(f"✅ Backup creado exitosamente: {backup_name}")
        except Exception as e:
            print(f"❌ Error al crear backup: {e}")
    
    def reinicializar_bd(self):
        """Reinicializa la base de datos (CUIDADO: Borra todos los datos)"""
        print("⚠️  ADVERTENCIA: Esta acción eliminará TODOS los datos del sistema")
        print("⚠️  Esta acción NO se puede deshacer")
        
        confirmacion = input("¿Está seguro? Escriba 'CONFIRMAR' para continuar: ").strip()
        
        if confirmacion == "CONFIRMAR":
            try:
                if os.path.exists(self.db_manager.db_name):
                    os.remove(self.db_manager.db_name)
                
                self.db_manager = DatabaseManager()
                self.product_manager = ProductManager(self.db_manager)
                self.customer_manager = CustomerManager(self.db_manager)
                self.sales_manager = SalesManager(self.db_manager, self.product_manager)
                
                self.cargar_datos_iniciales()
                
                print("✅ Base de datos reinicializada exitosamente")
                print("✅ Datos de ejemplo cargados")
                
            except Exception as e:
                print(f"❌ Error al reinicializar: {e}")
        else:
            print("❌ Operación cancelada")


def main():
    """Función principal del programa"""
    try:
        sistema = SistemaVentas()
        sistema.ejecutar()
    except Exception as e:
        print(f"❌ Error fatal del sistema: {e}")
        print("Por favor, contacte al administrador del sistema")


if __name__ == "__main__":
    print("🏪 Sistema de Gestión de Ventas y Control de Stock")
    print("=" * 55)
    print("Desarrollado en Python con SQLite")
    print("Versión 1.0 - Agosto 2024")
    print("=" * 55)
    
    main()