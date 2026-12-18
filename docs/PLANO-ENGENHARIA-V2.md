# Plano de engenharia do InfraIntelligence

Diagnóstico da versão 0.8.0, em 17/12/2026, conforme o novo **Master Engineering Development Prompt**, seções 14 a 16. Proposta para discussão e aprovação do desenvolvedor. O plano complementa a [matriz de requisitos anterior](ROADMAP.md) e conserva seus identificadores e evidências. A implementação prosseguirá em incrementos verificáveis.

## 1. Diagnóstico do ambiente

| Item | Observação verificada |
|---|---|
| Sistema | Windows 11 Home Single Language, build 26300 |
| Processador | Intel Core i7-1355U, 10 núcleos físicos e 12 lógicos |
| Memória | Aproximadamente 15,7 GiB utilizáveis; 5,5 GiB livres no instante da inspeção |
| Disco C: | Aproximadamente 287 GiB livres |
| Ambiente de desenvolvimento | Python 3.11.9 em `.venv`, Node 24.14.0, npm 11.9.0; dependências Python consistentes segundo `pip check` |
| Aplicação | Versão 0.8.0; React/TypeScript/Vite, servidor Python em loopback, SQLite com quatro migrações |
| Ferramentas | Ruff, unittest, Playwright/Chrome, Graphify em ambiente de desenvolvimento separado |
| Distribuição | Protótipos Tauri e Electron existentes; `cargo`, `rustc` e `cl` indisponíveis no PATH examinado |
| Controle de versão | Repositório Git sem commit HEAD e com arquivos previamente adicionados ao índice; preservar o índice existente durante o diagnóstico |

### Reexecução dos testes no diagnóstico

| Verificação | Resultado |
|---|---|
| `python -m unittest discover -s tests` | 67 aprovados em 68 casos; 1 ensaio corporativo opcional ignorado por ausência de `INFRA_TEST_PG` |
| `ruff check --isolated infra tests` | Aprovado |
| `npm run build` | TypeScript e Vite aprovados; avisos de tamanho do chunk espacial e diretivas de módulo em Lucide |
| `npm test` | 16 testes Playwright/Chrome aprovados, incluindo identidade visual, os três temas, isolamento, estudos e relatórios |

### Cobertura funcional encontrada

| Módulo | Implementação existente | Trabalho a concluir para o novo prompt |
|---|---|---|
| A — Otimização | `infra/domains/airport.py`, `apron.py`, `staffing.py`, `networks.py`, `rail_timetable.py` e demais domínios. Enumeração, métodos matemáticos e meta-heurísticas específicos, comparação de alternativas, Pareto, sensibilidade e modelos robustos | Cadastro de problemas independentes do domínio por contrato tipado, variáveis, objetivos, restrições e unidade de cada termo; formulação, método, estado de convergência e limitações registrados em todas as execuções; testes de problemas inviáveis e limites de resolução |
| B — Simulação | `infra/lab.py`, `jobs.py`, `core.py`, modelos em `domains/`. Cenários, Monte Carlo, LHS, Sobol, lotes, cancelamento, retomada e resultados persistidos | Catálogo de modelos com identificação, versão e parâmetros, planejamento de experimentos e resultados comparáveis para diferentes modelos; unificar metadados, sementes, referências e critérios de anomalia; costurar busca adaptativa aos experimentos |
| C — IA | `infra/documents.py`, `evidence.py`, `triage.py`, `revisions.py`, `qualification.py`. Extração, indexação FTS, busca lexical e classificação por disciplina, evidências e revisão humana | Assistente contextual com respostas vinculadas a trechos e resultados de cálculo, síntese rastreável, identificação de lacunas, matriz documental e critérios de abstenção; adaptador de modelo de linguagem opcional se necessário, com teste de isolamento e de instruções maliciosas em documentos |
| D — Visualização | `src/Spatial.tsx`, `ApronPlan.tsx`, `RouteProfile.tsx`, estudos e observações. IFC/GeoJSON, atributos, sobreposições, revisão, conflitos e leituras sintéticas; carregamento sob demanda | Identificadores persistentes para alternativas, componentes e conflitos, histórico integrado de versões e indicadores; limites de malha e medição da liberação de recursos; adaptação de fontes externas autorizadas quando disponíveis |
| E — Economia | `infra/lab.py` já calcula custos operacionais, valores presentes, CAPEX e benefício anual sob hipóteses predefinidas, além de experimentos de sensibilidade | Fluxo de caixa explícito por período, investimentos e custos recorrentes, VPL incremental, TIR, payback simples e descontado, custo de ciclo de vida, risco, projeções, comparação e proveniência dos insumos econômicos |
| F — Validação | `infra/intake.py`, `qualification.py`, `issues.py`, `revisions.py`, `review.py`, estudos IFC/IDS e exportação BCF. Validação de importação e evidências, revisões e decisões externas declaradas | Catálogo versionado de regras parametrizadas entre domínios, unidades e dimensões, severidade, evidência de cada ocorrência, requisitos vinculados, correção e reavaliação; relatório consolidado sem aprovação técnica automática |
| Núcleo | Projetos, bases, execuções, eventos, arquivos de estudos, lotes, achados, relatórios HTML/JSON, backup cifrado e acervo corporativo opcional | Relações explícitas de procedência entre entradas, revisões, parâmetros, resultados, observações e relatórios; compatibilidade de esquemas, logs técnicos estruturados e trilha integrada visível por projeto |

A [delimitação do escopo sintético](RECORTE-SINTETICO.md) registra 111 itens testados entre os 121 requisitos da rodada anterior. Há dez itens com ensaios sintéticos, cujo aceite original dependia de acesso a fabricantes, medição com participantes ou validação profissional. O novo prompt acrescenta critérios técnicos e deve ser acompanhado por evidências específicas para cada entrega. O teste corporativo PostgreSQL/PostGIS foi documentado em execução separada na versão 0.8.0, com um servidor descartável. A edição local é operada por uma conta confiável; autorização multiusuário completa e criptografia do banco ativo exigem desenho próprio antes de uso com dados sensíveis.

## 2. Arquitetura recomendada

Evoluir o monólito modular da [arquitetura atual](ARCHITECTURE.md) e conservar as fronteiras existentes. A interface React consulta serviços locais pelo transporte HTTP JSON. Os serviços reutilizam o armazenamento transacional e despacham cálculos puros para processos limitados quando necessário. Os modelos, regras e conectores são registrados por identificador e versão, com carregamento somente quando selecionados. O relatório lê as referências das execuções finalizadas.

```mermaid
flowchart TD
    UI[React / TypeScript] --> API[API local]
    API --> CORE[Núcleo de projetos e rastreabilidade]
    CORE --> DB[(SQLite)]
    CORE --> IO[Importação e validação F]
    IO --> DOC[Evidências e assistente C]
    DOC --> OPT[Otimização A]
    OPT --> SIM[Experimentos B]
    SIM --> ECO[Economia E]
    SIM --> VIEW[Visualização D]
    ECO --> VIEW
    VIEW --> REP[Relatório comparativo]
    REP --> CORE
    OPT --> WORK[Processos sob demanda]
    SIM --> WORK
```

As etapas usam referências a registros do mesmo projeto, incluindo ID da revisão, versão do modelo, hash da entrada e parâmetros. Dependências manuais ficam declaradas. Uma mudança de entrada gera nova revisão; resultados antigos continuam consultáveis com a identidade original. Erros e cancelamentos recebem estado explícito, sem substituir um resultado válido anterior. Identidades são verificadas nas consultas e gravações. Em transações com vários registros, a finalização só ocorre após persistência íntegra. O catálogo inicial pode ser um mapa Python pequeno com contratos de entrada e saída, adotado primeiro pelo check-in e estendido quando outro modelo comprovar a reutilização.

### Decisões técnicas propostas

| Alternativa | Vantagem | Custo, risco ou condição | Recomendação |
|---|---|---|---|
| Preservar servidor local e interface existente | O fluxo de projetos já funciona e os testes HTTP cobrem o comportamento | Exige disciplinar contratos e erros externos ao framework | Adotar durante a evolução funcional |
| Migrar API para FastAPI/Pydantic | Validação declarativa e documentação de contratos | Conversão das rotas, dependências e regressões | Reavaliar com expansão efetiva da API e testes de compatibilidade |
| Desktop com Tauri | Reutiliza a interface web do protótipo | Toolchain e teste da janela, arquivos, ciclo de vida do Python e empacotamento pendentes | Preferência para futura avaliação de distribuição |
| Desktop com Electron | Protótipo medido e reutilização do frontend | Ensaio anterior consumiu cerca de 371 MiB de working set após 60 s, apenas cliente; comparação precisa das mesmas condições | Alternativa a comparar na etapa autorizada |
| Núcleo único SQLite | Inicialização e cópias locais simples, transações e menor manutenção | Escritas concorrentes intensivas podem exigir outra estratégia | Manter e formalizar migrações |
| PostgreSQL/PostGIS | Acervo espacial, papéis e consultas corporativas já ensaiados | Operação de servidor, autenticação e isolamento exigem validação corporativa | Preservar como opção futura |

As propostas mantêm os [ADRs 001](adr/001-nucleo.md) e [002](adr/002-windows.md) vigentes até aprovação de uma alteração. Sem decisão de distribuição nesta rodada. A migração eventual de desktop será fundamentada em medições equivalentes; o ensaio do Electron citado mediu uma janela cliente com o backend fora da amostra.

## 3. Estrutura de pastas

Preservar os diretórios atuais e criar arquivos especializados conforme os incrementos. A árvore indica os locais existentes e os limites recomendados de responsabilidade.

```text
infra/
  core.py, server.py, intake.py, 001.sql … 004.sql  # núcleo, API e persistência
  domains/                                          # motores especializados
  lab.py, jobs.py                                   # experimentos e execução
  documents.py, evidence.py, triage.py, revisions.py # processamento documental
  qualification.py, issues.py, review.py             # validação e revisão
  studies.py, report.py, study_report.py              # estudos e relatórios
  models.py                                         # proposto: catálogo/contrato computacional
  economics.py                                      # proposto: funções econômicas puras
  rules.py                                          # proposto: catálogo e avaliação de regras
src/
  main.tsx, model.ts                                 # aplicação e contratos de interface
  Studies.tsx, Laboratory.tsx, Evidence.tsx            # fluxos de engenharia existentes
  Spatial.tsx, ApronPlan.tsx, RouteProfile.tsx          # visualização sob demanda
  Theme.tsx, theme.css, infraway.png                   # identidade e temas
tests/                                              # testes de domínio, persistência e interface
examples/                                           # exemplos fictícios, hipóteses e referências
scripts/                                            # medições e ferramentas de desenvolvimento (Graphify)
docs/                                               # decisões, especificações e evidências
prototypes/                                         # avaliação futura de distribuição
```

Os nomes dos novos arquivos representam propostas sujeitas à revisão junto ao código do incremento. Criar migrações adicionais apenas quando necessário para persistir novos contratos. Desmembrar as telas grandes por funcionalidade durante alterações reais, mantendo as rotas e a compatibilidade de dados.

## 4. Tecnologias escolhidas e justificativas

- **React, Vite, TypeScript strict, Three.js:** já integram a aplicação; manter o Three.js em importação dinâmica. Preservar os temas Branco, Noturno e Dracula e a marca Infraway.
- **Python 3.11, NumPy, SciPy, DEAP e algoritmos especializados:** reutilizar os cálculos verificados e o HiGHS acessado via SciPy para problemas lineares ou inteiros compatíveis. Selecionar um método segundo formulação, tamanho, garantia de solução e orçamento. Avaliar OR-Tools quando restrições combinatórias demonstrarem necessidade; Pyomo quando a expressividade de modelagem justificar a camada adicional.
- **Simulação:** conservar a fila de eventos existente para os modelos atuais e as amostragens do laboratório. Avaliar SimPy em novas redes de eventos que requeiram gerenciamento mais rico de recursos. Modelos comerciais permanecem atrás de contratos de intercâmbio documentados e exemplos sintéticos, até haver formato ou interface autorizada.
- **Documentos:** SQLite FTS5, PyPDF e extração estruturada existentes. Implementar recuperação de evidência local com citação precisa, contexto mínimo e recusa fundamentada. A integração com LLM deve ser opcional, limitada às fontes permitidas pelo usuário e acompanhada de proveniência. A análise dos dados e cálculos continua determinística.
- **BIM/GIS:** IFC, IfcOpenShell, IDS/ifctester, BCF, GeoJSON, pyproj, Shapely e Three.js já atendem aos usos atuais. Considerar OpenLayers ou CesiumJS quando novos requisitos cartográficos e modelos grandes demonstrarem benefício. GeoPandas, Pandas e outras ferramentas entram mediante justificativa concreta.
- **Banco:** SQLite como fonte local de dados, migrações progressivas e relacionamento por projeto. Manter o acervo PostgreSQL/PostGIS opcional. Verificar limites, integridade e recuperação das transações.
- **Qualidade:** conservar unittest, Ruff, TypeScript strict e Playwright e ampliar suas verificações específicas conforme cada entrega. Introduzir pytest, Vitest, ESLint ou outras ferramentas se houver cobertura ou ergonomia adicional claramente identificável. Manter versões de dependências, revisar licenças e conservar Graphify exclusivamente no código e nas ferramentas de desenvolvimento.

## 5. Estratégia de baixo consumo computacional

- Interface sem dependência de solver ou modelo 3D no início. Separar estudos pesados e liberar as malhas e recursos de renderização ao sair da visualização. O build atual confirma um chunk espacial carregado dinamicamente (aproximadamente 554 kB minificado) e gera um aviso de tamanho a acompanhar.
- Processos de cálculo sob demanda, com limite de memória, duração, volume de entrada e número de avaliações. A máquina de referência oferece 12 CPUs lógicas, mas a memória disponível varia; iniciar com concorrência limitada e aumentar apenas com medições.
- Priorizar algoritmos exatos e eficientes quando a dimensão permitir, conservar os limites de solver e diferenciar ótimo provado, solução viável e execução incompleta. Usar sementes registradas e busca adaptativa apenas com critérios mensuráveis de parada.
- Reutilizar originais por referência e cache com a identidade completa da entrada; avaliar tamanho, invalidação e benefício. SQLite com índices e paginação de resultados, sem carregar todos os resultados ou modelos simultaneamente.
- Estabelecer ensaios comparáveis para inicialização, memória em repouso e pico, CPU total e duração do cálculo. Executar cinco ou mais repetições em ambiente identificado e registrar versão, hash da amostra, contagem, limites e dispersão. Medir servidor e navegador em ensaios separados e, futuramente, a árvore completa do desktop. Incluir pelo menos um modelo de otimização, simulação em lote, análise IFC e consulta documental. Comparar com a linha de base antes de impor metas definitivas.

A [medição de referência 0.8.0](benchmark-0.8.0.json), com cinco repetições de 659 passageiros e três alternativas, registra medianas de 0,31556 s de tempo, 0,1875 s de CPU, 64.184.320 bytes de memória residente ao final da execução e banco de 135.168 bytes. O script atual mede o núcleo sem servidor ou navegador. O tempo de abertura e o pico de memória da aplicação integral ainda precisam de uma medição equivalente. A futura medição de distribuição depende da autorização explícita do desenvolvedor.

O diagnóstico repetiu `python -m scripts.benchmark --output .local/diagnostico-engenharia-v2.json` com a mesma carga. As cinco amostras registraram medianas de 0,18915 s de tempo, 0,140625 s de CPU, 64.331.776 bytes de memória residente ao fim do cálculo e 135.168 bytes de banco. O arquivo JSON local guarda as amostras individuais. A variação entre rodadas é uma observação do ambiente de teste, sem inferência de melhoria de código.

## 6. Plano de implementação

Cada entrega deve incluir especificação breve, código estritamente necessário, teste de referência matemática, teste de integração quando aplicável, documentação de parâmetros e limites, e atualização das evidências de aceite. Organizar commits pequenos após estabelecer com o desenvolvedor a base inicial do repositório, cujo índice já contém alterações. Manter as APIs e migrações compatíveis e verificar a restauração de bancos antigos.

| Incremento | Entrega e critério de saída |
|---|---|
| 0 — Diagnóstico | Aprovação do plano; estabelecer uma referência versionada; repetir suíte local e medir inicialização e uso de recursos. |
| 1 — Núcleo e otimização | Contrato explícito para o problema de check-in existente, variável inteira, objetivos, restrições, parâmetros, algoritmo e critério de conclusão. Registro persistido e visualização da formulação e alternativas. Testes com referência analítica, inviabilidade, isolamento e compatibilidade. |
| 2 — Economia | Implementar fluxo por período, CAPEX/OPEX, benefícios, valor residual e horizonte; VPL, TIR, payback, LCC, comparação, projeções e risco. Vincular a avaliação a alternativas registradas. Casos analíticos com fluxo nulo, taxa zero, ausência ou ambiguidade de TIR e investimento sem recuperação. |
| 3 — Simulação | Catalogar modelos, unificar cenários e protocolos de execução, reutilizar jobs, Monte Carlo, LHS e DOE; incluir estatística, anomalias, busca adaptativa e reprodutibilidade. Recuperar experimentos interrompidos sem duplicar resultados. |
| 4 — Validação | Catálogo de regras por disciplina, unidade e versão, severidades, evidência e ciclo de correção; casos IFC/IDS/BCF e dados tabulares, com reavaliação rastreável. |
| 5 — IA e documentos | Fluxo contextual com referências, informações ausentes, comparação de revisões, explicação de cálculos e relatório em rascunho. Verificar cada citação e abstenção; dados importados são conteúdo de pesquisa. |
| 6 — Visualização integrada | Vincular indicadores econômicos, experimentos, alternativas, feições e conflitos ao mesmo projeto; comparar revisões e medir renderização sob demanda. |
| 7 — Expansão dos problemas | Cadastro tipado e resolução geral de problemas lineares/MILP e combinatórios, métodos heurísticos e robustos relevantes. Caso adicional de posições de aeronaves, referências independentes, estado de convergência e fronteira Pareto. Avaliar bibliotecas adicionais com evidência. |
| 8 — Integração final | Fluxo completo desde a importação até o relatório; verificar migrações, segurança, isolamento, reprodutibilidade, consistência matemática, performance e interface nos três temas. Registrar requisitos do novo prompt e evidências executadas. |

Os incrementos 1 e 2 foram entregues em Estudos e modelos, com o contrato `checkin-optimization/1` e a avaliação `economics/1` vinculada, incluindo formulação, restrições, enumeração completa, Pareto, fluxo de caixa, indicadores econômicos e risco. Veja [a validação dos contratos](VALIDATION.md). O incremento 3 integrou o laboratório ao problema registrado, com DOE, detecção de réplicas atípicas e refinamento adaptativo por novo lote LHS. Consulte [o laboratório](LABORATORIO.md). O incremento 4 acrescentou regras versionadas, dimensão, origem e revisão de correções, com vínculo de evidência e do resultado ao estudo de otimização. O incremento 5 entregou o assistente contextual de evidências com citação, recuperação local, abstenção e explicação de resultados persistidos. A distribuição Windows e o aceite operacional com dados reais ficam para as respectivas autorizações e disponibilidade; os testes de engenharia desta fase utilizarão casos analíticos e dados identificados como fictícios. Os conectores comerciais continuarão limitados a contratos efetivamente autorizados e verificáveis.

## 7. Riscos técnicos

| Risco | Tratamento e verificação |
|---|---|
| Conclusão matemática injustificada | Formulação, hipóteses e domínio explícitos; teste independente; informar inviabilidade, interrupção ou ótimo provado segundo o método; tolerâncias e fronteira documentadas. |
| Mistura de dados entre projetos ou revisões | Filtrar e validar chaves em cada operação; testar IDs cruzados, revisão obsoleta e relatório histórico. |
| Regressão de dados existentes | Migração transacional com ensaio de banco antigo, backup e teste de restauração; contratos compatíveis. |
| Crescimento da memória / travamento | Limites de importação e cálculo, monitoramento dos processos, lazy loading, teste de cancelamento e liberação de recursos. |
| Arquivos hostis e conteúdo documental enganoso | Validar tipo, tamanho, formato, origem e referências; importar como dados; nenhuma execução de código oriundo de arquivo. Testar fórmulas, documentos inválidos, arquivos compactados excessivos e tentativas de instrução no contexto recuperado. |
| Exposição de informações | Loopback, controle de origem, escopo por projeto e armazenamento de trabalho adequado ao risco; backup cifrado existente. Avaliar autorização e proteção do banco ativo antes de implantação sensível ou corporativa. |
| Cálculos econômicos ambíguos | Periodicidade, moeda, data-base, taxa, hipóteses e proveniência explícitas; tratar inexistência e multiplicidade de TIR, fluxos incompletos e ausência de payback; comparar sob horizonte e premissas comuns. |
| Incompatibilidade IFC/GIS | Conferir versão de formato, unidade, transformação e CRS; testar pequenas malhas e geometrias de referência; vincular elemento por identificador estável. |
| Integrações e normas externas | Acesso autorizado, documentação oficial, formatos de referência e teste comparativo; registrar restrição de disponibilidade e origem das evidências. |
| Crescimento de dependências e custo de distribuição | Revisar licenças, uso, compatibilidade e perfil antes de introduzir bibliotecas; avaliar Tauri e Electron futuramente em condições equivalentes. |
| Base Git sem HEAD | Estabelecer referência inicial com o desenvolvedor; conservar alterações e histórico de índice durante diagnóstico. |

## 8. Primeiro caso de uso funcional

Reutilizar o **Terminal Norte**, aeroporto fictício com 659 passageiros, gerado pela semente 427 em uma janela de quatro horas. O problema consiste em dimensionar recursos de check-in com uma fila FCFS e balcões idênticos.

- Variável de decisão `k`, número inteiro de balcões, selecionado em uma faixa declarada de 1 a 64.
- Objetivo primário, minimizar custo operacional; objetivo de comparação, reduzir o P95 de espera. Restrições de capacidade do software e P95 ≤ 600 s para a hipótese de dez minutos.
- Método inicial, simulação determinística com fila de prioridade e enumeração das alternativas do domínio. A prova de ótimo depende da cobertura integral da faixa; o resultado inicial cobre as alternativas 6, 7 e 8 e o teste exaustivo verifica 1 a 64.
- Entradas e hipóteses conforme a [formulação de referência](VALIDATION.md): chegadas, serviços em segundos, custo de R$ 50 por balcão-hora, ausência de mudança de turnos e outros custos.

| Balcões | P95 de espera | Custo do turno | Meta ilustrativa |
|---:|---:|---:|---|
| 6 | 883 s | R$ 1.210,75 | Excede em 283 s |
| 7 | 407 s | R$ 1.412,54 | Atende |
| 8 | 152 s | R$ 1.614,33 | Atende |

Esses valores são a referência já documentada para a mesma amostra. Sete balcões minimizam o custo viável na faixa avaliada exaustivamente, enquanto oito reduzem a espera em 255 s mediante R$ 201,79 adicionais. A interface apresenta ambas as alternativas viáveis na comparação de Pareto das três quantidades. O primeiro incremento deverá permitir configurar objetivo e restrição, consultar a formulação e identificar o método, dados, hipóteses, limites e resultados salvos.

Nas etapas seguintes, o mesmo projeto receberá documento fictício com a meta de serviço e revisão, validação de campos e unidades, recuperação da evidência com citação, experimentos de demanda, premissas econômicas com fluxo de caixa, visualização sobre feições de cenário e relatório comparativo com todos os vínculos. Os custos e a meta são ilustrativos. A escolha real exige calibração, critérios aplicáveis e análise profissional.

## 9. Critérios de aceitação do MVP

- Projeto local com múltiplas revisões, histórico navegável, arquivos identificados por hash, isolamento entre projetos e restauração de uma base anterior.
- Check-in configurável pela interface com variável, objetivos, restrições, hipótese, dados e método explícitos. Referência manual de três passageiros, comparação das 64 quantidades, caso de inviabilidade e Pareto reproduzível.
- Experimentos assíncronos com progresso, cancelamento, reprodução por semente/modelo/entrada, resultados comparáveis e tratamento de valores anormais.
- Economia com fluxo temporal, CAPEX/OPEX, VPL, TIR quando determinada, payback, LCC e risco; comparação reproduzível e classificação da origem dos valores. Testes de resultados analíticos e situações sem solução econômica bem definida.
- Documento com requisitos rastreáveis por fonte e revisão; resposta sem evidência suficiente registra a insuficiência; divergências e informações ausentes aparecem no relatório.
- Regras configuráveis com requisito, unidade, severidade e resultado; IFC/IDS/BCF quando aplicáveis; correção e reavaliação vinculadas. Validação computacional e decisões profissionais mantêm estados explícitos.
- Visualização de geometrias e dados abertos com vínculo aos resultados, comparação de versões e indicadores; carga sob demanda observável.
- Um relatório HTML/JSON do fluxo completo aponta para os registros versionados de todos os módulos. Reabertura reproduz os indicadores originais e informa dependências obsoletas após mudança de entrada.
- Testes automatizados existentes e novos critérios específicos executados, build TypeScript strict bem-sucedido, Ruff sem falhas, interface responsiva nos temas Branco, Noturno e Dracula, marca Infraway e estados de processamento/erro claros.
- Benchmark reproduzível identifica ambiente, carga de trabalho, tempo de inicialização, CPU, memória residente e de pico, duração das operações pesadas e tamanho dos dados; regressões são avaliadas em relação à linha de base medida.

**Decisão solicitada:** aprovar a arquitetura incremental e iniciar o incremento 1, formalizando o modelo de check-in existente e a identidade compartilhada das execuções. O prompt exige aprovação antes de mudanças estruturais significativas. A preparação de instaladores e executáveis fica reservada para uma etapa autorizada posteriormente.
