from odoo import Command, api, fields, models

from .product_template import COST_PRICE_GROUPS


class ProductProduct(models.Model):
    _inherit = "product.product"

    standard_price = fields.Float(groups=COST_PRICE_GROUPS)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if "pricelist_item_ids" in fields_list and not res.get("pricelist_item_ids"):
            pricelist = self.env["product.pricelist"].sudo().search(
                [("company_id", "in", [self.env.company.id, False])],
                order="sequence, id",
                limit=1,
            )
            if pricelist:
                res["pricelist_item_ids"] = [
                    Command.create({
                        "pricelist_id": pricelist.id,
                        "applied_on": "1_product",
                        "compute_price": "percentage",
                        "percent_price": 8.0,
                    })
                ]
        return res

    def action_open_label_layout(self):
        # flake8: noqa: E501
        if not self.env['ir.config_parameter'].sudo().get_param('garazd_product_label.replace_standard_wizard'):
            return super(ProductProduct, self).action_open_label_layout()
        return self.action_open_custom_label_wizard()

    def action_open_custom_label_wizard(self):
        action = self.env['ir.actions.act_window']._for_xml_id('garazd_product_label.action_print_label_from_product')
        action['context'] = {'default_product_product_ids': self.ids}
        return action
