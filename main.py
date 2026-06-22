from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import pymysql

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

db_config = {
    "host": "127.0.0.1",
    "user": "root",
    "password": "hck123456",
    "database": "my_work_db",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor
}

@app.get("/approvals")
def get_all_approvals(username: str = None):
    connection = pymysql.connect(**db_config)
    try:
        with connection.cursor() as cursor:
            # 🚩 核心逻辑：判断是谁在请求数据
            if username == "admin":
                # 管理员看到所有人的
                cursor.execute("SELECT * FROM approval_tasks ORDER BY created_at DESC")
            else:
                # 普通员工只能看到自己的
                sql = "SELECT * FROM approval_tasks WHERE applicant = %s ORDER BY created_at DESC"
                cursor.execute(sql, (username,))
            
            return cursor.fetchall()
    finally:
        connection.close()
# 5. 接口：审批动作 (通过/驳回) - 防甩锅加强版
@app.post("/approve/{task_id}")
def approve_task(task_id: int, status: int, approver: str, remark: str = "无"):
    connection = pymysql.connect(**db_config)
    try:
        with connection.cursor() as cursor:
            # 1. 🚩 [安全校验]：验证审批人身份
            check_user_sql = "SELECT * FROM users WHERE real_name = %s"
            cursor.execute(check_user_sql, (approver,))
            if not cursor.fetchone():
                # 如果找不到该用户，直接抛出异常，不再执行后续
                raise HTTPException(status_code=403, detail="非法审批人身份！操作已被拦截记录。")

            # 2. 开启事务（防甩锅核心：保证数据一致性）
            connection.begin()

            # 3. 更新主表状态
            sql_update = "UPDATE approval_tasks SET status = %s, approver = %s WHERE id = %s"
            cursor.execute(sql_update, (status, approver, task_id))
            
            # 4. 记录存证日志
            action_name = "通过" if status == 1 else "驳回"
            sql_log = """
                INSERT INTO approval_logs (task_id, operator_name, old_status, new_status, remark) 
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(sql_log, (task_id, approver, 0, status, f"[{action_name}] {remark}"))
            
            # 5. 提交所有更改
            connection.commit()
            return {"status": "success", "message": f"已成功{action_name}并存档"}

    except HTTPException as he:
        # 如果是身份校验失败，直接往外抛出
        raise he
    except Exception as e:
        # 如果是数据库或其他运行错误，回滚数据
        connection.rollback()
        return {"status": "error", "message": f"操作失败: {str(e)}"}
    finally:
        # 🚩 无论成功还是失败，必须关闭连接，释放资源
        connection.close()
@app.post("/login")
def login(data: dict):
    username = data.get("username")
    password = data.get("password")
    
    connection = pymysql.connect(**db_config)
    try:
        with connection.cursor() as cursor:
            sql = "SELECT * FROM users WHERE username = %s AND password = %s"
            cursor.execute(sql, (username, password))
            user = cursor.fetchone()
            
            if user:
                # 登录成功，返回用户信息
                return {"status": "success", "user": user}
            else:
                # 登录失败
                raise HTTPException(status_code=401, detail="账号或密码错误")
    finally:
        connection.close()
# 6. 接口：发起新申请
@app.post("/create_approval")
def create_approval(data: dict):
    # data 预计包含: applicant, title, content
    connection = pymysql.connect(**db_config)
    try:
        with connection.cursor() as cursor:
            sql = """
                INSERT INTO approval_tasks (applicant, title, content, status) 
                VALUES (%s, %s, %s, 0)
            """
            cursor.execute(sql, (data['applicant'], data['title'], data['content']))
            connection.commit()
            return {"status": "success", "message": "申请已提交，等待审批中"}
    except Exception as e:
        connection.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        connection.close()


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def root():
    return FileResponse(STATIC_DIR / "login.html")


@app.get("/login.html")
def login_page():
    return FileResponse(STATIC_DIR / "login.html")


@app.get("/index.html")
def index_page():
    return FileResponse(STATIC_DIR / "index.html")