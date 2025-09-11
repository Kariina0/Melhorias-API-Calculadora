# app/routers/usuarios.py
from fastapi import APIRouter, Depends, HTTPException
from ..models import UsuarioLogin, UsuarioCadastro
from ..auth import get_usuario, gerar_hash, autenticar_usuario, criar_token, get_usuario_atual
from ..database import usuarios
from ..config import ACCESS_TOKEN_EXPIRE_MINUTES
from datetime import timedelta
from ..viacep import buscar_cep
from bson import ObjectId
from fastapi import Body
from fastapi import Depends


router = APIRouter(prefix="/usuarios", tags=["Usuários"])

@router.get("/test")
def test():
    return {"mensagem": "OK, tudo certo!"}

@router.get("/")
def listar_usuarios():
    lista = []
    for usuario in usuarios.find():
        usuario = dict(usuario)
        usuario.pop("password", None)  
        usuario["_id"] = str(usuario["_id"]) 
        lista.append(usuario)
    return lista

@router.put("/{user_id}")
def atualizar_usuario(user_id: str, dados: dict = Body(...)):
    usuario = usuarios.find_one({"_id": ObjectId(user_id)})
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")

    if "username" in dados:
        dados.pop("username") 

    usuarios.update_one({"_id": ObjectId(user_id)}, {"$set": dados})
    return {"mensagem": "Usuário atualizado com sucesso!"}


@router.delete("/{user_id}")
def deletar_usuario(user_id: str, usuario_atual=Depends(get_usuario_atual)):
    usuario = usuarios.find_one({"_id": ObjectId(user_id)})
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    if usuario["username"] == usuario_atual["username"]:
        raise HTTPException(status_code=403, detail="Você não pode deletar a si mesmo.")

    usuarios.delete_one({"_id": ObjectId(user_id)})
    return {"mensagem": "Usuário deletado com sucesso!"}


@router.post("/registro")
def registrar(usuariox: UsuarioCadastro):
#def registrar(usuariox: UsuarioCadastro, usuario=Depends(get_usuario_atual)):
    userData = get_usuario(usuariox.username)
    if userData:
        raise HTTPException(status_code=400, detail='Usuário já existe')
    hash_senha = gerar_hash(usuariox.password)

    dadosCep = buscar_cep(usuariox.cep)
    # chamar o viacep
    # adicionar no insert_one os demais dados
    usuarios.insert_one({
        "username":usuariox.username, 
        "password": hash_senha,
        "cep": usuariox.cep,
        "numero": usuariox.numero,
        "complemento": usuariox.complemento,
        "logradouro": dadosCep["logradouro"],
        "bairro": dadosCep["bairro"],
        "localidade": dadosCep["localidade"],
        "uf": dadosCep["uf"],
        })

    return {"mensagem": "Usuário registrado com sucesso!"} 

@router.post("/login")
def logar(usuario: UsuarioLogin):
    autenticado = autenticar_usuario(usuario.username, usuario.password)

    if not autenticado:
        raise HTTPException(status_code=400, detail='Usuário ou Senha Inválidos')

    access_token = criar_token(
        data={"sub":autenticado["username"]},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    return {"token": access_token, "expires": timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)} 