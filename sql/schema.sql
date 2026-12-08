-- PennyPilot MySQL 8+ Database Schema
-- Tagline: Take Control of Every Rupee.

CREATE DATABASE IF NOT EXISTS pennypilot
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE pennypilot;

-- 1. Users table: account credentials and profile
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(190) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Categories table: normalized spending & income classifications
CREATE TABLE IF NOT EXISTS categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    type ENUM('expense', 'income', 'both') NOT NULL DEFAULT 'expense',
    color VARCHAR(16) NOT NULL DEFAULT '#10B981',
    icon VARCHAR(32) NOT NULL DEFAULT 'tag',
    is_default BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Transactions table: income and expense ledger
-- Relationship: One user has many transactions; one category contains many transactions.
CREATE TABLE IF NOT EXISTS transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    category_id INT NOT NULL,
    title VARCHAR(180) NOT NULL,
    type ENUM('income', 'expense') NOT NULL,
    amount DECIMAL(12, 2) NOT NULL,
    txn_date DATE NOT NULL,
    payment_method VARCHAR(50) NOT NULL DEFAULT 'UPI',
    notes VARCHAR(500) NOT NULL DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_transactions_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_transactions_category FOREIGN KEY (category_id)
        REFERENCES categories(id) ON DELETE RESTRICT,
    INDEX idx_txn_user_date (user_id, txn_date),
    INDEX idx_txn_user_category (user_id, category_id),
    INDEX idx_txn_amount (amount)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Budgets table: monthly spending limits per user and category
-- Relationship: One user can create multiple budgets across categories and months.
CREATE TABLE IF NOT EXISTS budgets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    category_id INT NOT NULL,
    month CHAR(7) NOT NULL,
    monthly_limit DECIMAL(12, 2) NOT NULL,
    alert_threshold DECIMAL(5, 2) NOT NULL DEFAULT 80.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_budgets_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_budgets_category FOREIGN KEY (category_id)
        REFERENCES categories(id) ON DELETE CASCADE,
    UNIQUE KEY uq_user_category_month (user_id, category_id, month),
    INDEX idx_budget_user_month (user_id, month)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Notifications table: queued & processed budget alerts
CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    budget_id INT NULL,
    message VARCHAR(320) NOT NULL,
    level ENUM('info', 'warning', 'critical') NOT NULL DEFAULT 'warning',
    status ENUM('pending', 'processed') NOT NULL DEFAULT 'processed',
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notifications_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_notifications_budget FOREIGN KEY (budget_id)
        REFERENCES budgets(id) ON DELETE SET NULL,
    INDEX idx_notifications_user_read (user_id, is_read, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Seed default Indian personal finance categories
INSERT IGNORE INTO categories (name, type, color, icon, is_default) VALUES
    ('Food', 'expense', '#F97316', 'utensils', TRUE),
    ('Travel', 'expense', '#0EA5E9', 'car', TRUE),
    ('Education', 'expense', '#8B5CF6', 'book', TRUE),
    ('Shopping', 'expense', '#EC4899', 'shopping-bag', TRUE),
    ('Utilities & Bills', 'expense', '#EAB308', 'zap', TRUE),
    ('Housing & Rent', 'expense', '#6366F1', 'home', TRUE),
    ('Entertainment', 'expense', '#14B8A6', 'film', TRUE),
    ('Health & Wellness', 'expense', '#EF4444', 'heart', TRUE),
    ('Salary', 'income', '#10B981', 'briefcase', TRUE),
    ('Freelance & Stipend', 'income', '#059669', 'laptop', TRUE),
    ('Investments & Returns', 'income', '#22C55E', 'trending-up', TRUE),
    ('Other', 'both', '#64748B', 'layers', TRUE);
