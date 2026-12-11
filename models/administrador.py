from models.empleado import Empleado


class Administrador(Empleado):
    def __init__(self, nombre, direccion, telefono, email, id_empleado, fecha_ingreso, salario):
        super().__init__(nombre, direccion, telefono, email, id_empleado, fecha_ingreso, salario)
        self.__empleados = []

    def consultar_equipo(self, empleados):
        nombres = []
        for empleado in empleados:
            nombres.append(empleado.get_nombre())
        return nombres

    def asignar_empleado(self, empleado):
        if empleado not in self.__empleados:
            self.__empleados.append(empleado)
