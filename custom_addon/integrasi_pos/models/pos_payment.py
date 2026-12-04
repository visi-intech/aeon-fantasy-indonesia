import requests
from datetime import datetime, timedelta
import pytz
from odoo import models, fields, api, SUPERUSER_ID
from odoo.exceptions import UserError

class PoSPaymentInherit(models.Model):
    _inherit = 'pos.payment'

    nomor_kartu = fields.Char(string="Nomor Kartu", tracking=True)
    vit_voucher_note = fields.Char(string="Keterangan Voucher",
                                   help="Keterangan yang diisi kasir untuk payment method Is Voucher.")

    def _export_for_ui(self, payment):
        # Supaya keterangan tetap ada saat order lama dimuat ulang di POS (reprint/refund)
        result = super()._export_for_ui(payment)
        result['vit_voucher_note'] = payment.vit_voucher_note or ''
        return result


class PosOrderVoucherNote(models.Model):
    _inherit = 'pos.order'

    @api.model
    def _payment_fields(self, order, ui_paymentline):
        # Simpan keterangan voucher dari POS ke pos.payment
        fields_dict = super()._payment_fields(order, ui_paymentline)
        fields_dict['vit_voucher_note'] = ui_paymentline.get('vit_voucher_note') or False
        return fields_dict
