# -*- coding: utf-8 -*-
import logging
import traceback

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)


class DockNBin(http.Controller):

    @http.route('/wmds/v2/engine/post/validate_attachment_guide', type='json', auth='user', methods=['POST'], csrf=True)
    def validate_attachment_guide(self, **kw):
        try:
            attachment_id = kw.get("attachment_id")
            if not attachment_id:
                return {'error': 'Not found', 'message': 'ID is required'}

            ei_tag = request.env["sale.order.ei"].sudo().search([
                ('display_name_custom', '=', attachment_id)
            ], limit=1)

            if not ei_tag and '/' in attachment_id:
                parts = attachment_id.split('/')
                if len(parts) == 2:
                    so_name, seq_str = parts
                    try:
                        seq = int(seq_str)
                        so = request.env['sale.order'].sudo().search([('name', '=', so_name)], limit=1)
                        if so and 0 < seq <= so.ei_total:
                            sister_ei = request.env["sale.order.ei"].sudo().search([
                                ('so_id', '=', so.id)
                            ], order='id desc', limit=1)
                            create_vals = {
                                'so_id': so.id,
                                'sequence_number': seq,
                                'dispatched': False,
                            }
                            if sister_ei:
                                sister_info = sister_ei._wmds_get_staging_info()
                                if 'on_bin' in ei_tag._fields:
                                    create_vals.update({
                                        'on_bin': sister_info.get('on_bin', False),
                                        'bin_id': sister_info.get('bin_id', False),
                                    })
                                if 'on_dock' in ei_tag._fields:
                                    create_vals.update({
                                        'on_dock': sister_info.get('on_dock', False),
                                        'dock_id': sister_info.get('dock_id', False),
                                    })
                            ei_tag = request.env["sale.order.ei"].sudo().create(create_vals)
                            _logger.info(f"Auto-creada EI {attachment_id} en validate_attachment_guide para SO {so.name}")
                    except ValueError:
                        pass

            if ei_tag:
                so_eis = request.env["sale.order.ei"].sudo().search([('so_id', '=', ei_tag.so_id.id)])
                already_processed_count = sum(
                    1 for t in so_eis
                    if t.dispatched or t._wmds_get_staging_info().get('on_bin') or t._wmds_get_staging_info().get('on_dock')
                )
                dispatched_count = sum(1 for t in so_eis if t.dispatched)
                info = ei_tag._wmds_get_staging_info()

                res = {
                    "valid": True,
                    "so": ei_tag.so_id.name,
                    "so_state": ei_tag.so_id.state,
                    "name": ei_tag.display_name_custom,
                    "total": ei_tag.so_id.ei_total,
                    "current": ei_tag.sequence_number,
                    "processed_count": already_processed_count,
                    "dispatched_count": dispatched_count,
                    "state": {
                        "on_bin": info.get('on_bin', False),
                        "bin_name": info.get('bin_name', False),
                        "on_dock": info.get('on_dock', False),
                        "dock_name": info.get('dock_name', False),
                        "dispatched": ei_tag.dispatched
                    }
                }
                res.update(ei_tag._wmds_scan_extra_values())
                return res

            return {"valid": False}

        except Exception as e:
            return {"error": f"{str(e)}\n{traceback.format_exc()}"}

    @http.route('/wmds/v2/engine/get/search_manual_dispatch', type='json', auth='user', methods=['POST'], csrf=True)
    def search_manual_dispatch(self, **kw):
        try:
            term = kw.get('term')
            if not term:
                return []

            so_model = request.env['sale.order'].sudo()
            fields_list = so_model._fields
            has_tracking_field = 'yuju_carrier_tracking_ref' in fields_list
            has_carrier_rel = 'carrier_selection_relational' in fields_list

            domain = [('name', 'ilike', term)]
            if has_tracking_field:
                domain = ['|'] + domain + [('yuju_carrier_tracking_ref', 'ilike', term)]

            ei_tags = request.env["sale.order.ei"].sudo().search([('display_name_custom', 'ilike', term)])
            if ei_tags:
                domain = ['|'] + domain + [('id', 'in', ei_tags.mapped('so_id').ids)]

            orders = so_model.search(domain, limit=10)

            res = []
            for so in orders:
                so_ei_tags = request.env["sale.order.ei"].sudo().search([('so_id', '=', so.id)])
                eis = []
                for tag in so_ei_tags:
                    info = tag._wmds_get_staging_info()
                    status = "Pendiente"
                    location = ""
                    if tag.dispatched:
                        status = "Despachado"
                    elif info.get('on_dock'):
                        status = "En Dock"
                        location = info.get('dock_name') or ''
                    elif info.get('on_bin'):
                        status = "En Bin"
                        location = info.get('bin_name') or ''

                    eis.append({
                        "name": tag.display_name_custom,
                        "status": status,
                        "location": location,
                        "on_dock": info.get('on_dock', False),
                        "dock_id": info.get('dock_id', False),
                        "dock_name": info.get('dock_name', False),
                    })

                pickings = request.env['stock.picking'].sudo().search([('sale_id', '=', so.id)])
                moves = pickings.mapped('move_ids')
                products = [{
                    "name": move.product_id.display_name,
                    "qty": move.product_uom_qty,
                    "qty_done": move.quantity,
                    "state": move.state
                } for move in moves]

                res.append({
                    "id": so.id,
                    "name": so.name,
                    "is_wholesale": so.data_is_wholesale_sale,
                    "carrier": so.carrier_selection_relational.name if has_carrier_rel and so.carrier_selection_relational else "N/A",
                    "tracking": so.yuju_carrier_tracking_ref if has_tracking_field else "N/A",
                    "eis": eis,
                    "products": products
                })
            return res
        except Exception as e:
            _logger.error(f"Error in search_manual_dispatch: {e}")
            return {"error": str(e)}
