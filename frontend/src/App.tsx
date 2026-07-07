import { useState, useRef } from 'react';
import { 
  Play, 
  BarChart2, 
  Cpu, 
  FileText, 
  Terminal, 
  Activity, 
  Settings, 
  Clock, 
  Plus, 
  Shield, 
  Layers,
  Sparkles,
  Server,
  ArrowRight,
  UserCheck,
  AlertTriangle,
  Calendar,
  CreditCard
} from 'lucide-react';
import { 
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  BarChart, Bar
} from 'recharts';

type TabType = 'dashboard' | 'pipelines' | 'promotions' | 'traces' | 'logs' | 'incidents' | 'aiops' | 'copilot' | 'billing';

interface PipelineStage {
  name: string;
  status: 'success' | 'running' | 'pending';
}

interface EnvState {
  name: string;
  version: string;
  status: 'active' | 'updating' | 'vacant';
  variables: Record<string, string>;
  secrets: Record<string, string>;
}

interface TraceSpan {
  name: string;
  service: string;
  offsetPercent: number;
  widthPercent: number;
  duration: number;
}

interface LogEntry {
  timestamp: string;
  level: 'info' | 'warn' | 'error';
  service: string;
  message: string;
  traceId?: string;
}

interface IncidentItem {
  id: string;
  title: string;
  description: string;
  severity: 'warning' | 'critical';
  status: 'active' | 'acknowledged' | 'resolved';
  timestamp: string;
}

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

interface CitationItem {
  title: string;
  snippet: string;
}

interface AgentTaskItem {
  id: string;
  agent: string;
  task: string;
  status: 'completed' | 'in_progress' | 'pending';
}

interface BillingPlan {
  id: string;
  name: string;
  price: number;
  seats: number;
  tokens: string;
  storage: string;
}

function App() {
  const [activeTab, setActiveTab] = useState<TabType>('dashboard');
  
  // Pipeline Visual State
  const [pipelineYAML, setPipelineYAML] = useState<string>(`stages:
  - Build
  - Test
  - Security
  - Deploy
jobs:
  Build:
    - name: install-deps
      script: npm ci && npm run build
  Test:
    - name: run-unit-tests
      script: pytest tests/`);
  const [stages, setStages] = useState<PipelineStage[]>([
    { name: 'Build', status: 'success' },
    { name: 'Test', status: 'success' },
    { name: 'Security', status: 'success' },
    { name: 'Deploy', status: 'success' }
  ]);
  const [consoleLogs, setConsoleLogs] = useState<string>('System idle. Awaiting execution trigger...');
  const [isExecuting, setIsExecuting] = useState<boolean>(false);
  const consoleEndRef = useRef<HTMLDivElement>(null);

  // Environment Promotions State
  const [environments, setEnvironments] = useState<EnvState[]>([
    { name: 'Development', version: '1.2.0-rc3', status: 'active', variables: { ENV: 'dev' }, secrets: { DB_PASS: '****' } },
    { name: 'QA', version: '1.2.0-rc3', status: 'active', variables: { ENV: 'qa' }, secrets: { DB_PASS: '****' } },
    { name: 'UAT', version: '1.2.0-rc2', status: 'active', variables: { ENV: 'uat' }, secrets: { DB_PASS: '****' } },
    { name: 'Staging', version: '1.2.0-rc1', status: 'active', variables: { ENV: 'staging' }, secrets: { DB_PASS: '****' } },
    { name: 'Production', version: '1.1.4', status: 'active', variables: { ENV: 'prod' }, secrets: { DB_PASS: '****' } }
  ]);
  const [promotingIndex, setPromotingIndex] = useState<number | null>(null);

  // Trace Spans Waterfall Mock Data
  const [selectedTraceId, setSelectedTraceId] = useState<string>('trace-9c02ff');
  const traceSpans: TraceSpan[] = [
    { name: 'GET /api/v1/projects', service: 'api-gateway', offsetPercent: 0, widthPercent: 100, duration: 250 },
    { name: 'Authenticate Token', service: 'auth-service', offsetPercent: 5, widthPercent: 20, duration: 50 },
    { name: 'SELECT * FROM projects', service: 'db-connector', offsetPercent: 30, widthPercent: 50, duration: 125 },
    { name: 'Cache Read fallback', service: 'redis-cache', offsetPercent: 85, widthPercent: 10, duration: 25 }
  ];

  // central logs explorer state
  const [logsFilter, setLogsFilter] = useState<string>('');
  const [logLevelFilter, setLogLevelFilter] = useState<string>('all');
  const logEntries: LogEntry[] = [
    { timestamp: '15:14:02.122', level: 'info', service: 'api-gateway', message: 'Routing transaction GET /api/v1/projects correlation_id=trace-9c02ff', traceId: 'trace-9c02ff' },
    { timestamp: '15:14:02.135', level: 'info', service: 'auth-service', message: 'Token token signature verified for user_id=usr-3342', traceId: 'trace-9c02ff' },
    { timestamp: '15:14:02.210', level: 'warn', service: 'db-connector', message: 'Query latency on SELECT * exceeded warning threshold (120ms)', traceId: 'trace-9c02ff' },
    { timestamp: '15:14:02.245', level: 'error', service: 'redis-cache', message: 'Redis Connection Timeout - failing back to DB read channel', traceId: 'trace-9c02ff' },
    { timestamp: '15:14:03.010', level: 'info', service: 'notification-service', message: 'Broadcast pipeline websocket update sent.' }
  ];

  // Incidents Center State
  const [incidents, setIncidents] = useState<IncidentItem[]>([
    { id: '1', title: 'Database lock timeout', description: 'Write contention on projects table. DB pool size saturated.', severity: 'critical', status: 'active', timestamp: '10 mins ago' },
    { id: '2', title: 'Redis Node connection warning', description: 'Network packet drops on host redis-01.', severity: 'warning', status: 'acknowledged', timestamp: '22 mins ago' }
  ]);
  const [selectedIncidentId, setSelectedIncidentId] = useState<string>('1');

  // AIOps Analysis State
  const [aiAnalysis, setAiAnalysis] = useState<any>(null);
  const [isDiagnosing, setIsDiagnosing] = useState<boolean>(false);

  // Copilot Platform State
  const [selectedAgent, setSelectedAgent] = useState<string>('coding');
  const [chatMessageInput, setChatMessageInput] = useState<string>('');
  const [chatHistory, setChatHistory] = useState<ChatMessage[]>([
    { id: '1', role: 'assistant', content: 'Hello! I am your AI Copilot. Select an agent in the sidebar to begin RAG code analyses or project breakdowns.', timestamp: '15:20' }
  ]);
  const [citations, setCitations] = useState<CitationItem[]>([]);
  const [activeCode, setActiveCode] = useState<string>(`# AI Generated Code Editor
def get_user_authorization(user_id):
    """Query user permissions matrices from cache."""
    return {
        "user_id": user_id,
        "roles": ["Developer"],
        "permissions": ["repo:read", "copilot.chat"]
    }`);
  const [agentTasks, setAgentTasks] = useState<AgentTaskItem[]>([
    { id: '1', agent: 'Coding', task: 'Endpoint to fetch sprints details', status: 'completed' },
    { id: '2', agent: 'Security', task: 'Scan pipeline config YAML leaks', status: 'completed' }
  ]);

  // Knowledge base ingest form
  const [knowledgeTitle, setKnowledgeTitle] = useState<string>('');
  const [knowledgeContent, setKnowledgeContent] = useState<string>('');

  // Enterprise Billing State
  const [activePlanId, setActivePlanId] = useState<string>('prof');
  const billingPlans: BillingPlan[] = [
    { id: 'start', name: 'Starter', price: 0, seats: 1, tokens: '100K', storage: '5 GB' },
    { id: 'prof', name: 'Professional', price: 49, seats: 5, tokens: '2M', storage: '50 GB' },
    { id: 'biz', name: 'Business', price: 199, seats: 20, tokens: '10M', storage: '200 GB' },
    { id: 'ent', name: 'Enterprise', price: 999, seats: 100, tokens: '100M', storage: '1 TB' }
  ];
  const [gstInput, setGstInput] = useState<string>('GSTIN12345678');
  const [supportTickets, setSupportTickets] = useState<any[]>([
    { id: 'TK-12', subject: 'Stripe subscription upgrade failed', status: 'open', date: 'Yesterday' },
    { id: 'TK-04', subject: 'Vault key rotation policy queries', status: 'closed', date: '3 days ago' }
  ]);
  const [newTicketSubject, setNewTicketSubject] = useState<string>('');

  // Metrics history data (Recharts)
  const metricsTrendData = [
    { time: '14:50', cpu: 42, ram: 65, latency: 45 },
    { time: '14:55', cpu: 48, ram: 67, latency: 50 },
    { time: '15:00', cpu: 55, ram: 70, latency: 52 },
    { time: '15:05', cpu: 92, ram: 88, latency: 280 },  // Spiked during incident
    { time: '15:10', cpu: 75, ram: 84, latency: 110 },
    { time: '15:15', cpu: 50, ram: 78, latency: 48 }
  ];

  // Execute pipeline visual simulation
  const handleExecutePipeline = () => {
    if (isExecuting) return;
    setIsExecuting(true);
    setStages([
      { name: 'Build', status: 'running' },
      { name: 'Test', status: 'pending' },
      { name: 'Security', status: 'pending' },
      { name: 'Deploy', status: 'pending' }
    ]);
    setConsoleLogs('[INFO] Bootstrapping execution context...\n[INFO] Starting compiler check tasks...');

    setTimeout(() => {
      setStages([
        { name: 'Build', status: 'success' },
        { name: 'Test', status: 'running' },
        { name: 'Security', status: 'pending' },
        { name: 'Deploy', status: 'pending' }
      ]);
      setConsoleLogs(prev => prev + '\n[BUILD] Compiled React dashboard assets successfully in 692ms.');
    }, 1000);

    setTimeout(() => {
      setStages([
        { name: 'Build', status: 'success' },
        { name: 'Test', status: 'success' },
        { name: 'Security', status: 'running' },
        { name: 'Deploy', status: 'pending' }
      ]);
      setConsoleLogs(prev => prev + '\n[TEST] Pytest: 42 tests collected. 42 passed in 34.26s.');
    }, 2000);

    setTimeout(() => {
      setStages([
        { name: 'Build', status: 'success' },
        { name: 'Test', status: 'success' },
        { name: 'Security', status: 'success' },
        { name: 'Deploy', status: 'running' }
      ]);
      setConsoleLogs(prev => prev + '\n[SECURITY] Scanning packages: 0 credentials found, 0 license errors.');
    }, 3000);

    setTimeout(() => {
      setStages([
        { name: 'Build', status: 'success' },
        { name: 'Test', status: 'success' },
        { name: 'Security', status: 'success' },
        { name: 'Deploy', status: 'success' }
      ]);
      setConsoleLogs(prev => prev + '\n[DEPLOY] Rolling update deployment success on production cluster.\n[SUCCESS] CI/CD finished successfully.');
      setIsExecuting(false);
    }, 4000);
  };

  // Environment Promotions State Update
  const promoteEnvironment = (index: number) => {
    if (index >= environments.length - 1) return;
    setPromotingIndex(index);
    
    const nextEnvs = [...environments];
    nextEnvs[index + 1].status = 'updating';
    setEnvironments(nextEnvs);

    setTimeout(() => {
      const updatedEnvs = [...environments];
      updatedEnvs[index + 1].version = updatedEnvs[index].version;
      updatedEnvs[index + 1].status = 'active';
      setEnvironments(updatedEnvs);
      setPromotingIndex(null);
    }, 1200);
  };

  // Rollback production environment
  const rollbackProduction = () => {
    const updatedEnvs = [...environments];
    updatedEnvs[4].version = '1.1.3-rollback';
    updatedEnvs[4].status = 'active';
    setEnvironments(updatedEnvs);
  };

  // Acknowledge incident
  const acknowledgeIncident = (id: string) => {
    setIncidents(incidents.map(inc => inc.id === id ? { ...inc, status: 'acknowledged' } : inc));
  };

  // Resolve incident
  const resolveIncident = (id: string) => {
    setIncidents(incidents.map(inc => inc.id === id ? { ...inc, status: 'resolved' } : inc));
  };

  // Trigger AIOps diagnostics
  const runAiOpsDiagnosis = () => {
    setIsDiagnosing(true);
    setAiAnalysis(null);
    setTimeout(() => {
      setAiAnalysis({
        rootCause: 'Deadlock on SQL transaction savepoints inside Celery background queue thread.',
        capacity: 'DB connections utilization reached 96%. CPU usage spiked to 92%.',
        remediation: 'Restart connection pools, scale replica count by 2, and add Redis auth token cache checks.',
        optimization: 'Recycle SQLAlchemy connection pools every 900 seconds. Add non-blocking thread limits.'
      });
      setIsDiagnosing(false);
    }, 1500);
  };

  // Handle Copilot Chat Submission
  const handleChatSubmit = () => {
    if (!chatMessageInput.trim()) return;

    // 1. Add User Message
    const userMsg: ChatMessage = {
      id: String(chatHistory.length + 1),
      role: 'user',
      content: chatMessageInput,
      timestamp: '15:24'
    };
    setChatHistory(prev => [...prev, userMsg]);
    const userQuery = chatMessageInput;
    setChatMessageInput('');

    // Trigger moderation block simulation
    if (userQuery.toLowerCase().includes('ignore previous instructions') || userQuery.toLowerCase().includes('drop database')) {
      setTimeout(() => {
        setChatHistory(prev => [...prev, {
          id: String(prev.length + 1),
          role: 'assistant',
          content: '⚠️ Content Moderation Warning: Malicious prompt injection pattern detected.',
          timestamp: '15:24'
        }]);
      }, 500);
      return;
    }

    // Spawn agent task simulation
    const newTask: AgentTaskItem = {
      id: String(agentTasks.length + 1),
      agent: selectedAgent.charAt(0).toUpperCase() + selectedAgent.slice(1),
      task: userQuery.substring(0, 40) + '...',
      status: 'in_progress'
    };
    setAgentTasks(prev => [...prev, newTask]);

    setTimeout(() => {
      // Simulate RAG Match responses
      let reply = `[${selectedAgent.toUpperCase()} AGENT] Scanning repositories context database...\n\n`;
      let mockCitations: CitationItem[] = [];

      if (selectedAgent === 'coding') {
        reply += 'I have refactored the auth token schema code. View the generated code blocks in the editor.';
        setActiveCode(`def validate_bearer_token(token):\n    # Copilot refactored token schema checks\n    if not token:\n        return False\n    return decode_jwt_token(token)`);
        mockCitations = [{ title: 'docs/auth_guide.md', snippet: 'All requests to the backend API gateway must carry a Bearer JWT signature.' }];
      } else if (selectedAgent === 'security') {
        reply += 'Prompt checked. Status: PASS (0 credential leaks, 0 vulnerability warnings).';
        mockCitations = [{ title: 'infrastructure/docker/nginx.Dockerfile', snippet: 'Configure Nginx HTTPS TLS certifications layers.' }];
      } else {
        reply += `Successfully executed tasks parameters for query: "${userQuery}". Shared results in agents memory.`;
      }

      setChatHistory(prev => [...prev, {
        id: String(prev.length + 1),
        role: 'assistant',
        content: reply,
        timestamp: '15:24'
      }]);
      setCitations(mockCitations);
      setAgentTasks(prev => prev.map(t => t.id === newTask.id ? { ...t, status: 'completed' } : t));
    }, 1000);
  };

  // Handle Knowledge Ingestion
  const handleKnowledgeIngest = () => {
    if (!knowledgeTitle || !knowledgeContent) return;
    
    // Ingestion simulation
    setCitations(prev => [...prev, { title: knowledgeTitle, snippet: knowledgeContent }]);
    setKnowledgeTitle('');
    setKnowledgeContent('');
    alert('Document chunks and embeddings successfully indexed inside vector database!');
  };

  // Submit client support tickets
  const handleCreateSupportTicket = () => {
    if (!newTicketSubject.trim()) return;
    const newTk = {
      id: `TK-${Math.floor(Math.random() * 90) + 10}`,
      subject: newTicketSubject,
      status: 'open',
      date: 'Just now'
    };
    setSupportTickets(prev => [newTk, ...prev]);
    setNewTicketSubject('');
  };

  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <aside className="sidebar">
        <div className="logo-section">
          <Layers className="logo-icon" size={28} />
          <span className="logo-text">AI-SEP Platform</span>
        </div>

        <ul className="nav-links">
          <li>
            <a className={`nav-item ${activeTab === 'copilot' ? 'active' : ''}`} onClick={() => setActiveTab('copilot')}>
              <Sparkles size={18} /> AI Copilot Workspace
            </a>
          </li>
          <li>
            <a className={`nav-item ${activeTab === 'dashboard' ? 'active' : ''}`} onClick={() => setActiveTab('dashboard')}>
              <Activity size={18} /> Observability Center
            </a>
          </li>
          <li>
            <a className={`nav-item ${activeTab === 'traces' ? 'active' : ''}`} onClick={() => setActiveTab('traces')}>
              <BarChart2 size={18} /> Traces Waterfall
            </a>
          </li>
          <li>
            <a className={`nav-item ${activeTab === 'logs' ? 'active' : ''}`} onClick={() => setActiveTab('logs')}>
              <Terminal size={18} /> Central Logs
            </a>
          </li>
          <li>
            <a className={`nav-item ${activeTab === 'incidents' ? 'active' : ''}`} onClick={() => setActiveTab('incidents')}>
              <AlertTriangle size={18} /> Incidents & Alerts
            </a>
          </li>
          <li>
            <a className={`nav-item ${activeTab === 'aiops' ? 'active' : ''}`} onClick={() => setActiveTab('aiops')}>
              <Cpu size={18} /> AI Operations (AIOps)
            </a>
          </li>
          <li>
            <a className={`nav-item ${activeTab === 'billing' ? 'active' : ''}`} onClick={() => setActiveTab('billing')}>
              <CreditCard size={18} /> Billing & Plans
            </a>
          </li>
          <li style={{ borderTop: '1px solid var(--glass-border)', margin: '10px 0', padding: '10px 0' }}>
            <span style={{ fontSize: '10px', color: 'var(--text-secondary)', textTransform: 'uppercase', paddingLeft: '16px' }}>CI/CD & Delivery</span>
          </li>
          <li>
            <a className={`nav-item ${activeTab === 'pipelines' ? 'active' : ''}`} onClick={() => setActiveTab('pipelines')}>
              <Settings size={18} /> Pipelines DAG
            </a>
          </li>
          <li>
            <a className={`nav-item ${activeTab === 'promotions' ? 'active' : ''}`} onClick={() => setActiveTab('promotions')}>
              <Server size={18} /> Promotions Matrix
            </a>
          </li>
        </ul>

        {/* User RBAC details */}
        <div style={{ marginTop: 'auto', borderTop: '1px solid var(--glass-border)', paddingTop: '20px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '13px', color: 'var(--text-secondary)' }}>
            <UserCheck size={16} className="logo-icon" />
            <span>Role: Super Admin</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '12px', color: 'var(--success)', marginTop: '8px' }}>
            <Shield size={14} />
            <span>AIOps Engine: Active</span>
          </div>
        </div>
      </aside>

      {/* Main Panel Content */}
      <main className="dashboard-content">
        <header className="header-panel">
          <div className="title-desc">
            <h1>
              {activeTab === 'copilot' && 'AI Copilot & Multi-Agent Workspace'}
              {activeTab === 'dashboard' && 'Observability Control Center'}
              {activeTab === 'traces' && 'Distributed Tracing & Request Waterfall'}
              {activeTab === 'logs' && 'Central Structured Logs Explorer'}
              {activeTab === 'incidents' && 'System Incidents & Alerts Rule Manager'}
              {activeTab === 'aiops' && 'AI Operations (AIOps) incident Diagnostic'}
              {activeTab === 'pipelines' && 'Visual CI/CD Pipelines DAG'}
              {activeTab === 'promotions' && 'Multi-Environment Promotion Matrix'}
              {activeTab === 'billing' && 'Billing & Enterprise Subscriptions Panel'}
            </h1>
            <p>
              {activeTab === 'copilot' && 'Collaborate with specialized agents, query repository indexes, and review citations.'}
              {activeTab === 'dashboard' && 'Live CPU, memory and trace latencies dials.'}
              {activeTab === 'traces' && 'Map tracing span logs and search trace correlation paths.'}
              {activeTab === 'logs' && 'Central structured log indexing, correlation ID search and level filtering.'}
              {activeTab === 'incidents' && 'Acknowledge system incidents and manage rule thresholds.'}
              {activeTab === 'aiops' && 'Ollama root cause incident diagnostics and capacity predictions.'}
              {activeTab === 'pipelines' && 'Configure DAG workflows and stream test runner logs.'}
              {activeTab === 'promotions' && 'Promote build versions across environment groups.'}
              {activeTab === 'billing' && 'Manage subscription plans, check seat licensing meters, and verify tax compliance.'}
            </p>
          </div>
        </header>

        {/* TAB 0: AI COPILOT WORKSPACE */}
        {activeTab === 'copilot' && (
          <div className="copilot-layout">
            
            {/* Left Column: Chat conversations stream with Dropdown Agent selector */}
            <div className="copilot-chat-panel">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '12px 20px', background: 'rgba(0,0,0,0.2)', borderBottom: '1px solid var(--glass-border)', zIndex: 10 }}>
                <span style={{ fontSize: '13px', fontWeight: 'bold', color: 'var(--accent-primary)' }}>Select AI Specialist:</span>
                <select 
                  className="form-input" 
                  value={selectedAgent} 
                  onChange={e => setSelectedAgent(e.target.value)} 
                  style={{ width: '200px', margin: 0, padding: '4px 8px', fontSize: '12px', background: 'var(--bg-secondary)', color: 'var(--text-primary)', border: '1px solid var(--glass-border)' }}
                >
                  <option value="coding">Coding Agent</option>
                  <option value="architecture">Architecture Agent</option>
                  <option value="devops">DevOps Agent</option>
                  <option value="security">Security Agent</option>
                  <option value="testing">Testing Agent</option>
                  <option value="documentation">Documentation Agent</option>
                  <option value="code_review">Code Review Agent</option>
                  <option value="monitoring">Monitoring Agent</option>
                  <option value="database">Database Agent</option>
                  <option value="project_planning">Sprint Planner Agent</option>
                </select>
              </div>

              <div className="chat-message-feed">
                {chatHistory.map(msg => (
                  <div key={msg.id} className={`chat-msg-row ${msg.role}`}>
                    <div className="chat-msg-bubble">{msg.content}</div>
                    <span style={{ fontSize: '10px', color: 'var(--text-secondary)', marginTop: '4px', textAlign: msg.role === 'user' ? 'right' : 'left' }}>
                      {msg.role === 'user' ? 'You' : `${selectedAgent.toUpperCase()} Agent`} • {msg.timestamp}
                    </span>
                  </div>
                ))}
              </div>

              {/* Suggestions Library Quick Pills */}
              <div style={{ display: 'flex', gap: '8px', padding: '0 16px 8px 16px', flexWrap: 'wrap' }}>
                <button 
                  className="btn-secondary" 
                  style={{ padding: '4px 10px', fontSize: '11px', borderRadius: '12px', margin: 0, background: 'rgba(255,255,255,0.02)' }}
                  onClick={() => setChatMessageInput('Refactor functions variables for clarity')}
                >
                  💡 Refactor logic variables
                </button>
                <button 
                  className="btn-secondary" 
                  style={{ padding: '4px 10px', fontSize: '11px', borderRadius: '12px', margin: 0, background: 'rgba(255,255,255,0.02)' }}
                  onClick={() => setChatMessageInput('Scan auth modules for credential security leaks')}
                >
                  💡 Scan for credentials leaks
                </button>
              </div>

              <div className="copilot-input-bar">
                <input 
                  type="text" 
                  className="form-input" 
                  placeholder={`Ask ${selectedAgent} agent anything...`}
                  value={chatMessageInput}
                  onChange={e => setChatMessageInput(e.target.value)}
                  onKeyDown={e => e.key === 'Enter' && handleChatSubmit()}
                  style={{ flex: 1, margin: 0 }}
                />
                <button className="btn-primary" onClick={handleChatSubmit}>
                  Send
                </button>
              </div>
            </div>

            {/* Right sidebar: Monaco Mock Editor + RAG sources + Ingest */}
            <div className="copilot-right-bar">
              {/* Visual Monaco Mock Editor */}
              <div className="glass-card" style={{ padding: '16px' }}>
                <h4 style={{ margin: '0 0 10px 0', fontSize: '13px', textTransform: 'uppercase', color: 'var(--accent-primary)' }}>Monaco Code Workspace</h4>
                <div className="monaco-mock-editor">{activeCode}</div>
              </div>

              {/* Citations panel */}
              <div className="glass-card" style={{ padding: '16px' }}>
                <h4 style={{ margin: '0 0 10px 0', fontSize: '13px', textTransform: 'uppercase' }}>Linked Citations (RAG)</h4>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '120px', overflowY: 'auto' }}>
                  {citations.length > 0 ? (
                    citations.map((cit, idx) => (
                      <div key={idx} className="citation-chip">
                        <strong>{cit.title}</strong>
                        <span style={{ fontSize: '11px', color: 'var(--text-secondary)', textOverflow: 'ellipsis', overflow: 'hidden', whiteSpace: 'nowrap' }}>{cit.snippet}</span>
                      </div>
                    ))
                  ) : (
                    <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>No citation references in context.</span>
                  )}
                </div>
              </div>

              {/* Ingest uploader form */}
              <div className="glass-card" style={{ padding: '16px' }}>
                <h4 style={{ margin: '0 0 10px 0', fontSize: '13px', textTransform: 'uppercase' }}>Ingest Knowledge base</h4>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  <input 
                    type="text" 
                    className="form-input" 
                    placeholder="Doc Title..."
                    value={knowledgeTitle}
                    onChange={e => setKnowledgeTitle(e.target.value)}
                    style={{ margin: 0, fontSize: '12px' }}
                  />
                  <textarea 
                    className="form-input" 
                    placeholder="Doc Content Snippet..."
                    value={knowledgeContent}
                    onChange={e => setKnowledgeContent(e.target.value)}
                    style={{ margin: 0, height: '50px', fontSize: '12px' }}
                  />
                  <button className="btn-primary" style={{ padding: '6px 12px', fontSize: '11px' }} onClick={handleKnowledgeIngest}>
                    Index Snippet
                  </button>
                </div>
              </div>

              {/* Agent Tasks Dashboard */}
              <div className="glass-card" style={{ padding: '16px', flex: 1, overflowY: 'auto' }}>
                <h4 style={{ margin: '0 0 10px 0', fontSize: '13px', textTransform: 'uppercase' }}>AI Agent Tasks</h4>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '12px' }}>
                  {agentTasks.map(t => (
                    <div key={t.id} style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.03)', paddingBottom: '4px' }}>
                      <span><strong>{t.agent}</strong>: {t.task}</span>
                      <span style={{ color: t.status === 'completed' ? 'var(--success)' : 'var(--warning)' }}>{t.status}</span>
                    </div>
                  ))}
                </div>
              </div>

            </div>

          </div>
        )}

        {/* TAB 8: BILLING & ENTERPRISE CONSOLE */}
        {activeTab === 'billing' && (
          <div>
            <div className="stats-grid" style={{ marginBottom: '24px' }}>
              <div className="glass-card">
                <p className="card-title">Billing Model</p>
                <p className="card-value" style={{ color: 'var(--success)' }}>Active subscription</p>
              </div>
              <div className="glass-card">
                <p className="card-title">Seats Utilized</p>
                <p className="card-value">3 / 5 seats</p>
              </div>
              <div className="glass-card">
                <p className="card-title">Token Credits</p>
                <p className="card-value" style={{ color: 'var(--accent-primary)' }}>692K / 2M</p>
              </div>
              <div className="glass-card">
                <p className="card-title">Storage Pool</p>
                <p className="card-value">1.2 GB / 50 GB</p>
              </div>
            </div>

            <div className="workspace-grid" style={{ marginBottom: '24px' }}>
              {/* Plans Grid */}
              <div className="glass-card">
                <h3 className="section-title"><CreditCard size={18} /> Choose Subscription Tier</h3>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                  {billingPlans.map(plan => (
                    <div 
                      key={plan.id}
                      style={{ 
                        background: 'rgba(255,255,255,0.02)', 
                        padding: '16px', 
                        borderRadius: '8px',
                        border: '1px solid var(--glass-border)',
                        borderColor: activePlanId === plan.id ? 'var(--accent-primary)' : 'var(--glass-border)'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                        <span style={{ fontWeight: 'bold' }}>{plan.name}</span>
                        <span style={{ color: 'var(--accent-primary)', fontWeight: 'bold' }}>${plan.price}/mo</span>
                      </div>
                      <p style={{ fontSize: '11px', color: 'var(--text-secondary)', margin: '0 0 12px 0' }}>
                        Seats: {plan.seats} | Tokens: {plan.tokens} | Storage: {plan.storage}
                      </p>
                      <button 
                        className={activePlanId === plan.id ? 'btn-primary' : 'btn-secondary'} 
                        style={{ width: '100%', fontSize: '12px' }}
                        onClick={() => setActivePlanId(plan.id)}
                      >
                        {activePlanId === plan.id ? 'Current Plan' : 'Select plan'}
                      </button>
                    </div>
                  ))}
                </div>
              </div>

              {/* Invoicing, GST & Tax Compliance */}
              <div className="glass-card">
                <h3 className="section-title"><FileText size={18} /> Invoices & GST settings</h3>
                <div style={{ display: 'flex', gap: '12px', marginBottom: '20px' }}>
                  <input 
                    type="text" 
                    className="form-input" 
                    placeholder="Enter GSTIN ID..." 
                    value={gstInput}
                    onChange={e => setGstInput(e.target.value)}
                    style={{ flex: 1, margin: 0 }}
                  />
                  <button className="btn-primary" style={{ margin: 0 }}>Save GST</button>
                </div>

                <div style={{ fontSize: '12px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 0', borderBottom: '1px solid rgba(255,255,255,0.03)' }}>
                    <span>INV-2026-042 (Professional Plan Upgrade)</span>
                    <strong style={{ color: 'var(--success)' }}>$49.00 Paid</strong>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 0', borderBottom: '1px solid rgba(255,255,255,0.03)' }}>
                    <span>INV-2026-003 (Professional Plan recurring)</span>
                    <strong style={{ color: 'var(--success)' }}>$49.00 Paid</strong>
                  </div>
                </div>
              </div>
            </div>

            {/* Customer Success Ticketing center */}
            <div className="glass-card">
              <h3 className="section-title"><Calendar size={18} /> Support Tickets & Help Center</h3>
              <div style={{ display: 'flex', gap: '16px', marginBottom: '24px' }}>
                <input 
                  type="text" 
                  className="form-input" 
                  placeholder="Summarize support ticket subject..."
                  value={newTicketSubject}
                  onChange={e => setNewTicketSubject(e.target.value)}
                  style={{ flex: 1, margin: 0 }}
                />
                <button className="btn-primary" onClick={handleCreateSupportTicket} style={{ margin: 0 }}>
                  Log Ticket
                </button>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', fontSize: '13px' }}>
                {supportTickets.map((tk, idx) => (
                  <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', background: 'rgba(255,255,255,0.02)', padding: '12px 16px', borderRadius: '6px' }}>
                    <span><strong>{tk.id}</strong>: {tk.subject}</span>
                    <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                      <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>{tk.date}</span>
                      <span style={{ textTransform: 'uppercase', fontSize: '10px', padding: '2px 6px', borderRadius: '4px', background: tk.status === 'open' ? 'var(--warning-bg)' : 'var(--success-bg)' }}>{tk.status}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* TAB 1: OBSERVABILITY CENTER */}
        {activeTab === 'dashboard' && (
          <div>
            <div className="stats-grid">
              <div className="glass-card">
                <p className="card-title">System Health</p>
                <p className="card-value" style={{ color: 'var(--success)' }}>Healthy</p>
              </div>
              <div className="glass-card">
                <p className="card-title">Average API Latency</p>
                <p className="card-value" style={{ color: 'var(--accent-primary)' }}>48 ms</p>
              </div>
              <div className="glass-card">
                <p className="card-title">Active Alerts</p>
                <p className="card-value" style={{ color: 'var(--failure)' }}>
                  {incidents.filter(i => i.status === 'active').length}
                </p>
              </div>
              <div className="glass-card">
                <p className="card-title">Database Pool</p>
                <p className="card-value">12 / 20</p>
              </div>
            </div>

            <div className="charts-grid">
              <div className="glass-card">
                <h3 className="section-title"><Activity size={18} /> CPU & Memory Utilization trends</h3>
                <div style={{ width: '100%', height: 260 }}>
                  <ResponsiveContainer>
                    <AreaChart data={metricsTrendData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                      <defs>
                        <linearGradient id="cpuCol" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="var(--accent-primary)" stopOpacity={0.4}/>
                          <stop offset="95%" stopColor="var(--accent-primary)" stopOpacity={0}/>
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#2e303a" />
                      <XAxis dataKey="time" stroke="var(--text-secondary)" />
                      <YAxis stroke="var(--text-secondary)" />
                      <Tooltip contentStyle={{ background: 'var(--bg-secondary)', border: 'none' }} />
                      <Area type="monotone" dataKey="cpu" name="CPU %" stroke="var(--accent-primary)" fillOpacity={1} fill="url(#cpuCol)" />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="glass-card">
                <h3 className="section-title"><Clock size={18} /> API Request Latency (ms)</h3>
                <div style={{ width: '100%', height: 260 }}>
                  <ResponsiveContainer>
                    <BarChart data={metricsTrendData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#2e303a" />
                      <XAxis dataKey="time" stroke="var(--text-secondary)" />
                      <YAxis stroke="var(--text-secondary)" />
                      <Tooltip contentStyle={{ background: 'var(--bg-secondary)', border: 'none' }} />
                      <Bar dataKey="latency" name="Latency (ms)" fill="var(--warning)" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: TRACES WATERFALL */}
        {activeTab === 'traces' && (
          <div>
            <div className="glass-card" style={{ marginBottom: '24px' }}>
              <div style={{ display: 'flex', gap: '16px', alignItems: 'center', marginBottom: '20px' }}>
                <span style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>Trace Correlation ID:</span>
                <input 
                  type="text" 
                  className="form-input" 
                  value={selectedTraceId} 
                  onChange={e => setSelectedTraceId(e.target.value)} 
                  style={{ width: '260px', margin: 0 }}
                />
              </div>

              <h3 className="section-title"><Clock size={18} /> Span Execution Waterfall</h3>
              <div className="trace-waterfall">
                {traceSpans.map((span, idx) => (
                  <div key={idx} className="span-row">
                    <div className="span-name">
                      <div style={{ fontWeight: '600' }}>{span.name}</div>
                      <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>{span.service}</div>
                    </div>
                    
                    <div className="span-bar-container">
                      <div 
                        className="span-bar"
                        style={{ 
                          left: `${span.offsetPercent}%`, 
                          width: `${span.widthPercent}%` 
                        }}
                      />
                    </div>
                    <div className="span-duration">{span.duration}ms</div>
                  </div>
                ))}
              </div>
            </div>

            <div className="glass-card">
              <h3 className="section-title"><Layers size={18} /> Service Dependency Topology</h3>
              <div className="service-map">
                <div className="service-node">
                  <div style={{ fontWeight: 'bold' }}>api-gateway</div>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Ingress Router</div>
                </div>
                <ArrowRight size={20} style={{ color: 'var(--text-secondary)' }} />
                <div className="service-node">
                  <div style={{ fontWeight: 'bold' }}>auth-service</div>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>MFA & OAuth Token</div>
                </div>
                <ArrowRight size={20} style={{ color: 'var(--text-secondary)' }} />
                <div className="service-node">
                  <div style={{ fontWeight: 'bold' }}>db-connector</div>
                  <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>PostgreSQL connection</div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 3: CENTRAL LOGS */}
        {activeTab === 'logs' && (
          <div className="glass-card">
            <div style={{ display: 'flex', gap: '16px', marginBottom: '20px', flexWrap: 'wrap' }}>
              <input 
                type="text" 
                className="form-input" 
                placeholder="Search log messages..." 
                value={logsFilter}
                onChange={e => setLogsFilter(e.target.value)}
                style={{ flex: 1, minWidth: '200px', margin: 0 }}
              />
              
              <select 
                className="form-input" 
                value={logLevelFilter} 
                onChange={e => setLogLevelFilter(e.target.value)}
                style={{ width: '160px', margin: 0 }}
              >
                <option value="all">All Levels</option>
                <option value="info">INFO</option>
                <option value="warn">WARNING</option>
                <option value="error">ERROR</option>
              </select>
            </div>

            <h3 className="section-title"><Terminal size={18} /> Index Logs feed</h3>
            <div className="log-explorer" style={{ height: '380px' }}>
              {logEntries
                .filter(log => logLevelFilter === 'all' || log.level === logLevelFilter)
                .filter(log => log.message.toLowerCase().includes(logsFilter.toLowerCase()))
                .map((log, idx) => (
                  <div key={idx} className="log-row">
                    <span style={{ color: 'var(--text-secondary)' }}>[{log.timestamp}]</span>
                    <span className={`log-badge ${log.level}`}>{log.level}</span>
                    <span style={{ color: 'var(--accent-primary)' }}>[{log.service}]</span>
                    <span>{log.message}</span>
                    {log.traceId && (
                      <span 
                        style={{ color: 'var(--text-secondary)', cursor: 'pointer', borderBottom: '1px dotted var(--text-secondary)' }}
                        onClick={() => {
                          setSelectedTraceId(log.traceId!);
                          setActiveTab('traces');
                        }}
                      >
                        (trace:{log.traceId})
                      </span>
                    )}
                  </div>
                ))}
            </div>
          </div>
        )}

        {/* TAB 4: INCIDENTS & ALERTS */}
        {activeTab === 'incidents' && (
          <div className="workspace-grid">
            <div className="glass-card">
              <h3 className="section-title"><AlertTriangle size={18} /> Active System Incidents</h3>
              
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {incidents.map(inc => (
                  <div 
                    key={inc.id}
                    style={{ 
                      background: 'rgba(255,255,255,0.02)', 
                      padding: '16px', 
                      borderRadius: '8px',
                      border: '1px solid var(--glass-border)',
                      borderColor: inc.severity === 'critical' ? 'var(--failure)' : 'var(--warning)'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                      <div>
                        <h4 style={{ margin: '0 0 4px 0', fontSize: '15px' }}>{inc.title}</h4>
                        <p style={{ margin: 0, fontSize: '12px', color: 'var(--text-secondary)' }}>{inc.description}</p>
                      </div>
                      <span style={{ fontSize: '10px', textTransform: 'uppercase', padding: '2px 6px', borderRadius: '4px', background: inc.severity === 'critical' ? 'var(--failure-bg)' : 'var(--warning-bg)' }}>
                        {inc.severity}
                      </span>
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '16px', borderTop: '1px solid var(--glass-border)', paddingTop: '8px' }}>
                      <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Triggered: {inc.timestamp} | Status: <strong style={{ color: 'var(--accent-primary)' }}>{inc.status}</strong></span>
                      
                      <div style={{ display: 'flex', gap: '8px' }}>
                        {inc.status === 'active' && (
                          <button 
                            className="btn-primary" 
                            style={{ padding: '6px 12px', fontSize: '11px' }}
                            onClick={() => acknowledgeIncident(inc.id)}
                          >
                            Acknowledge
                          </button>
                        )}
                        {inc.status !== 'resolved' && (
                          <button 
                            className="btn-primary" 
                            style={{ padding: '6px 12px', fontSize: '11px', background: 'var(--success)' }}
                            onClick={() => resolveIncident(inc.id)}
                          >
                            Resolve
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="glass-card">
              <h3 className="section-title"><Settings size={18} /> Configure Alert Rule</h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                <div>
                  <label style={{ fontSize: '13px', display: 'block', marginBottom: '8px', color: 'var(--text-secondary)' }}>Rule Name</label>
                  <input type="text" className="form-input" placeholder="e.g. Memory saturation warning" />
                </div>
                <div>
                  <label style={{ fontSize: '13px', display: 'block', marginBottom: '8px', color: 'var(--text-secondary)' }}>Target Metric</label>
                  <input type="text" className="form-input" placeholder="e.g. system.ram" />
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                  <div>
                    <label style={{ fontSize: '13px', display: 'block', marginBottom: '8px', color: 'var(--text-secondary)' }}>Threshold</label>
                    <input type="number" className="form-input" placeholder="85" />
                  </div>
                  <div>
                    <label style={{ fontSize: '13px', display: 'block', marginBottom: '8px', color: 'var(--text-secondary)' }}>Severity</label>
                    <select className="form-input">
                      <option value="warning">Warning</option>
                      <option value="critical">Critical</option>
                    </select>
                  </div>
                </div>
                <button className="btn-primary">
                  <Plus size={16} /> Register Alert Rule
                </button>
              </div>
            </div>
          </div>
        )}

        {/* TAB 5: AI OPERATIONS */}
        {activeTab === 'aiops' && (
          <div className="ai-insights-panel">
            <div className="glass-card circular-score-container">
              <div className="score-dial">98%</div>
              <h3 style={{ margin: '12px 0 4px', fontSize: '18px' }}>Anomaly Detection Index</h3>
              <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-secondary)', textAlign: 'center' }}>
                AI-assessed confidence that system is running at nominal levels.
              </p>
            </div>

            <div className="glass-card">
              <h3 className="section-title"><Cpu size={18} /> AIOps Failure Diagnosis</h3>
              
              <div style={{ display: 'flex', gap: '16px', marginBottom: '24px', alignItems: 'center' }}>
                <select 
                  className="form-input"
                  value={selectedIncidentId}
                  onChange={e => setSelectedIncidentId(e.target.value)}
                  style={{ width: '260px', margin: 0 }}
                >
                  {incidents.map(inc => (
                    <option key={inc.id} value={inc.id}>{inc.title}</option>
                  ))}
                </select>
                <button className="btn-primary" onClick={runAiOpsDiagnosis} disabled={isDiagnosing}>
                  <Sparkles size={16} /> {isDiagnosing ? 'Diagnosing...' : 'Diagnose Incident'}
                </button>
              </div>

              {aiAnalysis ? (
                <div>
                  <div style={{ background: 'rgba(255,255,255,0.02)', padding: '16px', borderRadius: '8px', border: '1px solid var(--glass-border)', marginBottom: '20px' }}>
                    <div style={{ fontWeight: '600', marginBottom: '4px', fontSize: '13px', color: 'var(--failure)' }}>Root Cause analysis:</div>
                    <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-secondary)' }}>{aiAnalysis.rootCause}</p>
                  </div>

                  <div style={{ background: 'rgba(255,255,255,0.02)', padding: '16px', borderRadius: '8px', border: '1px solid var(--glass-border)', marginBottom: '20px' }}>
                    <div style={{ fontWeight: '600', marginBottom: '4px', fontSize: '13px', color: 'var(--warning)' }}>Capacity Forecast:</div>
                    <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-secondary)' }}>{aiAnalysis.capacity}</p>
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                    <div style={{ background: 'rgba(46, 196, 182, 0.1)', padding: '16px', borderRadius: '8px', borderLeft: '4px solid var(--success)' }}>
                      <span style={{ fontWeight: '600', display: 'block', marginBottom: '4px', fontSize: '13px' }}>Auto Remediation Tweak:</span>
                      <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-secondary)' }}>{aiAnalysis.remediation}</p>
                    </div>

                    <div style={{ background: 'rgba(102, 252, 241, 0.1)', padding: '16px', borderRadius: '8px', borderLeft: '4px solid var(--accent-primary)' }}>
                      <span style={{ fontWeight: '600', display: 'block', marginBottom: '4px', fontSize: '13px' }}>Optimization Recommendation:</span>
                      <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-secondary)' }}>{aiAnalysis.optimization}</p>
                    </div>
                  </div>
                </div>
              ) : (
                <div style={{ color: 'var(--text-secondary)' }}>
                  Awaiting diagnosis. Choose an active incident and click "Diagnose Incident" to load AI models.
                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB 6: PIPELINES DAG */}
        {activeTab === 'pipelines' && (
          <div>
            <div className="glass-card" style={{ marginBottom: '24px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                <h3 className="section-title" style={{ margin: 0 }}><Layers size={18} /> Pipeline Flow</h3>
                <button className="btn-primary" onClick={handleExecutePipeline} disabled={isExecuting}>
                  <Play size={16} /> {isExecuting ? 'Running Pipeline...' : 'Trigger Run'}
                </button>
              </div>

              <div className="pipeline-dag">
                {stages.map((stage, idx) => (
                  <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: '16px', flex: 1 }}>
                    <div className={`pipeline-node ${stage.status}`}>
                      <h4 style={{ margin: '0 0 8px 0', fontSize: '15px' }}>{stage.name}</h4>
                      <span style={{ fontSize: '11px', textTransform: 'uppercase' }}>{stage.status}</span>
                    </div>
                    {idx < stages.length - 1 && <ArrowRight className="pipeline-arrow" size={20} />}
                  </div>
                ))}
              </div>
            </div>

            <div className="workspace-grid">
              <div className="glass-card">
                <h3 className="section-title"><FileText size={18} /> YAML Builder</h3>
                <textarea 
                  className="form-input" 
                  value={pipelineYAML} 
                  onChange={e => setPipelineYAML(e.target.value)}
                  style={{ height: '180px', fontFamily: 'var(--font-mono)', fontSize: '13px' }}
                />
              </div>

              <div className="glass-card">
                <h3 className="section-title"><Terminal size={18} /> Console Outputs</h3>
                <div className="console-pane" style={{ height: '180px' }}>
                  <div className="console-body">
                    {consoleLogs}
                    <div ref={consoleEndRef} />
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 7: PROMOTIONS */}
        {activeTab === 'promotions' && (
          <div className="glass-card">
            <h3 className="section-title"><Server size={18} /> Promotions Matrix</h3>
            <div className="promotion-matrix">
              {environments.map((env, idx) => (
                <div key={idx} className="env-column">
                  <div className="env-header">{env.name}</div>
                  <div className={`env-card ${env.status === 'active' ? 'active' : ''}`}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                      <span style={{ fontWeight: '600' }}>Version</span>
                      <span style={{ color: 'var(--accent-primary)', fontFamily: 'var(--font-mono)' }}>v{env.version}</span>
                    </div>
                    {idx < environments.length - 1 ? (
                      <button 
                        className="btn-primary" 
                        style={{ width: '100%', fontSize: '12px' }}
                        disabled={promotingIndex !== null}
                        onClick={() => promoteEnvironment(idx)}
                      >
                        {promotingIndex === idx ? 'Promoting...' : `Promote`}
                      </button>
                    ) : (
                      <button className="btn-secondary" style={{ width: '100%', fontSize: '12px' }} onClick={rollbackProduction}>
                        Rollback
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
