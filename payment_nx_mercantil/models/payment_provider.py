# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from odoo.addons.payment_demo import const


class PaymentProvider(models.Model):
    _inherit = 'payment.provider'

    code = fields.Selection(
        selection_add=[('mercantil_td', 'Mercantil Venezuela')], 
        ondelete={'mercantil_td': 'set default'}
    )

    mercantil_td_client_id = fields.Char(
        string="Mercantil TD Key Id",
        help="The key solely used to identify the account with Mercantil TD.",
        required_if_provider='mercantil_td',
    )
    mercantil_td_merchant_id = fields.Char(
        string="Mercantil TD Merchant Id",
        required_if_provider='mercantil_td',
        groups='base.group_system',
    )
    mercantil_td_terminal_id = fields.Char(
        string="Mercantil TD Terminal Id",
        required_if_provider='mercantil_td',
        groups='base.group_system',
    )
    
    mercantil_td_url = fields.Char(
        string="Mercantil TD URL",
        required_if_provider='mercantil_td',
        groups='base.group_system',
    )
    
    mercantil_td_secret_key = fields.Char(
        string="Mercantil TD Secret Key to Encrypt",
        required_if_provider='mercantil_td',
        groups='base.group_system',
    )
    
    mercantil_td_origin_mobile_number = fields.Char(
        string="Mercantil TD Origin Mobile Number",
        required_if_provider='mercantil_td',
        groups='base.group_system',
    )

    mercantil_td_origin_identification = fields.Char(
        string="Mercantil TD Origin Identification",
        required_if_provider='mercantil_td',
        groups='base.group_system',
    )
    #=== COMPUTE METHODS ===#

    def _compute_feature_support_fields(self):
        """ Override of `payment` to enable additional features. """
        super()._compute_feature_support_fields()
        self.filtered(lambda p: p.code == 'mercantil_td').update({
            'support_express_checkout': True,
            'support_manual_capture': 'partial',
            'support_refund': 'partial',
            'support_tokenization': True,
        })

  

    def _get_default_payment_method_codes(self):
        """ Override of `payment` to return the default payment method codes. """
        default_codes = super()._get_default_payment_method_codes()
        if self.code != 'mercantil_td':
            return default_codes
        return const.DEFAULT_PAYMENT_METHOD_CODES
