# Aceite de desenvolvimento com dados sintéticos

Versão 0.8.0, 17/12/2026.

O escopo solicitado nesta rodada exclui R106 (comparação de empacotadores) e R107 (instalação Windows em máquina limpa). A matriz original conserva os 123 identificadores, inclusive os temas e a identidade visual. Restam 121 itens no recorte de desenvolvimento. Os testes usam dados de exemplo, casos analíticos ou arquivos fictícios.

A matriz registra 111 itens testados em seu recorte documentado. Os dez itens abaixo têm recursos ou procedimentos sintéticos implementados e ensaiados, e permanecem em andamento frente ao critério original. O aceite da parte sintética permite avançar sem depender de dados internos. O resultado carece de validação operacional.

| ID | Entrega no recorte sintético | Evidência | Condição ainda necessária para o aceite original |
|---|---|---|---|
| R071 | Perfil de intercâmbio AviPLAN | teste do catálogo em tests/test_release_scope.py e fluxo no Chrome | Amostra autorizada do produto e equivalência de formato e métrica |
| R072 | Perfil de intercâmbio ArcPORT Terminal Module | teste do catálogo | Acesso e amostra autorizada |
| R073 | Perfil de intercâmbio AirTOP | teste do catálogo | Acesso e amostra autorizada |
| R074 | Perfil de intercâmbio AnyLogic | teste do catálogo | Acesso e amostra autorizada |
| R075 | Perfil de intercâmbio Arena | teste do catálogo | Acesso e amostra autorizada |
| R076 | Perfil de intercâmbio FlexSim | teste do catálogo | Acesso e amostra autorizada |
| R077 | Perfil de intercâmbio Plant Simulation | teste do catálogo | Acesso e amostra autorizada |
| R078 | Perfil de intercâmbio CAST | teste do catálogo | Acesso e amostra autorizada |
| R118 | Apuração pareada de tempos fictícios, com diferenças positivas e negativas | exemplo de ensaio pareado e tests/test_release_scope.py | Medição com participantes para declarar economia efetivamente observada |
| R120 | Conferência explícita de valores, tolerâncias e evidências sintéticas, com trilha de revisão | tests/test_release_scope.py, tests/test_corporate.py e controles de transição | Revisão profissional, requisitos normativos aplicáveis e validação operacional |

Os perfis de intercâmbio compartilham o contrato publicado pelo próprio InfraIntelligence. O cliente de cada fabricante continua dependente de acesso e documentação específicos.

## Limites dos ensaios de proteção e edição futura

O acervo PostgreSQL/PostGIS opcional permite publicar versões de projetos, consultar feições por projeto, restaurar cópias e registrar revisões e aprovações de usuários autenticados. A suíte utiliza um contêiner descartável, TLS com certificado de teste e papéis distintos. O pacote SQLite enviado ao acervo usa criptografia autenticada com frase-senha, e as feições espaciais ficam disponíveis para consultas de usuários autorizados. O banco local aberto para edição e o índice espacial permanecem legíveis pelos respectivos administradores. Políticas corporativas, gestão de chaves, proteção de discos, auditoria administrativa e implantação multiusuário exigem desenho e validação específicos do cliente.

Os [testes de engenharia](VALIDATION.md) mostram o que funciona com as hipóteses declaradas. A [matriz de entrega](ROADMAP.md) conserva a indicação dos bloqueios externos. As condições de distribuição ficam reservadas para quando o usuário autorizar o empacotamento.
