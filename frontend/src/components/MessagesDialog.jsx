import React, { useState, useEffect, useRef } from 'react';
import { Dialog } from 'primereact/dialog';
import { Button } from 'primereact/button';
import { InputTextarea } from 'primereact/inputtextarea';
import './MessagesDialog.css';

const MOCK_MESSAGES = [
    { id: 1, sender: 'Supplier', text: 'We have reviewed your proposal and would like to proceed.', timestamp: '10:00 AM', isMe: false },
    { id: 2, sender: 'You', text: 'Great! I will send over the final contract shortly.', timestamp: '10:15 AM', isMe: true },
    { id: 3, sender: 'Supplier', text: 'Could you please confirm the delivery dates?', timestamp: '11:30 AM', isMe: false },
];

const MessagesDialog = ({ visible, onHide, proposalId }) => {
    const [messages, setMessages] = useState([]);
    const [newMessage, setNewMessage] = useState('');
    const messagesEndRef = useRef(null);

    useEffect(() => {
        if (visible) {
            // Mock fetching messages
            setMessages([...MOCK_MESSAGES]);
        }
    }, [visible, proposalId]);

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages]);

    const handleSend = () => {
        if (!newMessage.trim()) return;
        
        const newMsg = {
            id: Date.now(),
            sender: 'You',
            text: newMessage,
            timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
            isMe: true
        };
        
        setMessages([...messages, newMsg]);
        setNewMessage('');
    };

    const headerElement = (
        <div className="d-flex align-items-center gap-2">
            <div className="avatar-circle">
                <i className="pi pi-building text-white"></i>
            </div>
            <div>
                <h5 className="mb-0 fw-bold">Supplier Conversation</h5>
                <small className="text-muted">Proposal #{proposalId || 'N/A'}</small>
            </div>
        </div>
    );

    return (
        <Dialog 
            header={headerElement} 
            visible={visible} 
            style={{ width: '450px', borderRadius: '16px' }} 
            onHide={onHide}
            contentClassName="p-0 chat-dialog-content"
            headerClassName="chat-dialog-header border-bottom"
            draggable={false}
        >
            <div className="chat-container">
                <div className="chat-messages p-3">
                    {messages.map((msg) => (
                        <div key={msg.id} className={`chat-bubble-wrapper ${msg.isMe ? 'me' : 'them'}`}>
                            {!msg.isMe && <div className="chat-avatar">{msg.sender.charAt(0)}</div>}
                            <div className={`chat-bubble ${msg.isMe ? 'bubble-me' : 'bubble-them'}`}>
                                <div className="chat-text">{msg.text}</div>
                                <div className="chat-time">{msg.timestamp}</div>
                            </div>
                        </div>
                    ))}
                    <div ref={messagesEndRef} />
                </div>
                
                <div className="chat-input-area p-3 border-top bg-light">
                    <div className="d-flex gap-2 align-items-end">
                        <InputTextarea 
                            value={newMessage} 
                            onChange={(e) => setNewMessage(e.target.value)} 
                            placeholder="Type a message..." 
                            autoResize 
                            rows={1} 
                            className="flex-grow-1 chat-input"
                            onKeyDown={(e) => {
                                if (e.key === 'Enter' && !e.shiftKey) {
                                    e.preventDefault();
                                    handleSend();
                                }
                            }}
                        />
                        <Button 
                            icon="pi pi-send" 
                            rounded 
                            className="chat-send-btn" 
                            onClick={handleSend}
                            disabled={!newMessage.trim()}
                        />
                    </div>
                </div>
            </div>
        </Dialog>
    );
};

export default MessagesDialog;
