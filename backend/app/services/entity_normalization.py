import ipaddress
import re
from typing import Tuple


def normalize_phone(phone_str: str) -> Tuple[str, bool]:
    """Normalize phone numbers conservatively, supporting E.164 and Indian format conventions.
    
    Returns (normalized_string, is_confident).
    """
    if not phone_str:
        return "", False
        
    raw = phone_str.strip()
    # Strip spaces, dashes, parentheses
    cleaned = re.sub(r"[\s\-\(\)\.]", "", raw)
    
    # Check if starts with +
    if cleaned.startswith("+"):
        digits_only = re.sub(r"\D", "", cleaned[1:])
        if len(digits_only) >= 7:
            return f"+{digits_only}", True
        return raw, False

    # Indian number normalization heuristics
    # 10 digits starting with 6-9 -> +91XXXXXXXXXX
    if len(cleaned) == 10 and cleaned[0] in "6789":
        return f"+91{cleaned}", True

    # 11 digits starting with 0 followed by 6-9 -> +91XXXXXXXXXX
    if len(cleaned) == 11 and cleaned.startswith("0") and cleaned[1] in "6789":
        return f"+91{cleaned[1:]}", True

    # 12 digits starting with 91 followed by 6-9 -> +91XXXXXXXXXX
    if len(cleaned) == 12 and cleaned.startswith("91") and cleaned[2] in "6789":
        return f"+91{cleaned[2:]}", True

    # All digits fallback if reasonable length (7-15 digits per ITU-T E.164)
    if cleaned.isdigit() and 7 <= len(cleaned) <= 15:
        return f"+{cleaned}", True

    return raw, False


def normalize_email(email_str: str) -> str:
    """Normalize email: trim whitespace, convert host and local parts to lower case.
    Does NOT remove dots or plus tags.
    """
    if not email_str:
        return ""
    raw = email_str.strip()
    if "@" in raw:
        parts = raw.split("@", 1)
        return f"{parts[0].lower()}@{parts[1].lower()}"
    return raw.lower()


def normalize_ip(ip_str: str) -> str:
    """Normalize IPv4 or IPv6 address using Python's ipaddress library.
    Returns canonical string representation.
    """
    if not ip_str:
        return ""
    cleaned = ip_str.strip()
    try:
        ip_obj = ipaddress.ip_address(cleaned)
        return str(ip_obj)
    except ValueError:
        return cleaned


def normalize_wallet(wallet_str: str) -> str:
    """Normalize crypto wallet address.
    Hex addresses (0x...) are lowercased. Base58 (BTC/SOL) case is preserved.
    """
    if not wallet_str:
        return ""
    cleaned = wallet_str.strip()
    if cleaned.lower().startswith("0x"):
        return cleaned.lower()
    return cleaned


def normalize_device(device_str: str) -> str:
    """Normalize device ID / IMEI / MAC address."""
    if not device_str:
        return ""
    cleaned = device_str.strip()
    # Strip whitespace, convert to uppercase for standardized MAC/IMEI
    return cleaned.upper()


def normalize_name(name_str: str) -> str:
    """Conservative name normalization.
    Collapses multiple spaces, trims leading/trailing whitespace, and lowercases.
    Preserves surnames and full strings.
    """
    if not name_str:
        return ""
    cleaned = re.sub(r"\s+", " ", name_str.strip())
    return cleaned.lower()
