#!/usr/bin/env python3
"""
KI-Text-Tool MVP
Einfaches Web-Tool zum Zusammenfassen und Umwandeln von Texten
"""

from flask import Flask, render_template, request, jsonify
import os
from datetime import datetime
from openai import OpenAI
from stripe_integration import (
    create_checkout_session, 
    verify_webhook, 
    handle_webhook_event,
    PRICING
)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.urandom(24)

# OpenAI Client (API-Key aus Umgebungsvariable)
client = None
if os.getenv('OPENAI_API_KEY'):
    client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

# In-Memory storage für Demo (später: Datenbank)
usage_stats = {
    'total_requests': 0,
    'today_requests': 0,
    'last_reset': datetime.now().date()
}

def reset_daily_stats():
    """Reset tägliche Statistiken"""
    today = datetime.now().date()
    if usage_stats['last_reset'] != today:
        usage_stats['today_requests'] = 0
        usage_stats['last_reset'] = today

@app.route('/')
def index():
    """Hauptseite"""
    return render_template('index.html')

@app.route('/api/process', methods=['POST'])
def process_text():
    """Text verarbeiten"""
    data = request.get_json()
    text = data.get('text', '')
    operation = data.get('operation', 'summarize')
    
    if not text:
        return jsonify({'error': 'Kein Text übergeben'}), 400
    
    # Rate Limiting: max 10 Anfragen pro Tag (Demo)
    reset_daily_stats()
    if usage_stats['today_requests'] >= 10:
        return jsonify({'error': 'Tageslimit erreicht. Bitte morgen wieder.'}), 429
    
    # KI-Verarbeitung: echte API wenn Key gesetzt, sonst Fallback (kostenlos)
    if operation == 'summarize':
        result = ai_summary(text)
    elif operation == 'tone':
        result = ai_tone_change(text)
    elif operation == 'length':
        result = ai_length_change(text)
    else:
        result = text
    
    usage_stats['total_requests'] += 1
    usage_stats['today_requests'] += 1
    
    return jsonify({
        'result': result,
        'remaining': 10 - usage_stats['today_requests']
    })

def call_openai(prompt, system_prompt=None):
    """Ruft OpenAI API auf"""
    if not client:
        return None
    
    try:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
            max_tokens=500,
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"OpenAI Fehler: {e}")
        return None

def simulate_summary(text):
    """Simulierte Zusammenfassung (Fallback wenn keine API)"""
    # Demo: Nehme die ersten 200 Zeichen
    words = text.split()
    if len(words) <= 50:
        return text
    
    # Simple Extraktion: Erste und letzte Sätze
    sentences = text.split('.')
    if len(sentences) > 2:
        return f"{sentences[0]}. ... {sentences[-2]}."
    return text[:200] + "..."

def ai_summary(text):
    """Echte KI-Zusammenfassung"""
    prompt = f"""Fasse den folgenden Text kurz und prägnant zusammen:

{text}

Gib nur die Zusammenfassung zurück, ohne Einleitung."""
    
    result = call_openai(prompt, "Du bist ein Experte für Textzusammenfassung.")
    return result if result else simulate_summary(text)

def simulate_tone_change(text):
    """Simulierte Tonalitätsänderung (Fallback)"""
    # Demo: Füge formelle Phrasen hinzu
    formal_prefix = "Sehr geehrte Damen und Herren,\n\n"
    formal_suffix = "\n\nMit freundlichen Grüßen"
    return formal_prefix + text + formal_suffix

def ai_tone_change(text):
    """Echte Tonalitätsänderung"""
    prompt = f"""Schreibe den folgenden Text in einem formelleren Ton um:

{text}

Gib nur den umgeschriebenen Text zurück."""
    
    result = call_openai(prompt, "Du bist ein Experte für formelle Kommunikation.")
    return result if result else simulate_tone_change(text)

def simulate_length_change(text):
    """Simulierte Längenänderung (Fallback)"""
    # Demo: Füge Text hinzu
    return text + "\n\n[Erweiterter Inhalt: " + "Dies ist zusätzlicher Inhalt. " * 10 + "]"

def ai_length_change(text):
    """Echte Längenänderung"""
    prompt = f"""Erweitere den folgenden Text und mache ihn ausführlicher:

{text}

Gib nur den erweiterten Text zurück."""
    
    result = call_openai(prompt, "Du bist ein Experte für Texterweiterung.")
    return result if result else simulate_length_change(text)

@app.route('/api/status')
def get_status():
    """App-Status (free/pro mode)"""
    ai_mode = "ki" if client else "fallback"
    return jsonify({
        'mode': ai_mode,
        'cost': 'kostenlos' if ai_mode == 'fallback' else 'API-Kosten',
        'description': 'Fallback-Modus (kostenlos)' if ai_mode == 'fallback' else 'Echte KI-Verarbeitung'
    })

@app.route('/api/webhook', methods=['POST'])
def stripe_webhook():
    """Stripe-Webhook-Endpoint"""
    payload = request.data
    sig_header = request.headers.get('Stripe-Signature')
    
    event = verify_webhook(payload, sig_header)
    if not event:
        return jsonify({'error': 'Invalid webhook'}), 400
    
    result = handle_webhook_event(event)
    return jsonify(result)

@app.route('/api/create-checkout', methods=['POST'])
def create_checkout():
    """Erstellt Stripe-Checkout-Session"""
    data = request.get_json()
    email = data.get('email')
    
    if not email:
        return jsonify({'error': 'Email erforderlich'}), 400
    
    result = create_checkout_session(email)
    if 'error' in result:
        return jsonify(result), 400
    
    return jsonify(result)

@app.route('/api/pricing')
def get_pricing():
    """Holt Preisinformationen"""
    return jsonify(PRICING)

@app.route('/success')
def payment_success():
    """Nach erfolgreichem Payment"""
    return """
    <h1>Payment erfolgreich!</h1>
    <p>Du hast dich für die Pro-Version entschieden.</p>
    <p>Vielen Dank für dein Vertrauen!</p>
    <a href="/">Zurück zur App</a>
    """

@app.route('/cancel')
def payment_cancelled():
    """Nach abgebrochenem Payment"""
    return """
    <h1>Payment abgebrochen</h1>
    <p>Kein Problem! Du kannst jederzeit wieder upgraden.</p>
    <a href="/">Zurück zur App</a>
    """

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)