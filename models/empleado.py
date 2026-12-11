from models.persona import Persona
from models.registro_tiempo import RegistroTiempo


class Empleado(Persona):
    def __init__(self, nombre, direccion, telefono, email, id_empleado, fecha_ingreso, salario):
        super().__init__(nombre, direccion, telefono, email)
        self.__id_empleado = id_empleado
        self.__fecha_ingreso = fecha_ingreso
        self.__salario = salario
        self.__registro_tiempo = []

    def registrar_horas(self, fecha, horas, descripcion):
        registro = RegistroTiempo(fecha, horas, descripcion)
        self.__registro_tiempo.append(registro)
        return registro

    def obtener_total_horas(self):
        total = 0
        for registro in self.__registro_tiempo:
            total += registro.get_horas()
        return total

    def mostrar_datos(self):
        datos = super().mostrar_datos()
        datos["id_empleado"] = self.__id_empleado
        datos["fecha_ingreso"] = self.__fecha_ingreso
        datos["salario"] = self.__salario
        return datos

    def get_salario(self):
        return self.__salario

    def get_id_empleado(self):
        return self.__id_empleado