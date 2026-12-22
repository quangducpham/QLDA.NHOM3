from django import forms
from .models import Booking
 
 
class DepositForm(forms.Form):
    """Bước 1: chọn phòng/ngày và xác nhận đã chuyển cọc."""

    PAYMENT_CHOICES = [
        ("TRANSFER", "Chuyển khoản"),
        ("CASH", "Tiền mặt tại quầy"),
    ]

    room_id = forms.IntegerField(widget=forms.HiddenInput)
    check_in = forms.DateField(
        label="Ngày đến", widget=forms.DateInput(attrs={"type": "date", "class": "form-input"})
    )
    check_out = forms.DateField(
        label="Ngày đi", widget=forms.DateInput(attrs={"type": "date", "class": "form-input"})
    )
    adults = forms.IntegerField(
        label="Người lớn", min_value=1,
        widget=forms.NumberInput(attrs={"class": "form-input"}),
    )
    children = forms.IntegerField(
        label="Trẻ em", min_value=0,
        widget=forms.NumberInput(attrs={"class": "form-input"}),
    )
    payment_method = forms.ChoiceField(
        label="Phương thức nộp cọc", choices=PAYMENT_CHOICES,
        widget=forms.RadioSelect,
    )
    confirm = forms.BooleanField(
        label="Tôi đã nộp cọc theo số tiền và mã nội dung ở trên",
        required=True,
    )

    def clean(self):
        data = super().clean()
        if data.get("check_out") and data.get("check_in") and data["check_out"] <= data["check_in"]:
            self.add_error("check_out", "Ngày đi phải sau ngày đến.")
        return data


class BookingForm(forms.ModelForm):
    room_id = forms.IntegerField(widget=forms.HiddenInput)
    full_name = forms.CharField(label="Họ tên khách", max_length=100)
    phone = forms.CharField(label="Số điện thoại", max_length=15)
    id_number = forms.CharField(label="CCCD/Hộ chiếu", max_length=20)
    email = forms.EmailField(label="Email", required=False)
 
    class Meta:
        model = Booking
        fields = ["check_in", "check_out", "adults", "children", "note"]
        widgets = {
            "check_in": forms.DateInput(attrs={"type": "date", "class": "form-input"}),
            "check_out": forms.DateInput(attrs={"type": "date", "class": "form-input"}),
            "note": forms.Textarea(attrs={
                "rows": 2,
                "class": "form-input",
                "spellcheck": "false",
                "autocorrect": "off",
                "autocapitalize": "off",
            }),
        }
