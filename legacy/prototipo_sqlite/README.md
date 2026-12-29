# Protótipo Legado Arquivado (SQLite)

Os arquivos desta pasta (`app.py`, `templates/index.html`, `banco.db`, `ocorrencias.csv`, `export_data.py`, `exportar_dados.py`) correspondem ao protótipo inicial em SQLite e foram **arquivados no Horizonte P1 (`B-10`)**.

- **Não utilize este protótipo em homologação ou produção** (contém vulnerabilidade de XSS em `templates/index.html` e banco desconectado da plataforma principal).
- A aplicação ativa encontra-se em `backend/` + `frontend/`, com persistência unificada em PostgreSQL/PostGIS e exportação CSV/GeoJSON via `GET /api/corporativo/exportar` ou `flask --app wsgi:app export-data`.
