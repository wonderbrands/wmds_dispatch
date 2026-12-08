# -*- coding: utf-8 -*-
import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class WmdsDispatchSession(models.Model):
    """Sesión del operador con estado active/completed/cancelled."""
    _name = 'wmds.dispatch.session'
    _description = 'Sesión de Despacho WMDs'
    _order = 'date_start desc'

    operator_id = fields.Many2one('res.users', string='Operador', required=True, index=True)
    operator_login = fields.Char(string='Login del Operador', related='operator_id.login', store=True)
    operator_name = fields.Char(string='Nombre del Operador', related='operator_id.name', store=True)
    state = fields.Selection([
        ('active', 'Activa'),
        ('completed', 'Completada'),
        ('cancelled', 'Cancelada'),
    ], string='Estado', default='active', required=True, index=True)
    date_start = fields.Datetime(string='Fecha de Inicio', default=fields.Datetime.now, required=True)
    date_end = fields.Datetime(string='Fecha de Cierre')
    line_ids = fields.One2many('wmds.dispatch.session.line', 'session_id', string='Líneas de Escaneo')
    line_count = fields.Integer(string='Total Líneas', compute='_compute_line_count', store=True)

    carrier_id = fields.Many2one("carriers.list", string="Carrier de sesión")
    carrier_name_session = fields.Char(related="carrier_id.name", store=True, string="Carrier")

    @api.depends('line_ids')
    def _compute_line_count(self):
        for record in self:
            record.line_count = len(record.line_ids)

    def _get_so_summary(self):
        """Agrupa las líneas de la sesión por SO para el resumen en la hoja de salida PDF."""
        self.ensure_one()
        summary = {}
        for line in self.line_ids.sorted('scan_datetime'):
            if line.so_name not in summary:
                summary[line.so_name] = {
                    'so_name': line.so_name,
                    'carrier_name': line.carrier_name or '',
                    'product_name': line.product_name or '',
                    'total_ei': line.total_ei,
                    'scanned_count': 0,
                }
            summary[line.so_name]['scanned_count'] += 1
        return list(summary.values())

    def _wmds_after_line_removed(self, ei_name, so_name, cancelled_removal=False, operator=None):
        """Después de quitar una línea de la sesión (punto de extensión para complementos)."""
        return None

    def _wmds_on_session_released(self, lines):
        """Las líneas de la sesión se liberan sin despacharse (punto de extensión para complementos)."""
        return None


class WmdsDispatchSessionLine(models.Model):
    """Cada EI escaneada, con producto, carrier, fecha de escaneo."""
    _name = 'wmds.dispatch.session.line'
    _description = 'Línea de Sesión de Despacho WMDs'
    _order = 'scan_datetime desc'

    session_id = fields.Many2one('wmds.dispatch.session', string='Sesión', required=True, ondelete='cascade', index=True)
    ei_name = fields.Char(string='Etiqueta Interna (EI)', required=True)
    so_name = fields.Char(string='Orden de Venta', required=True)
    product_name = fields.Char(string='Producto')
    carrier_name = fields.Char(string='Carrier / Paquetería')
    scan_datetime = fields.Datetime(string='Fecha/Hora de Escaneo', default=fields.Datetime.now)
    sequence_number = fields.Integer(string='No. de Etiqueta')
    total_ei = fields.Integer(string='Total EI de la Orden')
    dispatched_count = fields.Integer(string='Despachados al momento del escaneo')

    def _wmds_extra_values(self):
        """Datos extra por línea para get_dispatch_session (punto de extensión)."""
        return {line.id: {} for line in self}
