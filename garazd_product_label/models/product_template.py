import re
import time

from odoo import Command, api, fields, models

COST_PRICE_GROUPS = "base.group_system,purchase.group_purchase_user,stock.group_stock_manager,sales_team.group_sale_manager"
DEFAULT_PACKAGING_NAMES = ("Pack of 2", "Pack of 3", "Pack of 4", "Pack of 5", "Pack of 6")
PACK_BARCODE_RE = re.compile(r"^(?P<base>.+)-(?P<pack>\d+)$")


class ProductTemplate(models.Model):
    _inherit = "product.template"

    standard_price = fields.Float(groups=COST_PRICE_GROUPS, tracking=True)
    barcode = fields.Char(tracking=True)
    uom_ids = fields.Many2many(tracking=True)
    discount_percent = fields.Float(string="Discount (%)", default=8.0, readonly=True, tracking=True)
    discounted_price = fields.Integer(
        string="Discounted Price",
        compute="_compute_discounted_price",
        store=True,
        tracking=True,
    )
    printing_barcode = fields.Char(
        string="Printing Barcode",
        compute="_compute_printing_barcode",
        store=True,
        tracking=True,
    )
    sales_packaging_ids = fields.Many2many(
        comodel_name="uom.uom",
        related="uom_ids",
        string="Sales Packaging",
        readonly=False,
        tracking=True,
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

    @api.model
    def _search_display_name(self, operator, value):
        if isinstance(value, str):
            match = PACK_BARCODE_RE.match(value.strip())
            if match:
                base_barcode = match.group("base")
                pack_qty = int(match.group("pack"))
                products = self.env["product.product"].search([("barcode", "=", base_barcode)])
                if products:
                    if len(products) == 1:
                        products._store_scanned_pack_qty(products.id, pack_qty)
                    return [("id", "in", products.mapped("product_tmpl_id").ids)]
        return super()._search_display_name(operator, value)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if ("uom_ids" in fields_list or "sales_packaging_ids" in fields_list) and not res.get("uom_ids"):
            pack_uoms = self.env["uom.uom"].sudo().search([("name", "in", list(DEFAULT_PACKAGING_NAMES))])
            if pack_uoms:
                res["uom_ids"] = [Command.set(pack_uoms.ids)]
        if "pricelist_rule_ids" in fields_list and not res.get("pricelist_rule_ids"):
            pricelist = self._get_default_cash_sales_pricelist(self.env.company.id)
            if pricelist:
                res["pricelist_rule_ids"] = [
                    Command.create({
                        "pricelist_id": pricelist.id,
                        "applied_on": "1_product",
                        "compute_price": "percentage",
                        "percent_price": 8.0,
                    })
                ]
        if "discount_percent" in fields_list and "discount_percent" not in res:
            res["discount_percent"] = 8.0
        return res

    @api.model_create_multi
    def create(self, vals_list):
        pack_uoms = self.env["uom.uom"].sudo().search([("name", "in", list(DEFAULT_PACKAGING_NAMES))])
        if pack_uoms:
            for vals in vals_list:
                if not vals.get("uom_ids") and not vals.get("sales_packaging_ids"):
                    vals["uom_ids"] = [Command.set(pack_uoms.ids)]
        templates = super().create(vals_list)
        templates._ensure_default_pricelist_discount()
        return templates

    def _get_default_cash_sales_pricelist(self, company_id):
        Pricelist = self.env["product.pricelist"].sudo()
        return Pricelist.search(
            [("company_id", "in", [company_id, False]), ("name", "ilike", "CASH SALES")],
            order="sequence, id",
            limit=1,
        ) or Pricelist.search(
            [("company_id", "in", [company_id, False])],
            order="sequence, id",
            limit=1,
        )

    def _ensure_default_pricelist_discount(self):
        PricelistItem = self.env["product.pricelist.item"].sudo()
        for tmpl in self:
            existing = PricelistItem.search(
                [("product_tmpl_id", "=", tmpl.id), ("compute_price", "=", "percentage")],
                limit=1,
            )
            if existing:
                if tmpl.discount_percent != existing.percent_price:
                    tmpl.sudo().write({"discount_percent": existing.percent_price})
                continue
            company_id = (tmpl.company_id or self.env.company).id
            pricelist = self._get_default_cash_sales_pricelist(company_id)
            if pricelist:
                PricelistItem.create({
                    "pricelist_id": pricelist.id,
                    "applied_on": "1_product",
                    "product_tmpl_id": tmpl.id,
                    "compute_price": "percentage",
                    "percent_price": 8.0,
                })

    def _sync_from_pricelist_items(self):
        PricelistItem = self.env["product.pricelist.item"].sudo()
        for tmpl in self:
            item = PricelistItem.search(
                [
                    "|",
                    ("product_tmpl_id", "=", tmpl.id),
                    ("product_id.product_tmpl_id", "=", tmpl.id),
                    ("compute_price", "=", "percentage"),
                ],
                order="id desc",
                limit=1,
            )
            new_discount = item.percent_price if item else 0.0
            if tmpl.discount_percent != new_discount:
                tmpl.sudo().write({"discount_percent": new_discount})

    def action_open_label_layout(self):
        # flake8: noqa: E501
        if not self.env['ir.config_parameter'].sudo().get_param('garazd_product_label.replace_standard_wizard'):
            return super(ProductTemplate, self).action_open_label_layout()
        return self.action_open_custom_label_wizard()

    def action_open_custom_label_wizard(self):
        action = self.env['ir.actions.act_window']._for_xml_id('garazd_product_label.action_print_label_from_template')
        action['context'] = {'default_product_template_ids': self.ids}
        return action
