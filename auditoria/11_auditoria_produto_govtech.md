# 11 — Auditoria de Produto e Governança Urbana (GovTech)

**Responsável:** Agente 9 — Product / GovTech Analyst  
**Escopo:** Problema público, jornadas (cidadão e gestor), fluxo operacional de zeladoria, responsabilidades administrativas, transparência, indicadores (existentes vs. propostos) e potencial de escala municipal/intermunicipal.

---

## 1. Avaliação do Problema Público e Aderência GovTech

O RepareAqui endereça um problema público real e de alto impacto cotidiano: **a assimetria de informação entre a deterioração da infraestrutura urbana (buracos, iluminação, poda, entulho, semáforos) e a capacidade de detecção, triagem e resposta das secretarias municipais**.

**Pontos fortes de concepção do produto:**
- Enquadramento claro para Salvador-BA com referência a órgãos reais (`SEMAN`, `TRANSALVADOR`, `LIMPURB`, `DESAL`) e canais institucionais existentes (`Fala Salvador 156`, `Ouvidoria Geral`, `Prefeitura-Bairro`) em [Login.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Login.jsx#L316-L327) e [LoginCorporativo.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/LoginCorporativo.jsx#L265-L276).
- Jornada conceitual coerente de ponta a ponta: identificação → localização no mapa → abertura com protocolo → acompanhamento de status → triagem e gestão em painel com visão espacial.

> [!NOTE]
> **Rigor factual sobre dados de Salvador:** Não existem dados reais de ocorrências do município de Salvador neste repositório. O arquivo [banco.db](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/banco.db) / [ocorrencias.csv](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/ocorrencias.csv) contém apenas **1 registro de exemplo** (`Árvore precisando de poda`). Nenhum indicador simulado deve ser apresentado como dado oficial da cidade.

---

## 2. Achados de Produto e Governança Pública

### PRD-01 — Fluxo de ocorrência sem evidência fotográfica, sem justificativa de mudança de status e sem devolutiva ao cidadão
- **Evidência:** [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L668-L720), [corporativo.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/routes/corporativo.py#L28-L50) e [MinhasSolicitacoes.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/MinhasSolicitacoes.jsx).
- **Problema:** Em zeladoria urbana real, uma ocorrência sem **foto** dificulta severamente a avaliação de gravidade e o dimensionamento da equipe de campo (e impede futura triagem multimodal por IA). No lado da gestão, mudar status para `"Resolvido"` não exige observação/laudo nem foto de conclusão, e o cidadão não recebe notificação quando o status muda.
- **Impacto:** Alto índice de chamados improcedentes/incompletos, baixa confiança do cidadão quando um chamado é fechado sem comprovação ("fechamento administrativo") e retrabalho de campo.
- **Severidade:** **Alta** (para maturidade de produto GovTech).
- **Recomendação:** Evoluir fluxo de estados para incluir `Aberto`, `Em Triagem`, `Encaminhado`, `Em Andamento`, `Resolvido`, `Improcedente/Duplicado`, exigir justificativa em encerramento/rejeição, notificar cidadão a cada transição e adicionar upload seguro de foto (com validação de MIME, limite de tamanho e remoção de EXIF/metadados sensíveis) em P2.
- **Esforço estimado:** Médio (3–5 dias).
- **Dependências:** DAT-02 (`HistoricoStatus`) e storage de objetos (local/MinIO/S3).

### PRD-02 — Ausência de segregação administrativa por Secretaria e Prefeitura-Bairro (governança multi-órgão)
- **Evidência:** [models.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/models.py#L12) possui apenas 2 perfis (`cidadao`, `corporativo`); `Secretaria` ([L14-L18](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/models.py#L14-L18)) não está ligada a `Usuario` nem populada; não há vínculo com bairros/Prefeituras-Bairro.
- **Problema:** Qualquer usuário corporativo vê e altera ocorrências de todas as secretarias. Na gestão pública real, um servidor da `LIMPURB` não deve encerrar um chamado de semáforo da `TRANSALVADOR`, e coordenadores das 10 Prefeituras-Bairro precisam de visão recortada ao seu território.
- **Impacto:** Inexistência de responsabilização (accountability) por órgão e inviabilidade de operação intersecretarial.
- **Severidade:** **Alta**
- **Recomendação:** Evoluir RBAC para perfis hierárquicos (`cidadao`, `operador_secretaria`, `gestor_regional`, `admin_central`), vincular usuários corporativos a `secretaria_id` / `prefeitura_bairro_id` e registrar toda ação com autoria em `historico_status`.
- **Esforço estimado:** Médio (2–3 dias).
- **Dependências:** SEC-01, DAT-04 e GIS-04.

### PRD-03 — Jornada do cidadão com fricção de privacidade e falta de visibilidade comunitária controlada
- **Evidência:** [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx#L202-L204) baixa todas as ocorrências do banco, mas exibe no mapa **apenas os pinos do usuário logado** (`registrosDoUsuario`).
- **Problema:** O cidadão não consegue ver se um problema já foi reportado por um vizinho na mesma rua — incentivando abertura de chamados duplicados — e, ao mesmo tempo, o backend transfere para o navegador do cidadão todas as ocorrências de outros usuários com seus `usuario_id`.
- **Impacto:** Duplicidade operacional + desperdício de banda + risco de privacidade.
- **Severidade:** **Média**
- **Recomendação:** Exibir camada pública anonimizada (sem `usuario_id`, sem dados do denunciante) de ocorrências abertas na região (permitindo botão **"Confirmar / Apoiar ocorrência existente"** em vez de duplicar) separada da camada "Meus registros".
- **Esforço estimado:** Médio (2 dias).
- **Dependências:** SEC-03 e GIS-02.

### PRD-04 — Ausência de Portal de Transparência Ativa e Dados Abertos (LAI — Lei nº 12.527/2011)
- **Evidência:** Nenhum endpoint público de estatísticas agregadas, nenhum painel de transparência cidadã e exportação aberta inexistente no PostgreSQL.
- **Problema:** Uma plataforma de zeladoria participativa só gera confiança cívica quando devolve à sociedade indicadores agregados (o que foi aberto, o que foi resolvido, em quanto tempo, por bairro/secretaria) e datasets anonimizados em formato aberto (CSV/GeoJSON/JSON).
- **Impacto:** Perda do principal diferencial GovTech (controle social e transparência ativa).
- **Severidade:** **Média**
- **Recomendação:** Criar rota pública `/transparencia` com indicadores agregados (camada Gold) e download de dados abertos anonimizados (compatível com Portal de Dados Abertos e QGIS).
- **Esforço estimado:** Médio (2–3 dias).
- **Dependências:** DAT-02, GIS-04 e camada analítica Gold.

### PRD-05 — Acoplamento de marca/território a Salvador dificulta replicação para outros municípios (White-label / Multi-cidade)
- **Evidência:** Textos "Salvador", coordenadas `[-12.9777, -38.5016]`, e-mails `@salvador.ba.gov.br` e siglas `SEMAN/TRANSALVADOR/LIMPURB/DESAL` estão hardcoded em múltiplos arquivos ([Login.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Login.jsx), [Dashboard.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx), [Mapa.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Mapa.jsx), [ai_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/ai_svc.py), [email_svc.py](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/backend/app/services/email_svc.py)).
- **Problema:** Implantar o RepareAqui em outro município exigiria editar dezenas de linhas de código espalhadas.
- **Impacto:** Limita o potencial de escalabilidade comercial/institucional (SaaS GovTech / consórcios intermunicipais).
- **Severidade:** **Baixa** (relevante para P3).
- **Recomendação:** Parametrizar entidade `municipio_config` (nome, centro/polígono cartográfico, catálogo de secretarias, regras de triagem e canais de atendimento) em tabela/configuração externa.
- **Esforço estimado:** Médio (2–3 dias em P3).
- **Dependências:** DAT-04 e GIS-04.

---

## 3. Matriz de Indicadores de Gestão Urbana: Calculáveis Hoje vs. Dependentes de Evolução

| Indicador Urbano / GovTech | Status de Viabilidade Atual | O que já existe | O que falta para calcular com confiabilidade |
| :--- | :---: | :--- | :--- |
| **Total de ocorrências por status** (`Aberto`, `Em Andamento`, `Resolvido`) | **Já calculável** | Calculado em [Dashboard.jsx](file:///c:/Users/fabio/OneDrive/%C3%81rea%20de%20Trabalho/repare-aqui-webgis-main/frontend/src/pages/Dashboard.jsx#L83-L86) | Mover cálculo para SQL/API agregada (não depender de dump total no cliente). |
| **Percentual de solicitações resolvidas (Taxa de Resolução)** | **Já calculável** | Numerador (`Resolvido`) e denominador (`Total`) existem | Expor na API de indicadores e segmentar por período/categoria. |
| **Ocorrências por categoria (`tipo`)** | **Já calculável** | Coluna `ocorrencias.tipo` existe | Normalizar taxonomia em tabela de domínio `categorias_ocorrencia`. |
| **Distribuição espacial pontual (Mapa / Heatmap básico)** | **Já calculável (básico)** | `latitude` e `longitude` existem | Validar limites de Salvador, migrar para PostGIS `geom` e ponderar por status/urgência. |
| **Ocorrências por secretaria sugerida (IA)** | **Parcialmente calculável** | Coluna texto `secretaria_sugerida` | Normalizar contra `secretarias.id` e separar sugestão IA vs. secretaria atribuída. |
| **Tempo Médio de Resolução (MTTR) e SLA por órgão** | **Depende de evolução** | Apenas `data_criacao` existe | Popular `historico_status` + `resolvido_em` (DAT-02) e definir metas de SLA por categoria/urgência. |
| **Quantidade e densidade de ocorrências por bairro / Prefeitura-Bairro** | **Depende de evolução** | Não existe camada de territórios | Carregar malha oficial de bairros/regionais no PostGIS e fazer `ST_Intersects` (GIS-04). |
| **Recorrência espacial de problemas (reincidência)** | **Depende de evolução** | Não há clusterização nem vínculo de reabertura | PostGIS `ST_DWithin` / `ST_ClusterDBSCAN` + janela temporal sobre `historico_status` (GIS-01/DAT-02). |
| **Concentração territorial normalizada e Hotspots estatísticos** | **Depende de evolução** | Heatmap usa peso fixo `1` sem população | Grade hexagonal H3 / bairros + população Censo IBGE + Getis-Ord Gi* (camada Silver/Gold). |
| **Taxa de concordância da IA (Acurácia em produção)** | **Depende de evolução** | IA não é editável pelo gestor nem auditada | Persistir `secretaria_ia` vs. `secretaria_final` e `urgencia_ia` vs. `urgencia_final` (IA-05/IA-06). |
| **Índice de Equidade Territorial no Atendimento** | **Depende de evolução (P3)** | Sem dados socioeconômicos | Cruzamento espacial (PostGIS/Gold) entre MTTR por setor censitário e renda/vulnerabilidade IBGE. |

---

## 4. Potencial de Integração com Sistemas Municipais (Interoperabilidade)

Para evoluir de piloto para operação institucional (ex.: Prefeitura de Salvador ou outros municípios), o sistema deve expor APIs REST/Webhook documentadas (OpenAPI 3.1) preparadas para integração futura com:
1. **Central 156 / Ouvidoria (ex.: Fala Salvador 156):** sincronização bidirecional de protocolo externo (`protocolo_externo_156`) para evitar canais paralelos desconectados.
2. **Login Único gov.br (OIDC oficial):** autenticação cidadã com nível Prata/Ouro sem custódia local de senha.
3. **Sistemas de Ordem de Serviço (OS) das Secretarias / Prefeituras-Bairro:** disparo de webhook ou exportação estruturada quando uma ocorrência for validada na triagem.
4. **IDE Municipal / Portal de Dados Abertos (GeoSalvador / GeoServer / QGIS):** publicação via GeoJSON / OGC API Features ou WMS/WFS sobre views anonimizadas do PostGIS.
