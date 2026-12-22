"""Thông tin nhận dạng và tài khoản thanh toán của khách sạn.

Dùng chung cho web, mã QR và hóa đơn PDF để các nơi luôn khớp nhau.
Muốn đổi tên/địa chỉ/số tài khoản: sửa duy nhất tại file này.
"""

from decimal import Decimal, ROUND_HALF_UP

HOTEL_NAME = "QDP Boutique Hotel"
HOTEL_ADDRESS = "12 Phố Huế, Hoàn Kiếm, Hà Nội"
HOTEL_PHONE = "0325552476"
HOTEL_EMAIL = "info@qdpboutique.vn"

# Thông tin chuyển khoản (dùng cho VietQR)
BANK_NAME = "MB Bank"
BANK_BIN = "970422"  # Mã BIN VietQR của MB Bank
BANK_ACCOUNT = "0325552476"
BANK_ACCOUNT_NAME = "QDP BOUTIQUE HOTEL"


DEPOSIT_RATE = Decimal("0.30")


def deposit_amount(room_total):
    """Cọc 30% tiền phòng, làm tròn đến nghìn đồng."""
    return (Decimal(room_total) * DEPOSIT_RATE).quantize(
        Decimal("1000"), rounding=ROUND_HALF_UP
    )


def deposit_content(reference, amount=None):
    """Nội dung chuyển khoản cọc (hiển thị và nhúng trong QR)."""
    ref = str(reference).strip().upper()
    return ref


def transfer_content(booking_pk):
    """Nội dung chuyển khoản thanh toán phiếu (hiển thị và nhúng trong QR)."""
    return f"THANH TOAN PHIEU {booking_pk}"
