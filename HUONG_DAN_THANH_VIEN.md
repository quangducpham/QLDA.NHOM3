# HƯỚNG DẪN DÀNH CHO THÀNH VIÊN NHÓM

Repo: `https://github.com/quangducpham/QLDA.NHOM3.git`  
Nhánh chính: `main`  
Công nghệ: **Django 5.2 + SQL Server (SSMS)**, ODBC Driver 17, DRF + Swagger, ReportLab PDF.

> **Nguyên tắc chung:** Code lấy chung từ GitHub, nhưng **mỗi người có một CSDL riêng** và **file `.env` riêng**. Không commit `.env` lên Git.

---

## BƯỚC 0: Cài công cụ (làm 1 lần)

| Công cụ | Ghi chú |
|---|---|
| Git for Windows | Có Git Credential Manager để đăng nhập GitHub |
| Python 3.12 | Project đang dùng Python 3.12 |
| SQL Server + SSMS | SQL Server Express là đủ |
| **ODBC Driver 17 for SQL Server** | Bắt buộc, `config/settings.py` dùng đúng driver này |

Nếu PowerShell chặn kích hoạt venv, chạy 1 lần:
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

---

## BƯỚC 1: Clone repo & tạo môi trường ảo

```powershell
cd D:\Projects        # chọn thư mục làm việc của bạn
git clone https://github.com/quangducpham/QLDA.NHOM3.git
cd QLDA.NHOM3

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Sau khi activate, mọi lệnh `python ...` đều chạy trong `.venv`.

---

## BƯỚC 2: Tạo CSDL RIÊNG trong SSMS

### 2.1. Đặt tên CSDL theo quy ước nhóm
```
hotel_<tenban>
```
Ví dụ: `hotel_quangduc`, `hotel_lan`, `hotel_minh` (không dấu, không khoảng trắng).

### 2.2. Chọn 1 trong 2 trường hợp

#### Trường hợp A: Mỗi máy cài SQL Server riêng (phổ biến)
Có thể dùng chung login `hotel_app`, chỉ khác tên CSDL.  
Mở SSMS → **New Query** → chạy (thay `<tenban>` và mật khẩu của bạn):

```sql
USE [master];
GO
IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'hotel_app')
    CREATE LOGIN [hotel_app] WITH PASSWORD = N'MatKhauCuaBan',
        CHECK_POLICY = OFF, CHECK_EXPIRATION = OFF;
GO
IF DB_ID(N'hotel_<tenban>') IS NULL
    CREATE DATABASE [hotel_<tenban>];
GO
USE [hotel_<tenban>];
GO
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'hotel_app')
    CREATE USER [hotel_app] FOR LOGIN [hotel_app];
GO
ALTER ROLE db_owner ADD MEMBER [hotel_app];
ALTER SERVER ROLE [dbcreator] ADD MEMBER [hotel_app];   -- cần nếu chạy pytest
GO
```

> Nếu đã có sẵn login `hotel_app` trên máy mình, chỉ cần tạo CSDL mới và cấp `db_owner` cho login đó.

#### Trường hợp B: Cả nhóm dùng chung 1 server SQL Server
**Không dùng chung login.** Mỗi người tạo login riêng + CSDL riêng:

```sql
USE [master];
GO
IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'login_<tenban>')
    CREATE LOGIN [login_<tenban>] WITH PASSWORD = N'MatKhauRieng',
        CHECK_POLICY = OFF, CHECK_EXPIRATION = OFF;
GO
IF DB_ID(N'hotel_<tenban>') IS NULL
    CREATE DATABASE [hotel_<tenban>];
GO
USE [hotel_<tenban>];
GO
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'login_<tenban>')
    CREATE USER [login_<tenban>] FOR LOGIN [login_<tenban>];
GO
ALTER ROLE db_owner ADD MEMBER [login_<tenban>];
ALTER SERVER ROLE [dbcreator] ADD MEMBER [login_<tenban>];
GO
```

**Nếu SQL Server chưa đăng nhập được bằng tài khoản mật khẩu:**  
SSMS → chuột phải Server → **Properties → Security** → chọn *SQL Server and Windows Authentication mode* → OK → restart dịch vụ SQL Server trong *SQL Server Configuration Manager*.

---

## BƯỚC 3: Tạo file `.env` riêng

```powershell
Copy-Item .env.example .env
```

Mở `.env` và sửa cho đúng CSDL vừa tạo:

```env
SECRET_KEY=chuoi-ngau-nhien-cua-ban
DEBUG=True
DB_NAME=hotel_<tenban>
DB_USER=hotel_app              # hoặc login_<tenban> nếu dùng chung server
DB_PASSWORD=MatKhauCuaBan
DB_HOST=localhost              # hoặc IP máy chủ nếu dùng chung server
DB_PORT=
```

> `config/settings.py` đã đọc các biến này, **không cần sửa code**.  
> `.env` nằm trong `.gitignore` → sẽ không bao giờ bị đẩy lên GitHub.

---

## BƯỚC 4: Tạo bảng, dữ liệu mẫu và script SQL

Chạy lần lượt trong PowerShell (đang ở thư mục repo, đã activate `.venv`):

```powershell
python manage.py migrate
python manage.py create_demo_users     # 4 tài khoản: admin, letan, buongphong, khach
python manage.py seed_data             # tuỳ chọn: sinh dữ liệu mẫu
```

4 tài khoản demo sau `create_demo_users`:

| Tài khoản | Vai trò |
|---|---|
| `admin` | Quản lý / Admin |
| `letan` | Lễ tân |
| `buongphong` | Buồng phòng |
| `khach` | Khách |

Tiếp theo, mở từng file trong thư mục `sql/` bằng SSMS theo thứ tự:
```
00_setup_login.sql  -> 01_views.sql -> 02_procedures.sql -> 03_triggers.sql
-> 04_security.sql -> 05_clean_demo_data.sql
```
**Trước khi chạy mỗi file, đổi `USE [hotel]` thành `USE [hotel_<tenban>]`.**  
(Không commit file SQL đã đổi tên CSDL cá nhân lên Git.)

---

## BƯỚC 5: Chạy project & kiểm tra

```powershell
python manage.py check
python manage.py runserver
```

- Web: http://127.0.0.1:8000
- Swagger API: http://127.0.0.1:8000/api/docs/ (hoặc đường dẫn Swagger trong `config/urls.py`)
- Trong SSMS: phải thấy CSDL `hotel_<tenban>` có bảng và dữ liệu.

---

## BƯỚC 6: Làm việc nhóm trên Git (QUAN TRỌNG)

### 6.1. Cấu hình danh tính GitHub của chính bạn (1 lần)
```powershell
git config --global user.name "TenGitHubCuaBan"
git config --global user.email "email-github-cua-ban@example.com"
```
> Phải dùng tên/email GitHub của mình thì trang **Insights → Contributors** mới ghi nhận đúng đóng góp.

### 6.2. Trước khi bắt đầu việc mới
```powershell
git checkout main
git pull origin main
git checkout -b feature/ten-cong-viec
```
Ví dụ tên nhánh: `feature/loc-phong`, `fix/validate-dat-coc`, `docs/readme`.

### 6.3. Code → Commit → Push
```powershell
git status                     # kiểm tra: không có .env, .venv/
git add .
git commit -m "Mo ta ngan gon viec da lam"
git push -u origin feature/ten-cong-viec
```

### 6.4. Tạo Pull Request (PR)
1. Lên repo GitHub → **Pull requests → New pull request**.
2. Chọn `base: main`, `compare: feature/ten-cong-viec`.
3. Nếu có Issue được giao, ghi `Closes #<so-issue>` vào mô tả.
4. Bấm **Create pull request** → chờ thành viên khác review và merge.

### 6.5. Sau khi PR được merge
```powershell
git checkout main
git pull origin main
git branch -d feature/ten-cong-viec
```

### 6.6. Nếu có người khác đổi model / migration
```powershell
git checkout main
git pull origin main
python manage.py migrate       # chạy trên CSDL RIÊNG của bạn
```

---

## QUY ƯỚC BẮT BUỘC
- ❌ Không push trực tiếp lên `main`; luôn dùng nhánh riêng + PR.
- ❌ Không commit `.env`, `.venv/`, `__pycache__/`, `db.sqlite3`, file `.bak`.
- ❌ Không tạo commit rỗng / commit giả tên người khác.
- ✅ Mỗi người một CSDL `hotel_<tenban>` và một `.env` riêng.
- ✅ Nếu đổi `models.py`: chạy `python manage.py makemigrations`, commit cả file migration, ghi rõ trong PR.
- ✅ Nếu đổi script `sql/`: ghi rõ trong PR để cả nhóm chạy lại trên DB của mình.
- ✅ Giao việc qua tab **Issues** trên GitHub.

---

## XỬ LÝ LỖI THƯỜNG GẶP

| Lỗi | Cách sửa |
|---|---|
| Hỏi đăng nhập GitHub khi push | Đăng nhập qua trình duyệt / Git Credential Manager, hoặc dùng Personal Access Token |
| `src refspec main does not match any` | Chưa có commit → chạy `git commit` trước khi push |
| `Login failed for user 'hotel_app'` | Kiểm tra `DB_USER`/`DB_PASSWORD` trong `.env`, bật SQL Authentication, kiểm tra login/user trong SSMS |
| `IM002: Data source name not found / ODBC Driver 17` | Cài **ODBC Driver 17 for SQL Server** |
| `Activate.ps1 bị chặn` | Chạy `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` rồi mở lại PowerShell |
| `Table ... doesn't exist` | Chạy `python manage.py migrate` trên đúng CSDL trong `.env` |
| Conflict khi `git pull` | Mở file conflict, sửa nội dung → `git add .` → `git commit` → `git push` |

---

## CHECKLIST NỘP BÀI CHO THẦY (mỗi thành viên)
- [ ] Ảnh SSMS thể hiện tên CSDL riêng `hotel_<tenban>` + danh sách bảng/dữ liệu.
- [ ] Ảnh cấu hình `.env` (che mật khẩu) hoặc đoạn `DB_NAME=...`.
- [ ] Ảnh web chạy local trên CSDL của mình.
- [ ] Ít nhất 1 nhánh + 1 PR đã được merge vào `main` (xem ở tab Pull requests / Insights → Contributors).
