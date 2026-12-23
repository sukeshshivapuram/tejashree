import time

from odoo import api, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    @api.onchange("product_id")
    def _onchange_product_id_pack_scan(self):
        for line in self:
            if not line.product_id:
                continue
            key = f"garazd_product_label.scan_pack.{self.env.uid}.{line.product_id.id}"
            ICP = self.env["ir.config_parameter"].sudo()
            param = ICP.search([("key", "=", key)], limit=1)
            if not param:
                continue
            val = param.value or ""
            param.unlink()
            try:
                pack_str, ts_str = val.split(":", 1)
                pack_qty = int(pack_str)
                ts = float(ts_str)
            except (ValueError, TypeError):
                continue
            if time.time() - ts > 15.0 or pack_qty <= 1:
                continue
            base_uom = line.product_id.uom_id
            allowed_uoms = base_uom | line.product_id.product_tmpl_id.uom_ids
            for uom in allowed_uoms:
                qty_in_base = int(round(uom._compute_quantity(1.0, base_uom)))
                if qty_in_base == pack_qty:
                    if hasattr(line, "product_uom_id"):
                        line.product_uom_id = uom
                    elif hasattr(line, "product_uom"):
                        line.product_uom = uom
                    break
