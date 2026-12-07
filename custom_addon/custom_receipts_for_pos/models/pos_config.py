# -*- coding: utf-8 -*-
################################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2024-TODAY Cybrosys Technologies(<https://www.cybrosys.com>).
#    Author: Sadique Kottekkat (<https://www.cybrosys.com>)
#
#    This program is free software: you can modify
#    it under the terms of the GNU Affero General Public License (AGPL) as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
################################################################################
from odoo import api, fields, models


class PosConfig(models.Model):
    """
        This is an Odoo model for Point of Sale (POS).
        It inherits the 'pos.config' model to add new fields.
    """
    _inherit = 'pos.config'

    receipt_design = fields.Many2one('pos.receipt', string='Receipt Design',
                                     default=lambda self: self._default_receipt_design(),
                                     help='Choose any receipt design')
    design_receipt = fields.Text(related='receipt_design.design_receipt',
                                 string='Receipt XML')
    logo = fields.Binary(related='company_id.logo', string='Logo',
                         readonly=False)
    is_custom_receipt = fields.Boolean(string='Is Custom Receipt', default=True,
                                       help='Indicates the receipt  design is '
                                            'custom or not')

    # Header struk per POS (dibaca template lewat props.pos.config.*)
    receipt_logo = fields.Binary(string='Logo Struk', attachment=True,
                                 help='Logo di header struk POS ini. Kosong = tanpa logo.')
    receipt_address = fields.Text(string='Alamat Struk',
                                  help='Alamat di header struk POS ini (boleh beberapa baris). '
                                       'Kosong = pakai alamat company.')
    receipt_phone = fields.Char(string='No. Telp Struk',
                                help='No. telepon di header struk POS ini. '
                                     'Kosong = pakai no. telepon company.')
    # Nama vit_ supaya tidak bentrok dengan field bawaan Odoo pos.config.receipt_footer
    vit_receipt_footer = fields.Text(string='Footer Struk',
                                     help='Teks footer struk POS ini (boleh beberapa baris). '
                                          'Kosong = pakai footer bawaan / alamat company.')

    @api.model
    def _default_receipt_design(self):
        """POS baru otomatis memakai template default 'POSVIT 58mm'."""
        return self.env.ref('custom_receipts_for_pos.pos_receipt_posvit_default',
                            raise_if_not_found=False)
