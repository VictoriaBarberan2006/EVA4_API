class Rol:
    def __init__(self, id_rol, nombre):
        self.__id_rol = id_rol
        self.__nombre = nombre
        self.__permisos = []

    def conceder_permiso(self, permiso):
        if permiso not in self.__permisos:
            self.__permisos.append(permiso)

    def listar_permisos(self):
        return self.__permisos

    def mostrar_datos(self):
        return {
            "id_rol": self.__id_rol,
            "nombre": self.__nombre,
        }

    def get_id_rol(self):
        return self.__id_rol

    def get_nombre(self):
        return self.__nombre
