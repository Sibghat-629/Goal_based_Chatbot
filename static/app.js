const API_URL = ''; // Relative to same origin
let currentUsername = '';
let currentConversationId = null;

// DOM Elements
const loginModal = document.getElementById('login-modal');
const loginBtn = document.getElementById('login-btn');
const usernameInput = document.getElementById('username-input');
const chatMessages = document.getElementById('chat-messages');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const conversationList = document.getElementById('conversation-list');
const newChatBtn = document.getElementById('new-chat-btn');
const welcomeScreen = document.getElementById('welcome-screen');
const currentChatTitle = document.getElementById('current-chat-title');
const displayNameElem = document.getElementById('display-name');
const userInitialsElem = document.getElementById('user-initials');
const researchModeToggle = document.getElementById('research-mode');
const totalCostElem = document.getElementById('total-cost');
const totalTokensElem = document.getElementById('total-tokens');
const uploadZone = document.getElementById('upload-zone');
const fileInput = document.getElementById('file-input');
const fileList = document.getElementById('file-list');
const modelSelect = document.getElementById('model-select');

// Initialize
loginBtn.addEventListener('click', () => {
    const username = usernameInput.value.trim();
    if (username) {
        currentUsername = username;
        loginModal.classList.add('hidden');
        loadUserData();
    }
});

userInput.addEventListener('input', () => {
    userInput.style.height = 'auto';
    userInput.style.height = (userInput.scrollHeight) + 'px';
});

userInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

sendBtn.addEventListener('click', sendMessage);
newChatBtn.addEventListener('click', startNewChat);

// File Upload Logic
uploadZone.addEventListener('click', () => fileInput.click());

fileInput.addEventListener('change', async () => {
    const file = fileInput.files[0];
    if (!file) return;
    
    const formData = new FormData();
    formData.append('file', file);
    
    uploadZone.innerHTML = '<i class="fas fa-spinner fa-spin"></i><div>Syncing...</div>';
    
    try {
        const res = await fetch(`${API_URL}/upload-knowledge`, {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        
        const item = document.createElement('div');
        item.className = 'file-item';
        item.innerHTML = `<span><i class="fas fa-file-pdf"></i> ${file.name}</span> <i class="fas fa-check-circle" style="color: var(--accent);"></i>`;
        fileList.appendChild(item);
    } catch (err) {
        alert('Upload failed');
    } finally {
        uploadZone.innerHTML = '<i class="fas fa-cloud-upload-alt" style="font-size: 20px; margin-bottom: 5px;"></i><div>Drop PDF to sync</div>';
    }
});

async function loadUserData() {
    displayNameElem.textContent = currentUsername;
    userInitialsElem.textContent = currentUsername[0].toUpperCase();
    
    // Register user
    await fetch(`${API_URL}/users?username=${currentUsername}`, { method: 'POST' });
    
    // Load stats
    updateStats();
    
    // Load conversations
    loadConversations();
}

async function updateStats() {
    const res = await fetch(`${API_URL}/stats/${currentUsername}`);
    const data = await res.json();
    totalCostElem.textContent = `$${data.total_cost.toFixed(4)}`;
    totalTokensElem.textContent = data.total_tokens.toLocaleString();
}

async function loadConversations() {
    const res = await fetch(`${API_URL}/conversations/${currentUsername}`);
    const convs = await res.json();
    
    conversationList.innerHTML = '';
    convs.forEach(conv => {
        const item = document.createElement('div');
        item.className = `conversation-item ${conv.conversation_id === currentConversationId ? 'active' : ''}`;
        item.innerHTML = `
            <i class="far fa-comments"></i>
            <span style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${conv.title}</span>
        `;
        item.onclick = () => loadHistory(conv.conversation_id, conv.title);
        conversationList.appendChild(item);
    });
}

function startNewChat() {
    currentConversationId = null;
    chatMessages.innerHTML = '';
    chatMessages.appendChild(welcomeScreen);
    welcomeScreen.classList.remove('hidden');
    currentChatTitle.textContent = 'New Conversation';
    loadConversations();
}

async function loadHistory(convId, title) {
    currentConversationId = convId;
    currentChatTitle.textContent = title;
    welcomeScreen.classList.add('hidden');
    chatMessages.innerHTML = '';
    
    const res = await fetch(`${API_URL}/history/${convId}`);
    const data = await res.json();
    
    data.messages.forEach(msg => {
        addMessageToUI(msg.role, msg.content);
    });
}

function addMessageToUI(role, content) {
    const div = document.createElement('div');
    div.className = `message ${role}`;
    div.innerHTML = marked.parse(content);
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return div;
}

function suggestQuery(text) {
    userInput.value = text;
    sendMessage();
}

async function sendMessage() {
    const message = userInput.value.trim();
    if (!message) return;
    
    userInput.value = '';
    userInput.style.height = 'auto';
    welcomeScreen.classList.add('hidden');
    
    addMessageToUI('user', message);
    
    const aiMessageDiv = addMessageToUI('assistant', '');
    aiMessageDiv.innerHTML = '<div class="typing"><div class="dot"></div><div class="dot"></div><div class="dot"></div></div>';
    
    try {
        const response = await fetch(`${API_URL}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                username: currentUsername,
                conversation_id: currentConversationId,
                message: message,
                research_mode: researchModeToggle.checked
            })
        });
        
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let fullContent = '';
        let firstChunk = true;
        
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            const chunk = decoder.decode(value);
            
            if (firstChunk && chunk.startsWith('CONV_ID:')) {
                const parts = chunk.split('\n');
                currentConversationId = parts[0].replace('CONV_ID:', '');
                const actualContent = parts.slice(1).join('\n');
                fullContent += actualContent;
                firstChunk = false;
                
                // Update sidebar after first interaction
                loadConversations();
            } else {
                fullContent += chunk;
            }
            
            aiMessageDiv.innerHTML = marked.parse(fullContent);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }
        
        // Update stats after message finished
        updateStats();
        
    } catch (err) {
        console.error(err);
        aiMessageDiv.innerHTML = '<span style="color: var(--danger);">Failed to get response.</span>';
    }
}
