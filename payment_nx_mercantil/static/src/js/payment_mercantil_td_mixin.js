/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { rpc, RPCError } from "@web/core/network/rpc";
import { ConfirmationDialog } from '@web/core/confirmation_dialog/confirmation_dialog';

export default {

    /**
     * Display an error dialog.
     *
     * @private
     * @param {string} title - The title of the dialog.
     * @param {string} errorMessage - The error message.
     * @return {void}
     */
    _displayErrorDialog(title, errorMessage = '') {
        this.call('dialog', 'add', ConfirmationDialog, { title: title, body: errorMessage || "" });
    },    

    async getClientIdentify() {
        const clientData = {};
      
        // --- Obtener IP ---
        try {
          const response = await fetch('https://api.ipify.org?format=json');
          const ipData = await response.json();
          clientData.ipaddress = ipData.ip;
        } catch (e) {
          clientData.ipaddress = "N/A";
        }
      
        const isMobile = navigator.userAgentData ? navigator.userAgentData.mobile : /Mobi/i.test(navigator.userAgent);
      
        if (isMobile) {
          clientData.mobile = {};
          // --- Obtener datos de alta entropía ---
          if (navigator.userAgentData) {
              try {
                  const highEntropyValues = await navigator.userAgentData.getHighEntropyValues(["platform", "platformVersion", "model"]);
                  clientData.mobile.manufacturer = navigator.userAgentData.brands[0]?.brand || "N/A";
                  clientData.mobile.model = highEntropyValues.model || "N/A";
                  clientData.mobile.os_version = `${highEntropyValues.platform} ${highEntropyValues.platformVersion}` || "N/A";
              } catch(e) {
                  console.warn("No se pudieron obtener los detalles del móvil.");
              }
          }
          
          // --- Obtener Ubicación ---
          try {
            const location = await new Promise((resolve, reject) => {
              navigator.geolocation.getCurrentPosition(resolve, reject, { timeout: 5000 });
            });
            clientData.mobile.location = {
              lat: location.coords.latitude,
              lng: location.coords.longitude
            };
          } catch (e) {
            console.warn("No se pudo obtener la ubicación:", e.message);
            clientData.mobile.location = "Permiso denegado o no disponible";
          }
      
        } else {
          // Es un PC de escritorio
          if (navigator.userAgentData) {
              const primaryBrand = navigator.userAgentData.brands.find(b => !b.brand.includes("Not"));
              clientData.browser_agent = `${primaryBrand?.brand || 'N/A'} ${primaryBrand?.version || 'N/A'}`;
          } else {
              clientData.browser_agent = navigator.userAgent; // Fallback
          }
        }
      
        return clientData;
    },
    /**
     * Simulate a feedback from a payment provider and redirect the customer to the status page.
     *
     * @private
     * @param {object} processingValues - The processing values of the transaction.
     * @return {void}
     */
    async processPaymentCard(processingValues) {

        const clientIdentify = await this.getClientIdentify();
        
        let paymentDetails = {};
        let simulatedStateElem = null;
        let validationError = false;

        // Tarjeta de Débito - Campos específicos
        const cardInputElem = document.getElementById('mercantil_td_card_number');
        const nationalityInputElem = document.getElementById('mercantil_td_document_type');
        const customerInputElem = document.getElementById('mercantil_td_document');
        const cvvInputElem = document.getElementById('mercantil_td_cvv');
        const accountTypeInputElem = document.getElementById('mercantil_td_account_type');
        const expirationDateInputElem = document.getElementById('mercantil_td_expiration_date');
        //const expirationMonthInputElem = document.getElementById('mercantil_td_expiration_month');
        //const expirationYearInputElem = document.getElementById('mercantil_td_expiration_year');
        //simulatedStateElem = document.getElementById('simulated_payment_state');

        paymentDetails = {
            'card_number': cardInputElem?.value,
            'customer_id': nationalityInputElem?.value + customerInputElem?.value,
            'cvv': cvvInputElem?.value,
            'account_type': accountTypeInputElem?.value,
            //'expiration_month': expirationMonthInputElem?.value,
            //'expiration_year': expirationYearInputElem?.value,
            'expiration_date': expirationDateInputElem?.value,
        };

        // Validación específica para tarjeta de débito
        if (!cardInputElem || !customerInputElem || !cvvInputElem || !expirationDateInputElem) {
            validationError = true;
        }        
        
        // Validación de elementos DOM requeridos
        if (validationError) {
            const error = new RPCError();
            error.data = { message: _t("Faltan campos requeridos en el formulario de pago.") };
            throw error;
        }

        // Para forzar el error y entrar en el catch, puedes descomentar una de estas líneas:
        
        // Opción 1: Lanzar un RPCError personalizado
        // const customError = new RPCError();
        // customError.data = { message: _t("Error simulado desde Mercantil TD") };
        // throw customError;
        
        // Opción 2: Lanzar un error genérico
        // throw new Error("Error simulado desde processMercantilTDPayment");

        const getAuthResponse = await rpc('/payment/mercantil/getauth', {
            'reference': processingValues.reference,
            'card_number': paymentDetails.card_number || '',
            'customer_id': paymentDetails.customer_id || '',
            'provider_id': processingValues.provider_id,
            'client_information': clientIdentify,
        }).catch(error => {
            return Promise.reject(error)
        });        

        if (getAuthResponse.code == 200) {
            const paymentResponse = await rpc('/payment/mercantil/payment', {
                'reference': processingValues.reference,
                'provider_id': processingValues.provider_id,
                'payment_details': paymentDetails,
                'client_information': clientIdentify,
                'getauth_response': getAuthResponse.response,
            }).catch(error => {
                return Promise.reject(error)
            });

            await rpc('/payment/mercantil/simulate_payment', {
                'reference': processingValues.reference,
                'amount': processingValues.amount,
                'payment_details': JSON.stringify(paymentDetails),
                'simulated_state': simulatedStateElem.value,
                'code': paymentResponse.code,
            });
                
            window.location = '/payment/status';
        }        
 
    },

    /**
     * Simulate a feedback from a payment provider and redirect the customer to the status page.
     *
     * @private
     * @param {object} processingValues - The processing values of the transaction.
     * @return {void}
     */
    async processPaymentMobile(processingValues) {
        // Pago Móvil - Campos específicos
        const clientIdentify = await this.getClientIdentify();

        let paymentDetails = {};
        let validationError = false;

        const nationalityInputElem = document.getElementById('mercantil_c2p_document_type');
        const customerInputElem = document.getElementById('mercantil_c2p_document');
        const phoneInputElem = document.getElementById('mercantil_c2p_phone');
        const referenceInputElem = document.getElementById('mercantil_c2p_reference');
        const banksInputElem = document.getElementById('mercantil_c2p_banks');
        const otpInputElem = document.getElementById('mercantil_c2p_otp');
        //simulatedStateElem = document.getElementById('simulated_payment_state_pm');

        paymentDetails = {
            'destination_id': nationalityInputElem?.value + customerInputElem?.value,
            'destination_mobile_number': phoneInputElem?.value,
            'reference': referenceInputElem?.value,
            'destination_bank_id': banksInputElem?.value,
            'twofactor_auth': otpInputElem?.value,
        };

        // Validación específica para pago móvil
        if (!customerInputElem || !phoneInputElem || !referenceInputElem || !otpInputElem|| !banksInputElem) {
            validationError = true;
        }

        // Validación de elementos DOM requeridos
        if (validationError) {
            const error = new RPCError();
            error.data = { message: _t("Faltan campos requeridos en el formulario de pago.") };
            throw error;
        }

        const getAuthResponse = await rpc('/payment/mercantil/c2p', {
            'reference': processingValues.amount,
            'reference': processingValues.reference,
            'destination_id': paymentDetails.destination_id || '',
            'destination_mobile_number': paymentDetails.destination_mobile_number || '',
            'mobile_reference': paymentDetails.reference || '',
            'destination_bank_id': paymentDetails.destination_bank_id || '',
            'twofactor_auth': paymentDetails.twofactor_auth || '',
            'provider_id': processingValues.provider_id,
            'client_information': clientIdentify,
        }).catch(error => {
            return Promise.reject(error)
        }); 
    },

    async searchPaymentMobile(processingValues) {
        // Pago Móvil - Campos específicos
        const clientIdentify = await this.getClientIdentify();

        let paymentDetails = {};
        let validationError = false;

        const phoneInputElem = document.getElementById('mercantil_p2c_phone');
        const referenceInputElem = document.getElementById('mercantil_p2c_reference');
        const operationDateInputElem = document.getElementById('mercantil_p2c_operation_date');
        const amountInputElem = document.getElementById('mercantil_p2c_amount');
        //simulatedStateElem = document.getElementById('simulated_payment_state_pm');

        paymentDetails = {
            'destination_mobile_number': phoneInputElem?.value,
            'payment_reference': referenceInputElem?.value,
            'trx_date': operationDateInputElem?.value,
            'amount': amountInputElem?.value,
        };

        // Validación específica para pago móvil
        if (!phoneInputElem || !referenceInputElem || !operationDateInputElem || !amountInputElem) {
            validationError = true;
        }
        
        // Validación de elementos DOM requeridos
        if (validationError) {
            const error = new RPCError();
            error.data = { message: _t("Faltan campos requeridos en el formulario de pago.") };
            throw error;
        }
        
        const searchPaymentResponse = await rpc('/payment/mercantil/p2c', {
            'destination_mobile_number': paymentDetails.destination_mobile_number || '',
            'payment_reference': paymentDetails.payment_reference || '',
            'trx_date': paymentDetails.trx_date || '',
            'amount': paymentDetails.amount || '',
            'provider_id': processingValues.provider_id,
            'client_information': clientIdentify,
        }).catch(error => {
            return Promise.reject(error)
        });

        if (searchPaymentResponse.code == 200) {
            window.location = '/payment/status';
        } else {
            const error = new RPCError();
            error.data = { message: _t("Error al buscar el pago.") };
            throw error;
        }
    },

};
