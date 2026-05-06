# Sistema de Análise Desportiva e Apoio à Decisão para Apostas

## Contexto
Este documento define uma arquitetura prática para transformar os dados da API BSD (`https://sports.bzzoiro.com/api/`) num sistema de análise para apostas desportivas com foco em decisões acionáveis.

---

## FASE 1 — Exploração da API

### 1.1 Resumo funcional da API
- **Base URL**: `https://sports.bzzoiro.com/api/`
- **Autenticação**: header `Authorization: Token YOUR_API_KEY`
- **Formato**: JSON, API read-only (GET)
- **Paginação**:
  - `events` e `live`: `limit/offset` (default 50, max 200)
  - restantes listas: `page` (default 100, max 500)
- **Timezone**: default `Asia/Dubai`, com suporte de `tz=Europe/Lisbon`, `America/New_York`, etc.
- **Janela default de jogos (`/events/`)**: sem filtros devolve ~últimas 3h + próximos 7 dias.

### 1.2 Cobertura mapeada
A documentação pública e o site indicam cobertura forte em futebol (dezenas de ligas), histórico multi-época, odds de mercado, previsões ML e dados ricos de eventos (incluindo shot maps/xG quando disponíveis).

### 1.3 Endpoints e utilidade para apostas

| Endpoint | Descrição | Campos-chave (exemplos) | Utilidade para apostas |
|---|---|---|---|
| `/api/leagues/` | Lista ligas ativas | `id`, `name`, `country`, `is_women`, `current_season` | Universo de competições e segmentação por país/liga |
| `/api/leagues/{id}/standings/` | Classificação da liga | `position`, `team_id`, `pts`, `gf`, `ga`, `xgf`, `xga`, `form` | Força relativa, forma e contexto competitivo |
| `/api/seasons/` | Épocas por liga | `id`, `league_id`, `name`, `year`, `start_date`, `end_date`, `is_current` | Descoberta de histórico e recortes por época |
| `/api/teams/` | Lista de equipas | `id`, `name`, `short_name`, `country` | Dimensão base de equipas |
| `/api/teams/{id}/` | Detalhe da equipa | `coach`, `social` (+ metadados) | Contexto qualitativo (mudança de treinador, buzz) |
| `/api/events/` | Jogos (passados/futuros) | `event_date`, `home_team`, `away_team`, `league`, `status`, placar, odds | Núcleo do sistema: calendário, resultados e preços |
| `/api/events/{id}/` | Jogo detalhado | incidentes, estatísticas live, shotmap, momentum, odds | Features avançadas (xG, dinâmica em jogo, cartões) |
| `/api/live/` | Jogos ao vivo | score atual, minuto, estatísticas em tempo real | Trading/live betting e alertas |
| `/api/predictions/` | Previsões ML API | `prob_home_win/draw/away_win`, `expected_goals`, `prob_over_*`, `prob_btts_*`, `confidence` | Benchmark externo do teu modelo |
| `/api/players/` | Jogadores | bio, clube, valor mercado, atributos | Impacto individual (ausências, talento) |
| `/api/player-stats/` | Estatísticas por jogo/jogador | rating, xG, passes, heatmap touches, etc. | Features micro (contribuição ofensiva/defensiva) |
| `/api/managers/` | Treinadores | perfil tático, formação, win rate, disciplina | Variáveis táticas/contextuais para modelação |
| `/api/venues/` | Estádios | cidade, capacidade, país, últimos jogos em casa | Vantagem casa e contexto ambiental |
| `/api/referees/` | Árbitros | cartões/faltas por jogo (quando disponível) | Mercados cartões/faltas |
| `/api/odds/polymarket/` | Odds de mercado de previsão (anunciado) | mercados 1X2, O/U, BTTS, etc. | Comparação de preço entre fontes |

### 1.4 Limitações e cuidados operacionais
1. **Sem token não funciona (401)**.
2. **Timezone default em Dubai** pode deslocar datas se não definires `tz`.
3. **Cobertura desigual**: nem todos os jogos têm o mesmo detalhe (ex.: shotmaps/xG).
4. **Sem filtros adequados, `/events/` não devolve histórico completo**; usar `season`.
5. **Odds e predições podem variar de disponibilidade por competição/antecedência**.

### 1.5 Entidades a listar e como obter
- **Desportos**: foco principal em futebol na API base; produtos separados para ténis/CS2 em domínios próprios.
- **Países**: via `country` em ligas/equipas.
- **Ligas/competições**: `/leagues/`.
- **Equipas**: `/teams/` (+ filtro por `league`, `country`).
- **Jogos/fixtures/resultados**: `/events/`, `/events/{id}/`, `/live/`.
- **Odds**: embutidas em `events`/`event detail` e endpoint adicional de comparação.
- **Estatísticas (golos, cartões, xG, etc.)**: `events detail`, `player-stats`, `referees`, standings avançadas.

---

## FASE 2 — Modelagem de dados

### 2.1 Modelo relacional recomendado

#### `leagues`
- `league_id` (PK)
- `name`, `country`, `is_women`

#### `seasons`
- `season_id` (PK)
- `league_id` (FK)
- `name`, `year`, `start_date`, `end_date`, `is_current`

#### `teams`
- `team_id` (PK)
- `name`, `short_name`, `country`

#### `matches`
- `match_id` (PK)
- `season_id` (FK), `league_id` (FK)
- `event_date_utc`, `event_date_local`, `status`
- `home_team_id` (FK), `away_team_id` (FK)
- `home_goals`, `away_goals`
- `xg_home`, `xg_away` (nullable)
- `venue_id`, `referee_id` (nullable)

#### `odds`
- `odds_id` (PK)
- `match_id` (FK)
- `source` (book/model/polymarket)
- `snapshot_ts`
- `odds_home`, `odds_draw`, `odds_away`
- `odds_over_15`, `odds_under_15`, `odds_over_25`, `odds_under_25`, `odds_over_35`, `odds_under_35`
- `odds_btts_yes`, `odds_btts_no`

#### `events`
- `event_item_id` (PK)
- `match_id` (FK)
- `minute`, `event_type` (goal/card/sub/etc.)
- `team_id`, `player_id` (nullable)
- `x`, `y`, `xg` (nullable)
- `payload_json` (detalhe completo flexível)

#### Tabelas auxiliares (recomendado)
- `team_form_features` (rolling features por jogo/equipa)
- `h2h_features` (pares equipa A-B)
- `predictions_model` (output do teu modelo)
- `value_bets` (sinais + rationale)

### 2.2 Relações
- 1 liga -> N épocas
- 1 época -> N jogos
- 1 jogo -> N odds snapshots
- 1 jogo -> N eventos in-play
- equipa participa em N jogos (home/away)

### 2.3 Normalização e limpeza
1. **Datas**: guardar UTC canónico + coluna local para visualização.
2. **Equipas duplicadas**: mapear alias (`Man Utd` vs `Manchester United`) por `team_id`.
3. **Missing values**:
   - `xG` ausente -> imputar com média móvel liga/equipa (flag `is_imputed`).
   - odds ausentes -> bloquear mercados dependentes.
4. **Qualidade**: remover jogos amigáveis se estratégia foca ligas principais.

### 2.4 Enriquecimento de features
- **Forma recente**: pontos/jogo, golos, xG nos últimos 5/10.
- **Casa/fora**: split completo (GF/GA/xGF/xGA home e away).
- **Head-to-head**: últimos N confrontos com peso temporal.
- **Tendências de mercado**:
  - taxa over 1.5/2.5/3.5
  - BTTS
  - variação de odds (abertura -> atual)

---

## FASE 3 — Análise estatística orientada a apostas

### 3.1 Métricas base
- `avg_goals_for`, `avg_goals_against`
- `over15_rate`, `over25_rate`, `over35_rate`
- `btts_rate`

### 3.2 Odds e valor
- **Probabilidade implícita**: `p = 1 / odd`
- **Overround**: `sum(p_1x2) - 1`
- **Probabilidade normalizada de mercado**:
  - `p_norm = p / sum(p_1x2)`
- **Odd justa do modelo**:
  - `odd_fair = 1 / p_model`
- **Edge**:
  - `edge = p_model - p_market_norm`

### 3.3 Distribuição de golos (Poisson)
- `lambda_home` e `lambda_away` com ajuste por ataque/defesa e força da liga.
- Derivar:
  - 1X2 via matriz de scorelines
  - O/U por soma de golos
  - BTTS via complemento de cenários zero

### 3.4 Forma e contexto
- janelas de 5 e 10 jogos
- peso exponencial (jogos mais recentes pesam mais)
- contexto: desgaste, cartões, treinador, árbitro, travel distance (futuro)

---

## FASE 4 — Modelos preditivos (simples + robustos)

### 4.1 Mercado 1X2
1. **Poisson bivariado simplificado** para probabilidades base.
2. **Elo rating** (global + home adjustment) para calibrar força relativa.
3. **Regressão logística multinomial** com features agregadas para blending.

`p_final_1x2 = 0.45*poisson + 0.25*elo + 0.30*logit`

### 4.2 Over/Under
- Logística binária para cada linha (1.5/2.5/3.5)
- features: xG rolling, ritmo, perfis casa/fora, arbitragens

### 4.3 BTTS
- Logística binária + termo Poisson (P(home>0)*P(away>0))

### 4.4 Output esperado por jogo
- probabilidades reais por mercado
- odds justas por mercado
- comparação com odds de mercado
- score de confiança (`0-100`)

---

## FASE 5 — Motor de decisão

### 5.1 Regra de value bet
- `value = p_model - p_market_norm`
- Requisito mínimo sugerido:
  - `value >= 0.04` (4 p.p.)
  - `confidence >= 60`
  - liquidez/mercado disponível

### 5.2 Classificação de oportunidades
- **Alta confiança**: value >= 7 p.p. e confiança >= 75
- **Média**: value 4–7 p.p. e confiança 60–74
- **Baixa**: value 2–4 p.p. e confiança 50–59

### 5.3 Insights automáticos (regras)
- “Tendência forte para over 2.5” se `p_over25_model - p_over25_market >= 0.06`
- “Visitante subvalorizado” se `edge_away >= 0.05` e Elo visitante > Elo casa
- “Risco de cartões elevado” se árbitro + equipas acima percentil 75 de cartões

---

## FASE 6 — Dashboard final (HTML único)

### 6.1 Estrutura funcional
1. **Inputs manuais**
   - seleção de jogo
   - odds 1X2/OU/BTTS
   - parâmetros simples (força casa/fora, forma)
2. **Overview do jogo**
   - liga, data, equipas
3. **Estatísticas-chave**
   - forma últimos 5/10
   - casa vs fora
4. **Previsões**
   - probabilidades do modelo
   - odds justas
5. **Value Bets**
   - tabela com edge e classificação
6. **Insights automáticos**
   - frases explicativas geradas por regra
7. **Visualizações**
   - barras: modelo vs mercado
   - linha: forma
   - heat simples: distribuição de golos (0-4)

### 6.2 Requisitos técnicos
- ficheiro único `dashboard.html`
- sem backend
- dark mode
- desktop-first
- JavaScript puro (sem dependências)

---

## FASE 7 — Output executivo final

### Entregáveis recomendados em produção
1. pipeline ETL diário + near-real-time para live
2. dataset analítico materializado (feature store)
3. serviço de scoring pré-jogo
4. dashboard operacional para trader/apostador
5. logging de decisões para medir ROI por mercado

### Melhorias futuras
- calibração probabilística (Platt/Isotonic)
- fechamento de linha (CLV) como métrica principal de qualidade
- simulação de stake via Kelly fracionado
- ensemble com gradient boosting temporal
- alertas Telegram/Discord para value bets de alta confiança

---

## Plano prático de execução (ambiente real)
1. **Semana 1**: ingestão + modelo de dados + validação de qualidade.
2. **Semana 2**: features, baseline Poisson/Elo/logit, backtests iniciais.
3. **Semana 3**: motor de decisão + dashboard + tracking de picks.
4. **Semana 4**: calibração, gestão de banca, automação diária.

Resultado: sistema simples, auditável e orientado a edge real — evitando complexidade excessiva antes de validar lucro esperado.
