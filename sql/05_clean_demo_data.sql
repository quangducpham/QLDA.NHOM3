USE [hotel];
GO

SET NOCOUNT ON;
GO

-- Clear all demo bookings, invoices and audit logs.
-- Room categories, room types, rooms, amenities and services are kept.
-- The invoice table has a trigger that blocks DELETE, so disable it temporarily.
DISABLE TRIGGER trg_invoice_readonly ON dbo.invoice;
GO
DELETE FROM dbo.invoice;
GO
ENABLE TRIGGER trg_invoice_readonly ON dbo.invoice;
GO
DELETE FROM dbo.booking_service;
DELETE FROM dbo.booking_room;
DELETE FROM dbo.booking;
DELETE FROM dbo.audit_log;
DELETE FROM dbo.django_session;
GO

-- Remove all customer profiles. A new one is created automatically on the first real booking.
DELETE FROM dbo.customer;
GO

-- Remove junk accounts created during testing.
DELETE FROM dbo.auth_user_groups
WHERE user_id IN (SELECT id FROM dbo.auth_user WHERE username IN ('Duc', 'Duc12'));
GO
DELETE FROM dbo.auth_user_user_permissions
WHERE user_id IN (SELECT id FROM dbo.auth_user WHERE username IN ('Duc', 'Duc12'));
GO
DELETE FROM dbo.auth_user
WHERE username IN ('Duc', 'Duc12');
GO

-- Reset rooms to available after removing all bookings.
UPDATE dbo.room SET status = 'AVAILABLE';
GO

-- Reset identity counters for the tables that were fully emptied.
DBCC CHECKIDENT ('dbo.invoice', RESEED, 0);
DBCC CHECKIDENT ('dbo.booking_service', RESEED, 0);
DBCC CHECKIDENT ('dbo.booking_room', RESEED, 0);
DBCC CHECKIDENT ('dbo.booking', RESEED, 0);
DBCC CHECKIDENT ('dbo.audit_log', RESEED, 0);
GO

PRINT 'Clean completed. Kept users: admin, letan, buongphong, khach.';
GO
