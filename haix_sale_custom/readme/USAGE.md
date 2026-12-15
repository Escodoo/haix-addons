No Pedido de Venda, preencha o novo grupo "Contract and Invoicing":

- Anexe o contrato assinado e, opcionalmente, o contrato no modelo
  próprio do cliente.
- Selecione o Contratante quando for diferente do cliente de
  faturamento.
- Escolha o Tipo de Faturamento (Antecipado/Medição) e, para
  faturamento antecipado, a Data de Corte que orientará o ciclo de
  cobrança.

A confirmação do pedido (botão "Confirm") é bloqueada enquanto o campo
Contrato Assinado estiver vazio.

No cadastro do Produto, marque "Is Rental" e informe "Rental Cycle
Days" para produtos de locação (dias de um ciclo completo de
faturamento, ex.: 7, 15, 28).

Nas linhas do pedido, para produtos de locação, informe as datas de
início e fim da locação: a quantidade e os dias de locação são
calculados automaticamente. Para serviços lançados manualmente
(frete, hora extra etc.), use o campo "Execution Date".

Diariamente, uma ação agendada gera automaticamente a próxima linha
de cada locação em andamento, usando a Data de Corte do pedido como
referência do fim do novo ciclo e calculando o preço pro rata quando
o ciclo gerado não corresponder a um ciclo completo. A geração não
fatura automaticamente: o faturamento continua manual.

Linhas já faturadas (quantidade faturada maior que zero) não podem
mais ter produto, quantidade, preço ou datas de locação alterados.
