
        function safeJson(id, fallback) {
            const element = document.getElementById(id);
            if (!element) {
                return { data: fallback, backend: false };
            }
            const raw = element.textContent.trim();
            if (!raw || raw.startsWith('{{')) {
                return { data: fallback, backend: false };
            }
            try {
                return { data: JSON.parse(raw), backend: true };
            } catch (err) {
                console.warn(`Could not parse ${id}:`, err);
                return { data: fallback, backend: false };
            }
        }

        const tasksJson = safeJson('tasks-json', {
            task_1: {
                id: 'task_1',
                title: 'Sample Task',
                description: 'This page is running without the Flask backend.',
                difficulty: 'Easy',
                max_steps: 1,
                criteria: [],
                answer: 'SELECT 1;'
            }
        });

        const schemaJson = safeJson('schema-json', {
            employees: {
                columns: ['id', 'name']
            }
        });

        const TASKS_DATA = tasksJson.data;
        const SCHEMA_DATA = schemaJson.data;
        const BACKEND_AVAILABLE = tasksJson.backend && schemaJson.backend;
        const taskIds = Object.keys(TASKS_DATA);
        
        // Improved API_BASE detection
        let API_BASE = '';
        if (!BACKEND_AVAILABLE) {
            // Fallback to localhost:7860 if we're not being served by the Flask app itself
            // Use the current hostname (127.0.0.1 or localhost) to maintain origin consistency
            const currentHost = window.location.hostname || '127.0.0.1';
            API_BASE = (window.location.port !== '7860') ? `http://${currentHost}:7860` : '';
        }

        console.log('Tasks loaded:', taskIds);
        console.log('Available tasks:', JSON.stringify(TASKS_DATA, null, 2));
        
        let currentTask = 'task_1';
        let sessionInitialized = false;
        let currentScore = 0;
        let currentStep = 0;
        let maxSteps = 5;

        function init() {
            console.log('Initializing app...');
            
            // Load saved theme
            const savedTheme = localStorage.getItem('theme') || 'dark';
            document.body.setAttribute('data-theme', savedTheme);
            const themeBtn = document.getElementById('theme-toggle-btn');
            if (themeBtn) themeBtn.innerHTML = savedTheme === 'dark' ? '🌙' : '☀️';

            document.getElementById('stat-tasks').textContent = taskIds.length;
            loadSchema();
            loadStats();
            loadHistory();
            loadLeaderboard();
            loadTask('task_1');
            console.log('App initialized with', taskIds.length, 'tasks');
        }

        function toggleTheme() {
            const body = document.body;
            const currentTheme = body.getAttribute('data-theme') || 'dark';
            const nextTheme = currentTheme === 'dark' ? 'light' : 'dark';
            body.setAttribute('data-theme', nextTheme);
            localStorage.setItem('theme', nextTheme);
            const themeBtn = document.getElementById('theme-toggle-btn');
            if (themeBtn) themeBtn.innerHTML = nextTheme === 'dark' ? '🌙' : '☀️';
        }

        function toggleMobileMenu() {
            const nav = document.getElementById('main-nav');
            if (nav) nav.classList.toggle('mobile-active');
        }

        function showTab(tabId) {
            document.querySelectorAll('.tab-pane').forEach(p => p.classList.add('hidden'));
            const target = document.getElementById(tabId + '-tab');
            if (target) target.classList.remove('hidden');
            
            document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
            const link = document.querySelector(`[onclick*="showTab('${tabId}')"]`);
            if (link) link.classList.add('active');
        }

        async function loadLeaderboard() {
            if (!ensureBackend()) return;
            try {
                const response = await fetch(`${API_BASE}/api/leaderboard`, {
                    credentials: (API_BASE === '') ? 'same-origin' : 'include'
                });
                const data = await response.json();
                const list = document.getElementById('leaderboard-list');
                if (list && data.entries) {
                    list.innerHTML = data.entries.map(e => `
                        <div class="leaderboard-item d-flex justify-content-between p-2 border-bottom">
                            <span>${e.rank}. <strong>${e.username}</strong></span>
                            <span class="text-teal">${e.xp} XP</span>
                        </div>
                    `).join('');
                }
            } catch (e) { console.error('Leaderboard load failed:', e); }
        }

        let currentTutorialStep = 0;
        let currentTutorialId = '';

        async function loadTutorial(tutorialId) {
            if (!ensureBackend()) return;
            currentTutorialId = tutorialId;
            currentTutorialStep = 0;
            try {
                const response = await fetch(`${API_BASE}/api/tutorial/${tutorialId}`);
                const data = await response.json();
                renderTutorialStep(data, 0);
                showTab('tutorials');
            } catch (e) { console.error('Tutorial load failed:', e); }
        }

        function renderTutorialStep(tutorial, stepIndex) {
            const step = tutorial.steps[stepIndex];
            const container = document.getElementById('tutorial-content');
            if (!container) return;
            container.innerHTML = `
                <div class="p-3 bg-dark-2 rounded border border-secondary">
                    <h5>${tutorial.title} - Step ${stepIndex + 1}</h5>
                    <p class="text-light">${step.instruction}</p>
                    <input type="text" id="tutorial-answer" class="form-control bg-dark text-teal mb-2" placeholder="Enter SQL...">
                    <button class="btn btn-teal btn-sm" onclick="checkTutorialStep()">Check Answer</button>
                    <div id="tutorial-feedback" class="mt-2 small"></div>
                </div>`;
        }

        async function checkTutorialStep() {
            const answer = document.getElementById('tutorial-answer').value.trim();
            const feedback = document.getElementById('tutorial-feedback');
            try {
                const response = await fetch(`${API_BASE}/api/tutorial-check`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ tutorial_id: currentTutorialId, step_index: currentTutorialStep, answer: answer })
                });
                const data = await response.json();
                if (data.correct) {
                    feedback.innerHTML = `<span class="text-green">Correct! ${data.explanation}</span>`;
                    if (!data.is_last_step) { currentTutorialStep++; setTimeout(() => loadTutorial(currentTutorialId), 1500); }
                } else { feedback.innerHTML = `<span class="text-red">Try again! Hint: ${data.explanation || 'Check syntax'}</span>`; }
            } catch (e) { console.error(e); }
        }

        async function initializeSession(taskId) {
            // Pre-check: Is the backend even up?
            try {
                const ping = await fetch(`${API_BASE}/health`, { method: 'GET' });
                if (!ping.ok) throw new Error('Backend unhealthy');
            } catch (e) {
                console.error('Backend reachability check failed:', e);
                updateSessionStatus('Backend Connection Refused');
                document.getElementById('result-output').innerHTML = 
                    '<div class="result-placeholder" style="color:var(--red); border: 1px solid var(--red); padding: 20px; border-radius: 8px;">' +
                    '<h3 style="margin-top:0">🔌 Connection Refused</h3>' +
                    '<p>The frontend cannot reach the Flask backend at <code>' + (API_BASE || window.location.origin) + '</code>.</p>' +
                    '<p><strong>How to fix:</strong><br>' +
                    '1. Open your terminal/command prompt.<br>' +
                    '2. Run: <code>python app.py</code><br>' +
                    '3. Refresh this page.</p></div>';
                return null;
            }

            const targetUrl = `${API_BASE}/reset`;
            try {
                console.log('Initializing session for:', taskId);
                const response = await fetch(targetUrl, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    credentials: 'include',
                    body: JSON.stringify({ task_id: taskId })
                });
                
                if (!response.ok) {
                    throw new Error('Failed to initialize: ' + response.status);
                }
                
                const data = await response.json();
                console.log('Session initialized:', data);
                sessionInitialized = true;
                updateSessionStatus('Session ready');
                return data;
            } catch (e) {
                console.error('Session init error:', e);
                updateSessionStatus('Session error: ' + e.message);
                return null;
            }
        }

        function updateSessionStatus(status) {
            document.getElementById('session-status').textContent = status;
        }

        function ensureBackend() {
            // If we are not on the same origin and API_BASE is just a string, 
            // we consider the backend "potentially" available via CORS.
            if (BACKEND_AVAILABLE || API_BASE !== '') return true;
            updateSessionStatus('Backend unavailable');
            document.getElementById('result-output').innerHTML = '<div class="result-placeholder" style="color:orange">Flask backend not available. Start the app and open via its server URL.</div>';
            return false;
        }

        function switchTask(taskId) {
            console.log('Switching to task:', taskId);
            currentTask = taskId;
            document.querySelectorAll('.task-tab').forEach(tab => tab.classList.remove('active'));
            // Find the button that called this function
            const buttons = document.querySelectorAll('.task-tab');
            buttons.forEach(btn => {
                if (btn.getAttribute('onclick').includes(taskId)) {
                    btn.classList.add('active');
                }
            });
            loadTask(taskId);
        }

        function clearQuery() {
            const input = document.getElementById('query-input');
            if (input) {
                input.value = '';
                input.focus();
            }
        }

        async function resetCurrentTask() {
            if (!ensureBackend()) return;

            const confirmed = confirm("Are you sure you want to reset this task? Your current query and progress will be cleared.");
            if (!confirmed) return;

            console.log('Resetting current task session:', currentTask);
            // loadTask handles UI resets, clears the query, and triggers initializeSession
            await loadTask(currentTask);
        }

        async function loadHistory() {
            // Try to load history if either backend is confirmed or we have an API_BASE
            if (!BACKEND_AVAILABLE && !API_BASE) return;
            try {
                const response = await fetch(`${API_BASE}/api/history`, {
                    method: 'GET',
                    credentials: (API_BASE === '') ? 'same-origin' : 'include'
                });
                const data = await response.json();
                const historyList = document.getElementById('history-list');
                if (historyList && data.history) {
                    if (data.history.length === 0) {
                        historyList.innerHTML = '<div class="text-muted p-3">No history yet. Run some queries!</div>';
                    } else {
                        historyList.innerHTML = data.history.map(h => `
                            <div class="history-item mb-2 p-2 border-bottom">
                                <div class="d-flex justify-content-between font-weight-bold"><span>${h.task_id}</span> <span>${(h.score * 100).toFixed(0)}%</span></div>
                                <code class="small text-teal d-block">${h.query}</code>
                            </div>
                        `).join('');
                    }
                }
            } catch (e) {
                console.error('History load failure:', e);
            }
        }

        async function loadTask(taskId) {
            currentTask = taskId;
            const task = TASKS_DATA[taskId];
            console.log('Loading task:', taskId, task);
            
            if (!task) {
                console.error('Task not found:', taskId);
                updateSessionStatus('Task not found');
                return;
            }
            
            // Invalidate current session to prevent queries being sent before backend reset
            sessionInitialized = false;
            maxSteps = task.max_steps || 5;
            document.getElementById('max-steps').textContent = maxSteps;
            document.getElementById('step-count').textContent = '0';
            document.getElementById('total-score').textContent = '0%';
            currentScore = 0;
            currentStep = 0;
            updateSessionStatus('Initializing ' + taskId + '...');

            // Always show the task metadata (the "old" information)
            const titleDisplay = document.getElementById('task-title-display');
            if (titleDisplay) titleDisplay.textContent = task.title + ' (' + task.difficulty + ')';
            const descDisplay = document.getElementById('task-description-display');
            if (descDisplay) descDisplay.textContent = task.description;
            const contextDisplay = document.getElementById('task-context-display');
            if (contextDisplay) contextDisplay.textContent = task.real_world_context || "";

            if (!BACKEND_AVAILABLE) {
                document.getElementById('query-input').value = '';
                document.getElementById('grade-section').classList.add('hidden');
                document.getElementById('result-output').innerHTML = '<div class="result-placeholder" style="color:orange">Flask backend not available. Run app.py and open the app through its server URL, not Go Live.</div>';
                return;
            }
            
            const result = await initializeSession(taskId);
            
            if (result) {
                document.getElementById('query-input').value = '';
                document.getElementById('grade-section').classList.add('hidden');
                document.getElementById('result-output').innerHTML = '<div class="result-placeholder">Write your SQL query for ' + task.title + '</div>';
                updateSessionStatus(task.difficulty + ' - Ready');
            } else {
                document.getElementById('result-output').innerHTML = '<div class="result-placeholder" style="color:red">Error loading task. Is server running?</div>';
            }
        }

        async function runQuery() {
            const query = document.getElementById('query-input').value.trim();
            if (!query) {
                alert('Please enter a query');
                return;
            }

            const outputDiv = document.getElementById('result-output');
            outputDiv.innerHTML = '<div class="spinner"></div> Executing query...';
            updateSessionStatus('Running query...');

            try {
                if (!sessionInitialized) {
                    console.log('Re-initializing session for:', currentTask);
                    const initResult = await initializeSession(currentTask);
                    if (!initResult) {
                        outputDiv.innerHTML = '<div class="result-placeholder" style="color:red">Server not responding. Is the app running?</div>';
                        return;
                    }
                }

                if (!ensureBackend()) {
                    outputDiv.innerHTML = '<div class="result-placeholder" style="color:orange">Flask backend not available. Start the server to run queries.</div>';
                    return;
                }

                const response = await fetch(`${API_BASE}/step`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    credentials: (API_BASE === '') ? 'same-origin' : 'include',
                    body: JSON.stringify({ sql_query: query })
                });
                
                if (!response.ok) {
                    throw new Error('Server error: ' + response.status);
                }
                
                const data = await response.json();
                console.log('Query result:', data);

                // Handle different response structures for reliability
                if (data.info) {
                    currentStep = data.info.steps || data.steps || 0;
                    currentScore = data.info.total_reward || data.reward || 0;
                } else {
                    currentStep = data.steps || 0;
                    currentScore = data.reward || 0;
                }
                
                document.getElementById('step-count').textContent = currentStep;
                document.getElementById('total-score').textContent = Math.round(currentScore * 100) + '%';

                if (data.error && !data.observation) {
                    outputDiv.className = 'result-box error';
                    outputDiv.textContent = 'Error: ' + data.error;
                    document.getElementById('grade-section').classList.add('hidden');
                    updateSessionStatus('Query error');
                } else {
                    outputDiv.className = 'result-box success';
                    
                    if (data.observation && data.observation.rows && data.observation.rows.length > 0) {
                        const cols = data.observation.columns;
                        let html = '<div class="table-container"><table class="result-table">';
                        html += '<thead><tr>' + cols.map(c => `<th>${c}</th>`).join('') + '</tr></thead>';
                        html += '<tbody>';
                        data.observation.rows.forEach(row => {
                            html += '<tr>' + cols.map(c => `<td>${row[c] !== null ? row[c] : '<span class="null">NULL</span>'}</td>`).join('') + '</tr>';
                        });
                        html += '</tbody></table></div>';
                        outputDiv.innerHTML = html;
                        
                        const rowsInfo = document.createElement('div');
                        rowsInfo.style.cssText = 'margin-top:12px;font-size:11px;color:var(--text3)';
                        rowsInfo.textContent = `${data.observation.row_count} rows returned in ${data.elapsed_ms}ms`;
                        outputDiv.appendChild(rowsInfo);
                        
                        if (data.observation.query_plan && data.observation.query_plan.length > 0) {
                            const planBtn = document.createElement('button');
                            planBtn.textContent = 'View Execution Plan';
                            planBtn.className = 'btn-small-outline';
                            planBtn.onclick = () => {
                                alert("Query Plan:\n" + data.observation.query_plan.map(p => `- ${p.detail}`).join('\n'));
                            };
                            outputDiv.appendChild(planBtn);
                        }
                    } else {
                        outputDiv.textContent = '(No results)';
                    }

                    if (data.criteria_results) {
                        showGrade(data);
                    }
                    
                    if (data.done) {
                        updateSessionStatus('Task completed!');
                        loadHistory(); // Refresh history when task finishes
                    } else {
                        updateSessionStatus(`Step ${currentStep}/${maxSteps}`);
                    }
                }
            } catch (e) {
                console.error('Query error:', e);
                outputDiv.className = 'result-box error';
                outputDiv.textContent = 'Connection Error: ' + e.message + '\n\nIs the Flask server running?';
                updateSessionStatus('Connection error');
            }
        }

        function showGrade(data) {
            const gradeSection = document.getElementById('grade-section');
            gradeSection.classList.remove('hidden');

            const score = Math.round((data.reward || 0) * 100);
            document.getElementById('grade-score').textContent = score + '%';
            document.getElementById('grade-fill').style.width = score + '%';

            const criteriaList = document.getElementById('criteria-list');
            criteriaList.innerHTML = (data.criteria_results || []).map(c => `
                <div class="criteria-item">
                    <div class="criteria-check ${c.passed ? 'passed' : 'failed'}">
                        ${c.passed ? '✓' : '✗'}
                    </div>
                    <span>${c.label || c.name || 'Criterion'}</span>
                </div>
            `).join('');
        }

        async function showHint() {
            if (!ensureBackend()) return;
            try {
                const response = await fetch(`${API_BASE}/api/hint/${currentTask}`);
                const data = await response.json();
                alert('Hint: ' + data.hint);
            } catch (e) {
                console.error('Failed to get hint:', e);
            }
        }

        async function showAnswer() {
            if (!ensureBackend()) return;
            try {
                const response = await fetch(`${API_BASE}/api/answer/${currentTask}`);
                const data = await response.json();
                document.getElementById('query-input').value = data.answer;
            } catch (e) {
                console.error('Failed to get answer:', e);
            }
        }

        async function askAI() {
            if (!ensureBackend()) return;
            try {
                const response = await fetch(`${API_BASE}/api/hint/${currentTask}`);
                const data = await response.json();
                const hints = data.hints;
                
                let hintHtml = '<div style="padding: 12px; background: var(--bg3); border-radius: 8px; margin-top: 12px;">';
                hintHtml += '<div style="color: var(--gold); font-weight: 600; margin-bottom: 8px;">Progressive Hints:</div>';
                
                Object.values(hints).forEach((hint, i) => {
                    hintHtml += `<div style="margin: 6px 0; padding: 8px; background: var(--bg2); border-radius: 4px; font-size: 12px;">`;
                    hintHtml += `<span style="color: var(--teal);">Hint ${i+1}:</span> ${hint}`;
                    hintHtml += '</div>';
                });
                
                hintHtml += '</div>';
                
                const outputDiv = document.getElementById('result-output');
                outputDiv.innerHTML = hintHtml;
                outputDiv.className = 'result-box';
                
            } catch (e) {
                console.error('AI hint error:', e);
            }
        }

        async function solveWithAI() {
            if (!ensureBackend()) return;
            try {
                const outputDiv = document.getElementById('result-output');
                outputDiv.innerHTML = '<div class="spinner"></div> AI is solving...';
                
                const response = await fetch(`${API_BASE}/api/ai-solve/${currentTask}`);
                const data = await response.json();
                
                let solveHtml = '<div style="padding: 12px; background: var(--bg3); border-radius: 8px;">';
                solveHtml += '<div style="color: var(--gold); font-weight: 600; margin-bottom: 12px;">🤖 AI Solution</div>';
                solveHtml += `<div style="margin-bottom: 12px;"><strong>Task:</strong> ${data.task_title}</div>`;
                solveHtml += `<div style="margin-bottom: 12px;"><strong>Expected Score:</strong> <span style="color: var(--green);">${(data.expected_score * 100).toFixed(0)}%</span></div>`;
                solveHtml += `<div style="margin-bottom: 12px; padding: 12px; background: var(--bg2); border-radius: 4px; font-family: monospace; font-size: 12px; color: var(--teal);">${data.query}</div>`;
                solveHtml += `<div style="margin-bottom: 12px; font-size: 12px; color: var(--text2);">${data.explanation}</div>`;
                solveHtml += `<button onclick="runAISolution('${data.query.replace(/'/g, "\\'")}')" style="padding: 10px 20px; background: var(--green); border: none; border-radius: 6px; color: white; cursor: pointer; font-weight: 600;">▶ Run This Solution</button>`;
                solveHtml += '</div>';
                
                outputDiv.innerHTML = solveHtml;
                outputDiv.className = 'result-box';
                
            } catch (e) {
                console.error('AI solve error:', e);
                outputDiv.innerHTML = '<div style="color: var(--red);">AI Error: ' + e.message + '</div>';
            }
        }

        function runAISolution(query) {
            document.getElementById('query-input').value = query;
            runQuery();
        }

        async function askAIChat() {
            const input = document.getElementById('ai-chat-input');
            const output = document.getElementById('ai-chat-output');
            const message = input.value.trim();
            
            if (!message) return;
            
            output.innerHTML = '<div class="spinner"></div> AI is thinking...';
            
            try {
                const response = await fetch(`${API_BASE}/api/ai-tutor`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message: message })
                });
                const data = await response.json();
                
                let html = '<div style="color: var(--teal); font-size: 12px; white-space: pre-wrap;">' + (data.response || "I'm here to help with your SQL queries!").replace(/\n/g, '<br>') + '</div>';
                html += '<div style="margin-top: 12px; font-size: 11px; color: var(--text3);">Try these:</div>';
                html += '<div style="display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px;">';
                data.suggestions.forEach(s => {
                    html += `<button onclick="document.getElementById('ai-chat-input').value='${s}';askAIChat();" style="padding: 4px 8px; background: var(--bg2); border: 1px solid var(--border); border-radius: 4px; color: var(--text2); font-size: 11px; cursor: pointer;">${s}</button>`;
                });
                html += '</div>';
                
                output.innerHTML = html;
                input.value = '';
                
            } catch (e) {
                output.innerHTML = '<div style="color: var(--red); font-size: 12px;">Error: ' + e.message + '</div>';
            }
        }

        function loadSchema() {
            const grid = document.getElementById('schema-grid');
            grid.innerHTML = Object.entries(SCHEMA_DATA).map(([name, table]) => `
                <div class="table-card">
                    <div class="table-header">
                        <div class="table-name">${name}</div>
                    </div>
                    <div class="table-cols">
                        ${(table.columns || []).map(col => `
                            <div class="col-item">
                                <span class="col-name">${col.name}</span>
                                <span class="col-type">${col.type}</span>
                                ${col.pk ? '<span class="badge">PK</span>' : ''}
                                ${col.fk ? '<span class="badge">FK</span>' : ''}
                            </div>
                        `).join('')}
                    </div>
                </div>
            `).join('');
        }

        function loadStats() {
            if (!BACKEND_AVAILABLE) {
                document.getElementById('stat-tasks').textContent = String(taskIds.length);
                document.getElementById('stat-tables').textContent = '6';
                document.getElementById('stat-rows').textContent = '100+';
                document.getElementById('stat-revenue').textContent = '$5.8k';
                return;
            }
            fetch(`${API_BASE}/api/stats`)
                .then(r => r.json())
                .then(data => {
                    document.getElementById('stat-tasks').textContent = '20';
                    document.getElementById('stat-tables').textContent = '6';
                    document.getElementById('stat-rows').textContent = String((data.total_employees || 0) + (data.total_customers || 0) + 8);
                    document.getElementById('stat-revenue').textContent = '$' + ((data.total_revenue || 0) / 1000).toFixed(1) + 'k';
                })
                .catch(() => {
                    document.getElementById('stat-revenue').textContent = '$5.8k';
                });
        }
        
        function scrollToEditor() {
            document.getElementById('editor-section').scrollIntoView({ behavior: 'smooth' });
        }

        // AI-powered features
        async function explainQuery() {
            const query = document.getElementById('query-input').value.trim();
            if (!query) {
                alert('Please enter a query first');
                return;
            }
            
            const outputDiv = document.getElementById('result-output');
            outputDiv.innerHTML = '<div class="spinner"></div> AI is analyzing your query...';
            
            try {
                const response = await fetch(`${API_BASE}/api/explain-query`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ query: query })
                });
                const data = await response.json();
                
                let html = '<div style="padding: 16px; background: var(--bg3); border-radius: 8px;">';
                html += '<div style="color: var(--gold); font-weight: 600; margin-bottom: 12px; font-size: 14px;">🤖 AI Query Explanation</div>';
                html += '<div style="margin-bottom: 12px; padding: 8px; background: var(--bg2); border-radius: 4px; font-family: monospace; font-size: 12px; color: var(--teal);">' + data.query + '</div>';
                html += '<div style="margin-bottom: 8px; font-size: 12px;"><strong>Complexity:</strong> <span style="color: ' + (data.complexity === 'Advanced' ? 'var(--amber)' : 'var(--green)') + ';">' + data.complexity + '</span></div>';
                html += '<div style="font-size: 12px;"><strong>What this query does:</strong></div>';
                data.explanation.forEach((exp, i) => {
                    html += '<div style="margin: 6px 0; padding: 6px 8px; background: var(--bg2); border-radius: 4px; border-left: 3px solid var(--teal); font-size: 12px;">' + exp + '</div>';
                });
                html += '</div>';
                
                outputDiv.innerHTML = html;
                outputDiv.className = 'result-box';
            } catch (e) {
                outputDiv.innerHTML = '<div style="color: var(--red);">Error: ' + e.message + '</div>';
            }
        }

        async function analyzeError() {
            if (!ensureBackend()) return;
            const errorMsg = prompt('Enter the SQL error message:');
            if (!errorMsg) return;
            
            const outputDiv = document.getElementById('result-output');
            outputDiv.innerHTML = '<div class="spinner"></div> AI is analyzing error...';
            
            try {
                const response = await fetch(`${API_BASE}/api/analyze-error`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ error: errorMsg })
                });
                const data = await response.json();
                
                let html = '<div style="padding: 16px; background: var(--bg3); border-radius: 8px;">';
                html += '<div style="color: var(--red); font-weight: 600; margin-bottom: 12px; font-size: 14px;">🔍 AI Error Analysis</div>';
                data.analysis.forEach(item => {
                    html += '<div style="margin-bottom: 12px; padding: 12px; background: var(--bg2); border-radius: 4px;">';
                    html += '<div style="color: var(--red); font-weight: 600; margin-bottom: 6px;">' + item.error + '</div>';
                    html += '<div style="font-size: 12px; margin-bottom: 4px;"><strong>Cause:</strong> ' + item.cause + '</div>';
                    html += '<div style="font-size: 12px; margin-bottom: 4px;"><strong>Solution:</strong> ' + item.solution + '</div>';
                    html += '<div style="font-size: 11px; color: var(--teal);"><strong>Example:</strong> ' + item.example + '</div>';
                    html += '</div>';
                });
                html += '</div>';
                
                outputDiv.innerHTML = html;
                outputDiv.className = 'result-box';
            } catch (e) {
                outputDiv.innerHTML = '<div style="color: var(--red);">Error: ' + e.message + '</div>';
            }
        }

        async function showQuerySuggestions() {
            if (!ensureBackend()) return;
            const outputDiv = document.getElementById('result-output');
            outputDiv.innerHTML = '<div class="spinner"></div> AI is generating suggestions...';
            
            try {
                const response = await fetch(`${API_BASE}/api/suggest-queries`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ table: 'all' })
                });
                const data = await response.json();
                
                let html = '<div style="padding: 16px; background: var(--bg3); border-radius: 8px;">';
                html += '<div style="color: var(--gold); font-weight: 600; margin-bottom: 12px; font-size: 14px;">💡 AI Suggested Queries</div>';
                data.suggestions.forEach((sug, i) => {
                    html += '<div style="margin-bottom: 12px; padding: 10px; background: var(--bg2); border-radius: 4px;">';
                    html += '<div style="font-size: 11px; color: var(--text3); margin-bottom: 4px;">' + sug.description + '</div>';
                    html += '<div style="font-family: monospace; font-size: 11px; color: var(--teal); margin-bottom: 6px;">' + sug.query + '</div>';
                    html += '<button onclick="document.getElementById(\'query-input\').value=\'' + sug.query.replace(/'/g, "\\'") + '\'" style="padding: 4px 8px; background: var(--green); border: none; border-radius: 4px; color: white; font-size: 10px; cursor: pointer;">Use This</button>';
                    html += '</div>';
                });
                html += '</div>';
                
                outputDiv.innerHTML = html;
                outputDiv.className = 'result-box';
            } catch (e) {
                outputDiv.innerHTML = '<div style="color: var(--red);">Error: ' + e.message + '</div>';
            }
        }

        async function optimizeQuery() {
            if (!ensureBackend()) return;
            const query = document.getElementById('query-input').value.trim();
            if (!query) {
                alert('Please enter a query first');
                return;
            }
            
            const outputDiv = document.getElementById('result-output');
            outputDiv.innerHTML = '<div class="spinner"></div> AI is optimizing your query...';
            
            try {
                const response = await fetch(`${API_BASE}/api/optimize-query`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ query: query })
                });
                const data = await response.json();
                
                let html = '<div style="padding: 16px; background: var(--bg3); border-radius: 8px;">';
                html += '<div style="color: var(--gold); font-weight: 600; margin-bottom: 12px; font-size: 14px;">⚡ AI Optimization Tips</div>';
                data.optimizations.forEach(tip => {
                    if (tip.issue !== '-') {
                        html += '<div style="margin-bottom: 10px; padding: 10px; background: var(--bg2); border-radius: 4px; border-left: 3px solid var(--amber);">';
                        html += '<div style="color: var(--amber); font-weight: 600; font-size: 12px; margin-bottom: 4px;">' + tip.issue + '</div>';
                        html += '<div style="font-size: 11px; color: var(--text3); margin-bottom: 4px;">' + tip.problem + '</div>';
                        html += '<div style="font-size: 11px; color: var(--green); margin-bottom: 4px;"><strong>Tip:</strong> ' + tip.suggestion + '</div>';
                        html += '<div style="font-size: 10px; color: var(--teal);"><strong>Example:</strong> ' + tip.example + '</div>';
                        html += '</div>';
                    }
                });
                html += '</div>';
                
                outputDiv.innerHTML = html;
                outputDiv.className = 'result-box';
            } catch (e) {
                outputDiv.innerHTML = '<div style="color: var(--red);">Error: ' + e.message + '</div>';
            }
        }

        async function showLearningPath() {
            if (!ensureBackend()) return;
            const outputDiv = document.getElementById('result-output');
            outputDiv.innerHTML = '<div class="spinner"></div> AI is building your learning path...';
            
            try {
                const response = await fetch(`${API_BASE}/api/learning-path`);
                const data = await response.json();
                
                let html = '<div style="padding: 16px; background: var(--bg3); border-radius: 8px;">';
                html += '<div style="color: var(--gold); font-weight: 600; margin-bottom: 12px; font-size: 14px;">📚 AI Learning Path</div>';
                html += '<div style="font-size: 11px; color: var(--text3); margin-bottom: 16px;">Total estimated time: ' + data.total_time + '</div>';
                data.learning_path.forEach(step => {
                    const colors = {Easy: 'var(--green)', Medium: 'var(--amber)', Hard: 'var(--red)', Expert: 'var(--purple)'};
                    html += '<div style="margin-bottom: 12px; padding: 12px; background: var(--bg2); border-radius: 4px; border-left: 4px solid ' + colors[step.difficulty] + ';">';
                    html += '<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">';
                    html += '<span style="font-weight: 600; font-size: 12px;">Step ' + step.step + ': ' + step.title + '</span>';
                    html += '<span style="font-size: 10px; padding: 2px 6px; background: ' + colors[step.difficulty] + '; border-radius: 3px; color: white;">' + step.difficulty + '</span>';
                    html += '</div>';
                    html += '<div style="font-size: 11px; color: var(--text2); margin-bottom: 6px;">' + step.description + '</div>';
                    html += '<div style="font-size: 10px; color: var(--teal);"><strong>Concepts:</strong> ' + step.concepts.join(', ') + '</div>';
                    html += '<div style="font-size: 10px; color: var(--text3); margin-top: 4px;"><strong>Time:</strong> ' + step.estimated_time + '</div>';
                    html += '<button onclick="switchTask(\'' + step.task_id + '\')" style="margin-top: 8px; padding: 4px 10px; background: var(--teal); border: none; border-radius: 4px; color: var(--bg); font-size: 10px; cursor: pointer;">Start Task</button>';
                    html += '</div>';
                });
                html += '</div>';
                
                outputDiv.innerHTML = html;
                outputDiv.className = 'result-box';
            } catch (e) {
                outputDiv.innerHTML = '<div style="color: var(--red);">Error: ' + e.message + '</div>';
            }
        }

        async function askAITutor() {
            if (!ensureBackend()) return;
            const message = prompt('Ask the AI Tutor anything about SQL:');
            if (!message) return;
            
            const outputDiv = document.getElementById('result-output');
            outputDiv.innerHTML = '<div class="spinner"></div> AI Tutor is thinking...';
            
            try {
                const response = await fetch(`${API_BASE}/api/ai-tutor`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message: message })
                });
                const data = await response.json();
                
                let html = '<div style="padding: 16px; background: var(--bg3); border-radius: 8px;">';
                html += '<div style="color: var(--teal); font-weight: 600; margin-bottom: 12px; font-size: 14px;">🤖 AI SQL Tutor</div>';
                html += '<div style="font-size: 11px; color: var(--text3); margin-bottom: 12px; padding: 8px; background: var(--bg2); border-radius: 4px;"><strong>You asked:</strong> ' + data.message + '</div>';
                data.tutor_response.forEach(res => {
                    html += '<div style="margin-bottom: 12px; padding: 12px; background: var(--bg2); border-radius: 4px;">';
                    html += '<div style="color: var(--gold); font-weight: 600; font-size: 12px; margin-bottom: 6px;">' + res.topic + '</div>';
                    html += '<div style="font-size: 11px; color: var(--text2); margin-bottom: 6px;">' + res.explanation + '</div>';
                    if (res.tips) {
                        html += '<div style="font-size: 10px;"><strong>Tips:</strong></div>';
                        res.tips.forEach(t => {
                            html += '<div style="font-size: 10px; color: var(--text3); margin-left: 8px;">• ' + t + '</div>';
                        });
                    }
                    if (res.example) {
                        html += '<div style="font-size: 10px; color: var(--teal); margin-top: 4px;"><strong>Example:</strong> ' + res.example + '</div>';
                    }
                    html += '</div>';
                });
                html += '</div>';
                
                outputDiv.innerHTML = html;
                outputDiv.className = 'result-box';
            } catch (e) {
                outputDiv.innerHTML = '<div style="color: var(--red);">Error: ' + e.message + '</div>';
            }
        }

        document.addEventListener('keydown', e => {
            if (e.ctrlKey && e.key === 'Enter') {
                runQuery();
            }
        });

        window.addEventListener('load', init);
    