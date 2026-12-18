# Matriz de entrega

A especificação incorpora o [pedido integral](BRIEF.md). Referência em 17/12/2026. P0 identifica a fundação ou um controle essencial, P1 a próxima evolução e P2 a expansão condicionada às dependências. Estado testado indica apenas o recorte descrito e a evidência indicada. Nenhum módulo recebeu validação operacional. O traço indica ausência de evidência ou de bloqueio externo conhecido. Caminhos de código partem da raiz e documentos desta pasta.

**Recorte atual** • R106 e R107 permanecem adiados a pedido do usuário. O alvo de desenvolvimento contém 121 itens. A [matriz de aceite sintético](RECORTE-SINTETICO.md) reúne as entregas que ainda dependem de acesso comercial ou validação humana para satisfazer integralmente o critério original.

## Fase 1 — Fundação funcional

ID | Descrição | Prioridade | Dependências | Fase | Estado | Critério de aceite | Evidência | Bloqueios externos
---|---|---|---|---|---|---|---|---
R001 | Local Windows e operação offline | P0 | Python e Node | 1 | testado | Abrir estudo pelo CMD com recursos locais | iniciar.cmd, tests/flow.spec.ts | —
R002 | Projeto, organização, autor e seleção | P0 | Banco | 1 | testado | Criar dois projetos e alternar sem misturar bases | tests/flow.spec.ts | —
R003 | Disciplinas, estudos e entregáveis múltiplos | P0 | Projeto | 1 | testado | Versionar mais de um estudo e entrega por disciplina | src/Studies.tsx e tests/features.spec.ts, estudos de múltiplas disciplinas, seleção e filtros | —
R004 | Histórico de importação e execução | P0 | Projeto | 1 | testado | Manter eventos e consultar uma base anterior | tests/test_engine.py, src/main.tsx | —
R005 | Revisões e comparação de mudanças | P0 | Histórico | 1 | testado | Exibir diferenças de dados, hipóteses e resultados entre versões | src/Comparison.tsx e infra/revisions.py, comparação de bases, proveniência, parâmetros e alterações entre estudos no Chrome | —
R006 | Comentários e decisões técnicas | P1 | Execução | 1 | testado | Manter autoria, contexto e data no resultado | infra/studies.py, tests/test_lab.py | —
R007 | Preparação, revisão e aprovação | P0 | Identidade | 1 | testado | Identificar três responsáveis e barrar transições indevidas | tests/test_documents.py, testes PostgreSQL de papéis distintos e decisões em sequência; processo real pendente | bloqueado por acesso ou validação — Processo do cliente
R008 | Cinco estados de execução | P0 | Conferência | 1 | testado | Rascunho, calculado, verificado, revisado e aprovado com evidências | tests/test_documents.py, cinco estados com portas de evidência e registro declarado | bloqueado por acesso ou validação — Responsáveis e aprovação
R009 | Importar e exportar projetos individuais | P1 | Esquema | 1 | testado | Reabrir pacote com todos os arquivos e referências | infra/transfer.py, tests/test_extensions.py | —
R010 | Isolamento lógico por projeto | P0 | Banco | 1 | testado | Recusar base de outro projeto e segregar cache | tests/test_engine.py | —
R011 | Versões de app, modelo, algoritmo e esquema | P0 | Execução | 1 | testado | Exportar versões com cada registro | infra/core.py, tests/test_engine.py | —
R012 | Banco SQLite e migração inicial | P0 | Python | 1 | testado | Criar versão 1 em banco novo e ler após reabertura | infra/001.sql, tests/test_engine.py | —
R013 | Amostra sintética de passageiros | P0 | Gerador | 1 | testado | Recriar mesma sequência com semente 427 | scripts/sample.py, examples/terminal.csv | —
R014 | Importação CSV, XLSX e JSON | P0 | Esquema | 1 | testado | Ler mesmas linhas e rejeitar tipos incorretos | tests/test_engine.py | —
R015 | Mapeamento assistido de colunas e campos | P0 | Importação | 1 | testado | Sugerir aliases e unidade pelo cabeçalho, permitir confirmação e conferir conversão | infra/intake.py e tests/flow.spec.ts | —
R016 | Unidades e compatibilidade dimensional | P0 | Contrato | 1 | testado | Rejeitar minutos em coluna de segundos e converter meta | tests/test_engine.py | —
R017 | Datas, fusos, coordenadas e metadados | P0 | Esquema | 1 | testado | Preservar UTC, fuso original, SRID e transformações | infra/intake.py, tests/flow.spec.ts, UTC e fuso explícito no início da janela, normalização por instante, UTM e WGS84 | —
R018 | Ausências, duplicações, faixas e ordem temporal | P0 | Importação | 1 | testado | Identificar registros e orientar correção | tests/test_engine.py, tests/flow.spec.ts | —
R019 | Erros de referência e regras gerais e por domínio | P0 | Importação | 1 | testado | Validar relações entre tabelas e entidades | tests/test_engineering_domains.py, referências de trechos e estações, árvore hidráulica, eixos comparáveis, nós e recursos do pátio | —
R020 | Relatório de qualidade e ações | P0 | Validação | 1 | testado | Mostrar erros, avisos e permitir reenvio sem perda | tests/flow.spec.ts, infra/intake.py | —
R021 | Proveniência, licença, datas, versões, hash e transformações | P0 | Arquivos | 1 | testado | Recuperar metadados e conferir original | infra/core.py, infra/backup.py | —
R022 | Dados processados com esquema documentado | P0 | Importação | 1 | testado | Baixar JSON posicional definido em contrato | tests/flow.spec.ts confere linhas exportadas após importar minutos e horários ISO 8601 | —
R023 | Cenários manuais e geração por grade | P0 | Modelo | 1 | testado | Calcular um valor ou intervalo sem duplicatas | tests/flow.spec.ts, tests/test_engine.py | —
R024 | Variáveis, intervalos, dependências e hipóteses | P0 | Cenários | 1 | testado | Declarar também relações entre variáveis | infra/lab.py e tests/test_lab.py, dependência entre chegada e duração com hipóteses e marginais explícitas | —
R025 | Comparação por cenário e indicadores de domínio | P0 | Resultados | 1 | testado | Exibir balcões, espera, custo, ocupação e meta | tests/flow.spec.ts | —
R026 | Indicadores personalizados | P1 | Contrato dimensional | 1 | testado | Criar indicador sem executar código externo | infra/extensions.py, tests/test_extensions.py, razão e meta | —
R027 | Filtros de viabilidade, dominância e fronteira | P0 | Comparação | 1 | testado | Localizar dominados e inviáveis por restrição | tests/test_engine.py, src/main.tsx | —
R028 | Check-in, filas e distribuição de chegadas | P0 | Dados | 1 | testado | Reproduzir referência e coortes de 15 minutos | tests/test_engine.py | —
R029 | Formulação, objetivos, domínio, unidades e restrições duras | P0 | Hipóteses | 1 | testado | Resolver caso manual, igualdade e falta de solução | VALIDATION.md, tests/test_engine.py | —
R030 | Dashboard com unidades, fonte, data e escala | P0 | Resultados | 1 | testado | Exibir gráfico e tabela rastreáveis à base | src/Chart.tsx, tests/flow.spec.ts | —
R031 | Relatório HTML e dossiê JSON por execução | P0 | Resultados | 1 | testado | Conferir custo e hash armazenados sem repetir cálculo | infra/report.py, tests/test_engine.py | —
R032 | Trilha de entradas, execução, validação e ambiente | P0 | Banco | 1 | testado | Rastrear projeto, base, parâmetros, avisos, saídas e responsável | infra/core.py, tests/test_review.py | —
R033 | Reprodução com tolerâncias explícitas | P0 | Dossiê e original | 1 | testado | Repetir indicadores com igualdade exata | VALIDATION.md, tests/test_engine.py | —
R034 | Testes de fronteira, inconsistência, inviabilidade e integração | P0 | Modelo | 1 | testado | Executar suíte automatizada sem falhas | tests/ | —
R035 | Contratos entre React, Python e domínio | P0 | Arquitetura | 1 | testado | Aplicar fluxo HTTP real com persistência | src/model.ts, infra/server.py, tests/flow.spec.ts | —
R036 | Especificação, ADRs, matriz, instruções e apresentação ao vivo | P0 | Estudo | 1 | testado | Documentar modelo, evidências, limites e roteiro de cinco minutos | tests/test_release_scope.py confere a matriz e os links locais dos materiais exigidos | —
R122 | Temas Branco, Noturno e Dracula | P0 | Navegador local | 1 | testado | Escolher tema e confirmar persistência e legibilidade em tela estreita | tests/themes.spec.ts | —
R123 | Símbolo INFRAWAY e favicon | P0 | Imagem da marca | 1 | testado | Exibir cópia local da imagem publicada pela INFRAWAY | README.md e tests/themes.spec.ts | —

## Fase 2 — Laboratório computacional

ID | Descrição | Prioridade | Dependências | Fase | Estado | Critério de aceite | Evidência | Bloqueios externos
---|---|---|---|---|---|---|---|---
R037 | Planejamento econômico de experimentos e amostragem | P1 | Domínio | 2 | testado | Comparar avaliações e cobertura com grade pequena | infra/lab.py e tests/features.spec.ts, previsão de avaliações e comparação da cobertura marginal LHS com cruzamento completo | —
R038 | Latin Hypercube Sampling | P1 | Intervalos | 2 | testado | Cobrir cada estrato e fixar semente | tests/test_lab.py, test_uncertainty | —
R039 | Repetições e sementes estocásticas | P1 | Distribuições | 2 | testado | Reproduzir réplicas e dispersão com sementes registradas | infra/lab.py, tests/test_lab.py | —
R040 | Processo separado e execução sob demanda | P1 | Python | 2 | testado | Manter interface independente da simulação | infra/server.py, tests/flow.spec.ts | —
R041 | Progresso, cancelamento e retomada | P1 | Fila persistente | 2 | testado | Interromper lote e continuar apenas itens ausentes | infra/jobs.py, tests/test_lab.py, test_restart e test_cancel | —
R042 | Limites de CPU, memória, tempo e experimentos | P1 | Processos | 2 | testado | Aplicar cotas configuráveis e comprovar interrupção | infra/jobs.py e tests/test_lab.py, prazos e amostragem de RSS conferidos, teto de avaliações e controle de CPU médio. Cotas rígidas do SO permanecem fora do recorte | —
R043 | Falhas, resultados anormais e consistência | P1 | Execução | 2 | testado | Guardar entradas e causa de cada falha e detectar anomalias | infra/jobs.py e tests/test_lab.py, verificação de consistência da avaliação, origem e posição da falha | —
R044 | Cache por dados, parâmetros, algoritmo e versões | P1 | Hash | 2 | testado | Reusar resultado idêntico e invalidar após mudança | tests/test_engine.py | —
R045 | Sensibilidade local e global | P1 | Amostras | 2 | testado | Comparar perturbações e efeitos globais com referência | infra/lab.py, sensibilidade local e índices globais de Jansen com caso aditivo de referência | —
R046 | Monte Carlo e propagação de incerteza | P1 | Distribuições justificadas | 2 | testado | Reproduzir quantis e verificar caso de variância conhecida | tests/test_lab.py, distribuição triangular, estratos marginais preservados e propagação em referência analítica sintética | bloqueado por acesso ou validação — Dados ou hipóteses revisadas
R047 | Calibração e validação com dados observados | P1 | Série autorizada | 2 | testado | Separar treino e teste e publicar erros | tests/test_documents.py e tests/features.spec.ts, ajuste de medianas e erros de espera em coorte posterior com dados sintéticos | bloqueado por acesso ou validação — Amostra operacional
R048 | MAE, RMSE e MAPE | P1 | Observações | 2 | testado | Testar valores nulos ou zero e indicar limites de uso | infra/lab.py, tests/test_lab.py | —
R049 | Seleção de algoritmo por custo e dimensão | P1 | Formulação | 2 | testado | Explicar aplicação da grade e critérios para trocar método | tests/test_engineering_domains.py, seleção por objetivo entre MILP, enumeração exata e NSGA-II sob orçamento | —
R050 | Enumeração, conflito e solução de referência | P1 | Fila | 2 | testado | Comparar 64 opções e indicar excesso sem solução | tests/test_engine.py | —
R051 | Preferências e múltiplos objetivos | P1 | Formulação | 2 | testado | Separar restrição obrigatória de preferência | infra/domains/staffing.py, tests/test_extensions.py | —
R052 | Programação linear e inteira mista | P1 | Modelo linear | 2 | testado | Conferir primal, integralidade e limites com enumeração | infra/domains/staffing.py, HiGHS e referência exaustiva | —
R053 | Programação por restrições | P1 | Domínio discreto | 2 | testado | Conferir caso de escala e identificar conflito | infra/domains/staffing.py, poda por restrição de fila | —
R054 | Busca heurística e adaptativa | P1 | Orçamento de avaliações | 2 | testado | Comparar convergência e custo sem alegar otimalidade | tests/test_extensions.py, comparação por orçamento, tempo, objetivo e frente exata | —
R055 | Algoritmos genéticos e NSGA-II | P1 | População e sementes | 2 | testado | Comparar aproximação multiobjetivo com frente conhecida | tests/test_extensions.py, comparação NSGA-II com cobertura da frente enumerada no recorte de escalas | —
R056 | Fronteira custo e espera | P1 | Resultados | 2 | testado | Identificar conjunto não dominado viável | tests/test_engine.py | —
R057 | Simulated annealing | P1 | Vizinhança | 2 | testado | Registrar temperatura, semente e diferença da referência | infra/domains/staffing.py, tests/test_extensions.py | —
R058 | Otimização robusta | P1 | Incerteza | 2 | testado | Medir viabilidade sob perturbações controladas | infra/domains/staffing.py, equipe comum a perfis de demanda, pior fila acumulada e verificação exaustiva | —
R059 | Otimização bayesiana | P1 | Avaliação cara | 2 | testado | Medir redução de chamadas e qualidade sob orçamento fixo | tests/test_extensions.py, comparação bayesiana com orçamento fixo e distância à referência exata em caso pequeno | —
R060 | Modelos substitutos | P1 | Amostras | 2 | testado | Medir erro fora da amostra e bloquear extrapolação | tests/test_engineering_domains.py, modelo substituto auditado em escalas reservadas e domínio inteiro verificado | —
R061 | OPEX ilustrativo e comparação de alternativas | P1 | Tarifa | 2 | testado | Calcular horas excedentes e arredondar centavos | tests/test_engine.py | —
R062 | CAPEX, manutenção, ciclo de vida, horizonte e taxas | P1 | Fluxo de caixa | 2 | testado | Conferir valor presente com referência manual | infra/lab.py e referência manual em tests/test_lab.py | —
R063 | Custo-benefício, demanda, preços e investimentos | P1 | Modelo econômico | 2 | testado | Reproduzir cenários e documentar premissas | src/Laboratory.tsx e tests/test_lab.py, VPL fixo em benefícios e variação de demanda, preço anual e CAPEX | —
R064 | Fontes de custos e situação orçamentária | P1 | Proveniência | 2 | testado | Distinguir ilustrativo, orçamento e aprovado | src/Laboratory.tsx e tests/test_lab.py, três classes declaradas e referência obrigatória | bloqueado por acesso ou validação — Orçamentos e autorizações
R065 | Sensibilidade econômica, riscos e faixas de incerteza | P1 | Distribuições | 2 | testado | Comparar capacidade, tempo, custo e risco por cenário | tests/test_lab.py, variação isolada e amostragem de preços e investimento com percentis de custo e risco | —
R066 | Gráficos de Pareto, sensibilidade e incerteza | P1 | Experimentos | 2 | testado | Conferir pontos, efeitos e bandas com valores exportados | src/Laboratory.tsx e tests/features.spec.ts, gráfico global por fator, mais dispersão, custo e Pareto | —
R067 | Capacidade de terminais e distribuição de demanda | P1 | Filas | 2 | testado | Testar fluxos, capacidade e gargalos entre serviços | infra/domains/terminal.py e tests/test_documents.py, filas sequenciais e P95 acumulado | bloqueado por acesso ou validação — Dados e revisão aeroportuária

## Fase 3 — Integração e modelos

ID | Descrição | Prioridade | Dependências | Fase | Estado | Critério de aceite | Evidência | Bloqueios externos
---|---|---|---|---|---|---|---|---
R068 | Contrato desacoplado e comparação entre modelos | P1 | Métrica comum | 3 | testado | Rejeitar base diferente e medir diferença sintética | infra/connectors.py, tests/test_review.py | —
R069 | Importar resultados de simuladores autorizados | P1 | Contrato | 3 | testado | Confirmar fontes, unidade, versão e equivalência de métricas | infra/connectors.py e tests/test_review.py, JSON e CSV infra-metrics/1, unidades, população, janela e cenário | bloqueado por acesso ou validação — Exportações autorizadas
R070 | Catálogo de integrações candidatas | P1 | Pesquisa documental | 3 | testado | Registrar finalidade, entradas, saídas, licença, acesso e lacunas | docs/INTEGRATIONS.md, catálogo dos oito perfis e testes de intercâmbio sintético | —
R071 | Conector AviPLAN | P2 | Contrato | 3 | em andamento | Testar arquivo ou interface documentada com caso sintético | infra/connectors.py, perfil de CSV normalizado identificado como sintético e tests/test_release_scope.py; adaptador nativo pendente | bloqueado por acesso ou validação — Licença, acesso, formato e permissão
R072 | Conector ArcPORT Terminal Module | P2 | Contrato | 3 | em andamento | Testar arquivo ou interface documentada com caso sintético | infra/connectors.py, perfil de CSV normalizado identificado como sintético e tests/test_release_scope.py; adaptador nativo pendente | bloqueado por acesso ou validação — Licença, acesso, formato e permissão
R073 | Conector AirTOP | P2 | Contrato | 3 | em andamento | Testar arquivo ou interface documentada com caso sintético | infra/connectors.py, perfil de CSV normalizado identificado como sintético e tests/test_release_scope.py; adaptador nativo pendente | bloqueado por acesso ou validação — Licença, acesso, formato e permissão
R074 | Conector AnyLogic | P2 | Contrato | 3 | em andamento | Testar arquivo ou interface documentada com caso sintético | infra/connectors.py, perfil de CSV normalizado identificado como sintético e tests/test_release_scope.py; adaptador nativo pendente | bloqueado por acesso ou validação — Licença, acesso, formato e permissão
R075 | Conector Arena | P2 | Contrato | 3 | em andamento | Testar arquivo ou interface documentada com caso sintético | infra/connectors.py, perfil de CSV normalizado identificado como sintético e tests/test_release_scope.py; adaptador nativo pendente | bloqueado por acesso ou validação — Licença, acesso, formato e permissão
R076 | Conector FlexSim | P2 | Contrato | 3 | em andamento | Testar arquivo ou interface documentada com caso sintético | infra/connectors.py, perfil de CSV normalizado identificado como sintético e tests/test_release_scope.py; adaptador nativo pendente | bloqueado por acesso ou validação — Licença, acesso, formato e permissão
R077 | Conector Plant Simulation | P2 | Contrato | 3 | em andamento | Testar arquivo ou interface documentada com caso sintético | infra/connectors.py, perfil de CSV normalizado identificado como sintético e tests/test_release_scope.py; adaptador nativo pendente | bloqueado por acesso ou validação — Licença, acesso, formato e permissão
R078 | Conector CAST | P2 | Contrato | 3 | em andamento | Testar arquivo ou interface documentada com caso sintético | infra/connectors.py, perfil de CSV normalizado identificado como sintético e tests/test_release_scope.py; adaptador nativo pendente | bloqueado por acesso ou validação — Licença, acesso, formato e permissão
R079 | IFC, componentes, propriedades e relações | P2 | Adaptadores de arquivo | 3 | testado | Inspecionar modelo e rastrear propriedades | infra/evidence.py, tests/features.spec.ts, IFC4 e propriedades | —
R080 | IDS e requisitos de informação | P2 | IFC | 3 | testado | Relatar requisitos atendidos e ausentes com evidências | examples/parede.ids, scripts/verify_windows.py | —
R081 | BCF e apontamentos | P2 | IFC | 3 | testado | Exportar e reler referência ao elemento | infra/issues.py, tests/test_extensions.py, GUID na descrição | —
R082 | Camadas GIS, formatos abertos e análise espacial | P2 | CRS | 3 | testado | Reprojetar camada e verificar distâncias conhecidas | tests/test_documents.py, centroide UTM, métricas WGS84 e interseções 2D | —
R083 | Visualização 2D e 3D sob demanda | P2 | Modelos | 3 | testado | Medir tempo de carga e conferir escala | src/Spatial.tsx, src/Studies.tsx, tests/features.spec.ts | —
R084 | Sobreposição de indicadores e simulação | P2 | Identificadores | 3 | testado | Associar resultado ao componente correto | tests/features.spec.ts, associação GeoJSON e sobreposição IFC por GUID com base, cenário e meta rastreáveis | —
R085 | Histórico espacial e comparação visual de alternativas e revisões | P2 | Versões | 3 | testado | Destacar mudanças entre duas geometrias | tests/features.spec.ts, sobreposição GIS na mesma escala e diferenças por ID, com comparação IFC por GUID no aplicativo | —
R086 | Conflitos e inconsistências de modelos | P2 | Regras | 3 | testado | Detectar colisão de referência e propriedade inválida | tests/test_documents.py, caixas IFC de recorte, validade geométrica e IDS | —
R087 | Simplificação, carga progressiva e orçamento de memória | P2 | Visualizador | 3 | testado | Abrir modelo grande respeitando cota e erro geométrico | infra/evidence.py e tests/test_engineering_domains.py, cota de malha, simplificação com deslocamento de vértices medido e carga por lotes | —
R088 | Pátios, posições e circulação de aeronaves | P2 | Geometria | 3 | testado | Conferir posições, percursos, reboque, fechamentos e reservas sem sobreposição em malha sintética | infra/domains/apron_flow.py, tests/test_apron_flow.py, mapa e linha do tempo em tests/features.spec.ts | bloqueado por acesso ou validação — Dados físicos, normas e profissional habilitado
R089 | Modelo conectado a dados operacionais atualizados | P2 | Telemetria autorizada | 3 | testado | Justificar uso, latência e tratamento de desatualização | infra/observations.py, src/ObservationMonitor.tsx e tests/test_release_scope.py, atualização sintética e detecção de desatualização | bloqueado por acesso ou validação — Fonte operacional e caso de uso

## Fase 4 — Inteligência técnica

ID | Descrição | Prioridade | Dependências | Fase | Estado | Critério de aceite | Evidência | Bloqueios externos
---|---|---|---|---|---|---|---|---
R090 | Documentos autorizados e índice por projeto e disciplina | P2 | Permissões | 4 | testado | Testar busca contextual sem vazamento de projeto | infra/003.sql e tests/test_documents.py, índice FTS5 com filtros e isolamento por projeto | bloqueado por acesso ou validação — Acervo autorizado
R091 | Extração assistida de requisitos e parâmetros | P2 | Índice | 4 | testado | Sugerir candidatos e manter original imutável | tests/test_documents.py e tests/features.spec.ts, requisitos candidatos e fonte íntegra | —
R092 | Diferenças entre versões e documentos | P2 | Índice | 4 | testado | Apontar alterações, lacunas e divergências sem inventar fatos | infra/revisions.py e tests/features.spec.ts, alinhamento por conteúdo e localização em ambas as versões, com triagem opcional | —
R093 | Matriz documental e listas de revisão | P2 | Requisitos | 4 | testado | Ligar requisito, evidência, pendência e revisor | src/Evidence.tsx e tests/test_documents.py, matriz com aceites, pendências e trilha | —
R094 | Arquivo, página, trecho, confiança e evidência insuficiente | P2 | Extração | 4 | testado | Reabrir fonte exata e abster-se sem suporte | tests/test_documents.py, página, linha, hash, categoria de confiança e abstenção explícita | —
R095 | Revisão humana obrigatória antes de incorporar extrações | P0 | Identidade | 4 | testado | Bloquear uso automático e registrar aceite | tests/test_documents.py e tests/features.spec.ts, duração informada com confirmação e evidência aceita no fluxo do terminal | bloqueado por acesso ou validação — Responsável habilitado
R096 | Proteção contra instruções maliciosas | P0 | Leitor isolado | 4 | testado | Testar documentos adversários sem executar ordens | tests/features.spec.ts, exibição inerte de texto adversário e extração por regras | —
R097 | IA opcional, sob demanda e com teto de custo | P2 | Medição | 4 | testado | Respeitar execução opcional e cotas locais com evidência referenciável | tests/test_documents.py, TF-IDF sob demanda, cota de trechos, pares, caracteres, memória e tempo | —
R098 | Cálculo, validações e SQL determinísticos | P1 | Motor | 4 | testado | Operar sem serviços de IA | infra/, tests/test_engine.py | —
R099 | Explicação, conclusões e rascunhos de relatórios | P1 | Evidências | 4 | testado | Separar observação, hipótese e inferência e exigir revisão | infra/study_report.py e tests/features.spec.ts, relatório HTML autônomo de estudo com hipóteses, resultados, rastreabilidade e revisões | —
R100 | Vedação de aprovação autônoma | P0 | Revisão | 4 | testado | Recusar declaração automática de conformidade, segurança ou aprovação | tests/test_documents.py, indicação humana e evidência externa obrigatórias | —

## Fase 5 — Expansão de domínios

ID | Descrição | Prioridade | Dependências | Fase | Estado | Critério de aceite | Evidência | Bloqueios externos
---|---|---|---|---|---|---|---|---
R101 | Rodovias e mobilidade, tráfego, capacidade, demanda e gargalos | P2 | Núcleo | 5 | testado | Formulação, unidades, regras, dados, testes, métricas e revisão próprios | infra/domains/networks.py, fluxo máximo, fila por duração, seleção de reforços e demanda por capacidade em traçados | bloqueado por acesso ou validação — Especialistas e dados
R102 | Traçado viário, geometria, custos e impactos operacionais | P2 | GIS e economia | 5 | testado | Comparar alternativas e sensibilidade com referência | infra/domains/routes.py e tests/test_engineering_domains.py, geometria, limites, escavação e aterro, valor presente e comparação de alternativas | bloqueado por acesso ou validação — Projeto autorizado
R103 | Ferrovias, operação, circulação, traçado, restrições, capacidade e custo | P2 | Núcleo | 5 | testado | Formulação, unidades, regras, dados, testes, métricas e revisão próprios | infra/domains/rail_timetable.py e tests/test_engineering_domains.py, comparação de grades, ocupação de via e plataformas, atrasos e metas | bloqueado por acesso ou validação — Especialistas e dados
R104 | Saneamento, redes, demanda, dimensionamento, capacidade, expansão e investimento | P2 | Núcleo | 5 | testado | Formulação, unidades, regras, dados, testes, métricas e revisão próprios | infra/domains/hydraulics.py e tests/test_engineering_domains.py, rede ramificada, verificação de perda de carga e expansão discreta | bloqueado por acesso ou validação — Especialistas e dados
R105 | Benchmarking entre projetos | P2 | Metadados e permissões | 5 | testado | Bloquear comparação sem contexto, unidades e métodos compatíveis | infra/extensions.py, tests/test_extensions.py, exige mesmo arquivo e parâmetros | bloqueado por acesso ou validação — comparação operacional entre empresas

## Fase 6 — Produto profissional

ID | Descrição | Prioridade | Dependências | Fase | Estado | Critério de aceite | Evidência | Bloqueios externos
---|---|---|---|---|---|---|---|---
R106 | PoC Tauri e Electron e ADR de escolha | P1 | Build Windows | 6 | adiado | Medir instalador, memória, abertura, arquivos, Python, atualização e manutenção | Etapa de distribuição fora do recorte atual por solicitação do usuário. ADR preservado. | Adiado pelo usuário
R107 | Instalação Windows e funcionamento sem rede | P2 | Empacotador | 6 | adiado | Instalar em máquina limpa e executar sem ambiente de desenvolvimento | Instalação em máquina limpa e executável fora do recorte atual por solicitação do usuário. | Adiado pelo usuário
R108 | Atualização e migração sem perda | P1 | Pacote e backup | 6 | testado | Simular interrupção, restaurar e comparar hashes | migração 004, backup atômico, rollback e restauração conferidos em tests/test_release_scope.py | —
R109 | Backup e restauração completos | P0 | SQLite | 6 | testado | Restaurar banco idêntico e recusar sobrescrita | infra/backup.py, tests/test_engine.py | —
R110 | Tipos, tamanhos e conteúdo inerte | P0 | Entrada | 6 | testado | Recusar fórmula, extensão indevida e excesso de tamanho | infra/intake.py, tests/test_engine.py | —
R111 | Proteção local de dados e credenciais | P0 | Modelo de ameaças | 6 | testado | Testar privacidade do armazenamento e segredos | origem local, backup AES-GCM com frase-senha, detecção de alteração e falha sem publicar destino. Banco ativo sujeito à proteção do sistema operacional | —
R112 | Licenças e avisos de dependências | P1 | Lockfiles | 6 | testado | Manter inventário e conferir redistribuição | scripts/licenses.mjs e tests/test_release_scope.py, inventário das versões fixadas e dependências do protótipo | bloqueado por acesso ou validação — Análise de redistribuição
R113 | PostgreSQL, PostGIS e edição em rede | P2 | Camada de persistência | 6 | testado | Executar testes de paridade e migração de projetos | infra/corporate.py e ensaio PostgreSQL/PostGIS, migração de cópias, índices espaciais e restauração | bloqueado por acesso ou validação — Ambiente corporativo
R114 | Autenticação, permissões, isolamento entre clientes, auditoria e criptografia | P0 | Infraestrutura corporativa | 6 | testado | Testar papéis, acesso cruzado, rotação e trilha imutável | infra/corporate.sql e tests/test_corporate.py, TLS, login, RLS, papéis, auditoria e pacote cifrado no protótipo | bloqueado por acesso ou validação — Políticas do cliente
R115 | Módulos pesados opcionais | P1 | Perfis de carga | 6 | testado | Medir inicialização sem IA, BIM, GIS e 3D | setup.cmd --core, núcleo com 10 testes em ambiente sem módulos de solver, IFC e GIS | —
R116 | Linha de base de CPU, disco, RAM e tempo | P1 | Máquina identificada | 6 | testado | Repetir ensaio do núcleo registrando hardware, dados e métodos | scripts/benchmark.py, benchmark.json | —
R117 | Protocolo de avaliação pareada | P1 | Estudo comparável | 6 | testado | Fixar critérios, participantes, método, dados e limitações | infra/pilot.py e tests/test_release_scope.py, protocolo pareado com as duas ordens de execução | —
R118 | Tempo de preparação, comparação e horas líquidas poupadas | P2 | Protocolo | 6 | em andamento | Medir tempos ativos pareados e retrabalho | src/Studies.tsx, infra/pilot.py e teste de apuração pareada fictícia, incluindo diferença negativa | bloqueado por acesso ou validação — Participantes e ferramenta usual
R119 | Alternativas examinadas, erros, reprodução, qualidade e custo computacional | P1 | Protocolo | 6 | testado | Comparar os mesmos casos com a linha de base humana | infra/pilot.py e ensaio sintético, contagem de alternativas, erros, reprodução e custo frente à referência | bloqueado por acesso ou validação — Participantes
R120 | Validação profissional, regulatória e de segurança | P0 | Estudo calibrado | 6 | em andamento | Obter revisão independente documentada e registrar limites | infra/qualification.py, workflow de revisão e tests/test_release_scope.py, tolerâncias e evidências sintéticas | bloqueado por acesso ou validação — Responsáveis, normas e dados reais
R121 | Graphify local para o repositório | P1 | Ambiente isolado | 6 | testado | Gerar e consultar grafo dos fontes fora da aplicação | graphify.cmd, scripts/graph.py, consultas na CLI e ausência no app verificada em tests/features.spec.ts | —
