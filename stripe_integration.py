#!/usr/bin/env python3
"""
Stripe-Integration für das KI-Text-Tool
Verwaltet Pro-Abos und Zahlungen
"""

import os
import stripe
from datetime import datetime

# Stripe-Konfiguration
stripe_api_key = os.getenv('STRIPE_SECRET_KEY')
stripe_webhook_secret = os.getenv('STRIPE_WEBHOOK_SECRET')

if stripe_api_key:
    stripe.api_key = stripe_api_key

# Preisklassen
PRICING = {
    'free': {
        'name': 'Free',
        'price': 0,
        'requests_per_day': 10,
        'features': ['Zusammenfassen', 'Tonalität ändern', 'Länge anpassen']
    },
    'pro': {
        'name': 'Pro',
        'price': 9,  # 9€/Monat
        'requests_per_day': None,  # Unbegrenzt
        'features': ['Alles aus Free', 'Unbegrenzte Anfragen', 'Batch-Verarbeitung', 'API-Zugang']
    }
}

def create_checkout_session(user_email, price_id='pro'):
    """Erstellt eine Stripe-Checkout-Session"""
    if not stripe_api_key:
        return {'error': 'Stripe nicht konfiguriert'}
    
    try:
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price': f'price_{price_id}',  # Stripe Price ID
                'quantity': 1,
            }],
            mode='subscription',
            success_url=f'{os.getenv("BASE_URL", "http://localhost:5000")}/success?session_id={{CHECKOUT_SESSION_ID}}',
            cancel_url=f'{os.getenv("BASE_URL", "http://localhost:5000")}/cancel',
            customer_email=user_email,
            metadata={
                'plan': price_id,
                'created_at': datetime.now().isoformat()
            }
        )
        return {'checkout_url': session.url, 'session_id': session.id}
    except Exception as e:
        return {'error': str(e)}

def verify_webhook(payload, sig_header):
    """Verifiziert Stripe-Webhook-Signatur"""
    if not stripe_webhook_secret:
        return None
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, stripe_webhook_secret
        )
        return event
    except Exception as e:
        return None

def handle_webhook_event(event):
    """Verarbeitet Stripe-Webhook-Events"""
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        # Nutzer hat Payment abgeschlossen
        # Hier: Nutzer zur Pro-Version upgrade
        return {'status': 'upgraded', 'email': session.get('customer_email')}
    
    elif event['type'] == 'invoice.payment_succeeded':
        # Wiederkehrende Zahlung erfolgreich
        return {'status': 'payment_success'}
    
    elif event['type'] == 'customer.subscription.deleted':
        # Abo gekündigt
        return {'status': 'cancelled'}
    
    return {'status': 'unknown_event'}

def get_user_plan(user_email):
    """Holt den Plan eines Nutzers (simuliert, später: Datenbank)"""
    # In einer echten App: Datenbank-Abfrage
    # Für Demo: Simuliert
    return 'free'

def upgrade_user(user_email, plan='pro'):
    """Upgrade eines Nutzers (simuliert)"""
    # In einer echten App: Datenbank-Update
    # Für Demo: Simuliert
    return {'status': 'upgraded', 'plan': plan}