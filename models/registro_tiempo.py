from datetime import date, datetime


class RegistroTiempo:
    def __init__(
        self, fecha, horas, descripcion, id_registro=None, id_empleado=None
    ):
        self.__id_registro = id_registro
        self.__id_empleado = id_empleado
        self.__fecha = fecha
        self.__horas = horas
        self.__descripcion = descripcion

    def validar(self):
        return self.__horas > 0 and self.__descripcion.strip() != ""

    def get_horas(self):
        return self.__horas

    def get_id_registro(self):
        return self.__id_registro

    def set_id_registro(self, id_registro):
        self.__id_registro = id_registro

    def get_id_empleado(self):
        return self.__id_empleado

    def get_fecha(self):
        if isinstance(self.__fecha, (date, datetime)):
            return self.__fecha.isoformat()
        return self.__fecha

    def get_descripcion(self):
        return self.__descripcion