from django import forms
from .models import Service

class AddServiceForm(forms.Form):
    service = forms.ModelChoiceField(queryset=Service.objects.filter(is_active=True), label="Dịch vụ")
    quantity = forms.IntegerField(min_value=1, max_value=99, initial=1, label="Số lượng")
