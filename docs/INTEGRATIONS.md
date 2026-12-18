# Inventário de integrações candidatas

Levantamento documental em 17/12/2026. As entradas e saídas são conceitos de estudo. Formatos, permissões e versões locais precisam de confirmação individual. Para todas as linhas, o bloqueio inclui ausência de licença confirmada, acesso autorizado, arquivos de referência e validação de caixa-preta. Nenhum conector comercial está habilitado.

Produto e fonte | Finalidade | Entrada conceitual | Saída conhecida | Integração documentada ou lacuna | Licença e acesso | Bloqueio específico
---|---|---|---|---|---|---
[AviPLAN](https://www.transoftsolutions.com/emea/aviation/software/airport-design-operations/aviplan/) | Manobras no lado ar | Aeronave e geometria | Análise e animação de manobra | Exportação numérica a confirmar | Sem licença confirmada ou acesso | Edição e parâmetros geométricos
[ArcPORT Terminal Module](https://astasoft.com.my/products/arcport) | Fluxos no terminal | Layout e processos | Avaliação de passageiros e bagagens | Interface a confirmar, referência secundária | Sem licença confirmada ou acesso | Identificar edição, suporte e documentação do fabricante
[AirTOP](https://www.transoftsolutions.com/latam/aviation/software/airport-airspace-fast-time-simulation/airtop-overview/) | Simulação acelerada | Operações e cenários | Desempenho simulado | Intercâmbio a confirmar | Sem licença confirmada ou acesso | Módulo e definição dos indicadores
[AnyLogic](https://www.anylogic.help/online/anylogic/connectivity/export-excel.html) | Experimentos de simulação | Modelo e parâmetros | Dados da base do modelo | Exportação manual para Excel documentada | Sem licença confirmada ou acesso | Layout de cada modelo
[Arena](https://www.rockwellautomation.com/en-us/products/software/arena-simulation/buying-options.html) | Processos em fluxogramas | Modelo e recursos | Resultados de experimentos | Modelo de objetos citado pelo fabricante, contrato a confirmar | Sem licença confirmada ou acesso | Edição e termos de automação
[FlexSim](https://docs.flexsim.com/en/19.1/GettingData/AdvancedDataGathering/RunningExperiments/RunningExperiments.html) | Experimentos e otimização | Cenários e variáveis | Tabela de resultados | CSV do otimizador documentado na versão 19.1 | Sem licença confirmada ou acesso | Versão instalada e escopo da exportação
[Plant Simulation](https://www.siemens.com/en-us/products/tecnomatix/plant-simulation-software/) | Linhas e operações | Instalações e processos | Análises de simulação | Transferência de resultados a confirmar | Sem licença confirmada ou acesso | Esquema e edição
[CAST](https://arc.de/cast-simulation-software/cast-terminal-simulation/) | Fluxo em terminais | Layout e demanda | Análise de passageiros | Intercâmbio a confirmar | Sem licença confirmada ou acesso | Módulo, métricas e versão

## Critério de abertura

Registrar autorização, licença e versão, obter amostra exportada pelo responsável e documentar campos, unidades, horizonte, população e definição do percentil. Testar cenários controlados e alterações de uma variável, comparar com referência e documentar tolerâncias e perdas semânticas. Os leitores aceitam formatos normalizados. Adaptadores para formatos específicos desses produtos dependem das amostras autorizadas.

## Intercâmbio CSV local

O [exemplo sintético](../examples/metricas-externas.csv) reúne métricas de dois cenários do Terminal Norte. Em **Resultado externo**, selecione a mesma base de passageiros e importe o CSV como arquivo autorizado. Os limites são 192 métricas e 2 MB. O leitor exige o hash da base, a presença de cada quantidade de balcões entre as execuções locais e valores finitos. Cada combinação de balcões e métrica aparece uma vez por arquivo. Declare a origem, versão e autorização do arquivo no estudo.

Campo | Valores
---|---
schema | infra-metrics/1
source e version | Sistema, modelo ou equipe de origem e versão declarada
dataset_sha256 | Hash da base da comparação
desks | Número inteiro de balcões da execução local
metric | wait_p95_nearest_rank, wait_mean ou wait_max
unit e value | s ou min e valor numérico não negativo, com ponto decimal
window_s e population | 14400 e arrivals. Passageiros que chegaram na janela desde 06h, mesmo quando atendidos após 10h

A diferença é a métrica externa convertida para segundos menos o mesmo indicador local. O P95 usa a posição ⌈0,95 n⌉ e a espera vai da chegada ao início do serviço. O JSON anterior continua disponível para um cenário e um P95.

## Ensaio de intercâmbio dos oito perfis

Em **Resultado externo**, escolha um dos oito ensaios sintéticos. O aplicativo cria um CSV do contrato comum, vincula as primeiras equipes calculadas na base selecionada e introduz uma diferença fictícia de 13 s no P95 de cada equipe. A leitura confere formato, unidades, hash, cenário, identidade do perfil e versão declarada. O CSV de teste e o resultado ficam no dossiê do estudo. Isso exercita o intercâmbio local com casos reproduzíveis. A geração de arquivo nativo ou chamada de API de cada fabricante exige acesso e permissão específicos.
