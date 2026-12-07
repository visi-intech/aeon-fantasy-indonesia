/** @odoo-module **/

// Hapus "My Odoo.com account" dari menu user (pojok kanan atas).
// Import di bawah memastikan item bawaan Odoo sudah terdaftar sebelum dihapus.
import "@web/webclient/user_menu/user_menu_items";
import { registry } from "@web/core/registry";

const userMenuItems = registry.category("user_menuitems");
if (userMenuItems.contains("odoo_account")) {
    userMenuItems.remove("odoo_account");
}
