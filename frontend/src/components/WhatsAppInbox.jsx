import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Button } from 'primereact/button';
import { InputText } from 'primereact/inputtext';
import { InputTextarea } from 'primereact/inputtextarea';
import { Dropdown } from 'primereact/dropdown';
import { Toast } from 'primereact/toast';
import {
    login, listConversations, getConversation, getMessages,
    markRead, setHandover, assignConversation, replyToConversation,
} from '../api/waInboxApi';
import './WhatsAppInbox.css';

const STATE_FILTERS = [
    { label: 'All states', value: null },
    { label: 'Questioning', value: 'WAITING_FOR_ANSWER' },
    { label: 'Choosing category', value: 'WAITING_FOR_CATEGORY' },
    { label: 'Choosing offer', value: 'WAITING_FOR_OFFER_SELECTION' },
    { label: 'Interested', value: 'INTERESTED' },
    { label: 'Sales follow-up', value: 'SALES_FOLLOWUP' },
    { label: 'Human handover', value: 'HUMAN_HANDOVER' },
    { label: 'Completed', value: 'COMPLETED' },
];

const STATE_COLORS = {
    SALES_FOLLOWUP: '#16a34a', INTERESTED: '#0ea5e9', HUMAN_HANDOVER: '#f97316',
    WAITING_FOR_ANSWER: '#6366f1', WAITING_FOR_CATEGORY: '#6366f1',
    WAITING_FOR_OFFER_SELECTION: '#6366f1', NOT_INTERESTED: '#94a3b8', COMPLETED: '#334155',
};

function stateBadge(state) {
    const color = STATE_COLORS[state] || '#64748b';
    return (
        <span className="wa-badge" style={{ backgroundColor: `${color}22`, color, border: `1px solid ${color}55` }}>
            {(state || '').replace(/_/g, ' ')}
        </span>
    );
}

function LoginGate({ onAuthed }) {
    const [username, setUsername] = useState('admin');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const submit = async () => {
        setError(''); setLoading(true);
        try {
            const res = await login(username, password);
            if (res && res.access_token) {
                localStorage.setItem('token', res.access_token);
                onAuthed();
            } else {
                setError('Login failed.');
            }
        } catch (e) {
            setError(e.message || 'Login failed.');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="wa-login-wrap">
            <div className="wa-login-card">
                <h4 className="fw-bold mb-1">WhatsApp Inbox</h4>
                <p className="text-muted mb-3" style={{ fontSize: '.85rem' }}>Sign in to view conversations</p>
                {error && <div className="alert alert-danger py-2 px-3 mb-3" style={{ fontSize: '.8rem' }}>{error}</div>}
                <label className="fw-semibold small mb-1 d-block">Username</label>
                <InputText value={username} onChange={(e) => setUsername(e.target.value)} className="w-100 mb-2" />
                <label className="fw-semibold small mb-1 d-block">Password</label>
                <InputText type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                    className="w-100 mb-3" onKeyDown={(e) => e.key === 'Enter' && submit()} />
                <Button label="Sign In" icon="pi pi-sign-in" onClick={submit} loading={loading} className="w-100" />
            </div>
        </div>
    );
}

export default function WhatsAppInbox() {
    const [authed, setAuthed] = useState(!!localStorage.getItem('token'));
    const [conversations, setConversations] = useState([]);
    const [search, setSearch] = useState('');
    const [stateFilter, setStateFilter] = useState(null);
    const [selectedId, setSelectedId] = useState(null);
    const [detail, setDetail] = useState(null);
    const [messages, setMessages] = useState([]);
    const [reply, setReply] = useState('');
    const [sending, setSending] = useState(false);
    const toast = useRef(null);
    const threadEnd = useRef(null);

    const loadConversations = useCallback(async () => {
        try {
            const res = await listConversations({
                search: search || undefined, state: stateFilter || undefined, limit: 50,
            });
            setConversations(res.data.items || []);
        } catch (e) {
            if (toast.current) toast.current.show({ severity: 'error', summary: 'Error', detail: e.message, life: 4000 });
        }
    }, [search, stateFilter]);

    const loadThread = useCallback(async (id) => {
        if (!id) return;
        try {
            const [d, m] = await Promise.all([getConversation(id), getMessages(id, { limit: 300 })]);
            setDetail(d.data);
            setMessages(m.data || []);
        } catch (e) {
            if (toast.current) toast.current.show({ severity: 'error', summary: 'Error', detail: e.message, life: 4000 });
        }
    }, []);

    // initial + polling for the list
    useEffect(() => {
        if (!authed) return;
        loadConversations();
        const t = setInterval(loadConversations, 8000);
        return () => clearInterval(t);
    }, [authed, loadConversations]);

    // load + poll the open conversation
    useEffect(() => {
        if (!authed || !selectedId) return;
        loadThread(selectedId);
        markRead(selectedId).then(loadConversations).catch(() => {});
        const t = setInterval(() => loadThread(selectedId), 8000);
        return () => clearInterval(t);
    }, [authed, selectedId, loadThread]);

    useEffect(() => {
        threadEnd.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages]);

    if (!authed) return <LoginGate onAuthed={() => setAuthed(true)} />;

    const doReply = async () => {
        if (!reply.trim() || !selectedId) return;
        setSending(true);
        try {
            await replyToConversation(selectedId, reply.trim());
            setReply('');
            await loadThread(selectedId);
            toast.current?.show({ severity: 'success', summary: 'Sent', detail: 'Reply delivered', life: 2500 });
        } catch (e) {
            toast.current?.show({ severity: 'error', summary: 'Send failed', detail: e.message, life: 5000 });
            await loadThread(selectedId);
        } finally {
            setSending(false);
        }
    };

    const toggleHandover = async () => {
        if (!detail) return;
        try {
            await setHandover(detail.id, !detail.is_human_handover);
            await loadThread(detail.id);
            await loadConversations();
        } catch (e) {
            toast.current?.show({ severity: 'error', summary: 'Error', detail: e.message, life: 4000 });
        }
    };

    const doAssign = async () => {
        if (!detail) return;
        try {
            await assignConversation(detail.id);
            await loadThread(detail.id);
        } catch (e) {
            toast.current?.show({ severity: 'error', summary: 'Error', detail: e.message, life: 4000 });
        }
    };

    return (
        <div className="wa-inbox">
            <Toast ref={toast} />

            {/* Conversation list */}
            <div className="wa-list">
                <div className="wa-list-head">
                    <span className="fw-bold">Conversations</span>
                    <Button icon="pi pi-refresh" rounded text onClick={loadConversations} tooltip="Refresh" />
                </div>
                <div className="wa-filters">
                    <span className="p-input-icon-left w-100">
                        <i className="pi pi-search" />
                        <InputText value={search} onChange={(e) => setSearch(e.target.value)}
                            placeholder="Search name or number" className="w-100 p-inputtext-sm" />
                    </span>
                    <Dropdown value={stateFilter} options={STATE_FILTERS} onChange={(e) => setStateFilter(e.value)}
                        className="w-100 mt-2 p-inputtext-sm" />
                </div>
                <div className="wa-conv-scroll">
                    {conversations.length === 0 && <div className="text-muted text-center p-4">No conversations yet.</div>}
                    {conversations.map((c) => (
                        <div key={c.id} className={`wa-conv-item ${selectedId === c.id ? 'active' : ''}`}
                            onClick={() => setSelectedId(c.id)}>
                            <div className="d-flex justify-content-between align-items-center">
                                <span className="fw-semibold">{c.display_name || c.wa_number}</span>
                                {c.unread_count > 0 && <span className="wa-unread">{c.unread_count}</span>}
                            </div>
                            <div className="wa-conv-preview">{c.last_message?.preview || '—'}</div>
                            <div className="d-flex gap-1 mt-1 align-items-center flex-wrap">
                                {stateBadge(c.state)}
                                {c.is_human_handover && <span className="wa-badge wa-badge-human">human</span>}
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {/* Conversation detail */}
            <div className="wa-detail">
                {!detail && <div className="wa-empty">Select a conversation to view messages.</div>}
                {detail && (
                    <>
                        <div className="wa-detail-head">
                            <div>
                                <div className="fw-bold">{detail.display_name || detail.wa_number}</div>
                                <div className="text-muted small">{detail.wa_number}
                                    {detail.erp_buyer_id ? ` · ERP buyer #${detail.erp_buyer_id}` : ' · new contact'}</div>
                            </div>
                            <div className="d-flex gap-2 align-items-center">
                                {stateBadge(detail.state)}
                                <Button label={detail.is_human_handover ? 'Resume bot' : 'Take over'}
                                    icon={detail.is_human_handover ? 'pi pi-android' : 'pi pi-user'} size="small"
                                    severity={detail.is_human_handover ? 'secondary' : 'warning'} outlined onClick={toggleHandover} />
                                <Button label="Assign to me" icon="pi pi-user-plus" size="small" text onClick={doAssign} />
                            </div>
                        </div>

                        <div className="wa-detail-body">
                            <div className="wa-thread">
                                {messages.map((m) => (
                                    m.msg_type === 'system' ? (
                                        <div key={m.id} className="wa-note">
                                            <i className="pi pi-exclamation-triangle me-1" />{systemNote(m.content)}
                                        </div>
                                    ) : (
                                        <div key={m.id} className={`wa-msg ${m.direction === 'out' ? 'out' : 'in'}`}>
                                            <div className={`wa-bubble ${m.status === 'FAILED' ? 'failed' : ''} ${m.msg_type}`}>
                                                {m.msg_type === 'document' && <i className="pi pi-file-pdf me-1" />}
                                                {m.content}
                                                <div className="wa-msg-meta">
                                                    {m.msg_type !== 'text' && <span className="wa-type">{m.msg_type}</span>}
                                                    {m.status && <span> · {m.status}</span>}
                                                </div>
                                            </div>
                                        </div>
                                    )
                                ))}
                                <div ref={threadEnd} />
                            </div>

                            <div className="wa-side">
                                <Panel title="Requirement">
                                    {detail.requirement ? (
                                        <ul className="wa-kv">
                                            <KV k="Machine" v={detail.requirement.machine_type} />
                                            <KV k="Model" v={detail.requirement.model} />
                                            <KV k="Width" v={detail.requirement.width} />
                                            <KV k="Year" v={fmtYear(detail.requirement)} />
                                            <KV k="Quantity" v={detail.requirement.quantity} />
                                            <KV k="Budget" v={detail.requirement.budget_max} />
                                            <KV k="Location" v={detail.requirement.location_text} />
                                        </ul>
                                    ) : <span className="text-muted small">Not captured yet.</span>}
                                </Panel>
                                <Panel title="Selection">
                                    <ul className="wa-kv">
                                        <KV k="Category" v={detail.selected_category} />
                                        <KV k="Proposal" v={detail.selected_erp_proposal_id} />
                                        <KV k="Lead" v={detail.lead_status} />
                                        <KV k="Assigned" v={detail.assigned_to} />
                                    </ul>
                                </Panel>
                                {detail.lead && (
                                    <Panel title="Lead">
                                        <div className="small">{detail.lead.requirement_summary}</div>
                                    </Panel>
                                )}
                            </div>
                        </div>

                        <div className="wa-reply">
                            <InputTextarea value={reply} onChange={(e) => setReply(e.target.value)} rows={1} autoResize
                                placeholder="Type a reply… (sends as the business on WhatsApp)"
                                className="flex-grow-1" onKeyDown={(e) => {
                                    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); doReply(); }
                                }} />
                            <Button icon="pi pi-send" onClick={doReply} loading={sending} disabled={!reply.trim()} />
                        </div>
                    </>
                )}
            </div>
        </div>
    );
}

function Panel({ title, children }) {
    return (
        <div className="wa-panel">
            <div className="wa-panel-title">{title}</div>
            <div>{children}</div>
        </div>
    );
}

function KV({ k, v }) {
    return (
        <li><span className="wa-k">{k}</span><span className="wa-v">{v !== null && v !== undefined && v !== '' ? String(v) : '—'}</span></li>
    );
}

function fmtYear(r) {
    if (!r.year_from) return null;
    return r.year_to && r.year_to !== r.year_from ? `${r.year_from}-${r.year_to}` : r.year_from;
}

function systemNote(content) {
    const c = content || '';
    if (/401|unauthorized|oauth|code.?190|authentication error/i.test(c))
        return 'Automated reply failed to send — WhatsApp access token is invalid or expired.';
    return `Automated reply failed: ${c.replace(/^\[error\]\s*/, '').split('\n')[0].slice(0, 120)}`;
}
