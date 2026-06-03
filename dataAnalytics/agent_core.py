import sqlite3
import os
from openai import OpenAI

# 请替换为你正在使用的大模型 API 配置
# 这里以通用的 OpenAI 接口格式为例
client = OpenAI(
    api_key=os.environ.get("OPENAI_API_KEY", "你的_API_KEY"),
    base_url="你的_BASE_URL" # 如果用的是第三方代理或开源模型，请修改这里
)
MODEL_NAME = "gpt-4o" # 替换为你的模型名称

DB_PATH = "ecommerce.db"

def get_db_schema(db_path):
    """自动提取数据库中所有表的名称、字段名和字段类型"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    schema_info = []
    # 获取所有表名
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    
    for table in tables:
        table_name = table[0]
        if table_name == 'sqlite_sequence': # 忽略内部表
            continue
            
        # 获取表结构
        cursor.execute(f"PRAGMA table_info({table_name});")
        columns = cursor.fetchall()
        
        col_details = [f"{col[1]}({col[2]})" for col in columns]
        schema_info.append(f"表 {table_name} 包含字段: {', '.join(col_details)}")
        
    conn.close()
    return "\n".join(schema_info)

def call_llm(prompt):
    """封装大模型调用"""
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "你是一个高级数据库分析师。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.1 # 保持极低的温度，确保输出的确定性
    )
    return response.choices[0].message.content.strip()

def execute_and_heal(user_query, schema_str, max_retries=3):
    """死磕核心：带有自愈机制的 NL2SQL 引擎"""
    
    print("\n" + "="*50)
    print(f"👩‍💼 User: {user_query}")
    print("="*50)
    
    # 确定性要求的 Prompt 设计
    system_prompt = f"""
    你的任务是将用户的自然语言问题转化为精准的 SQLite SQL 查询语句。
    
    以下是数据库的完整 Schema 信息：
    {schema_str}
    
    用户问题：{user_query}
    
    【严厉要求】：
    1. 你必须只输出可以直接执行的 SQL 代码。
    2. 绝不允许使用 Markdown 语法（如 ```sql ）。
    3. 绝不允许输出任何解释性文字或前言后语。
    """
    
    print("[Step 1] 读取数据库 Schema... 成功。")
    print("[Step 2] 思考并生成初始 SQL...")
    current_sql = call_llm(system_prompt)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    attempt = 0
    final_result = None
    
    # 自愈循环开始
    while attempt <= max_retries:
        print(f"  -> 当前生成的 SQL: {current_sql}")
        print(f"[Step 3] 尝试在 SQLite 中执行 SQL (第 {attempt + 1} 次尝试)...")
        
        try:
            # 安全执行与异常捕获
            cursor.execute(current_sql)
            columns = [description[0] for description in cursor.description]
            rows = cursor.fetchall()
            
            # 将结果组装为 JSON 友好的字典列表
            final_result = [dict(zip(columns, row)) for row in rows]
            print("  ✅ 执行成功！")
            break # 拿到正确数据，跳出循环
            
        except Exception as e:
            error_msg = str(e)
            print(f"  ❌ 执行失败！报错信息: {error_msg}")
            
            if attempt < max_retries:
                print(f"[Step 4] 触发自愈机制... 将错误反哺给大模型重新生成。")
                # 构建重试 Prompt
                retry_prompt = f"""
                你之前生成的 SQL 语句存在错误，导致在 SQLite 中执行失败。
                
                原问题：{user_query}
                你生成的错误 SQL：{current_sql}
                数据库报错信息：{error_msg}
                
                请仔细检查上面的 Schema 信息，纠正 SQL 中的错误（如字段名写错、拼写错误等）。
                依然严格遵守【只输出 SQL 文本，不要任何 Markdown 和解释】的规定。
                """
                current_sql = call_llm(retry_prompt)
            else:
                print("[Step 4] 达到最大重试次数，任务失败。")
                final_result = f"Error: 无法生成正确的 SQL。最后的错误为 {error_msg}"
                
        attempt += 1

    conn.close()
    return final_result

if __name__ == "__main__":
    # 1. 提取 Schema
    schema = get_db_schema(DB_PATH)
    
    # 2. 模拟用户提问
    test_queries = [
        "帮我查一下销量最高的前三款商品名称和总销售数量。",
        "把上个月买过东西的用户名字都列出来",
        "给我算一下所有外设类别商品的总价值（这里故意不告诉它具体字段，看它能否猜到 price * quantity）"
    ]
    
    for query in test_queries:
        result = execute_and_heal(query, schema)
        print("\n📊 最终输出数据:")
        print(result)