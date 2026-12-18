# Formulação e validação computacional

## Dimensionamento de check-in

Para cada passageiro i em ordem de chegada, aᵢ e dᵢ indicam instante desde 06h e duração de atendimento em segundos inteiros. Empates seguem o arquivo. Escolhe-se k inteiro entre 1 e 64 balcões idênticos. A faixa é um limite de software. Não há dados de ocupação inicial, prioridades, abandono, conexões, equipamentos, circulação, mudança de turno, incerteza ou interação com outros serviços.

Com disponibilidades fⱼ inicialmente nulas, tome o menor par (fⱼ, j). Início bᵢ = max(aᵢ, fⱼ), espera wᵢ = bᵢ − aᵢ e nova disponibilidade fⱼ = bᵢ + dᵢ. O algoritmo usa uma fila de prioridade mínima para obter o próximo balcão em O(log k). O P95 é o elemento de ordem ⌈95n/100⌉, contando a partir de um, após ordenar as esperas. Os percentis custam até O(n log n). A curva agrupa por chegada em intervalos fechados à esquerda de 900 s. Intervalos vazios geram lacunas. O limite exibido na curva é referência visual. Só o P95 de todos os passageiros determina viabilidade.

T = max(14400, maxⱼ fⱼ) segundos. Todos os balcões ficam abertos até T, mesmo após as 10h. Ocupação agregada = Σdᵢ/(kT). Com tarifa r em centavos por balcão-hora, custo C(k) = arredondar(kTr/3600) ao centavo, metade para cima. A operação usa inteiros antes do arredondamento. Hipótese ilustrativa de R$ 50/h por balcão constante, sem descontos, CAPEX ou outros custos.

Minimizar C entre alternativas executadas sob P95 ≤ 60L, com L em minutos. Desempate por P95 e depois k. Para pares viáveis, A domina B se custo e P95 de A são menores ou iguais aos de B, com pelo menos um menor. A fronteira usa apenas o conjunto avaliado. Se o conjunto viável for vazio, nenhuma escolha é retornada. O excesso individual é max(0, P95 − 60L) em segundos. A grade é adequada ao domínio pequeno. Enumerar parcialmente não prova mínimo em todo o domínio.

## Referências

Com um balcão e pares (0,60), (0,90), (90,30), as esperas são 0, 60 e 60 s. Média 40 s, P95 60 s, custo R$ 200,00. O limite de 1 min admite igualdade. Dois balcões dão espera zero.

A amostra de 659 passageiros é criada por [gerador local](../scripts/sample.py) com perfil arbitrário por quarto de hora, semente 427 e durações uniformes inteiras de 70 a 170 s. Nenhuma distribuição foi estimada de observações. A simulação usa a tabela pronta e nenhuma aleatoriedade adicional. A amostra pode ser usada livremente para ensaio. Com L = 10 min e tarifa padrão, obtiveram-se os seguintes valores.

Balcões | Média (min) | P95 (s) | Custo (R$) | Restrição
---|---:|---:|---:|---
6 | 6,15 | 883 | 1.210,75 | Excede em 283 s
7 | 2,26 | 407 | 1.412,54 | Atende
8 | 0,66 | 152 | 1.614,33 | Atende

No teste exaustivo de 1 a 64, sete balcões minimizam o custo viável para estes dados e hipóteses. A curva e o cartão de menor espera podem apontar para outro cenário. Não se infere segurança, capacidade real, conformidade ou ganho de produtividade.

## Evidências e critérios de repetição

- O ensaio da versão 0.8.0 passou em **67 testes Python da edição local, 1 ensaio Python PostgreSQL/PostGIS e 16 testes no Chrome**. A suíte local pula o teste corporativo quando o servidor opcional está ausente. A execução separada pelo script de ensaio confirmou o login por TLS, a migração e restauração de um projeto fictício, a indexação de feições em SRID 4326, o isolamento entre clientes, as permissões, a ordem de revisão/aceite e a impossibilidade de alteração da auditoria por membros comuns.
- Os testes da versão 0.8.0 exercitam os oito perfis sintéticos de intercâmbio, o histórico de observações e seu prazo de atualização, as diferenças positivas e negativas do protocolo pareado e a conferência de valores de referência. As tentativas com senha errada, arquivo cifrado alterado, cópia interrompida e migração inválida foram rejeitadas. A migração do banco local de esquema 3 para 4 preservou os registros anteriores de nove tabelas.
- A [medição de 0.8.0](benchmark-0.8.0.json) repetiu o ensaio de 659 passageiros e três cenários, com medianas de 0,316 s de relógio, 0,188 s de CPU, 64,2 MB residentes ao fim do cálculo e 135 kB de banco. Esses números medem o núcleo SQLite no ambiente de referência.

- A versão 0.7.0 passou em **58 testes Python e 14 no Chrome**. O [conjunto de engenharia](../tests/test_engineering_domains.py) confere corte e aterro no cruzamento do terreno com o eixo, o limite de CAPEX, a perda de carga por cálculo manual, balanço dos fluxos, ocupação ferroviária, previsão reservada e deslocamento de vértices IFC. Os [fluxos no Chrome](../tests/features.spec.ts) conferem os três novos estudos, a seleção do perfil longitudinal e o orçamento de avaliações do laboratório. A [importação no navegador](../tests/flow.spec.ts) converte horários com dois deslocamentos UTC, exporta os valores normalizados e conserva a referência original.
- A [medição do núcleo](benchmark-0.7.0.json) repetiu o ensaio de 659 passageiros e três cenários. As medianas foram 0,285 s de relógio, 0,156 s de CPU, 64,4 MB de memória residente e 119 kB de banco. O desempenho dos modelos rodoviário, ferroviário e hidráulico depende dos dados e fica fora desta medição.

- O ensaio da versão 0.6.0 de 17/12/2026 passou em **48 testes Python e 12 no Chrome**. A [suíte do pátio](../tests/test_apron_flow.py) confere custo por cálculo manual, reservas não simultâneas entre voos, limite de envergadura, direção de ligações, extremidades dos fechamentos, cruzamentos sem nó e seleção de um caminho alternativo. O [fluxo no Chrome](../tests/features.spec.ts) cobre o mapa, a lista de reservas, o relatório HTML, a largura disponível em 360 px e o diagnóstico de inviabilidade.
- A [medição de 0.6.0](benchmark-0.6.0.json) repetiu o ensaio do núcleo com 659 passageiros e três cenários de check-in. As medianas foram 0,337 s de relógio, 0,219 s de CPU, 64,6 MB de memória residente e 119 kB de banco. O ensaio de desempenho não inclui a circulação no pátio.

- O ensaio da versão 0.5.0 de 17/12/2026 passou em **43 testes Python e 11 no Chrome**. A sensibilidade global foi comparada a um modelo aditivo com contribuições conhecidas de 20% e 80% e a uma saída constante. O teste de dependência confere que o pareamento conserva as amostras marginais. Os reforços foram verificados em uma rede pequena com dois gargalos e um orçamento conhecido. O Chrome percorreu revisões de documentos com inserção de linha, o gráfico de Sobol e a associação de cenário por GUID em IFC.
- A [medição de 0.5.0](benchmark-0.5.0.json) usou a mesma base de 659 passageiros e três cenários. As medianas foram 0,250 s de relógio, 0,141 s de CPU, 64,6 MB residentes ao fim do cálculo e 119 kB de banco. A versão 0.5.0 mantém o esquema 3 e os experimentos salvos até a versão anterior seguem compatíveis.

- O ensaio da versão 0.4.0 de 17/12/2026 passou em **37 testes Python e 9 no Chrome**. Os ensaios novos incluem separação cronológica das coortes de calibração e validação, rejeição de observações sem referência, equivalência com escala robusta de referência, importação CSV com conversão dimensional, sobreposição GeoJSON e referência documental preservada após transferência. O navegador também conferiu o rascunho HTML do estudo.
- Uma instalação enxuta com apenas as dependências de `requirements-core.txt` passou nos dez testes do motor de check-in em `test_engine.py`. O banco foi copiado e comparado antes e depois da abertura da versão 0.4.0. Os registros e hashes coincidiram. O esquema SQLite permanece na versão 3.
- A [medição de 0.4.0](benchmark-0.4.0.json) repetiu o ensaio de 659 passageiros e três cenários. As medianas foram 0,256 s de relógio, 0,172 s de CPU, 64,5 MB de memória residente ao fim do cálculo e 119 kB de banco. O ensaio inclui o núcleo e exclui navegador, modelo 3D e trabalho humano.

- [Motor e dados](../tests/test_engine.py) cobrem cálculo manual, empate, limite exato, hora adicional, unidades, casos inválidos, rejeição de fórmulas, duplicação, formatos, isolamento, cache, restauração e relatório sem recalcular. A referência por ordenação confere o P95 nos 64 valores e compara saídas adicionais em tamanhos até 10.000 passageiros.
- [Conferência](../tests/test_review.py) cobre transições, divergências e comparação sintética. A ação **Verificar por testes** relê o original, confere SHA-256 e refaz os indicadores globais por busca linear com custo decimal. Exige igualdade exata no mesmo ambiente. Não confere cada ponto da curva nem valida premissas físicas.
- O ensaio da versão 0.3.0 de 17/12/2026 passou em 32 testes Python e 7 no Chrome. O [fluxo de projetos](../tests/flow.spec.ts) cobre criação, isolamento, sugestão de colunas, conversão de minutos, validação, grade, exportação e recusa de outra origem. O [fluxo de estudos](../tests/features.spec.ts) confere IFC, IDS, BCF, JSON externo, GeoJSON, evidências, triagem, revisão declarada, filas no terminal e ausência do Graphify no app. Os [testes dos temas](../tests/themes.spec.ts) conferem persistência, gráficos, símbolo e largura da janela em tela de 360 px.
- Os [testes de laboratório](../tests/test_lab.py) incluem cancelamento, retomada, amostragem, VPL por cálculo manual e fluxos máximos com corte conhecido. Os [testes de documentos](../tests/test_documents.py) cobrem filtro entre projetos, transições de revisão, P95 da sequência de filas, reprojeção e interferências IFC. Os [testes adicionais](../tests/test_extensions.py) comparam escala com enumeração, transferem projetos e releem BCF.
- Uma cópia do banco local anterior foi restaurada em destino novo. As tabelas preexistentes permaneceram idênticas na migração para o esquema 3. Um teste independente confirma que documentos antigos aparecem no índice e preservam os originais. O Graphify regenerou o grafo estrutural no ambiente de desenvolvimento e a consulta ao símbolo Store encontrou a classe e suas referências.
- Reproduzir com o original de mesmo hash, parâmetros, versões e ordem de linhas. Tolerância zero para indicadores armazenados no ambiente de referência. Comparar valores brutos do JSON antes de arredondar a exibição. Datas, IDs e origem do cache podem variar. Propagação e sensibilidade usam hipóteses sintéticas descritas em [Laboratório](LABORATORIO.md). Validação operacional e comparação com simuladores comerciais reais dependem de acesso.

## Linha de base computacional da versão 0.1

[Dados brutos](benchmark.json) de cinco repetições independentes, cada uma com banco vazio e novo processo de cálculo. A medição inclui abrir o banco, migrar, importar 9.822 bytes, calcular três cenários e consultar o estado. Pelo relógio monotônico, mediana de 0,37416 s. CPU acumulada de pai e filhos em mediana de 0,234375 s. Soma do conjunto residente ao fim do cálculo de 63.332.352 bytes em mediana, com possível dupla contagem de páginas. Banco de 65.536 bytes. Ambiente Windows build 26300, Intel Family 6 Model 186, 12 processadores lógicos, 16.849.256.448 bytes de RAM, Python 3.11.9. Não mede pico, navegador, abertura do instalador ou uso em repouso. Cache de disco e carga da máquina não foram controlados.

## Protocolo de avaliação posterior

Na [medição da versão 0.3.0](benchmark-0.3.0.json), o mesmo ensaio sintético de 659 passageiros e três cenários teve mediana de 0,334 s de relógio, 0,172 s de CPU, 64,5 MB de memória residente ao fim do cálculo e um banco de 119 kB. O ensaio mede o núcleo local. Tempos de trabalho humano, consumo do navegador e desempenho operacional seguem o protocolo abaixo.

1. Recrutar engenheiros autorizados, registrar papel, experiência, ferramenta usual, versões, hardware, dados, tempo de treinamento e consentimento. Neste ensaio computacional não participaram engenheiros.
2. Fixar a mesma base e tarifa, o mesmo conjunto de alternativas e o critério P95. Preparar também uma cópia com erros rotulados e um caso sem solução. Executar primeiro uma linha de base com a ferramenta usual em ensaio piloto. No estudo pareado alternar a ordem entre participantes e usar tarefas equivalentes para controlar aprendizado.
3. Cronometrar preparação até dados aceitos, comparação até decisão escrita e retrabalho. Registrar alternativas distintas, erros verdadeiros, falsos alertas, omissões, custo viável e diferença para referência exaustiva. Medir CPU, memória, disco e tempo. Repetir por outra pessoa usando somente o dossiê e a base autorizada.
4. Por participante calcular horas líquidas como diferença de minutos ativos totais dividida por 60, contabilizando revisão, correções e treinamento separadamente. Manter resultados negativos. Informar amostra, dispersão, incerteza e casos de divergência. Não há horas poupadas demonstradas.
5. Solicitar a profissional habilitado a revisão das hipóteses de serviço, disciplina de fila, janela, representatividade dos picos, tarifas, critérios de espera, normas aplicáveis e autorização dos dados. Calibrar com observações separadas de uma amostra de validação e estabelecer tolerâncias antes do ensaio.
