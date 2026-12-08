/**
 * ==================================================================
 *  Takakou 页面交互逻辑
 * ==================================================================
 *  登录态检查、导航栏渲染、各页面初始化函数。
 * ==================================================================
 */

// ------------------------------------------------------------------
// 登录态检查
// ------------------------------------------------------------------
function checkLogin() {
    /**
     * 检查 localStorage 中的 token。
     * 无token且当前页面需登录则跳转 login.html。
     * 返回是否已登录。
     */
    const token = localStorage.getItem('token');
    if (!token) {
        // 排除首页和登录页
        const page = window.location.pathname.split('/').pop();
        if (page !== 'index.html' && page !== 'login.html' && page !== '') {
            window.location.href = '/login.html';
            return false;
        }
    }
    return !!token;
}

// ------------------------------------------------------------------
// 导航栏渲染
// ------------------------------------------------------------------
function renderNavbar(activePage = '') {
    /**
     * 渲染顶部导航栏。
     * @param activePage: 当前页面标识，用于高亮对应导航项。
     */
    const nickname = localStorage.getItem('nickname') || '用户';
    const isLoggedIn = !!localStorage.getItem('token');
    const links = [
        { id: 'index', href: '/index.html', text: '首页' },
        { id: 'assessment', href: '/assessment.html', text: '职业测评' },
        { id: 'skill_graph', href: '/skill_graph.html', text: '技能图谱' },
        { id: 'learning', href: '/learning.html', text: '个性化导学' },
        { id: 'qa', href: '/qa.html', text: '智能答疑' },
        { id: 'note', href: '/note.html', text: '学习笔记' },
        { id: 'report', href: '/report.html', text: '学习报告' },
    ];
    const linksHtml = links.map(l =>
        `<a href="${l.href}" class="${activePage === l.id ? 'active' : ''}">${l.text}</a>`
    ).join('');

    const userHtml = isLoggedIn
        ? `<span class="nickname">${nickname}</span><button class="btn btn-outline" style="padding:6px 16px;font-size:13px" onclick="logout()">退出</button>`
        : `<a href="/login.html" class="btn btn-primary" style="padding:6px 16px;font-size:13px">登录/注册</a>`;

    const navbar = document.createElement('nav');
    navbar.className = 'navbar';
    navbar.innerHTML = `
        <div class="navbar-logo">🌸 Takakou <span>AI学习平台</span></div>
        <div class="navbar-links">${linksHtml}</div>
        <div class="navbar-user">${userHtml}</div>
    `;
    document.body.insertBefore(navbar, document.body.firstChild);
}

// ------------------------------------------------------------------
// 退出登录
// ------------------------------------------------------------------
function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('nickname');
    window.location.href = '/login.html';
}

// ------------------------------------------------------------------
// DOM 辅助函数
// ------------------------------------------------------------------
function $(selector) { return document.querySelector(selector); }
function $$(selector) { return document.querySelectorAll(selector); }
function createElement(tag, className = '', content = '') {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (content) el.innerHTML = content;
    return el;
}

// ------------------------------------------------------------------
// 首页初始化
// ------------------------------------------------------------------
async function initIndex() {
    renderNavbar('index');
    const isLoggedIn = checkLogin();
    if (isLoggedIn) {
        const profile = await api.getProfile();
        if (profile) {
            $('#user-info').innerHTML = `欢迎回来，<b>${profile.nickname}</b>！`;
        }
    }
}

// ------------------------------------------------------------------
// 登录页初始化
// ------------------------------------------------------------------
function initLogin() {
    renderNavbar('');
    let isLogin = true;

    // Tab 切换
    $$('.tab').forEach(tab => {
        tab.addEventListener('click', () => {
            isLogin = tab.dataset.mode === 'login';
            $$('.tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            $('#nickname-group').style.display = isLogin ? 'none' : 'block';
            $('#submit-btn').textContent = isLogin ? '登录' : '注册';
        });
    });

    // 表单提交
    $('#login-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const account = $('#account').value.trim();
        const password = $('#password').value.trim();
        if (!account || !password) { showToast('请填写账号和密码', 'warning'); return; }

        if (isLogin) {
            const data = await api.login({ account, password });
            if (data) {
                localStorage.setItem('token', data.token);
                localStorage.setItem('nickname', data.user.nickname);
                showToast('登录成功', 'success');
                setTimeout(() => window.location.href = '/index.html', 1000);
            }
        } else {
            const nickname = $('#nickname').value.trim();
            if (!nickname) { showToast('请填写昵称', 'warning'); return; }
            const data = await api.register({ account, password, nickname });
            if (data) {
                showToast('注册成功，请登录', 'success');
                $$('.tab')[0].click();
            }
        }
    });
}

// ------------------------------------------------------------------
// 职业测评页初始化
// ------------------------------------------------------------------
async function initAssessment() {
    renderNavbar('assessment');
    if (!checkLogin()) return;

    const questionnaire = await api.getQuestionnaire();
    if (!questionnaire) return;

    let currentStep = 0;
    const answers = {};
    const steps = questionnaire.steps;

    renderStep();

    function renderStep() {
        const step = steps[currentStep];
        const dots = steps.map((_, i) =>
            `<div class="step-dot ${i === currentStep ? 'active' : i < currentStep ? 'done' : ''}">${i + 1}</div>`
        ).join('');

        const questionsHtml = step.questions.map(q => {
            if (q.type === 'scale') {
                const opts = [];
                for (let i = q.min; i <= q.max; i++) {
                    opts.push(`<div class="scale-option" data-qid="${q.id}" data-val="${i}">${i}</div>`);
                }
                return `<div class="form-group"><div class="form-label">${q.question}</div><div class="scale-options">${opts.join('')}</div></div>`;
            } else {
                const opts = q.options.map(o =>
                    `<div class="choice-option" data-qid="${q.id}" data-val="${o}">${o}</div>`
                ).join('');
                return `<div class="form-group"><div class="form-label">${q.question}</div><div class="choice-options">${opts}</div></div>`;
            }
        }).join('');

        $('#content').innerHTML = `
            <div class="steps-indicator">${dots}</div>
            <div class="card">
                <div class="card-title">${step.title}</div>
                <p style="color:var(--color-text-secondary);margin-bottom:24px">${step.description}</p>
                ${questionsHtml}
                <div style="display:flex;justify-content:space-between;margin-top:24px">
                    <button class="btn btn-outline" id="prev-btn" ${currentStep === 0 ? 'disabled' : ''}>上一步</button>
                    <button class="btn btn-primary" id="next-btn">${currentStep === steps.length - 1 ? '提交测评' : '下一步'}</button>
                </div>
            </div>
        `;

        // 绑定选项点击
        $$('.scale-option, .choice-option').forEach(opt => {
            opt.addEventListener('click', () => {
                const qid = opt.dataset.qid;
                $$(`[data-qid="${qid}"]`).forEach(o => o.classList.remove('selected'));
                opt.classList.add('selected');
                answers[qid] = isNaN(opt.dataset.val) ? opt.dataset.val : parseInt(opt.dataset.val);
            });
            // 恢复已选状态
            if (answers[opt.dataset.qid] != null) {
                const val = answers[opt.dataset.qid];
                if (String(val) === opt.dataset.val) opt.classList.add('selected');
            }
        });

        $('#prev-btn').addEventListener('click', () => { if (currentStep > 0) { currentStep--; renderStep(); } });
        $('#next-btn').addEventListener('click', async () => {
            // 暂存当前步骤
            await api.saveDraft(currentStep + 1, answers);
            if (currentStep < steps.length - 1) {
                currentStep++;
                renderStep();
            } else {
                // 提交测评
                const profile = await api.submitAssessment(answers, true);
                if (profile) {
                    renderProfilePreview(profile);
                }
            }
        });
    }

    function renderProfilePreview(profile) {
        const tags = profile.personality.标签.map(t => `<span class="tag tag-pink">${t}</span>`).join('');
        $('#content').innerHTML = `
            <h2 class="page-title">🎉 用户画像生成成功</h2>
            <p class="page-desc">以下是根据您的测评答案生成的三维用户画像</p>
            <div class="grid-2">
                <div class="card">
                    <div class="card-title">📊 能力雷达图</div>
                    <div id="radar-chart" class="chart-container"></div>
                </div>
                <div class="card">
                    <div class="card-title">🎯 职业匹配</div>
                    <p>目标岗位：<b>${profile.career.目标岗位}</b></p>
                    <p>匹配度：<b style="color:var(--color-primary)">${profile.career.匹配度}%</b></p>
                    <p>方向偏好：${profile.career.方向偏好}</p>
                    <div style="margin-top:16px"><div class="card-title">👤 性格标签</div><div>${tags}</div></div>
                    <p style="margin-top:12px">学习风格：${profile.personality.学习风格}</p>
                    <p>驱动力：${'⭐'.repeat(profile.personality.驱动力)}</p>
                </div>
            </div>
            <div class="card" style="margin-top:24px">
                <div class="card-title">⚠️ 技能短板</div>
                <p>以下技能需要重点学习：${profile.skill_gaps.map(g => `<span class="tag tag-blue">${g}</span>`).join('')}</p>
            </div>
            <div style="text-align:center;margin-top:24px">
                <a href="/skill_graph.html" class="btn btn-primary">查看技能图谱</a>
                <a href="/learning.html" class="btn btn-secondary" style="margin-left:12px">生成学习路径</a>
            </div>
        `;
        renderRadar(profile.ability, 'radar-chart');
    }
}

// ------------------------------------------------------------------
// 技能图谱页初始化
// ------------------------------------------------------------------
async function initSkillGraph() {
    renderNavbar('skill_graph');
    if (!checkLogin()) return;

    const treeData = await api.getSkillTree();
    if (!treeData) return;

    const chart = renderSkillTree(treeData, 'skill-tree');
    chart.on('click', async (params) => {
        const data = params.data;
        if (data.level === 3) {
            const detail = await api.getSkillDetail(data.skill_id);
            if (detail) showSkillDetail(detail);
        }
    });
}

function showSkillDetail(detail) {
    const statusColors = { '已掌握': 'tag-green', '学习中': 'tag-blue', '未学习': 'tag-gray' };
    $('.overlay').classList.add('show');
    $('.skill-detail-panel').classList.add('show');
    $('.skill-detail-panel').innerHTML = `
        <h3 style="margin-bottom:16px">${detail.name}</h3>
        <p style="margin-bottom:12px;color:var(--color-text-secondary)">${detail.description || '暂无描述'}</p>
        <p>所属岗位：${detail.job || '-'}</p>
        <p>父级分类：${detail.parent_name || '-'}</p>
        <p>当前状态：<span class="tag ${statusColors[detail.status]}">${detail.status}</span></p>
        <div class="progress-bar" style="margin:12px 0"><div class="progress-bar-fill" style="width:${detail.progress}%"></div></div>
        <p style="font-size:13px;color:var(--color-text-secondary)">学习进度：${detail.progress}%</p>
        <div style="margin-top:20px">
            <button class="btn btn-outline" onclick="updateSkillStatus(${detail.id},'未学习')">未学习</button>
            <button class="btn btn-secondary" onclick="updateSkillStatus(${detail.id},'学习中',50)">学习中</button>
            <button class="btn btn-primary" onclick="updateSkillStatus(${detail.id},'已掌握',100)">已掌握</button>
        </div>
        <button class="btn btn-outline" style="margin-top:16px" onclick="closeSkillDetail()">关闭</button>
    `;
}

async function updateSkillStatus(skillId, status, progress = 0) {
    const result = await api.updateSkillStatus(skillId, status, progress);
    if (result !== null) {
        showToast('技能状态已更新', 'success');
        closeSkillDetail();
        location.reload();
    }
}

function closeSkillDetail() {
    $('.overlay').classList.remove('show');
    $('.skill-detail-panel').classList.remove('show');
}

// ------------------------------------------------------------------
// 学习任务页初始化
// ------------------------------------------------------------------
async function initLearning() {
    renderNavbar('learning');
    if (!checkLogin()) return;

    // 断点续学
    const resume = await api.resumeLearning();
    if (resume && resume.task) {
        $('#resume-info').innerHTML = `📌 ${resume.message}（剩余${resume.pending_count}个任务）`;
    }

    // 获取任务
    const data = await api.getTasks();
    if (!data) return;

    if (data.total === 0) {
        $('#task-list').innerHTML = `
            <div class="empty-state"><div class="icon">📚</div><p>暂无学习任务</p><button class="btn btn-primary" onclick="generatePath()">生成学习路径</button></div>
        `;
        return;
    }

    const pendingHtml = data.pending.map(t => `
        <div class="task-item">
            <div class="task-info">
                <div class="task-title">${t.content}</div>
                <div class="task-meta">进度：${t.progress}% ${t.resource_url ? `| <a href="${t.resource_url}" target="_blank" style="color:var(--color-secondary)">学习资源 ↗</a>` : ''}</div>
                <div class="progress-bar" style="margin-top:8px"><div class="progress-bar-fill" style="width:${t.progress}%"></div></div>
            </div>
            <button class="btn btn-primary" style="padding:6px 16px;font-size:13px" onclick="completeTask(${t.id})">完成</button>
        </div>
    `).join('');

    const completedHtml = data.completed.map(t => `
        <div class="task-item" style="opacity:0.6">
            <div class="task-info">
                <div class="task-title">✅ ${t.content}</div>
                <div class="task-meta">已完成</div>
            </div>
        </div>
    `).join('');

    $('#task-list').innerHTML = `
        <div class="card"><div class="card-title">📋 待办任务（${data.pending.length}）</div>${pendingHtml || '<p style="color:var(--color-text-secondary)">全部完成！🎉</p>'}</div>
        ${completedHtml ? `<div class="card" style="margin-top:24px"><div class="card-title">✅ 已完成任务（${data.completed.length}）</div>${completedHtml}</div>` : ''}
    `;
}

async function generatePath() {
    const data = await api.generatePath();
    if (data) {
        showToast('学习路径已生成', 'success');
        setTimeout(() => location.reload(), 1000);
    }
}

async function completeTask(taskId) {
    const result = await api.updateProgress(taskId, '已完成', 100);
    if (result !== null) {
        showToast('任务已完成！', 'success');
        setTimeout(() => location.reload(), 1000);
    }
}

// ------------------------------------------------------------------
// 智能答疑页初始化
// ------------------------------------------------------------------
async function initQA() {
    renderNavbar('qa');
    if (!checkLogin()) return;

    // 加载历史对话
    const history = await api.getQaHistory();
    if (history && history.length > 0) {
        history.forEach(msg => {
            appendBubble(msg.role, msg.text);
        });
    }

    // 绑定发送
    $('#send-btn').addEventListener('click', sendQuestion);
    $('#question-input').addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendQuestion(); }
    });
}

async function sendQuestion() {
    const input = $('#question-input');
    const question = input.value.trim();
    if (!question) return;

    appendBubble('user', question);
    input.value = '';

    // 显示思考中
    const thinking = appendBubble('agent', '🤔 思考中...');

    const data = await api.ask(question);
    thinking.remove();
    if (data) {
        appendBubble('agent', data.answer);
    }
}

function appendBubble(role, text) {
    const bubble = createElement('div', `chat-bubble ${role}`, text.replace(/\n/g, '<br>'));
    $('#chat-container').appendChild(bubble);
    $('#chat-container').scrollTop = $('#chat-container').scrollHeight;
    return bubble;
}

// ------------------------------------------------------------------
// 学习报告页初始化
// ------------------------------------------------------------------
async function initReport() {
    renderNavbar('report');
    if (!checkLogin()) return;

    const report = await api.getReport();
    if (!report) {
        $('#content').innerHTML = `<div class="empty-state"><div class="icon">📋</div><p>暂无学习报告</p><p style="margin-top:12px">请先完成阶段测评</p><a href="/skill_graph.html" class="btn btn-primary" style="margin-top:16px">前往技能图谱</a></div>`;
        return;
    }

    $('#content').innerHTML = `
        <div class="grid-2">
            <div class="card">
                <div class="card-title">📊 测评得分</div>
                <p style="font-size:48px;color:var(--color-primary);font-weight:bold">${report.score}<span style="font-size:20px;color:var(--color-text-secondary)">分</span></p>
                <p style="color:var(--color-text-secondary);margin-top:8px">测评时间：${report.created_at}</p>
            </div>
            <div class="card">
                <div class="card-title">📈 知识点掌握度</div>
                <div id="bar-chart" class="chart-container"></div>
            </div>
        </div>
        <div class="card" style="margin-top:24px">
            <div class="card-title">📝 评估报告</div>
            <div class="report-text">${report.report_text}</div>
        </div>
    `;
    renderBar(report.mastery_chart, 'bar-chart');
}
// ------------------------------------------------------------------
// 学习笔记页初始化
// ------------------------------------------------------------------
async function initNote() {
    renderNavbar('note');
    if (!checkLogin()) return;

    // 绑定AI总结按钮
    $('#summarize-btn').addEventListener('click', summarizeNote);
    // 绑定保存按钮
    $('#save-btn').addEventListener('click', saveCurrentNote);
    // 绑定清空按钮
    $('#clear-btn').addEventListener('click', clearNoteForm);
}

async function summarizeNote() {
    const rawText = $('#note-input').value.trim();
    if (!rawText) { showToast('请输入笔记内容', 'warning'); return; }
    if (rawText.length > 10000) { showToast('笔记内容不能超过10000字', 'warning'); return; }

    const btn = $('#summarize-btn');
    btn.disabled = true;
    btn.textContent = 'AI总结中...';

    const data = await api.summarizeNote(rawText);

    btn.disabled = false;
    btn.textContent = 'AI总结';

    if (data) {
        // 渲染摘要
        $('#summary-text').textContent = data.summary;
        // 渲染知识点清单
        const kpHtml = data.key_points.map((kp, i) =>
            `<span class="tag tag-blue" style="margin:4px">${i + 1}. ${kp}</span>`
        ).join('');
        $('#key-points-list').innerHTML = kpHtml || '<p style="color:var(--color-text-secondary)">未提取到知识点</p>';
        // 显示结果区域
        $('#result-area').style.display = 'block';
        // 启用保存按钮
        $('#save-btn').disabled = false;
        showToast('AI总结完成', 'success');
    }
}

async function saveCurrentNote() {
    const rawText = $('#note-input').value.trim();
    const summary = $('#summary-text').textContent.trim();
    const keyPointEls = $$('#key-points-list .tag');
    const keyPoints = Array.from(keyPointEls).map(el => el.textContent.replace(/^\d+\.\s*/, '').trim());

    if (!rawText || !summary || keyPoints.length === 0) {
        showToast('请先进行AI总结', 'warning');
        return;
    }

    const btn = $('#save-btn');
    btn.disabled = true;
    btn.textContent = '保存中...';

    const data = await api.saveNote(rawText, summary, keyPoints);

    btn.disabled = false;
    btn.textContent = '保存笔记';

    if (data) {
        showToast('笔记保存成功！', 'success');
        clearNoteForm();
    }
}

function clearNoteForm() {
    $('#note-input').value = '';
    $('#summary-text').textContent = '';
    $('#key-points-list').innerHTML = '';
    $('#result-area').style.display = 'none';
    $('#save-btn').disabled = true;
}

// ------------------------------------------------------------------
// 笔记历史页初始化
// ------------------------------------------------------------------
let noteCurrentPage = 1;
const notePageSize = 10;

async function initNoteHistory() {
    renderNavbar('note');
    if (!checkLogin()) return;

    await loadNoteList(noteCurrentPage);
}

async function loadNoteList(page) {
    noteCurrentPage = page;
    const data = await api.getNoteList(page, notePageSize);
    if (!data) return;

    if (data.list.length === 0) {
        $('#note-list').innerHTML = `
            <div class="empty-state"><div class="icon">📝</div><p>暂无学习笔记</p><a href="/note.html" class="btn btn-primary" style="margin-top:16px">去写笔记</a></div>
        `;
        $('#pagination').innerHTML = '';
        return;
    }

    const listHtml = data.list.map(n => `
        <div class="card" style="margin-bottom:16px;cursor:pointer" onclick="showNoteDetail(${n.id})">
            <div style="display:flex;justify-content:space-between;align-items:flex-start">
                <div style="flex:1">
                    <div class="card-title">📝 笔记 #${n.id}</div>
                    <p style="color:var(--color-text-secondary);margin:8px 0">${n.summary_preview}</p>
                    <div class="task-meta">
                        <span class="tag tag-pink">${n.key_points_count}个知识点</span>
                        <span style="margin-left:8px">${n.created_at}</span>
                    </div>
                </div>
                <button class="btn btn-outline" style="padding:4px 12px;font-size:12px;margin-left:12px" onclick="event.stopPropagation();deleteNoteItem(${n.id})">删除</button>
            </div>
        </div>
    `).join('');

    $('#note-list').innerHTML = listHtml;

    // 渲染分页
    let paginationHtml = '';
    if (data.pages > 1) {
        for (let i = 1; i <= data.pages; i++) {
            paginationHtml += `<button class="btn ${i === noteCurrentPage ? 'btn-primary' : 'btn-outline'}" style="padding:6px 12px;margin:0 4px" onclick="loadNoteList(${i})">${i}</button>`;
        }
    }
    $('#pagination').innerHTML = paginationHtml;
}

async function showNoteDetail(noteId) {
    const note = await api.getNoteDetail(noteId);
    if (!note) return;

    const kpHtml = note.key_points.map((kp, i) =>
        `<span class="tag tag-blue" style="margin:4px">${i + 1}. ${kp}</span>`
    ).join('');

    $('.overlay').classList.add('show');
    $('#note-detail-panel').classList.add('show');
    $('#note-detail-panel').innerHTML = `
        <h3 style="margin-bottom:16px">📝 笔记详情 #${note.id}</h3>
        <div style="margin-bottom:20px">
            <div class="card-title">原文</div>
            <div style="background:var(--color-bg);padding:12px;border-radius:8px;margin-top:8px;white-space:pre-wrap;max-height:200px;overflow-y:auto">${note.raw_text}</div>
        </div>
        <div style="margin-bottom:20px">
            <div class="card-title">AI摘要</div>
            <p style="margin-top:8px">${note.summary}</p>
        </div>
        <div style="margin-bottom:20px">
            <div class="card-title">核心知识点</div>
            <div style="margin-top:8px">${kpHtml}</div>
        </div>
        <p style="color:var(--color-text-secondary);font-size:13px">创建时间：${note.created_at}</p>
        <div style="margin-top:20px;display:flex;gap:12px">
            <button class="btn btn-outline" onclick="closeNoteDetail()">关闭</button>
            <button class="btn btn-outline" style="color:var(--color-pink)" onclick="closeNoteDetail();deleteNoteItem(${note.id})">删除此笔记</button>
        </div>
    `;
}

function closeNoteDetail() {
    $('.overlay').classList.remove('show');
    $('#note-detail-panel').classList.remove('show');
}

async function deleteNoteItem(noteId) {
    if (!confirm('确定删除此笔记？删除后不可恢复。')) return;
    const result = await api.deleteNote(noteId);
    if (result !== null) {
        showToast('笔记已删除', 'success');
        closeNoteDetail();
        await loadNoteList(noteCurrentPage);
    }
}
// ==================================================================
// 首页 ACG 升级 — 追加区块
// ==================================================================

// ------------------------------------------------------------------
// 模拟数据常量（接口降级时使用，保证首页始终有内容展示）
// ------------------------------------------------------------------
const MOCK_DATA = {
    nickname: '同学',                                           // 模拟昵称
    suggestion: '今日推荐：复习数据结构基础知识点，巩固算法思维', // 模拟学习建议
    resumeTip: '继续上次未完成的学习任务',                       // 模拟续学提示
    progress: [60, 45, 40, 30],                                  // 4项模拟进度：测评/图谱/笔记/答疑
    notes: [                                                     // 3条模拟笔记预览
        { id: 0, title: 'FastAPI路由定义与依赖注入学习笔记', summary: '今天学习了FastAPI框架的路由定义方式，包括路径参数、查询参数、请求体校验等核心概念。', created_at: '2026-10-18' },
        { id: 0, title: 'Python异步编程async/await用法总结', summary: '深入理解了asyncio事件循环机制，掌握了async/await语法糖的使用场景与注意事项。', created_at: '2026-10-17' },
        { id: 0, title: 'SQLite数据库索引优化技巧', summary: '学习了索引的创建原则、复合索引的最左前缀匹配规则，以及EXPLAIN查询计划分析。', created_at: '2026-10-16' },
    ],
};

// ------------------------------------------------------------------
// 纯函数工具：文本截断
// ------------------------------------------------------------------
function truncateText(text, maxLen) {
    /** 截断文本，超长追加省略号，null/undefined返回空字符串 */
    if (text == null) return '';
    const str = String(text);
    if (str.length <= maxLen) return str;
    return str.substring(0, maxLen) + '…';
}

// ------------------------------------------------------------------
// 纯函数工具：日期格式化
// ------------------------------------------------------------------
function getTodayDateText() {
    /** 返回当前日期的中文可读格式："MM月DD日 星期X" */
    const weekdays = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六'];
    const now = new Date();
    const month = now.getMonth() + 1;
    const day = now.getDate();
    const weekday = weekdays[now.getDay()];
    return `${month}月${day}日 ${weekday}`;
}

// ------------------------------------------------------------------
// 纯函数工具：学习建议组装
// ------------------------------------------------------------------
function buildTodaySuggestion(tasks, resume) {
    /** 根据任务列表与续学提示组装今日学习建议文案 */
    // 有续学提示时优先展示
    if (resume && resume.task) {
        return truncateText(`📌 继续学习：${resume.task.content || resume.message}`, 50);
    }
    // 有待办任务时建议完成首条
    if (tasks && tasks.pending && tasks.pending.length > 0) {
        const firstTask = tasks.pending[0];
        return truncateText(`今日待办：${firstTask.content}`, 50);
    }
    // 无待办任务时建议生成路径或复习
    if (tasks && tasks.pending && tasks.pending.length === 0) {
        return '全部任务已完成，建议生成新学习路径或复习巩固';
    }
    // 空输入返回默认建议
    return MOCK_DATA.suggestion;
}

// ------------------------------------------------------------------
// 纯函数工具：进度聚合计算
// ------------------------------------------------------------------
function computeProgress(profile, skillTree, notes, qaHistory) {
    /** 输入4源数据，返回4项0-100整数进度值数组 */
    // 职业测评：有画像返回100，无画像返回0
    const assessProgress = (profile && !profile.error) ? 100 : 0;

    // 技能图谱：已掌握技能数/叶子技能总数×100
    let mastered = 0, totalSkills = 0;
    if (skillTree && Array.isArray(skillTree)) {
        function countSkills(nodes) {
            if (!Array.isArray(nodes)) return;
            for (const node of nodes) {
                if (node.children && node.children.length > 0) {
                    countSkills(node.children);
                } else {
                    totalSkills++;
                    if (node.status === '已掌握') mastered++;
                }
            }
        }
        countSkills(skillTree);
    }
    const skillProgress = totalSkills > 0 ? Math.floor(mastered / totalSkills * 100) : 0;

    // 学习笔记：min(笔记总数, 5)×20
    const noteCount = (notes && notes.total != null) ? notes.total : (notes && notes.list ? notes.list.length : 0);
    const noteProgress = Math.min(noteCount, 5) * 20;

    // 智能答疑：min(历史记录数, 10)×10
    const qaCount = (qaHistory && Array.isArray(qaHistory)) ? qaHistory.length : 0;
    const qaProgress = Math.min(qaCount, 10) * 10;

    return [assessProgress, skillProgress, noteProgress, qaProgress];
}

// ------------------------------------------------------------------
// 纯函数工具：笔记预览裁剪
// ------------------------------------------------------------------
function buildNotePreview(noteList) {
    /** 输入笔记列表，输出裁剪后的预览数组（前5条，倒序） */
    if (!noteList || !Array.isArray(noteList)) return [];
    // 取前5条（接口已按时间倒序返回）
    const previews = noteList.slice(0, 5).map(n => ({
        id: n.id,
        title: truncateText(n.raw_text, 30) || '无标题笔记',
        summary: truncateText(n.summary || '', 60) || '暂无摘要',
        created_at: n.created_at || '',
    }));
    return previews;
}

// ------------------------------------------------------------------
// ACG 视觉装饰：渲染AI学习助手人物立绘
// ------------------------------------------------------------------
function renderAcgMascot() {
    /** 向.acg-decoration容器注入内联SVG人物立绘 */
    const container = $('.acg-decoration');
    if (!container) return;

    // 纯SVG绘制二次元站立人物（白粉色系、校园感）
    const svg = `
        <svg class="acg-mascot" viewBox="0 0 200 320" xmlns="http://www.w3.org/2000/svg">
            <!-- 柔光背景 -->
            <ellipse cx="100" cy="160" rx="90" ry="140" fill="rgba(251,114,153,0.06)"/>
            <!-- 头发后层 -->
            <path d="M55,80 Q50,40 100,35 Q150,40 145,80 L145,120 Q140,110 130,105 L70,105 Q60,110 55,120 Z" fill="#FC8BAB" opacity="0.9"/>
            <!-- 脸部 -->
            <ellipse cx="100" cy="90" rx="38" ry="42" fill="#FFF5F7"/>
            <!-- 头发前层（刘海） -->
            <path d="M62,75 Q60,50 80,45 Q100,42 100,60 Q100,42 120,45 Q140,50 138,75 Q130,65 115,62 Q108,70 100,68 Q92,70 85,62 Q70,65 62,75 Z" fill="#FB7299"/>
            <!-- 头顶蝴蝶结 -->
            <path d="M88,38 Q80,30 85,42 Q90,35 95,40 Q100,30 105,40 Q110,35 115,42 Q120,30 112,38 Z" fill="#FB7299"/>
            <circle cx="100" cy="40" r="4" fill="#FC8BAB"/>
            <!-- 眼睛 -->
            <ellipse cx="85" cy="92" rx="5" ry="7" fill="#18191C"/>
            <ellipse cx="115" cy="92" rx="5" ry="7" fill="#18191C"/>
            <circle cx="86" cy="89" r="2" fill="#FFFFFF"/>
            <circle cx="116" cy="89" r="2" fill="#FFFFFF"/>
            <!-- 腮红 -->
            <ellipse cx="78" cy="105" rx="6" ry="4" fill="rgba(251,114,153,0.3)"/>
            <ellipse cx="122" cy="105" rx="6" ry="4" fill="rgba(251,114,153,0.3)"/>
            <!-- 嘴巴 -->
            <path d="M93,110 Q100,116 107,110" stroke="#FB7299" stroke-width="2" fill="none" stroke-linecap="round"/>
            <!-- 脖子 -->
            <rect x="92" y="128" width="16" height="12" fill="#FFF5F7"/>
            <!-- 校服上衣（白色+粉色领） -->
            <path d="M65,140 Q60,145 58,160 L55,240 Q55,250 65,250 L135,250 Q145,250 145,240 L142,160 Q140,145 135,140 L115,135 Q100,145 85,135 Z" fill="#FFFFFF" stroke="#E3E5E7" stroke-width="1"/>
            <!-- 领结 -->
            <path d="M90,140 L100,148 L110,140 L105,155 L100,150 L95,155 Z" fill="#FB7299"/>
            <!-- 校服袖子左 -->
            <path d="M58,160 Q45,180 42,220 Q40,235 50,238 L60,235 Q62,215 65,195 Z" fill="#FFFFFF" stroke="#E3E5E7" stroke-width="1"/>
            <!-- 校服袖子右 -->
            <path d="M142,160 Q155,180 158,220 Q160,235 150,238 L140,235 Q138,215 135,195 Z" fill="#FFFFFF" stroke="#E3E5E7" stroke-width="1"/>
            <!-- 手左 -->
            <circle cx="46" cy="238" r="7" fill="#FFF5F7"/>
            <!-- 手右 -->
            <circle cx="154" cy="238" r="7" fill="#FFF5F7"/>
            <!-- 裙子（粉色百褶裙） -->
            <path d="M55,240 L145,240 L150,290 L50,290 Z" fill="#FC8BAB" opacity="0.85"/>
            <!-- 裙子褶皱 -->
            <line x1="75" y1="245" x2="73" y2="288" stroke="#FB7299" stroke-width="1" opacity="0.5"/>
            <line x1="100" y1="245" x2="100" y2="288" stroke="#FB7299" stroke-width="1" opacity="0.5"/>
            <line x1="125" y1="245" x2="127" y2="288" stroke="#FB7299" stroke-width="1" opacity="0.5"/>
            <!-- 腿左 -->
            <rect x="78" y="290" width="14" height="25" fill="#FFF5F7" rx="3"/>
            <!-- 腿右 -->
            <rect x="108" y="290" width="14" height="25" fill="#FFF5F7" rx="3"/>
            <!-- 鞋左 -->
            <ellipse cx="85" cy="318" rx="10" ry="5" fill="#FB7299"/>
            <!-- 鞋右 -->
            <ellipse cx="115" cy="318" rx="10" ry="5" fill="#FB7299"/>
            <!-- 小气泡装饰 -->
            <circle cx="160" cy="60" r="6" fill="rgba(0,161,214,0.15)"/>
            <circle cx="170" cy="80" r="4" fill="rgba(251,114,153,0.2)"/>
            <circle cx="155" cy="100" r="3" fill="rgba(0,161,214,0.1)"/>
        </svg>
    `;
    container.innerHTML = svg;
}

// ------------------------------------------------------------------
// ACG 欢迎横幅：渲染横幅
// ------------------------------------------------------------------
async function renderWelcomeBanner() {
    /** 渲染顶部ACG风格欢迎横幅：表情+气泡+欢迎文字 */
    const banner = $('#welcome-banner');
    if (!banner) return;

    let nickname = MOCK_DATA.nickname;
    // 已登录时尝试获取真实昵称
    if (localStorage.getItem('token')) {
        try {
            const profile = await api.getProfile();
            if (profile && profile.nickname) {
                nickname = profile.nickname;
            }
        } catch (e) { /* 静默降级 */ }
    }

    banner.innerHTML = `
        <div class="banner-emoji">🌸</div>
        <div class="speech-bubble">
            欢迎回来，<span class="highlight">${nickname}</span>！今天也一起进步吧！
        </div>
    `;
}

// ------------------------------------------------------------------
// 今日学习打卡：渲染打卡卡片
// ------------------------------------------------------------------
async function renderCheckinCard() {
    /** 渲染今日学习打卡卡片：日期+建议+状态+按钮 */
    const card = $('#checkin-card');
    if (!card) return;

    const dateText = getTodayDateText();
    let suggestion = MOCK_DATA.suggestion;

    // 已登录时尝试获取真实任务数据组装建议
    if (localStorage.getItem('token')) {
        try {
            const [tasksResult, resumeResult] = await Promise.allSettled([
                api.getTasks(),
                api.resumeLearning(),
            ]);
            const tasks = tasksResult.status === 'fulfilled' ? tasksResult.value : null;
            const resume = resumeResult.status === 'fulfilled' ? resumeResult.value : null;
            suggestion = buildTodaySuggestion(tasks, resume);
        } catch (e) { /* 静默降级 */ }
    }

    // 从localStorage读取今日打卡状态
    const today = new Date();
    const dateKey = `checkin_${today.getFullYear()}${String(today.getMonth() + 1).padStart(2, '0')}${String(today.getDate()).padStart(2, '0')}`;
    const isDone = localStorage.getItem(dateKey) === 'done';

    card.innerHTML = `
        <div class="checkin-date">📅 ${dateText}</div>
        <div class="checkin-suggestion">${suggestion}</div>
        <div class="checkin-status-area">
            <span class="checkin-status">${isDone ? '今日已完成 🎉' : '今日尚未打卡'}</span>
            <button class="btn ${isDone ? 'btn-outline' : 'btn-primary'} checkin-btn" 
                    style="padding:6px 16px;font-size:13px;margin-left:12px" 
                    ${isDone ? 'disabled' : ''} 
                    onclick="toggleCheckin()">
                ${isDone ? '已打卡' : '立即打卡'}
            </button>
        </div>
    `;
}

// ------------------------------------------------------------------
// 今日学习打卡：切换打卡状态
// ------------------------------------------------------------------
function toggleCheckin() {
    /** 点击打卡按钮切换状态，写入localStorage持久化 */
    const today = new Date();
    const dateKey = `checkin_${today.getFullYear()}${String(today.getMonth() + 1).padStart(2, '0')}${String(today.getDate()).padStart(2, '0')}`;
    localStorage.setItem(dateKey, 'done');
    showToast('打卡成功！', 'success');
    // 重新渲染卡片
    renderCheckinCard();
}

// ------------------------------------------------------------------
// 学习进度概览：渲染进度模块
// ------------------------------------------------------------------
async function renderProgressOverview() {
    /** 渲染4项学习进度概览：职业测评/技能图谱/学习笔记/智能答疑 */
    const overview = $('#progress-overview');
    if (!overview) return;

    let progress = [...MOCK_DATA.progress];

    // 已登录时并行请求4个接口获取真实进度
    if (localStorage.getItem('token')) {
        const [profileR, skillR, notesR, qaR] = await Promise.allSettled([
            api.getAssessmentProfile(),
            api.getSkillTree(),
            api.getNoteList(1, 5),
            api.getQaHistory(),
        ]);
        const profile = profileR.status === 'fulfilled' ? profileR.value : null;
        const skillTree = skillR.status === 'fulfilled' ? skillR.value : null;
        const notes = notesR.status === 'fulfilled' ? notesR.value : null;
        const qaHistory = qaR.status === 'fulfilled' ? qaR.value : null;

        const realProgress = computeProgress(profile, skillTree, notes, qaHistory);
        // 成功项用真实值，失败项保留模拟值
        for (let i = 0; i < 4; i++) {
            if (i === 0 && profileR.status === 'fulfilled' && profile) progress[0] = realProgress[0];
            if (i === 1 && skillR.status === 'fulfilled' && skillTree) progress[1] = realProgress[1];
            if (i === 2 && notesR.status === 'fulfilled' && notes) progress[2] = realProgress[2];
            if (i === 3 && qaR.status === 'fulfilled' && qaHistory) progress[3] = realProgress[3];
        }
    }

    const items = [
        { name: '职业测评', href: '/assessment.html', percent: progress[0] },
        { name: '技能图谱', href: '/skill_graph.html', percent: progress[1] },
        { name: '学习笔记', href: '/note.html', percent: progress[2] },
        { name: '智能答疑', href: '/qa.html', percent: progress[3] },
    ];

    const itemsHtml = items.map(item => `
        <div class="progress-item" onclick="window.location.href='${item.href}'">
            <div class="progress-item-name">${item.name}</div>
            <div class="progress-bar"><div class="progress-bar-fill" style="width:${item.percent}%"></div></div>
            <div class="progress-item-percent">${item.percent}%</div>
        </div>
    `).join('');

    overview.innerHTML = `
        <div class="card-title">📈 学习进度概览</div>
        <div class="progress-grid">${itemsHtml}</div>
    `;
}

// ------------------------------------------------------------------
// 最近笔记预览：渲染笔记预览区域
// ------------------------------------------------------------------
async function renderNotePreview() {
    /** 渲染最近笔记预览：标题+摘要+时间 */
    const preview = $('#note-preview');
    if (!preview) return;

    let notes = MOCK_DATA.notes;
    let isEmpty = false;

    // 已登录时尝试获取真实笔记
    if (localStorage.getItem('token')) {
        try {
            const data = await api.getNoteList(1, 5);
            if (data && data.list) {
                if (data.list.length === 0) {
                    isEmpty = true;
                    notes = [];
                } else {
                    notes = buildNotePreview(data.list);
                }
            }
        } catch (e) { /* 静默降级，使用模拟数据 */ }
    }

    if (isEmpty) {
        // 空状态：引导用户去记笔记
        preview.innerHTML = `
            <div class="card-title">📝 最近笔记</div>
            <div class="empty-state">
                <div class="icon">📝</div>
                <p>暂无学习笔记</p>
                <a href="/note.html" class="btn btn-primary" style="margin-top:16px">去记笔记</a>
            </div>
        `;
        return;
    }

    const notesHtml = notes.map(n => `
        <div class="note-item" onclick="window.location.href='/note_history.html'">
            <div class="note-item-info">
                <div class="note-item-title">${n.title}</div>
                <div class="note-item-summary">${n.summary}</div>
            </div>
            <div class="note-item-time">${n.created_at}</div>
        </div>
    `).join('');

    preview.innerHTML = `
        <div class="card-title">📝 最近笔记</div>
        <div class="note-list">${notesHtml}</div>
    `;
}

// ------------------------------------------------------------------
// 增强初始化：编排首页全部模块加载流程
// ------------------------------------------------------------------
async function initIndexEnhanced() {
    /** 首页增强初始化：先渲染导航栏+ACG装饰+横幅，再渐进式渲染打卡/进度/笔记 */
    // 1. 调用原初始化函数（保持导航栏与用户欢迎语逻辑不变）
    await initIndex();

    // 2. 立即渲染无接口依赖的模块（首屏立即可见）
    renderAcgMascot();
    renderWelcomeBanner();

    // 3. 渐进式渲染有接口依赖的模块（不阻塞首屏）
    renderCheckinCard();
    renderProgressOverview();
    renderNotePreview();
}