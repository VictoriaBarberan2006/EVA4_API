class Departamento:
    def __init__(self, id_departamento, nombre):
        self.__id_departamento = id_departamento
        self.__nombre = nombre
        self.__empleados = []

    def asignar_empleado(self, empleado):
        if empleado not in self.__empleados:
            self.__empleados.append(empleado)

    def quitar_empleado(self, empleado):
        if empleado in self.__empleados:
            self.__empleados.remove(empleado)

    def listar_empleados(self):
        return self.__empleados

    def mostrar_datos(self):
        return {
            "id_departamento": self.__id_departamento,
            "nombre": self.__nombre,
        }

    def get_id_departamento(self):
        return self.__id_departamento

    def get_nombre(self):
        return self.__nombre