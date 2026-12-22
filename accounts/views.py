from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from .forms import RegisterForm, StaffForm
from .models import Customer, Staff


class CustomLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy("rooms:list")


class CustomLogoutView(LogoutView):
    next_page = "rooms:list"


def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Đăng ký thành công! Chúc bạn đặt phòng vui vẻ.")
            return redirect("rooms:list")
    else:
        form = RegisterForm()
    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    customer = Customer.objects.filter(user=request.user).first()
    return render(request, "accounts/profile.html", {"customer": customer})


@login_required
def change_password(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Đổi mật khẩu thành công.")
            return redirect("accounts:profile")
    else:
        form = PasswordChangeForm(request.user)
    return render(request, "accounts/change_password.html", {"form": form})


@permission_required("accounts.add_staff", raise_exception=True)
def staff_list(request):
    return render(request, "accounts/staff_list.html", {"staffs": Staff.objects.select_related("user", "manager")})


@permission_required("accounts.add_staff", raise_exception=True)
def staff_create(request):
    if request.method == "POST":
        form = StaffForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Đã tạo tài khoản nhân viên.")
            return redirect("accounts:staff_list")
    else:
        form = StaffForm()
    return render(request, "accounts/staff_form.html", {"form": form})
