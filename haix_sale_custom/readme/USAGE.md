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

Este módulo reusa a locação nativa do `sale_rental` (vertical-rental):
cada locação é criada normalmente como uma linha "New Rental" ligada a
um produto de serviço com "Related Rented Product" preenchido. No
cadastro desse produto de serviço, informe também "Rental Cycle Days"
(dias de um ciclo completo de faturamento, ex.: 7, 15, 28) — é
obrigatório sempre que o produto tiver um "Related Rented Product".

Para serviços lançados manualmente (frete, hora extra etc.), use o
campo "Execution Date" na linha do pedido.

Diariamente, uma ação agendada gera automaticamente uma nova linha de
extensão ("Rental Extension") para cada locação (`sale.rental`) em
andamento cujo fim do ciclo já tenha passado, usando a Data de Corte
do pedido como referência do fim do novo ciclo e calculando o preço
diário pro rata. A geração não fatura automaticamente: o faturamento
continua manual.

Linhas já faturadas (quantidade faturada maior que zero) não podem
mais ter produto, quantidade, preço, datas ou quantidade de locação
alterados.
