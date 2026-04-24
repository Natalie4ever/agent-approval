const SERVER_URL = "ws://127.0.0.1:8889";
let socket = null;

// 连接并监听后端 (WebSocket)
function connect() {
    socket = new WebSocket(SERVER_URL);
    socket.onopen = () => console.log("✅ WebSocket 已连接到:", SERVER_URL);
    socket.onmessage = async (event) => {
        try {
            const data = JSON.parse(event.data);
            if (data.type === "progress") {
                console.log("📍 收到进度更新:", data.content);
                // 进度更新直接显示在弹窗中
                openOrUpdateWindow(data.content, true);
            } else if (data.type === "markdown") {
                console.log("📥 收到内容推送，正在处理...");
                // 1. 存入存储（供新窗即时读取）
                await chrome.storage.local.set({ "lastMarkdown": data.content });
                // 2. 触发窗口渲染/开启
                openOrUpdateWindow(data.content, false);
            }
        } catch (e) { console.error("解析错误", e); }
    };
    socket.onclose = () => {
        console.warn("⚠️ WebSocket 连接断开，5秒后尝试重连...");
        setTimeout(connect, 5000);
    };
}

// 单例窗口管理逻辑：确保全局只有一个 display.html 窗口
async function openOrUpdateWindow(content, isProgress) {
    const targetUrl = chrome.runtime.getURL("display.html");
    const windows = await chrome.windows.getAll({ populate: true });

    // 精准查找：匹配内部地址
    const targetWin = windows.find(w => w.tabs.some(t => t.url === targetUrl || t.pendingUrl === targetUrl));

    if (targetWin) {
        console.log("🔄 目标窗口已存在，发送更新指令...");
        chrome.runtime.sendMessage({
            type: isProgress ? "RENDER_PROGRESS" : "RENDER_MARKDOWN",
            content: content
        }).catch(() => {
            console.log("⚠️ 消息发送失败，可能窗口正处于关闭中，重新打开...");
            createWindow();
        });
        // 激活窗口
        chrome.windows.update(targetWin.id, { focused: true });
    } else {
        console.log("🆕 目标窗口不存在，正在新建...");
        createWindow();
    }
}

function createWindow() {
    chrome.windows.create({
        url: "display.html",
        type: "popup",
        width: 700,
        height: 800
    }, (window) => {
        console.log("✅ 独立窗口已创建:", window.id);
    });
}

// 供 display.js 初始请求
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.type === "GET_LAST_MARKDOWN") {
        chrome.storage.local.get("lastMarkdown", (res) => {
            sendResponse({ content: res.lastMarkdown || "" });
        });
        return true; // 异步响应
    }
});

chrome.action.onClicked.addListener(async () => {
    const res = await chrome.storage.local.get("lastMarkdown");
    openOrUpdateWindow(res.lastMarkdown || "");
});

connect();

