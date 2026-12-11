import seguridad


class Usuario:
    def __init__(
        self,
        id_usuario,
        nombre_usuario,
        email_usuario,
        contrasena,
        empleado=None,
        activo=True,
    ):
        self.__id_usuario = id_usuario
        self.__nombre_usuario = nombre_usuario
        self.__email_usuario = email_usuario
        self.__contrasena = contrasena
        self.__intentos_fallidos = 0
        self.__activo = activo
        self.__empleado = empleado
        self.__roles = []

    def autenticar(self, contrasena):
        # self.__contrasena guarda el hash PBKDF2 (seguridad.crear_hash), nunca el texto plano
        if seguridad.verificar_password(contrasena, self.__contrasena):
            self.__intentos_fallidos = 0
            return True
        self.__intentos_fallidos += 1
        return False

    def cambiar_contrasena(self, nueva_contrasena):
        self.__contrasena = seguridad.crear_hash(seguridad.validar_password(nueva_contrasena))

    def agregar_rol(self, rol):
        if rol not in self.__roles:
            self.__roles.append(rol)

    def tiene_permiso(self, permiso):
        for rol in self.__roles:
            if permiso in rol.listar_permisos():
                return True
        return False

    def get_nombre_usuario(self):
        return self.__nombre_usuario

    def get_id_usuario(self):
        return self.__id_usuario

    def get_email_usuario(self):
        return self.__email_usuario

    def get_contrasena(self):
        return self.__contrasena

    def esta_activo(self):
        return self.__activo

    def listar_roles(self):
        return self.__roles

    def get_empleado(self):
        return self.__empleado
