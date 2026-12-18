# InfraIntelligence

Laboratório local de engenharia para Windows. A versão 0.8.0 inclui circulação no pátio, comparação de traçados, grades ferroviárias, pressão em redes ramificadas, experimentos, estudos IFC e GeoJSON e análise documental. Os exemplos são fictícios. Uso exploratório sujeito a revisão profissional.

## Versão de desenvolvimento 0.8.0

Abra a aplicação pelo comando `.\iniciar.cmd`. O banco padrão fica em `.local\infra.sqlite`. Use `INFRA_DB` com um caminho absoluto para selecionar outro banco. Faça backup antes de migrar de versão.

O empacotamento Windows fica adiado durante o desenvolvimento. Os artefatos antigos em release correspondem a uma versão anterior.

O [aceite do recorte de 121 itens](docs/RECORTE-SINTETICO.md) detalha os ensaios que usam dados sintéticos e as condições que ainda dependem de fornecedores ou de validação humana.

## Recursos adicionais

- [Experimentos, modelos, exemplos e interpretação](docs/LABORATORIO.md)
- Escolha **Branco**, **Noturno** ou **Dracula** no controle de tema. O navegador guarda a escolha. O símbolo incorporado ao app foi obtido do [site da INFRAWAY](https://infraway.com.br/wp-content/uploads/2024/03/cropped-favicon-infraway-192x192.png).
- Graphify é uma ferramenta de desenvolvimento independente. No repositório, execute `.\graphify.cmd` para gerar o grafo dos fontes em `graphify-out`. Consulte com `.\graphify.cmd explain Store`. A primeira execução prepara o ambiente separado.
- Para transferir um projeto entre bancos locais confiáveis, use `.\.venv\Scripts\python.exe -m infra.transfer export .local\projeto.sqlite --project 1`. O arquivo exportado contém um único projeto, com ID 1. Para importar como um novo projeto, use `.\.venv\Scripts\python.exe -m infra.transfer import .local\projeto.sqlite`. As chaves são remapeadas, o histórico textual conserva os IDs de origem e os lotes ativos ficam interrompidos.

## Executar no Windows

No PowerShell, abra a pasta do projeto. Versões usadas nos testes incluem Python 3.11.9 disponível como `python`, Node.js 24.14 e npm 11.9. A primeira instalação baixa dependências. Chrome é necessário para o teste automatizado da interface.

```powershell
.\setup.cmd
.\iniciar.cmd
```

A segunda linha abre [o aplicativo local](http://127.0.0.1:8765) e mantém o servidor no terminal. Nas próximas vezes basta abrir **iniciar.cmd**. Encerre com Ctrl+C no terminal. Se a porta estiver ocupada, verifique se o aplicativo já está aberto ou defina `$env:INFRA_PORT='8766'` antes de iniciar. Depois da instalação, a interface, a importação, o cálculo e os relatórios funcionam sem internet. O projeto inicial abre automaticamente. Selecione os demais em **Projeto atual**.

Em uma instalação nova, use `.\setup.cmd --core` se precisar somente do núcleo. Ele inclui check-in, fluxo do terminal, experimentos, importação de planilhas e análise documental. Para habilitar os solvers avançados, redes, IFC, IDS, BCF e GIS, rode `.\setup.cmd` no mesmo ambiente. A trilha completa de testes usa todos os módulos.

## Conferir

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
npm.cmd run build
npm.cmd test
.\.venv\Scripts\python.exe -m scripts.benchmark
```

O Playwright usa Chrome em modo invisível, porta 18765 e um banco isolado em `.local`. A última linha grava a medição da versão atual em `.local`. Após editar React, gere novamente o build. Após editar Python, reinicie o servidor.

O protótipo de acervo corporativo é opcional. Com Docker em execução, instale `requirements-corporate.txt` e execute `.\scripts\verify_corporate.ps1`. O ensaio abre um PostgreSQL/PostGIS descartável em loopback, usa identidades fictícias e verifica TLS, transferência, isolamento e auditoria. Consulte [o desenho corporativo](docs/CORPORATIVO.md).

## Preservar ou restaurar os projetos

O arquivo `.local\infra.sqlite` contém todos os projetos e originais. Mantenha a pasta e cópias em local privado. Banco e relatórios locais ficam sem criptografia própria. Não carregue informações sigilosas neste protótipo. A restauração verifica estrutura, integridade e hashes e exige um destino novo. Use apenas cópia própria confiável. Exemplo com o aplicativo fechado e nomes de arquivo livres, mantendo o original intacto.

Para proteger uma cópia com uma frase-senha, use `.\.venv\Scripts\python.exe -m infra.backup seal .local\copia-protegida.inf`. O comando solicita a frase-senha no terminal. Para recuperar, aponte `INFRA_DB` para um destino novo e execute `.\.venv\Scripts\python.exe -m infra.backup unseal .local\copia-protegida.inf`. O limite atual é 128 MiB por cópia. Uma senha perdida impede a recuperação.

```powershell
.\.venv\Scripts\python.exe -m infra.backup backup .local\copia-01.bak
$env:INFRA_DB="$PWD\.local\restaurado-01.sqlite"
.\.venv\Scripts\python.exe -m infra.backup restore .local\copia-01.bak
.\iniciar.cmd
```

Para voltar ao banco original, feche o aplicativo e abra outro terminal. Faça cópia antes de atualizar. Não há instalador ou atualização automática.

## Documentação

- [Apresentação técnica e demonstração de cinco minutos](docs/DEMO.md)
- [Especificação](docs/PRODUCT_SPEC.md) e [matriz das seis fases](docs/ROADMAP.md)
- [Formulação, resultados e protocolo de validação](docs/VALIDATION.md)
- [Arquitetura e contratos](docs/ARCHITECTURE.md), [decisões](docs/adr) e [dependências](docs/LICENSES.md)
- [Catálogo de integrações candidatas](docs/INTEGRATIONS.md) e [dados sintéticos](examples/terminal.csv)
