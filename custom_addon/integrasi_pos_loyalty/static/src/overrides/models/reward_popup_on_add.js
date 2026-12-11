/** @odoo-module **/

/**
 * Reward diskon dipilih MANUAL oleh kasir lewat tombol "Reward".
 *
 * Aktif kalau setting "Reward Manual" (pos.vit_reward_popup_on_add) dicentang:
 *  - Reward diskon (Discount Applicability "Order", "Specific Products", "Cheapest Product")
 *    TIDAK di-auto-claim oleh _updateRewards, jadi tidak langsung masuk ke keranjang.
 *  - Tidak ada popup otomatis setelah tambah produk; kasir menekan tombol Reward
 *    kalau ingin menerapkan promo.
 *  - Reward free product dan eWallet tetap mengikuti perilaku bawaan Odoo.
 * Kalau setting tidak dicentang, perilaku bawaan Odoo (diskon diterapkan otomatis).
 *
 * File ini harus dimuat SETELAH reward_pos_override.js (override getClaimableRewards di sana
 * tidak memanggil super, jadi filter di bawah harus berada di atasnya).
 */

import { patch } from "@web/core/utils/patch";
import { Order } from "@point_of_sale/app/store/models";

const MANUAL_APPLICABILITY = ["order", "specific", "cheapest"];

function isManualDiscountReward(reward) {
    return (
        !!reward &&
        reward.reward_type === "discount" &&
        MANUAL_APPLICABILITY.includes(reward.discount_applicability) &&
        // ewallet itu pembayaran dari saldo, tetap diterapkan otomatis seperti bawaan Odoo
        reward.program_id?.program_type !== "ewallet"
    );
}

patch(Order.prototype, {
    _vitRewardManualEnabled() {
        return !!this.pos?.config?.vit_reward_popup_on_add;
    },

    getClaimableRewards(coupon_id = false, program_id = false, auto = false) {
        const result = super.getClaimableRewards(...arguments);
        if (auto && this._vitRewardManualEnabled()) {
            // auto=true hanya dipakai _updateRewards untuk auto-claim: sisihkan reward diskon
            // supaya dipilih kasir lewat tombol Reward.
            return result.filter(({ reward }) => !isManualDiscountReward(reward));
        }
        return result;
    },
});
