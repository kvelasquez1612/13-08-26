class usuariocrear(BaseModel):
    email: Emailstr
    password:str

class  Token (ModuloCrear):
    acces_token: str
    token_type_: str

class compraentrada(BaseModel):
    nombre_producto: str
    precio_unitario: float
    cantidad: str

class comprarespuesta(BaseModel):
    mensaje: str
    producto: str
    cantidad: int
    monto_original:float
    descuento_aplicado: str
    monto_final:float
    nuevo_saldo:float




