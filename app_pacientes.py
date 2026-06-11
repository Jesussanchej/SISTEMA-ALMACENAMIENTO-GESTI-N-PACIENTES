import os
import sys
import sqlite3
import datetime

# --- LIBRERÍAS PARA EL CORREO (SMTP Y MIME) ---
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import IMAGENES_AMBULATORIO

# --- LIBRERÍAS DE PYSIDE6 (INTERFAZ Y RECURSOS) ---
from PySide6.QtWidgets import (QApplication, QTableWidgetItem, QMessageBox, QInputDialog, QFileDialog, QLabel, QMainWindow)
from PySide6.QtPrintSupport import QPrinter, QPrintDialog
from PySide6.QtGui import QPixmap, QIcon, QPainter, QFont, QDesktopServices
from PySide6.QtCore import Qt, QFile, QTimer, QRect, QUrl
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import QTreeWidgetItem

# busqueda de archivo
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# clase que engloba la ventana de la app
class VentanaPacientes:
    def __init__(self):
        # para encontrar elarchivo ui
        loader = QUiLoader()
        pacientes_ui = resource_path("INTERFAS_GRAFICA_AMBULATORIO.ui")
        self.ventana = loader.load(pacientes_ui)
        
        
        # coneccion a la base de datos
        self.conexion = sqlite3.connect("pacientes.db")
        self.cursor = self.conexion.cursor()
        self.cursor.execute("CREATE TABLE IF NOT EXISTS pacientes (cedula INTEGER PRIMARY KEY, nombre_y_apellido TEXT, fecha_nacimiento TEXT)")
        self.cursor.execute("CREATE TABLE IF NOT EXISTS consultas (id_consulta INTEGER PRIMARY KEY AUTOINCREMENT, cedula_paciente INTEGER, motivo TEXT, diagnostico TEXT, fecha_consulta TEXT, FOREIGN KEY (cedula_paciente) REFERENCES pacientes(cedula))")
        self.conexion.commit()
        self.cargar_datos_en_tabla()
        
        self.configurar_tabla()
        self.configurar_tabla2()
        
        self.ventana.BTN_AGREGAR.clicked.connect(self.agregar_paciente)
        self.ventana.BTN_EDITAR.clicked.connect(self.editar_paciente)
        self.ventana.BTN_ELIMINAR_2.clicked.connect(self.eliminar_paciente)
        self.ventana.BTN_MANUAL.clicked.connect(self.abrir_manual_de_usuario)
        
        # CONECCION CON EL HISOTRIAL DE CONSULTAS
        self.ventana.TABLA_DATOS.itemClicked.connect(self.mostrar_historial_consultas)
        
        # botones para el historial de consultas
        self.ventana.BTN_AGREGAR_2.clicked.connect(self.agregar_consulta)
        self.ventana.BTN_ELIMINAR_3.clicked.connect(self.eliminar_consulta)
        self.ventana.BTN_IMPRIMIR.clicked.connect(self.imprimir_consulta)
        
        # filtro de busqueda
        self.ventana.LBL_FILTRAR.textChanged.connect(self.filtrar)

# ---------------------------------------------------------------------------------------------------------
    def configurar_tabla(self):
        tabla = self.ventana.TABLA_DATOS
        tabla.setColumnWidth(0, 140)
        tabla.setColumnWidth(1, 220)
        tabla.setColumnWidth(2, 70)
        
    def configurar_tabla2(self):
        tabla = self.ventana.TABLA_CONSULTAS
        tabla.setColumnWidth(0, 250)
        tabla.setColumnWidth(1, 250)
        tabla.setColumnWidth(2, 100)
    
    def cargar_datos_en_tabla(self):
        self.ventana.TABLA_DATOS.clear() # Limpiamos lo viejo
        # Supongamos que traes esto de la base de datos
        self.cursor.execute("SELECT cedula, nombre_y_apellido, fecha_nacimiento FROM pacientes")
        pacientes = self.cursor.fetchall()
        for p in pacientes:
            # Creamos la fila item con los datos del paciente
            # Convertimos a string porque el TreeWidget espera texto
            item = QTreeWidgetItem([str(p[0]), str(p[1]), str(p[2])])
            # Lo agregamos a la tabla
            self.ventana.TABLA_DATOS.addTopLevelItem(item)
        
    def agregar_paciente(self):
        cedula, ok = QInputDialog.getInt(self.ventana, "Agregar Paciente", "Cédula:")
        if ok and cedula:
            nombre, ok = QInputDialog.getText(self.ventana, "Agregar Paciente", "Nombre y Apellido:")
            nombre = nombre.title()
            if ok and nombre:
                fecha_nacimiento, ok = QInputDialog.getText(self.ventana, "Agregar Paciente", "Fecha de Nacimiento (YYYY-MM-DD):")
                if ok and fecha_nacimiento:
                    self.cursor.execute("INSERT INTO pacientes (cedula, nombre_y_apellido, fecha_nacimiento) VALUES (?, ?, ?)", (cedula, nombre, fecha_nacimiento))
                    self.conexion.commit()
                    self.cargar_datos_en_tabla()
                else:
                    QMessageBox.warning(self.ventana, "Error", "Fecha de nacimiento no válida.")
    
    def editar_paciente(self, cedula):
        item_seleccionado = self.ventana.TABLA_DATOS.currentItem()

        if not item_seleccionado:
            QMessageBox.warning(self.ventana, "Error", "No se ha seleccionado ningún paciente.")
            return
        
        cedula_clave = item_seleccionado.text(0)
        nombre_actual = item_seleccionado.text(1)
        fecha_nacimiento_actual = item_seleccionado.text(2)

        nombre_nuevo, ok = QInputDialog.getText(self.ventana, "Editar Paciente", "Nombre y Apellido:", text=nombre_actual)
        nombre_nuevo = nombre_nuevo.title()
        if ok and nombre_nuevo:
            fecha_nacimiento_nueva, ok = QInputDialog.getText(self.ventana, "Editar Paciente", "Fecha de Nacimiento (YYYY-MM-DD):", text=fecha_nacimiento_actual)
            if ok and fecha_nacimiento_nueva:
                self.cursor.execute("UPDATE pacientes SET nombre_y_apellido = ?, fecha_nacimiento = ? WHERE cedula = ?", (nombre_nuevo, fecha_nacimiento_nueva, cedula_clave))
                self.conexion.commit()
                self.cargar_datos_en_tabla()
    
    def eliminar_paciente(self):
        item_seleccionado = self.ventana.TABLA_DATOS.currentItem()
        
        if not item_seleccionado:
            QMessageBox.warning(self.ventana, "SEGURIDAD", "SELECCIONE UN PACIENTE")
            return
        
        cedula_id = item_seleccionado.text(0)
        nombre = item_seleccionado.text(1)
        respuesta = QMessageBox.question(self.ventana, "Seguridad", f"¿Está seguro de eliminar a {nombre}?", QMessageBox.Yes | QMessageBox.No)
        if respuesta == QMessageBox.Yes :
            self.cursor.execute("DELETE FROM pacientes WHERE cedula = ?", (cedula_id,))
            self.conexion.commit()
            self.cargar_datos_en_tabla()

# funcion para mostrar el historial de consultas de un paciente al hacer click en su fila de la tabla
    def mostrar_historial_consultas(self, item):
        item = self.ventana.TABLA_DATOS.currentItem()
        if not item:
            return
        
        cedula_paciente = item.text(0)
        self.ventana.TABLA_CONSULTAS.clear()
        
        self.cursor.execute("SELECT motivo, diagnostico, fecha_consulta FROM consultas WHERE cedula_paciente = ?", (cedula_paciente,))
        historial = self.cursor.fetchall()
        
        for filas in historial:
            nuevo_item = QTreeWidgetItem([str(filas[0]), str(filas[1]), str(filas[2])])
            self.ventana.TABLA_CONSULTAS.addTopLevelItem(nuevo_item)

    # funcion para agregar una consulta al paciente seleccionado
    def agregar_consulta(self):
        item_seleccionado = self.ventana.TABLA_DATOS.currentItem()
        if not item_seleccionado:
            QMessageBox.warning(self.ventana, "Atención", "Seleccione un paciente.")
            return
        cedula_paciente = item_seleccionado.text(0)
        motivo, ok1 = QInputDialog.getText(self.ventana, "Nueva Consulta", "Motivo de la consulta:")
        if ok1 and motivo:
            motivo = motivo.title()
            diagnostico, ok2 = QInputDialog.getText(self.ventana, "Nueva Consulta", "Diagnóstico:")
            if ok2 and diagnostico:
                diagnostico = diagnostico.title()
                fecha_hoy = datetime.date.today().strftime("%Y-%m-%d")
                self.cursor.execute(
                    "INSERT INTO consultas (cedula_paciente, motivo, diagnostico, fecha_consulta) VALUES (?, ?, ?, ?)",
                    (cedula_paciente, motivo, diagnostico, fecha_hoy)
                )
                self.conexion.commit()
                # Refrescar la tabla de consultas inmediatamente
                self.mostrar_historial_consultas(item_seleccionado)

    def eliminar_consulta(self):
        item_consulta = self.ventana.TABLA_CONSULTAS.currentItem()
        if not item_consulta:
            QMessageBox.warning(self.ventana, "Error", "Seleccione la consulta que desea eliminar.")
            return

        # Como no mostramos el ID en el TreeWidget, buscaremos por los campos visibles
        # Lo ideal sería tener el ID oculto, pero por ahora:
        motivo = item_consulta.text(0)
        diagnostico = item_consulta.text(1)
        fecha_consulta = item_consulta.text(2)


        respuesta = QMessageBox.question(self.ventana, "Confirmar", "¿Eliminar este registro de consulta?", QMessageBox.Yes | QMessageBox.No)
        if respuesta == QMessageBox.Yes:
            self.cursor.execute(
                "DELETE FROM consultas WHERE motivo = ? AND diagnostico = ? AND fecha_consulta = ?", 
                (motivo, diagnostico, fecha_consulta)
            )
            self.conexion.commit()
            # Refrescar usando el paciente seleccionado en la tabla principal
            self.mostrar_historial_consultas(self.ventana.TABLA_DATOS.currentItem())
    
    
    def imprimir_consulta(self):
        tabla_pacientes = self.ventana.TABLA_DATOS
        tabla_consultas = self.ventana.TABLA_CONSULTAS
        
        fila_paciente = tabla_pacientes.currentItem()
        fila_consulta = tabla_consultas.currentItem()
        if not fila_paciente or not fila_consulta:
            QMessageBox.warning(self.ventana, "Error", "Seleccione un paciente y una consulta para imprimir.")
            return
        
        impresora = QPrinter()
        dialog = QPrintDialog(impresora, self.ventana)
        if dialog.exec():
            pintor = QPainter(impresora)
            
            
            # titulo
            fuente = QFont("Arial", 30)
            pintor.setFont(fuente)
            pintor.drawText(250, 200, "Consulta Médica")
            
            fuente = QFont("Times New Roman", 14)
            pintor.setFont(fuente)
            
            for i in range(tabla_pacientes.columnCount()):
                cedula = fila_paciente.text(0)
                nombre = fila_paciente.text(1)
                for i in range(tabla_consultas.columnCount()):
                    motivo = fila_consulta.text(0)
                    diagnostico = fila_consulta.text(1)
                    fecha_consulta = fila_consulta.text(2)
                    
                    cuadro_de_texto = QRect(75, 300, 635, 500)
                    
                    parrafo = f"Se hace constar la atención médica brindada al ciudadano/a {nombre}, identificado con la cédula de identidad V-{cedula}, quien se presentó en las instalaciones de salud el día {fecha_consulta}. Durante la entrevista clínica, el paciente refirió como motivo principal de consulta {motivo}, describiendo la sintomatología actual. Tras realizar el examen físico pertinente y la evaluación de los signos presentados, el facultativo procedió a establecer el diagnóstico definitivo de {diagnostico}, procediendo a registrarlo en su historial médico para su debido seguimiento."
                    
                    pintor.drawText(cuadro_de_texto, Qt.TextWordWrap | Qt.AlignJustify, parrafo)
                    pintor.drawLine(75, 700, 710, 700) # Línea horizontal decorativa al final del texto
                    pintor.drawText(75, 720, "Firma del Médico") # Texto debajo de la línea
            pintor.end()
            
    def filtrar(self):
        arbol = self.ventana.TABLA_DATOS
        usuario = self.ventana.LBL_FILTRAR.text().lower()
        contador = 0
        for i in range(arbol.topLevelItemCount()):
            item = arbol.topLevelItem(i)
            cedula = item.text(0)
            nombre = item.text(1).lower()
            if usuario in cedula or usuario in nombre:
                item.setHidden(False)
                contador += 1
            else:
                item.setHidden(True)
        if contador == 0:
            QMessageBox.information(self.ventana, "Búsqueda", "No se encontraron resultados.")
            self.ventana.LBL_FILTRAR.clear()
            
# Enlace al manual de usuario
    def abrir_manual_de_usuario(self):
        url_manual = QUrl("https://drive.google.com/file/d/1Gya5O0Kf6mO05ipyYjFhoixDAqhz7BdT/view?usp=sharing")
        QDesktopServices.openUrl(url_manual)

    def mostrar(self):
        self.ventana.show()
# ---------------------------------------------------------------------------------------------------------
if __name__ == "__main__": 
    app = QApplication(sys.argv)
    mi_app = VentanaPacientes() # Instanciamos la clase
    # OPCIÓN A: Maximizar (llena la pantalla pero deja ver la barra de tareas)
    mi_app.ventana.showMaximized() 
    sys.exit(app.exec())