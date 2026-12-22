/* Thủ tục nghiệp vụ – SQL Server (SSMS) */
 
/* Tìm phòng trống theo khoảng ngày [check_in, check_out) */
CREATE OR ALTER PROCEDURE sp_find_available_rooms
    @check_in DATE, @check_out DATE, @guests INT = 1
AS
BEGIN
    SET NOCOUNT ON;
    SELECT r.id, r.room_number, r.price_per_night, c.name AS category,
           t.name AS room_type, t.capacity
    FROM dbo.room r
    JOIN dbo.room_category c ON c.id = r.category_id
    JOIN dbo.room_type t ON t.id = r.room_type_id
    WHERE r.status = 'AVAILABLE'
      AND t.capacity >= @guests
      AND NOT EXISTS (
          SELECT 1 FROM dbo.booking_room br
          JOIN dbo.booking b ON b.id = br.booking_id
          WHERE br.room_id = r.id
            AND b.status IN ('PENDING','CONFIRMED','CHECKED_IN')
            AND b.check_in < @check_out AND b.check_out > @check_in
      )
    ORDER BY r.price_per_night;
END
GO
 
/* Kiểm tra sự chồng lấn khoảng ngày (dùng trong trigger / ứng dụng) */
CREATE OR ALTER PROCEDURE sp_check_overlap
    @room_id INT, @check_in DATE, @check_out DATE, @except_booking_id INT = 0
AS
BEGIN
    SET NOCOUNT ON;
    SELECT CASE WHEN EXISTS (
        SELECT 1 FROM dbo.booking_room br
        JOIN dbo.booking b ON b.id = br.booking_id
        WHERE br.room_id = @room_id
          AND b.id <> @except_booking_id
          AND b.status IN ('PENDING','CONFIRMED','CHECKED_IN')
          AND b.check_in < @check_out AND b.check_out > @check_in
    ) THEN 1 ELSE 0 END AS is_overlap;
END
GO
 
/* Hàm tính tổng tiền phiếu (đã gồm VAT, trừ cọc) */
CREATE OR ALTER FUNCTION fn_booking_total(@booking_id INT)
RETURNS DECIMAL(14,0)
AS
BEGIN
    DECLARE @room DECIMAL(14,0) = 0, @svc DECIMAL(14,0) = 0, @deposit DECIMAL(14,0) = 0;
    DECLARE @nights INT = 1;
 
    SELECT @nights = DATEDIFF(DAY, check_in, check_out), @deposit = deposit
    FROM dbo.booking WHERE id = @booking_id;
 
    SELECT @room = ISNULL(SUM(price * @nights), 0) FROM dbo.booking_room WHERE booking_id = @booking_id;
    SELECT @svc = ISNULL(SUM(quantity * unit_price), 0) FROM dbo.booking_service WHERE booking_id = @booking_id;
 
    RETURN @room + @svc + ROUND((@room + @svc) * 0.10, 0) - @deposit;
END
GO
