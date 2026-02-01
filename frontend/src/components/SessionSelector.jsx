import React, { useState, useEffect } from 'react';
import { sessionAPI } from '../services/api';

const SessionSelector = ({ onSessionSelect }) => {
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    photoDir: '',
  });
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    loadSessions();
  }, []);

  const loadSessions = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await sessionAPI.listSessions();
      setSessions(data.sessions || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateSession = async (e) => {
    e.preventDefault();
    
    // Prevent double submission
    if (creating) {
      return;
    }
    
    if (!formData.name.trim() || !formData.photoDir.trim()) {
      setError('Please provide session name and photo directory');
      return;
    }

    try {
      setCreating(true);
      setError(null);
      const session = await sessionAPI.createSession(
        formData.name.trim(),
        formData.photoDir.trim()
      );
      
      // Trigger analysis
      await sessionAPI.analyzeSession(session.id);
      
      setSessions([session, ...sessions]);
      setShowCreateForm(false);
      setFormData({ name: '', photoDir: '' });
      
      // Auto-select the new session
      onSessionSelect(session);
    } catch (err) {
      // Handle duplicate session error
      if (err.response?.data?.error?.code === 'DUPLICATE_SESSION') {
        setError(err.response.data.error.message);
      } else {
        setError(err.message);
      }
    } finally {
      // Re-enable button after a delay to prevent rapid clicks
      setTimeout(() => setCreating(false), 1000);
    }
  };

  const handleDeleteSession = async (sessionId, e) => {
    e.stopPropagation();
    
    if (!window.confirm('Delete this session? This cannot be undone.')) {
      return;
    }

    try {
      await sessionAPI.deleteSession(sessionId);
      setSessions(sessions.filter((s) => s.id !== sessionId));
    } catch (err) {
      setError(err.message);
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (loading) {
    return (
      <div className="session-selector">
        <div className="loading">Loading sessions...</div>
      </div>
    );
  }

  return (
    <div className="session-selector">
      <div className="session-header">
        <h1>Wedding Photo Selector</h1>
        <p>Organize and select your favorite wedding photos</p>
      </div>

      {error && (
        <div className="error-banner">
          <span>⚠️ {error}</span>
          <button onClick={() => setError(null)}>×</button>
        </div>
      )}

      <button
        className="btn-primary create-session-btn"
        onClick={() => setShowCreateForm(!showCreateForm)}
        disabled={creating}
      >
        + New Session
      </button>

      {showCreateForm && (
        <div className="create-session-form">
          <h2>Create New Session</h2>
          <form onSubmit={handleCreateSession}>
            <div className="form-group">
              <label htmlFor="session-name">Session Name</label>
              <input
                id="session-name"
                type="text"
                placeholder="e.g., Wedding Photos Review"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                disabled={creating}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="photo-dir">Photo Directory Path</label>
              <input
                id="photo-dir"
                type="text"
                placeholder="e.g., C:\Photos\Wedding"
                value={formData.photoDir}
                onChange={(e) => setFormData({ ...formData, photoDir: e.target.value })}
                disabled={creating}
                required
              />
              <small>Full path to the folder containing your wedding photos</small>
            </div>

            <div className="form-actions">
              <button
                type="button"
                className="btn-secondary"
                onClick={() => {
                  setShowCreateForm(false);
                  setFormData({ name: '', photoDir: '' });
                }}
                disabled={creating}
              >
                Cancel
              </button>
              <button
                type="submit"
                className="btn-primary"
                disabled={creating || !formData.name.trim() || !formData.photoDir.trim()}
              >
                {creating ? 'Creating...' : 'Create Session'}
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="session-list">
        <h2>Your Sessions</h2>
        {sessions.length === 0 ? (
          <div className="empty-state">
            <p>No sessions yet. Create your first session to get started!</p>
          </div>
        ) : (
          <div className="sessions-grid">
            {sessions.map((session) => (
              <div
                key={session.id}
                className="session-card"
                onClick={() => onSessionSelect(session)}
              >
                <div className="session-card-header">
                  <h3>{session.name}</h3>
                  <button
                    className="delete-btn"
                    onClick={(e) => handleDeleteSession(session.id, e)}
                    title="Delete session"
                  >
                    🗑️
                  </button>
                </div>

                <div className="session-info">
                  <div className="info-row">
                    <span className="label">Photos:</span>
                    <span className="value">{session.total_photos || 0}</span>
                  </div>
                  <div className="info-row">
                    <span className="label">Reviewed:</span>
                    <span className="value">{session.reviewed_count || 0}</span>
                  </div>
                  <div className="info-row">
                    <span className="label">Status:</span>
                    <span className={`status ${session.status}`}>
                      {session.status}
                    </span>
                  </div>
                  <div className="info-row">
                    <span className="label">Created:</span>
                    <span className="value">{formatDate(session.created_at)}</span>
                  </div>
                </div>

                {session.reviewed_count > 0 && session.total_photos > 0 && (
                  <div className="progress-bar">
                    <div
                      className="progress-fill"
                      style={{
                        width: `${(session.reviewed_count / session.total_photos) * 100}%`,
                      }}
                    />
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default SessionSelector;
