import { useState, useEffect } from 'react';
import { useToast, Loading } from './components';
import Login from './Login';
import ProfessionalDashboard from './ProfessionalDashboard';
import AdminPanel from './AdminPanel';
import './App.css';
import './AIResults.css';
import './Dashboard.css';

interface User {
  id: number;
  name: string;
  email: string;
  role: string;
  is_active: boolean;
}

function App() {
  const { showSuccess } = useToast();
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [showAdminPanel, setShowAdminPanel] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem('token');
    const userStr = localStorage.getItem('user');
    if (token && userStr) {
      try {
        const user = JSON.parse(userStr);
        setCurrentUser(user);
        setIsLoggedIn(true);
      } catch (e) {
        console.error('Failed to parse user:', e);
      }
    }
    setLoading(false);
  }, []);

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setIsLoggedIn(false);
    setCurrentUser(null);
    setShowAdminPanel(false);
  };

  const handleLoginSuccess = (user: User) => {
    setIsLoggedIn(true);
    setCurrentUser(user);
  };

  if (loading) {
    return <Loading fullScreen message="Loading..." />;
  }

  if (!isLoggedIn) {
    return <Login onLoginSuccess={handleLoginSuccess} />;
  }

  return (
    <>
      {showAdminPanel ? (
        <AdminPanel 
          onLogout={handleLogout} 
          currentUser={currentUser}
          onBackToDashboard={() => setShowAdminPanel(false)}
        />
      ) : (
        <ProfessionalDashboard 
          onLogout={handleLogout} 
          userName={currentUser?.name || ''} 
          userRole={currentUser?.role}
          onGoToAdmin={() => setShowAdminPanel(true)}
        />
      )}
    </>
  );
}

export default App;
