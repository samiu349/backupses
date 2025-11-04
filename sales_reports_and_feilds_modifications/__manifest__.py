{
    'name': 'Sales Reports and Fields Modifications',
    'version': '1.0',
    'category': 'Sales',
    'summary': 'Custom quotation report and sales enhancements',
    'author': 'Samiullah Bhatti',
    'depends': ['sale', 'stock', 'account', 'hr', 'project', 'product'],
    'data': [
         'report/sale_order_report.xml',
         'views/sale_order_view.xml',
   #     'report/sale_report_patch.xml',
        # 'views/product_template_gallery.xml',

    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
