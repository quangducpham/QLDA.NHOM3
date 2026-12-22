from .hotel import (
    BANK_ACCOUNT,
    BANK_ACCOUNT_NAME,
    BANK_NAME,
    HOTEL_ADDRESS,
    HOTEL_EMAIL,
    HOTEL_NAME,
    HOTEL_PHONE,
)


def hotel_info(request):
    user = request.user
    groups = set(user.groups.values_list("name", flat=True)) if user.is_authenticated else set()
    is_manager = user.is_superuser or "QuanLy" in groups
    return {
        "is_front_desk": is_manager or "LeTan" in groups,
        "is_housekeeping": is_manager or "BuongPhong" in groups,
        "is_manager": is_manager,
        "hotel_name": HOTEL_NAME,
        "hotel_address": HOTEL_ADDRESS,
        "hotel_phone": HOTEL_PHONE,
        "hotel_email": HOTEL_EMAIL,
        "hotel_bank": BANK_NAME,
        "hotel_account": BANK_ACCOUNT,
        "hotel_account_name": BANK_ACCOUNT_NAME,
    }
