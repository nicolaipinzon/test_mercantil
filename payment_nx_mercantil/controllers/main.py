# Part of Odoo. See LICENSE file for full copyright and licensing details.

from extras.nx_tools.payment_nx_mercantil.encrypt import encrypt_aes
from odoo import http
from odoo.exceptions import ValidationError
from odoo.http import request

from odoo.addons.payment_nx_mercantil import encrypt

import requests


class PayMentmercantilTDController(http.Controller):
    _mercantil_td_url = '/payment/mercantil/simulate_payment'
    # URLs de los endpoints de Mercantil TD
    GETAUTH_URL = '/payment/mercantil/getauth'
    PAYMENT_URL = '/payment/mercantil/payment'
    C2P_PAYMENT_URL = '/payment/mercantil/c2p'
    P2C_PAYMENT_URL = '/payment/mercantil/p2c'
    # Paths de los endpoints de Mercantil TD
    API_GETAUTH_PATH = 'payment/getauth'
    API_PAYMENT_PATH = 'payment/pay'
    API_C2P_PAYMENT_PATH = 'payment/c2p' ## MODIFICAR
    API_P2C_PAYMENT_PATH = 'mobile-payment/search' ## MODIFICAR

    DATA_TEST = [
        {   # TDD ???
            "customer_id": "V18366876",
            "card_number": "501878200066287386",
            "expiration_date": "2028/09",
            "cvv": "123"
        },
        {   # MASTERDEBIT
            "customer_id": "V13332488",
            "card_number": "5434642100024805",
            "expiration_date": "2028/09",
            "cvv": "123" # CVC Dinámico
        },
        {   # TDC MASTERCARD
            "customer_id": "V5220945",
            "card_number": "5304704300855540",
            "expiration_date": "2027/10",
            "cvv": "547"
        }
    ]
    

    @http.route(_mercantil_td_url, type='json', auth='public')
    def mercantil_td_simulate_payment(self, **data):
        """ Simulate the response of a payment request.

        :param dict data: The simulated notification data.
        :return: None
        """
        request.env['payment.transaction'].sudo()._handle_notification_data('mercantil_td', data)

    @http.route(GETAUTH_URL, type='json', auth='public')
    def mercantil_get_auth(self, **data):
        """
        Obtener el token de autenticación para Mercantil TD.

        :param dict data: Los datos de autenticación recibidos.
        :return: El token de autenticación o la respuesta del servicio.
        """
        provider_id = data.get('provider_id')
        if not provider_id:
            raise ValidationError("Falta el ID del proveedor.")

        provider = request.env['payment.provider'].browse(provider_id)
        if not provider or not provider.exists():
            raise ValidationError("Proveedor no encontrado.")
        
        url = provider.mercantil_td_url
        if not url:
            raise ValidationError("La URL de Mercantil TD no está configurada en el proveedor.")

        full_url = url.rstrip('/') + '/' + self.API_GETAUTH_PATH

        client_information = data.get('client_information', {})
        
        payload = {
            "merchant_identify": {
                "integratorId": "1",
                "merchantId": provider.mercantil_td_merchant_id or "150332",
                "terminalId": provider.mercantil_td_terminal_id or "1"
            },
            "client_identify": client_information
        }
        
        if provider.state != 'test':
            payload.update({
                "transaction_authInfo": {
                    "trx_type": data.get('trx_type', "solaut"),
                    "payment_method": "tdd",
                    "card_number": data.get('card_number'),
                    "customer_id": data.get('customer_id')
                }
            })
        else:
            payload.update({
                "transaction_authInfo": {
                    "trx_type": data.get('trx_type', "solaut"),
                    "payment_method": "tdd",
                    "card_number": self.DATA_TEST[1]['card_number'],
                    "customer_id": self.DATA_TEST[1]['customer_id']
                }
            })

        if not payload.get('transaction_authInfo', {}).get('card_number'):
            raise ValidationError("Falta el número de tarjeta.")
        if not payload.get('transaction_authInfo', {}).get('customer_id'):
            raise ValidationError("Falta el documento del cliente.")

        headers = {
            "X-IBM-Client-ID": provider.mercantil_td_client_id or "clientId",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        try:
            response = requests.post(full_url, json=payload, headers=headers, timeout=60)
            response.raise_for_status()
        except Exception as e:
            # Si la excepción tiene un response (por ejemplo, HTTPError de requests)
            status_code = getattr(e.response, 'status_code', 500) if hasattr(e, 'response') else 500
            try:
                error_json = e.response.json() if hasattr(e, 'response') else {"message": str(e)}
            except Exception:
                error_json = {"message": str(e.response.text)}
            # Lanzar ValidationError con un diccionario que JS pueda capturar
            raise ValidationError({
                "code": status_code,
                "message": f"Error al obtener autenticación de Mercantil TD: {str(error_json.get('error_list', error_json.get('message', str(e))))}"
            })

        return {'code': response.status_code, 'response': response.json()}
    
    @http.route(PAYMENT_URL, type='json', auth='public')
    def mercantil_td_payment(self, **data):
        """
        Realizar un pago con Mercantil TD.

        :param dict data: Los datos de pago recibidos.
        :return: El resultado del pago o la respuesta del servicio.
        """
        
        provider_id = data.get('provider_id')
        if not provider_id:
            raise ValidationError("Falta el ID del proveedor.")

        provider = request.env['payment.provider'].browse(provider_id)
        if not provider or not provider.exists():
            raise ValidationError("Proveedor no encontrado.")

        x = encrypt.decrypt_aes(data.get('getauth_response', {}).get('authentication_info', {}).get('twofactor_type'), provider.mercantil_td_secret_key),
        y = encrypt.encrypt_aes(x, provider.mercantil_td_secret_key)


        url = provider.mercantil_td_url
        if not url:
            raise ValidationError("La URL de Mercantil TD no está configurada en el proveedor.")

        payment_details = data.get('payment_details', {})
        transaction_data = {}
        if provider.state == 'test':
            transaction_data.update({
                "trx_type": "compra",
                "payment_method": "tdd",
                "customer_id": self.DATA_TEST[1]['customer_id'],
                "invoice_number": "1234567890",
                "currency": "ves",
                "amount": 10,
                "card_number": self.DATA_TEST[1]['card_number'],
                "account_type": "cc",
                "twofactor_auth": data.get('getauth_response', {}).get('authentication_info', {}).get('twofactor_type'),
                "cvv": encrypt.encrypt_aes(self.DATA_TEST[1]['cvv'], provider.mercantil_td_secret_key),
                "expiration_date": self.DATA_TEST[1]['expiration_date']
            })
        else:
            transaction_data.update({
                "trx_type": "compra",
                "payment_method": "tdd",
                "customer_id": payment_details.get('customer_id'),
                "invoice_number": data.get('reference'),
                "currency": "ves",
                "amount": data.get('amount'),
                "card_number": payment_details.get('card_number'),
                "account_type": payment_details.get('account_type'),
                "twofactor_auth": data.get('getauth_response', {}).get('authentication_info', {}).get('twofactor_type'),
                "cvv": encrypt.encrypt_aes(payment_details.get('cvv'), provider.mercantil_td_secret_key),
                "expiration_date": payment_details.get('expiration_date')
            })

        payload = {
            "merchant_identify": data.get('getauth_response', {}).get('merchant_identify', {}),
            "client_identify": data.get('client_information'),
            "transaction": transaction_data
        }
        headers = {
            "X-IBM-Client-ID": provider.mercantil_td_client_id or "clientId",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        full_url = url.rstrip('/') + '/' + self.API_PAYMENT_PATH
        try:
            response = requests.post(full_url, json=payload, headers=headers, timeout=60)
            response.raise_for_status()
        except Exception as e:
            # Si la excepción tiene un response (por ejemplo, HTTPError de requests)
            status_code = getattr(e.response, 'status_code', 500) if hasattr(e, 'response') else 500
            try:
                error_json = e.response.json() if hasattr(e, 'response') else {"message": str(e)}
            except Exception:
                error_json = {"message": str(e.response.text) if hasattr(e, 'response') else str(e)}
            # Lanzar ValidationError con un diccionario que JS pueda capturar
            raise ValidationError({
                "code": status_code,
                "message": f"Error al procesar pago con Mercantil TD: {str(error_json.get('error_list', error_json.get('message', str(e))))}"
            })

        return {'code': response.status_code, 'response': response.json()}
    
    @http.route(C2P_PAYMENT_URL, type='json', auth='public')
    def mercantil_c2p_payment(self, **data):
        """
        Realizar un pago con Mercantil TD.

        :param dict data: Los datos de pago recibidos.
        :return: El resultado del pago o la respuesta del servicio.
        """
        provider_id = data.get('provider_id')
        if not provider_id:
            raise ValidationError("Falta el ID del proveedor.")

        provider = request.env['payment.provider'].browse(provider_id)
        if not provider or not provider.exists():
            raise ValidationError("Proveedor no encontrado.")

        url = provider.mercantil_td_url
        if not url:
            raise ValidationError("La URL de Mercantil TD no está configurada en el proveedor.")

        payment_details = data.get('payment_details', {})
        transaction_c2p = {}
        if provider.state == 'test':
            transaction_c2p.update({
                "amount": 1.00,
                "currency": "ves",
                "destination_bank_id": "0134",
                "destination_id": encrypt.encrypt_aes('V18367443', provider.mercantil_td_secret_key), # encriptado Número de identificación destino: V18367443
                "destination_mobile_number": encrypt.encrypt_aes('584241513063', provider.mercantil_td_secret_key), # encriptado Móvil Destino: 584241513063      
                "origin_mobile_number": encrypt.encrypt_aes("584148508980", provider.mercantil_td_secret_key), # Móvil Origen: 584148508980  
                "payment_reference": "1234567890",        
                "trx_type": "compra",        
                "payment_method": "c2p",        
                "invoice_number": "1234567890",        
                "twofactor_auth": encrypt.encrypt_aes('00001111', provider.mercantil_td_secret_key) # encriptado Clave de compra: 00001111
            })
            data.get('client_information').update({
                "mobile": {
                    "manufacturer": "Samsung",
                    "model": "Galaxy S20",
                    "os": "Android 10"
                },
                "location": {
                    "lat": 10.000000,
                    "lng": 10.000000
                } 
            })
        else:
            transaction_c2p.update({
                "amount": data.get('amount'),
                "currency": "ves",
                "destination_bank_id": data.get('destination_bank_id'),
                "destination_id": encrypt.encrypt_aes(data.get('destination_id'), provider.mercantil_td_secret_key), # encriptado        
                "destination_mobile_number": encrypt.encrypt_aes(data.get('destination_mobile_number'), provider.mercantil_td_secret_key), # encriptado        
                "origin_mobile_number": encrypt.encrypt_aes(provider.mercantil_td_origin_mobile_number, provider.mercantil_td_secret_key),        
                "payment_reference": data.get('mobile_reference'),        
                "trx_type": "compra",        
                "payment_method": "c2p",        
                "invoice_number": data.get('reference'),        
                "twofactor_auth": encrypt.encrypt_aes(data.get('twofactor_auth'), provider.mercantil_td_secret_key), # encriptado
            })

        payload = {
            "merchant_identify": {
                "integratorId": "1",
                "merchantId": provider.mercantil_td_merchant_id or "150332",
                "terminalId": provider.mercantil_td_terminal_id or "1"
            },
            "client_identify": data.get('client_information'),
            "transaction_c2p": transaction_c2p
        }
        headers = {
            "X-IBM-Client-ID": provider.mercantil_td_client_id or "clientId",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        full_url = url.rstrip('/') + '/' + self.API_C2P_PAYMENT_PATH
        try:
            response = requests.post(full_url, json=payload, headers=headers, timeout=60)
            response.raise_for_status()
        except Exception as e:
            # Si la excepción tiene un response (por ejemplo, HTTPError de requests)
            status_code = getattr(e.response, 'status_code', 500) if hasattr(e, 'response') else 500
            try:
                error_json = e.response.json() if hasattr(e, 'response') else {"message": str(e)}
            except Exception:
                error_json = {"message": str(e.response.text) if hasattr(e, 'response') else str(e)}
            # Lanzar ValidationError con un diccionario que JS pueda capturar
            raise ValidationError({
                "code": status_code,
                "message": f"Error al procesar pago con Mercantil TD: {str(error_json.get('error_list', error_json.get('message', str(e))))}"
            })

        return {'code': response.status_code, 'response': response.json()}
    
    @http.route(P2C_PAYMENT_URL, type='json', auth='public')
    def mercantil_p2c_payment(self, **data):
        """
        Realizar un pago con Mercantil TD.

        :param dict data: Los datos de pago recibidos.
        :return: El resultado del pago o la respuesta del servicio.
        """
        provider_id = data.get('provider_id')
        if not provider_id:
            raise ValidationError("Falta el ID del proveedor.")

        provider = request.env['payment.provider'].browse(provider_id)
        if not provider or not provider.exists():
            raise ValidationError("Proveedor no encontrado.")

        url = provider.mercantil_td_url
        if not url:
            raise ValidationError("La URL de Mercantil TD no está configurada en el proveedor.")

        payment_details = data.get('payment_details', {})
        transaction_p2c = {}
        if provider.state == 'test':
            transaction_p2c.update({
                "amount": 1.00,
                "currency": "ves",
                "destination_mobile_number": encrypt.encrypt_aes('584241513063', provider.mercantil_td_secret_key), # encriptado Móvil Destino: 584241513063      
                "origin_mobile_number": encrypt.encrypt_aes("584148508980", provider.mercantil_td_secret_key), # Móvil Origen: 584148508980  
                "payment_reference": "1234567890",        
                "trx_date": "2025-09-05"
            })
            data.get('client_information').update({
                "mobile": {
                    "manufacturer": "Samsung",
                    "model": "Galaxy S20",
                    "os": "Android 10"
                },
                "location": {
                    "lat": 10.000000,
                    "lng": 10.000000
                } 
            })
        else:
            transaction_p2c.update({
                "amount": data.get('amount'),
                "currency": "ves",
                "destination_mobile_number": encrypt.encrypt_aes(data.get('destination_mobile_number'), provider.mercantil_td_secret_key), # encriptado        
                "origin_mobile_number": encrypt.encrypt_aes(provider.mercantil_td_origin_mobile_number, provider.mercantil_td_secret_key),        
                "payment_reference": data.get('payment_reference'),        
                "trx_date": data.get('trx_date')             
            })

        payload = {
            "merchant_identify": {
                "integratorId": "1",
                "merchantId": provider.mercantil_td_merchant_id or "150332",
                "terminalId": provider.mercantil_td_terminal_id or "1"
            },
            "client_identify": data.get('client_information'),
            "search_by": transaction_p2c
        }
        headers = {
            "X-IBM-Client-ID": provider.mercantil_td_client_id or "clientId",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        full_url = url.rstrip('/') + '/' + self.API_P2C_PAYMENT_PATH
        try:
            response = requests.post(full_url, json=payload, headers=headers, timeout=60)
            response.raise_for_status()
        except Exception as e:
            # Si la excepción tiene un response (por ejemplo, HTTPError de requests)
            status_code = getattr(e.response, 'status_code', 500) if hasattr(e, 'response') else 500
            try:
                error_json = e.response.json() if hasattr(e, 'response') else {"message": str(e)}
            except Exception:
                error_json = {"message": str(e.response.text) if hasattr(e, 'response') else str(e)}
            # Lanzar ValidationError con un diccionario que JS pueda capturar
            raise ValidationError({
                "code": status_code,
                "message": f"Error al procesar pago con Mercantil TD: {str(error_json.get('error_list', error_json.get('message', str(e))))}"
            })

        return {'code': response.status_code, 'response': response.json()}