# -*- coding: utf-8 -*-
from odoo import api, fields, models


class StockMoveDispatch(models.Model):
    _inherit = "stock.move"

    qty_dispatched = fields.Float(string="Cantidad Despachada", default=0.0, tracking=True)
    qty_remaining = fields.Float(string="Cantidad Pendiente", compute="_compute_qty_remaining", store=True)

    @api.depends('qty_dispatched', 'quantity')
    def _compute_wmds_state(self):
        return super()._compute_wmds_state()

    def _wmds_compute_logistics_state(self):
        state = super()._wmds_compute_logistics_state()
        if state == 'in_stock' and self.qty_dispatched > 0 and self.qty_dispatched < self.quantity:
            return 'partially_dispatched'
        return state

    @api.depends('quantity', 'qty_dispatched')
    def _compute_qty_remaining(self):
        for move in self:
            move.qty_remaining = move.quantity - move.qty_dispatched

    def _wmds_apply_dispatch_qty(self, qty):
        for move in self:
            new_qty = (move.qty_dispatched or 0.0) + qty
            is_full = new_qty >= (move.quantity or 0.0)
            move.write({
                'qty_dispatched': new_qty,
                'dispatched': is_full,
            })
            if is_full:
                move._wmds_clear_staging()
