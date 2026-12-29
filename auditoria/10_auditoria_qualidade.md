# 10 — Auditoria de Qualidade de Software (QA)

**Responsável:** Agente 8 — QA Engineer  
**Escopo:** Testes unitários, integração, API, UI/E2E, regressão, segurança, desempenho, cobertura efetiva, tratamento de falhas e mapeamento dos 9 fluxos críticos do produto.

---

## 1. Diagnóstico Objetivo de Testes e Cobertura

| Dimensão de Teste | Arquivos Encontrados | Ferramenta Configurada | Cobertura Calculada |
| :--- | :---: | :---: | :---: |
| Testes Unitários (Backend) | **0** | Nenhuma (`pytest` ausente) | **Não calculável** (0 testes automatizados) |
| Testes de Integração / Banco (PostGIS) | **0** | Nenhuma | **Não calculável** |
| Testes de API / Contrato | **0** | Nenhuma | **Não calculável** |
| Testes de UI / Componentes (Frontend) | **0** | Nenhuma (`vitest`/`jest` ausentes) | **Não calculável** |
| Testes E2E Automatizados | **0** | Nenhuma (`playwright`/`cypress` ausentes) | **Não calculável** |
| Testes de Segurança / Regressão | **0** | Nenhuma | **Não calculável** |
| Testes de Desempenho / Carga | **0** | Nenhuma | **Não calculável** |
| Lint Estático | Configurado no frontend ([eslint.config.js](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/eslint.config.js)) | ESLint 9 (sem execução em CI; backend sem linter) | Não executado (sem `node_modules`) |

O único artefato de validação existente no repositório é um **roteiro manual de 4 passos** em [README.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/README.md#L129-L145), que cobre apenas o *caminho feliz* e não verifica erros, autorização, bordas geográficas ou falhas de integração.

---

## 2. Achados Detalhados

### QA-01 — Ausência completa de suíte de testes automatizados (backend e frontend)
- **Evidência:** Inspeção integral da árvore de diretórios do repositório: **0 arquivos** contendo `test` ou `spec`; [frontend/package.json](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/package.json#L6-L11) não define script `test`; [backend/requirements.txt](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/requirements.txt) não declara framework de testes.
- **Problema:** Qualquer refatoração (como corrigir autenticação, adicionar PostGIS ou atualizar o modelo Gemini) ocorre sem rede de segurança automatizada contra regressões.
- **Impacto:** Alto risco de quebra silenciosa de fluxos essenciais e impossibilidade de validar critérios de aceite em CI/CD.
- **Severidade:** **Alta**
- **Recomendação:** Estruturar pirâmide de testes enxuta e pragmática: `pytest` + `pytest-cov` + `Flask test_client` (com banco PostgreSQL/PostGIS de teste via Docker/Testcontainers) no backend; `Vitest` + `React Testing Library` nos fluxos críticos do frontend; 1 suíte smoke E2E com `Playwright` em P2.
- **Esforço estimado:** Médio (3–4 dias para base + cobertura dos 9 fluxos críticos).
- **Dependências:** DEV-01 (`requirements.txt` limpo) e configuração de `TestingConfig` no backend.

### QA-02 — Cenários de falha e payloads malformados causam HTTP 500 não tratado
- **Evidência:** [auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L13-L14), [L43-L45](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L43-L45), [cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L12-L19), [corporativo.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/corporativo.py#L30-L37).
- **Problema:**
  - `request.get_json()` sem `silent=True` ou fallback `{}` lança `AttributeError` quando o corpo está vazio ou com `Content-Type` incorreto.
  - `Ocorrencia.query.get(id_ocorrencia)` em `corporativo.py` falha com erro de tipo PostgreSQL (`DataError`) se `id_ocorrencia` não for inteiro (a rota usa `<id_ocorrencia>` sem conversor `<int:id_ocorrencia>`).
  - Em `validar-token`, se `TokenAcesso` existir para um e-mail cujo usuário tenha sido removido, `usuario.id` lança `AttributeError`.
  - Se a IA retornar JSON válido mas não-objeto (ex.: lista `[]`), `resultado_ia.get(...)` lança `AttributeError` e gera HTTP 500.
- **Impacto:** Instabilidade funcional e respostas de erro inconsistentes.
- **Severidade:** **Alta**
- **Recomendação:** Adicionar testes negativos sistemáticos (payload vazio, tipos inválidos, limites extremos, IDs inexistentes, falha simulada da IA/SMTP) após implementar validação por schema (ARQ-03).
- **Esforço estimado:** Baixo (1–2 dias).
- **Dependências:** ARQ-03, QA-01.

### QA-03 — Bug funcional de filtro/visibilidade e inconsistência de estado no frontend
- **Evidência:** [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L78-L88) e [L202-L204](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L202-L204).
- **Problema:**
  - `Mapa.jsx` permite abrir `/mapa` sem estar logado e clicar em `+ Reportar Problema` enviando `usuario_id: undefined`, que no backend cai no fallback `Usuario.query.first()` — associando o registro ao primeiro usuário do banco (ex.: o admin!), de modo que o cidadão não vê o próprio registro nem no mapa nem no contador.
  - Em `Dashboard.jsx` ([L73-L81](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx#L73-L81)), não há estado de *loading* por linha ao mudar o `<select>` de status, permitindo cliques concorrentes em sequência rápida.
  - Em `Mapa.jsx` ([L63-L66](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L63-L66)) e `Dashboard.jsx` ([L42-L45](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx#L42-L45)), `setTimeout` do toast não é limpo no unmount nem cancela timers anteriores (race condition visual).
- **Impacto:** Comportamento confuso para o usuário final e risco de dados atribuídos ao usuário errado.
- **Severidade:** **Média**
- **Recomendação:** Bloquear abertura de chamado sem autenticação válida, controlar estado de submissão por item no painel e cobrir ambos os comportamentos com testes de componente.
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** SEC-01 e QA-01.

### QA-04 — Ausência de testes de segurança automatizados (RBAC, IDOR e Prompt Injection)
- **Evidência:** Nenhum teste verifica que cidadão não acessa `/api/corporativo/*`, que um cidadão não lê histórico de outro ou que senhas incorretas são rejeitadas em `/login-govbr`.
- **Problema:** Falhas críticas de segurança (SEC-01, SEC-02, SEC-03) poderiam ter sido bloqueadas trivialmente por 5–10 testes de API negativos.
- **Impacto:** Regressões de segurança passam despercebidas.
- **Severidade:** **Alta**
- **Recomendação:** Incluir pasta `tests/security/` na suíte `pytest` obrigatória no CI, testando acesso anônimo (`401`), acesso com perfil insuficiente (`403`), tentativa de IDOR (`403`/`404`), senha errada em todos os fluxos de login e payloads de prompt injection na triagem IA.
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** SEC-01, SEC-02, SEC-03, QA-01.

### QA-05 — Ausência de testes de desempenho e volume espacial
- **Evidência:** Sem testes de carga ou benchmark de consulta/renderização com volume realista (ex.: 10.000 ocorrências).
- **Problema:** `Ocorrencia.query.all()` e renderização de marcadores sem paginação/BBOX/clustering nunca foram submetidos a teste de volume.
- **Impacto:** Risco de lentidão severa ou travamento no primeiro uso real em escala de bairro/cidade.
- **Severidade:** **Média**
- **Recomendação:** Em P2, executar benchmark automatizado (ex.: `locust` ou script `pytest-benchmark` com massa sintética de 10k–50k pontos em PostGIS) validando `p95 < 300ms` para consultas paginadas/BBOX.
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** GIS-01, GIS-02, ARQ-04.

---

## 3. Matriz de Cobertura Alvo dos 9 Fluxos Críticos

| # | Fluxo Crítico | Situação Atual | Casos de Teste Obrigatórios (P1) |
| :-: | :--- | :---: | :--- |
| 1 | **Cadastro e autenticação** (OTP, gov.br/OIDC, corporativo) | Sem testes | Login válido/inválido, senha errada em CPF existente, OTP expirado/inválido/rate-limit, emissão e validação de JWT, acesso negado por perfil (`401`/`403`). |
| 2 | **Registro de ocorrência** | Sem testes | Payload válido (`201` + protocolo único), campos obrigatórios ausentes (`400`/`422`), usuário não autenticado (`401`), prevenção de duplo envio, rollback em falha de banco. |
| 3 | **Validação de localização** | Sem testes | Coordenadas válidas dentro de Salvador, coordenadas fora de `[-90,90]`/`[-180,180]`, ponto fora do polígono de Salvador (`422`), coordenada `0.0`, strings/`NaN`. |
| 4 | **Classificação por IA** | Sem testes | Mock de sucesso estruturado, JSON inválido/malformado, timeout/erro 500 da API Gemini acionando fallback determinístico, tentativa de prompt injection, auditoria gravada. |
| 5 | **Armazenamento e integridade** | Sem testes | Persistência de geometria PostGIS SRID 4326, preenchimento de `bairro_id`, inserção inicial em `historico_status`, unicidade de protocolo. |
| 6 | **Consulta e filtragem** | Sem testes | Paginação, filtro por status/tipo/bairro/busca, filtro geográfico `bbox`, isolamento de histórico do cidadão (anti-IDOR). |
| 7 | **Atualização de status** | Sem testes | Transição válida (`Aberto` → `Em Andamento` → `Resolvido`) gravando `HistoricoStatus` e `resolvido_em`; status inválido (`422`); ID inexistente (`404`); bloqueio para não-corporativo (`403`). |
| 8 | **Visualização administrativa** | Sem testes | Redirecionamento sem sessão válida, renderização de KPIs, busca/filtro, atualização otimista/segura de status, tratamento de erro da API. |
| 9 | **Exportação de dados** | Sem testes | Exportação CSV e GeoJSON RFC 7946 a partir do PostgreSQL/PostGIS, verificação de ordem `[lon, lat]`, ausência absoluta de PII (CPF/e-mail) no arquivo exportado. |
