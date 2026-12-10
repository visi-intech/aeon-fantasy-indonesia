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


class PosReceipt(models.Model):
    """
        This is an Odoo model for Point of Sale (POS).
        It creates a new model of pos.receipt for providing different types of
        receipt design.
    """
    _name = 'pos.receipt'
    _description = 'POS Receipts'

    name = fields.Char(string='Name', help='Name of the pos receipt')
    design_receipt = fields.Text(string='Receipt XML',
                                 help='Add your customised receipts for pos')

    # Template bawaan modul (data XML noupdate): xml id -> file data
    _VIT_DEFAULT_TEMPLATE_FILES = {
        'pos_receipt_posvit_default': 'data/pos_receipt_posvit_data.xml',
        'pos_receipt_design1': 'data/pos_receipt_design1_data.xml',
        'pos_receipt_design2_demo': 'data/pos_receipt_design2_data.xml',
    }

    is_vit_default_template = fields.Boolean(compute='_compute_is_vit_default_template')

    def _vit_default_xmlid_name(self):
        self.ensure_one()
        data = self.env['ir.model.data'].sudo().search([
            ('model', '=', self._name), ('res_id', '=', self.id),
            ('module', '=', 'custom_receipts_for_pos')], limit=1)
        return data.name if data.name in self._VIT_DEFAULT_TEMPLATE_FILES else False

    def _compute_is_vit_default_template(self):
        for rec in self:
            rec.is_vit_default_template = bool(rec.id and rec._vit_default_xmlid_name())

    # Label "Copy Receipt" -> "Copy Receipt (n)" (n = vit_reprint_count dari integrasi_pos).
    _VIT_COPY_LABEL_OLD = (
        '<span style="font-size:7pt; font-weight:900;">Copy Receipt</span>'
    )
    _VIT_COPY_LABEL_NEW = (
        '<t t-if="props.data.reprint_count">'
        '<span style="font-size:7pt; font-weight:900;">Copy Receipt (<t t-esc="props.data.reprint_count"/>)</span>'
        '</t><t t-else="">'
        '<span style="font-size:7pt; font-weight:900;">Copy Receipt</span>'
        '</t>'
    )

    @api.model
    def _vit_patch_copy_receipt_label(self):
        """Dijalankan setiap install/upgrade (data/pos_receipt_patch.xml). Template memakai
        noupdate, jadi hanya potongan label Copy Receipt yang diganti; isi lain tidak disentuh.
        Template yang sudah memakai reprint_count dilewati."""
        for rec in self.sudo().search([('design_receipt', 'like', 'Copy Receipt')]):
            text = rec.design_receipt or ''
            if 'reprint_count' in text or text.count(self._VIT_COPY_LABEL_OLD) != 1:
                continue
            rec.design_receipt = text.replace(self._VIT_COPY_LABEL_OLD, self._VIT_COPY_LABEL_NEW)
        return True

    def action_vit_load_default_template(self):
        """Isi Receipt XML dengan versi terbaru dari file data modul.
        Record template memakai noupdate, jadi upgrade modul tidak mengubah isinya;
        tombol ini cara menerapkan template terbaru secara sengaja (isi lama ditimpa)."""
        from lxml import etree
        from odoo.tools import file_open
        from odoo.exceptions import UserError
        for rec in self:
            name = rec._vit_default_xmlid_name()
            if not name:
                raise UserError("'%s' bukan template bawaan modul, tidak ada versi default." % rec.name)
            path = 'custom_receipts_for_pos/' + self._VIT_DEFAULT_TEMPLATE_FILES[name]
            with file_open(path, 'rb') as f:
                tree = etree.parse(f)
            node = tree.xpath("//record[@id=$rid]/field[@name='design_receipt']", rid=name)
            if not node or not (node[0].text or '').strip():
                raise UserError("Template default '%s' tidak ditemukan di %s." % (name, path))
            rec.design_receipt = node[0].text
        return True
