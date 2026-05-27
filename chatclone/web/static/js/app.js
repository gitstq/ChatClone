/**
 * ChatClone - Main Application JavaScript
 */

// State
let currentPersonaId = null;
let currentPersona = null;
let previousPage = 'home';

// ---- API Helpers ----

async function api(url, options = {}) {
    try {
        const resp = await fetch(url, {
            headers: { 'Content-Type': 'application/json', ...options.headers },
            ...options,
        });
        const data = await resp.json();
        if (!resp.ok) {
            throw new Error(data.error || `HTTP ${resp.status}`);
        }
        return data;
    } catch (err) {
        showToast(err.message, 'error');
        throw err;
    }
}

// ---- Toast ----

function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast ${type} show`;
    setTimeout(() => {
        toast.className = 'toast';
    }, 3000);
}

// ---- Navigation ----

function showPage(page) {
    if (page !== 'chat' && page !== 'detail') {
        previousPage = page;
    }
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));

    const pageEl = document.getElementById(`page-${page}`);
    if (pageEl) pageEl.classList.add('active');

    const navBtn = document.querySelector(`.nav-btn[data-page="${page}"]`);
    if (navBtn) navBtn.classList.add('active');

    if (page === 'home') loadPersonas();
    if (page === 'settings') loadConfig();
}

function goBackToChat() {
    showPage('chat');
}

// ---- Persona Management ----

async function loadPersonas() {
    try {
        const data = await api('/api/personas');
        const container = document.getElementById('personaItems');
        if (!data.personas.length) {
            container.innerHTML = '<p style="color:rgba(255,255,255,0.4);font-size:0.8rem;padding:8px;">暂无分身，点击上方"创建分身"开始</p>';
            return;
        }
        container.innerHTML = data.personas.map(p => `
            <div class="persona-item ${p.id === currentPersonaId ? 'active' : ''}"
                 onclick="openChat('${p.id}')">
                <div class="persona-item-info">
                    <span class="persona-item-name">${escapeHtml(p.name)}</span>
                    <span class="persona-item-meta">${p.platform || ''} · ${p.message_count} 条消息</span>
                </div>
                <button class="persona-item-delete" onclick="event.stopPropagation();deletePersona('${p.id}')"
                        title="删除">🗑️</button>
            </div>
        `).join('');
    } catch (e) {
        console.error('Failed to load personas:', e);
    }
}

async function createPersona() {
    const name = document.getElementById('personaName').value.trim();
    const desc = document.getElementById('personaDesc').value.trim();
    const target = document.getElementById('targetSender').value.trim();
    const fileInput = document.getElementById('chatFile');

    if (!name) {
        showToast('请输入分身名称', 'error');
        return;
    }
    if (!fileInput.files.length) {
        showToast('请选择聊天记录文件', 'error');
        return;
    }

    const btn = document.getElementById('createBtn');
    btn.disabled = true;
    btn.textContent = '⏳ 正在分析...';

    try {
        const formData = new FormData();
        formData.append('file', fileInput.files[0]);
        formData.append('name', name);
        formData.append('description', desc);
        if (target) formData.append('target_sender', target);

        const resp = await fetch('/api/personas', {
            method: 'POST',
            body: formData,
        });
        const data = await resp.json();

        if (!resp.ok) {
            throw new Error(data.error || '创建失败');
        }

        showToast(`✅ 分身 "${name}" 创建成功！共分析 ${data.persona.message_count} 条消息`, 'success');
        openChat(data.persona.id);
    } catch (err) {
        showToast(err.message, 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = '🚀 创建分身';
    }
}

async function deletePersona(id) {
    if (!confirm('确定要删除这个分身吗？此操作不可恢复。')) return;

    try {
        await api(`/api/personas/${id}`, { method: 'DELETE' });
        showToast('分身已删除', 'success');
        if (currentPersonaId === id) {
            currentPersonaId = null;
            showPage('home');
        }
        loadPersonas();
    } catch (e) {
        // Error already shown by api()
    }
}

// ---- Chat ----

async function openChat(personaId) {
    currentPersonaId = personaId;

    try {
        const data = await api(`/api/personas/${personaId}`);
        currentPersona = data.persona;

        document.getElementById('chatPersonaName').textContent = currentPersona.name;
        document.getElementById('chatPersonaInfo').textContent =
            `模拟对象: ${currentPersona.target_sender} · ${currentPersona.message_count} 条消息`;

        showPage('chat');
        loadChatHistory();
        loadPersonas();
    } catch (e) {
        console.error('Failed to open chat:', e);
    }
}

async function loadChatHistory() {
    if (!currentPersonaId) return;

    try {
        const data = await api(`/api/personas/${currentPersonaId}/history?limit=100`);
        const container = document.getElementById('chatMessages');

        if (!data.history.length) {
            container.innerHTML = '<div class="chat-welcome"><p>👋 开始与你的AI分身对话吧！</p></div>';
            return;
        }

        container.innerHTML = data.history.map(h => createMessageHTML(h.role, h.content)).join('');
        scrollToBottom();
    } catch (e) {
        console.error('Failed to load history:', e);
    }
}

function createMessageHTML(role, content) {
    const isUser = role === 'user';
    const avatar = isUser ? '👤' : '🧬';
    return `
        <div class="chat-message ${role}">
            <div class="chat-avatar">${avatar}</div>
            <div class="chat-bubble">${escapeHtml(content)}</div>
        </div>
    `;
}

async function sendMessage() {
    const input = document.getElementById('chatInput');
    const message = input.value.trim();
    if (!message || !currentPersonaId) return;

    input.value = '';
    input.style.height = 'auto';

    // Add user message to UI
    const container = document.getElementById('chatMessages');
    container.innerHTML += createMessageHTML('user', message);
    scrollToBottom();

    // Show typing indicator
    const typingId = 'typing-' + Date.now();
    container.innerHTML += `
        <div class="chat-message assistant" id="${typingId}">
            <div class="chat-avatar">🧬</div>
            <div class="chat-bubble">
                <div class="typing-indicator">
                    <span></span><span></span><span></span>
                </div>
            </div>
        </div>
    `;
    scrollToBottom();

    try {
        const data = await api(`/api/personas/${currentPersonaId}/chat`, {
            method: 'POST',
            body: JSON.stringify({ message }),
        });

        // Replace typing indicator with response
        const typingEl = document.getElementById(typingId);
        if (typingEl) {
            typingEl.outerHTML = createMessageHTML('assistant', data.response);
        }
        scrollToBottom();
    } catch (e) {
        const typingEl = document.getElementById(typingId);
        if (typingEl) {
            typingEl.outerHTML = `
                <div class="chat-message assistant">
                    <div class="chat-avatar">🧬</div>
                    <div class="chat-bubble" style="color:var(--danger);">❌ ${escapeHtml(e.message)}</div>
                </div>
            `;
        }
    }
}

function handleChatKeydown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

function scrollToBottom() {
    const container = document.getElementById('chatMessages');
    container.scrollTop = container.scrollHeight;
}

async function clearChatHistory() {
    if (!confirm('确定要清空聊天记录吗？')) return;

    try {
        await api(`/api/personas/${currentPersonaId}/history`, { method: 'DELETE' });
        showToast('聊天记录已清空', 'success');
        loadChatHistory();
    } catch (e) {
        // Error already shown
    }
}

// ---- Persona Detail ----

async function showPersonaDetail() {
    if (!currentPersonaId) return;

    try {
        const data = await api(`/api/personas/${currentPersonaId}`);
        const profile = data.persona.style_profile;
        const container = document.getElementById('personaDetail');

        container.innerHTML = `
            <h3 style="margin-bottom:8px;">${escapeHtml(data.persona.name)}</h3>
            <p class="text-muted" style="margin-bottom:24px;">
                模拟对象: ${escapeHtml(data.persona.target_sender)} ·
                ${data.persona.message_count} 条消息 ·
                ${data.persona.platform}
            </p>

            <div class="detail-grid">
                <div class="detail-card">
                    <h4>📊 消息统计</h4>
                    <div class="detail-stat">${profile.total_messages}</div>
                    <div class="detail-stat-label">总消息数</div>
                </div>
                <div class="detail-card">
                    <h4>📏 平均消息长度</h4>
                    <div class="detail-stat">${profile.avg_message_length}</div>
                    <div class="detail-stat-label">字符/条</div>
                </div>
                <div class="detail-card">
                    <h4>😊 表情使用率</h4>
                    <div class="detail-stat">${(profile.emoji_frequency * 100).toFixed(0)}%</div>
                    <div class="detail-stat-label">包含表情的消息占比</div>
                </div>
                <div class="detail-card">
                    <h4>❗ 感叹号使用率</h4>
                    <div class="detail-stat">${(profile.exclamation_ratio * 100).toFixed(0)}%</div>
                    <div class="detail-stat-label">包含感叹号的消息占比</div>
                </div>
                <div class="detail-card">
                    <h4>❓ 提问频率</h4>
                    <div class="detail-stat">${(profile.question_ratio * 100).toFixed(0)}%</div>
                    <div class="detail-stat-label">包含问号的消息占比</div>
                </div>
                <div class="detail-card">
                    <h4>👔 正式程度</h4>
                    <div class="detail-stat">${(profile.formality_score * 100).toFixed(0)}%</div>
                    <div class="detail-stat-label">${profile.formality_score > 0.6 ? '较正式' : profile.formality_score < 0.3 ? '较随意' : '适中'}</div>
                    <div class="detail-bar">
                        <div class="detail-bar-fill" style="width:${profile.formality_score * 100}%"></div>
                    </div>
                </div>
                <div class="detail-card">
                    <h4>📚 词汇丰富度</h4>
                    <div class="detail-stat">${(profile.vocabulary_richness * 100).toFixed(0)}%</div>
                    <div class="detail-stat-label">独特词汇占比</div>
                    <div class="detail-bar">
                        <div class="detail-bar-fill" style="width:${profile.vocabulary_richness * 100}%"></div>
                    </div>
                </div>
                <div class="detail-card">
                    <h4>⏰ 活跃时段</h4>
                    <div class="detail-tags">
                        ${Object.entries(profile.time_pattern || {}).map(([t, c]) =>
                            `<span class="detail-tag">${t === 'morning' ? '🌅 上午' : t === 'afternoon' ? '☀️ 下午' : t === 'evening' ? '🌆 晚上' : '🌙 深夜'} ${c}</span>`
                        ).join('') || '<span class="detail-tag">暂无数据</span>'}
                    </div>
                </div>
            </div>

            ${profile.top_emojis.length ? `
            <div style="margin-top:24px;">
                <h4 style="margin-bottom:12px;">😀 常用表情</h4>
                <div class="detail-tags">
                    ${profile.top_emojis.map(([e, c]) =>
                        `<span class="detail-tag">${e} ×${c}</span>`
                    ).join('')}
                </div>
            </div>
            ` : ''}

            ${profile.greeting_words.length ? `
            <div style="margin-top:24px;">
                <h4 style="margin-bottom:12px;">👋 常用问候语</h4>
                <div class="detail-tags">
                    ${profile.greeting_words.map(w => `<span class="detail-tag">${escapeHtml(w)}</span>`).join('')}
                </div>
            </div>
            ` : ''}

            ${profile.common_phrases.length ? `
            <div style="margin-top:24px;">
                <h4 style="margin-bottom:12px;">💬 高频语句</h4>
                <div class="detail-tags">
                    ${profile.common_phrases.slice(0, 10).map(([p, c]) =>
                        `<span class="detail-tag" title="出现${c}次">${escapeHtml(p)} (${c})</span>`
                    ).join('')}
                </div>
            </div>
            ` : ''}

            <div style="margin-top:24px;">
                <h4 style="margin-bottom:12px;">📝 系统提示词</h4>
                <pre style="background:var(--bg);padding:16px;border-radius:8px;font-size:0.8rem;overflow-x:auto;white-space:pre-wrap;">${escapeHtml(data.persona.system_prompt)}</pre>
            </div>
        `;

        previousPage = 'chat';
        showPage('detail');
    } catch (e) {
        console.error('Failed to load detail:', e);
    }
}

// ---- Settings ----

async function loadConfig() {
    try {
        const data = await api('/api/config');
        const config = data.config;
        document.getElementById('baseUrl').value = config.base_url || '';
        document.getElementById('modelName').value = config.model || '';
        document.getElementById('temperature').value = config.temperature || 0.8;
        document.getElementById('maxTokens').value = config.max_tokens || 1024;
        if (config.api_key_masked) {
            document.getElementById('apiKey').placeholder = config.api_key_masked;
        }
    } catch (e) {
        console.error('Failed to load config:', e);
    }
}

async function saveConfig() {
    const config = {
        api_key: document.getElementById('apiKey').value || undefined,
        base_url: document.getElementById('baseUrl').value,
        model: document.getElementById('modelName').value,
        temperature: parseFloat(document.getElementById('temperature').value) || 0.8,
        max_tokens: parseInt(document.getElementById('maxTokens').value) || 1024,
    };

    try {
        await api('/api/config', {
            method: 'POST',
            body: JSON.stringify(config),
        });
        showToast('✅ 配置已保存', 'success');
    } catch (e) {
        // Error already shown
    }
}

async function testConnection() {
    const resultEl = document.getElementById('testResult');
    resultEl.style.display = 'block';
    resultEl.className = 'test-result';
    resultEl.textContent = '⏳ 正在测试连接...';

    try {
        const data = await api('/api/test-connection', { method: 'POST' });
        if (data.success) {
            resultEl.className = 'test-result success';
            resultEl.textContent = `✅ ${data.message}`;
        } else {
            resultEl.className = 'test-result error';
            resultEl.textContent = `❌ ${data.message}`;
        }
    } catch (e) {
        resultEl.className = 'test-result error';
        resultEl.textContent = `❌ ${e.message}`;
    }
}

// ---- Utilities ----

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ---- File Upload Handler ----

document.getElementById('chatFile')?.addEventListener('change', function() {
    const textEl = document.getElementById('fileUploadText');
    const uploadEl = document.getElementById('fileUpload');
    if (this.files.length) {
        textEl.innerHTML = `<p>✅ ${escapeHtml(this.files[0].name)}</p><p>${(this.files[0].size / 1024).toFixed(1)} KB</p>`;
        uploadEl.classList.add('has-file');
    } else {
        textEl.innerHTML = '<p>📁 点击或拖拽上传文件</p><p>支持 .txt / .json / .csv 格式</p>';
        uploadEl.classList.remove('has-file');
    }
});

// ---- Auto-resize textarea ----

document.getElementById('chatInput')?.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 120) + 'px';
});

// ---- Init ----

document.addEventListener('DOMContentLoaded', () => {
    loadPersonas();
});
