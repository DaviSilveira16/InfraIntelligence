# Arquitetura local e contratos v1

[Decisão do núcleo](adr/001-nucleo.md) e [distribuição](adr/002-windows.md). O navegador carrega a compilação Vite de React com TypeScript. O processo Python serve arquivos estáticos e HTTP em 127.0.0.1. Cada requisição usa sua conexão SQLite. Um processo de cálculo recebe entradas serializáveis e devolve indicadores. O navegador espera de forma assíncrona. O servidor aguarda cada resultado por até 15 s, inclusive tempo na fila. Esse prazo não mata a tarefa. A grade rápida suporta até 32 valores por requisição e 64 por base. A [fila de experimentos](../infra/jobs.py) processa separadamente lotes de até 1.024 avaliações e grava o progresso no esquema v2. A [migração](../infra/002.sql) acrescenta lotes, avaliações, comentários, estudos e revisões. Os estudos de arquivos executam em processos temporários com limite de 45 segundos e monitoramento de 800 MiB por processo. Consulte [Laboratório](LABORATORIO.md) para hipóteses e limites.

## Fronteiras

- [Interface](../src/main.tsx), [tipos](../src/model.ts) e [curvas](../src/Chart.tsx). A interface converte minutos e reais para exibição. Regras de decisão ficam no servidor.
- [HTTP](../infra/server.py) aceita JSON, confere Host e origem e limita o corpo. [Importador](../infra/intake.py) trata arquivos como dados, rejeita fórmulas XLSX, limita tamanho compactado e descompactado e não executa scripts. O HTML exportado escapa texto do usuário.
- [Núcleo](../infra/core.py) associa originais, registros normalizados, execuções e eventos. A chave de cache por projeto inclui SHA-256, esquema de passageiros, balcões, limite, tarifa e versões de modelo, algoritmo e app. Nova base ganha um ID. Comparação normalmente usa a última. A gravação do lote é transacional e recusa base obsoleta.
- [Domínio aeroportuário](../infra/domains/airport.py) não acessa disco, banco ou interface. [Verificação](../infra/review.py) usa uma referência independente. O rascunho é transitório. A simulação com os controles internos produz “Calculado”. A conferência de todos os indicadores globais permite “Verificado por testes”. Os estados “Revisado por engenheiro” e “Aprovado no processo do cliente” registram decisões externas declaradas. O registro exige conferência do cálculo, aceite de trecho com hash íntegro, responsáveis distintos e referência externa. A identidade e a validade do processo têm de ser verificadas fora da edição local.
- [Conectores](../infra/connectors.py) definem um leitor tipado e diferença de P95 em segundos. [Catálogo](INTEGRATIONS.md) descreve bloqueios. Sem drivers comerciais. Futuras extensões recebem esquemas versionados e execução sob demanda. Para IFC e GIS deverão informar entidades, unidades, transformações e referencial espacial. Documentos terão armazenamento separado, referências e revisão explícita antes de alimentar parâmetros.

## Contrato de importação e exportação

`passengers/1` exige exatamente três campos por linha. CSV UTF-8 com vírgula e cabeçalho, XLSX de uma aba ou JSON como `[{"id":"P01","chegada_s":0,"atendimento_s":105}]`. Ordem de colunas livre. ID único de até 48 letras, números, sublinhado ou hífen, convertido em texto. Chegada inteira de 0 a 14399 desde 06h local em ordem não decrescente. Serviço de 1 a 3600 s. Até 2.000.000 bytes e 10.000 registros. Horários representam uma janela abstrata de quatro horas, sem calendário. Datas de eventos em UTC ISO 8601, vistas no fuso local do navegador. O campo opcional mapping contém fields com os três nomes de entrada em ordem semântica e unit igual a s ou min. A origem é preservada e a conferência repete a conversão.

Rotas relativas a `/api/`. Erros de entrada retornam 400 com `error` e, quando aplicável, `issues`. Escritas retornam o estado atualizado. IDs inteiros positivos.

No modo de chegada `iso8601`, o mapeamento recebe `arrival` com esse valor e `start` com a data, 06:00:00 e o deslocamento UTC da janela. As células de chegada são texto ISO 8601 com segundos e fuso explícito. A ordenação e a faixa de quatro horas usam segundos decorridos. O original fica armazenado e o dossiê inclui a referência UTC em `time_anchor`. A unidade do mapeamento vale para a duração do atendimento.

Método | Rota | Contrato
---|---|---
GET | state?pid=1 | Projeto, lista de projetos, base, versões, execuções, melhor ID, fronteira e histórico. did opcional seleciona outra base do mesmo projeto
POST | project | name, client e author textuais
POST | load | pid com sample verdadeiro, ou pid, filename, file em base64, origin, license, limit em minutos inteiros de 1 a 240 e rate de 1 a 10.000.000 centavos por hora
POST | columns | name e file em base64. Retorna três colunas e sugestões conservadoras de mapeamento e unidade. A importação requer confirmação
POST | run | pid, did, desks e names em listas pareadas de 1 a 32 itens
POST | verify | pid, did e rid da execução
GET | data?pid=1&did=1 | JSON processado em linhas posicionais [id textual, chegada_s, atendimento_s]
GET | report?pid=1&did=1 | HTML independente com indicadores e instantâneos
GET | json?pid=1&did=1 | Dossiê com project, dataset, runs, best e frontier. Cada run liga cenário e execução em 1:1
POST | job | Criar lote com pid, did, método e parâmetros de infra/lab.py. Retorna ID
POST | job-plan | Valida o mesmo desenho do lote e retorna contagem, estratos e referência de grade antes de executar
GET | jobs?pid=1 | Listar lotes. id seleciona detalhes com configuração, réplicas e resumo
POST | action | Cancelar ou retomar com pid, jid e action igual a cancel ou resume
POST | observation | Registrar leitura fictícia com pid, did, rid, synthetic, passengers, p95_seconds e captured opcional
GET | observations?pid=1&did=1&rid=1 | Últimas 30 leituras e desatualização por cenário
POST | note | Anotar execução com pid, did, rid, kind, author, text
POST | study | Criar estudo com pid, kind, title, source e params ou file em base64
GET | studies?pid=1 | Listar estudos. id seleciona instantâneo e decisões
GET | studies?pid=1&id=1&format=html | Rascunho HTML do estudo baseado no instantâneo e nas revisões persistidas
POST | revision | Compara estudos de mesmo tipo no projeto indicado por pid. previous e current identificam as revisões. Retorna diferenças de origem, parâmetros e conteúdo documental
POST | finding | Registrar revisão de linha com pid, sid, item, author, decision e reason
GET | bcf?pid=1&id=1 | Exportar tópicos BCF das revisões de IFC
GET | evidence | Matriz por projeto. q, discipline, mode e page filtram os resultados
GET | original | Download do documento após conferência do hash, com pid e id
POST | triage | Busca opcional por semelhança textual local, com pid, enabled, discipline e limit
POST | record | Decisão externa com pid, did, rid, sid, item, target, signer, reference e confirmed

O dossiê inclui unidades e transformações. Em result, mean, maximum, p95, violation e end estão em segundos. utilization é fração e cost está em centavos. series contém 16 grupos consecutivos com n e estatísticas da espera. seed nula significa cálculo determinístico. A semente do gerador está na procedência do exemplo. O original é necessário para repetir o estudo. O dossiê por si só não restaura o banco.

## Persistência, ameaças e evolução

A [migração 4](../infra/004.sql) acrescenta leituras sintéticas vinculadas às execuções. A publicação de backups usa um destino novo somente após a conferência integral. A opção cifrada protege o conteúdo da cópia com AES-GCM e frase-senha. Consulte [o protótipo corporativo](CORPORATIVO.md) para o acervo opcional PostgreSQL/PostGIS e a prova de papéis, TLS e transferência de versões.

Migrações por user_version. A [migração 3](../infra/003.sql) indexa trechos existentes com SQLite FTS5 e mantém o índice nas inserções e remoções de documentos. Recusar versão desconhecida. Antes de nova migração, copiar e verificar o banco, executar alteração transacional em cópia, comparar contagens, hashes e amostras, ensaiar retorno ao binário e banco anteriores. A ferramenta [backup](../infra/backup.py) recusa sobrescrita. A trilha local pode ser modificada por quem tem acesso ao banco. Hash detecta divergência do original frente ao registro, sem provar autoria.

O modelo local pressupõe um único usuário confiável. Outros processos locais podem acessar a API. O seletor lista os projetos da conta. A separação lógica por projeto não é autorização multiusuário. Sem armazenamento de credenciais. Não expor na rede. Antes do uso corporativo, separar repositórios SQL do serviço, mapear inteiros para chaves por organização, vincular identidade, projeto e papéis em cada requisição, usar transações e políticas de linha no PostgreSQL, geometrias com SRID no PostGIS, armazenamento cifrado e segregado de objetos, cofre para segredos, transporte protegido, logs imutáveis e testes de acesso cruzado. Confirmar requisitos com os clientes.
