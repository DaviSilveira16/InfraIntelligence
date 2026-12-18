$ErrorActionPreference='Stop'
# Acervo descartável, somente loopback. Os dados e as credenciais do ensaio são fictícios.
Set-Location (Split-Path -Parent $PSScriptRoot)
$name = 'infra-pg-test-' + [guid]::NewGuid().ToString('n').Substring(0,12)
$secret = [guid]::NewGuid().ToString('n') + [guid]::NewGuid().ToString('n')
$certFolder=Join-Path $PWD '.local'
$null=New-Item -ItemType Directory -Path $certFolder -Force
$certPath=Join-Path $certFolder ($name+'.crt')
$id=docker run --detach --rm --name $name --publish '127.0.0.1::5432' --env "POSTGRES_PASSWORD=$secret" postgis/postgis:17-3.5
if($LASTEXITCODE -ne 0){ throw 'Não foi possível abrir o contêiner de ensaio.' }
try {
    $ready=$false
    for($i=0;$i -lt 40;$i++){
        docker exec $id pg_isready -U postgres *> $null
        if($LASTEXITCODE -eq 0){$ready=$true;break}
        Start-Sleep -Seconds 1
    }
    if(!$ready){throw 'PostgreSQL indisponível no prazo de inicialização.'}
    docker exec -u postgres $id sh -c 'openssl req -new -x509 -days 1 -nodes -subj /CN=localhost -addext subjectAltName=DNS:localhost,IP:127.0.0.1 -keyout /tmp/infra-key.pem -out /tmp/infra-cert.pem 2>/dev/null && chmod 600 /tmp/infra-key.pem'
    if($LASTEXITCODE -ne 0){throw 'Não foi possível gerar o certificado descartável.'}
    docker exec $id psql -U postgres -v ON_ERROR_STOP=1 -c "ALTER SYSTEM SET ssl = on" -c "ALTER SYSTEM SET ssl_cert_file = '/tmp/infra-cert.pem'" -c "ALTER SYSTEM SET ssl_key_file = '/tmp/infra-key.pem'" -c "SELECT pg_reload_conf()"
    if($LASTEXITCODE -ne 0){throw 'Falha na configuração TLS do contêiner.'}
    docker cp "$($id):/tmp/infra-cert.pem" $certPath
    if($LASTEXITCODE -ne 0){throw 'Falha ao copiar a parte pública do certificado.'}
    $bound=docker port $id 5432/tcp
    $port=($bound -split ':')[-1]
    # O arquivo de certificado não contém a chave privada.
    $rootcert=$certPath.Replace('\','/')
    $env:INFRA_TEST_PG="host=127.0.0.1 port=$port dbname=postgres user=postgres password=$secret sslmode=verify-full sslrootcert='$rootcert' connect_timeout=3"
    $ready=$false
    for($i=0;$i -lt 15;$i++){
        try {
            .\.venv\Scripts\python.exe -c "import os,psycopg; psycopg.connect(os.environ['INFRA_TEST_PG']).close()" 2>$null
            if($LASTEXITCODE -eq 0){$ready=$true;break}
        } catch {
            # A configuração de TLS pode levar alguns segundos para entrar em vigor.
        }
        Start-Sleep -Seconds 1
    }
    if(!$ready){
        .\.venv\Scripts\python.exe -c "import os,psycopg; psycopg.connect(os.environ['INFRA_TEST_PG']).close()"
        throw 'Falha na conexão autenticada por TLS.'
    }
    .\.venv\Scripts\python.exe -m unittest discover -s tests -p test_corporate.py -v
    if($LASTEXITCODE -ne 0){throw 'Ensaio corporativo falhou.'}
} finally {
    Remove-Item Env:INFRA_TEST_PG -ErrorAction SilentlyContinue
    docker stop $id | Out-Null
    if(Test-Path -LiteralPath $certPath){Remove-Item -LiteralPath $certPath}
}
