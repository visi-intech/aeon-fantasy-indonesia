/** @odoo-module **/

// Keterangan voucher per payment line (payment method dengan is_voucher = True).
// Popup pengisian ada di PaymentScreen.addNewPaymentLine (open_cash_drawer.js).

import { patch } from "@web/core/utils/patch";
import { Payment } from "@point_of_sale/app/store/models";

patch(Payment.prototype, {
    init_from_JSON(json) {
        super.init_from_JSON(...arguments);
        this.vit_voucher_note = json.vit_voucher_note || "";
    },

    export_as_JSON() {
        const json = super.export_as_JSON(...arguments);
        // Dibaca server di pos.order._payment_fields → pos.payment.vit_voucher_note
        json.vit_voucher_note = this.vit_voucher_note || "";
        return json;
    },

    export_for_printing() {
        const data = super.export_for_printing(...arguments);
        // Tersedia di template struk sebagai line.vit_voucher_note (opsional ditampilkan)
        data.vit_voucher_note = this.vit_voucher_note || "";
        return data;
    },
});
