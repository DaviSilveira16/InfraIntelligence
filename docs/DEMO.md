# Quantos balcões atendem à meta de espera?

Apresentação técnica ao vivo de cinco minutos. Use a aplicação local e o arquivo [terminal.csv](../examples/terminal.csv). Todos os números descrevem uma operação fictícia.

## 0:00 a 0:45 • A pergunta de engenharia

Abra **Terminal Norte**. Compare o menor custo viável com a menor espera. O estudo acompanha 659 pessoas entre 06h e 10h. A meta hipotética exige que pelo menos 95% comecem a ser atendidas em até dez minutos.

## 0:45 a 1:45 • A origem do estudo

Em **Projeto atual**, crie um projeto de demonstração, informe organização e preparador fictícios. Entre em **Importar dados** e escolha o CSV. Use “Gerador local 427 v1” como origem e “Exemplo de uso livre” como licença. Mantenha 10 minutos e R$ 50 por balcão-hora. Após a importação, mostre em **Dados de entrada** o aviso de chegadas simultâneas e o hash.

## 1:45 a 2:40 • O modelo

Em **Novo cenário**, escolha **Grade de balcões**, mínimo 6 e máximo 8. Clique em **Calcular**. A fila começa vazia. A próxima pessoa ocupa o primeiro balcão livre. A espera é a diferença entre o início do atendimento e a chegada. O custo é a tarifa multiplicada por balcões e horas, incluindo o tempo para esvaziar o terminal após 10h.

## 2:40 a 3:35 • O compromisso entre tempo e custo

Passe o ponteiro sobre as duas ondas de demanda. Alterne P95 e média. A curva agrupa chegadas a cada 15 minutos. A tabela considera o turno inteiro. Seis balcões excedem a meta em 283 s. Sete reduzem o P95 para 407 s por R$ 1.412,54. O oitavo reduz outros 255 s e acrescenta R$ 201,79. Mostre as duas opções no filtro **Fronteira**.

## 3:35 a 4:20 • A prova computacional

Clique na linha de sete balcões e em **Verificar por testes**. Reabra a linha e mostre o estado. Uma segunda implementação reproduz os indicadores globais. A suíte também verifica o P95 nas 64 quantidades de balcões e um exemplo manual com três passageiros.

## 4:20 a 5:00 • O que ainda precisa de revisão

Exporte o HTML e abra o arquivo. Localize o hash, as hipóteses e a evidência do segundo cálculo. O resultado depende dos tempos importados, da equipe constante e da ausência de abandono. Para usar a conclusão em um projeto real, ainda é preciso obter dados autorizados, verificar regras de serviço, confrontar observações e submeter o estudo ao responsável técnico.
