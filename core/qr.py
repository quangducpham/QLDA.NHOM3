"""Tạo mã QR chuyển khoản (cọc và thanh toán hóa đơn).

QR được tạo theo chuẩn VietQR (EMVCo) để app ngân hàng Việt Nam quét được.
Nếu không tạo được payload, fallback sang QR text đơn giản.
"""

from decimal import Decimal
from io import BytesIO

import qrcode

from .hotel import (
    BANK_ACCOUNT,
    BANK_ACCOUNT_NAME,
    BANK_BIN,
    deposit_content,
    transfer_content,
)


def _tlv(tag, value):
    value = str(value)
    return f"{tag}{len(value.encode('utf-8')):02d}{value}"


def _crc16_ccitt(data):
    crc = 0xFFFF
    for byte in data.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return format(crc, "04X")


def build_vietqr_payload(*, amount=None, content=""):
    """Dựng payload VietQR (EMVCo/NAPAS) cho chuyển khoản."""
    service = "QRIBFTTA"  # chuyển khoản đến tài khoản (NAPAS)
    beneficiary = _tlv("00", BANK_BIN) + _tlv("01", BANK_ACCOUNT)
    consumer = _tlv("01", beneficiary) + _tlv("02", service)
    merchant_account = _tlv("00", "A000000727") + consumer

    payload = ""
    payload += _tlv("00", "01")  # Payload Format Indicator
    payload += _tlv("01", "12")  # Dynamic QR
    payload += _tlv("38", merchant_account)
    payload += _tlv("53", "704")  # VND
    if amount is not None:
        amt = int(Decimal(str(amount)))
        if amt > 0:
            payload += _tlv("54", str(amt))
    payload += _tlv("58", "VN")
    if BANK_ACCOUNT_NAME:
        payload += _tlv("59", BANK_ACCOUNT_NAME[:25])
    payload += _tlv("60", "VIETNAM")
    if content:
        payload += _tlv("62", _tlv("08", str(content)[:50]))
    payload += "6304"
    payload += _crc16_ccitt(payload)
    return payload


def qr_png(content, box_size=8, border=3):
    """Trả về bytes PNG của một nội dung bất kỳ."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(content)
    qr.make(fit=True)
    image = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def transfer_qr_png(booking_pk, amount=None):
    """QR thanh toán phiếu (VietQR)."""
    content = transfer_content(booking_pk)
    try:
        payload = build_vietqr_payload(amount=amount, content=content)
        return qr_png(payload)
    except Exception:
        return qr_png(content)


def deposit_qr_png(reference, amount):
    """QR chuyển khoản cọc (VietQR, có sẵn số tiền)."""
    content = deposit_content(reference, amount)
    try:
        payload = build_vietqr_payload(amount=amount, content=content)
        return qr_png(payload)
    except Exception:
        return qr_png(content)
