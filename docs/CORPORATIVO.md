# Protótipo de acervo PostgreSQL/PostGIS

O núcleo continua funcionando com SQLite. O acervo opcional recebe instantâneos de projetos locais e os disponibiliza por conexão autenticada. A troca de instantâneos permite testar a futura persistência compartilhada preservando o motor de cálculo local.

## Ensaio isolado

Com Docker ativo e as dependências completas instaladas, use:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-corporate.txt
.\scripts\verify_corporate.ps1
```

O script cria um contêiner descartável da imagem postgis/postgis:17-3.5, publica uma porta aleatória no loopback, cria certificado e identidades fictícias e executa o teste de integração. O contêiner é encerrado no fim do ensaio. O teste usa somente projetos sintéticos.

## Contrato de persistência

A [migração SQL](../infra/corporate.sql) prepara o esquema infra_archive. O acervo guarda projetos com identificadores UUID, membros com um dos quatro papéis e revisões append-only. Cada revisão contém uma cópia SQLite do projeto com hash SHA-256. A cópia é cifrada por frase-senha com scrypt e AES-GCM. A verificação de autenticidade ocorre antes da restauração, que exige um destino novo.

As feições dos estudos GeoJSON são indexadas como geometrias PostGIS em SRID 4326, separadas por projeto e versão. O caso sintético verifica a transferência e a recuperação de originais, chaves de execução e feições.

A conexão identifica o usuário do banco. Políticas de segurança por linha limitam os dados aos membros do projeto. O editor publica, o leitor consulta, o revisor registra a revisão e o aprovador registra o aceite posterior. Preparador, revisor e aprovador precisam ter identidades distintas. A auditoria registra as publicações e decisões, e os membros comuns carecem de privilégios para editar os eventos. O teste também simula senha inválida, acesso a outro cliente, aprovação antecipada e tentativa de editar a auditoria.

A interface de linha de comando em infra.corporate aceita install, publish, receive e decision. Configure uma conexão libpq autorizada em INFRA_PG_DSN ou por serviço e passfile. Ela exige verificação de certificado TLS. O comando install destina-se a um banco dedicado ao protótipo, com permissão administrativa para criar o esquema e o papel de acesso. Um administrador deve cadastrar projetos e membros. Os comandos publish e receive pedem a frase-senha do acervo no terminal.

O protótipo exerce publicação e recuperação de versões. Edição simultânea do estado do laboratório, administração de contas via interface, políticas reais de retenção, revogação de chaves, gestão de certificados e criptografia de discos continuam sujeitos ao ambiente corporativo. Geometrias indexadas e metadados ficam legíveis pelo administrador do banco. Os nomes e decisões do ensaio são fictícios e não constituem aceites profissionais.

Referências técnicas. [Row Security Policies do PostgreSQL](https://www.postgresql.org/docs/current/ddl-rowsecurity.html), [ST_GeomFromGeoJSON no PostGIS](https://postgis.net/docs/ST_GeomFromGeoJSON.html) e [AES-GCM em cryptography](https://cryptography.io/en/stable/hazmat/primitives/aead/).
