from odoo import api, models


class ProductPricelistItem(models.Model):
    _inherit = "product.pricelist.item"

    @api.model_create_multi
    def create(self, vals_list):
        items = super().create(vals_list)
        items._sync_discount_to_product()
        return items

    def write(self, vals):
        affected_templates = self._get_affected_templates()
        res = super().write(vals)
        if any(k in vals for k in ("compute_price", "percent_price", "product_tmpl_id", "product_id", "applied_on")):
            (affected_templates | self._get_affected_templates())._sync_from_pricelist_items()
        return res

    def unlink(self):
        affected_templates = self._get_affected_templates()
        res = super().unlink()
        if affected_templates:
            affected_templates._sync_from_pricelist_items()
        return res

    def _get_affected_templates(self):
        templates = self.env["product.template"]
        for item in self:
            if item.product_tmpl_id:
                templates |= item.product_tmpl_id
            elif item.product_id and item.product_id.product_tmpl_id:
                templates |= item.product_id.product_tmpl_id
        return templates

    def _sync_discount_to_product(self):
        templates = self._get_affected_templates()
        if templates:
            templates._sync_from_pricelist_items()
