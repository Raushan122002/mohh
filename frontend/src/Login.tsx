import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { authAPI, isAuthenticated } from './api/client';
import { useToast } from './components';
import './App.css';

interface UserType {
  id: number;
  name: string;
  email: string;
  role: string;
}

interface LoginProps {
  onLoginSuccess?: (user: UserType) => void;
}

function Login({ onLoginSuccess }: LoginProps) {
  const navigate = useNavigate();
  const location = useLocation();
  const { showSuccess, showError } = useToast();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);

  const from = (location.state as any)?.from?.pathname || '/';

  useEffect(() => {
    if (isAuthenticated()) {
      navigate(from, { replace: true });
    }
  }, [navigate, from]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!email || !password) {
      showError('Please fill in all fields');
      return;
    }

    setLoading(true);

    try {
      const result = await authAPI.login(email, password);
      const user = result.user;
      showSuccess('Welcome back!');
      
      if (onLoginSuccess) {
        onLoginSuccess(user);
      }
      
      navigate(from, { replace: true });
    } catch (err: any) {
      console.error('Auth error:', err);
      let errorMessage = err.response?.data?.detail || err.message || 'An error occurred. Please try again.';
      
      if (errorMessage.includes('Failed to fetch') || errorMessage.includes('NetworkError')) {
        errorMessage = 'Cannot connect to server. Please make sure the backend is running.';
      } else if (err.response?.status === 401) {
        errorMessage = 'Invalid email or password';
      } else if (err.response?.status === 403) {
        errorMessage = err.response?.data?.detail || 'User account is inactive';
      } else if (err.response?.status === 422) {
        errorMessage = err.response?.data?.detail || 'Validation error';
      }
      
      showError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-container">
        <div className="login-header">
          <div className="login-logo">
            <span className="logo-icon">⚙</span>
          </div>
          <h1>BOM System</h1>
          <p>Welcome back</p>
        </div>
        
        <form onSubmit={handleSubmit} className="login-form">
          <div className="form-group">
            <label>Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Enter your email"
              required
              className="form-input"
              disabled={loading}
            />
          </div>
          
          <div className="form-group">
            <label>Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              required
              className="form-input"
              disabled={loading}
            />
          </div>
          
          <button type="submit" className="btn-login" disabled={loading}>
            {loading ? (
              <span className="btn-loading">
                <span className="spinner-small"></span>
                Processing...
              </span>
            ) : 'Login'}
          </button>
        </form>
        
        <div className="login-footer">
          <p className="login-note">
            Contact your administrator to create an account
          </p>
        </div>
      </div>
    </div>
  );
}

export default Login;