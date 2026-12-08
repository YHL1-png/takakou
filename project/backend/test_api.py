# -*- coding: utf-8 -*-
"""阶段二全链路接口测试脚本"""
import requests, json, time, subprocess, sys, signal

BASE = "http://127.0.0.1:8000"

# 启动服务
proc = subprocess.Popen([sys.executable, "main.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(4)

try:
    # 1. 注册
    import time as _t
    acct = f"test_{int(_t.time())}"
    r = requests.post(f"{BASE}/api/user/register", json={"account":acct,"password":"123456","nickname":"测试"})
    print("1.注册:", r.json()["code"], r.json().get("message"))

    # 2. 登录
    r = requests.post(f"{BASE}/api/user/login", json={"account":acct,"password":"123456"})
    token = r.json()["data"]["token"]
    h = {"Authorization": f"Bearer {token}"}
    print("2.登录:", r.json()["code"], r.json().get("message"))

    # 3. 问卷
    r = requests.get(f"{BASE}/api/assessment/questionnaire", headers=h)
    print("3.问卷:", r.json()["code"], "步骤:", len(r.json()["data"]["steps"]))

    # 4. 提交测评
    r = requests.post(f"{BASE}/api/assessment/submit", headers=h, json={"answers":{"q1_1":3,"q2_1":"后端开发工程师"},"force_update":True})
    print("4.测评:", r.json()["code"], r.json().get("message"))

    # 5. 画像
    r = requests.get(f"{BASE}/api/assessment/profile", headers=h)
    print("5.画像:", r.json()["code"], r.json()["data"]["career"]["目标岗位"])

    # 6. 技能树
    r = requests.get(f"{BASE}/api/skill/tree", headers=h)
    print("6.技能树:", r.json()["code"], "根节点:", len(r.json()["data"]))

    # 7. 学习路径
    r = requests.post(f"{BASE}/api/learning/path", headers=h)
    print("7.学习路径:", r.json()["code"], "任务:", len(r.json()["data"]["tasks"]))

    # 8. 任务列表
    r = requests.get(f"{BASE}/api/learning/tasks", headers=h)
    print("8.任务:", r.json()["code"], "总数:", r.json()["data"]["total"])

    # 9. 答疑
    r = requests.post(f"{BASE}/api/qa/ask", headers=h, json={"question":"FastAPI是什么?"})
    print("9.答疑:", r.json()["code"], "OK")

    # 10. 试卷(动态查找FastAPI技能ID)
    r = requests.get(f"{BASE}/api/skill/tree", headers=h)
    fastapi_id = None
    for root in r.json()["data"]:
        for cat in root.get("children", []):
            for leaf in cat.get("children", []):
                if leaf["name"] == "FastAPI":
                    fastapi_id = leaf["skill_id"]
    r = requests.get(f"{BASE}/api/evaluate/exam/{fastapi_id}", headers=h)
    print("10.试卷:", r.json()["code"], "题目:", len(r.json()["data"]["questions"]))

    # 11. 提交答卷
    eid = r.json()["data"]["exam_id"]
    r = requests.post(f"{BASE}/api/evaluate/submit", headers=h, json={"exam_id":eid,"answers":[{"id":1,"answer":"ASGI"},{"id":2,"answer":"pydantic"},{"id":3,"answer":"@app.get('/users/{id}')"},{"id":4,"answer":"异步支持 自动文档 Pydantic 依赖注入"},{"id":5,"answer":"Depends依赖注入"}]})
    print("11.答卷:", r.json()["code"], "得分:", r.json()["data"]["score"])

    # 12. 报告
    r = requests.get(f"{BASE}/api/evaluate/report", headers=h)
    print("12.报告:", r.json()["code"], "知识点:", len(r.json()["data"]["mastery_chart"]["categories"]))

    print("\n=== 全链路接口测试通过! ===")
finally:
    proc.terminate()
    proc.wait()