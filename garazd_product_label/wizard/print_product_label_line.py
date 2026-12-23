# Copyright © 2018 Garazd Creation (<https://garazd.biz>)
# @author: Yurii Razumovskyi (<support@garazd.biz>)
# @author: Iryna Razumovska (<support@garazd.biz>)
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0.html).

from odoo import api, fields, models


class PrintProductLabelLine(models.TransientModel):
    _name = "print.product.label.line"
    _description = 'Line with a Product Label Data'
    _order = 'sequence'

    sequence = fields.Integer(default=900)
    selected = fields.Boolean(string='Print', default=True)
    wizard_id = fields.Many2one(comodel_name='print.product.label')  # Do not make required
    product_id = fields.Many2one(comodel_name='product.product', required=True)
    allowed_uom_ids = fields.Many2many(
        comodel_name='uom.uom',
        compute='_compute_allowed_uom_ids',
    )
    uom_id = fields.Many2one(
        comodel_name='uom.uom',
        string='Packaging',
        compute='_compute_uom_id',
        store=True,
        readonly=False,
        domain="[('id', 'in', allowed_uom_ids)]",
    )
    package_qty = fields.Integer(
        string='Pack Qty',
        compute='_compute_package_qty',
        store=True,
    )
    lot_id = fields.Many2one(
        comodel_name='stock.lot',
        string='Lot/Serial',
        domain="[('product_id', '=', product_id)]",
    )
    barcode = fields.Char(compute='_compute_barcode', store=True)
    scan_barcode = fields.Char(compute='_compute_scan_barcode')
    qty_initial = fields.Integer(string='Initial Qty', default=1)
    qty = fields.Integer(string='Label Qty', default=1)
    total_number = fields.Integer(string='Total Amount')
    custom_value = fields.Char(help="This field can be filled manually to use in label templates.")
    company_id = fields.Many2one(comodel_name='res.company', compute='_compute_company_id', store=True)
    # Allow users to specify a partner to use it on label templates
    partner_id = fields.Many2one(comodel_name='res.partner', readonly=False)

    @api.depends('wizard_id.company_id')
    def _compute_company_id(self):
        for label in self:
            label.company_id = label.wizard_id.company_id.id \
                if label.wizard_id.company_id else self.env.user.company_id.id

    @api.depends('product_id')
    def _compute_allowed_uom_ids(self):
        for label in self:
            if label.product_id:
                uoms = label.product_id.uom_id | label.product_id.product_tmpl_id.uom_ids
                label.allowed_uom_ids = uoms
            else:
                label.allowed_uom_ids = False

    @api.depends('product_id')
    def _compute_uom_id(self):
        for label in self:
            if label.product_id:
                tmpl_uoms = label.product_id.product_tmpl_id.uom_ids
                label.uom_id = tmpl_uoms[:1] if tmpl_uoms else label.product_id.uom_id
            else:
                label.uom_id = False

    @api.depends('uom_id', 'product_id')
    def _compute_package_qty(self):
        for label in self:
            if label.uom_id and label.product_id and label.product_id.uom_id:
                label.package_qty = max(1, int(round(label.uom_id._compute_quantity(1.0, label.product_id.uom_id))))
            else:
                label.package_qty = 1

    @api.depends('product_id')
    def _compute_barcode(self):
        for label in self:
            label.barcode = label.product_id.barcode

    @api.depends('product_id.barcode', 'package_qty')
    def _compute_scan_barcode(self):
        for label in self:
            base = label.product_id.barcode
            if base and label.package_qty and label.package_qty > 1:
                label.scan_barcode = f"{base}-{label.package_qty}"
            else:
                label.scan_barcode = base

    def action_plus_qty(self):
        self.ensure_one()
        if not self.qty:
            self.update({'selected': True})
        self.update({'qty': self.qty + 1})

    def action_minus_qty(self):
        self.ensure_one()
        if self.qty > 0:
            self.update({'qty': self.qty - 1})
            if not self.qty:
                self.update({'selected': False})
