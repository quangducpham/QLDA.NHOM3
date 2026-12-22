/* Phân quyền CSDL theo 4 vai trò (chạy sau khi đã tạo user hotel_app)
   LƯU Ý: KHÔNG dùng USE [hotel] ở đây. Migration chạy script này trên cả
   CSDL thật lẫn CSDL test (test_hotel), nên phải dùng CSDL hiện tại. */
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'role_QuanLy' AND type = 'R')
    CREATE ROLE role_QuanLy;
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'role_LeTan' AND type = 'R')
    CREATE ROLE role_LeTan;
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'role_BuongPhong' AND type = 'R')
    CREATE ROLE role_BuongPhong;
GO
ALTER ROLE role_QuanLy ADD MEMBER hotel_app;
ALTER ROLE role_LeTan ADD MEMBER hotel_app;
ALTER ROLE role_BuongPhong ADD MEMBER hotel_app;
GO
GRANT SELECT ON v_current_guests TO role_LeTan;
GRANT SELECT ON v_monthly_revenue TO role_QuanLy;
GRANT SELECT ON audit_log TO role_QuanLy;
GRANT UPDATE ON room TO role_BuongPhong;
GO
