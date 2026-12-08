import base64
import io
from collections import OrderedDict

import xlsxwriter

from odoo import _, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_round

# Baris 1 = nama kolom template DTW SAP, baris 2 = nama field SAP
SAP_HEADER_1 = ['ParentKey', 'Date', 'ItemCode', 'ItemDescription', 'Quantity', 'PriceAfterVAT',
                'Currency', 'Rate', 'WarehouseCode', 'TreeType', 'VatGroup', 'CostingCode',
                'CostingCode2', 'CostingCode3', 'CostingCode4', 'CostingCode5', 'Nett', 'Tax']
SAP_HEADER_2 = ['DocNum', 'Date', 'ItemCode', 'Dscription', 'Quantity', 'PriceAfVAT',
                'Currency', 'Rate', 'WhsCode', 'TreeType', 'VatGroup', 'OcrCode',
                'OcrCode2', 'OcrCode3', 'OcrCode4', 'OcrCode5', 'Nett', 'Tax']


class AccountAnalyticPlan(models.Model):
    _inherit = 'account.analytic.plan'

    vit_sap_costing_dim = fields.Selection(
        [('1', 'CostingCode (OcrCode)'),
         ('2', 'CostingCode2 (OcrCode2)'),
         ('3', 'CostingCode3 (OcrCode3)'),
         ('4', 'CostingCode4 (OcrCode4)'),
         ('5', 'CostingCode5 (OcrCode5)')],
        string="Kolom SAP",
        help="Kolom CostingCode pada Export Invoice SAP yang diisi dari analytic account plan ini.")


class ExportSapInvoiceWizard(models.TransientModel):
    _name = 'vit.export.sap.invoice.wizard'
    _description = 'Export Invoice ke Excel (template SAP)'

    date_from = fields.Date(string="Dari Tanggal", required=True, default=fields.Date.context_today)
    date_to = fields.Date(string="Sampai Tanggal", required=True, default=fields.Date.context_today)
    journal_ids = fields.Many2many(
        'account.journal', string="Journal",
        domain=[('type', '=', 'sale')],
        help="Kosongkan untuk semua journal penjualan.")
    pos_only = fields.Boolean(string="Hanya invoice dari POS", default=True)
    group_mode = fields.Selection(
        [('grouped', 'Digabung per tanggal + produk'),
         ('line', 'Per baris invoice')],
        string="Mode Baris", required=True, default='grouped',
        help="Digabung: baris dengan tanggal, produk, gudang, harga, pajak dan analytic yang sama "
             "dijumlahkan quantity-nya.")
    file_data = fields.Binary(string="File", readonly=True, attachment=False)
    file_name = fields.Char(string="Nama File", readonly=True)

    # ------------------------------------------------------------------ data
    def _get_move_lines(self):
        domain = [
            ('move_id.move_type', 'in', ('out_invoice', 'out_refund')),
            ('move_id.state', '=', 'posted'),
            ('move_id.invoice_date', '>=', self.date_from),
            ('move_id.invoice_date', '<=', self.date_to),
            ('display_type', '=', 'product'),
            ('product_id', '!=', False),
        ]
        if self.journal_ids:
            domain.append(('move_id.journal_id', 'in', self.journal_ids.ids))
        if self.pos_only:
            domain.append(('move_id.pos_order_ids', '!=', False))
        return self.env['account.move.line'].search(domain, order='date, move_id, sequence, id')

    def _costing_codes(self, line):
        """CostingCode 1..5 dari analytic distribution baris invoice."""
        codes = [''] * 5
        if not line.analytic_distribution:
            return codes
        account_ids = set()
        for key in line.analytic_distribution:
            account_ids.update(int(a) for a in str(key).split(',') if a.strip().isdigit())
        accounts = self.env['account.analytic.account'].browse(list(account_ids)).exists()
        for account in accounts:
            dim = account.root_plan_id.vit_sap_costing_dim
            if dim:
                codes[int(dim) - 1] = account.code or account.name or ''
        return codes

    def _warehouse_code(self, line):
        move = line.move_id
        order = move.pos_order_ids[:1]
        warehouse = order.config_id.picking_type_id.warehouse_id if order else False
        if not warehouse and 'sale_line_ids' in line._fields:
            sale_order = line.sale_line_ids[:1].order_id
            if sale_order and 'warehouse_id' in sale_order._fields:
                warehouse = sale_order.warehouse_id
        return (warehouse.code or '') if warehouse else ''

    def _line_values(self, line):
        move = line.move_id
        currency = move.currency_id
        digits = currency.decimal_places
        sign = -1 if move.move_type == 'out_refund' else 1
        qty = line.quantity or 0.0
        unit_total = line.price_total / qty if qty else line.price_total
        unit_nett = line.price_subtotal / qty if qty else line.price_subtotal
        if currency == move.company_id.currency_id or not line.currency_rate:
            rate = 1
        else:
            rate = float_round(1.0 / line.currency_rate, 6)
        costing = self._costing_codes(line)
        return {
            'parent_key': '',
            'date': move.invoice_date,
            'item_code': line.product_id.default_code or '',
            'description': line.product_id.name or line.name or '',
            'quantity': sign * qty,
            'price_after_vat': float_round(unit_total, digits),
            'currency': currency.name,
            'rate': rate,
            'warehouse': self._warehouse_code(line),
            'tree_type': 'N',
            'vat_group': ','.join(line.tax_ids.mapped('name')),
            'costing': costing,
            'nett': float_round(unit_nett, digits),
            'tax': float_round(unit_total - unit_nett, digits),
            'refs': {move.name},
        }

    def _prepare_rows(self):
        rows = OrderedDict()
        for line in self._get_move_lines():
            vals = self._line_values(line)
            if self.group_mode == 'line':
                rows[line.id] = vals
                continue
            key = (vals['date'], line.product_id.id, vals['warehouse'], vals['price_after_vat'],
                   vals['currency'], vals['rate'], vals['vat_group'], tuple(vals['costing']),
                   vals['nett'], vals['tax'])
            if key in rows:
                rows[key]['quantity'] += vals['quantity']
                rows[key]['refs'] |= vals['refs']
            else:
                rows[key] = vals
        result = [r for r in rows.values() if r['quantity']]
        # addon SAP membuat 1 AR Invoice per Warehouse + Tanggal: urutkan agar barisnya berkelompok
        result.sort(key=lambda r: (r['warehouse'], r['date'], r['item_code']))
        return result

    def _validate_rows(self, rows):
        """Validasi sesuai FDD Addon Uploader SAP, supaya file tidak ditolak saat upload."""
        checks = [
            ('item_code', _("ItemCode kosong (isi Internal Reference produk)")),
            ('warehouse', _("WarehouseCode kosong (isi Short Name gudang POS)")),
            ('vat_group', _("VatGroup kosong (baris invoice tanpa pajak)")),
        ]
        problems = []
        for vals in rows:
            label = "%s %s [%s] (%s)" % (vals['date'].strftime('%d/%m/%Y'), vals['description'],
                                         vals['item_code'] or '-', ', '.join(sorted(vals['refs'])))
            for field, msg in checks:
                if not vals[field]:
                    problems.append("- %s: %s" % (msg, label))
            if not vals['costing'][3]:
                problems.append("- %s: %s" % (
                    _("CostingCode4 (Store) kosong; wajib untuk mapping Customer Code di SAP"), label))
            if vals['quantity'] < 0:
                problems.append("- %s: %s" % (
                    _("Quantity minus (retur lebih besar dari penjualan); addon SAP hanya membuat AR Invoice"),
                    label))
        if problems:
            more = len(problems) - 30
            extra = _("\n... dan %s masalah lain") % more if more > 0 else ""
            raise UserError(_("Data belum bisa di-export ke format SAP:\n\n%s%s") % (
                "\n".join(problems[:30]), extra))

    # ----------------------------------------------------------------- excel
    def action_export(self):
        self.ensure_one()
        if self.date_from > self.date_to:
            raise UserError(_("Tanggal awal tidak boleh lebih besar dari tanggal akhir."))
        rows = self._prepare_rows()
        if not rows:
            raise UserError(_("Tidak ada data invoice pada periode tersebut."))
        self._validate_rows(rows)

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Lines')
        head = workbook.add_format({'bold': False})
        text = workbook.add_format({'num_format': '@'})
        number = workbook.add_format({'num_format': 'General'})

        for col, (h1, h2) in enumerate(zip(SAP_HEADER_1, SAP_HEADER_2)):
            sheet.write(0, col, h1, head)
            sheet.write(1, col, h2, head)

        for r, vals in enumerate(rows, start=2):
            data = [vals['parent_key'], vals['date'].strftime('%d/%m/%Y'), vals['item_code'],
                    vals['description'], vals['quantity'], vals['price_after_vat'], vals['currency'],
                    vals['rate'], vals['warehouse'], vals['tree_type'], vals['vat_group']] \
                + vals['costing'] + [vals['nett'], vals['tax']]
            for col, value in enumerate(data):
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    sheet.write_number(r, col, value, number)
                else:
                    sheet.write_string(r, col, value or '', text)

        widths = [10, 12, 12, 35, 9, 12, 9, 6, 14, 9, 10, 12, 12, 12, 12, 12, 12, 10]
        for col, width in enumerate(widths):
            sheet.set_column(col, col, width)
        workbook.close()

        name = 'Export_Invoice_SAP_%s_%s.xlsx' % (self.date_from.strftime('%Y%m%d'), self.date_to.strftime('%Y%m%d'))
        self.write({'file_data': base64.b64encode(output.getvalue()), 'file_name': name})
        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/?model=%s&id=%s&field=file_data&filename_field=file_name&download=true'
                   % (self._name, self.id),
            'target': 'self',
        }
