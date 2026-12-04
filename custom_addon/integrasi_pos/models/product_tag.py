from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
  

class ProductTagsInherit(models.Model):
    _inherit = 'product.tag'

    id_mc = fields.Char(string="ID MC", default=False)