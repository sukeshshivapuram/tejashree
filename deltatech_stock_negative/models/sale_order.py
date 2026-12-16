# ©  2008-2021 Deltatech
# See README.rst file on addons root folder for license details

from collections import defaultdict

from odoo import models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def action_confirm(self):
        self._check_no_negative_stock()
        return super().action_confirm()

    def _check_no_negative_stock(self):
        """Block Sale Order confirmation if available stock in the order's
        warehouse stock location is less than the ordered quantity."""
        for order in self:
            company = order.company_id or self.env.company
            if not company.no_negative_stock:
                continue
            location = order.warehouse_id.lot_stock_id
            if not location or location.usage != "internal" or location.allow_negative_stock:
                continue

            ordered_by_product = defaultdict(float)
            for line in order.order_line:
                if line.display_type or not line.product_id or not line.product_id.is_storable:
                    continue
                uom = getattr(line, "product_uom_id", False) or getattr(line, "product_uom", False)
                qty = uom._compute_quantity(line.product_uom_qty, line.product_id.uom_id, rounding_method="HALF-UP")
                if line.product_id.uom_id.compare(qty, 0) > 0:
                    ordered_by_product[line.product_id] += qty

            for product, ordered_qty in ordered_by_product.items():
                available_qty = product.with_context(location=location.id).free_qty
                if product.uom_id.compare(available_qty - ordered_qty, 0) < 0:
                    raise UserError(
                        self.env._(
                            "You have chosen to avoid negative stock. Only %(available_qty)s %(uom_name)s of "
                            "%(product_name)s are available in %(location_name)s (ordered: %(ordered_qty)s)."
                        )
                        % {
                            "available_qty": available_qty,
                            "uom_name": product.uom_id.name,
                            "product_name": product.display_name,
                            "location_name": location.display_name,
                            "ordered_qty": ordered_qty,
                        }
                    )
