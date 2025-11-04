from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    # ------------------------------------------------------------
    # Override validate button
    # ------------------------------------------------------------
    def button_validate(self):
        _logger.warning("🚀 BUTTON_VALIDATE Triggered for %s", self.name)

        res = super(StockPicking, self).button_validate()
        for picking in self:
            # Only for incoming receipts that are completed
            if picking.picking_type_id.code == 'incoming' and picking.state == 'done':
                _logger.warning("=== AUTO BILL TRIGGERED for %s ===", picking.name)
                picking._create_vendor_bill_from_receipt()
        return res

    # ------------------------------------------------------------
    # Create Vendor Bill from Receipt (NO PO REQUIRED)
    # ------------------------------------------------------------
    def _create_vendor_bill_from_receipt(self):
        _logger.warning("📦 CREATE BILL FUNCTION STARTED for %s", self.name)
        self.ensure_one()

        partner = self.partner_id or False
        if not partner:
            _logger.warning("⚠️ No Vendor found on receipt %s, skipping", self.name)
            return

        # Bill main record values
        move_vals = {
            'move_type': 'in_invoice',
            'partner_id': partner.id,
            'invoice_date': fields.Date.today(),
            'invoice_origin': self.name,
            'invoice_line_ids': [],
        }

        invoice_lines = []

        # Iterate over stock moves (products in this receipt)
        for move in self.move_ids_without_package:
            product = move.product_id

            # --- Universal Quantity Fetch ---
            qty_done = 0.0
            for ml in move.move_line_ids:
                if hasattr(ml, 'qty_done'):
                    qty_done += ml.qty_done or 0.0
                elif hasattr(ml, 'quantity_done'):
                    qty_done += ml.quantity_done or 0.0
            if not move.move_line_ids and hasattr(move, 'quantity_done'):
                qty_done = move.quantity_done or 0.0

            if qty_done <= 0:
                _logger.warning("⚠️ Qty done zero for %s, fallback to product_uom_qty", product.display_name)
                qty_done = move.product_uom_qty or 0.0

            # --- Account lookup ---
            account_id = (
                    product.property_account_expense_id.id
                    or product.categ_id.property_account_expense_categ_id.id
            )

            # --- Prepare Line Dict ---
            line_vals = {
                'product_id': product.id,
                'name': move.name or product.display_name,
                'quantity': qty_done,
                'price_unit': product.standard_price or 0.0,
                'account_id': account_id,
            }
            invoice_lines.append((0, 0, line_vals))

        if not invoice_lines:
            _logger.warning("⚠️ No product lines found for %s", self.name)
            return

        move_vals['invoice_line_ids'] = invoice_lines

        # --- Create Bill ---
        bill = self.env['account.move'].create(move_vals)
        _logger.warning("✅ Draft Vendor Bill created for %s: %s", self.name, bill.name)

        # --- Post message on picking chatter ---
        self.message_post(
            body=f"✅ Draft Vendor Bill "
                 f"<a href=# data-oe-model='account.move' data-oe-id='{bill.id}'>created</a>."
        )
        return bill
