from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
  

class IrSequence(models.Model):
    _inherit = 'ir.sequence'

    id_mc = fields.Char(string="ID MC", default=False)

    # Placeholder tambahan di prefix/suffix sequence, nilainya dari context:
    #   %(wh_code)s -> kode gudang (context 'vit_wh_code'), dipakai nomor End Shift
    _VIT_CONTEXT_PLACEHOLDERS = {'%(wh_code)s': 'vit_wh_code'}

    def _get_prefix_suffix(self, date=None, date_range=None):
        prefix, suffix = self.prefix or '', self.suffix or ''
        if not any(ph in prefix or ph in suffix for ph in self._VIT_CONTEXT_PLACEHOLDERS):
            return super()._get_prefix_suffix(date=date, date_range=date_range)
        for placeholder, ctx_key in self._VIT_CONTEXT_PLACEHOLDERS.items():
            value = str(self.env.context.get(ctx_key) or '').replace('%', '%%')
            prefix = prefix.replace(placeholder, value)
            suffix = suffix.replace(placeholder, value)
        # interpolasi tanggal tetap memakai logika bawaan Odoo, dengan prefix/suffix yang sudah diganti
        tmp = self.new({'name': self.name, 'prefix': prefix, 'suffix': suffix})
        return super(IrSequence, tmp)._get_prefix_suffix(date=date, date_range=date_range)

    # @api.model
    # def create(self, vals):
    #     # Panggil metode create asli untuk membuat record
    #     record = super(IrSequence, self).create(vals)
    #     # Ambil ID dari record yang baru saja dibuat
    #     sequence_id = record.id

    #     if sequence_id:
    #         # Dapatkan nilai dari stock.picking.type yang berhubungan
    #         if not vals.get('warehouse_name'):
    #             # Mencari semua record dari stock.picking.type
    #             picking_types = self.env['stock.picking.type'].search([])
    #             # Loop melalui hasil pencarian dan akses nilai warehouse_id
    #             for picking_type in picking_types:
    #                 warehouse_id = picking_type.warehouse_id

    #             #warehouses = self.env['stock.warehouse'].search([])
    #             warehouse = self.env['stock.warehouse'].browse(warehouse_id)
                
    #             #picking_type = self.env['stock.picking.type'].browse(picking_type_id)
    #             if picking_type and picking_type.warehouse_id:
    #                 vals['warehouse_name'] = picking_type.warehouse_id.name
    #             else:
    #                 vals['warehouse_name'] = 'VIT'
    #         else:
    #             vals['warehouse_name'] = 'WH name ada di vals'
    #     else:
    #         vals['warehouse_name'] = 'Belum dapet value sequence_id'

    #     return super(IrSequence, self).create(vals)
        