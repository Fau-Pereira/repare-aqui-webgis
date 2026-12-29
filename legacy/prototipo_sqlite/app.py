import os
import sqlite3
from contextlib import closing
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
DB_PATH = 'banco.db'

def obter_conexao():
    conexao = sqlite3.connect(DB_PATH, timeout=10)
    # Configura o banco para retornar os dados como "dicionários" (facilita para transformar em JSON)
    conexao.row_factory = sqlite3.Row
    return conexao

def inicializar_banco():
    try:
        with closing(obter_conexao()) as conexao:
            with conexao:
                conexao.execute('''
                    CREATE TABLE IF NOT EXISTS ocorrencias (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tipo TEXT NOT NULL,
                        descricao TEXT,
                        latitude REAL NOT NULL,
                        longitude REAL NOT NULL
                    )
                ''')
    except sqlite3.Error as e:
        app.logger.error(f"Erro ao inicializar o banco de dados: {e}")
        raise

inicializar_banco()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/registrar', methods=['POST'])
def registrar_ocorrencia():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return jsonify({"erro": "Payload JSON inválido ou ausente."}), 400

    tipo = str(dados.get('tipo') or '').strip()
    descricao = str(dados.get('descricao') or '').strip()
    latitude = dados.get('latitude')
    longitude = dados.get('longitude')

    if not tipo or len(tipo) > 100:
        return jsonify({"erro": "O campo 'tipo' é obrigatório e deve ter no máximo 100 caracteres."}), 400
    if len(descricao) > 500:
        return jsonify({"erro": "O campo 'descricao' deve ter no máximo 500 caracteres."}), 400

    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError):
        return jsonify({"erro": "Latitude e longitude devem ser números válidos."}), 400

    if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
        return jsonify({"erro": "Coordenadas geográficas fora do intervalo válido."}), 400

    try:
        with closing(obter_conexao()) as conexao:
            with conexao:
                conexao.execute('''
                    INSERT INTO ocorrencias (tipo, descricao, latitude, longitude)
                    VALUES (?, ?, ?, ?)
                ''', (tipo, descricao, latitude, longitude))
        return jsonify({"mensagem": "Ocorrência salva com sucesso no Banco de Dados!"}), 201

    except sqlite3.Error as e:
        app.logger.error(f"Erro no banco ao registrar ocorrência: {e}")
        return jsonify({"erro": "Erro interno ao salvar a ocorrência."}), 500

# Quando o mapa carregar, ele vai acessar esta rota para pedir os dados salvos
@app.route('/ocorrencias', methods=['GET'])
def listar_ocorrencias():
    try:
        with closing(obter_conexao()) as conexao:
            cursor = conexao.cursor()

            # O comando SQL 'SELECT *' pega TUDO que está na tabela
            cursor.execute('SELECT * FROM ocorrencias')
            linhas = cursor.fetchall()

            # Transforma as linhas do banco de dados em uma lista que o JavaScript consegue ler
            lista_ocorrencias = [dict(linha) for linha in linhas]

        # Envia a lista completa de volta para o mapa
        return jsonify(lista_ocorrencias), 200

    except sqlite3.Error as e:
        app.logger.error(f"Erro no banco ao listar ocorrências: {e}")
        return jsonify({"erro": "Erro interno ao buscar ocorrências."}), 500

if __name__ == '__main__':
    modo_debug = os.getenv('FLASK_DEBUG', '0') == '1'
    app.run(debug=modo_debug, port=5000)
