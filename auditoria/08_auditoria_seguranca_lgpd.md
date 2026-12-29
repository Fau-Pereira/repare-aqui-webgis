# 08 — Auditoria de Segurança da Informação e LGPD

**Responsável:** Agente 6 — Security Engineer / LGPD  
**Escopo:** Autenticação, autorização, RBAC, sessões, gestão de segredos, CORS, injeções (SQLi/XSS/CSRF), proteção de dados pessoais (CPF, localização, histórico), avaliação honesta da simulação gov.br e conformidade LGPD (Lei nº 13.709/2018).

> [!CAUTION]
> **Alerta de Governança:** Em conformidade com as regras da auditoria, nenhuma senha, credencial ou valor secreto encontrado no código-fonte ou documentação é reproduzido literalmente neste documento. Apenas a localização exata e a natureza técnica do risco são reportadas.

---

## 1. Avaliação Obrigatória da Autenticação gov.br

**Veredicto inequívoco:** O fluxo `/portal-govbr` ([PortalGovBr.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/PortalGovBr.jsx) + `POST /api/auth/login-govbr` em [auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L127-L170)) **NÃO é uma integração oficial com o Login Único gov.br**. Trata-se de uma **simulação local** que replica a identidade visual do gov.br e coleta diretamente CPF e senha do cidadão em um formulário próprio da aplicação.

**Risco crítico de segurança e confiança pública:** Uma integração oficial gov.br utiliza **OAuth 2.0 / OpenID Connect (OIDC)** com redirecionamento para `sso.acesso.gov.br` (ou `sso.staging.acesso.gov.br`), onde a aplicação cliente **jamais tem acesso à senha gov.br do cidadão**. Coletar a senha do gov.br em formulário próprio em ambiente exposto à internet configuraria comportamento análogo a *phishing* de credenciais governamentais, sendo estritamente proibido em ambiente público. Em protótipo/portfólio, deve exibir um banner inequívoco de **"AMBIENTE DE DEMONSTRAÇÃO — SIMULAÇÃO LOCAL (NÃO INSIRA DADOS REAIS)"** até a adoção do fluxo OIDC oficial ou provedor OIDC simulado (ex.: Keycloak).

---

## 2. Achados Detalhados de Segurança e Privacidade

### SEC-01 — Ausência total de autenticação e autorização server-side nas rotas corporativas e do cidadão
- **Evidência:** [backend/app/routes/corporativo.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/corporativo.py#L6-L50) (`GET /api/corporativo/ocorrencias`, `PUT /api/corporativo/ocorrencias/<id>/status`) e [backend/app/routes/cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L10-L133). A "proteção" do painel existe apenas no cliente via `localStorage.getItem('usuario_corporativo')` em [Dashboard.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx#L60-L64).
- **Problema:** Nenhum endpoint valida token JWT ou cookie de sessão assinado. Qualquer pessoa sem credenciais pode: (1) listar todas as ocorrências corporativas, (2) alterar arbitrariamente o status de qualquer protocolo via `PUT`, ou (3) burlar a tela de login executando `localStorage.setItem('usuario_corporativo', '{}')` no console do navegador.
- **Impacto:** Comprometimento integral do painel administrativo e da integridade operacional das ocorrências.
- **Severidade:** **Crítica**
- **Recomendação:** Implementar autenticação baseada em JWT (ex.: `Flask-JWT-Extended` com cookies `HttpOnly`, `Secure`, `SameSite=Lax` ou Bearer token de curta duração + refresh token) e decoradores obrigatórios `@jwt_required()` + `@require_role('corporativo')` em todas as rotas administrativas e `@jwt_required()` nas rotas autenticadas do cidadão.
- **Esforço estimado:** Médio (2–3 dias).
- **Dependências:** Configuração de `SECRET_KEY` / `JWT_SECRET_KEY` forte via ambiente.

### SEC-02 — Falha crítica de autenticação em `/api/auth/login-govbr`: qualquer senha autentica CPF existente
- **Evidência:** [backend/app/routes/auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L142-L170).
- **Problema:** O endpoint verifica apenas se `senha` não é vazia (`if not senha:`), cria o usuário com `generate_password_hash(senha)` caso não exista, **mas se o CPF já existir no banco, NUNCA chama `check_password_hash()`** — retornando HTTP 200 com `id`, `nome`, `cpf`, `email` e `perfil` do titular para qualquer senha digitada! Além disso, não valida os dígitos verificadores do CPF (aceita qualquer sequência de 11 dígitos).
- **Impacto:** Sequestro trivial de conta de qualquer cidadão (account takeover) conhecendo apenas o CPF, expondo nome completo, e-mail e histórico completo de solicitações.
- **Severidade:** **Crítica**
- **Recomendação:** Validar obrigatoriamente `check_password_hash` no modo local de demonstração, validar dígitos verificadores de CPF, exibir aviso de simulação na UI e planejar migração para OIDC real (Keycloak em homologação / gov.br OIDC em produção governamental).
- **Esforço estimado:** Baixo (0,5 dia para correção imediata; Médio para OIDC).
- **Dependências:** SEC-01.

### SEC-03 — Vulnerabilidade IDOR (Broken Object Level Authorization) em `/api/cidadao/meu-historico` e `/registrar`
- **Evidência:** [backend/app/routes/cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L23-L36) e [L99-L113](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L99-L113).
- **Problema:** `/meu-historico` aceita `usuario_id` ou `email` diretamente na query string sem autenticar o solicitante, permitindo consultar o histórico privado de qualquer cidadão. Em `/registrar`, aceita `usuario_id` arbitrário no JSON (permitindo registrar chamados em nome de terceiros) e, se ausente, atribui ao `Usuario.query.first()`. Adicionalmente, `GET /api/cidadao/ocorrencias` ([cidadao.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/cidadao.py#L84-L94)) retorna o `usuario_id` de todos os autores publicamente para que o frontend filtre no navegador ([Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L202-L204)), expondo UUIDs de todos os usuários e suas localizações exatas.
- **Impacto:** Enumeração de usuários, vazamento do histórico de solicitações e rastreamento comportamental/espacial de cidadãos (violação direta da LGPD).
- **Severidade:** **Crítica**
- **Recomendação:** Derivar `usuario_id` exclusivamente da identidade autenticada no token JWT (`get_jwt_identity()`), remover `usuario_id` do payload público de `GET /api/cidadao/ocorrencias` e criar endpoint separado autenticado `/api/cidadao/minhas-ocorrencias`.
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** SEC-01.

### SEC-04 — Credenciais padrão hardcoded no código-fonte, Compose e README + `SECRET_KEY` não carregada
- **Evidência:**
  - Senha administrativa fraca hardcoded em [backend/run.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/run.py#L21-L31) e duplicada em [backend/app/routes/auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L97-L106) (com auto-criação na rota de login!).
  - Credenciais de banco fixas em [docker-compose.yml](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/docker-compose.yml#L8-L10) e documentadas em [README.md](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/README.md#L75), [L98-L109](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/README.md#L98-L109).
  - `SECRET_KEY` mencionada no README ([L99](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/README.md#L99)), porém **nunca carregada** em `app.config['SECRET_KEY']` em [backend/app/\_\_init\_\_.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/__init__.py).
- **Problema:** Qualquer atacante com acesso ao repositório conhece a senha administrativa padrão e a senha do banco PostgreSQL.
- **Impacto:** Acesso administrativo indevido imediato em qualquer ambiente implantado sem alteração manual prévia.
- **Severidade:** **Crítica**
- **Recomendação:** Remover criação automática de usuário com senha fixa do código de runtime; criar comando CLI `flask create-admin` exigindo senha forte via variável de ambiente/prompt; parametrizar `docker-compose.yml` com `${POSTGRES_USER}`/`${POSTGRES_PASSWORD}` e fornecer `.env.example` com placeholders sem valores reais; validar presença de `SECRET_KEY`/`JWT_SECRET_KEY` na inicialização da aplicação. Caso essas credenciais tenham sido usadas em qualquer servidor real, **revogar e rotacionar imediatamente**.
- **Esforço estimado:** Baixo (0,5–1 dia).
- **Dependências:** Nenhuma.

### SEC-05 — Flask `debug=True` exposto em `0.0.0.0` (risco de RCE via Werkzeug Debugger)
- **Evidência:** [backend/run.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/run.py#L35): `app.run(debug=True, host='0.0.0.0', port=5000)`.
- **Problema:** `debug=True` ligado incondicionalmente em todas as interfaces de rede habilita o depurador interativo do Werkzeug e expõe stack traces completos em erro.
- **Impacto:** Risco de Execução Remota de Código (RCE) se o PIN do Werkzeug for comprometido ou em rede compartilhada, além de vazamento de variáveis e estrutura interna.
- **Severidade:** **Alta**
- **Recomendação:** Controlar `debug` via variável de ambiente com padrão `False` (como já foi feito no legado `app.py`), vincular `127.0.0.1` localmente e usar **Gunicorn** em containers/homologação/produção.
- **Esforço estimado:** Baixo (30 min).
- **Dependências:** Nenhuma.

### SEC-06 — Autenticação OTP frágil: PRNG não criptográfico, sem rate limit e vazamento de código em logs
- **Evidência:** [backend/app/routes/auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L27-L37) e [L48-L67](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L48-L67).
- **Problema:**
  - Usa `random.randint(100000, 999999)` (Mersenne Twister, previsível) em vez de `secrets.randbelow`.
  - Não invalida tokens anteriores ao solicitar novo código (vários códigos válidos simultaneamente) e não limita tentativas de erro (força bruta em 10 minutos sobre espaço de 900.000 combinações é trivial sem rate limiting).
  - Armazena código OTP em texto puro no banco e imprime código e e-mail no `stdout` em produção.
  - Cria contas automaticamente para qualquer e-mail sem verificação de formato (`email` pode ser string arbitrária) e sem proteção contra spam de contas.
- **Impacto:** Comprometimento de contas cidadãs por força bruta ou acesso a logs, e abuso de banco/e-mail.
- **Severidade:** **Alta**
- **Recomendação:** Usar `secrets`, armazenar apenas hash do OTP, invalidar OTPs anteriores, aplicar `Flask-Limiter` (ex.: máx. 5 tentativas/10 min por e-mail/IP), integrar envio via `email_svc` e restringir log em console apenas quando `APP_ENV=development`.
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** SEC-01.

### SEC-07 — XSS armazenado no protótipo legado (`templates/index.html`) e ausência de cabeçalhos de segurança HTTP
- **Evidência:** [templates/index.html](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/templates/index.html#L213-L214): ``var textoPopup = `<b>${tipo}</b><br>${descricao || 'Sem descrição'}`; marcador.bindPopup(textoPopup);``.
- **Problema:** No protótipo legado, `tipo` e `descricao` gravados no banco são interpolados como HTML bruto dentro de `bindPopup()`, permitindo **Stored XSS**. Na SPA React (`Mapa.jsx`, `Dashboard.jsx`), o escape automático do JSX mitiga XSS de texto, porém faltam headers de segurança (`Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Strict-Transport-Security`).
- **Impacto:** Execução arbitrária de JavaScript no navegador de outros usuários no protótipo; superfície ampliada contra clickjacking e sniffing na SPA.
- **Severidade:** **Alta** (no protótipo legado) / **Média** (headers na SPA).
- **Recomendação:** Desativar/remover o protótipo legado (ARQ-01) e adicionar headers de segurança no Nginx/Flask (`Flask-Talisman` ou middleware de resposta).
- **Esforço estimado:** Baixo (0,5 dia).
- **Dependências:** ARQ-01.

### SEC-08 — Proteção contra SQL Injection (Avaliação Positiva Parcial) e CSRF
- **Evidência:** [app.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/app.py#L66-L69) usa placeholders `?`; `backend/` usa SQLAlchemy ORM parametrizado. O único SQL literal (`ALTER TABLE ...`) em `run.py` e `auth.py` é estático (sem input de usuário).
- **Problema:** Embora não tenha sido encontrada vulnerabilidade direta de SQL Injection no código atual, não há proteção CSRF caso cookies de sessão venham a ser introduzidos, nem política de CORS explícita no backend.
- **Impacto:** Risco latente ao introduzir sessões/cookies sem CSRF token ou `SameSite` + CORS restrito.
- **Severidade:** **Média**
- **Recomendação:** Ao implementar autenticação (SEC-01), configurar CORS explícito por whitelist (`CORS_ORIGINS`) e proteção CSRF (Double Submit Cookie / `Flask-JWT-Extended` CSRF) caso sejam utilizados cookies `HttpOnly`.
- **Esforço estimado:** Baixo (0,5 dia).
- **Dependências:** SEC-01 e ARQ-07.

### SEC-09 — Não conformidade estrutural com a LGPD (Lei nº 13.709/2018)
- **Evidência:** [models.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/models.py#L5-L12) (armazena `cpf`, `nome_completo`, `email` em texto claro sem criptografia/mascaramento), [auth.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/auth.py#L165) (retorna `cpf` completo na API e o frontend grava em `localStorage` em [PortalGovBr.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/PortalGovBr.jsx#L45)), [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L108) (envia IP do cidadão a `ipapi.co` sem aviso), ausência de Política de Privacidade/Termos de Uso e ausência de anonimização de coordenadas/autores.
- **Análise por Princípio da LGPD (Art. 6º):**
  - **Finalidade e Transparência:** não existe aviso de privacidade explicando base legal (ex.: execução de políticas públicas — Art. 7º, III, ou consentimento), finalidade da coleta de CPF/localização, controlador (Prefeitura) ou canal do Encarregado (DPO).
  - **Necessidade (Minimização):** CPF é retornado no JSON de resposta e salvo em `localStorage` (acessível a qualquer script), quando o frontend sequer precisa do CPF após login.
  - **Segurança e Prevenção:** dados pessoais e histórico de deslocamento/solicitações acessíveis sem autenticação (SEC-01/SEC-02/SEC-03).
  - **Direitos do Titular (Art. 18):** inexistência de fluxo de exclusão/anonimização de conta, portabilidade ou revogação, e ausência de política de retenção de dados.
- **Impacto:** Inviabilidade jurídica para operação real por ente público municipal e exposição a sanções administrativas da ANPD.
- **Severidade:** **Crítica** (para ambiente real/GovTech).
- **Recomendação:**
  1. Nunca armazenar CPF ou PII desnecessário em `localStorage`; trafegar apenas `sub` (UUID) e nome de exibição.
  2. Separar estritamente a identidade do titular (tabela protegida, com CPF mascarado/criptografado em repouso ou delegado ao OIDC gov.br) dos dados públicos/analíticos de ocorrências.
  3. Publicar Aviso de Privacidade e base legal nas telas de login e cadastro; remover chamada automática não informada a `ipapi.co`.
  4. Definir política de retenção, logs de acesso a dados pessoais e procedimento de anonimização de titular preservando o dado urbano agregado.
- **Esforço estimado:** Médio (3–4 dias técnicos + alinhamento jurídico em caso de adoção municipal).
- **Dependências:** SEC-01, SEC-02, SEC-03.

### SEC-10 — Auditoria de dependências e superfícies adicionais
- **Evidência:** [backend/requirements.txt](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/requirements.txt) inválido (impede rodar `pip-audit` de forma fidedigna sobre as dependências reais); [frontend/package-lock.json](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/package-lock.json) presente, porém sem scanner automatizado (`npm audit` / Dependabot / Trivy) configurado.
- **Problema:** Ausência de verificação contínua de CVEs em dependências Python, Node e imagem Docker (`postgis/postgis:15-3.3` fixada em versão antiga de 2023).
- **Impacto:** Exposição silenciosa a vulnerabilidades conhecidas em bibliotecas e imagens base.
- **Severidade:** **Média**
- **Recomendação:** Reconstruir `requirements.txt` limpo e pinado, atualizar imagem PostGIS para tag mantida (`postgis/postgis:16-3.4-alpine` ou `16-3.4`) e incluir `pip-audit` + `npm audit` no pipeline CI.
- **Esforço estimado:** Baixo (1 dia).
- **Dependências:** DEV-01.
