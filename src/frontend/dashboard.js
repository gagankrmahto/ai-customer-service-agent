// Customer Service Agent Dashboard JavaScript
class AgentDashboard {
    constructor() {
        this.apiBase = 'http://localhost:8000';
        this.sessionId = `dashboard_${Date.now()}`;
        this.conversationId = `conversation_${Date.now()}`;
        this._ticketCreateInFlight = false;
        
        this.init();
    }

    init() {
        this.setupNavigation();
        this.loadDashboardData();
        this.setupEventListeners();
        this.checkAgentHealth();
        
        // Load initial data
        setTimeout(() => {
            this.loadTickets();
        }, 1000);
    }

    setupNavigation() {
        const navLinks = document.querySelectorAll('.nav-link');
        const sections = document.querySelectorAll('.section');

        navLinks.forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                
                // Remove active class from all links
                navLinks.forEach(l => l.classList.remove('active'));
                
                // Add active class to clicked link
                e.target.closest('.nav-link').classList.add('active');
                
                // Hide all sections
                sections.forEach(section => section.classList.add('hidden'));
                
                // Show target section
                const targetSection = e.target.closest('.nav-link').dataset.section;
                document.getElementById(targetSection).classList.remove('hidden');
                
                // Load section-specific data
                this.loadSectionData(targetSection);
            });
        });

        // Initial active section
        document.getElementById('dashboard').classList.remove('hidden');
    }

    setupEventListeners() {
        // Submit handlers
        document.getElementById('ticketForm')?.addEventListener('submit', (e) => this.createTicket(e));
        document.getElementById('kbForm')?.addEventListener('submit', (e) => this.addKbArticle(e));

        this._bindChatEnterKey('chatInput', () => this.sendMainChatMessage());
        this._bindChatEnterKey('quickChatInput', () => this.sendQuickMessage());
    }

    _bindChatEnterKey(inputId, sendFn) {
        const input = document.getElementById(inputId);
        if (!input) return;

        input.addEventListener('keydown', (e) => {
            if (e.key !== 'Enter' || e.shiftKey) return;
            e.preventDefault();
            sendFn.call(this);
        });
    }

    async makeRequest(endpoint, options = {}) {
        const url = `${this.apiBase}${endpoint}`;
        const defaultOptions = {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            },
            ...options
        };

        try {
            const response = await fetch(url, defaultOptions);
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return await response.json();
        } catch (error) {
            console.error('API request failed:', error);
            this.showNotification(`API Error: ${error.message}`, 'error');
            return null;
        }
    }

    async checkAgentHealth() {
        try {
            const health = await this.makeRequest('/health');
            if (health) {
                document.getElementById('agentStatus').textContent = 'Healthy ✅';
                document.getElementById('agentStatus').style.color = '#28a745';
            } else {
                document.getElementById('agentStatus').textContent = 'Unreachable ❌';
                document.getElementById('agentStatus').style.color = '#dc3545';
            }
        } catch (error) {
            document.getElementById('agentStatus').textContent = 'Error ❌';
            document.getElementById('agentStatus').style.color = '#dc3545';
        }
    }

    async loadDashboardData() {
        await this.loadTickets();
        await this.updateStats();
    }

    async updateStats() {
        try {
            // Count open tickets
            const tickets = await this.makeRequest('/tickets');
            document.getElementById('openTicketsCount').textContent = tickets?.tickets?.length || 0;

            const kb = await this.makeRequest('/kb?limit=1');
            document.getElementById('kbArticlesCount').textContent =
                kb?.total ?? kb?.articles?.length ?? 0;
        } catch (error) {
            console.error('Failed to update stats:', error);
        }
    }

    async sendQuickMessage() {
        const input = document.getElementById('quickChatInput');
        const message = input.value.trim();
        if (!message) return;

        this.addMessage('quickChatMessages', 'user', message);
        input.value = '';

        await this.streamChatMessage('quickChatInput', 'quickChatMessages', {
            customer_name: 'Dashboard User',
            customer_email: 'dashboard@test.com',
            text: message,
            session_id: this.sessionId,
        });
    }

    async sendMainChatMessage() {
        const input = document.getElementById('chatInput');
        const message = input.value.trim();
        const customerName = document.getElementById('customerName').value || 'Customer';
        const customerEmail = document.getElementById('customerEmail').value || 'customer@example.com';
        if (!message) return;

        this.addMessage('chatMessages', 'user', message);
        input.value = '';

        await this.streamChatMessage('chatInput', 'chatMessages', {
            customer_name: customerName,
            customer_email: customerEmail,
            text: message,
            session_id: this.conversationId,
        });
    }

    setChatBusy(inputId, busy) {
        const input = document.getElementById(inputId);
        const chatInput = input?.closest('.chat-input');
        if (input) input.disabled = busy;
        if (chatInput) {
            chatInput.classList.toggle('is-busy', busy);
            chatInput.querySelectorAll('button').forEach((btn) => {
                btn.disabled = busy;
            });
        }
    }

    showAgentStatus(containerId, message) {
        const container = document.getElementById(containerId);
        if (!container) return;

        let bar = container.querySelector('.agent-status-bar');
        if (!bar) {
            bar = document.createElement('div');
            bar.className = 'agent-status-bar';
            container.appendChild(bar);
        }
        bar.innerHTML = `<i class="fas fa-spinner fa-spin"></i><span>${this.escapeHtml(message)}</span>`;
        container.scrollTop = container.scrollHeight;
    }

    hideAgentStatus(containerId) {
        const container = document.getElementById(containerId);
        container?.querySelector('.agent-status-bar')?.remove();
    }

    beginStreamingAgentMessage(containerId) {
        const container = document.getElementById(containerId);
        const messageDiv = document.createElement('div');
        messageDiv.className = 'message agent is-streaming';

        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.dataset.streamText = '';

        const timeDiv = document.createElement('div');
        timeDiv.className = 'message-time';
        timeDiv.textContent = 'Streaming…';
        contentDiv.appendChild(timeDiv);

        messageDiv.appendChild(contentDiv);
        container.appendChild(messageDiv);
        container.scrollTop = container.scrollHeight;

        return contentDiv;
    }

    appendStreamToken(contentDiv, token) {
        const timeDiv = contentDiv.querySelector('.message-time');
        if (timeDiv) timeDiv.remove();

        contentDiv.dataset.streamText = (contentDiv.dataset.streamText || '') + token;
        const textNode = contentDiv.querySelector('.stream-text') || document.createElement('span');
        textNode.className = 'stream-text';
        textNode.textContent = contentDiv.dataset.streamText;
        if (!textNode.parentElement) {
            contentDiv.insertBefore(textNode, contentDiv.firstChild);
        }

        const timeDivNew = document.createElement('div');
        timeDivNew.className = 'message-time';
        timeDivNew.textContent = 'Streaming…';
        contentDiv.appendChild(timeDivNew);

        const container = contentDiv.closest('[id$="Messages"]');
        if (container) container.scrollTop = container.scrollHeight;
    }

    finalizeStreamingAgentMessage(contentDiv, fullText) {
        const containerId = contentDiv.closest('[id$="Messages"]')?.id;
        const messageDiv = contentDiv.parentElement;
        messageDiv?.classList.remove('is-streaming');

        const time = new Date().toLocaleTimeString();
        contentDiv.innerHTML = '';

        if (window.markdownit && window.DOMPurify) {
            try {
                const md = window.markdownit();
                contentDiv.innerHTML = DOMPurify.sanitize(md.render(fullText));
            } catch (err) {
                contentDiv.textContent = fullText;
            }
        } else {
            contentDiv.textContent = fullText;
        }

        const timeDiv = document.createElement('div');
        timeDiv.className = 'message-time';
        timeDiv.textContent = time;
        contentDiv.appendChild(timeDiv);

        if (containerId) {
            const container = document.getElementById(containerId);
            if (container) container.scrollTop = container.scrollHeight;
        }
    }

    async streamChatMessage(inputId, containerId, payload) {
        this.setChatBusy(inputId, true);
        let contentDiv = null;
        let fullText = '';

        try {
            const response = await fetch(`${this.apiBase}/message/stream`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });

            if (!response.ok) {
                const errBody = await response.text();
                throw new Error(errBody || `HTTP ${response.status}`);
            }

            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            let buffer = '';

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n');
                buffer = lines.pop() || '';

                for (const line of lines) {
                    if (!line.startsWith('data: ')) continue;

                    let data;
                    try {
                        data = JSON.parse(line.slice(6));
                    } catch (e) {
                        continue;
                    }

                    if (data.event === 'status') {
                        this.showAgentStatus(containerId, data.message);
                    } else if (data.event === 'token') {
                        this.hideAgentStatus(containerId);
                        if (!contentDiv) {
                            contentDiv = this.beginStreamingAgentMessage(containerId);
                        }
                        fullText += data.content || '';
                        this.appendStreamToken(contentDiv, data.content || '');
                    } else if (data.event === 'done') {
                        fullText = data.reply || fullText;
                        if (!contentDiv) {
                            this.addMessage(containerId, 'agent', fullText);
                        } else {
                            this.finalizeStreamingAgentMessage(contentDiv, fullText);
                        }
                    } else if (data.event === 'error') {
                        throw new Error(data.message || 'Stream failed');
                    }
                }
            }

            if (!fullText && !contentDiv) {
                this.addMessage(containerId, 'agent', 'No response received from the agent.');
            }
        } catch (error) {
            console.error('Stream failed:', error);
            this.hideAgentStatus(containerId);
            if (contentDiv) {
                contentDiv.parentElement?.remove();
            }
            this.addMessage(
                containerId,
                'agent',
                `Sorry, something went wrong: ${error.message}`
            );
            this.showNotification(error.message, 'error');
        } finally {
            this.hideAgentStatus(containerId);
            this.setChatBusy(inputId, false);
        }
    }

    escapeHtml(str) {
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    addMessage(containerId, sender, message) {
        const container = document.getElementById(containerId);
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}`;

        const time = new Date().toLocaleTimeString();

        // Create content container safely
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';

        // Escape helper
        const escapeHtml = (str) => {
            return String(str)
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#39;');
        };

        // Preserve newlines by converting them to <br>
        const appendEscapedWithLinebreaks = (text) => {
            const escaped = escapeHtml(text);
            const parts = escaped.split('\n');
            parts.forEach((part, idx) => {
                const span = document.createElement('span');
                span.innerHTML = part;
                contentDiv.appendChild(span);
                if (idx < parts.length - 1) contentDiv.appendChild(document.createElement('br'));
            });
        };

        // If this is an agent message, render Markdown (sanitized) when available
        if (sender === 'agent' && typeof message === 'string' && window.markdownit && window.DOMPurify) {
            try {
                const md = window.markdownit();
                const rawHtml = md.render(message);
                const safeHtml = DOMPurify.sanitize(rawHtml);
                contentDiv.innerHTML = safeHtml;
            } catch (err) {
                // Fallback to escaped text if rendering fails
                appendEscapedWithLinebreaks(message);
            }
        } else if (typeof message === 'string') {
            appendEscapedWithLinebreaks(message);
        } else {
            // For non-string messages, stringify safely
            appendEscapedWithLinebreaks(JSON.stringify(message, null, 2));
        }

        const timeDiv = document.createElement('div');
        timeDiv.className = 'message-time';
        timeDiv.textContent = time;
        contentDiv.appendChild(timeDiv);

        messageDiv.appendChild(contentDiv);
        container.appendChild(messageDiv);
        container.scrollTop = container.scrollHeight;
    }

    showTypingIndicator(containerId) {
        const container = document.getElementById(containerId);
        const typingDiv = document.createElement('div');
        typingDiv.className = 'message agent typing-indicator';
        typingDiv.innerHTML = `
            <div class="message-content">
                <i class="fas fa-spinner fa-spin"></i> AI is typing...
                <div class="message-time">Now</div>
            </div>
        `;
        container.appendChild(typingDiv);
        container.scrollTop = container.scrollHeight;
    }

    hideTypingIndicator(containerId) {
        const typingIndicator = document.querySelector('.typing-indicator');
        if (typingIndicator) {
            typingIndicator.remove();
        }
    }

    async loadTickets() {
        try {
            const response = await this.makeRequest('/tickets');
            if (!response) return;

            const tbody = document.getElementById('ticketsTableBody');
            tbody.innerHTML = '';

            if (response.tickets && response.tickets.length > 0) {
                response.tickets.forEach(ticket => {
                    const row = document.createElement('tr');
                    const status = ticket.status || 'open';
                    const statusClass = status === 'open' ? 'badge-open' :
                                      status === 'closed' ? 'badge-closed' : 'badge-in-progress';

                    row.innerHTML = `
                        <td>#${ticket.id}</td>
                        <td>${this.escapeHtml(ticket.customer_name)}</td>
                        <td>${this.escapeHtml(ticket.subject)}</td>
                        <td><span class="badge ${statusClass}">${this.escapeHtml(status)}</span></td>
                        <td>${new Date(ticket.created_at).toLocaleDateString()}</td>
                        <td>
                            <button class="btn" style="padding: 0.5rem; font-size: 0.8rem;" onclick="dashboard.updateTicketStatus(${ticket.id}, 'closed')">
                                Close
                            </button>
                        </td>
                    `;
                    tbody.appendChild(row);
                });
            } else {
                tbody.innerHTML = '<tr><td colspan="6" class="text-center">No tickets found</td></tr>';
            }
        } catch (error) {
            console.error('Failed to load tickets:', error);
            document.getElementById('ticketsTableBody').innerHTML = 
                '<tr><td colspan="6" class="text-center">Error loading tickets</td></tr>';
        }
    }

    async createTicket(event) {
        event.preventDefault();
        if (this._ticketCreateInFlight) return;
        this._ticketCreateInFlight = true;

        const submitButton = event?.target?.querySelector('button[type=submit]');
        if (submitButton) submitButton.disabled = true;

        const formData = {
            customer_name: document.getElementById('ticketCustomerName').value,
            customer_email: document.getElementById('ticketCustomerEmail').value,
            subject: document.getElementById('ticketSubject').value,
            body: document.getElementById('ticketBody').value,
            priority: document.getElementById('ticketPriority').value
        };

        try {
            const ticketId = await this.makeTicketRequest(formData);
            if (ticketId) {
                this.showNotification(`Ticket #${ticketId} created successfully!`, 'success');
                document.getElementById('ticketForm').reset();
                this.loadTickets();
                this.updateStats();
            }
        } catch (error) {
            this.showNotification('Failed to create ticket', 'error');
        } finally {
            this._ticketCreateInFlight = false;
            if (submitButton) submitButton.disabled = false;
        }
    }

    async makeTicketRequest(ticketData) {
        const response = await this.makeRequest('/tickets', {
            method: 'POST',
            body: JSON.stringify({
                customer_name: ticketData.customer_name,
                customer_email: ticketData.customer_email,
                subject: ticketData.subject,
                body: ticketData.body,
                force_new: true,
            }),
        });

        if (response?.ticket_id) {
            return response.ticket_id;
        }

        throw new Error('Failed to create ticket');
    }

    _escapeHtml(text) {
        return String(text)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    _renderKbArticles(articles, heading) {
        const container = document.getElementById('kbSearchResults');
        if (!container) return;

        if (!articles || articles.length === 0) {
            container.innerHTML = '<p>No articles found. Try another search or add a new article.</p>';
            return;
        }

        let html = `<h4>${this._escapeHtml(heading)} (${articles.length})</h4>`;
        articles.forEach((article, index) => {
            const content = article.content || '';
            const preview =
                content.length > 220 ? `${content.substring(0, 220)}…` : content;
            const category = article.category
                ? `<span style="font-size: 0.85rem; color: #667eea; margin-left: 0.5rem;">${this._escapeHtml(article.category)}</span>`
                : '';

            html += `
                <div style="margin-bottom: 1rem; padding: 1rem; background: #f8f9fa; border-radius: 8px;">
                    <strong>${index + 1}. ${this._escapeHtml(article.title)}</strong>${category}
                    <p style="margin-top: 0.5rem; color: #666; white-space: pre-wrap;">${this._escapeHtml(preview)}</p>
                </div>
            `;
        });
        container.innerHTML = html;
    }

    async loadKnowledgeBaseArticles(limit = 50) {
        const container = document.getElementById('kbSearchResults');
        if (container) {
            container.innerHTML = '<p><i class="fas fa-spinner fa-spin"></i> Loading articles…</p>';
        }

        try {
            const response = await this.makeRequest(`/kb?limit=${limit}`);
            this._renderKbArticles(response?.articles || [], 'All articles');
        } catch (error) {
            console.error('KB load failed:', error);
            if (container) {
                container.innerHTML = '<p>Error loading knowledge base articles.</p>';
            }
        }
    }

    async searchKnowledgeBase(query = null, limit = 50) {
        const input = document.getElementById('kbSearchInput');
        const searchQuery =
            query !== null && query !== undefined ? query : input?.value ?? '';
        const trimmed = String(searchQuery).trim();

        const container = document.getElementById('kbSearchResults');
        if (container) {
            container.innerHTML = '<p><i class="fas fa-spinner fa-spin"></i> Searching…</p>';
        }

        try {
            if (!trimmed) {
                await this.loadKnowledgeBaseArticles(limit);
                return;
            }

            const response = await this.makeRequest(
                `/kb/search?q=${encodeURIComponent(trimmed)}&top_k=${limit}`
            );
            this._renderKbArticles(
                response?.results || [],
                `Results for “${trimmed}”`
            );
        } catch (error) {
            console.error('KB search failed:', error);
            if (container) {
                container.innerHTML = '<p>Error searching knowledge base.</p>';
            }
        }
    }

    async testAgentExecution() {
        const testMessage = document.getElementById('testMessage').value;
        if (!testMessage) return;

        const container = document.getElementById('executionTrace');
        container.innerHTML = '<p><i class="fas fa-spinner fa-spin"></i> Testing agent execution...</p>';

        try {
            const response = await this.makeRequest('/message', {
                method: 'POST',
                body: JSON.stringify({
                    customer_name: 'Test User',
                    customer_email: 'test@example.com',
                    text: testMessage,
                    session_id: this.sessionId
                })
            });

            if (response && response.trace) {
                let html = '<h4>Execution Trace Analysis:</h4><br>';
                
                html += '<div class="message agent"><div class="message-content">';
                html += '<strong>Agent Response:</strong><br>';
                // Render reply as sanitized Markdown if available
                try {
                    if (window.markdownit && window.DOMPurify) {
                        const mdHtml = window.markdownit().render(response.reply);
                        html += DOMPurify.sanitize(mdHtml);
                    } else {
                        // Fallback: escape newlines
                        const esc = String(response.reply)
                            .replace(/&/g, '&amp;')
                            .replace(/</g, '&lt;')
                            .replace(/>/g, '&gt;')
                            .replace(/"/g, '&quot;')
                            .replace(/'/g, '&#39;')
                            .replace(/\n/g, '<br>');
                        html += esc;
                    }
                } catch (e) {
                    html += String(response.reply).replace(/\n/g, '<br>');
                }
                html += '</div></div><br>';
                
                html += '<h5>📋 Execution Steps:</h5>';
                response.trace.forEach((step, index) => {
                    const icon = step.action === 'search_kb' ? '🔍' : 
                               step.action === 'create_ticket' ? '🎫' : 
                               step.action === 'respond' ? '💬' : '⚡';
                    
                    html += `
                        <div style="margin-bottom: 15px; padding: 15px; background: #f8f9fa; border-left: 4px solid #667eea; border-radius: 8px;">
                            <strong>${icon} Step ${index + 1}: ${step.action.toUpperCase()}</strong><br>
                            <div style="margin-top: 8px;">
                                <strong>Reason:</strong> ${step.reason}<br>
                                ${step.args ? `<strong>Arguments:</strong> ${JSON.stringify(step.args)}<br>` : ''}
                                ${step.result ? `<strong>Result:</strong> ${JSON.stringify(step.result).substring(0, 200)}...` : ''}
                            </div>
                        </div>
                    `;
                });
                
                container.innerHTML = html;
            } else {
                container.innerHTML = '<p>No execution trace available.</p>';
            }
        } catch (error) {
            container.innerHTML = '<p>Error testing agent execution.</p>';
        }
    }

    clearChat() {
        document.getElementById('chatMessages').innerHTML = `
            <div class="message agent">
                <div class="message-content">
                    🤖 Hello! I'm your AI Customer Service Agent. How can I assist you today?
                    <div class="message-time">Agent ready</div>
                </div>
            </div>
        `;
        document.getElementById('chatInput').value = '';
    }

    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 15px 20px;
            border-radius: 8px;
            color: white;
            font-weight: 600;
            z-index: 10000;
            max-width: 300px;
            animation: slideIn 0.3s ease;
        `;

        // Set background color based on type
        const colors = {
            success: '#28a745',
            error: '#dc3545',
            info: '#17a2b8',
            warning: '#ffc107'
        };
        notification.style.backgroundColor = colors[type] || colors.info;

        notification.innerHTML = `
            ${type === 'success' ? '✅' : type === 'error' ? '❌' : 'ℹ️'} ${message}
            <button onclick="this.parentElement.remove()" style="background: none; border: none; color: white; float: right; cursor: pointer;">×</button>
        `;

        document.body.appendChild(notification);

        // Auto remove after 5 seconds
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, 5000);
    }

    loadSectionData(section) {
        switch (section) {
            case 'tickets':
                this.loadTickets();
                break;
            case 'knowledge':
                this.loadKnowledgeBaseArticles(50);
                break;
            case 'analytics':
                this.checkAgentHealth();
                break;
        }
    }

    async updateTicketStatus(ticketId, newStatus) {
        try {
            const response = await this.makeRequest(`/tickets/${ticketId}`, {
                method: 'PUT',
                body: JSON.stringify({ status: newStatus }),
            });

            if (response?.updated) {
                this.showNotification(
                    `Ticket #${ticketId} marked as ${newStatus}.`,
                    'success'
                );
                await this.loadTickets();
                await this.updateStats();
            }
        } catch (error) {
            console.error('Failed to update ticket status:', error);
            this.showNotification('Failed to update ticket status', 'error');
        }
    }

    async addKbArticle(event) {
        event.preventDefault();
        
        const formData = {
            title: document.getElementById('kbTitle').value,
            content: document.getElementById('kbContent').value,
            category: document.getElementById('kbCategory').value || 'General',
            tags: document.getElementById('kbTags').value || ''
        };

        try {
            const response = await this.makeRequest('/kb', {
                method: 'POST',
                body: JSON.stringify(formData)
            });

            if (response && response.status === 'added') {
                this.showNotification(`KB article "${formData.title}" added successfully!`, 'success');
                document.getElementById('kbForm').reset();
                await this.loadKnowledgeBaseArticles(50);
                await this.updateStats();
            } else {
                this.showNotification('Failed to add KB article', 'error');
            }
        } catch (error) {
            console.error('KB article addition failed:', error);
            this.showNotification('Failed to add KB article', 'error');
        }
    }
}

// Global functions for HTML onclick handlers
let dashboard;

window.addEventListener('DOMContentLoaded', () => {
    dashboard = new AgentDashboard();
});

// Global functions for HTML onclick handlers
function sendQuickMessage() {
    dashboard.sendQuickMessage();
}

function sendMessage() {
    dashboard.sendMainChatMessage();
}

function clearChat() {
    dashboard.clearChat();
}

function createTicket(event) {
    dashboard.createTicket(event);
}

function loadTickets() {
    dashboard.loadTickets();
}

function searchKnowledgeBase() {
    dashboard.searchKnowledgeBase();
}

function loadAllKbArticles() {
    const input = document.getElementById('kbSearchInput');
    if (input) input.value = '';
    dashboard.loadKnowledgeBaseArticles(50);
}

function testAgentExecution() {
    dashboard.testAgentExecution();
}

function addKbArticle(event) {
    dashboard.addKbArticle(event);
}

// Add CSS animation for notifications
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
`;
document.head.appendChild(style);
