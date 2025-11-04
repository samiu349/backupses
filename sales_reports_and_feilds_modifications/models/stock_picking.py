from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def button_validate(self):
        res = super(StockPicking, self).button_validate()
        for picking in self:
            if picking.picking_type_id.code == 'outgoing' and picking.state == 'done':
                picking._create_customer_invoice_from_delivery()
        return res

    def _create_customer_invoice_from_delivery(self):
        self.ensure_one()
        partner = self.partner_id
        if not partner:
            _logger.warning("⚠️ No customer on %s, skipping invoice.", self.name)
            return

        invoice_vals = {
            'move_type': 'out_invoice',
            'partner_id': partner.id,
            'invoice_date': fields.Date.today(),
            'invoice_origin': self.name,
            'invoice_line_ids': [],
        }

        invoice_lines = []

        for move in self.move_ids_without_package:
            product = move.product_id
            if not product:
                continue

            # ✅ Smart quantity detection
            qty_done = 0.0
            if hasattr(move, 'quantity_done') and move.quantity_done:
                qty_done = move.quantity_done
            elif move.move_line_ids:
                qty_done = sum(
                    getattr(ml, 'qty_done', 0.0) or getattr(ml, 'quantity_done', 0.0)
                    for ml in move.move_line_ids
                )
            elif hasattr(move, 'product_uom_qty'):
                qty_done = move.product_uom_qty

            if qty_done <= 0:
                _logger.warning("🚫 Skipping %s: no quantity done.", product.display_name)
                continue

            # ✅ Account lookup
            account_id = (
                    product.property_account_income_id.id
                    or product.categ_id.property_account_income_categ_id.id
            )

            # ✅ Taxes (optional)
            taxes = product.taxes_id.ids if product.taxes_id else []

            line_vals = {
                'product_id': product.id,
                'name': move.name or product.display_name,
                'quantity': qty_done,
                'price_unit': product.lst_price or 0.0,
                'account_id': account_id,
                'tax_ids': [(6, 0, taxes)] if taxes else False,
            }
            invoice_lines.append((0, 0, line_vals))

        if not invoice_lines:
            _logger.warning("⚠️ No invoice lines found for %s", self.name)
            return

        invoice_vals['invoice_line_ids'] = invoice_lines
        invoice = self.env['account.move'].create(invoice_vals)

        _logger.warning("✅ Draft Customer Invoice created for %s → %s", self.name, invoice.name)

        self.message_post(
            body=f"✅ Draft Customer Invoice "
                 f"<a href=# data-oe-model='account.move' data-oe-id='{invoice.id}'>created</a>."
        )
        return invoice
