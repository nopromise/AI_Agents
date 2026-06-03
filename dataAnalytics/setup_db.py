import sqlite3
import random
from datetime import datetime, timedelta

def setup_database():
    db_name = "ecommerce.db"
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()

    # 1. 创建表结构
    cursor.executescript('''
        DROP TABLE IF EXISTS users;
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            register_date DATE
        );

        DROP TABLE IF EXISTS products;
        CREATE TABLE products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL,
            category TEXT
        );

        DROP TABLE IF EXISTS orders;
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product_id INTEGER,
            quantity INTEGER,
            order_date DATE,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        );
    ''')

    # 2. 注入测试数据
    users_data = [("张三", "2023-01-15"), ("李四", "2023-05-20"), ("王五", "2023-11-02"), ("赵六", "2024-02-10")]
    cursor.executemany("INSERT INTO users (name, register_date) VALUES (?, ?)", users_data)

    products_data = [
        ("机械键盘", 450.0, "外设"), ("降噪耳机", 1200.0, "音频"),
        ("电竞鼠标", 299.0, "外设"), ("高清显示器", 2500.0, "外设"),
        ("游戏主机", 3500.0, "数码")
    ]
    cursor.executemany("INSERT INTO products (name, price, category) VALUES (?, ?, ?)", products_data)

    # 随机生成 50 条订单数据
    for _ in range(50):
        user_id = random.randint(1, 4)
        product_id = random.randint(1, 5)
        quantity = random.randint(1, 3)
        days_ago = random.randint(1, 100)
        order_date = (datetime.now() - timedelta(days=days_ago)).strftime('%Y-%m-%d')
        cursor.execute("INSERT INTO orders (user_id, product_id, quantity, order_date) VALUES (?, ?, ?, ?)", 
                       (user_id, product_id, quantity, order_date))

    conn.commit()
    conn.close()
    print(f"✅ 测试数据库 {db_name} 初始化成功！包含 users, products, orders 三张表及测试数据。")

if __name__ == "__main__":
    setup_database()