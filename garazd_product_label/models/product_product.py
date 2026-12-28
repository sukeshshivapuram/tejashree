import re
import time

from odoo import api, fields, models

from .product_template import COST_PRICE_GROUPS

PACK_BARCODE_RE = re.compile(r"^(?P<base>.+)-(?P<pack>\d+)$")


class ProductProduct(models.Model):
    _inherit = "product.product"

    standard_price = fields.Float(groups=COST_PRICE_GROUPS)
    barcode = fields.Char(tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        products = super().create(vals_list)
        products.mapped("product_tmpl_id")._ensure_default_pricelist_discount()
        return products

    def _store_scanned_pack_qty(self, product_id, pack_qty):
        key = f"garazd_product_label.scan_pack.{self.env.uid}.{product_id}"
        self.env.cr.execute(
            """
            INSERT INTO ir_config_parameter (key, value, create_uid, write_uid, create_date, write_date)
            VALUES (%s, %s, %s, %s, NOW(), NOW())
            ON CONFLICT (key) DO UPDATE
                SET value = EXCLUDED.value, write_uid = EXCLUDED.write_uid, write_date = NOW()
            """,
            (key, f"{pack_qty}:{time.time()}", self.env.uid, self.env.uid),
        )

    @api.model
    def _search_display_name(self, operator, value):
        if isinstance(value, str):
            match = PACK_BARCODE_RE.match(value.strip())
            if match:
                base_barcode = match.group("base")
                pack_qty = int(match.group("pack"))
                products = self.search([("barcode", "=", base_barcode)])
                if products:
                    if len(products) == 1:
                        self._store_scanned_pack_qty(products.id, pack_qty)
                    return [("id", "in", products.ids)]
        return super()._search_display_name(operator, value)

    @api.model
    def name_search(self, name="", domain=None, operator="ilike", limit=100):
        if name:
            match = PACK_BARCODE_RE.match(name.strip())
            if match:
                base_barcode = match.group("base")
                pack_qty = int(match.group("pack"))
                base_domain = list(domain or []) + [("barcode", "=", base_barcode)]
                products = self.search(base_domain, limit=limit)
                if products:
                    if len(products) == 1:
                        self._store_scanned_pack_qty(products.id, pack_qty)
                    return [(p.id, p.display_name) for p in products]
        return super().name_search(name=name, domain=domain, operator=operator, limit=limit)

    def action_open_label_layout(self):
        # flake8: noqa: E501
        if not self.env['ir.config_parameter'].sudo().get_param('garazd_product_label.replace_standard_wizard'):
            return super(ProductProduct, self).action_open_label_layout()
        return self.action_open_custom_label_wizard()

    def action_open_custom_label_wizard(self):
        action = self.env['ir.actions.act_window']._for_xml_id('garazd_product_label.action_print_label_from_product')
        action['context'] = {'default_product_product_ids': self.ids}
        return action
