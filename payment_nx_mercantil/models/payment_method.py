# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class PaymentMethod(models.Model):
    _inherit = 'payment.method'

    use_otp = fields.Boolean('Usa OTP')