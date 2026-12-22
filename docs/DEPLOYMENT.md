# Onde o NextGen roda

| Ambiente | O que roda | Quem deve acessar |
| --- | --- | --- |
| [Tour público no GitHub Pages](https://victorn198.github.io/nextgen-analytics-platform/) | HTML, CSS, JavaScript, imagens da galeria e um JSON com cinco contas fictícias aprovadas; nenhuma conexão com PostgreSQL | Qualquer visitante |
| Demonstração local | Dashboard FastAPI, PostgreSQL e transformações dbt | A pessoa que iniciou o projeto na própria máquina |
| Serviço SQL opcional | Acesso de leitura aos dados permitidos ao usuário do banco | Somente operadores autorizados; não faz parte do tour |

## Publicar ou revisar o tour

O [workflow do Pages](../.github/workflows/deploy-public-demo.yml) monta o site a partir de `public-demo/` e `assets/gallery/`. O [construtor do artefato](../scripts/build_public_tour.py) só copia caminhos permitidos para uma pasta nova, inclusive um único JSON; novos arquivos vizinhos não são publicados. Todo arquivo incluído na lista fica público, mesmo sem link no tour. Revise as capturas e os dados exibidos antes de incluir uma imagem. Não inclua arquivos de ambiente, logs, dados de clientes nem o backend nesse artefato.

Para conferir uma alteração sem publicá-la, siga o [contrato do tour](agent-context/public-tour.md). O [workflow de qualidade](../.github/workflows/quality.yml) valida o produto com PostgreSQL, dbt, testes da aplicação, dependências, métricas e benchmark. Um teste local ou um CI verde não confirma um deploy; a execução de publicação é separada.

## Rodar a demonstração local

Use o [guia de instalação](../SETUP_GUIDE.md) ou, no Windows com Docker Desktop e Python 3.11+, execute `.\scripts\run-demo.ps1` na raiz. Mantenha o arquivo `.env` local. Os valores de exemplo só servem para ambiente de demonstração.

O [Compose](../docker-compose.yml) publica PostgreSQL no endereço de loopback IPv4 `127.0.0.1` da máquina. `POSTGRES_PORT` muda a porta local, não o endereço nem a porta interna do contêiner. Com o banco iniciado, `docker compose port postgres 5432` deve mostrar `127.0.0.1:<porta>`. Não é necessário expor o banco ou o dashboard à rede para abrir o tour.

## Limite para uma implantação compartilhada

Este repositório não entrega um serviço SQL público pronto para produção. *Somente leitura* limita alterações no banco, não identifica quem pode consultar os dados. Uma lista de origens CORS não autentica os clientes. Mantenha o serviço SQL fora da internet; no desenvolvimento, escute apenas em loopback.

Se houver um piloto compartilhado autorizado, trate-o como outra implantação: exija autenticação antes da consulta, conta de banco dedicada com leitura somente nas visões permitidas, conexão privada ao banco e transporte protegido. Injete os segredos fora do Git; não registre tokens, linhas de clientes nem o texto completo das consultas. Verifique essas condições com dados de teste antes de disponibilizar o serviço. As [regras de segurança](AI_AGENT_SECURITY.md) distinguem os controles do dashboard das permissões do serviço SQL.
