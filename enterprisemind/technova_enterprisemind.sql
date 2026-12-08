
-- ============================================================
-- EnterpriseMind AI - TechNova Solutions fictional demo dataset
-- PostgreSQL 14+ recommended
-- All names, email addresses and records are fictional.
-- ============================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE SCHEMA IF NOT EXISTS technova;
SET search_path TO technova, public;

-- 1. Employees: internal directory and demo HR attributes.
CREATE TABLE IF NOT EXISTS employees (
    employee_id       VARCHAR(10) PRIMARY KEY,
    full_name         VARCHAR(100) NOT NULL,
    department        VARCHAR(50) NOT NULL,
    designation       VARCHAR(80) NOT NULL,
    work_email        VARCHAR(150) UNIQUE NOT NULL,
    employment_status VARCHAR(20) NOT NULL CHECK (employment_status IN ('ACTIVE','ON_LEAVE','INACTIVE')),
    date_of_joining   DATE NOT NULL,
    annual_leave_total INTEGER NOT NULL CHECK (annual_leave_total >= 0),
    annual_leave_used  INTEGER NOT NULL DEFAULT 0 CHECK (annual_leave_used >= 0),
    sick_leave_total   INTEGER NOT NULL DEFAULT 10 CHECK (sick_leave_total >= 0),
    sick_leave_used    INTEGER NOT NULL DEFAULT 0 CHECK (sick_leave_used >= 0),
    manager_employee_id VARCHAR(10) REFERENCES employees(employee_id),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (annual_leave_used <= annual_leave_total),
    CHECK (sick_leave_used <= sick_leave_total)
);

-- 2. Customers: identity and contact details. No payment card data is stored.
CREATE TABLE IF NOT EXISTS customers (
    customer_id       VARCHAR(10) PRIMARY KEY,
    full_name         VARCHAR(100) NOT NULL,
    email             VARCHAR(150) UNIQUE NOT NULL,
    phone             VARCHAR(20),
    customer_type     VARCHAR(20) NOT NULL CHECK (customer_type IN ('STANDARD','PREMIUM','ENTERPRISE')),
    account_status    VARCHAR(20) NOT NULL CHECK (account_status IN ('ACTIVE','SUSPENDED','CLOSED')),
    city              VARCHAR(80),
    state             VARCHAR(80),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Product catalogue.
CREATE TABLE IF NOT EXISTS products (
    product_id        VARCHAR(10) PRIMARY KEY,
    product_name      VARCHAR(120) NOT NULL,
    category          VARCHAR(50) NOT NULL,
    unit_price        NUMERIC(12,2) NOT NULL CHECK (unit_price >= 0),
    is_active         BOOLEAN NOT NULL DEFAULT TRUE
);

-- 4. Orders: one order belongs to one customer.
CREATE TABLE IF NOT EXISTS orders (
    order_id          VARCHAR(12) PRIMARY KEY,
    customer_id       VARCHAR(10) NOT NULL REFERENCES customers(customer_id),
    order_date        DATE NOT NULL,
    order_status      VARCHAR(25) NOT NULL CHECK (order_status IN
                      ('PLACED','CONFIRMED','PROCESSING','SHIPPED','DELIVERED','CANCELLED','RETURN_REQUESTED','RETURNED')),
    total_amount      NUMERIC(12,2) NOT NULL CHECK (total_amount >= 0),
    currency          CHAR(3) NOT NULL DEFAULT 'INR',
    estimated_delivery_date DATE,
    notes             TEXT,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Order items: an order can contain one or more products.
CREATE TABLE IF NOT EXISTS order_items (
    order_item_id     BIGSERIAL PRIMARY KEY,
    order_id          VARCHAR(12) NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    product_id        VARCHAR(10) NOT NULL REFERENCES products(product_id),
    quantity          INTEGER NOT NULL CHECK (quantity > 0),
    unit_price        NUMERIC(12,2) NOT NULL CHECK (unit_price >= 0),
    line_total        NUMERIC(12,2) GENERATED ALWAYS AS (quantity * unit_price) STORED,
    UNIQUE(order_id, product_id)
);

-- 6. Shipments: shipment tracking and delivery status.
CREATE TABLE IF NOT EXISTS shipments (
    shipment_id       VARCHAR(12) PRIMARY KEY,
    order_id          VARCHAR(12) UNIQUE NOT NULL REFERENCES orders(order_id),
    carrier           VARCHAR(60),
    tracking_number   VARCHAR(60) UNIQUE,
    shipment_status   VARCHAR(25) NOT NULL CHECK (shipment_status IN
                      ('NOT_DISPATCHED','PICKED_UP','IN_TRANSIT','OUT_FOR_DELIVERY','DELIVERED','DELAYED','EXCEPTION','RETURN_TO_SENDER')),
    dispatch_date     DATE,
    estimated_delivery_date DATE,
    delivered_at      TIMESTAMPTZ,
    last_tracking_update TIMESTAMPTZ,
    tracking_note     TEXT
);

-- 7. Payments: transaction status, not sensitive card information.
CREATE TABLE IF NOT EXISTS payments (
    payment_id        VARCHAR(12) PRIMARY KEY,
    order_id          VARCHAR(12) NOT NULL REFERENCES orders(order_id),
    payment_date      DATE,
    amount            NUMERIC(12,2) NOT NULL CHECK (amount >= 0),
    payment_method    VARCHAR(30) NOT NULL CHECK (payment_method IN ('UPI','CARD','NET_BANKING','BANK_TRANSFER')),
    payment_status    VARCHAR(20) NOT NULL CHECK (payment_status IN ('PENDING','AUTHORIZED','PAID','FAILED','REFUNDED','PARTIALLY_REFUNDED')),
    transaction_reference VARCHAR(60) UNIQUE,
    refund_amount     NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (refund_amount >= 0 AND refund_amount <= amount)
);

-- 8. Support tickets: status, priority and service ownership.
CREATE TABLE IF NOT EXISTS support_tickets (
    ticket_id         VARCHAR(12) PRIMARY KEY,
    customer_id       VARCHAR(10) NOT NULL REFERENCES customers(customer_id),
    order_id          VARCHAR(12) REFERENCES orders(order_id),
    subject           VARCHAR(180) NOT NULL,
    description       TEXT NOT NULL,
    category          VARCHAR(40) NOT NULL,
    priority          VARCHAR(5) NOT NULL CHECK (priority IN ('P1','P2','P3','P4')),
    ticket_status     VARCHAR(30) NOT NULL CHECK (ticket_status IN
                      ('OPEN','IN_PROGRESS','WAITING_FOR_CUSTOMER','WAITING_FOR_THIRD_PARTY','RESOLVED','CLOSED')),
    assigned_team     VARCHAR(60) NOT NULL,
    created_at        TIMESTAMPTZ NOT NULL,
    updated_at        TIMESTAMPTZ NOT NULL,
    resolution_summary TEXT
);

-- Helpful indexes for common customer queries.
CREATE INDEX IF NOT EXISTS idx_orders_customer_date ON orders(customer_id, order_date DESC);
CREATE INDEX IF NOT EXISTS idx_tickets_customer_created ON support_tickets(customer_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_shipments_status ON shipments(shipment_status);
CREATE INDEX IF NOT EXISTS idx_payments_order ON payments(order_id);

-- ============================================================
-- SEED DATA: 10 records in each principal/demo table.
-- ============================================================

INSERT INTO employees
(employee_id, full_name, department, designation, work_email, employment_status,
 date_of_joining, annual_leave_total, annual_leave_used, sick_leave_total, sick_leave_used, manager_employee_id)
VALUES
('EMP001','Aarav Shah','Engineering','Engineering Manager','aarav.shah@technova.example','ACTIVE','2021-04-12',18,6,10,1,NULL),
('EMP002','Riya Patel','Human Resources','HR Executive','riya.patel@technova.example','ACTIVE','2022-07-18',18,8,10,2,'EMP001'),
('EMP003','Kabir Mehta','Customer Support','Support Specialist','kabir.mehta@technova.example','ACTIVE','2023-02-06',18,4,10,0,'EMP001'),
('EMP004','Anaya Desai','Sales','Account Executive','anaya.desai@technova.example','ACTIVE','2022-11-21',18,10,10,1,'EMP001'),
('EMP005','Vivaan Joshi','Finance','Finance Analyst','vivaan.joshi@technova.example','ACTIVE','2024-01-15',18,3,10,0,'EMP001'),
('EMP006','Isha Trivedi','Engineering','Backend Developer','isha.trivedi@technova.example','ACTIVE','2024-06-10',18,7,10,2,'EMP001'),
('EMP007','Dev Malhotra','Operations','Operations Coordinator','dev.malhotra@technova.example','ON_LEAVE','2023-09-04',18,12,10,3,'EMP001'),
('EMP008','Myra Nair','Customer Support','Support Lead','myra.nair@technova.example','ACTIVE','2020-08-17',18,5,10,1,'EMP001'),
('EMP009','Reyansh Kulkarni','Compliance','Compliance Analyst','reyansh.kulkarni@technova.example','ACTIVE','2023-05-08',18,9,10,0,'EMP001'),
('EMP010','Sara Khan','Product','Product Analyst','sara.khan@technova.example','ACTIVE','2025-01-20',18,2,10,0,'EMP001')
ON CONFLICT (employee_id) DO NOTHING;

INSERT INTO customers
(customer_id, full_name, email, phone, customer_type, account_status, city, state)
VALUES
('CUS001','Karan Mehta','karan.mehta@example.net','+91-9000000101','PREMIUM','ACTIVE','Ahmedabad','Gujarat'),
('CUS002','Neha Desai','neha.desai@example.net','+91-9000000102','STANDARD','ACTIVE','Surat','Gujarat'),
('CUS003','Arjun Rao','arjun.rao@example.net','+91-9000000103','ENTERPRISE','ACTIVE','Bengaluru','Karnataka'),
('CUS004','Mira Shah','mira.shah@example.net','+91-9000000104','PREMIUM','ACTIVE','Vadodara','Gujarat'),
('CUS005','Ibrahim Sheikh','ibrahim.sheikh@example.net','+91-9000000105','STANDARD','ACTIVE','Pune','Maharashtra'),
('CUS006','Tara Iyer','tara.iyer@example.net','+91-9000000106','ENTERPRISE','ACTIVE','Chennai','Tamil Nadu'),
('CUS007','Nikhil Verma','nikhil.verma@example.net','+91-9000000107','STANDARD','SUSPENDED','Jaipur','Rajasthan'),
('CUS008','Aditi Kapoor','aditi.kapoor@example.net','+91-9000000108','PREMIUM','ACTIVE','Delhi','Delhi'),
('CUS009','Rohan Patel','rohan.patel@example.net','+91-9000000109','STANDARD','ACTIVE','Rajkot','Gujarat'),
('CUS010','Zoya Fernandes','zoya.fernandes@example.net','+91-9000000110','ENTERPRISE','ACTIVE','Mumbai','Maharashtra')
ON CONFLICT (customer_id) DO NOTHING;

INSERT INTO products (product_id, product_name, category, unit_price, is_active)
VALUES
('PRD001','CloudDesk Team','SaaS Subscription',12000.00,TRUE),
('PRD002','SecureVault Basic','Cloud Backup',8500.00,TRUE),
('PRD003','InsightBI Starter','Analytics Software',15000.00,TRUE),
('PRD004','Managed Setup','Professional Services',5000.00,TRUE),
('PRD005','SecureVault Pro','Cloud Backup',18000.00,TRUE),
('PRD006','CloudDesk Enterprise','SaaS Subscription',42000.00,TRUE),
('PRD007','InsightBI Pro','Analytics Software',28000.00,TRUE),
('PRD008','Admin Training','Professional Services',7000.00,TRUE),
('PRD009','API Integration Pack','Professional Services',11000.00,TRUE),
('PRD010','Priority Support Add-on','Support Plan',6000.00,TRUE)
ON CONFLICT (product_id) DO NOTHING;

INSERT INTO orders
(order_id, customer_id, order_date, order_status, total_amount, estimated_delivery_date, notes)
VALUES
('ORD1001','CUS001','2026-11-20','DELIVERED',17000.00,'2026-11-29','Delivered successfully.'),
('ORD1002','CUS002','2026-11-24','SHIPPED',8500.00,'2026-12-10','Carrier has collected the parcel.'),
('ORD1003','CUS003','2026-11-25','PROCESSING',42000.00,'2026-12-12','Enterprise configuration in progress.'),
('ORD1004','CUS004','2026-11-26','RETURN_REQUESTED',15000.00,'2026-12-08','Customer requested return after delivery.'),
('ORD1005','CUS005','2026-11-27','CONFIRMED',5000.00,'2026-12-11','Awaiting fulfillment.'),
('ORD1006','CUS006','2026-11-28','DELIVERED',28000.00,'2026-12-03','Delivered and signed for.'),
('ORD1007','CUS007','2026-11-29','CANCELLED',8500.00,NULL,'Cancelled before dispatch; refund initiated.'),
('ORD1008','CUS008','2026-11-30','SHIPPED',18000.00,'2026-12-09','In transit; carrier scan received.'),
('ORD1009','CUS009','2026-12-01','PLACED',12000.00,'2026-12-15','Payment verification pending.'),
('ORD1010','CUS010','2026-12-02','PROCESSING',53000.00,'2026-12-16','Multiple services are being provisioned.')
ON CONFLICT (order_id) DO NOTHING;

INSERT INTO order_items (order_id, product_id, quantity, unit_price)
VALUES
('ORD1001','PRD001',1,12000.00),('ORD1001','PRD004',1,5000.00),
('ORD1002','PRD002',1,8500.00),
('ORD1003','PRD006',1,42000.00),
('ORD1004','PRD003',1,15000.00),
('ORD1005','PRD004',1,5000.00),
('ORD1006','PRD007',1,28000.00),
('ORD1007','PRD002',1,8500.00),
('ORD1008','PRD005',1,18000.00),
('ORD1009','PRD001',1,12000.00),
('ORD1010','PRD006',1,1*42000.00),
('ORD1010','PRD008',1,7000.00),
('ORD1010','PRD009',1,4000.00)
ON CONFLICT (order_id, product_id) DO NOTHING;

INSERT INTO shipments
(shipment_id, order_id, carrier, tracking_number, shipment_status, dispatch_date,
 estimated_delivery_date, delivered_at, last_tracking_update, tracking_note)
VALUES
('SHP1001','ORD1001','BlueDart','BDTN100001','DELIVERED','2026-11-22','2026-11-29','2026-11-27 14:20+05:30','2026-11-27 14:20+05:30','Delivered to recipient.'),
('SHP1002','ORD1002','Delhivery','DLTN100002','IN_TRANSIT','2026-12-01','2026-12-10',NULL,'2026-12-08 08:30+05:30','Arrived at Ahmedabad sorting hub.'),
('SHP1003','ORD1003','Internal Fulfillment',NULL,'NOT_DISPATCHED',NULL,'2026-12-12',NULL,'2026-12-07 16:00+05:30','Configuration and quality checks underway.'),
('SHP1004','ORD1004','BlueDart','BDTN100004','DELIVERED','2026-11-27','2026-12-03','2026-12-02 12:10+05:30','2026-12-02 12:10+05:30','Delivered; return request subsequently opened.'),
('SHP1005','ORD1005','Delhivery',NULL,'NOT_DISPATCHED',NULL,'2026-12-11',NULL,'2026-12-07 10:00+05:30','Label preparation pending.'),
('SHP1006','ORD1006','BlueDart','BDTN100006','DELIVERED','2026-11-30','2026-12-03','2026-12-02 17:45+05:30','2026-12-02 17:45+05:30','Delivered and signed for.'),
('SHP1007','ORD1007','Delhivery',NULL,'NOT_DISPATCHED',NULL,NULL,NULL,'2026-11-29 13:00+05:30','Shipment cancelled before dispatch.'),
('SHP1008','ORD1008','Delhivery','DLTN100008','DELAYED','2026-12-02','2026-12-09',NULL,'2026-12-08 07:15+05:30','Weather disruption reported by carrier; revised estimate pending.'),
('SHP1009','ORD1009','Internal Fulfillment',NULL,'NOT_DISPATCHED',NULL,'2026-12-15',NULL,'2026-12-02 09:00+05:30','Awaiting payment verification.'),
('SHP1010','ORD1010','Internal Fulfillment',NULL,'NOT_DISPATCHED',NULL,'2026-12-16',NULL,'2026-12-07 18:00+05:30','Digital services provisioning in progress.')
ON CONFLICT (shipment_id) DO NOTHING;

INSERT INTO payments
(payment_id, order_id, payment_date, amount, payment_method, payment_status, transaction_reference, refund_amount)
VALUES
('PAY1001','ORD1001','2026-11-20',17000.00,'UPI','PAID','TXN-TN-1001',0),
('PAY1002','ORD1002','2026-11-24',8500.00,'CARD','PAID','TXN-TN-1002',0),
('PAY1003','ORD1003','2026-11-25',42000.00,'NET_BANKING','PAID','TXN-TN-1003',0),
('PAY1004','ORD1004','2026-11-26',15000.00,'CARD','PAID','TXN-TN-1004',0),
('PAY1005','ORD1005','2026-11-27',5000.00,'UPI','AUTHORIZED','TXN-TN-1005',0),
('PAY1006','ORD1006','2026-11-28',28000.00,'BANK_TRANSFER','PAID','TXN-TN-1006',0),
('PAY1007','ORD1007','2026-11-29',8500.00,'UPI','REFUNDED','TXN-TN-1007',8500.00),
('PAY1008','ORD1008','2026-11-30',18000.00,'CARD','PAID','TXN-TN-1008',0),
('PAY1009','ORD1009',NULL,12000.00,'UPI','PENDING',NULL,0),
('PAY1010','ORD1010','2026-12-02',53000.00,'NET_BANKING','PAID','TXN-TN-1010',0)
ON CONFLICT (payment_id) DO NOTHING;

INSERT INTO support_tickets
(ticket_id, customer_id, order_id, subject, description, category, priority, ticket_status,
 assigned_team, created_at, updated_at, resolution_summary)
VALUES
('TKT2001','CUS001','ORD1001','Invoice copy required','Customer needs a duplicate invoice for the delivered order.','BILLING','P4','RESOLVED','Billing Support','2026-11-28 10:00+05:30','2026-11-28 15:00+05:30','Invoice copy emailed to verified billing contact.'),
('TKT2002','CUS002','ORD1002','Shipment tracking not moving','Tracking has not changed since the parcel reached the sorting hub.','SHIPPING','P2','IN_PROGRESS','Logistics Support','2026-12-06 11:00+05:30','2026-12-08 08:30+05:30',NULL),
('TKT2003','CUS003','ORD1003','Enterprise setup timeline','Customer requests an update on configuration and provisioning.','IMPLEMENTATION','P3','WAITING_FOR_THIRD_PARTY','Enterprise Support','2026-12-05 09:30+05:30','2026-12-07 16:00+05:30',NULL),
('TKT2004','CUS004','ORD1004','Return request status','Customer asks whether the return has been approved.','RETURNS','P2','OPEN','Returns Team','2026-12-04 12:00+05:30','2026-12-07 12:00+05:30',NULL),
('TKT2005','CUS005','ORD1005','Delivery date confirmation','Customer asks when the order will be dispatched.','SHIPPING','P3','WAITING_FOR_CUSTOMER','Logistics Support','2026-12-06 14:00+05:30','2026-12-07 10:00+05:30',NULL),
('TKT2006','CUS006','ORD1006','Product activation help','Customer requested help activating the analytics subscription.','TECHNICAL','P3','RESOLVED','Technical Support','2026-12-03 10:00+05:30','2026-12-04 16:30+05:30','Activation steps completed with customer.'),
('TKT2007','CUS007','ORD1007','Refund confirmation','Customer asks whether the cancellation refund was processed.','REFUNDS','P3','CLOSED','Billing Support','2026-11-30 09:00+05:30','2026-12-04 13:00+05:30','Refund of INR 8500 initiated and payment status updated to refunded.'),
('TKT2008','CUS008','ORD1008','Delayed shipment','Customer asks why the shipment is delayed and wants an updated estimate.','SHIPPING','P2','IN_PROGRESS','Logistics Support','2026-12-07 09:00+05:30','2026-12-08 07:15+05:30',NULL),
('TKT2009','CUS009','ORD1009','Payment pending','Customer says the UPI payment was attempted but order remains unconfirmed.','PAYMENTS','P1','OPEN','Payments Team','2026-12-02 10:00+05:30','2026-12-07 09:00+05:30',NULL),
('TKT2010','CUS010','ORD1010','Provisioning progress','Customer wants confirmation of the services included and setup progress.','IMPLEMENTATION','P3','WAITING_FOR_CUSTOMER','Enterprise Support','2026-12-06 15:00+05:30','2026-12-07 18:00+05:30',NULL)
ON CONFLICT (ticket_id) DO NOTHING;

-- ============================================================
-- CUSTOMER-SAFE VIEWS
-- These views are useful for building fixed, parameterized
-- application queries. Always scope by authenticated customer_id.
-- ============================================================

CREATE OR REPLACE VIEW customer_order_overview AS
SELECT
    o.order_id,
    o.customer_id,
    c.full_name AS customer_name,
    o.order_date,
    o.order_status,
    o.total_amount,
    o.currency,
    o.estimated_delivery_date,
    s.shipment_status,
    s.carrier,
    s.tracking_number,
    s.tracking_note,
    s.last_tracking_update,
    p.payment_status,
    p.refund_amount
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
LEFT JOIN shipments s ON s.order_id = o.order_id
LEFT JOIN payments p ON p.order_id = o.order_id;

CREATE OR REPLACE VIEW customer_ticket_overview AS
SELECT
    t.ticket_id,
    t.customer_id,
    t.order_id,
    t.subject,
    t.category,
    t.priority,
    t.ticket_status,
    t.assigned_team,
    t.created_at,
    t.updated_at,
    t.resolution_summary
FROM support_tickets t;

-- ============================================================
-- VERIFICATION QUERIES
-- Expected: 10 rows in employees, customers, orders,
-- shipments, payments, support_tickets and products.
-- order_items contains 13 line items.
-- ============================================================

SELECT 'employees' AS table_name, COUNT(*) AS row_count FROM employees
UNION ALL SELECT 'customers', COUNT(*) FROM customers
UNION ALL SELECT 'products', COUNT(*) FROM products
UNION ALL SELECT 'orders', COUNT(*) FROM orders
UNION ALL SELECT 'order_items', COUNT(*) FROM order_items
UNION ALL SELECT 'shipments', COUNT(*) FROM shipments
UNION ALL SELECT 'payments', COUNT(*) FROM payments
UNION ALL SELECT 'support_tickets', COUNT(*) FROM support_tickets;

-- Example: look up an order after the application has authenticated
-- the customer and obtained the customer_id from the session.
-- SELECT * FROM customer_order_overview
-- WHERE customer_id = 'CUS002' AND order_id = 'ORD1002';

-- Example: customer's open tickets.
-- SELECT ticket_id, subject, priority, ticket_status, updated_at
-- FROM customer_ticket_overview
-- WHERE customer_id = 'CUS002'
-- ORDER BY created_at DESC;
