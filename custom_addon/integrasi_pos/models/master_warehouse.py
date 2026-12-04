from odoo import models


class MasterWarehouse(models.Model):
    # Model & field didefinisikan di dev_pos (dibutuhkan stock.picking.target_location).
    # _inherit tetap dipertahankan agar xmlid integrasi_pos.model_master_warehouse
    # (dipakai ir.model.access.csv) tetap ada.
    _inherit = 'master.warehouse'
