# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models

class LoyaltyHistory(models.Model):
    _inherit = 'loyalty.history'

    is_integrated = fields.Boolean(string="Integrated", default=False, readonly=True, tracking=True)
