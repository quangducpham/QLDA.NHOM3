/* Trigger ghi nhật ký thay đổi trạng thái phiếu */
CREATE OR ALTER TRIGGER trg_booking_status_audit
ON dbo.booking
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF UPDATE(status)
    BEGIN
        INSERT INTO dbo.audit_log (table_name, row_id, action, old_data, new_data, db_user, changed_at)
        SELECT
            'booking',
            i.id,
            'STATUS_CHANGE',
            CONCAT('{"status":"', d.status, '"}'),
            CONCAT('{"status":"', i.status, '"}'),
            ORIGINAL_LOGIN(),
            SYSDATETIME()
        FROM inserted i
        JOIN deleted d ON d.id = i.id
        WHERE d.status <> i.status;
    END
END
GO

/* Trigger chặn sửa/xóa hóa đơn đã lập */
CREATE OR ALTER TRIGGER trg_invoice_readonly
ON dbo.invoice
AFTER UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;
    RAISERROR(N'Hóa đơn đã lập không được sửa hoặc xóa. Hãy lập hóa đơn điều chỉnh.', 16, 1);
    ROLLBACK TRANSACTION;
END
GO
