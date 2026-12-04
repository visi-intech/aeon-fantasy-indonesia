from datetime import datetime, timedelta
from odoo import models, fields, api
from collections import defaultdict
from odoo.exceptions import UserError, AccessError

class WizardGenerateStockLedger(models.TransientModel):
    _inherit = 'wizard.generate.stock.ledger'

    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)
        return res

    def action_generate(self):
        self.env['balance.stock'].get_report_stock_akhir()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Stock Ledger',
            'res_model': 'balance.stock',
            'view_mode': 'tree',
            'target': 'current',
            'search_view_id': self.env.ref('dev_pos.view_balance_stock_search').id,
            'context': {},
        }

class ReportStockAkhir(models.Model):
    _inherit = 'balance.stock'

    def get_report_stock_akhir(self):
        cr = self.env.cr

        # Hapus data lama
        cr.execute("TRUNCATE balance_stock RESTART IDENTITY CASCADE;")

        # Query yang mencakup semua pergerakan stock termasuk transfer internal
        cr.execute("""
            WITH stock_moves AS (
                SELECT
                    sml.id,
                    sml.product_id,
                    sml.date,
                    sml.reference,
                    sml.location_id,
                    sml.location_dest_id,
                    sml.quantity,
                    src.usage as src_usage,
                    src.complete_name as src_name,
                    dest.usage as dest_usage,
                    dest.complete_name as dest_name
                FROM stock_move_line sml
                JOIN stock_location src ON src.id = sml.location_id
                JOIN stock_location dest ON dest.id = sml.location_dest_id
                WHERE sml.state = 'done'
            )
            SELECT
                product_id,
                DATE(date) AS date_stock,
                reference,
                location_id,
                location_dest_id,
                -- Stock OUT: keluar dari internal (baik ke internal lain maupun non-internal)
                COALESCE(SUM(
                    CASE 
                        WHEN src_usage = 'internal' 
                        THEN quantity 
                        ELSE 0 
                    END
                ), 0) AS stock_out,
                -- Stock IN: masuk ke internal (baik dari internal lain maupun non-internal)
                COALESCE(SUM(
                    CASE 
                        WHEN dest_usage = 'internal'
                        THEN quantity 
                        ELSE 0 
                    END
                ), 0) AS stock_in
            FROM stock_moves
            GROUP BY product_id, DATE(date), reference, location_id, location_dest_id
            ORDER BY product_id, date_stock, reference;
        """)

        rows = cr.fetchall()

        # Hitung cumulative stock & bulk insert
        last_stock_per_product = {}
        numbering_per_product = {}
        bulk_data = []

        for product_id, date_stock, reference, location_id, location_dest_id, stock_out, stock_in in rows:
            last_stock = last_stock_per_product.get(product_id, 0.0)
            stock_akhir = last_stock + stock_in - stock_out
            last_stock_per_product[product_id] = stock_akhir

            numbering_per_product[product_id] = numbering_per_product.get(product_id, 0) + 1

            bulk_data.append({
                'numbering': str(numbering_per_product[product_id]),
                'date_stock': date_stock,
                'reference': reference,
                'product_id': product_id,
                'stock_in': stock_in,
                'stock_out': stock_out,
                'stock_akhir': stock_akhir,
                'location_id': location_id,
                'location_dest_id': location_dest_id
            })

        if bulk_data:
            self.env['balance.stock'].create(bulk_data)

    @api.model
    def _scheduler_generate_stock_report(self):
        self.get_report_stock_akhir()