/* dashboard.js — Main dashboard functionality */

// ─── State ─────────────────────────────────────────────────────

const state = {
    ws: null,
    connected: false,
    implants: [],
    tasks: [],
    stats: {},
    credentials: [],
    pivots: [],
    listeners: [],
    config: {}
};

// ─── DOM References ───────────────────────────────────────────

const DOM = {
    stats: {
        total: document.getElementById('stat-total'),
        active: document.getElementById('stat-active'),
        tasks: document.getElementById('stat-tasks'),
        credentials: document.getElementById('stat-credentials')
    },
    implantTable: document.getElementById('implant-table-body'),
    taskTable: document.getElementById('task-table-body'),
    credentialTable: document.getElementById('credential-table-body'),
    pivotTable: document.getElementById('pivot-table-body'),
    terminal: document.getElementById('terminal'),
    logs: document.getElementById('logs')
};

// ─── WebSocket Connection ─────────────────────────────────────

function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws`;
    
    state.ws = new WebSocket(wsUrl);
    
    state.ws.onopen = function() {
        state.connected = true;
        console.log('[+] WebSocket connected');
        addLog('info', 'WebSocket connected');
    };
    
    state.ws.onmessage = function(event) {
        try {
            const data = JSON.parse(event.data);
            handleWebSocketMessage(data);
        } catch (e) {
            console.error('WebSocket message error:', e);
        }
    };
    
    state.ws.onclose = function() {
        state.connected = false;
        console.log('[-] WebSocket disconnected');
        addLog('warning', 'WebSocket disconnected, reconnecting...');
        setTimeout(connectWebSocket, 3000);
    };
    
    state.ws.onerror = function(error) {
        console.error('WebSocket error:', error);
        addLog('error', 'WebSocket error: ' + error);
    };
}

function handleWebSocketMessage(data) {
    switch (data.type) {
        case 'connected':
            state.implants = data.data.implants || [];
            state.stats = data.data.stats || {};
            state.tasks = data.data.tasks || [];
            updateDashboard();
            break;
        case 'implant_added':
            addLog('info', 'Implant added: ' + data.data);
            refreshData();
            break;
        case 'task_added':
            addLog('info', 'Task added: ' + data.data);
            refreshData();
            break;
        case 'command_executed':
            addLog('info', 'Command executed on ' + data.data.implant + ': ' + data.data.command);
            refreshData();
            break;
        case 'pong':
            // Keep alive
            break;
        default:
            console.log('Unknown message type:', data.type);
    }
}

// ─── Data Fetching ────────────────────────────────────────────

async function fetchData(endpoint) {
    try {
        const response = await fetch('/api/' + endpoint);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error('Fetch error:', error);
        return null;
    }
}

async function refreshData() {
    const [implants, stats, tasks, credentials, pivots, listeners, config] = await Promise.all([
        fetchData('implants'),
        fetchData('stats'),
        fetchData('tasks'),
        fetchData('credentials'),
        fetchData('pivots'),
        fetchData('listeners'),
        fetchData('config')
    ]);
    
    if (implants) state.implants = implants;
    if (stats) state.stats = stats;
    if (tasks) state.tasks = tasks;
    if (credentials) state.credentials = credentials;
    if (pivots) state.pivots = pivots;
    if (listeners) state.listeners = listeners;
    if (config) state.config = config;
    
    updateDashboard();
}

// ─── Dashboard Updates ────────────────────────────────────────

function updateDashboard() {
    updateStats();
    updateImplants();
    updateTasks();
    updateCredentials();
    updatePivots();
    updateTimestamp();
}

function updateStats() {
    const s = state.stats;
    if (DOM.stats.total) DOM.stats.total.textContent = s.total_implants || 0;
    if (DOM.stats.active) DOM.stats.active.textContent = s.active_implants || 0;
    if (DOM.stats.tasks) DOM.stats.tasks.textContent = s.total_tasks || 0;
    if (DOM.stats.credentials) DOM.stats.credentials.textContent = s.total_credentials || 0;
}

function updateImplants() {
    const body = DOM.implantTable;
    if (!body) return;
    
    body.innerHTML = state.implants.map(implant => `
        <tr>
            <td><code>${implant.id ? implant.id.slice(0, 8) : 'N/A'}</code></td>
            <td>${implant.hostname || 'N/A'}</td>
            <td>${implant.username || 'N/A'}</td>
            <td>${implant.ip || 'N/A'}</td>
            <td>${implant.os || implant.platform || 'N/A'}</td>
            <td><span class="status status-${implant.status || 'lost'}">${implant.status || 'unknown'}</span></td>
            <td>
                <button class="btn btn-sm btn-primary" onclick="executeCommand('${implant.id}', 'whoami')">whoami</button>
                <button class="btn btn-sm btn-primary" onclick="executeCommand('${implant.id}', 'ipconfig')">ipconfig</button>
                <button class="btn btn-sm btn-danger" onclick="killImplant('${implant.id}')">✕</button>
            </td>
        </tr>
    `).join('');
}

function updateTasks() {
    const body = DOM.taskTable;
    if (!body) return;
    
    const tasks = state.tasks.slice(0, 20);
    body.innerHTML = tasks.map(task => `
        <tr>
            <td>${task.id || 'N/A'}</td>
            <td><code>${task.implant_id ? task.implant_id.slice(0, 8) : 'N/A'}</code></td>
            <td>${task.command || 'N/A'}</td>
            <td><span class="status status-${task.status || 'pending'}">${task.status || 'pending'}</span></td>
            <td>${task.issued ? new Date(task.issued).toLocaleTimeString() : 'N/A'}</td>
        </tr>
    `).join('');
}

function updateCredentials() {
    const body = DOM.credentialTable;
    if (!body) return;
    
    const creds = state.credentials.slice(0, 20);
    body.innerHTML = creds.map(cred => `
        <tr>
            <td>${cred.username || 'N/A'}</td>
            <td>${cred.password ? '****' : cred.hash ? '[HASH]' : 'N/A'}</td>
            <td>${cred.domain || 'N/A'}</td>
            <td><span class="badge">${cred.source || 'unknown'}</span></td>
        </tr>
    `).join('');
}

function updatePivots() {
    const body = DOM.pivotTable;
    if (!body) return;
    
    const pivots = state.pivots || [];
    body.innerHTML = pivots.map(pivot => `
        <tr>
            <td>${pivot.id || 'N/A'}</td>
            <td>${pivot.type || 'N/A'}</td>
            <td>${pivot.local_port || 'N/A'}</td>
            <td>${pivot.remote_host ? pivot.remote_host + ':' + pivot.remote_port : 'N/A'}</td>
            <td><span class="status status-${pivot.status || 'stopped'}">${pivot.status || 'stopped'}</span></td>
        </tr>
    `).join('');
}

function updateTimestamp() {
    const el = document.getElementById('timestamp');
    if (el) {
        el.textContent = 'Last updated: ' + new Date().toLocaleString();
    }
}

// ─── Actions ──────────────────────────────────────────────────

async function executeCommand(implantId, command) {
    try {
        const response = await fetch(`/api/implants/${implantId}/task`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ command: command })
        });
        const data = await response.json();
        if (data.status === 'ok') {
            addLog('info', `Command "${command}" sent to ${implantId.slice(0, 8)} (Task: ${data.task_id})`);
            refreshData();
        } else {
            addLog('error', `Failed to execute command: ${data.message}`);
        }
    } catch (e) {
        addLog('error', `Command error: ${e.message}`);
    }
}

async function killImplant(implantId) {
    if (!confirm(`Kill implant ${implantId.slice(0, 8)}?`)) return;
    
    try {
        const response = await fetch(`/api/implants/${implantId}/kill`, {
            method: 'POST'
        });
        const data = await response.json();
        if (data.status === 'ok') {
            addLog('info', `Implant ${implantId.slice(0, 8)} killed`);
            refreshData();
        } else {
            addLog('error', `Failed to kill implant: ${data.message}`);
        }
    } catch (e) {
        addLog('error', `Kill error: ${e.message}`);
    }
}

// ─── Terminal ─────────────────────────────────────────────────

function addLog(type, message) {
    const logEl = DOM.logs || document.getElementById('logs');
    if (!logEl) return;
    
    const entry = document.createElement('div');
    entry.className = `log-entry log-${type}`;
    const time = new Date().toLocaleTimeString();
    entry.innerHTML = `<span class="log-time">[${time}]</span> <span class="log-message">${message}</span>`;
    logEl.appendChild(entry);
    logEl.scrollTop = logEl.scrollHeight;
}

// ─── Terminal Input ──────────────────────────────────────────

function setupTerminalInput() {
    const input = document.getElementById('terminal-input');
    if (!input) return;
    
    input.addEventListener('keydown', function(e) {
        if (e.key === 'Enter') {
            const command = this.value.trim();
            if (command) {
                // Send command via WebSocket or API
                addLog('command', `> ${command}`);
                this.value = '';
                
                // Try to execute as a beacon command
                const match = command.match(/^(\w+)\s+(\S+)\s+(.*)$/);
                if (match) {
                    const cmd = match[1];
                    const implant = match[2];
                    const args = match[3];
                    if (cmd === 'task' || cmd === 'exec') {
                        executeCommand(implant, args);
                    }
                }
            }
        }
    });
}

// ─── Init ─────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', function() {
    // Connect WebSocket
    connectWebSocket();
    
    // Initial data load
    refreshData();
    
    // Set up auto-refresh
    setInterval(refreshData, 10000);
    
    // Set up terminal
    setupTerminalInput();
    
    // Set up command buttons
    setupCommandButtons();
    
    // Set up quick action buttons
    setupQuickActions();
    
    console.log('[+] Dashboard initialized');
});

function setupCommandButtons() {
    document.querySelectorAll('[data-command]').forEach(btn => {
        btn.addEventListener('click', function() {
            const implantId = this.dataset.implant;
            const command = this.dataset.command;
            if (implantId && command) {
                executeCommand(implantId, command);
            }
        });
    });
}

function setupQuickActions() {
    // Export data buttons
    document.querySelectorAll('[data-export]').forEach(btn => {
        btn.addEventListener('click', function() {
            const type = this.dataset.export;
            window.open(`/api/${type}`, '_blank');
        });
    });
}

// ─── Auto-complete for terminal ──────────────────────────────

const commandSuggestions = [
    'task', 'exec', 'whoami', 'ipconfig', 'systeminfo', 'netstat',
    'mimikatz', 'hashdump', 'screenshot', 'keylog', 'webcam',
    'download', 'upload', 'ps', 'kill', 'sleep', 'jitter'
];

if (typeof window !== 'undefined') {
    window.executeCommand = executeCommand;
    window.killImplant = killImplant;
    window.addLog = addLog;
    window.refreshData = refreshData;
}
