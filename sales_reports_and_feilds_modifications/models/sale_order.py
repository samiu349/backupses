from odoo import models, fields

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    project_id = fields.Many2one('project.project', string='Project')
    subject = fields.Char(string='Subject')
    contact_person_id = fields.Many2one('res.partner', string='Contact Person')
    employee_id = fields.Many2one('hr.employee', string='Salesperson')
