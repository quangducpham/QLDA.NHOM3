/* ============================================================================
   BƯỚC 0 – TẠO MÁY CHỦ / MẬT KHẨU KẾT NỐI (chạy 1 lần trong SSMS)
   File: sql/00_setup_login.sql
   Server: localhost\SQLEXPRESS  (hoặc instance bạn chọn trong SSMS)
============================================================================ */
 
/* 1. Bật chế độ xác thực hỗn hợp nếu máy bạn chưa bật.
   Trong SSMS: chuột phải Server > Properties > Security >
   Server authentication = SQL Server and Windows Authentication mode > OK,
   sau đó restart service SQL Server trong SQL Server Configuration Manager. */
 
/* 2. Tạo login (tài khoản cấp máy chủ) và user trong CSDL hotel. */
USE [master];
GO
IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'hotel_app')
BEGIN
    CREATE LOGIN [hotel_app]
        WITH PASSWORD = N'03082006',
             CHECK_POLICY = OFF,
             CHECK_EXPIRATION = OFF;
END
ELSE
BEGIN
    ALTER LOGIN [hotel_app] WITH PASSWORD = N'03082006';
END
GO
 
IF DB_ID(N'hotel') IS NULL
    CREATE DATABASE [hotel];
GO
 
USE [hotel];
GO
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'hotel_app')
    CREATE USER [hotel_app] FOR LOGIN [hotel_app];
GO
ALTER ROLE db_owner ADD MEMBER [hotel_app];
GO
 
/* 4. Cấp quyền tạo CSDL tạm cho pytest (test_hotel) – chỉ cần cho đồ án/test */
ALTER SERVER ROLE [dbcreator] ADD MEMBER [hotel_app];
GO
 
/* 3. Kiểm tra: phải thấy dòng hotel_app */
SELECT name, type_desc FROM sys.server_principals WHERE name = N'hotel_app';
SELECT name, type_desc FROM sys.database_principals WHERE name = N'hotel_app';
GO
 
/* ---------------------------------------------------------------------------
   Lưu ý bảo mật: đây là mật khẩu demo cho đồ án. Khi triển khai thật, đổi mật
   khẩu và cất trong biến môi trường / .env, không commit .env lên GitHub.
   Cách đổi mật khẩu trong SSMS:
   Security > Logins > hotel_app > Right click > Properties > Password.
--------------------------------------------------------------------------- */

