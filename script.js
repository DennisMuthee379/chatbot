// Soko Bora help desk front end.
// Topic buttons answer instantly from data loaded once at startup;
// typed questions go to the Python backend (/api/chat).

const chat = document.getElementById('chatContent');
const suggestions = document.getElementById('suggestions');
const form = document.getElementById('chatForm');
const input = document.getElementById('messageInput');
const statusDot = document.getElementById('statusDot');
const statusText = document.getElementById('statusText');

const topics = new Map();   // id -> { id, title, answer, related }
let menu = [];              // main topic buttons
let online = true;

const WELCOME = 'Welcome to Soko Bora Supermarket Customer Help Desk!\n' +
                'Tap a topic below or type your question.';
const OFFLINE = "Sorry, the help desk isn't reachable right now. Please try again in a moment.";

// ---------- rendering ----------

function timeNow() {
    return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function scrollDown() {
    requestAnimationFrame(() => { chat.scrollTop = chat.scrollHeight; });
}

function topicButtons(list, className) {
    const wrap = document.createElement('div');
    wrap.className = className;
    for (const item of list) {
        const b = document.createElement('button');
        b.type = 'button';
        b.dataset.topic = item.id;
        b.textContent = item.title;
        wrap.appendChild(b);
    }
    return wrap;
}

function addMessage(text, who, related = []) {
    const row = document.createElement('div');
    row.className = `message-row ${who}-row`;

    if (who === 'bot') {
        const avatar = document.createElement('div');
        avatar.className = 'avatar';
        avatar.setAttribute('aria-hidden', 'true');
        avatar.textContent = 'SB';
        row.appendChild(avatar);
    }

    const bubble = document.createElement('div');
    bubble.className = `message ${who}-message`;

    const body = document.createElement('p');
    body.textContent = text;              // textContent = safe, no HTML injection
    bubble.appendChild(body);

    if (related.length) bubble.appendChild(topicButtons(related, 'related'));

    const time = document.createElement('span');
    time.className = 'message-time';
    time.textContent = timeNow();
    bubble.appendChild(time);

    row.appendChild(bubble);
    chat.appendChild(row);
    scrollDown();
    return row;
}

function showTyping() {
    const row = document.createElement('div');
    row.className = 'message-row bot-row typing-row';
    row.innerHTML = '<div class="avatar" aria-hidden="true">SB</div>' +
        '<div class="message bot-message typing" aria-label="Typing"><span></span><span></span><span></span></div>';
    chat.appendChild(row);
    scrollDown();
    return row;
}

function renderMenu() {
    if (!menu.length) return;
    suggestions.replaceChildren(...topicButtons(menu, 'chip-set').children);
}

function setOnline(isOnline) {
    online = isOnline;
    statusDot.classList.toggle('offline', !isOnline);
    statusText.textContent = isOnline ? 'Customer Help Desk' : 'Reconnecting…';
}

// ---------- talking to the backend ----------

async function loadTopics() {
    for (let attempt = 1; attempt <= 3; attempt++) {
        try {
            const res = await fetch('/api/topics', { cache: 'no-store' });
            if (!res.ok) throw new Error(res.status);
            const data = await res.json();
            data.topics.forEach(t => topics.set(t.id, t));
            menu = data.menu;
            renderMenu();
            setOnline(true);
            return;
        } catch {
            setOnline(false);
            if (attempt < 3) await new Promise(resolve => setTimeout(resolve, 500 * attempt));
        }
    }
}

async function askBackend(text) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 8000);
    try {
        const res = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text }),
            signal: controller.signal,
        });
        if (!res.ok) throw new Error(res.status);
        setOnline(true);
        return await res.json();
    } finally {
        clearTimeout(timer);
    }
}

// ---------- actions ----------

function answerTopic(id) {
    const topic = topics.get(id);
    if (!topic) return sendText(id);            // not loaded yet, ask the server
    addMessage(topic.title, 'user');
    addMessage(topic.answer, 'bot', topic.related);   // instant, no network
}

let busy = false;
async function sendText(text) {
    text = text.trim();
    if (!text || busy) return;
    busy = true;
    addMessage(text, 'user');
    input.value = '';
    const typing = showTyping();
    try {
        const reply = await askBackend(text);
        typing.remove();
        addMessage(reply.answer, 'bot', reply.related);
    } catch {
        typing.remove();
        setOnline(false);
        addMessage(OFFLINE, 'bot', menu);
    } finally {
        busy = false;
        input.focus();
    }
}

function resetChat() {
    chat.replaceChildren();
    const date = document.createElement('div');
    date.className = 'chat-date';
    date.textContent = 'Today';
    chat.appendChild(date);
    addMessage(WELCOME, 'bot');
}

// One listener handles every topic button, including ones added later.
document.addEventListener('click', e => {
    const btn = e.target.closest('[data-topic]');
    if (btn) answerTopic(btn.dataset.topic);
});

form.addEventListener('submit', e => {
    e.preventDefault();
    sendText(input.value);
});

document.getElementById('clearChat').addEventListener('click', resetChat);

document.getElementById('menuButton').addEventListener('click', () => {
    const all = [...topics.values()].map(t => ({ id: t.id, title: t.title }));
    addMessage('Here is everything I can help with:', 'bot', all.length ? all : menu);
});

resetChat();
loadTopics();