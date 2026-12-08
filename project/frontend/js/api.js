/**
 * ==================================================================
 *  Takakou API 请求封装
 * ==================================================================
 *  统一请求函数：自动注入JWT Token、序列化JSON、错误拦截。
 *  封装全部21个后端接口的具名调用函数。
 * ==================================================================
 */

// 后端API基础地址
const BASE_URL = '';

// ------------------------------------------------------------------
// 统一请求函数
// ------------------------------------------------------------------
async function request(method, url, data = null) {
    const token = localStorage.getItem('token');
    const headers = { 'Content-Type': 'application/json' };
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const options = { method, headers };
    if (data && (method === 'POST' || method === 'PUT' || method === 'PATCH')) {
        options.body = JSON.stringify(data);
    }

    try {
        const resp = await fetch(BASE_URL + url, options);
        const result = await resp.json();

        // 统一错误处理
        if (result.code === 401) {
            localStorage.removeItem('token');
            localStorage.removeItem('nickname');
            showToast('登录已过期，请重新登录', 'error');
            setTimeout(() => window.location.href = '/login.html', 1500);
            return null;
        }
        if (result.code !== 200) {
            showToast(result.message || '操作失败', 'error');
            return null;
        }
        return result.data;
    } catch (e) {
        if (e instanceof TypeError) {
            showToast('网络连接失败，请检查后端服务是否启动', 'error');
        } else {
            showToast('服务异常，请稍后重试', 'error');
        }
        return null;
    }
}

// ------------------------------------------------------------------
// 提示气泡函数
// ------------------------------------------------------------------
function showToast(message, type = 'info') {
    let toast = document.querySelector('.toast');
    if (!toast) {
        toast = document.createElement('div');
        toast.className = 'toast';
        document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.className = `toast toast-${type} show`;
    setTimeout(() => toast.classList.remove('show'), 3000);
}

// ==================================================================
// 用户管理接口（5个）
// ==================================================================
const api = {
    // 注册
    register: (data) => request('POST', '/api/user/register', data),
    // 登录
    login: (data) => request('POST', '/api/user/login', data),
    // 获取个人档案
    getProfile: () => request('GET', '/api/user/profile'),
    // 更新昵称
    updateNickname: (nickname) => request('PUT', '/api/user/nickname', { nickname }),
    // 查询历史学习记录
    getHistory: () => request('GET', '/api/user/history'),

    // ==================================================================
    // 职业测评接口（4个）
    // ==================================================================
    // 获取测评问卷
    getQuestionnaire: () => request('GET', '/api/assessment/questionnaire'),
    // 分步暂存答案
    saveDraft: (step, answers) => request('POST', '/api/assessment/draft', { step, answers }),
    // 提交测评答案
    submitAssessment: (answers, force_update = false) => request('POST', '/api/assessment/submit', { answers, force_update }),
    // 查询用户画像
    getAssessmentProfile: () => request('GET', '/api/assessment/profile'),

    // ==================================================================
    // 技能图谱接口（3个）
    // ==================================================================
    // 获取技能树
    getSkillTree: () => request('GET', '/api/skill/tree'),
    // 更新技能掌握状态
    updateSkillStatus: (skill_id, status, progress = 0) => request('PUT', '/api/skill/status', { skill_id, status, progress }),
    // 查询技能详情
    getSkillDetail: (skill_id) => request('GET', `/api/skill/detail/${skill_id}`),

    // ==================================================================
    // 个性化导学接口（4个）
    // ==================================================================
    // 生成学习路径
    generatePath: () => request('POST', '/api/learning/path'),
    // 获取学习任务
    getTasks: () => request('GET', '/api/learning/tasks'),
    // 更新学习进度
    updateProgress: (task_id, status, progress = 0) => request('PUT', '/api/learning/progress', { task_id, status, progress }),
    // 断点续学
    resumeLearning: () => request('GET', '/api/learning/resume'),

    // ==================================================================
    // 智能答疑接口（2个）
    // ==================================================================
    // 提问
    ask: (question) => request('POST', '/api/qa/ask', { question }),
    // 查询对话历史
    getQaHistory: () => request('GET', '/api/qa/history'),

    // ==================================================================
    // 学习评估接口（3个）
    // ==================================================================
    // 获取阶段测评试卷
    getExam: (skill_id) => request('GET', `/api/evaluate/exam/${skill_id}`),
    // 提交测评答卷
    submitExam: (exam_id, answers) => request('POST', '/api/evaluate/submit', { exam_id, answers }),
    // 查询学习报告
    getReport: () => request('GET', '/api/evaluate/report'),

    // ==================================================================
    // 学习笔记AI总结接口（5个）
    // ==================================================================
    // AI总结笔记（不保存）
    summarizeNote: (raw_text) => request('POST', '/api/note/summarize', { raw_text }),
    // 保存笔记及AI总结
    saveNote: (raw_text, summary, key_points) => request('POST', '/api/note/save', { raw_text, summary, key_points }),
    // 查询笔记列表（分页）
    getNoteList: (page = 1, size = 10) => request('GET', `/api/note/list?page=${page}&size=${size}`),
    // 查询笔记详情
    getNoteDetail: (note_id) => request('GET', `/api/note/detail/${note_id}`),
    // 删除笔记
    deleteNote: (note_id) => request('DELETE', `/api/note/${note_id}`),
};