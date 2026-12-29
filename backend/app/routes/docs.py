from flask import Blueprint, Response, jsonify

docs_bp = Blueprint("docs", __name__)

OPENAPI_SPEC = {
    "openapi": "3.1.0",
    "info": {
        "title": "RepareAqui WebGIS API",
        "version": "1.3.0",
        "description": (
            "API REST do monólito modular RepareAqui para zeladoria urbana participativa, "
            "triagem assistida por IA, gestão municipal com RBAC e exportação SIG (CSV/GeoJSON)."
        ),
    },
    "components": {
        "securitySchemes": {
            "bearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
            }
        },
        "schemas": {
            "Erro": {
                "type": "object",
                "properties": {"erro": {"type": "string"}},
                "required": ["erro"],
            },
            "NovaOcorrencia": {
                "type": "object",
                "required": ["tipo", "descricao", "latitude", "longitude"],
                "properties": {
                    "tipo": {"type": "string", "maxLength": 100},
                    "descricao": {"type": "string", "maxLength": 1000},
                    "latitude": {"type": "number", "minimum": -90, "maximum": 90},
                    "longitude": {"type": "number", "minimum": -180, "maximum": 180},
                },
            },
            "AtualizarStatus": {
                "type": "object",
                "required": ["status"],
                "properties": {
                    "status": {"type": "string", "enum": ["Aberto", "Em Andamento", "Resolvido"]},
                    "observacao": {"type": "string", "maxLength": 500},
                },
            },
        },
    },
    "paths": {
        "/api/health/live": {
            "get": {"summary": "Liveness probe", "responses": {"200": {"description": "Aplicação viva"}}}
        },
        "/api/health/ready": {
            "get": {
                "summary": "Readiness probe (verifica banco)",
                "responses": {
                    "200": {"description": "Pronta para tráfego"},
                    "503": {"description": "Banco indisponível"},
                },
            }
        },
        "/api/auth/solicitar-token": {
            "post": {"summary": "Solicita código OTP por e-mail", "responses": {"200": {"description": "Código gerado"}}}
        },
        "/api/auth/validar-token": {
            "post": {"summary": "Valida OTP e emite JWT", "responses": {"200": {"description": "JWT emitido"}}}
        },
        "/api/auth/login-govbr": {
            "post": {
                "summary": "Simulação local gov.br (somente demonstração)",
                "responses": {"200": {"description": "JWT emitido"}, "401": {"description": "Credenciais inválidas"}},
            }
        },
        "/api/auth/login-corporativo": {
            "post": {
                "summary": "Autenticação de gestor municipal e emissão de JWT corporativo",
                "responses": {"200": {"description": "JWT corporativo emitido"}},
            }
        },
        "/api/auth/me": {
            "get": {
                "summary": "Retorna perfil autenticado atual",
                "security": [{"bearerAuth": []}],
                "responses": {"200": {"description": "Perfil sanitizado"}},
            }
        },
        "/api/cidadao/categorias": {
            "get": {"summary": "Lista categorias ativas de ocorrência", "responses": {"200": {"description": "Lista de categorias"}}}
        },
        "/api/cidadao/ocorrencias": {
            "get": {
                "summary": "Lista ocorrências públicas anonimizadas (sem PII)",
                "responses": {"200": {"description": "Lista anonimizada"}},
            }
        },
        "/api/cidadao/minhas-ocorrencias": {
            "get": {
                "summary": "Lista ocorrências georreferenciadas do cidadão autenticado",
                "security": [{"bearerAuth": []}],
                "responses": {"200": {"description": "Lista do titular"}},
            }
        },
        "/api/cidadao/registrar": {
            "post": {
                "summary": "Registra nova ocorrência georreferenciada com triagem IA",
                "security": [{"bearerAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {"$ref": "#/components/schemas/NovaOcorrencia"}}},
                },
                "responses": {"201": {"description": "Ocorrência criada"}},
            }
        },
        "/api/cidadao/meu-historico": {
            "get": {
                "summary": "Histórico de solicitações do cidadão autenticado",
                "security": [{"bearerAuth": []}],
                "responses": {"200": {"description": "Histórico do titular"}},
            }
        },
        "/api/corporativo/ocorrencias": {
            "get": {
                "summary": "Lista paginada/filtrada de ocorrências com KPIs agregados em SQL",
                "security": [{"bearerAuth": []}],
                "responses": {"200": {"description": "Lista paginada + meta + resumo"}},
            }
        },
        "/api/corporativo/ocorrencias/{id_ocorrencia}/status": {
            "put": {
                "summary": "Atualiza status e grava trilha em historico_status",
                "security": [{"bearerAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {"$ref": "#/components/schemas/AtualizarStatus"}}},
                },
                "responses": {"200": {"description": "Status atualizado"}},
            }
        },
        "/api/corporativo/ocorrencias/{id_ocorrencia}/historico": {
            "get": {
                "summary": "Consulta trilha de auditoria de transições de status",
                "security": [{"bearerAuth": []}],
                "responses": {"200": {"description": "Eventos de histórico"}},
            }
        },
        "/api/corporativo/exportar": {
            "get": {
                "summary": "Exporta ocorrências anonimizadas em CSV ou GeoJSON (RFC 7946)",
                "security": [{"bearerAuth": []}],
                "responses": {"200": {"description": "Arquivo CSV ou GeoJSON"}},
            }
        },
    },
}

SWAGGER_HTML = """<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <title>RepareAqui API Docs</title>
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css" />
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    window.onload = function() {
      SwaggerUIBundle({ url: '/api/openapi.json', dom_id: '#swagger-ui' });
    };
  </script>
</body>
</html>
"""


@docs_bp.route("/openapi.json", methods=["GET"])
def openapi_spec():
    return jsonify(OPENAPI_SPEC), 200


@docs_bp.route("/docs", methods=["GET"])
def swagger_ui():
    return Response(SWAGGER_HTML, mimetype="text/html")
