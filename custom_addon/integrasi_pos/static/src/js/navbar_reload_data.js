/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
import { PosStore } from "@point_of_sale/app/store/pos_store";
import { ConfirmPopup } from "@point_of_sale/app/utils/confirm_popup/confirm_popup";
import { Navbar } from "@point_of_sale/app/navbar/navbar";



patch(PosStore.prototype, {
    /**
     * Port dari PosStore.reloadData Odoo 19, disesuaikan ke Odoo 17.
     *
     * Odoo 17 mengambil data master (produk, partner, pricelist, setting) dari
     * server lewat `load_pos_data` setiap POS dibuka, jadi memuat ulang halaman
     * sudah cukup. Beda dengan Odoo 19:
     *  - tidak ada IndexedDB / limited_loading, jadi tidak ada mode Limited/Full;
     *  - localStorage TIDAK dihapus: order draft ("unpaid_orders") dan order paid
     *    yang belum terkirim ("orders") disimpan di sana dan di-restore saat start.
     *
     * @returns {Promise<boolean>} true kalau reload dijalankan
     */
    async reloadData() {
        // 1. Server harus terjangkau, kalau tidak halaman baru tidak bisa dimuat.
        try {
            await this.env.services.rpc("/web/webclient/version_info", {});
        } catch (error) {
            this.env.services.pos_notification.add(
                _t("Tidak bisa reload: server tidak terjangkau. Cek koneksi lalu coba lagi."),
                5000
            );
            return false;
        }

        // 2. Kirim order yang sudah dibayar ke server.
        try {
            await this.push_orders();
        } catch (error) {
            console.warn("Reload Data: gagal mengirim order ke server", error);
        }

        // 3. Order paid yang masih tertinggal tetap aman di localStorage dan dikirim
        //    ulang saat POS start, tapi kasir perlu tahu dan boleh membatalkan.
        const pending = this.db.get_orders().length;
        if (pending > 0) {
            const { confirmed } = await this.popup.add(ConfirmPopup, {
                title: _t("Ada Order Belum Terkirim"),
                body: _t(
                    "Masih ada %s order yang sudah dibayar tapi belum terkirim ke server. " +
                        "Order tetap tersimpan di browser ini dan akan dikirim ulang setelah " +
                        "POS dimuat. Tetap reload?",
                    pending
                ),
                confirmText: _t("Tetap Reload"),
                cancelText: _t("Batal"),
            });
            if (!confirmed) {
                return false;
            }
        }

        // 4. Pastikan order draft yang terbuka tersimpan (best effort).
        for (const order of this.get_order_list()) {
            try {
                order.save_to_db();
            } catch (error) {
                console.warn("Reload Data: gagal menyimpan order draft", error);
            }
        }

        window.location.reload();
        return true;
    },
});



patch(Navbar.prototype, {
    /**
     * Dipanggil dari item burger menu "Reload Data": konfirmasi dulu, lalu
     * jalankan PosStore.reloadData.
     */
    async reloadPosData() {
        if (this._vitReloading) {
            return;
        }
        this._vitReloading = true;
        try {
            const { confirmed } = await this.popup.add(ConfirmPopup, {
                title: _t("Reload Data"),
                body: _t(
                    "POS akan dimuat ulang untuk mengambil data terbaru dari server " +
                        "(produk, harga, promo, pelanggan, dan setting). " +
                        "Order yang sedang dibuat tetap tersimpan."
                ),
                confirmText: _t("Reload"),
                cancelText: _t("Batal"),
            });
            if (confirmed) {
                await this.pos.reloadData();
            }
        } finally {
            this._vitReloading = false;
        }
    },
});
