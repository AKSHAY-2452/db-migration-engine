-- Sample database with 2 test tables for migration testing

-- Create customers table
CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY,
    customer_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create orders table
CREATE TABLE orders (
    order_id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    order_date DATE NOT NULL,
    total_amount DECIMAL(10, 2),
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- Insert sample data into customers
INSERT INTO customers (customer_name, email, phone) VALUES
('John Doe', 'john.doe@example.com', '555-0001'),
('Jane Smith', 'jane.smith@example.com', '555-0002'),
('Bob Johnson', 'bob.johnson@example.com', '555-0003');

-- Insert sample data into orders
INSERT INTO orders (customer_id, order_date, total_amount, status) VALUES
(1, '2024-01-15', 150.00, 'completed'),
(1, '2024-01-20', 75.50, 'completed'),
(2, '2024-02-01', 200.00, 'pending'),
(3, '2024-02-05', 89.99, 'completed');

-- Create indexes for better performance
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_customers_email ON customers(email);
