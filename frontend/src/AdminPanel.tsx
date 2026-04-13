import { useState, useEffect } from 'react';
import { adminAPI } from './api/client';
import './App.css';

interface User {
  id: number;
  name: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

interface AdminPanelProps {
  onLogout: () => void;
  currentUser: User | null;
  onBackToDashboard?: () => void;
}

function AdminPanel({ onLogout, currentUser, onBackToDashboard }: AdminPanelProps) {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [selectedUser, setSelectedUser] = useState<User | null>(null);
  const [newUser, setNewUser] = useState({ name: '', email: '', password: '', role: 'user' });
  const [error, setError] = useState('');

  useEffect(() => {
    loadUsers();
  }, []);

  const loadUsers = async () => {
    setLoading(true);
    setError('');
    try {
      console.log('Loading users from /admin/users...');
      const response = await adminAPI.getUsers();
      console.log('Admin API response:', response);
      const userData = Array.isArray(response) ? response : (response?.data || []);
      console.log('Users to display:', userData);
      setUsers(userData);
    } catch (err: any) {
      console.error('Error loading users:', err);
      console.error('Error response:', err.response);
      setError(err.response?.data?.detail || err.message || 'Failed to load users');
    }
    setLoading(false);
  };

  const handleAddUser = async () => {
    if (!newUser.name || !newUser.email || !newUser.password) {
      setError('Please fill all required fields');
      return;
    }
    try {
      await adminAPI.createUser(newUser);
      setShowAddModal(false);
      setNewUser({ name: '', email: '', password: '', role: 'user' });
      loadUsers();
    } catch (err: any) {
      setError(err.message || 'Failed to create user');
    }
  };

  const handleUpdateUser = async () => {
    if (!selectedUser) return;
    try {
      await adminAPI.updateUser(selectedUser.id, {
        name: selectedUser.name,
        role: selectedUser.role,
        is_active: selectedUser.is_active,
      });
      setShowEditModal(false);
      setSelectedUser(null);
      loadUsers();
    } catch (err: any) {
      setError(err.message || 'Failed to update user');
    }
  };

  const handleDeleteUser = async (id: number) => {
    if (!confirm('Are you sure you want to delete this user?')) return;
    try {
      await adminAPI.deleteUser(id);
      loadUsers();
    } catch (err: any) {
      setError(err.message || 'Failed to delete user');
    }
  };

  const toggleUserStatus = async (user: User) => {
    try {
      await adminAPI.updateUser(user.id, { is_active: !user.is_active });
      loadUsers();
    } catch (err: any) {
      setError(err.message || 'Failed to update user status');
    }
  };

  return (
    <div className="admin-panel">
      <header className="admin-header">
        <div className="admin-title">
          <h1>👥 User Management</h1>
          <p>Manage system users and roles</p>
        </div>
        <div className="admin-actions">
          {onBackToDashboard && (
            <button 
              onClick={onBackToDashboard} 
              style={{ 
                padding: '8px 16px', 
                background: '#f3f4f6', 
                border: '1px solid #d1d5db', 
                borderRadius: '6px', 
                cursor: 'pointer',
                marginRight: '12px',
                fontSize: '14px'
              }}
            >
              ← Back to Dashboard
            </button>
          )}
          <span className="user-info">{currentUser?.name} ({currentUser?.role})</span>
          <button onClick={onLogout} className="btn-logout">Logout</button>
        </div>
      </header>

      <div className="admin-content">
        <div className="admin-toolbar">
          <h2>Users List</h2>
          <button onClick={() => setShowAddModal(true)} className="btn-add">
            <span>+</span> Add User
          </button>
        </div>

        {error && <div className="error-banner">{error}</div>}

        {loading ? (
          <div className="loading">Loading...</div>
        ) : (
          <div className="users-table-container">
            <table className="users-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map((user) => (
                  <tr key={user.id}>
                    <td>{user.id}</td>
                    <td className="user-name">{user.name}</td>
                    <td>{user.email}</td>
                    <td>
                      <span className={`role-badge role-${user.role}`}>{user.role}</span>
                    </td>
                    <td>
                      <button
                        className={`status-toggle ${user.is_active ? 'active' : 'inactive'}`}
                        onClick={() => toggleUserStatus(user)}
                      >
                        {user.is_active ? 'Active' : 'Inactive'}
                      </button>
                    </td>
                    <td>{new Date(user.created_at).toLocaleDateString()}</td>
                    <td>
                      <div className="action-buttons">
                        <button
                          className="btn-edit"
                          onClick={() => { setSelectedUser(user); setShowEditModal(true); }}
                        >
                          Edit
                        </button>
                        {user.id !== currentUser?.id && (
                          <button
                            className="btn-delete"
                            onClick={() => handleDeleteUser(user.id)}
                          >
                            Delete
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
                {users.length === 0 && (
                  <tr>
                    <td colSpan={7} className="empty-row">No users found</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Add User Modal */}
      {showAddModal && (
        <div className="modal-overlay" onClick={() => setShowAddModal(false)}>
          <div className="modal-center" onClick={(e) => e.stopPropagation()}>
            <div className="modal-center-header">
              <h2>Add New User</h2>
              <button onClick={() => setShowAddModal(false)} className="modal-close">×</button>
            </div>
            <div className="modal-center-body">
              <div className="form-group">
                <label>Name *</label>
                <input
                  type="text"
                  value={newUser.name}
                  onChange={(e) => setNewUser({ ...newUser, name: e.target.value })}
                  className="form-input"
                  placeholder="Enter name"
                />
              </div>
              <div className="form-group">
                <label>Email *</label>
                <input
                  type="email"
                  value={newUser.email}
                  onChange={(e) => setNewUser({ ...newUser, email: e.target.value })}
                  className="form-input"
                  placeholder="Enter email"
                />
              </div>
              <div className="form-group">
                <label>Password *</label>
                <input
                  type="password"
                  value={newUser.password}
                  onChange={(e) => setNewUser({ ...newUser, password: e.target.value })}
                  className="form-input"
                  placeholder="Enter password"
                />
              </div>
              <div className="form-group">
                <label>Role</label>
                <select
                  value={newUser.role}
                  onChange={(e) => setNewUser({ ...newUser, role: e.target.value })}
                  className="form-input"
                >
                  <option value="user">User</option>
                  <option value="admin">Admin</option>
                </select>
              </div>
              <div className="modal-center-actions">
                <button onClick={handleAddUser} className="btn-save">Create User</button>
                <button onClick={() => setShowAddModal(false)} className="btn-cancel">Cancel</button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Edit User Modal */}
      {showEditModal && selectedUser && (
        <div className="modal-overlay" onClick={() => setShowEditModal(false)}>
          <div className="modal-center" onClick={(e) => e.stopPropagation()}>
            <div className="modal-center-header">
              <h2>Edit User</h2>
              <button onClick={() => setShowEditModal(false)} className="modal-close">×</button>
            </div>
            <div className="modal-center-body">
              <div className="form-group">
                <label>Name</label>
                <input
                  type="text"
                  value={selectedUser.name}
                  onChange={(e) => setSelectedUser({ ...selectedUser, name: e.target.value })}
                  className="form-input"
                />
              </div>
              <div className="form-group">
                <label>Role</label>
                <select
                  value={selectedUser.role}
                  onChange={(e) => setSelectedUser({ ...selectedUser, role: e.target.value })}
                  className="form-input"
                >
                  <option value="user">User</option>
                  <option value="admin">Admin</option>
                </select>
              </div>
              <div className="form-group">
                <label>Status</label>
                <div className="toggle-switch">
                  <label className="switch">
                    <input
                      type="checkbox"
                      checked={selectedUser.is_active}
                      onChange={(e) => setSelectedUser({ ...selectedUser, is_active: e.target.checked })}
                    />
                    <span className="slider"></span>
                  </label>
                  <span>{selectedUser.is_active ? 'Active' : 'Inactive'}</span>
                </div>
              </div>
              <div className="modal-center-actions">
                <button onClick={handleUpdateUser} className="btn-save">Save Changes</button>
                <button onClick={() => setShowEditModal(false)} className="btn-cancel">Cancel</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default AdminPanel;