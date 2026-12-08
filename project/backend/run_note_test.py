# -*- coding: utf-8 -*-
"""启动后端服务并运行笔记接口集成测试"""
import subprocess
import time
import sys
import os

# 启动后端服务
print("正在启动后端服务...")
server = subprocess.Popen(
    [sys.executable, 'main.py'],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
    cwd=os.path.dirname(os.path.abspath(__file__))
)

# 等待服务启动
time.sleep(5)

# 检查服务是否在线
import requests
try:
    r = requests.get('http://127.0.0.1:8000/api/health', timeout=5)
    print(f"健康检查: {r.json()}")
except Exception as e:
    print(f"服务未启动: {e}")
    server.terminate()
    sys.exit(1)

# 运行测试
print("\n开始运行笔记接口集成测试...\n")
BASE = 'http://127.0.0.1:8000'
results = []

# 1. 注册/登录测试用户
r = requests.post(f'{BASE}/api/user/register', json={'account': 'notetest', 'password': 'test123456', 'nickname': '笔记测试用户'})
d = r.json()
if d['code'] == 200:
    results.append('注册: OK')
elif d['code'] == 409:
    results.append('注册(已有用户): OK')
else:
    results.append(f'注册失败: {d}')

# 登录获取token
r = requests.post(f'{BASE}/api/user/login', json={'account': 'notetest', 'password': 'test123456'})
d = r.json()
if d['code'] == 200:
    token = d['data']['token']
    results.append('登录: OK')
else:
    results.append(f'登录失败: {d}')
    token = None

headers = {'Authorization': f'Bearer {token}'} if token else {}

if token:
    note_text = '今天学习了FastAPI框架的基础知识，包括路由定义、依赖注入、请求参数校验等。FastAPI是一个现代的Python Web框架，基于Pydantic进行数据校验，性能优异。同时还学习了异步编程async/await的用法。'

    # 2. AI总结笔记
    r = requests.post(f'{BASE}/api/note/summarize', headers=headers, json={'raw_text': note_text})
    d = r.json()
    if d['code'] == 200 and 'summary' in d['data'] and 'key_points' in d['data']:
        results.append(f'AI总结: OK (摘要{len(d["data"]["summary"])}字, {len(d["data"]["key_points"])}个知识点)')
        summary = d['data']['summary']
        key_points = d['data']['key_points']
    else:
        results.append(f'AI总结失败: {d}')
        summary = '测试摘要'
        key_points = ['测试知识点']

    # 3. 保存笔记
    r = requests.post(f'{BASE}/api/note/save', headers=headers, json={'raw_text': note_text, 'summary': summary, 'key_points': key_points})
    d = r.json()
    if d['code'] == 200 and 'id' in d['data']:
        note_id = d['data']['id']
        results.append(f'保存笔记: OK (ID={note_id})')
    else:
        results.append(f'保存笔记失败: {d}')
        note_id = None

    # 4. 查询笔记列表
    r = requests.get(f'{BASE}/api/note/list', headers=headers)
    d = r.json()
    if d['code'] == 200 and 'list' in d['data']:
        results.append(f'笔记列表: OK (共{d["data"]["total"]}条)')
    else:
        results.append(f'笔记列表失败: {d}')

    # 5. 查询笔记详情
    if note_id:
        r = requests.get(f'{BASE}/api/note/detail/{note_id}', headers=headers)
        d = r.json()
        if d['code'] == 200 and 'raw_text' in d['data']:
            results.append('笔记详情: OK')
        else:
            results.append(f'笔记详情失败: {d}')

        # 6. 删除笔记
        r = requests.delete(f'{BASE}/api/note/{note_id}', headers=headers)
        d = r.json()
        if d['code'] == 200:
            results.append('删除笔记: OK')
        else:
            results.append(f'删除笔记失败: {d}')

        # 7. 验证已删除
        r = requests.get(f'{BASE}/api/note/detail/{note_id}', headers=headers)
        d = r.json()
        if d['code'] == 404:
            results.append('删除验证: OK (已不存在)')
        else:
            results.append(f'删除验证失败: {d}')

# 输出结果
print('=' * 55)
print('  学习笔记AI总结功能 - 集成测试结果')
print('=' * 55)
for i, r in enumerate(results, 1):
    print(f'  {i}. {r}')
print('=' * 55)
all_ok = all('OK' in r for r in results)
passed = sum('OK' in r for r in results)
print(f'  结果: {"全部通过 ✅" if all_ok else "存在失败 ❌"} ({passed}/{len(results)})')
print('=' * 55)

# 关闭服务
server.terminate()
server.wait()
print("\n后端服务已关闭")