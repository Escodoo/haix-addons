Plano de contas da Haix, a partir da planilha "Plano de Contas - ODOO"
enviada pelo cliente: 651 contas analíticas e 171 grupos (contas sintéticas),
com códigos de 15 caracteres (`1.1.1.02.000001`).

O template `br_haix` herda do plano básico do `l10n_br_coa` (`br_oca`) e
define:

- clientes `1.1.2.01.000001` e fornecedores `2.1.2.01.000001` como contas
  padrão de recebimento e pagamento;
- receita `3.1.1.01.000001` (Locação de Equipamentos) e despesa
  `4.2.3.06.000011` (Outras Despesas Gerais) como contas padrão das
  categorias de produto;
- `1.1.1.01.000002` (Valores Transitórios) como conta transitória dos
  diários;
- prefixos de caixa `1.1.1.01.` e de banco `1.1.1.02.`.

Os impostos do `l10n_br_coa` passam a lançar nas contas de impostos da
Haix (a recolher `2.1.3.01`, a recuperar `1.1.3.04` e deduções da receita
`3.1.4.03`). As contas `.GEN` que o `l10n_br_coa` cria e que não ficam em
uso são removidas; a que continua em uso (IPI a compensar, sem conta
equivalente no plano) fica para revisão da contabilidade.
