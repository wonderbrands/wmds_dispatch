# -*- coding: utf-8 -*-
{
    'name': 'WMDs · Dispatch',
    'summary': 'Módulo de despacho, sesiones y hojas de despacho para WMDs',
    'version': '18.0.1.0.0',
    'category': 'Inventory/Inventory',
    'author': 'Wonderbrands',
    'license': 'LGPL-3',
    'depends': ['wb_sale_wholesale_approval', 'wmds', 'wmds_dock'],
    'data': [
        'security/ir.model.access.csv',
        'views/report_dispatch_sheet.xml',
        'views/dispatch_views.xml',
    ],
    'application': False,
    'installable': True,
}
