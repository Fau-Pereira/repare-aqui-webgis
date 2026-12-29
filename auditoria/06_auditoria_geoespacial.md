# 06 — Auditoria Geoespacial (GIS & Geospatial Data Engineering)

**Responsável:** Agente 4 — GIS Engineer / Geospatial Data Engineer  
**Escopo:** Uso efetivo do PostGIS, SRID, geometrias, índices espaciais, consultas e validações espaciais, exportação GeoJSON, consistência frontend–backend e prontidão para inteligência territorial.

---

## 1. Veredicto Geoespacial

**O RepareAqui hoje exibe pontos em um mapa web, mas NÃO realiza Engenharia de Dados Geoespaciais.**

Embora o [README.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/README.md#L56) cite *"PostgreSQL + PostGIS"* e *"Geoprocessamento"* e o [docker-compose.yml](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/docker-compose.yml#L5) instancie a imagem `postgis/postgis:15-3.3`, **nenhum recurso espacial do PostGIS é efetivamente utilizado no código**: não há `GeoAlchemy2`, não há colunas `Geometry`/`Geography`, não há SRID declarado no banco, não há índice espacial (`GiST`), não há validação de limite municipal, não há agregação territorial e [backend/app/services/geo_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/geo_svc.py) está completamente vazio (0 bytes).

---

## 2. Achados Detalhados

### GIS-01 — PostGIS subutilizado: ausência de colunas espaciais, SRID e `GeoAlchemy2`
- **Evidência:** [backend/app/models.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/models.py#L28-L29) armazena coordenadas apenas como `latitude = db.Column(db.Float, nullable=False)` e `longitude = db.Column(db.Float, nullable=False)`; [backend/app/services/geo_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/geo_svc.py) possui 0 bytes; não há `CREATE EXTENSION IF NOT EXISTS postgis` nas rotinas de bootstrap.
- **Problema:** O banco trata coordenadas como números soltos sem semântica espacial, impedindo operadores nativos (`ST_DWithin`, `ST_Contains`, `ST_Intersects`, `ST_ClusterDBSCAN`, `ST_AsGeoJSON`) e garantias de SRID (ex.: `EPSG:4326` WGS84 para armazenamento/interoperabilidade web e `EPSG:31984` SIRGAS 2000 / UTM Zone 24S para cálculos métricos precisos em Salvador-BA).
- **Impacto:** Impossibilidade de executar análises espaciais performáticas no banco, detectar duplicidades por proximidade ou cruzar ocorrências com polígonos territoriais.
- **Severidade:** **Alta**
- **Recomendação:** Adicionar `GeoAlchemy2`, ativar extensão PostGIS via migração Alembic, criar coluna `geom = db.Column(Geometry(geometry_type='POINT', srid=4326), nullable=False)` (mantendo `latitude`/`longitude` derivados ou sincronizados via trigger/propriedade para compatibilidade da API) e utilizar `geography` ou projeção `EPSG:31984` (SIRGAS 2000 / UTM 24S — oficial no Brasil pelo IBGE) para cálculos de distância e área em metros.
- **Esforço estimado:** Médio (2 dias).
- **Dependências:** Migrações Alembic (DAT-03).

### GIS-02 — Ausência total de índices espaciais e consultas filtradas por viewport (`BBOX`)
- **Evidência:** [backend/app/models.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/models.py#L20-L35) não declara nenhum índice; [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L82) e [corporativo.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/corporativo.py#L9) fazem `SELECT` irrestrito de todas as linhas.
- **Problema:** Sem índice espacial `GiST` (`CREATE INDEX idx_ocorrencias_geom ON ocorrencias USING GIST (geom)`) e sem parâmetro `bbox=minLon,minLat,maxLon,maxLat` ou clusterização server-side, qualquer consulta geográfica exige *full table scan* e envia todos os pontos ao cliente.
- **Impacto:** Baixo desempenho no banco e travamento de renderização no Leaflet quando a base atingir milhares de marcadores.
- **Severidade:** **Média**
- **Recomendação:** Criar índice `GiST` na coluna `geom`, suportar filtro por `bbox` (`ST_MakeEnvelope`) e raio (`ST_DWithin`) na API, e aplicar clusterização no cliente (`leaflet.markercluster`) ou agregação por grade/hexágonos (H3/PostGIS `ST_HexagonGrid`) no backend.
- **Esforço estimado:** Médio (2 dias).
- **Dependências:** GIS-01.

### GIS-03 — Ausência de validação de coordenadas, geometria e perímetro territorial de Salvador
- **Evidência:** [backend/app/routes/cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L16-L20) não valida se `latitude`/`longitude` são `float`, se são finitos (`NaN`/`Inf`), se respeitam `[-90, 90]` / `[-180, 180]`, nem se estão dentro do município de Salvador-BA (aprox. lat `[-13.03, -12.73]`, lng `[-38.70, -38.30]`, incluindo ilhas de Maré/Frades/Bom Jesus dos Passos).
- **Problema:** Um cidadão pode clicar no oceano, em outro país ou enviar strings malformadas e registrar uma ocorrência "da Prefeitura de Salvador". (A validação básica `[-90, 90]` / `[-180, 180]` existe apenas no protótipo legado [app.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/app.py#L60)). Além disso, `if not all([tipo, descricao, latitude, longitude])` rejeitaria erroneamente a coordenada `0.0`.
- **Impacto:** Poluição espacial dos mapas, distorção de heatmaps e risco de erro 500 por tipo inválido.
- **Severidade:** **Alta**
- **Recomendação:** Validar tipo numérico finito + limites WGS84 no schema da API e verificar pertencimento ao polígono oficial do município de Salvador (`ST_Contains` sobre malha oficial IBGE/CONDER/SEDUR carregada no PostGIS), retornando HTTP `422` informativo quando o ponto estiver fora da área de cobertura.
- **Esforço estimado:** Baixo (1–2 dias).
- **Dependências:** GIS-01 e carga do polígono municipal oficial.

### GIS-04 — Sistema despreparado para análises por unidade territorial (Bairros / Prefeituras-Bairro / Distritos)
- **Evidência:** [backend/app/models.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/models.py#L20-L35) não possui tabela de territórios nem colunas `bairro_id`, `prefeitura_bairro_id` ou `codigo_setor_ibge`; `endereco_aproximado` nunca é populado.
- **Problema:** Apesar de o produto se chamar *"Ouvindo Nosso Bairro • Salvador"* e citar *"Prefeitura-Bairro"* em [Login.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Login.jsx#L325), o sistema **não sabe em qual bairro ou Prefeitura-Bairro nenhuma ocorrência está localizada**.
- **Impacto:** Inviabiliza gestão descentralizada por Prefeitura-Bairro (10 regionais de Salvador), rankings de bairros, rateio de equipes de campo e cruzamentos socioeconômicos com o Censo IBGE.
- **Severidade:** **Alta**
- **Recomendação:** Ingerir as camadas vetoriais oficiais de Salvador (163 bairros + 10 Prefeituras-Bairro via Portal GeoSalvador/CONDER/IBGE) em tabela `unidades_territoriais (id, tipo, nome, codigo_ibge, geom MultiPolygon SRID 4326)` com índice `GiST` e preencher automaticamente `bairro_id` / `prefeitura_bairro_id` via `ST_Intersects` no registro da ocorrência.
- **Esforço estimado:** Médio (2–3 dias).
- **Dependências:** GIS-01.

### GIS-05 — Heatmap puramente visual e estatisticamente distorcido (sem normalização, ponderação ou suporte territorial)
- **Evidência:** [frontend/src/pages/Dashboard.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx#L10-L32).
- **Problema:** `HeatmapLayer` atribui peso fixo `1` para toda ocorrência (`[occ.latitude, occ.longitude, 1]`), independentemente de urgência (`Alta` vs `Baixa`), status (`Resolvido` misturado com `Aberto` quando filtro = `Todos`), duplicidade espacial ou densidade populacional do bairro. Além disso, `radius: 25` em pixels altera a interpretação visual conforme o nível de zoom do mapa (não representa área física constante).
- **Impacto:** Pode induzir decisões equivocadas de alocação de recursos públicos (áreas mais populosas ou com múltiplos relatos do mesmo buraco parecem mais críticas do que áreas vulneráveis subnotificadas).
- **Severidade:** **Média**
- **Recomendação:** Evoluir para duas camadas analíticas complementares: (1) mapa coroplético por bairro/hexágono H3 normalizado (ex.: ocorrências abertas por 10 mil habitantes ou por km² de via) calculado no PostGIS; (2) heatmap ponderado por severidade/urgência e filtrável por janela temporal e status ativo.
- **Esforço estimado:** Médio (3 dias).
- **Dependências:** GIS-01, GIS-04 e dados populacionais IBGE.

### GIS-06 — Exportação GeoJSON desconectada do banco principal e com metadados incompletos
- **Evidência:** [exportar_dados.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/exportar_dados.py#L42-L63).
- **Problema:** O único exportador GeoJSON lê `banco.db` (SQLite) e exporta apenas `id`, `tipo`, `descricao` — omitindo `protocolo`, `status`, `urgencia`, `secretaria_sugerida`, `data_criacao` e `bairro`. Ainda que a ordem `[longitude, latitude]` esteja correta conforme RFC 7946 (WGS84), o arquivo não reflete os dados reais do PostgreSQL nem existe endpoint `GET /api/corporativo/exportar?formato=geojson`.
- **Impacto:** Analistas GIS/QGIS não conseguem consumir a base real da plataforma sem acesso direto ao banco.
- **Severidade:** **Média**
- **Recomendação:** Criar serviço em `geo_svc.py` usando `ST_AsGeoJSON` / `json_build_object` diretamente no PostgreSQL/PostGIS para gerar FeatureCollection RFC 7946 completa (excluindo PII) via API autenticada e CLI.
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** GIS-01 e autenticação corporativa.

### GIS-07 — Inconsistência menor de coordenadas iniciais e ordem de coordenadas entre módulos
- **Evidência:** [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L198) e [Dashboard.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx#L109) centralizam em `[-12.9777, -38.5016]`; [templates/index.html](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/templates/index.html#L60) centraliza em `[-12.9714, -38.5014]`. Leaflet recebe `[lat, lng]`, enquanto GeoJSON/PostGIS usam `[lng, lat]` (X, Y).
- **Problema:** Sem uma camada central de serialização espacial, a conversão manual entre `[lat, lng]` e `[lng, lat]` é propensa a inversão silenciosa ao evoluir o backend para PostGIS.
- **Impacto:** Risco futuro de pontos plotados em coordenadas invertidas.
- **Severidade:** **Baixa**
- **Recomendação:** Centralizar configuração cartográfica (centro, zoom, bounds) e padronizar contratos GeoJSON (RFC 7946: `[lon, lat]`) ou DTO explícito `{latitude, longitude, geojson}` com testes automatizados de regressão espacial.
- **Esforço estimado:** Baixo (0,5 dia).
- **Dependências:** GIS-01.

### GIS-08 — Dependência direta de tiles públicos do OpenStreetMap e geocodificação por IP imprecisa
- **Evidência:** [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L108) (`ipapi.co/json/`, definindo `precisao: 500` arbitrariamente) e [L564](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L564) (`tile.openstreetmap.org`).
- **Problema:** Geolocalização por IP frequentemente retorna o centro da cidade ou o POP do provedor de internet (erro de 5–50 km, não 500 m); informar `precisao: 500` induz falsa confiança. Além disso, o servidor comunitário `tile.openstreetmap.org` proíbe uso comercial/governamental intensivo sem provedor dedicado ou servidor próprio de tiles.
- **Impacto:** Registros com coordenadas imprecisas e risco de bloqueio de tiles em produção.
- **Severidade:** **Baixa**
- **Recomendação:** Sinalizar claramente quando a localização for estimada por IP (sem desenhar círculo enganoso de 500m) ou oferecer busca de endereço (geocodificação direta via Nominatim próprio/ViaCEP/Pelias) e parametrizar URL de basemap via variável de ambiente (`VITE_TILE_URL`).
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** Nenhuma.

---

## 3. Caminho de Evolução para Inteligência Territorial (Smart Cities)

Uma vez habilitado o PostGIS real (GIS-01 a GIS-04), o RepareAqui destrava capacidades genuínas de **Geospatial Data Engineering**:
1. **Detecção de Hotspots Estatísticos:** `ST_ClusterDBSCAN` (agrupamento por densidade espacial em metros usando `EPSG:31984`) e estatística espacial Getis-Ord Gi* (via PySAL/esda em batch analítico) para distinguir clusters reais de ruído aleatório.
2. **Grade Hexagonal (H3 / `ST_HexagonGrid`):** agregação espacial uniforme e independente do tamanho irregular dos bairros, ideal para comparação temporal de hotspots.
3. **Análise Espaço-Temporal e Sazonalidade:** detecção de recorrência no mesmo raio (ex.: buracos recorrentes após chuvas fortes cruzando com dados pluviométricos do INMET/CEMADEN).
4. **Equidade Territorial (Cruzamento Socioeconômico):** junção espacial com setores censitários do IBGE (renda média, densidade populacional, saneamento) para medir disparidade no tempo de resolução entre bairros nobres e periféricos — um indicador de altíssimo valor GovTech e de portfólio.
