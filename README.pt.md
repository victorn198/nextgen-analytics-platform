<h1 align="center">NextGen Analytics Platform</h1>

<p align="center">
  Qual conta a equipe comercial deve contatar primeiro, e por quê? Este projeto usa PostgreSQL e dbt para ligar dados de cobrança e suporte a uma decisão no painel FastAPI.
</p>

<p align="center">
  <a href="https://victorn198.github.io/nextgen-analytics-platform/"><strong>Comparar contas na demonstração</strong></a>
  · <a href="README.md">English</a>
  · <a href="assets/gallery/nextgen-demo.webm">Gravação de 22 segundos</a>
  · <a href="docs/DEMO_SCRIPT.md">Roteiro da demonstração</a>
</p>

[Como ler os indicadores (em inglês)](https://victorn198.github.io/nextgen-analytics-platform/business-rules.html): fórmulas, recortes e exemplos reconciliados do tour. No desktop local, abra **Metric guide**.

No tour público, você escolhe duas entre cinco contas fictícias e compara posição na fila, motivo do risco e saldo devedor, sem instalar nada. Os números vêm de uma cópia estática do banco; o tour também contém quatro capturas de tela. Para consultar o banco, aplicar filtros ou registrar ações, [execute o aplicativo localmente](#executar-localmente).

![Produto analítico NextGen](./assets/social-preview.png)

## O desafio de negócio

Receita isolada não explica quais contas exigem atenção. As equipes precisam combinar exposição financeira, pressão de suporte, atividade do cliente e comportamento de compra sem perder governança ou rastreabilidade.

A NextGen responde:

- Quais contas precisam de atenção e qual sinal criou a prioridade?
- Onde a concentração de receita e produto está criando risco comercial?
- Falhas de fonte ou qualidade estão afetando métricas confiáveis?
- O analista consegue sair do sinal executivo e chegar à conta ou registro responsável?

## Principal fluxo de decisão: Account Health

![Watchlist de Account Health](./assets/gallery/desktop-account-health.png)

O mart de Account Health combina CRM, billing, suporte e ecommerce em uma watchlist explicável. O usuário identifica a conta, entende a razão do risco, compara contexto e registra a próxima ação.

**Uma decisão que dá para conferir.** Duas contas fictícias têm 76/100 pontos (faixa de atenção, ou *Watch*). A SignalWorks SaaS vem antes da Metro Foods porque tem US$ 3.100 em aberto, contra US$ 840. A ação sugerida é encaminhar a fatura vencida ao responsável pela conta; esse saldo não é receita recuperada. [Veja os registros, o critério de desempate e a consulta](docs/ACCOUNT_HEALTH_CASE_STUDY.md#worked-example-a-tie-on-score).

## Experiência do produto

<p align="center">
  <img src="./assets/gallery/desktop-sales-overview.png" width="49%" alt="Análise de receita e produto">
  <img src="./assets/gallery/desktop-source-health.png" width="49%" alt="Saúde das fontes e qualidade">
</p>

- **Receita e produto:** vendas líquidas, Pareto/ABC, ticket, retenção e concentração comercial.
- **Source Health:** cargas registradas, chaves duplicadas, nulos e prontidão para promoção.
- **Investigação:** Spotlight, Compare, Bookmarks, atividade recente e Action Board.
- **Intake governado:** preview isolado de CSV/JSON antes que a fonte afete KPIs certificados.

## Arquitetura

```mermaid
flowchart LR
    A[CSV de varejo e fixtures de API] --> B[Ingestão e profiling em Python]
    B --> C[(Camada raw no PostgreSQL)]
    C --> D[dbt staging, snapshots e marts]
    D --> E[Contratos semânticos]
    E --> F[FastAPI]
    F --> G[Interface analítica desktop]
    D --> H[Testes dbt e monitoramento]
```

Pedidos, CRM, billing, suporte e marketing são modelados em granularidades explícitas. Testes e snapshots do dbt protegem o caminho da ingestão aos marts de decisão.

Consulte [arquitetura](./docs/ARCHITECTURE.md), [linhagem](./docs/DATA_LINEAGE.md), [modelos dbt](./docs/DBT_MODELS.md) e [dicionário de métricas](./docs/MEASURE_DICTIONARY.md).

## Evidências de engenharia

- 100.000 linhas públicas de transações com camadas raw, staging, marts e semântica.
- Warehouse PostgreSQL modelado e testado com dbt e snapshots.
- Mart multi-source de Account Health com CRM, billing, suporte e ecommerce.
- Contratos FastAPI para entrega de métricas certificadas.
- Testes de API, auditoria de métricas, testes dbt e benchmark de desempenho.
- Controles de CORS, mutações, tokens, acesso a assets e escrita atômica de estado.
- Launcher Windows para ambiente, warehouse, testes e demonstração.

## Executar localmente

```powershell
git clone https://github.com/victorn198/nextgen-analytics-platform.git
cd nextgen-analytics-platform
.\scripts\run-demo.ps1
```

Para usar esse comando, instale Git e Python 3.11 (versão usada na CI) e inicie o Docker Desktop com Compose. O script prepara o ambiente, carrega os dados e testa os modelos dbt antes de abrir o painel na porta 8601. Use um banco exclusivo para a demonstração: a carga substitui os dados anteriores. Para PostgreSQL nativo ou terminal Linux/macOS, siga o [guia manual](SETUP_GUIDE.md). Confira as [verificações da CI](.github/workflows/quality.yml).

## Transparência dos dados

O varejo usa 100.000 linhas históricas da base pública [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail). As datas foram deslocadas para a demonstração; os gráficos não retratam vendas atuais. Os dados de CRM, cobrança, suporte e marketing são simulados. Veja [como a amostra foi preparada](docs/CANONICAL_DATASET.md).

## Colaboração com IA

IA auxiliou implementação repetitiva, refatoração, testes, documentação e revisão. Problema de negócio, métricas, critérios de aceite e validação final permaneceram decisões humanas. Consulte a [declaração completa](./docs/AI_COLLABORATION_DISCLOSURE.md).

## Materiais de portfólio

- [Case Account Health](./docs/ACCOUNT_HEALTH_CASE_STUDY.md)
- [Roteiro para entrevista](./docs/DEMO_SCRIPT.md)
- [Método preditivo](./docs/PREDICTIVE_OUTLOOK_METHOD.md)
- [Stack estatística](./docs/STATISTICAL_ANALYTICS_STACK.md)
- [Segurança](./SECURITY.md)
