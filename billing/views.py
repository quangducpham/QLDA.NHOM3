from decimal import Decimal
from io import BytesIO
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from reportlab.lib import colors
from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image as PdfImage, SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from bookings.models import Booking
from core.hotel import (
    BANK_ACCOUNT,
    BANK_ACCOUNT_NAME,
    BANK_NAME,
    HOTEL_ADDRESS,
    HOTEL_NAME,
    HOTEL_PHONE,
)
from core.qr import transfer_qr_png
from core.utils import format_money
from .models import Invoice
 
 
@login_required
@transaction.atomic
def checkout(request, pk):
    booking = get_object_or_404(Booking.objects.select_related("customer").prefetch_related("lines__room", "service_lines__service"), pk=pk)
    if booking.status != Booking.Status.CHECKED_IN:
        messages.error(request, "Chỉ có thể thanh toán phiếu đã nhận phòng.")
        return redirect("bookings:reception")
    existing = Invoice.objects.filter(booking=booking).first()
    if existing:
        return redirect("billing:invoice_pdf", pk=existing.pk)
 
    if request.method == "POST":
        tax_company = request.POST.get("tax_company", "").strip()
        tax_code = request.POST.get("tax_code", "").strip()
        tax_address = request.POST.get("tax_address", "").strip()
        if (tax_company or tax_code or tax_address) and not (tax_company and tax_code and tax_address):
            messages.error(request, "Khi xuất hóa đơn VAT cần nhập đủ tên đơn vị, mã số thuế và địa chỉ.")
        elif tax_code and not (tax_code.isdigit() and len(tax_code) in (10, 13)):
            messages.error(request, "Mã số thuế phải gồm 10 hoặc 13 chữ số.")
        else:
            from accounts.models import Staff
            invoice = Invoice(
                booking=booking,
                room_total=booking.room_total,
                service_total=booking.service_total,
                deposit_paid=booking.deposit,
                payment_method=request.POST.get("payment_method", Invoice.PaymentMethod.CASH),
                tax_company=tax_company, tax_code=tax_code, tax_address=tax_address,
                staff=Staff.objects.filter(user=request.user).first(),
            )
            invoice.calculate()
            invoice.save()
            booking.status = Booking.Status.CHECKED_OUT
            booking.save(update_fields=["status"])
            for line in booking.lines.all():
                room = line.room
                room.status = "CLEANING"
                room.save(update_fields=["status"])
            messages.success(request, f"Đã thanh toán #{invoice.pk}. Tổng phải trả {format_money(invoice.total)}đ.")
            return redirect("billing:invoice_pdf", pk=invoice.pk)
    room_total = sum((line.price * booking.nights for line in booking.lines.all()), 0)
    service_total = sum(((line.unit_price or 0) * (line.quantity or 0) for line in booking.service_lines.all()), 0)
    base = room_total + service_total
    vat = (base * 10) // 100
    transfer_amount = int(base + vat - (booking.deposit or 0))
    return render(request, "billing/checkout.html", {"booking": booking, "transfer_amount": max(transfer_amount, 0)})
 
 
@login_required
def transfer_qr(request, pk):
    """Ảnh QR VietQR cho từng phiếu (có số tiền cần thanh toán)."""
    booking = get_object_or_404(
        Booking.objects.prefetch_related("lines__room", "service_lines__service"),
        pk=pk,
    )
    room_total = sum((line.price * booking.nights for line in booking.lines.all()), 0)
    service_total = sum(((line.unit_price or 0) * (line.quantity or 0) for line in booking.service_lines.all()), 0)
    base = room_total + service_total
    vat = (base * 10) // 100
    amount = int(base + vat - (booking.deposit or 0))
    return HttpResponse(transfer_qr_png(booking.pk, amount=max(amount, 0)), content_type="image/png")


def invoice_pdf(request, pk):
    invoice = get_object_or_404(
        Invoice.objects.select_related("booking__customer")
        .prefetch_related("booking__lines__room", "booking__service_lines__service"),
        pk=pk,
    )
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="hoa-don-{invoice.pk}.pdf"'

    font_name = "Helvetica"
    for font_path in (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\DejaVuSans.ttf"):
        try:
            pdfmetrics.registerFont(TTFont("VN", font_path))
            font_name = "VN"
            break
        except Exception:
            continue

    doc = SimpleDocTemplate(
        response, pagesize=A5,
        rightMargin=10 * mm, leftMargin=10 * mm, topMargin=10 * mm, bottomMargin=10 * mm,
    )
    styles = getSampleStyleSheet()
    title = ParagraphStyle("title", parent=styles["Title"], fontName=font_name, fontSize=16, leading=20, textColor=colors.HexColor("#0f766e"), spaceAfter=2)
    normal = ParagraphStyle("normal", parent=styles["Normal"], fontName=font_name, fontSize=8.5, leading=11)
    small = ParagraphStyle("small", parent=normal, fontSize=7.5, leading=10, textColor=colors.HexColor("#475569"))
    right = ParagraphStyle("right", parent=normal, alignment=2)

    data = [
        Paragraph(HOTEL_NAME.upper(), title),
        Paragraph(f"{HOTEL_ADDRESS} · {HOTEL_PHONE}", small),
        Spacer(1, 4 * mm),
        Paragraph(f"<b>HÓA ĐƠN THANH TOÁN #{invoice.pk}</b>", ParagraphStyle("h", parent=normal, fontSize=12, leading=15, spaceAfter=2)),
        Paragraph(f"Phiếu #{invoice.booking_id} · Khách: {invoice.booking.customer.full_name}", normal),
        Paragraph(f"Nhận phòng: {invoice.booking.check_in.strftime('%d/%m/%Y')}  ·  Trả phòng: {invoice.booking.check_out.strftime('%d/%m/%Y')}", normal),
    ]
    if invoice.tax_company:
        data.append(Paragraph(f"Đơn vị: {invoice.tax_company} · MST: {invoice.tax_code}", normal))
        data.append(Paragraph(f"Địa chỉ: {invoice.tax_address}", normal))
    data.append(Spacer(1, 3 * mm))

    # Bảng vừa khít A5 (khổ in 128mm)
    table_data = [["STT", "Nội dung", "SL", "Đơn giá", "Thành tiền"]]
    for i, line in enumerate(invoice.booking.lines.all(), 1):
        nights = max((invoice.booking.check_out - invoice.booking.check_in).days, 1)
        table_data.append([str(i), f"Phòng {line.room.room_number} ({nights} đêm)", str(nights), format_money(line.price), format_money(line.price * nights)])
    for i, line in enumerate(invoice.booking.service_lines.all(), len(table_data)):
        table_data.append([str(i), line.service.name, str(line.quantity), format_money(line.unit_price), format_money(line.amount)])
    table = Table(table_data, colWidths=[10 * mm, 48 * mm, 10 * mm, 28 * mm, 32 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))
    data.append(table)
    data.append(Spacer(1, 3 * mm))

    for label, value in [
        ("Tiền phòng", invoice.room_total),
        ("Tiền dịch vụ", invoice.service_total),
        (f"VAT ({invoice.vat_rate:g}%)", invoice.vat_amount),
        ("Đã trừ cọc", -invoice.deposit_paid),
    ]:
        data.append(Paragraph(f"{label}: <b>{format_money(value)} đ</b>", right))
    data.append(Spacer(1, 1 * mm))
    data.append(Paragraph(
        f"<b>TỔNG PHẢI TRẢ: {format_money(invoice.total)} đ</b>",
        ParagraphStyle("total", parent=normal, fontName=font_name, fontSize=12, leading=15, alignment=2, textColor=colors.HexColor("#be123c")),
    ))
    data.append(Spacer(1, 3 * mm))
    data.append(Paragraph(
        f"Phương thức: {invoice.get_payment_method_display()} · Thanh toán: {invoice.paid_at.strftime('%d/%m/%Y %H:%M')}",
        small,
    ))

    if invoice.payment_method == Invoice.PaymentMethod.TRANSFER:
        qr_image = BytesIO(transfer_qr_png(invoice.booking_id, amount=max(int(invoice.total or 0), 0)))
        qr = PdfImage(qr_image, width=28 * mm, height=28 * mm)
        info = [
            Paragraph("<b>Quét mã QR để chuyển khoản</b>", ParagraphStyle("qrh", parent=normal, fontName=font_name, fontSize=8.5, leading=11, textColor=colors.HexColor("#0f766e"))),
            Spacer(1, 1 * mm),
            Paragraph(f"Ngân hàng: <b>{BANK_NAME}</b>", small),
            Paragraph(f"Số tài khoản: <b>{BANK_ACCOUNT}</b>", small),
            Paragraph(f"Chủ tài khoản: <b>{BANK_ACCOUNT_NAME}</b>", small),
            Paragraph(f"Nội dung: <b>Thanh toán phiếu #{invoice.booking_id}</b>", small),
        ]
        qr_table = Table([[qr, info]], colWidths=[32 * mm, 96 * mm])
        qr_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        data.append(Spacer(1, 2 * mm))
        data.append(qr_table)

    data.append(Spacer(1, 2 * mm))
    data.append(Paragraph(f"Cảm ơn quý khách đã lưu trú tại {HOTEL_NAME}!", small))

    doc.build(data)
    return response
