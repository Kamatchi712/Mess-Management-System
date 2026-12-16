import React, { useState, useEffect } from 'react';
import './App.css';

function App() {
    const [currentView, setCurrentView] = useState('dashboard');
    const [user, setUser] = useState(null);
    const [token, setToken] = useState(localStorage.getItem('token'));

    useEffect(() => {
        if (token) {
            const userData = JSON.parse(localStorage.getItem('user'));
            setUser(userData);
            setCurrentView('dashboard');
        }
    }, [token]);

    const handleLogin = (userData, authToken) => {
        setUser(userData);
        setToken(authToken);
        localStorage.setItem('token', authToken);
        localStorage.setItem('user', JSON.stringify(userData));
        setCurrentView('dashboard');
    };

    const handleLogout = () => {
        setUser(null);
        setToken(null);
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        setCurrentView('login');
    };

    return (
        <div className="App">
            {currentView === 'login' && <Login onLogin={handleLogin} />}
            {currentView !== 'login' && (
                <div className="layout">
                    <Header user={user} onLogout={handleLogout} />
                    <Navigation currentView={currentView} setCurrentView={setCurrentView} />
                    <MainContent 
                        currentView={currentView} 
                        user={user}
                        token={token}
                    />
                </div>
            )}
        </div>
    );
}

function Login({ onLogin }) {
    const [credentials, setCredentials] = useState({ username: '', password: '' });

    const handleSubmit = async (e) => {
        e.preventDefault();
        try {
            const response = await fetch('http://localhost:5000/api/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(credentials)
            });
            const data = await response.json();
            if (response.ok) {
                onLogin(data.user, data.token);
            } else {
                alert(data.error);
            }
        } catch (error) {
            alert('Login failed. Please check if server is running.');
        }
    };

    return (
        <div className="login-container">
            <form onSubmit={handleSubmit} className="login-form">
                <h2>🍽️ Mess Management System</h2>
                <p>Smart Food Waste Reduction Platform</p>
                <input
                    type="text"
                    placeholder="Username"
                    value={credentials.username}
                    onChange={(e) => setCredentials({...credentials, username: e.target.value})}
                    required
                />
                <input
                    type="password"
                    placeholder="Password"
                    value={credentials.password}
                    onChange={(e) => setCredentials({...credentials, password: e.target.value})}
                    required
                />
                <button type="submit">Login</button>
                <div className="demo-credentials">
                    <p>Demo: admin / admin123</p>
                </div>
            </form>
        </div>
    );
}

function Header({ user, onLogout }) {
    return (
        <header className="header">
            <div className="header-content">
                <h1>🍽️ Smart Mess Management</h1>
                <div className="user-info">
                    <span>Welcome, {user?.username}</span>
                    <button onClick={onLogout} className="logout-btn">Logout</button>
                </div>
            </div>
        </header>
    );
}

function Navigation({ currentView, setCurrentView }) {
    const menuItems = [
        'dashboard', 'recommendations', 'students', 'menu', 'analytics'
    ];

    return (
        <nav className="navigation">
            {menuItems.map(item => (
                <button
                    key={item}
                    className={currentView === item ? 'nav-btn active' : 'nav-btn'}
                    onClick={() => setCurrentView(item)}
                >
                    {item.charAt(0).toUpperCase() + item.slice(1)}
                </button>
            ))}
        </nav>
    );
}

function MainContent({ currentView, token }) {
    switch (currentView) {
        case 'dashboard':
            return <Dashboard token={token} />;
        case 'recommendations':
            return <SmartRecommendations token={token} />;
        case 'analytics':
            return <WasteAnalytics token={token} />;
        case 'students':
            return <StudentManagement token={token} />;
        case 'menu':
            return <MenuManagement token={token} />;
        default:
            return <Dashboard token={token} />;
    }
}

function Dashboard({ token }) {
    const [stats, setStats] = useState(null);

    useEffect(() => {
        fetch('http://localhost:5000/api/dashboard', {
            headers: { 'Authorization': `Bearer ${token}` }
        })
        .then(res => res.json())
        .then(data => setStats(data))
        .catch(err => console.error('Error fetching dashboard:', err));
    }, [token]);

    if (!stats) return <div className="loading">Loading dashboard...</div>;

    return (
        <div className="dashboard">
            <h2>📊 Dashboard Overview</h2>
            <div className="stats-grid">
                <div className="stat-card">
                    <h3>Total Students</h3>
                    <p>{stats.totalStudents}</p>
                </div>
                <div className="stat-card">
                    <h3>Today's Meals</h3>
                    <p>{stats.todaysMeals}</p>
                </div>
                <div className="stat-card">
                    <h3>Waste Reduction</h3>
                    <p>{stats.wasteReduction}</p>
                </div>
                <div className="stat-card">
                    <h3>Popular Food</h3>
                    <p>{stats.popularFood}</p>
                </div>
            </div>
            
            <div className="quick-actions">
                <h3>🚀 Quick Actions</h3>
                <div className="action-buttons">
                    <button onClick={() => window.location.href = '#recommendations'}>
                        View Today's Recommendations
                    </button>
                    <button onClick={() => window.location.href = '#analytics'}>
                        Check Waste Analytics
                    </button>
                </div>
            </div>
        </div>
    );
}

function SmartRecommendations({ token }) {
    const [selectedDate, setSelectedDate] = useState(new Date().toISOString().split('T')[0]);
    const [recommendations, setRecommendations] = useState(null);
    const [finalSelection, setFinalSelection] = useState([]);

    useEffect(() => {
        fetchRecommendations();
    }, [selectedDate, token]);

    const fetchRecommendations = async () => {
        try {
            const response = await fetch(`http://localhost:5000/api/recommendations/${selectedDate}`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const data = await response.json();
            setRecommendations(data);
        } catch (error) {
            console.error('Error fetching recommendations:', error);
        }
    };

    const handleFoodSelect = (food, priority) => {
        setFinalSelection(prev => {
            const filtered = prev.filter(item => item.priority_level !== priority);
            return [...filtered, { ...food, priority_level: priority }];
        });
    };

    return (
        <div className="smart-recommendations">
            <div className="section-header">
                <h2>🎯 Smart Food Recommendations</h2>
                <div className="date-selector">
                    <label>Date: </label>
                    <input 
                        type="date" 
                        value={selectedDate}
                        onChange={(e) => setSelectedDate(e.target.value)}
                    />
                </div>
            </div>

            {recommendations && recommendations.map(category => (
                <div key={category.priority} className="recommendation-category">
                    <h3>{category.priority.replace('_', ' ').toUpperCase()} PRIORITY</h3>
                    <div className="food-grid">
                        {category.items.map(food => (
                            <div key={food.food_id} className="food-card">
                                <div className="food-header">
                                    <h4>{food.food_name}</h4>
                                    <span className={`category-tag ${food.category}`}>
                                        {food.category}
                                    </span>
                                </div>
                                
                                <div className="food-stats">
                                    <div className="stat">
                                        <label>Predicted Consumption:</label>
                                        <span>{food.predicted_consumption} students</span>
                                    </div>
                                    <div className="stat">
                                        <label>Avg Rating:</label>
                                        <span>{food.avg_rating}/5</span>
                                    </div>
                                    <div className="stat">
                                        <label>Waste %:</label>
                                        <span>{food.waste_percentage}%</span>
                                    </div>
                                </div>

                                <div className={`inventory-status ${food.inventory_status.status}`}>
                                    {food.inventory_status.message}
                                </div>

                                <button 
                                    className={`select-btn ${
                                        finalSelection.find(f => f.food_id === food.food_id) ? 'selected' : ''
                                    }`}
                                    onClick={() => handleFoodSelect(food, 
                                        category.priority === 'high_priority' ? 1 : 
                                        category.priority === 'medium_priority' ? 2 : 3)}
                                >
                                    {finalSelection.find(f => f.food_id === food.food_id) ? '✅ Selected' : 'Select'}
                                </button>
                            </div>
                        ))}
                    </div>
                </div>
            ))}

            {finalSelection.length > 0 && (
                <div className="final-selection">
                    <h3>📋 Final Selection for {selectedDate}</h3>
                    <div className="selected-foods">
                        {finalSelection.map(food => (
                            <div key={food.priority_level} className="selected-food">
                                <strong>Priority {food.priority_level}:</strong> {food.food_name}
                            </div>
                        ))}
                    </div>
                    <button className="save-btn">
                        💾 Save Daily Menu
                    </button>
                </div>
            )}
        </div>
    );
}

function WasteAnalytics({ token }) {
    const [wasteData, setWasteData] = useState([]);

    useEffect(() => {
        fetch('http://localhost:5000/api/analytics/waste', {
            headers: { 'Authorization': `Bearer ${token}` }
        })
        .then(res => res.json())
        .then(data => setWasteData(data))
        .catch(err => console.error('Error fetching waste data:', err));
    }, [token]);

    return (
        <div className="waste-analytics">
            <h2>📈 Food Waste Analytics</h2>
            
            <div className="waste-stats">
                <div className="stat-card">
                    <h3>Total Waste This Week</h3>
                    <p>30 kg</p>
                </div>
                <div className="stat-card">
                    <h3>Average Waste %</h3>
                    <p>8.5%</p>
                </div>
                <div className="stat-card">
                    <h3>Waste Reduction</h3>
                    <p>15% ↓</p>
                </div>
            </div>

            <div className="waste-details">
                <h3>Recent Waste Records</h3>
                <table className="data-table">
                    <thead>
                        <tr>
                            <th>Food Item</th>
                            <th>Date</th>
                            <th>Quantity Wasted</th>
                            <th>Reason</th>
                        </tr>
                    </thead>
                    <tbody>
                        {wasteData.map((record, index) => (
                            <tr key={index}>
                                <td>{record.food_name}</td>
                                <td>{record.date}</td>
                                <td>{record.total_waste} kg</td>
                                <td>{record.reason}</td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        </div>
    );
}

function StudentManagement({ token }) {
    return (
        <div className="student-management">
            <h2>👨‍🎓 Student Management</h2>
            <p>Student management functionality will be implemented here.</p>
        </div>
    );
}

function MenuManagement({ token }) {
    return (
        <div className="menu-management">
            <h2>📋 Menu Management</h2>
            <p>Menu management functionality will be implemented here.</p>
        </div>
    );
}

export default App;