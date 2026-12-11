class Persona:
    def __init__(self, nombre, direccion, telefono, email):
        self.__nombre = nombre
        self.__direccion = direccion
        self.__telefono = telefono
        self.__email = email

    def mostrar_datos(self):
        return {
            "nombre": self.__nombre,
            "direccion": self.__direccion,
            "telefono": self.__telefono,
            "email": self.__email,
        }

    def get_nombre(self):
        return self.__nombre