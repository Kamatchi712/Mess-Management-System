const express = require('express');
const mysql = require('mysql2');
const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');
const cors = require('cors');

const app = express();
app.use(express.json());
app.use(cors());

// Database connection
const db = mysql.createConnection({
    host: 'localhost',
    user: 'root',
    password: '',
    database: 'mess_management'
});

db.connect(err => {
    if (err) {
        console.error('MySQL connection error:', err);
        return;
    }
    console.log('MySQL Connected...');
});

const JWT_SECRET = 'your-secret-key-here';

// Middleware
const authenticateToken = (req, res, next) => {
    const authHeader = req.headers['authorization'];
    const token = authHeader && authHeader.split(' ')[1];

    if (!token) {
        return res.status(401).json({ error: 'Access token required' });
    }

    jwt.verify(token, JWT_SECRET, (err, user) => {
        if (err) return res.status(403).json({ error: 'Invalid token' });
        req.user = user;
        next();
    });
};

// Auth Routes
app.post('/api/login', async (req, res) => {
    const { username, password } = req.body;

    // For demo - in production, use database
    if (username === 'admin' && password === 'admin123') {
        const token = jwt.sign(
            { admin_id: 1, username: 'admin', role: 'admin' },
            JWT_SECRET,
            { expiresIn: '24h' }
        );
        res.json({ 
            token, 
            user: { admin_id: 1, username: 'admin', role: 'admin' } 
        });
    } else {
        res.status(401).json({ error: 'Invalid credentials' });
    }
});

// Student Routes
app.get('/api/students', authenticateToken, (req, res) => {
    const sql = 'SELECT * FROM students ORDER BY registration_date DESC';
    db.query(sql, (err, results) => {
        if (err) return res.status(500).json({ error: err.message });
        res.json(results);
    });
});

app.post('/api/students', authenticateToken, (req, res) => {
    const { name, email, phone, room_number } = req.body;
    const sql = 'INSERT INTO students (name, email, phone, room_number) VALUES (?, ?, ?, ?)';
    
    db.query(sql, [name, email, phone, room_number], (err, result) => {
        if (err) return res.status(500).json({ error: err.message });
        res.json({ message: 'Student added successfully', student_id: result.insertId });
    });
});

// Menu Routes
app.get('/api/menu', (req, res) => {
    const sql = 'SELECT * FROM mess_menu ORDER BY FIELD(day_of_week, "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")';
    db.query(sql, (err, results) => {
        if (err) return res.status(500).json({ error: err.message });
        res.json(results);
    });
});

// Food Recommendations based on your dataset
app.get('/api/recommendations/:date', authenticateToken, (req, res) => {
    const { date } = req.params;
    
    // Mock recommendations based on your dataset patterns
    const recommendations = {
        high_priority: [
            {
                food_id: 1,
                food_name: "Dosai with Coconut Chutney and Sambar",
                category: "Vegetarian",
                predicted_consumption: 145,
                avg_rating: 4.6,
                waste_percentage: 3.2,
                inventory_status: { status: 'sufficient', message: 'All ingredients available' }
            },
            {
                food_id: 2,
                food_name: "Onion Dosai with Kara Chutney",
                category: "Vegetarian", 
                predicted_consumption: 155,
                avg_rating: 4.9,
                waste_percentage: 2.1,
                inventory_status: { status: 'sufficient', message: 'All ingredients available' }
            }
        ],
        medium_priority: [
            {
                food_id: 3,
                food_name: "Sambar Rice with Appalam",
                category: "Vegetarian",
                predicted_consumption: 160,
                avg_rating: 4.8,
                waste_percentage: 3.5,
                inventory_status: { status: 'sufficient', message: 'All ingredients available' }
            },
            {
                food_id: 4,
                food_name: "Veg Biriyani with Onion Raita",
                category: "Vegetarian",
                predicted_consumption: 155,
                avg_rating: 4.5,
                waste_percentage: 4.8,
                inventory_status: { status: 'sufficient', message: 'All ingredients available' }
            }
        ],
        low_priority: [
            {
                food_id: 5,
                food_name: "Lemon Rice with Potato Fry",
                category: "Vegetarian",
                predicted_consumption: 150,
                avg_rating: 4.4,
                waste_percentage: 5.2,
                inventory_status: { status: 'sufficient', message: 'All ingredients available' }
            },
            {
                food_id: 6,
                food_name: "Poori with Potato Masala",
                category: "Vegetarian",
                predicted_consumption: 140,
                avg_rating: 4.6,
                waste_percentage: 4.3,
                inventory_status: { status: 'sufficient', message: 'All ingredients available' }
            }
        ]
    };

    res.json([
        { priority: 'high_priority', items: recommendations.high_priority },
        { priority: 'medium_priority', items: recommendations.medium_priority },
        { priority: 'low_priority', items: recommendations.low_priority }
    ]);
});

// Dashboard Statistics
app.get('/api/dashboard', authenticateToken, (req, res) => {
    const stats = {
        totalStudents: 250,
        pendingPayments: 12,
        pendingComplaints: 5,
        todaysMeals: 180,
        wasteReduction: '15%',
        popularFood: "Dosai with Coconut Chutney"
    };
    res.json(stats);
});

// Waste Analytics
app.get('/api/analytics/waste', authenticateToken, (req, res) => {
    const wasteData = [
        {
            food_name: "Chapathi with Dal Curry",
            date: "2025-01-15",
            total_waste: 10,
            reason: "Dal too thin"
        },
        {
            food_name: "Veg Pulao",
            date: "2025-01-14", 
            total_waste: 8,
            reason: "Pulao too dry"
        },
        {
            food_name: "Curd Rice",
            date: "2025-01-13",
            total_waste: 12,
            reason: "Too simple"
        }
    ];
    res.json(wasteData);
});

const PORT = process.env.PORT || 5000;
app.listen(PORT, () => {
    console.log(`Server running on port ${PORT}`);
    console.log(`API available at: http://localhost:${PORT}`);
});