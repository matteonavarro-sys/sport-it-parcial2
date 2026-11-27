import json
import os


# FUNCIONES PARA GUARDAR Y LEER EL ARCHIVO JSON


def cargar_productos(ruta_archivo):
    """
    Esta función lee la lista de productos desde el archivo JSON.
    Si el archivo existe y tiene datos, los devuelve.
    Si el archivo no existe o está vacío, devuelve una lista vacía [].
    No usa try-except porque valida la existencia del archivo con os.path.exists.
    """
    if os.path.exists(ruta_archivo):
        archivo = open(ruta_archivo, "r", encoding="utf-8")
        contenido = archivo.read()
        archivo.close()
        
        # Si el archivo tiene texto dentro, lo convertimos a lista de Python
        if contenido.strip() != "":
            return json.loads(contenido)
            
    # Si no existe o está vacío, devolvemos una lista vacía
    return []

def guardar_productos(ruta_archivo, lista_productos):
    """
    Esta función guarda la lista de productos en el archivo JSON.
    Escribe los datos formateados para que se vean prolijos.
    """
    archivo = open(ruta_archivo, "w", encoding="utf-8")
    json.dump(lista_productos, archivo, indent=4, ensure_ascii=False)
    archivo.close()


# FUNCIONES PARA COMPROBAR LO QUE INGRESA EL USUARIO (SIN TRY-EXCEPT)


def solicitar_entero_positivo(mensaje):
    """
    Pide un número entero y se asegura de que solo sean números positivos.
    Usa el método .isdigit() para saber si la entrada es un número válido.
    """
    entrada = input(mensaje)
    while not entrada.isdigit():
        print(" Error: Debe ingresar un número entero válido (positivo).")
        entrada = input(mensaje)
    return int(entrada)

def solicitar_flotante_positivo(mensaje):
    """
    Pide un número con coma/decimal (ejemplo: 150.50).
    Divide el texto por el punto decimal para revisar que las partes sean números,
    cumpliendo con la regla de NO usar try-except.
    """
    entrada = input(mensaje)
    valido = False
    
    while not valido:
        partes = entrada.split(".")
        # Caso 1: Es un número entero sin punto (ejemplo: 200)
        if len(partes) == 1 and partes[0].isdigit():
            valido = True
        # Caso 2: Tiene un solo punto y números a ambos lados (ejemplo: 150.50)
        elif len(partes) == 2 and partes[0].isdigit() and partes[1].isdigit():
            valido = True
        else:
            print(" Error: Debe ingresar un valor numérico/decimal válido (ej: 150.50 o 200).")
            entrada = input(mensaje)
            
    return float(entrada)



# OPCIONES Y FUNCIONES DEL PROGRAMA


def alta_producto(lista_productos):
    """
    Agrega un producto nuevo.
    Pide los datos y los guarda en un diccionario.
    """
    print("\n--- ALTA DE NUEVO PRODUCTO ---")
    id_prod = solicitar_entero_positivo("Ingrese el ID del producto: ")
    
    # Revisar si el ID ya lo tiene otro producto
    for p in lista_productos:
        if p["id"] == id_prod:
            print(f" Error: Ya existe un producto registrado con el ID {id_prod}.")
            return lista_productos

    nombre = input("Ingrese el nombre del producto: ").strip()
    categoria = input("Ingrese la categoría del producto: ").strip()
    precio = solicitar_flotante_positivo("Ingrese el precio del producto: $")
    stock = solicitar_entero_positivo("Ingrese el stock inicial: ")

    # Creación del diccionario con los datos del producto
    nuevo_producto = {
        "id": id_prod,
        "nombre": nombre,
        "categoria": categoria,
        "precio": precio,
        "stock": stock
    }

    # Guardamos el diccionario en la lista
    lista_productos.append(nuevo_producto)
    print(f" Producto '{nombre}' registrado con éxito.")
    return lista_productos


def listar_productos(lista_productos):
    """
    Muestra en pantalla la lista completa de productos guardados.
    """
    print("\n--- LISTADO TOTAL DE PRODUCTOS ---")
    if len(lista_productos) == 0:
        print(" No hay productos registrados en el inventario.")
        return

    # Encabezado de la tabla
    print(f"{'ID':<8} | {'NOMBRE':<25} | {'CATEGORÍA':<15} | {'PRECIO':<10} | {'STOCK':<8}")
    print("-" * 75)
    
    # Recorremos la lista mostrando cada producto
    for p in lista_productos:
        print(f"{p['id']:<8} | {p['nombre']:<25} | {p['categoria']:<15} | ${p['precio']:<9.2f} | {p['stock']:<8}")


def buscar_producto_por_id(lista_productos):
    """
    Busca un producto en la lista utilizando su número de ID.
    """
    print("\n--- BÚSQUEDA DE PRODUCTO POR ID ---")
    id_buscar = solicitar_entero_positivo("Ingrese el ID del producto a buscar: ")
    
    encontrado = False
    for p in lista_productos:
        if p["id"] == id_buscar:
            print("\n Producto Encontrado:")
            print(f"  • ID: {p['id']}")
            print(f"  • Nombre: {p['nombre']}")
            print(f"  • Categoría: {p['categoria']}")
            print(f"  • Precio: ${p['precio']:.2f}")
            print(f"  • Stock: {p['stock']} unidades")
            encontrado = True
            break
            
    if not encontrado:
        print(f" No se encontró ningún producto con el ID {id_buscar}.")


def actualizar_stock(lista_productos):
    """
    Busca un producto por su ID y permite cambiar la cantidad de stock disponible.
    """
    print("\n--- ACTUALIZACIÓN DE STOCK ---")
    id_buscar = solicitar_entero_positivo("Ingrese el ID del producto a actualizar: ")
    
    encontrado = False
    for p in lista_productos:
        if p["id"] == id_buscar:
            encontrado = True
            print(f"Producto: {p['nombre']} | Stock actual: {p['stock']}")
            nuevo_stock = solicitar_entero_positivo("Ingrese la nueva cantidad de stock: ")
            p["stock"] = nuevo_stock
            print(f" Stock actualizado con éxito a {nuevo_stock} unidades.")
            break
            
    if not encontrado:
        print(f" No se encontró ningún producto con el ID {id_buscar}.")
        
    return lista_productos


def calcular_valor_inventario(lista_productos):
    """
    Suma la multiplicación de Precio x Stock de cada producto para saber la plata total del inventario.
    """
    print("\n--- CÁLCULO DE VALOR DE INVENTARIO ---")
    if len(lista_productos) == 0:
        print(" El inventario está vacío. Valor total: $0.00")
        return

    valor_total = 0.0
    for p in lista_productos:
        valor_total += (p["precio"] * p["stock"])

    print(f" El valor total acumulado del inventario es: ${valor_total:,.2f}")


def eliminar_producto(lista_productos):
    """
    Elimina un producto de la lista buscando su número de ID con la función .pop().
    """
    print("\n--- ELIMINACIÓN DE PRODUCTO ---")
    id_buscar = solicitar_entero_positivo("Ingrese el ID del producto a eliminar: ")
    
    posicion_encontrada = -1
    for i in range(len(lista_productos)):
        if lista_productos[i]["id"] == id_buscar:
            posicion_encontrada = i
            break

    if posicion_encontrada != -1:
        # Usamos .pop() para quitar el producto de la lista según su posición
        producto_eliminado = lista_productos.pop(posicion_encontrada)
        print(f" El producto '{producto_eliminado['nombre']}' (ID: {id_buscar}) fue eliminado correctamente.")
    else:
        print(f" No se encontró ningún producto con el ID {id_buscar}.")

    return lista_productos



# MENÚ PRINCIPAL Y CONTROL DEL PROGRAMA


def menu_principal():
    ruta_json = "productos.json"
    # Cargar datos al iniciar
    productos = cargar_productos(ruta_json)
    
    ejecutando = True
    
    # Bucle principal del menú
    while ejecutando:
        print("\n==========================================")
        print("     SISTEMA DE GESTIÓN - SPORT-IT        ")
        print("==========================================")
        print("1. Alta de Producto")
        print("2. Listado Total de Productos")
        print("3. Búsqueda por ID")
        print("4. Actualización de Stock")
        print("5. Cálculo de Valor de Inventario")
        print("6. Eliminar Producto")
        print("7. Salir")
        print("==========================================")
        
        opcion = input("Seleccione una opción (1-7): ").strip()
        
        # Estructura match-case para las opciones elegidas por el usuario
        match opcion:
            case "1":
                productos = alta_producto(productos)
                guardar_productos(ruta_json, productos)
            case "2":
                listar_productos(productos)
            case "3":
                buscar_producto_por_id(productos)
            case "4":
                productos = actualizar_stock(productos)
                guardar_productos(ruta_json, productos)
            case "5":
                calcular_valor_inventario(productos)
            case "6":
                productos = eliminar_producto(productos)
                guardar_productos(ruta_json, productos)
            case "7":
                print("\n Guardando datos y saliendo del sistema... ¡Gracias por utilizar Sport-IT!")
                guardar_productos(ruta_json, productos)
                ejecutando = False
            case _:
                print(" Opción no válida. Por favor, seleccione un número entre 1 y 7.")


# Punto de arranque del programa
if __name__ == "__main__":
    menu_principal()