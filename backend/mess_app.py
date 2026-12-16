# mess_app.py - EVERYTHING IN ONE FILE
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, timedelta
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import pandas as pd
import sqlite3
import os
from dataclasses import dataclass

# ========== DATACLASSES ==========
@dataclass
class MealRecord:
    date: date
    meal_type: str
    hostellers_present: int
    day_scholars_present: int
    plates_prepared: int
    plates_consumed: int
    leftovers_kg: float
    is_holiday: bool = False
    is_exam_day: bool = False
    special_event: str = ""

@dataclass 
class ForecastResult:
    date: date
    meal_type: str
    predicted_hostellers: int
    predicted_day_scholars: int
    total_predicted_plates: int
    confidence: float

# ========== DATABASE ==========
class MessDatabase:
    def __init__(self, db_path='mess_data.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS meal_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                meal_type TEXT NOT NULL,
                hostellers_present INTEGER,
                day_scholars_present INTEGER,
                plates_prepared INTEGER,
                plates_consumed INTEGER,
                leftovers_kg REAL,
                is_holiday BOOLEAN DEFAULT 0,
                is_exam_day BOOLEAN DEFAULT 0,
                special_event TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS recipes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                meal_type TEXT NOT NULL,
                dish_name TEXT NOT NULL,
                ingredient_name TEXT NOT NULL,
                unit TEXT NOT NULL,
                per_plate_quantity REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        self.insert_sample_recipes()
    
    def insert_sample_recipes(self):
        sample_recipes = [
            ('lunch', 'Vegetarian Thali', 'Rice', 'grams', 200),
            ('lunch', 'Vegetarian Thali', 'Dal', 'grams', 100),
            ('lunch', 'Vegetarian Thali', 'Roti', 'pieces', 3),
            ('lunch', 'Vegetarian Thali', 'Vegetable', 'grams', 150),
            ('lunch', 'Vegetarian Thali', 'Curd', 'grams', 100),
            ('breakfast', 'Idli Sambar', 'Idli', 'pieces', 4),
            ('breakfast', 'Idli Sambar', 'Sambar', 'ml', 200),
            ('breakfast', 'Idli Sambar', 'Chutney', 'grams', 50),
            ('dinner', 'Chapati Sabji', 'Roti', 'pieces', 4),
            ('dinner', 'Chapati Sabji', 'Sabji', 'grams', 200),
            ('dinner', 'Chapati Sabji', 'Dal', 'grams', 100),
            ('dinner', 'Chapati Sabji', 'Rice', 'grams', 150),
        ]
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM recipes")
        if cursor.fetchone()[0] == 0:
            for recipe in sample_recipes:
                cursor.execute('''
                    INSERT INTO recipes (meal_type, dish_name, ingredient_name, unit, per_plate_quantity)
                    VALUES (?, ?, ?, ?, ?)
                ''', recipe)
        
        conn.commit()
        conn.close()
    
    def add_meal_record(self, record: MealRecord):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO meal_records 
            (date, meal_type, hostellers_present, day_scholars_present, 
             plates_prepared, plates_consumed, leftovers_kg, is_holiday, is_exam_day, special_event)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            record.date.isoformat(), record.meal_type, record.hostellers_present,
            record.day_scholars_present, record.plates_prepared, record.plates_consumed,
            record.leftovers_kg, record.is_holiday, record.is_exam_day, record.special_event
        ))
        
        conn.commit()
        conn.close()
    
    def get_historical_data(self, days_back=60):
        conn = sqlite3.connect(self.db_path)
        query = f'''
            SELECT date, meal_type, hostellers_present, day_scholars_present,
                   plates_prepared, plates_consumed, leftovers_kg, is_holiday, is_exam_day
            FROM meal_records
            WHERE date >= date('now', '-{days_back} days')
            ORDER BY date DESC, meal_type
        '''
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        if not df.empty:
            df['date'] = pd.to_datetime(df['date'])
            df['day_of_week'] = df['date'].dt.day_name()
        
        return df

# ========== FORECASTING ==========
class MessForecaster:
    def __init__(self, db):
        self.db = db
    
    def predict_tomorrow_meals(self):
        tomorrow = date.today() + timedelta(days=1)
        day_name = tomorrow.strftime('%A')
        forecasts = []
        
        for meal_type in ['breakfast', 'lunch', 'dinner']:
            forecast = self._predict_meal(meal_type, tomorrow, day_name)
            forecasts.append(forecast)
        
        return forecasts
    
    def _predict_meal(self, meal_type, target_date, day_name):
        df = self.db.get_historical_data(days_back=60)
        df = df[df['meal_type'] == meal_type] if not df.empty else pd.DataFrame()
        
        if df.empty:
            return ForecastResult(
                date=target_date,
                meal_type=meal_type,
                predicted_hostellers=100 if meal_type != 'lunch' else 120,
                predicted_day_scholars=0 if meal_type != 'lunch' else 80,
                total_predicted_plates=100 if meal_type != 'lunch' else 200,
                confidence=0.0
            )
        
        # Calculate averages
        weekday_data = df[df['day_of_week'] == day_name]
        weekday_avg = int(weekday_data['plates_consumed'].mean()) if not weekday_data.empty else int(df['plates_consumed'].mean())
        
        recent = df.head(7)
        week_avg = int(recent['plates_consumed'].mean()) if len(recent) >= 7 else int(df['plates_consumed'].mean())
        
        # Simple weighted prediction
        if meal_type == 'lunch':
            hostellers_pred = int((0.5 * weekday_avg) + (0.5 * week_avg))
            day_scholars_pred = int(week_avg * 0.4)
            total_pred = hostellers_pred + day_scholars_pred
            
            return ForecastResult(
                date=target_date,
                meal_type=meal_type,
                predicted_hostellers=hostellers_pred,
                predicted_day_scholars=day_scholars_pred,
                total_predicted_plates=total_pred,
                confidence=75.0
            )
        else:
            hostellers_pred = int((0.6 * weekday_avg) + (0.4 * week_avg))
            
            return ForecastResult(
                date=target_date,
                meal_type=meal_type,
                predicted_hostellers=hostellers_pred,
                predicted_day_scholars=0,
                total_predicted_plates=hostellers_pred,
                confidence=80.0
            )
    
    def calculate_ingredients(self, meal_type, plates):
        conn = sqlite3.connect(self.db.db_path)
        query = '''
            SELECT ingredient_name, unit, per_plate_quantity 
            FROM recipes 
            WHERE meal_type = ?
        '''
        df = pd.read_sql_query(query, conn, params=(meal_type,))
        conn.close()
        
        ingredients = []
        for _, row in df.iterrows():
            total_quantity = row['per_plate_quantity'] * plates
            ingredients.append({
                'ingredient': row['ingredient_name'],
                'unit': row['unit'],
                'total': round(total_quantity, 2)
            })
        
        return ingredients

# ========== SIMPLE DATE ENTRY (without tkcalendar) ==========
class SimpleDateEntry(ttk.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.day_var = tk.StringVar(value=str(date.today().day))
        self.month_var = tk.StringVar(value=str(date.today().month))
        self.year_var = tk.StringVar(value=str(date.today().year))
        
        # Day
        ttk.Label(self, text="Day:").grid(row=0, column=0, padx=2)
        ttk.Entry(self, textvariable=self.day_var, width=3).grid(row=0, column=1, padx=2)
        
        # Month
        ttk.Label(self, text="Month:").grid(row=0, column=2, padx=2)
        ttk.Entry(self, textvariable=self.month_var, width=3).grid(row=0, column=3, padx=2)
        
        # Year
        ttk.Label(self, text="Year:").grid(row=0, column=4, padx=2)
        ttk.Entry(self, textvariable=self.year_var, width=5).grid(row=0, column=5, padx=2)
    
    def get_date(self):
        try:
            return date(
                int(self.year_var.get()),
                int(self.month_var.get()),
                int(self.day_var.get())
            )
        except:
            return date.today()
    
    def set_date(self, date_obj):
        self.day_var.set(str(date_obj.day))
        self.month_var.set(str(date_obj.month))
        self.year_var.set(str(date_obj.year))

# ========== MAIN APP ==========
class MessApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Mess Food Waste Reduction System")
        self.root.geometry("900x600")
        
        # Initialize database and forecaster
        self.db = MessDatabase()
        self.forecaster = MessForecaster(self.db)
        
        # Create main container
        self.main_frame = ttk.Frame(root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create notebook (tabs)
        self.notebook = ttk.Notebook(self.main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Create tabs
        self.create_dashboard_tab()
        self.create_data_entry_tab()
        self.create_forecast_tab()
        self.create_analytics_tab()
        
        # Load initial data
        self.update_dashboard()
    
    def create_dashboard_tab(self):
        self.tab1 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab1, text='📊 Dashboard')
        
        # Header
        ttk.Label(self.tab1, text="Mess Dashboard", 
                 font=('Arial', 18, 'bold')).pack(pady=10)
        
        # Today's date
        self.date_label = ttk.Label(self.tab1, 
                                   text=f"Today: {date.today().strftime('%A, %d %B %Y')}",
                                   font=('Arial', 11))
        self.date_label.pack(pady=5)
        
        # Stats frame
        self.stats_frame = ttk.Frame(self.tab1)
        self.stats_frame.pack(pady=20)
        
        # Quick buttons
        ttk.Button(self.tab1, text="📝 Enter Today's Data", 
                  command=lambda: self.notebook.select(1)).pack(pady=5)
        ttk.Button(self.tab1, text="🔮 View Tomorrow's Forecast", 
                  command=lambda: self.notebook.select(2)).pack(pady=5)
        ttk.Button(self.tab1, text="📈 View Analytics", 
                  command=lambda: self.notebook.select(3)).pack(pady=5)
    
    def update_dashboard(self):
        # Clear old stats
        for widget in self.stats_frame.winfo_children():
            widget.destroy()
        
        # Get today's data
        df = self.db.get_historical_data(days_back=1)
        
        if not df.empty:
            total_prepared = df['plates_prepared'].sum()
            total_consumed = df['plates_consumed'].sum()
            total_waste = df['leftovers_kg'].sum()
            
            # Display stats
            stats = [
                ("Plates Prepared", str(total_prepared), "#3498db"),
                ("Plates Consumed", str(total_consumed), "#2ecc71"),
                ("Food Waste", f"{total_waste:.1f} kg", "#e74c3c"),
            ]
            
            for i, (label, value, color) in enumerate(stats):
                frame = ttk.Frame(self.stats_frame, relief=tk.RAISED, borderwidth=2)
                frame.grid(row=0, column=i, padx=10, pady=10)
                
                ttk.Label(frame, text=label, font=('Arial', 10)).pack(pady=(10, 5))
                ttk.Label(frame, text=value, font=('Arial', 24, 'bold'),
                         foreground=color).pack(pady=(0, 10))
        else:
            ttk.Label(self.stats_frame, 
                     text="No data for today. Please enter meal data in the 'Enter Data' tab.",
                     font=('Arial', 11)).pack(pady=20)
    
    def create_data_entry_tab(self):
        self.tab2 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab2, text='📝 Enter Data')
        
        # Header
        ttk.Label(self.tab2, text="Enter Meal Data", 
                 font=('Arial', 18, 'bold')).pack(pady=10)
        
        # Form frame
        form_frame = ttk.Frame(self.tab2, padding=20)
        form_frame.pack()
        
        # Row 0: Date
        ttk.Label(form_frame, text="Date:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.date_entry = SimpleDateEntry(form_frame)
        self.date_entry.grid(row=0, column=1, pady=5, sticky=tk.W)
        
        # Row 1: Meal Type
        ttk.Label(form_frame, text="Meal Type:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.meal_var = tk.StringVar(value='lunch')
        ttk.Combobox(form_frame, textvariable=self.meal_var,
                    values=['breakfast', 'lunch', 'dinner'], 
                    state='readonly', width=20).grid(row=1, column=1, pady=5, sticky=tk.W)
        
        # Row 2: Hostellers
        ttk.Label(form_frame, text="Hostellers Present:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.hostellers_var = tk.StringVar(value='180')
        ttk.Entry(form_frame, textvariable=self.hostellers_var, width=23).grid(row=2, column=1, pady=5, sticky=tk.W)
        
        # Row 3: Day Scholars
        ttk.Label(form_frame, text="Day Scholars Present:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.scholars_var = tk.StringVar(value='70')
        ttk.Entry(form_frame, textvariable=self.scholars_var, width=23).grid(row=3, column=1, pady=5, sticky=tk.W)
        
        # Row 4: Plates Prepared
        ttk.Label(form_frame, text="Plates Prepared:").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.prepared_var = tk.StringVar(value='280')
        ttk.Entry(form_frame, textvariable=self.prepared_var, width=23).grid(row=4, column=1, pady=5, sticky=tk.W)
        
        # Row 5: Plates Consumed
        ttk.Label(form_frame, text="Plates Consumed:").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.consumed_var = tk.StringVar(value='250')
        ttk.Entry(form_frame, textvariable=self.consumed_var, width=23).grid(row=5, column=1, pady=5, sticky=tk.W)
        
        # Row 6: Leftovers
        ttk.Label(form_frame, text="Leftovers (kg):").grid(row=6, column=0, sticky=tk.W, pady=5)
        self.waste_var = tk.StringVar(value='6.0')
        ttk.Entry(form_frame, textvariable=self.waste_var, width=23).grid(row=6, column=1, pady=5, sticky=tk.W)
        
        # Buttons
        btn_frame = ttk.Frame(self.tab2)
        btn_frame.pack(pady=20)
        
        ttk.Button(btn_frame, text="💾 Save Data", command=self.save_data,
                  width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🗑️ Clear Form", command=self.clear_form,
                  width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🏠 Back to Dashboard", 
                  command=lambda: self.notebook.select(0),
                  width=15).pack(side=tk.LEFT, padx=5)
    
    def save_data(self):
        try:
            record = MealRecord(
                date=self.date_entry.get_date(),
                meal_type=self.meal_var.get(),
                hostellers_present=int(self.hostellers_var.get()),
                day_scholars_present=int(self.scholars_var.get()),
                plates_prepared=int(self.prepared_var.get()),
                plates_consumed=int(self.consumed_var.get()),
                leftovers_kg=float(self.waste_var.get())
            )
            
            self.db.add_meal_record(record)
            messagebox.showinfo("Success", "✅ Meal data saved successfully!")
            
            # Update dashboard
            self.update_dashboard()
            
            # Clear form
            self.clear_form()
            
        except ValueError as e:
            messagebox.showerror("Error", f"❌ Please enter valid numbers!\n{str(e)}")
    
    def clear_form(self):
        self.date_entry.set_date(date.today())
        self.meal_var.set('lunch')
        self.hostellers_var.set('180')
        self.scholars_var.set('70')
        self.prepared_var.set('280')
        self.consumed_var.set('250')
        self.waste_var.set('6.0')
    
    def create_forecast_tab(self):
        self.tab3 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab3, text='🔮 Forecast')
        
        # Header
        ttk.Label(self.tab3, text="Tomorrow's Forecast", 
                 font=('Arial', 18, 'bold')).pack(pady=10)
        
        tomorrow = date.today() + timedelta(days=1)
        ttk.Label(self.tab3, text=tomorrow.strftime("%A, %d %B %Y"),
                 font=('Arial', 12)).pack(pady=5)
        
        # Forecast display area
        self.forecast_display = ttk.Frame(self.tab3)
        self.forecast_display.pack(pady=20, padx=20, fill=tk.BOTH, expand=True)
        
        # Buttons
        btn_frame = ttk.Frame(self.tab3)
        btn_frame.pack(pady=10)
        
        ttk.Button(btn_frame, text="🔄 Generate Forecast", 
                  command=self.show_forecast, width=20).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🛒 Generate Shopping List", 
                  command=self.show_shopping_list, width=20).pack(side=tk.LEFT, padx=5)
    
    def show_forecast(self):
        # Clear previous forecast
        for widget in self.forecast_display.winfo_children():
            widget.destroy()
        
        # Get forecasts
        forecasts = self.forecaster.predict_tomorrow_meals()
        
        if not forecasts:
            ttk.Label(self.forecast_display, text="No forecast available").pack(pady=50)
            return
        
        # Display each forecast
        for forecast in forecasts:
            frame = ttk.LabelFrame(self.forecast_display, 
                                 text=f"{forecast.meal_type.upper()}",
                                 padding=15)
            frame.pack(fill=tk.X, pady=10)
            
            if forecast.meal_type == 'lunch':
                ttk.Label(frame, 
                         text=f"Hostellers: {forecast.predicted_hostellers} | "
                              f"Day Scholars: {forecast.predicted_day_scholars}",
                         font=('Arial', 11)).pack(anchor=tk.W)
            else:
                ttk.Label(frame, 
                         text=f"Hostellers: {forecast.predicted_hostellers}",
                         font=('Arial', 11)).pack(anchor=tk.W)
            
            ttk.Label(frame, 
                     text=f"Total Plates: {forecast.total_predicted_plates}",
                     font=('Arial', 14, 'bold')).pack(anchor=tk.W, pady=5)
            
            ttk.Label(frame, 
                     text=f"Confidence: {forecast.confidence}%",
                     font=('Arial', 10)).pack(anchor=tk.W)
    
    def show_shopping_list(self):
        forecasts = self.forecaster.predict_tomorrow_meals()
        
        if not forecasts:
            messagebox.showinfo("Info", "Please generate forecast first!")
            return
        
        # Create shopping list window
        list_window = tk.Toplevel(self.root)
        list_window.title("Shopping List")
        list_window.geometry("400x500")
        
        # Header
        ttk.Label(list_window, text="🛒 Shopping List for Tomorrow", 
                 font=('Arial', 14, 'bold')).pack(pady=10)
        
        tomorrow = date.today() + timedelta(days=1)
        ttk.Label(list_window, text=tomorrow.strftime("%A, %d %B %Y")).pack(pady=5)
        
        # Text widget for ingredients
        text_widget = tk.Text(list_window, height=20, width=50)
        text_widget.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        
        # Calculate all ingredients
        all_ingredients = {}
        
        for forecast in forecasts:
            if forecast.total_predicted_plates > 0:
                ingredients = self.forecaster.calculate_ingredients(
                    forecast.meal_type, forecast.total_predicted_plates
                )
                
                text_widget.insert(tk.END, f"\n{forecast.meal_type.upper()}:\n")
                text_widget.insert(tk.END, "="*30 + "\n")
                
                for ing in ingredients:
                    text_widget.insert(tk.END, f"• {ing['ingredient']}: {ing['total']} {ing['unit']}\n")
                    
                    # Aggregate for total
                    key = (ing['ingredient'], ing['unit'])
                    if key in all_ingredients:
                        all_ingredients[key] += ing['total']
                    else:
                        all_ingredients[key] = ing['total']
                
                text_widget.insert(tk.END, "\n")
        
        # Add total section
        if all_ingredients:
            text_widget.insert(tk.END, "\nTOTAL REQUIREMENTS:\n")
            text_widget.insert(tk.END, "="*30 + "\n")
            
            for (name, unit), quantity in sorted(all_ingredients.items()):
                text_widget.insert(tk.END, f"• {name}: {quantity:.2f} {unit}\n")
        
        text_widget.config(state=tk.DISABLED)
        
        # Export button
        ttk.Button(list_window, text="📥 Export to Text File", 
                  command=lambda: self.export_shopping_list(all_ingredients)).pack(pady=10)
    
    def export_shopping_list(self, ingredients):
        filename = f"shopping_list_{date.today().strftime('%Y%m%d')}.txt"
        
        with open(filename, 'w') as f:
            f.write(f"Shopping List for {date.today().strftime('%d-%m-%Y')}\n")
            f.write("="*40 + "\n\n")
            
            for (name, unit), quantity in sorted(ingredients.items()):
                f.write(f"{name}: {quantity:.2f} {unit}\n")
        
        messagebox.showinfo("Success", f"Shopping list saved to:\n{filename}")
    
    def create_analytics_tab(self):
        self.tab4 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab4, text='📈 Analytics')
        
        # Header
        ttk.Label(self.tab4, text="Analytics & Reports", 
                 font=('Arial', 18, 'bold')).pack(pady=10)
        
        # Chart area
        self.chart_frame = ttk.Frame(self.tab4)
        self.chart_frame.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        
        # Buttons
        btn_frame = ttk.Frame(self.tab4)
        btn_frame.pack(pady=10)
        
        ttk.Button(btn_frame, text="📊 Show Consumption Chart", 
                  command=self.show_consumption_chart, width=20).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🗑️ Show Wastage Report", 
                  command=self.show_wastage_report, width=20).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="📥 Export Data", 
                  command=self.export_data, width=20).pack(side=tk.LEFT, padx=5)
    
    def show_consumption_chart(self):
        # Clear previous chart
        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        
        # Get data
        df = self.db.get_historical_data(days_back=14)
        
        if df.empty:
            ttk.Label(self.chart_frame, text="No data available for charts").pack(pady=50)
            return
        
        # Create figure
        fig, ax = plt.subplots(figsize=(8, 4))
        
        # Group by date
        daily = df.groupby('date')['plates_consumed'].sum()
        
        ax.plot(daily.index, daily.values, marker='o', color='blue', linewidth=2)
        ax.set_title('Daily Consumption (Last 14 days)')
        ax.set_ylabel('Plates Consumed')
        ax.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        # Embed in tkinter
        canvas = FigureCanvasTkAgg(fig, self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def show_wastage_report(self):
        df = self.db.get_historical_data(days_back=30)
        
        if df.empty:
            messagebox.showinfo("Info", "No data available")
            return
        
        total_waste = df['leftovers_kg'].sum()
        days_count = len(df['date'].unique())
        avg_daily = total_waste / days_count if days_count > 0 else 0
        
        # Create report window
        report_window = tk.Toplevel(self.root)
        report_window.title("Wastage Report")
        report_window.geometry("400x300")
        
        ttk.Label(report_window, text="🗑️ Food Wastage Report", 
                 font=('Arial', 14, 'bold')).pack(pady=10)
        
        report_text = f"""
        Period: Last 30 days
        
        Total Food Waste: {total_waste:.1f} kg
        Average Daily Waste: {avg_daily:.1f} kg
        Days with Data: {days_count}
        
        Estimated Cost of Waste: ₹{total_waste * 50:.0f}
        (Assuming ₹50 per kg)
        
        Recommendations:
        1. Reduce preparation by 10-15%
        2. Monitor popular dishes
        3. Adjust portion sizes
        """
        
        ttk.Label(report_window, text=report_text, justify=tk.LEFT).pack(pady=10, padx=20)
    
    def export_data(self):
        df = self.db.get_historical_data(days_back=365)
        
        if df.empty:
            messagebox.showinfo("Info", "No data to export")
            return
        
        filename = f"mess_data_export_{date.today().strftime('%Y%m%d')}.csv"
        df.to_csv(filename, index=False)
        messagebox.showinfo("Success", f"Data exported to:\n{filename}")

# ========== RUN APPLICATION ==========
def main():
    root = tk.Tk()
    app = MessApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()