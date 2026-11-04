from flask import Blueprint, request, jsonify
from sqlalchemy import text
from werkzeug.security import generate_password_hash, check_password_hash
from app.models import db, Usuario, TokenAcesso
from datetime import datetime, timezone, timedelta
import random
import re

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/solicitar-token', methods=['POST'])
def solicitar_token():
    dados = request.get_json()
    email = dados.get('email')

    if not email:
        return jsonify({"erro": "E-mail é obrigatório"}), 400

    # Verifica se o usuário existe, se não, cria um cadastro básico
    usuario = Usuario.query.filter_by(email=email).first()
    if not usuario:
        usuario = Usuario(nome_completo="Novo Cidadão", email=email, cpf=None)
        db.session.add(usuario)
        db.session.commit()

    # Gera um código de 6 dígitos numéricos
    codigo_gerado = str(random.randint(100000, 999999))
    expiracao = datetime.now(timezone.utc) + timedelta(minutes=10) # Válido por 10 min

    # Salva o token no banco
    novo_token = TokenAcesso(email=email, codigo=codigo_gerado, data_expiracao=expiracao)
    db.session.add(novo_token)
    db.session.commit()

    # Aqui no futuro você conectará com o email_svc.py para disparar o código.
    # Por enquanto, vamos imprimir no terminal para facilitar o teste.
    print(f"\n🔐 [SIMULAÇÃO GOV.BR] Token para {email}: {codigo_gerado}\n")

    return jsonify({"mensagem": "Token enviado para o seu e-mail!"}), 200

@auth_bp.route('/validar-token', methods=['POST'])
def validar_token():
    dados = request.get_json()
    email = dados.get('email')
    codigo = dados.get('codigo')

    # Busca o token mais recente desse e-mail
    token_salvo = TokenAcesso.query.filter_by(email=email, codigo=codigo).order_by(TokenAcesso.id.desc()).first()

    if not token_salvo:
        return jsonify({"erro": "Código inválido."}), 401
    
    # Tornar os datetimes compatíveis (ambos *aware* de fuso horário)
    agora = datetime.now(timezone.utc)
    expiracao_token = token_salvo.data_expiracao
    
    if expiracao_token.tzinfo is None:
        expiracao_token = expiracao_token.replace(tzinfo=timezone.utc)

    if agora > expiracao_token:
        return jsonify({"erro": "O código expirou. Solicite um novo."}), 401

    usuario = Usuario.query.filter_by(email=email).first()

    # Se validou com sucesso, apagamos o token por segurança
    db.session.delete(token_salvo)
    db.session.commit()

    # Devolvemos os dados do usuário. Na próxima evolução, devolveremos um JWT real aqui.
    return jsonify({
        "mensagem": "Login realizado com sucesso!",
        "usuario": {
            "id": usuario.id,
            "nome": usuario.nome_completo,
            "email": usuario.email,
            "perfil": usuario.tipo_perfil
        }
    }), 200


@auth_bp.route('/login-corporativo', methods=['POST'])
def login_corporativo():
    dados = request.get_json(silent=True) or {}
    email = (dados.get('email') or '').strip()
    senha = dados.get('senha') or ''

    if not email or not senha:
        return jsonify({"erro": "E-mail e senha são obrigatórios."}), 400

    # Garante que a coluna senha_hash e o gestor padrão existam mesmo em hot-reload
    try:
        db.session.execute(text("ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS senha_hash VARCHAR(255)"))
        db.session.commit()
    except Exception:
        db.session.rollback()

    gestor_padrao = Usuario.query.filter_by(email='admin@salvador.ba.gov.br').first()
    if not gestor_padrao:
        gestor_padrao = Usuario(
            nome_completo='Gestor Municipal',
            email='admin@salvador.ba.gov.br',
            senha_hash=generate_password_hash('admin123'),
            tipo_perfil='corporativo'
        )
        db.session.add(gestor_padrao)
        db.session.commit()

    usuario = Usuario.query.filter_by(email=email).first()

    if not usuario or not usuario.senha_hash or not check_password_hash(usuario.senha_hash, senha):
        return jsonify({"erro": "Credenciais inválidas. Verifique seu e-mail e senha."}), 401

    if usuario.tipo_perfil != 'corporativo':
        return jsonify({"erro": "Acesso negado. Este usuário não possui perfil corporativo."}), 403

    return jsonify({
        "mensagem": "Login corporativo realizado com sucesso!",
        "usuario": {
            "id": usuario.id,
            "nome": usuario.nome_completo,
            "email": usuario.email,
            "perfil": usuario.tipo_perfil
        }
    }), 200


@auth_bp.route('/login-govbr', methods=['POST'])
def login_govbr():
    dados = request.get_json(silent=True) or {}
    cpf_bruto = dados.get('cpf') or ''
    senha = dados.get('senha') or ''
    nome_informado = (dados.get('nome') or '').strip()

    cpf_limpo = re.sub(r'\D', '', str(cpf_bruto))

    if len(cpf_limpo) != 11:
        return jsonify({"erro": "CPF inválido. Informe os 11 dígitos."}), 400

    if not senha:
        return jsonify({"erro": "Informe sua senha do gov.br."}), 400

    usuario = Usuario.query.filter_by(cpf=cpf_limpo).first()
    email_govbr = f"{cpf_limpo}@cidadao.gov.br"

    if not usuario:
        usuario = Usuario.query.filter_by(email=email_govbr).first()

    if not usuario:
        nome_final = nome_informado if nome_informado else f"Cidadão ({cpf_limpo[:3]}.{cpf_limpo[3:6]}-**)"
        usuario = Usuario(
            cpf=cpf_limpo,
            nome_completo=nome_final,
            email=email_govbr,
            senha_hash=generate_password_hash(senha),
            tipo_perfil='cidadao'
        )
        db.session.add(usuario)
        db.session.commit()

    return jsonify({
        "mensagem": "Autenticado via gov.br com sucesso!",
        "usuario": {
            "id": usuario.id,
            "nome": usuario.nome_completo,
            "cpf": usuario.cpf,
            "email": usuario.email,
            "perfil": usuario.tipo_perfil,
            "autenticado_via": "gov.br"
        }
    }), 200

