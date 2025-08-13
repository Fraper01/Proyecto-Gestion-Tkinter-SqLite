"""
Aplicación de Gestión de Productos con Tkinter y SQLite
------------------------------------------------------
Este script crea una interfaz gráfica (GUI) para gestionar una base de datos de productos.
Permite añadir, eliminar y editar productos, que se almacenan en un archivo SQLite.

Características principales:
- Interfaz gráfica creada con la librería Tkinter.
- Manejo de base de datos SQLite para persistencia de datos.
- Operaciones CRUD (Crear, Leer, Actualizar, Borrar).
- Validación de entrada de datos.
- Manejo de errores para prevenir fallos en la base de datos y la interfaz.
- Diseño portable: la base de datos se crea en la misma carpeta del script.
- Elaboración por Francisco Javier Pérez, 2025
"""

from tkinter import Tk, Frame, Button, Label, Entry, messagebox, Toplevel, StringVar
from tkinter import ttk
import sqlite3

class Product:
    """
    Clase principal de la aplicación de gestión de productos.
    """
    # La base de datos se creará en el mismo directorio que este script.
    DB_NAME = "database.db"

    def __init__(self, window: Tk) -> None:
        """
        Inicializa la aplicación y la ventana principal.
        """
        self.window = window
        self.window.title("Aplicación de Productos")

        # Configurar la base de datos y la tabla al iniciar la aplicación.
        self._create_db_and_table()

        # Crear los widgets de la interfaz gráfica.
        self._create_widgets()

        # Cargar los productos existentes en el Treeview.
        self.get_products()

    def _create_db_and_table(self):
        """
        Crea la base de datos y la tabla de productos si no existen.
        """
        try:
            with sqlite3.connect(self.DB_NAME) as conn:
                cursor = conn.cursor()
                # La consulta usa IF NOT EXISTS para ser idempotente
                query = """
                CREATE TABLE IF NOT EXISTS Productos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    price REAL
                );
                """
                cursor.execute(query)
                conn.commit()
        except sqlite3.Error as error:
            print(f"Error al inicializar la base de datos: {error}")
            messagebox.showerror(title=self.window.title(), message=f"Error al inicializar la base de datos: {error}")

    def run_query(self, query: str, parameters: tuple = ()) -> list:
        """
        Ejecuta una consulta SQL y maneja la conexión a la base de datos.
        Devuelve el resultado de la consulta.
        """
        result = []
        try:
            with sqlite3.connect(self.DB_NAME) as conn:
                cursor = conn.cursor()
                cursor.execute(query, parameters)
                result = cursor.fetchall()
                conn.commit()
        except sqlite3.Error as error:
            # En caso de error, mostrar un mensaje al usuario.
            self.message['text'] = str(error)
            print(f"Error en la consulta SQL: {error}")
        return result

    def get_products(self):
        """
        Obtiene todos los productos de la base de datos y los muestra en el Treeview.
        """
        # Limpiar el Treeview antes de insertar nuevos datos.
        records = self.tree.get_children()
        for record in records:
            self.tree.delete(record)
        
        # Obtener los productos de la base de datos.
        query = "SELECT * FROM Productos ORDER BY name DESC;"
        db_rows = self.run_query(query=query)
        
        # Insertar los productos en el Treeview.
        for row in db_rows:
            self.tree.insert("", 0, text=row[1], values=row[2])

    def validate_input(self) -> bool:
        """
        Valida que los campos de entrada no estén vacíos y que el precio sea un número válido.
        """
        try:
            if not self.name_entry.get() or not self.price_entry.get():
                self.message['text'] = "Los campos Nombre y Precio son requeridos."
                return False
            
            # Intentar convertir el precio a un número para validar.
            price_value = float(self.price_entry.get())
            if price_value <= 0:
                self.message['text'] = "El precio debe ser un valor positivo."
                return False

            self.message['text'] = ""  # Limpiar el mensaje de error si todo es correcto.
            return True
        except ValueError:
            self.message['text'] = "El precio debe ser un número válido."
            return False

    def clear_entries(self):
        """
        Limpia los campos de entrada de nombre y precio.
        """
        self.name_entry.delete(0, "end")
        self.price_entry.delete(0, "end")

    def add_product(self):
        """
        Añade un nuevo producto a la base de datos.
        """
        if self.validate_input():
            name = self.name_entry.get()
            price = self.price_entry.get()
            query = "INSERT INTO Productos(name, price) VALUES (?, ?)"
            self.run_query(query, parameters=(name, price))
            self.message['text'] = f"El producto '{name}' ha sido agregado satisfactoriamente."
            self.get_products()
            self.clear_entries()

    def delete_product(self):
        """
        Elimina el producto seleccionado del Treeview y la base de datos.
        """
        self.message['text'] = ""
        try:
            selected_item = self.tree.selection()[0]
            name = self.tree.item(selected_item)['text']
            
            query = "DELETE FROM Productos WHERE name = ?;"
            self.run_query(query, parameters=(name,))
            self.message['text'] = f"El registro '{name}' fue eliminado satisfactoriamente."
            self.get_products()
            self.clear_entries()
        except IndexError:
            self.message['text'] = "Debe seleccionar un registro primero."

    def edit_product(self):
        """
        Abre una nueva ventana para editar el producto seleccionado.
        """
        self.message['text'] = ""
        try:
            selected_item = self.tree.selection()[0]
            name = self.tree.item(selected_item)['text']
            old_price = self.tree.item(selected_item)['values'][0]

            self.edit_window = Toplevel()
            self.edit_window.title("Editar Producto")

            # Widgets de la ventana de edición.
            Label(self.edit_window, text="Nombre anterior:").grid(row=0, column=1)
            Entry(self.edit_window, textvariable=StringVar(self.edit_window, value=name), state="readonly").grid(row=0, column=2)
            
            Label(self.edit_window, text="Nombre nuevo:").grid(row=1, column=1)
            new_name = Entry(self.edit_window)
            new_name.grid(row=1, column=2)
            
            Label(self.edit_window, text="Precio anterior:").grid(row=2, column=1)
            Entry(self.edit_window, textvariable=StringVar(self.edit_window, value=old_price), state="readonly").grid(row=2, column=2)
            
            Label(self.edit_window, text="Precio nuevo:").grid(row=3, column=1)
            new_price = Entry(self.edit_window)
            new_price.grid(row=3, column=2)
            
            Button(self.edit_window, text="Guardar Producto", command=lambda: self.save_edited_record(name, new_name.get(), old_price, new_price.get())).grid(row=4, column=1, columnspan=2, sticky="ew")

        except IndexError:
            self.message['text'] = "Debe seleccionar un registro para editar."

    def save_edited_record(self, old_name, new_name, old_price, new_price):
        """
        Guarda los cambios de un producto editado en la base de datos.
        """
        query = "UPDATE Productos SET name=?, price=? WHERE name=? AND price=?;"
        parameters = (new_name, new_price, old_name, old_price)
        self.run_query(query, parameters=parameters)
        self.edit_window.destroy()
        self.message['text'] = f"El registro '{new_name}' ha sido modificado."
        self.get_products()
        self.clear_entries()

    def _create_widgets(self):
        """
        Configura los widgets de la ventana principal.
        """
        # Frame para el formulario de registro de productos.
        frame = Frame(self.window)
        frame.grid(row=0, column=0, columnspan=3, pady=20, padx=10)

        Label(frame, text="Nombre:").grid(row=1, column=0, sticky="e", padx=5, pady=5)
        self.name_entry = Entry(frame)
        self.name_entry.grid(row=1, column=1, padx=5, pady=5)

        Label(frame, text="Precio:").grid(row=2, column=0, sticky="e", padx=5, pady=5)
        self.price_entry = Entry(frame)
        self.price_entry.grid(row=2, column=1, padx=5, pady=5)

        Button(frame, text="Guardar Producto", command=self.add_product).grid(row=3, columnspan=2, sticky="ew", padx=5, pady=5)

        # Mensaje para el usuario.
        self.message = Label(text="", fg="red")
        self.message.grid(row=3, column=0, columnspan=2, sticky="ew", padx=10)

        # Treeview para mostrar la lista de productos.
        self.tree = ttk.Treeview(self.window, height=10, columns=("price"))
        self.tree.grid(row=4, column=0, columnspan=2, padx=10)
        self.tree.heading("#0", text="Nombre", anchor="center")
        self.tree.heading("price", text="Precio", anchor="center")

        # Botones para acciones.
        button_frame = Frame(self.window)
        button_frame.grid(row=5, column=0, columnspan=2, pady=10, padx=10)
        
        Button(button_frame, text="Eliminar", command=self.delete_product).grid(row=0, column=0, sticky="ew", padx=5)
        Button(button_frame, text="Editar", command=self.edit_product).grid(row=0, column=1, sticky="ew", padx=5)

        # Darle foco al campo de nombre al inicio.
        self.name_entry.focus()


if __name__ == "__main__":
    main_window = Tk()
    app = Product(main_window)
    main_window.mainloop()
