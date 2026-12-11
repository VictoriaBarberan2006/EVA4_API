class Proyecto:
    def __init__(self, id_proyecto, nombre, descripcion):
        self.__id_proyecto = id_proyecto
        self.__nombre = nombre
        self.__descripcion = descripcion
        self.__empleados = []

    def asignar_empleado(self, empleado):
        if empleado not in self.__empleados:
            self.__empleados.append(empleado)

    def desasignar_empleado(self, empleado):
        if empleado in self.__empleados:
            self.__empleados.remove(empleado)

    def listar_empleados(self):
        return self.__empleados

    def calcular_horas_totales(self):
        total = 0
        for empleado in self.__empleados:
            total += empleado.obtener_total_horas()
        return total

    def mostrar_datos(self):
        return {
            "id_proyecto": self.__id_proyecto,
            "nombre": self.__nombre,
            "descripcion": self.__descripcion,
        }

    def get_id_proyecto(self):
        return self.__id_proyecto

    def get_nombre(self):
        return self.__nombre