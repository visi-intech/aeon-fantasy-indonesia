from odoo import models, fields, api, _
import logging

_logger = logging.getLogger(__name__)

class LogNote(models.Model):
    _inherit = 'log.note'

    @api.autovacuum
    def _gc_old_log_notes(self):
        _logger.info("Running autovacuum for log.note...")

        # Ambil tanggal 2 bulan lalu
        try:
            limit_date = fields.Datetime.subtract(fields.Datetime.now(), months=2)
            domain = [('create_date', '<', fields.Datetime.to_string(limit_date))]
            records = self.sudo().search(domain)
            _logger.info(f"Found {len(records)} old log.note records to delete.")
            records.unlink()
        except Exception as e:
            _logger.error(f"Error during autovacuum for log.note: {e}")