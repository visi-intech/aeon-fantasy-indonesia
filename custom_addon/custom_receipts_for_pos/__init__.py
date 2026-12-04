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
from . import models


def post_init_hook(env):
    """Saat modul di-INSTALL: pasang template 'POSVIT 58mm' ke semua POS.

    Hanya jalan sekali saat install (bukan saat upgrade), jadi pilihan
    template per POS yang dibuat belakangan tidak akan di-reset.
    """
    design = env.ref('custom_receipts_for_pos.pos_receipt_posvit_default',
                     raise_if_not_found=False)
    if design:
        env['pos.config'].with_context(active_test=False).search([]).write({
            'is_custom_receipt': True,
            'receipt_design': design.id,
        })
