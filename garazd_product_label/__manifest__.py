# Copyright © 2018 Garazd Creation (https://garazd.biz)
# @author: Yurii Razumovskyi (support@garazd.biz)
# @author: Iryna Razumovska (support@garazd.biz)
# License OPL-1 (https://www.odoo.com/documentation/master/legal/licenses.html#odoo-apps).

{
    'name': 'Custom Product Labels',
    'version': '19.0.1.2.5',
    'category': 'Extra Tools',
    'author': 'Garazd Creation',
    'website': 'https://garazd.biz/shop/category/odoo-product-labels-15',
    'license': 'OPL-1',
    'summary': 'Print custom product labels with barcode | Barcode Product Label',
    'images': ['static/description/banner.png', 'static/description/icon.png'],
    'live_test_url': 'https://garazd.biz/r/Qwv',
    'depends': [
        'product',
        'stock',
        'purchase',
        'sales_team',
        'sale',
        'account',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/product_data.xml',
        'data/print_label_type_data.xml',
        'data/ir_filters_data.xml',
        'report/product_label_reports.xml',
        'report/product_label_templates.xml',
        'report/sale_invoice_reports.xml',
        'wizard/print_product_label_views.xml',
        'views/res_config_settings_views.xml',
        'views/res_users_views.xml',
        'views/product_views.xml',
        'views/purchase_order_views.xml',
        'views/sale_order_views.xml',
        'views/templates.xml',
    ],
    'demo': [
        'demo/product_demo.xml',
    ],
    'support': 'support@garazd.biz',
    'application': True,
    'installable': True,
    'auto_install': False,
}
