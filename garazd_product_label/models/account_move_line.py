from odoo import api, fields, models


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    single_unit_price = fields.Float(
        string="Unit Price",
        compute="_compute_single_unit_price",
        digits="Product Price",
    )

    @api.depends("price_unit", "product_id", "product_uom_id")
    def _compute_single_unit_price(self):
        for line in self:
            uom = getattr(line, "product_uom_id", False) or getattr(line, "product_uom", False)
            base_uom = line.product_id.uom_id if line.product_id else False
            pack_qty = uom._compute_quantity(1.0, base_uom) if (uom and base_uom) else 1.0
            line.single_unit_price = (line.price_unit or 0.0) / (pack_qty or 1.0)
