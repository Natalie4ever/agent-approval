// 初始化 marked 配置
marked.setOptions({
    highlight: function(code, lang) {
        const language = hljs.getLanguage(lang) ? lang : 'plaintext';
        return hljs.highlight(code, { language }).value;
    },
    langPrefix: 'hljs language-', // 适配 highlight.js 的类名
    breaks: true, // 支持回车换行
    gfm: true     // 启用 GitHub 风格的 Markdown
});

// 用于累积进度历史
let progressHistory = [];

// 获取初始内容 (带环境检查)
if (typeof chrome !== 'undefined' && chrome.runtime && chrome.runtime.sendMessage) {
    // 1. 优先尝试从 Storage 读取（实现秒开即渲染）
    chrome.storage.local.get("lastMarkdown", (res) => {
        if (res.lastMarkdown) render(res.lastMarkdown);
    });

    // 2. 监听后续更新
    chrome.runtime.onMessage.addListener((message) => {
        if (message.type === "RENDER_PROGRESS") {
            renderProgress(message.content);
        } else if (message.type === "RENDER_MARKDOWN") {
            render(message.content);
        }
    });
} else {
    console.log("⚠️ 非插件环境，正在尝试连接 WebSocket 进行集成测试...");
    const socket = new WebSocket("ws://127.0.0.1:8889");
    socket.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === "markdown") render(data.content);
    };
    socket.onopen = () => render("# 已连接 WebSocket\n处于浏览器测试模式，等待 API 推送内容...");
    socket.onerror = () => render("# 连接失败\n请确保 `server.py` 已启动且端口 8889 可通过。");
}

function renderProgress(content) {
    // 累积进度到历史
    progressHistory.push(content);
    const contentEl = document.getElementById('content');

    // 构建进度显示（最新进度在顶部）
    let progressHtml = '<div class="progress-container">';
    progressHtml += '<h3>🔄 处理进度</h3>';
    progressHtml += '<ul class="progress-list">';
    // 倒序显示，最新的在最前
    for (let i = progressHistory.length - 1; i >= 0; i--) {
        progressHtml += `<li>${marked.parse(progressHistory[i])}</li>`;
    }
    progressHtml += '</ul>';
    progressHtml += '</div>';

    contentEl.innerHTML = progressHtml;
}

function render(content) {
    const contentEl = document.getElementById('content');
    if (!content) {
        contentEl.innerHTML = "等待推送内容...";
        return;
    }
    // 使用 marked 异步或同步解析（取决于配置）
    contentEl.innerHTML = marked.parse(content);

    // 确保所有代码块都应用了高亮（对于动态内容）
    contentEl.querySelectorAll('pre code').forEach((el) => {
        hljs.highlightElement(el);
    });
}

