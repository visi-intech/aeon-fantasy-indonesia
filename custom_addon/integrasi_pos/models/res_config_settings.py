from odoo import models, fields, api
import json

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # Field bekas modul pos_receipt_extend (sudah dihapus dari repo). View settings lamanya
    # masih tersimpan di DB dan masih mereferensikan field ini, jadi field harus tetap ada
    # supaya halaman Settings bisa dibuka. Hapus blok ini setelah view yatimnya dibersihkan.
    customer_details = fields.Boolean(string="Customer Details", config_parameter="pos_receipt_extend.customer_details")
    customer_name = fields.Boolean(string="Customer Name", config_parameter="pos_receipt_extend.customer_name")
    customer_address = fields.Boolean(string="Customer Address", config_parameter="pos_receipt_extend.customer_address")
    customer_mobile = fields.Boolean(string="Customer Mobile", config_parameter="pos_receipt_extend.customer_mobile")
    customer_phone = fields.Boolean(string="Customer Phone", config_parameter="pos_receipt_extend.customer_phone")
    customer_email = fields.Boolean(string="Customer Email", config_parameter="pos_receipt_extend.customer_email")
    customer_vat = fields.Boolean(string="Customer Vat", config_parameter="pos_receipt_extend.customer_vat")

    vit_reward_popup_on_add = fields.Boolean(
        "Reward Popup on Add Product",
        config_parameter="pos.vit_reward_popup_on_add",
        help="Setelah kasir menambah produk (klik / scan), tampilkan popup pilih promo / voucher "
             "untuk reward diskon dengan Discount Applicability = Order. Diskon tersebut tidak lagi "
             "diterapkan otomatis, kasir yang memilih.",
    )

    def set_values(self):
        super(ResConfigSettings, self).set_values()
        config = self.env['ir.config_parameter'].sudo()
        config.set_param('pos.manager_id', self.manager_id.id if self.manager_id else False)

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        config = self.env['ir.config_parameter'].sudo()
        manager_id = config.get_param('pos.manager_id')
        res.update(
            manager_id=int(manager_id) if manager_id and manager_id.isdigit() else False,
        )
        return res
    
    @api.model
    def get_config_settings(self):
        try:
            config = self.env['ir.config_parameter'].sudo()
            manager_id = config.get_param('pos.manager_id')
            manager = self.env['hr.employee'].browse(int(manager_id)) if manager_id and manager_id.isdigit() else None

            return {
                'manager_validation': config.get_param('pos.manager_validation') == 'True',
                'manager_id': {
                    'id': manager.id if manager else None,
                    'name': manager.name if manager else None,
                    'pin': manager.pin if manager and hasattr(manager, 'pin') else None,
                } if manager else None,
                'validate_closing_pos': config.get_param('pos.validate_closing_pos') == 'True',
                'validate_order_line_deletion': config.get_param('pos.validate_order_line_deletion') == 'True',
                'validate_discount': config.get_param('pos.validate_discount') == 'True',
                'validate_price_change': config.get_param('pos.validate_price_change') == 'True',
                'validate_order_deletion': config.get_param('pos.validate_order_deletion') == 'True',
                'validate_add_remove_quantity': config.get_param('pos.validate_add_remove_quantity') == 'True',
                'validate_payment': config.get_param('pos.validate_payment') == 'True',
                'validate_end_shift': config.get_param('pos.validate_end_shift') == 'True',
                'validate_refund': config.get_param('pos.validate_refund') == 'True',
                'validate_close_session': config.get_param('pos.validate_close_session') == 'True',
                'validate_void_sales': config.get_param('pos.validate_void_sales') == 'True',
                'validate_member_schedule': config.get_param('pos.validate_member_schedule') == 'True',
                'validate_prefix_customer': config.get_param('pos.validate_prefix_customer') == 'True',
                'one_time_password': config.get_param('pos.one_time_password') == 'True',
                'validate_discount_amount': config.get_param('pos.validate_discount_amount') == 'True',
                'multiple_barcode_activate': config.get_param('pos.multiple_barcode_activate') == 'True',
                'validate_pricelist': config.get_param('pos.validate_pricelist') == 'True',
                'validate_cash_drawer': config.get_param('pos.validate_cash_drawer') == 'True',
                'validate_reprint_receipt': config.get_param('pos.validate_reprint_receipt') == 'True',
                'validate_discount_button': config.get_param('pos.validate_discount_button') == 'True',
                'pricelist_configuration': config.get_param('pos.pricelist_configuration') == 'True',
                'allow_multiple_global_discounts': config.get_param('pos.allow_multiple_global_discounts') == 'True',
            }
        except Exception as e:
            return {'error': str(e)}