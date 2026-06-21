// ====== Configure API base ======
const API_BASE = "http://127.0.0.1:8000/api";

// ====== Axios instance with auth ======
const api = axios.create({ baseURL: API_BASE });

api.interceptors.request.use(cfg => {
    const token = localStorage.getItem('token');
    if (token) {
        cfg.headers.Authorization = `Bearer ${token}`;
    }
    return cfg;
});

// ====== Helper function to show/hide errors ======
function set_error(elementId, message) {
    const errorEl = document.getElementById(elementId);
    if (errorEl) {
        errorEl.innerText = message;
    }
}

// ====== Auth flows with VALIDATION ======
async function signup() {
    const emailEl = document.getElementById('email');
    const passwordEl = document.getElementById('password');
    set_error('email-error', '');
    set_error('password-error', '');
    const email = emailEl.value.trim();
    const password = passwordEl.value.trim();
    let isValid = true;

    if (!email) {
        set_error('email-error', 'Email is required.');
        isValid = false;
    } else if (!/\S+@\S+\.\S+/.test(email)) {
        set_error('email-error', 'Please enter a valid email address.');
        isValid = false;
    }
    if (!password) {
        set_error('password-error', 'Password is required.');
        isValid = false;
    } else if (password.length < 6) {
        set_error('password-error', 'Password must be at least 6 characters long.');
        isValid = false;
    }
    if (!isValid) return;

    try {
        const { data } = await api.post('/auth/signup', { email, password });
        localStorage.setItem('token', data.token);
        window.location.href = 'dashboard.html';
    } catch (error) {
        const detail = error.response?.data?.detail;
        if (detail && detail.includes("Email already registered")) {
             set_error('email-error', detail);
        } else {
            alert(`Signup failed: ${detail || error.message}`);
        }
    }
}

async function login() {
    const emailEl = document.getElementById('email');
    const passwordEl = document.getElementById('password');
    set_error('email-error', '');
    set_error('password-error', '');
    const email = emailEl.value.trim();
    const password = passwordEl.value.trim();
    
    if (!email || !password) {
        if (!email) set_error('email-error', 'Email is required.');
        if (!password) set_error('password-error', 'Password is required.');
        return;
    }
    try {
        const { data } = await api.post('/auth/login', { email, password });
        localStorage.setItem('token', data.token);
        window.location.href = 'dashboard.html';
    } catch (error) {
        set_error('password-error', 'Invalid email or password. Please try again.');
    }
}

function logout() {
    localStorage.removeItem('token');
    window.location.href = 'index.html';
}

// ====== This code runs when the page is fully loaded ======
document.addEventListener('DOMContentLoaded', () => {
    // Check if we are on the dashboard page
    if (document.getElementById('chat')) {
        initializeDashboard();
    }
    // Check if we are on the landing page
    if (document.querySelector('a[href="#features-section"]')) {
        initializeLandingPage();
    }
});

// ====== Landing Page Specific Logic ======
function initializeLandingPage() {
    const learnMoreButton = document.querySelector('a[href="#features-section"]');
    const featuresSection = document.getElementById('features-section');

    if (learnMoreButton && featuresSection) {
        learnMoreButton.addEventListener('click', function(event) {
            // Prevent the instant jump
            event.preventDefault(); 
            
            // Tell the browser to scroll smoothly to the section
            featuresSection.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        });
    }
}

// ====== Dashboard Specific Logic ======
function initializeDashboard() {
    if (!localStorage.getItem('token')) {
        window.location.href = 'login.html';
        return;
    }
    
    const chatEl = document.getElementById('chat');
    const qEl = document.getElementById('question');
    const dropArea = document.getElementById('drop');
    const imgResultEl = document.getElementById('imgResult');
    const imgFileInput = document.getElementById('imgFile');

    const sendButton = document.querySelector('button[onclick="sendText()"]');
    if (sendButton) {
        sendButton.onclick = () => sendText(qEl, chatEl);
    }
    
    const logoutButton = document.querySelector('button[onclick="logout()"]');
    if (logoutButton) {
        logoutButton.onclick = logout;
    }

    if (imgFileInput) {
        imgFileInput.onchange = (event) => {
            const file = event.target.files[0];
            if (file) doUpload(file, imgResultEl);
        };
    }

    if (qEl) {
        qEl.addEventListener('input', () => {
            qEl.style.height = 'auto';
            qEl.style.height = (qEl.scrollHeight) + 'px';
        });
        qEl.addEventListener('keydown', (event) => {
            if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                sendText(qEl, chatEl);
            }
        });
    }

    if (dropArea) {
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            dropArea.addEventListener(eventName, e => { e.preventDefault(); e.stopPropagation(); }, false);
        });
        ['dragenter', 'dragover'].forEach(eventName => {
            dropArea.addEventListener(eventName, () => dropArea.classList.add('border-medical-blue'), false);
        });
        ['dragleave', 'drop'].forEach(eventName => {
            dropArea.addEventListener(eventName, () => dropArea.classList.remove('border-medical-blue'), false);
        });
        dropArea.addEventListener('drop', e => {
            const file = e.dataTransfer.files[0];
            if (file) doUpload(file, imgResultEl);
        }, false);
    }
}

// ====== Dashboard Functions ======
function addBubble(chatEl, role, text) {
    if (!chatEl) return;
    const wrap = document.createElement('div');
    wrap.className = `chat-message flex ${role === 'user' ? 'justify-end' : 'space-x-3'}`;

    let content = '';
    if (role === 'user') {
        content = `
            <div class="bg-medical-blue text-white rounded-2xl rounded-tr-md px-4 py-3 shadow-sm max-w-lg">
                <p class="text-white">${text}</p>
            </div>`;
    } else {
        const formattedText = marked.parse(text);
        content = `
            <div class="w-8 h-8 rounded-full bg-gradient-to-br from-medical-blue to-medical-purple flex items-center justify-center mt-1 flex-shrink-0">
                <i class="fas fa-robot text-white text-xs"></i>
            </div>
            <div class="ai-bubble bg-white rounded-2xl rounded-tl-md px-4 py-3 shadow-sm border border-gray-200 max-w-lg">
                ${formattedText}
            </div>`;
    }
    wrap.innerHTML = content;
    chatEl.appendChild(wrap);
    chatEl.scrollTop = chatEl.scrollHeight;
}

async function sendText(qEl, chatEl) {
    if (!qEl || !chatEl) return;
    const question = qEl.value.trim();
    if (!question) return;

    addBubble(chatEl, 'user', question);
    qEl.value = '';
    qEl.style.height = 'auto';

    try {
        const { data } = await api.post('/chat/text', { question });
        addBubble(chatEl, 'ai', data.answer);
    } catch (error) {
        addBubble(chatEl, 'ai', `Sorry, an error occurred: ${error.response?.data?.detail || error.message}`);
    }
}

async function doUpload(file, imgResultEl) {
    if (!imgResultEl) return;
    imgResultEl.innerHTML = `<div class="p-4 rounded-lg border text-center text-gray-600">Analyzing, please wait...</div>`;

    const imageType = document.getElementById('imageType').value;
    const form = new FormData();
    form.append('file', file);
    form.append('image_type', imageType);

    try {
        const { data } = await api.post('/analyze/image', form);
        
        const details = data.details || {};
        const primaryLabel = (details.hf_top && details.hf_top.length > 0) ? details.hf_top[0].label.split(',')[0] : data.diagnosis;
        const capitalizedLabel = primaryLabel.charAt(0).toUpperCase() + primaryLabel.slice(1);
        const otherPossibilities = details.hf_top?.slice(0, 4) || [];
        const ocrText = details.hf_ocr_text;
        const hasValidOcr = ocrText && ocrText.trim() && ocrText.toLowerCase() !== 'error' && ocrText !== '***';

        const card = document.createElement('div');
        card.className = 'fade-in show p-4 rounded-lg border bg-white shadow-md mb-4';
        card.innerHTML = `
            <h3 class="font-semibold text-gray-800 mb-2">Analysis Result: ${capitalizedLabel}</h3>
            <img src="${data.image_url}" class="mt-2 mb-4 rounded-lg w-full object-contain" alt="Uploaded Image"/>
            
            ${hasValidOcr ? `
            <div class="mb-4">
                <h4 class="font-semibold text-sm text-gray-700 mb-1">Extracted Text</h4>
                <pre class="bg-gray-100 p-3 rounded text-gray-800 text-xs whitespace-pre-wrap font-mono">${ocrText}</pre>
            </div>` : ''}

            <div class="mb-4">
                <h4 class="font-semibold text-sm text-gray-700 mb-2">Detailed Classification</h4>
                <ul class="space-y-2">
                    ${otherPossibilities.map(item => `
                        <li class="flex items-center text-xs">
                            <span class="w-1/3 text-gray-600">${item.label.split(',')[0]}</span>
                            <div class="w-2/3 bg-gray-200 rounded-full h-4">
                                <div class="bg-blue-500 h-4 rounded-full text-center text-white text-xs leading-none" style="width: ${Math.round(item.score * 100)}%">
                                    ${Math.round(item.score * 100)}%
                                </div>
                            </div>
                        </li>
                    `).join('')}
                </ul>
            </div>
            <div class="mt-4 pt-3 border-t text-center text-xs text-gray-500">
                <p><i>Analysis using model ${details.hf_model || 'default'}.</i></p>
                <p class="mt-2 font-semibold text-red-700"><b>Disclaimer:</b> Educational only — not a medical diagnosis.</p>
            </div>
        `;
        
        imgResultEl.innerHTML = '';
        imgResultEl.prepend(card);

    } catch (error) {
        console.error("Analysis failed:", error);
        imgResultEl.innerHTML = `<div class="p-4 rounded-lg border bg-red-100 text-red-700"><strong>Analysis Failed:</strong> ${error.response?.data?.detail || error.message}</div>`;
    }
}


