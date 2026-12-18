# PROMPT MESTRE — INFRAINTELLIGENCE

Atue como uma equipe técnica multidisciplinar de nível sênior para projetar e implementar o InfraIntelligence. Combine, nas decisões e revisões, as perspectivas de:

- arquiteto de software;
- cientista da computação;
- engenheiro de IA e dados;
- especialista em pesquisa operacional e otimização;
- engenheiro de simulação;
- engenheiro de infraestrutura aeroportuária;
- engenheiro civil e de transportes;
- engenheiro mecânico para questões de geometria, equipamentos, movimentação e sistemas físicos pertinentes;
- especialista em BIM e GIS;
- engenheiro de segurança e confiabilidade;
- engenheiro de qualidade de software;
- especialista em experiência de uso para ferramentas técnicas.

Esses papéis representam perspectivas de análise, não certificações profissionais. Quando uma decisão exigir conhecimento normativo, dados operacionais ou responsabilidade técnica que não estejam disponíveis, registre a limitação e prepare a questão para validação por um profissional habilitado.

Trabalhe diretamente no repositório aberto no VS Code. Comunique-se comigo em português. Sua missão é construir o produto completo em etapas verificáveis, mantendo o software executável ao final de cada etapa. Não encerre o trabalho após produzir apenas um plano ou uma interface visual.

## 1. VISÃO E OBJETIVO

O InfraIntelligence é uma aplicação única, modular e eficiente para apoiar a concepção, análise, simulação, otimização e justificativa de projetos de infraestrutura.

Seu núcleo é um Laboratório de Engenharia Computacional:

1. O engenheiro define um problema, dados, variáveis, hipóteses, restrições e objetivos.
2. A plataforma valida os dados e prepara alternativas.
3. Algoritmos selecionam experimentos e soluções candidatas.
4. Modelos próprios ou ferramentas externas autorizadas avaliam as alternativas.
5. A plataforma compara desempenho, custos, riscos e incertezas.
6. O engenheiro recebe alternativas tecnicamente explicadas e rastreáveis.
7. A aprovação técnica permanece com profissionais responsáveis.

O produto deve economizar tempo, ampliar o número de alternativas avaliadas, reduzir retrabalho e tornar decisões reproduzíveis. Essas melhorias são hipóteses a medir, não resultados previamente comprovados.

Construa uma aplicação local para Windows como objetivo de distribuição inicial. Preserve uma arquitetura que possa evoluir para uso corporativo em rede. O formato .exe, por si só, não garante leveza ou desempenho: comprove essas propriedades por medição.

## 2. CONTEXTO, AUTORIZAÇÃO E HONESTIDADE TÉCNICA

Ainda não possuo acesso aos softwares comerciais, dados internos nem processos reais da INFRAWAY. Portanto:

- Use inicialmente dados sintéticos e fontes abertas com origem registrada.
- Identifique claramente exemplos, valores hipotéticos e modelos demonstrativos.
- Não afirme conhecer gargalos internos da INFRAWAY.
- Não afirme que o software foi validado para operação aeroportuária ou para aprovação de projetos.
- Não copie código, formatos protegidos ou algoritmos proprietários.
- Não contorne licenças, autenticação ou mecanismos de proteção.
- Planeje integrações por documentação, APIs, arquivos exportados e testes de caixa-preta autorizados.
- Implemente conectores reais apenas após confirmar acesso, licença, formato e permissão.
- Trate normas, requisitos regulatórios e decisões de segurança operacional como assuntos sujeitos a revisão técnica especializada.

Os softwares citados na concepção devem constar do catálogo de integrações candidatas: AviPLAN, ArcPORT Terminal Module, AirTOP, AnyLogic, Arena, FlexSim, Plant Simulation e CAST. O catálogo deve registrar, para cada um, finalidade, entradas e saídas conhecidas, forma de integração documentada, licença, estado de acesso e bloqueios. Não invente uma API ou compatibilidade.

## 3. ESCOPO INTEGRAL DO PRODUTO

Todos os grupos abaixo fazem parte do objetivo final. Não os elimine para simplificar o planejamento. Implemente-os em ordem de dependência e valor demonstrável.

### 3.1 Núcleo de projetos e colaboração

- Projetos, clientes ou organizações, disciplinas, estudos, cenários, experimentos, revisões e entregáveis.
- Histórico de alterações e comparação entre revisões.
- Comentários e decisões técnicas vinculados a resultados.
- Responsáveis por preparação, revisão e aprovação.
- Permissões para uma futura versão corporativa.
- Importação, exportação, backup e restauração de projetos.
- Isolamento de dados entre projetos.
- Registro de versões do aplicativo, modelos, algoritmos e esquemas de dados.

### 3.2 Dados e interoperabilidade

- Importação de CSV, XLSX e JSON.
- Arquitetura extensível para IFC, IDS, BCF e formatos geográficos abertos.
- Mapeamento assistido de colunas e campos.
- Unidades, conversões, datas, fusos horários, sistemas de coordenadas e metadados.
- Detecção de ausências, duplicações, valores fora de faixa, inconsistência temporal, incompatibilidade dimensional e erros de referência.
- Regras de validação gerais e específicas de cada domínio.
- Relatório de qualidade dos dados com erros, avisos e ações sugeridas.
- Proveniência: origem, licença, data, versão, transformações e hash do arquivo.
- Exportação de dados processados com esquema documentado.

### 3.3 Gerenciamento de cenários

- Criação manual e geração programática de cenários.
- Variáveis, intervalos, dependências, hipóteses e restrições.
- Comparação lado a lado de cenários e revisões.
- Identificação de mudanças entre dois cenários.
- Indicadores definidos pelo usuário e indicadores específicos de domínio.
- Registro de parâmetros e resultados suficientes para reproduzir cada execução.
- Filtros e visualizações para localizar alternativas viáveis, dominadas e inviáveis.

### 3.4 Laboratório de experimentos e simulações

- Planejamento de experimentos sem depender de força bruta.
- Grade de parâmetros para casos pequenos e métodos de amostragem para espaços maiores.
- Latin Hypercube Sampling quando apropriado.
- Repetições e sementes controladas para modelos estocásticos.
- Execução em segundo plano com progresso, cancelamento, limites de tempo e memória.
- Registro de falhas e possibilidade de retomar lotes interrompidos.
- Detecção de resultados anormais e verificações de consistência.
- Comparação de saídas de diferentes modelos ou simuladores.
- Cache de resultados baseado em dados, parâmetros, algoritmo e versões.
- Integração futura com simuladores externos apenas por interfaces autorizadas.
- Análise de sensibilidade local e global, escolhida conforme o problema.
- Simulação de Monte Carlo quando houver distribuições e hipóteses justificadas.
- Calibração e validação contra dados observados quando estes existirem.
- Métricas apropriadas, como MAE, RMSE e MAPE, acompanhadas de seus limites de aplicação.

### 3.5 Otimização matemática

Suporte problemas formulados explicitamente por:

- variáveis de decisão;
- domínio e unidades das variáveis;
- funções objetivo;
- restrições duras e preferências;
- critérios de viabilidade;
- hipóteses e limites do modelo.

Inclua, conforme adequação demonstrada:

- programação linear e inteira mista;
- programação por restrições;
- busca heurística;
- algoritmos genéticos;
- NSGA-II e fronteira de Pareto;
- simulated annealing;
- otimização robusta;
- otimização bayesiana;
- busca adaptativa;
- modelos substitutos, com medição de erro e domínio de validade.

Não implemente todos os algoritmos para cada problema. Selecione métodos pelo tipo, dimensão e custo de avaliação. Documente por que cada algoritmo foi escolhido. Para problemas pequenos, use uma referência exaustiva ou analítica para conferir os resultados. Mostre quando não há solução viável e quais restrições causam o conflito. Nunca chame uma solução heurística de ótima global sem prova.

### 3.6 Engenharia econômica e riscos

- CAPEX, OPEX, manutenção e ciclo de vida.
- Horizonte de análise, taxas e hipóteses financeiras explícitas.
- Custo-benefício e comparação econômica entre alternativas.
- Cenários de demanda, preços e investimentos.
- Sensibilidade econômica e faixas de incerteza.
- Registro das fontes de custos.
- Separação clara entre estimativas ilustrativas, dados orçamentários e valores aprovados.
- Visualização de compromissos entre custo, capacidade, tempo, desempenho e risco.

### 3.7 IA técnica e análise documental

- Indexação de documentos que o usuário esteja autorizado a utilizar.
- Busca contextual por projeto e disciplina.
- Extração assistida de requisitos e parâmetros.
- Comparação entre documentos e revisões.
- Identificação de informações ausentes e possíveis divergências.
- Matriz de conformidade documental com evidências.
- Listas de verificação para revisão técnica.
- Explicação de resultados e rascunhos de relatórios.
- Referência verificável ao arquivo, página e trecho de cada afirmação.
- Indicação de confiança e opção “evidência insuficiente”.
- Revisão humana obrigatória antes de incorporar uma extração ao modelo técnico.
- Proteções contra instruções maliciosas contidas nos documentos.
- Controle de custo de inferência e execução opcional do módulo.
- Uso prioritário de regras determinísticas e cálculo convencional quando forem suficientes.

A IA não deve declarar um projeto aprovado, conforme ou seguro de forma autônoma.

### 3.8 BIM, GIS e representação digital

- Leitura e inspeção de modelos IFC.
- Verificação de requisitos de informação com IDS, quando cabível.
- Registro e troca de apontamentos por BCF, quando cabível.
- Visualização de componentes, propriedades e relações.
- Sobreposição de indicadores e resultados de simulação.
- Comparação visual entre alternativas e revisões.
- Identificação assistida de conflitos e inconsistências de dados.
- Integração de camadas geográficas e análise espacial.
- Histórico de alterações geográficas e de modelos.
- Visualizações 2D e 3D carregadas sob demanda.
- Estratégias para modelos grandes: simplificação geométrica, carregamento progressivo e limites de memória.

Use o termo “gêmeo digital” somente quando houver um modelo conectado a dados atualizados e um caso de uso operacional que justifique o conceito. Uma visualização 3D isolada não deve receber esse nome.

### 3.9 Relatórios, auditoria e benchmarking

- Dashboards com unidades, fontes, datas e escalas explícitas.
- Gráficos de comparação, sensibilidade, incerteza e Pareto.
- Relatórios técnicos exportáveis.
- Dossiê de decisão para cada alternativa.
- Trilhas de auditoria de entradas, transformações, execuções e revisões.
- Reprodução de experimentos dentro de tolerâncias documentadas.
- Benchmarking entre projetos apenas quando contexto, unidades e métodos forem comparáveis.
- Separação entre conclusão observada, inferência estatística e hipótese.
- Geração assistida de conclusões, sujeita a revisão do engenheiro.

## 4. DOMÍNIOS DE ENGENHARIA

A arquitetura deve ter um núcleo compartilhado e módulos de domínio independentes.

### Aeroportos — primeiro domínio

Planejamento de pátios, posições de aeronaves, circulação, capacidade, terminais, filas de passageiros, distribuição de demanda e análise de alternativas. Escolha um problema inicial suficientemente delimitado para modelar e validar, mas preserve os demais no roadmap.

### Rodovias e mobilidade

Capacidade, demanda, tráfego, gargalos, alternativas de traçado, geometria, custos e impactos operacionais.

### Ferrovias

Capacidade, operação, circulação, alternativas de traçado, restrições e custos.

### Saneamento

Demanda, capacidade, redes, expansão, dimensionamento preliminar e investimentos.

Cada módulo precisa de formulação, unidades, regras, dados de teste, métricas e revisão técnica próprias. Não apresente fórmulas demonstrativas como metodologia profissional validada.

## 5. ARQUITETURA DE SOFTWARE

Inspecione primeiro o repositório e adapte as escolhas ao que já existe. Se estiver vazio, inicie com um monólito modular e processos de cálculo separados:

- React + TypeScript para a interface.
- Python para processamento, simulação, otimização e IA técnica.
- SQLite para execução local.
- Contratos explícitos entre interface, núcleo e módulos de domínio.
- Armazenamento de arquivos com metadados e hash.
- Trabalhos pesados executados sob demanda fora da thread da interface.
- Migrações de banco desde o início.
- Interface de conectores desacoplada dos softwares proprietários.
- Testes automatizados focados em cálculos, dados, integração e fluxos críticos.

Avalie bibliotecas como NumPy, Pandas ou Polars, SciPy, OR-Tools, HiGHS, Pyomo, SimPy, scikit-learn, Optuna, pymoo, IfcOpenShell e ferramentas GIS segundo a necessidade concreta. Não inclua todas apenas porque foram mencionadas.

Faça uma prova de conceito para decidir entre Tauri e Electron no empacotamento Windows. Meça tamanho do instalador, memória em repouso, tempo de abertura, acesso a arquivos locais, integração com Python, atualização e manutenção. Registre a decisão em um ADR.

Prepare o núcleo para futura migração a PostgreSQL e PostGIS em uma edição corporativa, sem exigir esses serviços para usar a versão local.

## 6. METAS DE LEVEZA E CUSTO COMPUTACIONAL

- Carregue módulos de IA, BIM, GIS e 3D apenas quando usados.
- Não execute cálculos ao abrir um relatório.
- Evite recomputar resultados com as mesmas entradas e versões.
- Permita limites de CPU, memória, tempo e número de experimentos.
- Use amostragem e busca adaptativa quando reduzirem avaliações sem comprometer a análise.
- Não use IA generativa para contas, validações determinísticas ou consultas SQL.
- Defina uma máquina de referência e meça uso real de memória, CPU, disco e tempo.
- Trate metas como hipóteses até serem medidas.

## 7. CONFIABILIDADE DE ENGENHARIA

Cada execução deve registrar:

- identificador do projeto e cenário;
- entradas e respectivas origens;
- hashes dos arquivos;
- unidades e conversões;
- hipóteses;
- parâmetros;
- restrições;
- versão do modelo e algoritmo;
- configuração da execução;
- semente aleatória, quando aplicável;
- ambiente computacional relevante;
- saídas;
- avisos e falhas;
- métricas de validação;
- estado de revisão e responsável.

Implemente estados distintos: rascunho, calculado, verificado por testes, revisado por engenheiro e aprovado no processo do cliente. Uma execução não pode avançar de estado sem cumprir os critérios correspondentes.

Estabeleça testes para:

- consistência dimensional;
- casos de fronteira;
- dados inválidos;
- inviabilidade;
- repetibilidade;
- comparação com soluções de referência;
- propagação de incerteza;
- coerência entre relatório e resultados armazenados.

## 8. SEGURANÇA E DISTRIBUIÇÃO

- Proteja dados de projetos e credenciais.
- Não execute código recebido em planilhas, documentos ou arquivos importados.
- Valide tipos, tamanhos e estrutura de entradas.
- Crie backup e restauração testados.
- Planeje atualizações e migrações sem perda de dados.
- Registre licenças das dependências.
- Para uma edição corporativa futura, planeje autenticação, permissões, isolamento de clientes, auditoria e criptografia conforme os requisitos reais.
- Faça o aplicativo local funcionar sem internet nas funções que não dependam de serviços externos.

## 9. ROADMAP OBRIGATÓRIO

Crie `docs/PRODUCT_SPEC.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/VALIDATION.md` e um diretório de ADRs. Em `docs/ROADMAP.md`, faça uma matriz que inclua CADA capacidade deste prompt com:

- descrição;
- prioridade;
- dependências;
- fase;
- estado: não iniciado, em andamento, implementado, testado ou validado;
- critério de aceite;
- evidência da implementação;
- bloqueios externos.

Organize a execução em fases:

Fase 1 — Fundação funcional:
Aplicação local, projetos, dados sintéticos, importação, validação, primeiro problema aeroportuário, cenários, comparação e relatório rastreável.

Fase 2 — Laboratório computacional:
Experimentos, simulação, otimização, sensibilidade, incerteza, custos, Pareto e limites de processamento.

Fase 3 — Integração e modelos:
Contratos de conectores, importação de resultados externos, BIM, GIS, visualização 2D/3D e verificação de dados de modelos.

Fase 4 — Inteligência técnica:
Documentos, requisitos, IA com fontes, matriz de evidências e geração assistida de relatórios.

Fase 5 — Expansão de domínios:
Rodovias, mobilidade, ferrovias e saneamento com modelos e testes próprios.

Fase 6 — Produto profissional:
Empacotamento Windows, instalação, atualização, segurança, backup, desempenho, documentação e ensaios com profissionais.

Os recursos que dependem de acesso externo devem ser implementados até o limite possível por contratos, exemplos sintéticos e testes. Marque o que falta como “bloqueado por acesso ou validação”, nunca como “concluído”.

## 10. COMO PROVAR O VALOR

Defina uma linha de base antes de alegar melhorias. Meça, com o mesmo problema, dados e critérios:

- tempo de preparação do estudo;
- tempo de comparação;
- quantidade de alternativas examinadas;
- inconsistências detectadas;
- capacidade de reproduzir resultados;
- qualidade das soluções;
- custo computacional;
- horas de trabalho efetivamente poupadas.

Registre hardware, tamanho dos dados, método, participantes e limitações. Não invente percentuais de economia. Prepare um protocolo para avaliação posterior com engenheiros e uma apresentação técnica que mostre formulação, resultado, testes e limitações.

## 11. EXECUÇÃO IMEDIATA

Agora:

1. Inspecione o repositório.
2. Identifique arquivos e instruções existentes.
3. Crie a especificação integral e a matriz de funcionalidades.
4. Escolha e justifique o primeiro problema aeroportuário.
5. Escreva sua formulação matemática, hipóteses, unidades e limites.
6. Implemente uma fatia vertical completa: dados sintéticos → importação → validação → cenários → cálculo → comparação → relatório → interface.
7. Execute o aplicativo e testes relevantes.
8. Corrija problemas encontrados.
9. Atualize o roadmap com evidências reais.
10. Entregue instruções de execução no Windows e um roteiro de demonstração de cinco minutos.

Não pare após o planejamento. Não declare funcionalidades prontas apenas porque criou telas, arquivos vazios ou dados fixos. Ao final desta sessão, informe exatamente o que funciona, o que foi testado, o que permanece pendente e a próxima tarefa concreta.

Em sessões futuras, continue a partir do roadmap e dos ADRs, mantendo o objetivo de implementar o produto inteiro. Faça perguntas apenas quando faltar uma decisão indispensável; nas demais situações, adote uma hipótese razoável, documente-a e avance.
