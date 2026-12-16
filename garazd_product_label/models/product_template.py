from odoo import api, fields, models

COST_PRICE_GROUPS = "base.group_system,purchase.group_purchase_user,stock.group_stock_manager,sales_team.group_sale_manager"


class ProductTemplate(models.Model):
    _inherit = "product.template"

    standard_price = fields.Float(groups=COST_PRICE_GROUPS)
    discount_percent = fields.Float(string="Discount (%)", default=0.0)
    discounted_price = fields.Integer(
        string="Discounted Price",
        compute="_compute_discounted_price",
        store=True,
    )
    printing_barcode = fields.Char(
        string="Printing Barcode",
        compute="_compute_printing_barcode",
        store=True,
    )

    @api.depends("list_price", "discount_percent")
    def _compute_discounted_price(self):
        for tmpl in self:
            raw = (tmpl.list_price or 0.0) * (1.0 - (tmpl.discount_percent or 0.0) / 100.0)
            if raw <= 0:
                tmpl.discounted_price = 0
            else:
                tmpl.discounted_price = int((raw + 2.5) // 5) * 5

    @api.depends("discounted_price", "list_price")
    def _compute_printing_barcode(self):
        for tmpl in self:
            disc_int = max(0, int(tmpl.discounted_price or 0))
            sale_int = max(0, int(tmpl.list_price or 0))
            tmpl.printing_barcode = f"{disc_int:04d}{sale_int:04d}"

    @api.model_create_multi
    def create(self, vals_list):
        templates = super().create(vals_list)
        if not self.env.context.get("skip_pricelist_discount_sync"):
            templates.filtered(lambda t: t.discount_percent)._sync_discount_to_pricelist()
        return templates

    def write(self, vals):
        res = super().write(vals)
        if "discount_percent" in vals and not self.env.context.get("skip_pricelist_discount_sync"):
            self._sync_discount_to_pricelist()
        return res

    def _sync_discount_to_pricelist(self):
        Pricelist = self.env["product.pricelist"].sudo()
        PricelistItem = self.env["product.pricelist.item"].sudo().with_context(skip_product_discount_sync=True)
        for tmpl in self:
            pricelist = Pricelist.search(
                [("company_id", "in", [tmpl.company_id.id, False])],
                order="sequence, id",
                limit=1,
            )
            if not pricelist:
                continue
            item = PricelistItem.search(
                [
                    ("pricelist_id", "=", pricelist.id),
                    ("applied_on", "=", "1_product"),
                    ("product_tmpl_id", "=", tmpl.id),
                    ("product_id", "=", False),
                ],
                limit=1,
            )
            if tmpl.discount_percent > 0:
                if item:
                    item.write({
                        "compute_price": "percentage",
                        "percent_price": tmpl.discount_percent,
                    })
                else:
                    PricelistItem.create({
                        "pricelist_id": pricelist.id,
                        "applied_on": "1_product",
                        "product_tmpl_id": tmpl.id,
                        "compute_price": "percentage",
                        "percent_price": tmpl.discount_percent,
                    })
            elif item and item.compute_price == "percentage":
                item.unlink()

    def action_open_label_layout(self):
        # flake8: noqa: E501
        if not self.env['ir.config_parameter'].sudo().get_param('garazd_product_label.replace_standard_wizard'):
            return super(ProductTemplate, self).action_open_label_layout()
        return self.action_open_custom_label_wizard()

    def action_open_custom_label_wizard(self):
        action = self.env['ir.actions.act_window']._for_xml_id('garazd_product_label.action_print_label_from_template')
        action['context'] = {'default_product_template_ids': self.ids}
        return action
