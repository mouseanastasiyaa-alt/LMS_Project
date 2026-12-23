import stripe
from django.conf import settings

stripe.api_key = settings.STRIPE_SECRET_KEY


def create_stripe_product(name: str, description: str = '') -> dict:
    product = stripe.Product.create(
        name=name,
        description=description or None,
    )
    return {'product_id': product['id'], 'raw': product}


def create_stripe_price(product_id: str, amount: int, currency: str = 'rub') -> dict:
    price = stripe.Price.create(
        product=product_id,
        unit_amount=amount,
        currency=currency,
    )
    return {'price_id': price['id'], 'raw': price}


def create_stripe_checkout_session(
    price_id: str,
    success_url: str,
    cancel_url: str,
    customer_email: str | None = None,
) -> dict:
    params = {
        'line_items': [{'price': price_id, 'quantity': 1}],
        'mode': 'payment',
        'success_url': success_url,
        'cancel_url': cancel_url,
    }
    if customer_email:
        params['customer_email'] = customer_email

    session = stripe.checkout.Session.create(**params)
    return {'session_id': session['id'], 'url': session['url'], 'raw': session}


def retrieve_stripe_session(session_id: str) -> dict:
    session = stripe.checkout.Session.retrieve(session_id)
    data = session.to_dict()
    return {
        'session_id': data.get('id'),
        'status': data.get('payment_status'),
        'url': data.get('url'),
        'raw': data,
    }