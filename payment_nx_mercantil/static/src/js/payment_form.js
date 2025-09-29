/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import publicWidget from '@web/legacy/js/public/public_widget';
import paymentForm from '@payment/js/payment_form';
import Mercantil from '@payment_nx_mercantil/js/payment_mercantil_td_mixin';

publicWidget.registry.PaymentForm.include({
    events: Object.assign({}, publicWidget.Widget.prototype.events, {
        'click [name="o_payment_radio"]': '_selectPaymentOption',
        'click [name="o_payment_delete_token"]': '_fetchTokenData',
        'click [name="o_payment_expand_button"]': '_hideExpandButton',
        'click [name="o_payment_submit_button"]': '_submitForm',
        // 👇 TU NUEVO EVENTO AQUÍ
        'click .js_mercantil_getauth': '_onGetAuthClick',
    }),
    async _selectPaymentOption(ev) {
        // Show the inputs in case they have been hidden.
        this._showInputs();

        // Disable the submit button while preparing the inline form.
        this._disableButton();

        // Unfold and prepare the inline form of the selected payment option.
        const checkedRadio = ev.target;
        await this._expandInlineForm(checkedRadio);
        const option = this._getPaymentOptionId(checkedRadio)
        const data = await this.orm.searchRead("payment.method",[["id", "=", option]],['use_otp'])
        // Re-enable the submit button after the inline form has been prepared.
        if (!data[0].use_otp) this._enableButton(false);
    },
    _onGetAuthClick: async function (ev) {
        ev.preventDefault();
        const $button = $(ev.currentTarget);
        this._hideInputs()
        alert("GHOlasldad")
        /* const $form = $button.closest('.o_payment_method_mercantil');

        const email = $form.find('[name="mercantil_email"]').val();
        if (!email) {
            alert(_t("Por favor ingresa tu correo electrónico."));
            return;
        }

        try {
            const result = await rpc('/payment/mercantil/getauth', {
                email: email,
                reference: this.paymentContext.reference,
                amount: this.paymentContext.amount,
            });

            if (result.success) {
                $form.find('.js_mercantil_otp_fields').removeClass('d-none');
                $button.prop('disabled', true).text(_t("OTP enviado"));
            } else {
                alert(_t("Error: ") + (result.error || ""));
            }
        } catch (error) {
            console.error(error);
            alert(_t("No se pudo enviar el OTP."));
        } */
    },

})

paymentForm.include({

    // #=== DOM MANIPULATION ===#

    /**
     * Prepare the inline form of Demo for direct payment.
     *
     * @override method from @payment/js/payment_form
     * @private
     * @param {number} providerId - The id of the selected payment option's provider.
     * @param {string} providerCode - The code of the selected payment option's provider.
     * @param {number} paymentOptionId - The id of the selected payment option
     * @param {string} paymentMethodCode - The code of the selected payment method, if any.
     * @param {string} flow - The online payment flow of the selected payment option.
     * @return {void}
     */
    async _prepareInlineForm(providerId, providerCode, paymentOptionId, paymentMethodCode, flow) {
        if (providerCode !== 'mercantil_td') {
            this._super(...arguments);
            return;
        } else if (flow === 'token') {
            return;
        }
        this._setPaymentFlow('direct');
    },

    // #=== PAYMENT FLOW ===#

    /**
     * Simulate a feedback from a payment provider and redirect the customer to the status page.
     *
     * @override method from payment.payment_form
     * @private
     * @param {string} providerCode - The code of the selected payment option's provider.
     * @param {number} paymentOptionId - The id of the selected payment option.
     * @param {string} paymentMethodCode - The code of the selected payment method, if any.
     * @param {object} processingValues - The processing values of the transaction.
     * @return {void}
     */
    async _processDirectFlow(providerCode, paymentOptionId, paymentMethodCode, processingValues) {
        if (providerCode !== 'mercantil_td') {
            this._super(...arguments);
            return;
        }

        if (paymentMethodCode === 'mercantil_td') {
            await Mercantil.processPaymentCard(processingValues).catch(error => {
                console.log('Error capturado en _processDirectFlow de payment_nx_mercantil:', error);
                this._displayErrorDialog(_t("Payment processing failed"), error.data.message);
                this._enableButton(true);
            });
        }
        else if (paymentMethodCode === 'mercantil_p2c') {
            await Mercantil.searchPaymentMobile(processingValues, paymentMethodCode).catch(error => {
                console.log('Error capturado en _processDirectFlow de payment_nx_mercantil:', error);
                this._displayErrorDialog(_t("Payment processing failed"), error.data.message);
                this._enableButton(true);
            });
        }
        else if (paymentMethodCode === 'mercantil_c2p') {
            await Mercantil.processPaymentMobile(processingValues, paymentMethodCode).catch(error => {
                console.log('Error capturado en _processDirectFlow de payment_nx_mercantil:', error);
                this._displayErrorDialog(_t("Payment processing failed"), error.data.message);
                this._enableButton(true);
            });
        }
    },

});
