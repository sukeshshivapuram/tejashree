from odoo import api, fields, models

from .product_template import COST_PRICE_GROUPS


class ProductProduct(models.Model):
    _inherit = "product.product"

    standard_price = fields.Float(groups=COST_PRICE_GROUPS)

    @api.model_create_multi
    def create(self, vals_list):
        products = super().create(vals_list)
        products.mapped("product_tmpl_id")._ensure_default_pricelist_discount()
        return products

    def action_open_label_layout(self):
        # flake8: noqa: E501
        if not self.env['ir.config_parameter'].sudo().get_param('garazd_product_label.replace_standard_wizard'):
            return super(ProductProduct, self).action_open_label_layout()
        return self.action_open_custom_label_wizard()

    def action_open_custom_label_wizard(self):
        action = self.env['ir.actions.act_window']._for_xml_id('garazd_product_label.action_print_label_from_product')
        action['context'] = {'default_product_product_ids': self.ids}
        return action
