from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Customer, Staff
 
 
class RegisterForm(UserCreationForm):
    full_name = forms.CharField(label="Họ tên", max_length=100)
    phone = forms.CharField(label="Số điện thoại", max_length=15)
    id_number = forms.CharField(label="CCCD/Hộ chiếu", max_length=20)
    email = forms.EmailField(label="Email", required=False)
 
    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]
 
    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            Customer.objects.get_or_create(
                id_number=self.cleaned_data["id_number"],
                defaults={
                    "user": user,
                    "full_name": self.cleaned_data["full_name"],
                    "phone": self.cleaned_data["phone"],
                    "email": self.cleaned_data["email"].strip().lower(),
                },
            )
            from django.contrib.auth.models import Group
            group, _ = Group.objects.get_or_create(name="KhachHang")
            user.groups.add(group)
        return user
 
 
class StaffForm(forms.ModelForm):
    username = forms.CharField(label="Tên đăng nhập", max_length=150)
    password = forms.CharField(label="Mật khẩu", widget=forms.PasswordInput)
    email = forms.EmailField(label="Email", required=False)
 
    class Meta:
        model = Staff
        fields = ["full_name", "position", "manager", "hired_date", "phone"]
 
    def save(self, commit=True):
        user = User.objects.create_user(
            username=self.cleaned_data["username"],
            password=self.cleaned_data["password"],
            email=self.cleaned_data["email"].strip().lower(),
        )
        from django.contrib.auth.models import Group
        group_name = {"MANAGER": "QuanLy", "RECEPTIONIST": "LeTan", "HOUSEKEEPER": "BuongPhong"}[self.cleaned_data["position"]]
        group, _ = Group.objects.get_or_create(name=group_name)
        user.groups.add(group)
        staff = super().save(commit=False)
        staff.user = user
        if commit:
            staff.save()
        return staff
