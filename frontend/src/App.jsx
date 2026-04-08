import React, { useState, useEffect } from 'react';
import { 
  ShieldCheck, 
  Search, 
  Send, 
  Clock, 
  CheckCircle, 
  XCircle, 
  AlertTriangle,
  RefreshCw,
  BarChart3,
  User,
  History,
  Info
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

const API_BASE = 'http://localhost:8002/api';

function App() {
  const [inputText, setInputText] = useState('');
  const [author, setAuthor] = useState('Bavya');
  const [pendingItems, setPendingItems] = useState([]);
  const [historyItems, setHistoryItems] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [selectedItem, setSelectedItem] = useState(null);
  const [reviewNotes, setReviewNotes] = useState('');

  // ── Fetch Data ──
  const fetchData = async () => {
    setLoading(true);
    try {
      const [pendingRes, historyRes, statsRes] = await Promise.all([
        fetch(`${API_BASE}/pending`).then(res => res.json()),
        fetch(`${API_BASE}/content`).then(res => res.json()),
        fetch(`${API_BASE}/stats`).then(res => res.json())
      ]);
      setPendingItems(pendingRes);
      setHistoryItems(historyRes.filter(item => item.status !== 'awaiting_review'));
      setStats(statsRes);
    } catch (error) {
      console.error("Error fetching data:", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 10000); // Poll every 10s
    return () => clearInterval(interval);
  }, []);

  // ── Submit New Content ──
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!inputText.trim()) return;
    setSubmitting(true);
    try {
      const response = await fetch(`${API_BASE}/submit`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: inputText, author })
      });
      if (response.ok) {
        setInputText('');
        fetchData();
      }
    } catch (error) {
      console.error("Error submitting:", error);
    } finally {
      setSubmitting(false);
    }
  };

  // ── Submit Review Decision ──
  const handleReview = async (decision) => {
    if (!selectedItem) return;
    try {
      const response = await fetch(`${API_BASE}/review/${selectedItem.content_id}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decision, notes: reviewNotes })
      });
      if (response.ok) {
        setSelectedItem(null);
        setReviewNotes('');
        fetchData();
      }
    } catch (error) {
      console.error("Error reviewing:", error);
    }
  };

  return (
    <div className="app-container">
      {/* ── Navigation Header ── */}
      <header className="glass header">
        <div className="logo">
          <ShieldCheck className="icon-blue" size={28} />
          <h1 className="premium-gradient">Moderation Sentinel</h1>
        </div>
        <div className="user-profile">
          <span>{author}</span>
          <div className="avatar"><User size={18} /></div>
        </div>
      </header>

      <main className="dashboard-grid">
        {/* ── Sidebar Stats ── */}
        <aside className="sidebar">
          <div className="glass stats-card">
            <h3><BarChart3 size={18} /> Overview</h3>
            {stats ? (
              <div className="stats-list">
                <StatItem label="Total" value={stats.total_submissions} />
                <StatItem label="Approved" value={stats.total_published} color="var(--success)" />
                <StatItem label="Rejected" value={stats.total_rejected} color="var(--error)" />
                <StatItem label="Pending" value={stats.total_awaiting_review} color="var(--warning)" />
              </div>
            ) : <div className="loading-shimmer">Loading stats...</div>}
          </div>

          <div className="glass help-card">
            <h3><Info size={18} /> How it works</h3>
            <p>Our AI analyzes content instantly. Borderline content is routed here for manual human intervention to ensure safety.</p>
          </div>
        </aside>

        {/* ── Main Content Area ── */}
        <section className="main-content">
          {/* Submit Section */}
          <div className="glass section-card">
            <h2 className="section-title">Submit for Categorization</h2>
            <form onSubmit={handleSubmit} className="submit-form">
              <textarea 
                placeholder="Type or paste content to moderate..."
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                rows={4}
              />
              <div className="form-footer">
                <span className="char-count">{inputText.length}/5000</span>
                <button type="submit" className="primary" disabled={submitting}>
                  {submitting ? <RefreshCw className="spin" /> : <><Send size={18} /> Submit Content</>}
                </button>
              </div>
            </form>
          </div>

          {/* Pending Reviews Section */}
          <div className="glass section-card">
            <div className="section-header">
              <h2 className="section-title">Pending Human Review</h2>
              <button onClick={fetchData} className="icon-btn"><RefreshCw size={16} /></button>
            </div>
            <div className="item-list">
              <AnimatePresence>
                {pendingItems.length === 0 ? (
                  <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="empty-state">
                    <CheckCircle className="icon-green" size={48} />
                    <p>Inbox Clear! All items are moderated.</p>
                  </motion.div>
                ) : (
                  pendingItems.map(item => (
                    <motion.div 
                      key={item.content_id}
                      layout
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      exit={{ opacity: 0, scale: 0.9 }}
                      className="content-item"
                      onClick={() => setSelectedItem(item)}
                    >
                      <div className="item-header">
                        <span className="author-tag">@ {item.author}</span>
                        <span className="time-tag"><Clock size={12} /> {new Date(item.submitted_at).toLocaleTimeString()}</span>
                      </div>
                      <p className="item-text">{item.text.substring(0, 150)}{item.text.length > 150 ? '...' : ''}</p>
                      <div className="item-footer">
                        <div className="flag-reasons">
                          {item.flagged_reasons.map(r => <span key={r} className="reason-pill">{r}</span>)}
                        </div>
                        <button className="review-btn">Review Now</button>
                      </div>
                    </motion.div>
                  ))
                )}
              </AnimatePresence>
            </div>
          </div>

          {/* History Section */}
          <div className="glass section-card">
            <h2 className="section-title"><History size={20} /> Moderation History</h2>
            <div className="table-wrapper">
              <table className="history-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Content</th>
                    <th>Status</th>
                    <th>Decision</th>
                    <th>Date</th>
                  </tr>
                </thead>
                <tbody>
                  {historyItems.slice(0, 5).map(item => (
                    <tr key={item.content_id}>
                      <td className="mono">{item.content_id}</td>
                      <td className="truncate">{item.text}</td>
                      <td>
                        <StatusBadge status={item.status} />
                      </td>
                      <td>{item.review_decision || 'Auto'}</td>
                      <td>{new Date(item.submitted_at).toLocaleDateString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>
      </main>

      {/* ── Review Modal ── */}
      <AnimatePresence>
        {selectedItem && (
          <div className="modal-overlay">
            <motion.div 
              initial={{ opacity: 0, scale: 0.9, y: 20 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.9, y: 20 }}
              className="glass modal-content"
            >
              <div className="modal-header">
                <h2>Review Content Audit</h2>
                <button onClick={() => setSelectedItem(null)} className="close-btn"><XCircle /></button>
              </div>
              
              <div className="modal-body">
                <div className="review-details">
                  <label>Submitted Content</label>
                  <div className="full-text-box">{selectedItem.text}</div>
                  
                  <div className="flags-box">
                    <label><AlertTriangle className="icon-warn" size={16} /> Reasoning for Flagging</label>
                    <div className="reasons-wrap">
                      {selectedItem.flagged_reasons.map(r => <span key={r} className="reason-pill big">{r}</span>)}
                    </div>
                  </div>

                  <label>Moderator Action & Feedback</label>
                  <textarea 
                    placeholder="Enter notes for the user or internal audit..."
                    value={reviewNotes}
                    onChange={(e) => setReviewNotes(e.target.value)}
                    rows={3}
                  />
                </div>
              </div>

              <div className="modal-footer">
                <button onClick={() => handleReview('reject')} className="btn-reject"><XCircle size={18} /> Reject</button>
                <button onClick={() => handleReview('revise')} className="btn-revise"><RefreshCw size={18} /> Request Revision</button>
                <button onClick={() => handleReview('approve')} className="primary"><CheckCircle size={18} /> Approve Content</button>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      <style jsx>{`
        .app-container {
          padding: 20px;
          max-width: 1400px;
          margin: 0 auto;
          width: 100%;
        }

        .header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 15px 30px;
          margin-bottom: 25px;
        }

        .logo {
          display: flex;
          align-items: center;
          gap: 12px;
        }

        .logo h1 {
          font-size: 24px;
          font-weight: 700;
          letter-spacing: -0.5px;
        }

        .user-profile {
          display: flex;
          align-items: center;
          gap: 12px;
          color: var(--text-secondary);
        }

        .avatar {
          width: 36px;
          height: 36px;
          background: rgba(255,255,255,0.1);
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          border: 1px solid var(--glass-border);
        }

        .dashboard-grid {
          display: grid;
          grid-template-columns: 280px 1fr;
          gap: 25px;
        }

        .sidebar {
          display: flex;
          flex-direction: column;
          gap: 20px;
        }

        .stats-card, .help-card {
          padding: 20px;
        }

        .stats-card h3, .help-card h3 {
          display: flex;
          align-items: center;
          gap: 8px;
          margin-bottom: 20px;
          font-size: 16px;
          color: var(--text-secondary);
        }

        .stats-list {
          display: flex;
          flex-direction: column;
          gap: 15px;
        }

        .stat-item {
          display: flex;
          justify-content: space-between;
          align-items: baseline;
        }

        .stat-label { font-size: 14px; color: var(--text-secondary); }
        .stat-value { font-size: 24px; font-weight: 600; }

        .main-content {
          display: flex;
          flex-direction: column;
          gap: 25px;
        }

        .section-card {
          padding: 25px;
        }

        .section-title {
          font-size: 18px;
          font-weight: 600;
          margin-bottom: 20px;
          display: flex;
          align-items: center;
          gap: 10px;
        }

        .submit-form textarea {
          width: 100%;
          resize: vertical;
          margin-bottom: 12px;
          font-size: 15px;
        }

        .form-footer {
          display: flex;
          justify-content: space-between;
          align-items: center;
        }

        .char-count { color: var(--text-secondary); font-size: 12px; }

        .item-list {
          display: flex;
          flex-direction: column;
          gap: 15px;
          max-height: 500px;
          overflow-y: auto;
          padding-right: 10px;
        }

        .content-item {
          background: rgba(15, 23, 42, 0.4);
          border: 1px solid var(--glass-border);
          border-radius: 12px;
          padding: 16px;
          cursor: pointer;
          transition: transform 0.2s;
        }

        .content-item:hover {
          transform: translateY(-2px);
          border-color: var(--accent-primary);
        }

        .item-header {
          display: flex;
          justify-content: space-between;
          margin-bottom: 10px;
          font-size: 12px;
        }

        .author-tag { color: var(--accent-primary); font-weight: 500; }
        .time-tag { color: var(--text-secondary); display: flex; align-items: center; gap: 4px; }

        .item-text {
          font-size: 14px;
          line-height: 1.6;
          margin-bottom: 15px;
          color: var(--text-primary);
        }

        .item-footer {
          display: flex;
          justify-content: space-between;
          align-items: center;
        }

        .reason-pill {
          background: rgba(239, 68, 68, 0.1);
          color: var(--error);
          border: 1px solid rgba(239, 68, 68, 0.2);
          padding: 2px 8px;
          border-radius: 4px;
          font-size: 11px;
          margin-right: 5px;
        }

        .review-btn {
          background: transparent;
          border: 1px solid var(--accent-primary);
          color: var(--accent-primary);
          padding: 6px 12px;
          font-size: 12px;
        }

        .history-table {
          width: 100%;
          border-collapse: collapse;
          font-size: 13px;
        }

        .history-table th {
          text-align: left;
          padding: 12px;
          color: var(--text-secondary);
          border-bottom: 1px solid var(--glass-border);
          font-weight: 500;
        }

        .history-table td {
          padding: 12px;
          border-bottom: 1px solid var(--glass-border);
        }

        .truncate {
          max-width: 300px;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }

        .mono { font-family: monospace; color: var(--accent-primary); }

        /* Modal */
        .modal-overlay {
          position: fixed;
          top: 0; left: 0; right: 0; bottom: 0;
          background: rgba(0,0,0,0.7);
          backdrop-filter: blur(8px);
          display: flex;
          align-items: center;
          justify-content: center;
          z-index: 1000;
          padding: 20px;
        }

        .modal-content {
          width: 100%;
          max-width: 700px;
          padding: 30px;
          position: relative;
        }

        .modal-header {
          display: flex;
          justify-content: space-between;
          margin-bottom: 25px;
        }

        .modal-body label {
          display: block;
          margin-top: 20px;
          margin-bottom: 10px;
          font-weight: 500;
          color: var(--text-secondary);
          font-size: 14px;
        }

        .full-text-box {
          background: rgba(0,0,0,0.3);
          padding: 15px;
          border-radius: 8px;
          line-height: 1.6;
          max-height: 200px;
          overflow-y: auto;
        }

        .reasons-wrap { display: flex; flex-wrap: wrap; gap: 8px; }
        .reason-pill.big { font-size: 13px; padding: 4px 12px; }

        .modal-footer {
          margin-top: 30px;
          display: flex;
          justify-content: flex-end;
          gap: 12px;
        }

        .btn-reject { background: rgba(239, 68, 68, 0.1); color: var(--error); border: 1px solid var(--error); padding: 10px 20px; }
        .btn-revise { background: rgba(245, 158, 11, 0.1); color: var(--warning); border: 1px solid var(--warning); padding: 10px 20px; }

        /* Utility */
        .icon-blue { color: var(--accent-primary); }
        .icon-green { color: var(--success); }
        .icon-warn { color: var(--warning); }
        .spin { animation: spin 1s linear infinite; }
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }

        .status-badge {
          padding: 4px 10px;
          border-radius: 100px;
          font-size: 11px;
          text-transform: uppercase;
          font-weight: 600;
        }
        .status-published { background: rgba(16, 185, 129, 0.1); color: var(--success); }
        .status-rejected { background: rgba(239, 68, 68, 0.1); color: var(--error); }
        .status-revision { background: rgba(245, 158, 11, 0.1); color: var(--warning); }

        .empty-state {
          text-align: center;
          padding: 40px;
          color: var(--text-secondary);
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 15px;
        }
      `}</style>
    </div>
  );
}

function StatItem({ label, value, color }) {
  return (
    <div className="stat-item">
      <span className="stat-label">{label}</span>
      <span className="stat-value" style={{ color }}>{value}</span>
    </div>
  );
}

function StatusBadge({ status }) {
  const labels = {
    'published': 'Approved',
    'rejected': 'Rejected',
    'revision_requested': 'Revision',
    'awaiting_review': 'Pending'
  };
  const classes = {
    'published': 'status-published',
    'rejected': 'status-rejected',
    'revision_requested': 'status-revision',
    'awaiting_review': 'status-pending'
  };
  return <span className={`status-badge ${classes[status] || ''}`}>{labels[status] || status}</span>;
}

export default App;
