# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command, models


class MailComposeMessage(models.TransientModel):
    _inherit = "mail.compose.message"

    def _prepare_mail_values(self, res_ids):
        """Attach the printed fiscal document of each invoice (payment reminders).

        The automation sends the reminders in mass mail mode, where the
        template only brings its own attachments: the DANFE/DANFSe belongs to
        each invoice, so it is added here, record by record.
        """
        mail_values_all = super()._prepare_mail_values(res_ids)
        if not (
            self.env.context.get("haix_attach_fiscal_report")
            and self.model == "account.move"
        ):
            return mail_values_all
        moves = self.env["account.move"].browse(res_ids)
        for move in moves:
            attachments = move._get_fiscal_report_attachments()
            values = mail_values_all.get(move.id)
            if not attachments or values is None:
                continue
            commands = list(values.get("attachment_ids") or [])
            if self.composition_mode == "mass_mail":
                commands += [Command.link(att.id) for att in attachments]
            else:
                commands += attachments.ids
            values["attachment_ids"] = commands
        return mail_values_all
