/* Các view nghiệp vụ – SQL Server (SSMS) */
CREATE OR ALTER VIEW v_available_rooms AS
SELECT r.id, r.room_number, r.floor, r.price_per_night,
       c.name AS category, t.name AS room_type, t.capacity, r.status
FROM dbo.room r
JOIN dbo.room_category c ON c.id = r.category_id
JOIN dbo.room_type t ON t.id = r.room_type_id
WHERE r.status NOT IN ('MAINTENANCE', 'OCCUPIED', 'CLEANING', 'BOOKED');
GO
 
CREATE OR ALTER VIEW v_booking_summary AS
SELECT b.id AS booking_id, c.full_name AS customer_name, c.phone,
       b.check_in, b.check_out, b.status, b.deposit,
       COUNT(DISTINCT br.room_id) AS room_count,
       SUM(br.price) AS room_price_per_night
FROM dbo.booking b
JOIN dbo.customer c ON c.id = b.customer_id
LEFT JOIN dbo.booking_room br ON br.booking_id = b.id
GROUP BY b.id, c.full_name, c.phone, b.check_in, b.check_out, b.status, b.deposit;
GO
 
CREATE OR ALTER VIEW v_monthly_revenue AS
SELECT YEAR(paid_at) AS year, MONTH(paid_at) AS month,
       SUM(total) AS revenue, COUNT(*) AS invoice_count
FROM dbo.invoice
GROUP BY YEAR(paid_at), MONTH(paid_at);
GO
 
CREATE OR ALTER VIEW v_current_guests AS
SELECT b.id AS booking_id, c.full_name, c.phone, r.room_number, b.check_out
FROM dbo.booking b
JOIN dbo.customer c ON c.id = b.customer_id
JOIN dbo.booking_room br ON br.booking_id = b.id
JOIN dbo.room r ON r.id = br.room_id
WHERE b.status = 'CHECKED_IN';
GO
