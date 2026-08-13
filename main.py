from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from models import Base, Usuario
from schemas import UsuarioCrear, Token, CompraEntrada, CompraRespuesta
from auth import (
    hash_password,
    verify_password,
    create_access_token,
    obtener_email_del_token,
    oauth2_scheme
)


DATABASE_URL = "sqlite:///./app.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


Base.metadata.create_all(bind=engine)

app = FastAPI(title="API de Compras con Descuento y JWT")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/registro", response_model=dict)
def registrar_usuario(usuario: UsuarioCrear, db: Session = Depends(get_db)):
    usuario_existente = db.query(Usuario).filter(Usuario.email == usuario.email).first()
    if usuario_existente:
        raise HTTPException(status_code=400, detail="El email ya está registrado")
    
    nuevo_usuario = Usuario(
        email=usuario.email,
        hashed_password=hash_password(usuario.password)
    )
    db.add(nuevo_usuario)
    db.commit()
    return {"mensaje": "Usuario creado exitosamente", "saldo_inicial": nuevo_usuario.saldo_cuenta}

@app.post("/login", response_model=Token)
def login(usuario: UsuarioCrear, db: Session = Depends(get_db)):
    user = db.query(Usuario).filter(Usuario.email == usuario.email).first()
    if not user or not verify_password(usuario.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas"
        )
    token = create_access_token(data={"sub": user.email})
    return {"access_token": token, "token_type": "bearer"}


@app.post("/compras/procesar", response_model=CompraRespuesta)
def procesar_compra(
    compra: CompraEntrada,
    email_usuario: str = Depends(obtener_email_del_token),
    db: Session = Depends(get_db)
):
    
    usuario = db.query(Usuario).filter(Usuario.email == email_usuario).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    
    monto_total = compra.precio_unitario * compra.cantidad
    porcentaje_descuento = 0.0

    if compra.cantidad >= 5:
        porcentaje_descuento = 0.12  
    elif compra.cantidad in (3, 4):
        porcentaje_descuento = 0.05  

    monto_descuento = monto_total * porcentaje_descuento
    monto_total_con_descuento = monto_total - monto_descuento

    
    if usuario.saldo_cuenta < monto_total_con_descuento:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Saldo insuficiente. Requiere ${monto_total_con_descuento:,.2f} y su saldo actual es ${usuario.saldo_cuenta:,.2f}"
        )


    usuario.saldo_cuenta -= monto_total_con_descuento
    db.commit()
    db.refresh(usuario)

    
    texto_descuento = f"{int(porcentaje_descuento * 100)}%" if porcentaje_descuento > 0 else "Sin descuento"
    
    return CompraRespuesta(
        mensaje="Compra procesada con éxito",
        producto=compra.nombre_producto,
        cantidad=compra.cantidad,
        monto_original=monto_total,
        descuento_aplicado=texto_descuento,
        monto_final=monto_total_con_descuento,
        nuevo_saldo=usuario.saldo_cuenta
    )