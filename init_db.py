import pymysql

db_config = {
    "host": "127.0.0.1",
    "user": "root",
    "password": "hck123456",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}

DATABASE = "my_work_db"
DEFAULT_PASSWORD = "123456"  # 测试阶段统一默认密码

TEST_USERS = [
    ("admin", "管理员", "admin"),
    ("jingli", "王经理", "manager"),
    ("caiwu", "赵财务", "finance"),
    ("zhangsan", "张三", "employee"),
    ("lisi", "李四", "employee"),
]


def init_database():
    try:
        connection = pymysql.connect(**db_config)
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS {DATABASE} "
                "DEFAULT CHARACTER SET utf8mb4"
            )
        connection.close()

        connection = pymysql.connect(**db_config, database=DATABASE)
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    password VARCHAR(100) NOT NULL,
                    real_name VARCHAR(50),
                    role ENUM('admin','manager','finance','employee') DEFAULT 'employee'
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS approval_tasks (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    applicant VARCHAR(50) NOT NULL,
                    title VARCHAR(100) NOT NULL,
                    content TEXT,
                    status INT DEFAULT 0,
                    approver VARCHAR(50),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS approval_logs (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    task_id INT NOT NULL,
                    operator_name VARCHAR(50),
                    old_status INT,
                    new_status INT,
                    remark TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            # 测试用户：不存在则插入，已存在则重置密码为 123456
            for username, real_name, role in TEST_USERS:
                cursor.execute(
                    "SELECT id FROM users WHERE username = %s", (username,)
                )
                if cursor.fetchone():
                    cursor.execute(
                        "UPDATE users SET password = %s, real_name = %s, role = %s "
                        "WHERE username = %s",
                        (DEFAULT_PASSWORD, real_name, role, username),
                    )
                else:
                    cursor.execute(
                        "INSERT INTO users (username, password, real_name, role) "
                        "VALUES (%s, %s, %s, %s)",
                        (username, DEFAULT_PASSWORD, real_name, role),
                    )

            # 其他已有用户也统一重置为测试密码
            cursor.execute(
                "UPDATE users SET password = %s WHERE password != %s",
                (DEFAULT_PASSWORD, DEFAULT_PASSWORD),
            )

            cursor.execute("SELECT COUNT(*) AS cnt FROM approval_tasks")
            if cursor.fetchone()["cnt"] == 0:
                cursor.execute("""
                    INSERT INTO approval_tasks (applicant, title, content, status)
                    VALUES
                    ('张三', '请假申请', '因家里有事请假一天', 0),
                    ('李四', '报销申请', '出差交通费 320 元', 0)
                """)

        connection.commit()
        print("✅ 数据库初始化完成！测试密码统一为: 123456")
        print("   admin / jingli / caiwu / zhangsan / lisi  密码均为 123456")

    except Exception as exc:
        print(f"❌ 发生错误: {exc}")
        raise
    finally:
        if "connection" in locals():
            connection.close()


if __name__ == "__main__":
    init_database()
