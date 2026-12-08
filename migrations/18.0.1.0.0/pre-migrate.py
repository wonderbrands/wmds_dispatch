# -*- coding: utf-8 -*-
def migrate(cr, version):
    cr.execute("""
        UPDATE ir_model_data
        SET module = 'wmds_dispatch'
        WHERE module = 'wmds'
          AND (
            name IN (
              'model_wmds_dispatch_session', 'model_wmds_dispatch_session_line', 'model_wmds_dispatch_sheet',
              'access_wmds_dispatch_session_user', 'access_wmds_dispatch_session_line_user', 'access_wmds_dispatch_sheet',
              'action_dispatch_sheet', 'action_report_dispatch_sheet', 'dispatch_sheet_menu',
              'view_dispatch_sheet_list', 'view_dispatch_sheet_form',
              'report_dispatch_sheet', 'report_dispatch_sheet_document',
              'field_stock_move__qty_dispatched', 'field_stock_move__qty_remaining',
              'selection__wmds_dispatch_session__state__active',
              'selection__wmds_dispatch_session__state__cancelled',
              'selection__wmds_dispatch_session__state__completed'
            )
            OR name LIKE 'field_wmds_dispatch_session__%%'
            OR name LIKE 'field_wmds_dispatch_session_line__%%'
            OR name LIKE 'field_wmds_dispatch_sheet__%%'
          )
    """)
