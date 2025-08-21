import re
from typing import Optional


def mask_phone_number(phone: str) -> str:
    """
    Mask phone number for privacy
    Example: +998901234567 -> +998***4567
    """
    if not phone or len(phone) < 8:
        return phone
    
    return phone[:4] + '***' + phone[-4:]


def validate_phone_number(phone: str) -> bool:
    """
    Validate Uzbekistan phone number format
    """
    pattern = r'^\+998[0-9]{9}$'
    return bool(re.match(pattern, phone))


def generate_invoice_number() -> str:
    """
    Generate unique invoice number
    """
    from datetime import datetime
    import random
    
    timestamp = datetime.now().strftime('%Y%m%d')
    random_part = str(random.randint(1000, 9999))
    return f"INV-{timestamp}-{random_part}"


def calculate_grade(score: float, max_score: float) -> str:
    """
    Calculate grade based on score percentage
    """
    if max_score == 0:
        return 'F'
    
    percentage = (score / max_score) * 100
    
    if percentage >= 90:
        return 'A'
    elif percentage >= 80:
        return 'B'
    elif percentage >= 70:
        return 'C'
    elif percentage >= 60:
        return 'D'
    else:
        return 'F'


def format_currency(amount: float) -> str:
    """
    Format currency for Uzbekistan (UZS)
    """
    return f"{amount:,.0f} so'm"
